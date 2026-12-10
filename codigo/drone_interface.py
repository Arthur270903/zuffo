import csv
import json
import math
import os
import threading
import time
from datetime import datetime
from typing import Any, Dict, Optional

import cv2
import websocket


class DJIAdapterClient:
    def __init__(self, ip_celular: str, config: Dict[str, Any], nome_missao: str):
        self.ip_celular = ip_celular
        self.url_ws = f"ws://{ip_celular}:8080"
        self.url_video = f"http://{ip_celular}:8081/stream.mjpg"
        self.config = config
        self.nome_missao = nome_missao

        # Estado de conexão e telemetria bruta recebida do celular
        self.ws_conectado = False
        self.ultimo_pacote_ts = 0.0
        self.telemetria: Dict[str, Any] = {
            "connected": False,
            "is_flying": False,
            "virtual_stick": False,
            "altitude_m": 0.0,
            "vx_ms": 0.0,
            "vy_ms": 0.0,
            "vz_ms": 0.0,
            "yaw_deg": 0.0,
            "battery_percent": 0,
        }

        # Estimativa de posição local (x, y, z) no referencial inicial da missão
        self.pos_x = 0.0
        self.pos_y = 0.0
        self.pos_z = 0.0
        self.yaw_inicial_deg: Optional[float] = None
        self._ultimo_t_odometria: Optional[float] = None
        self._lock = threading.Lock()

        # Controle do WebSocket e Vídeo
        self._ws_app: Optional[websocket.WebSocketApp] = None
        self._cap: Optional[cv2.VideoCapture] = None
        self._frame_atual = None
        self._rodando = False

        # Preparação do arquivo de Log CSV (R08 / P05 / P06)
        dir_logs = config.get("observabilidade_e_logs", {}).get("diretorio_saida_logs", "./logs")
        os.makedirs(dir_logs, exist_ok=True)
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.caminho_log = os.path.join(dir_logs, f"{nome_missao}_{timestamp_str}.csv")
        self._iniciar_arquivo_log()

    def _iniciar_arquivo_log(self):
        self._csv_file = open(self.caminho_log, mode="w", newline="", encoding="utf-8")
        # Cabeçalho de metadados para reprodutibilidade (R09)
        self._csv_file.write(f"# MISSAO: {self.nome_missao}\n")
        self._csv_file.write(f"# DATA_HORA: {datetime.now().isoformat()}\n")
        self._csv_file.write(f"# CONFIG_JSON: {json.dumps(self.config, ensure_ascii=False)}\n")
        self._csv_writer = csv.writer(self._csv_file)
        self._csv_writer.writerow([
            "tempo_decorrido_s",
            "estado_missao",
            "evento",
            "x_est_m",
            "y_est_m",
            "z_m",
            "vx_ms",
            "vy_ms",
            "vz_ms",
            "vel_horizontal_ms",
            "yaw_rel_deg",
            "bateria_pct",
            "tempo_pairado_continuo_s",
            "detalhe_extra"
        ])
        self._csv_file.flush()
        self._t0_missao = time.monotonic()

    def registrar_log(self, estado: str, evento: str = "", tempo_pairado: float = 0.0, detalhe: str = ""):
        with self._lock:
            t_rel = time.monotonic() - self._t0_missao
            vx = self.telemetria.get("vx_ms", 0.0)
            vy = self.telemetria.get("vy_ms", 0.0)
            vz = self.telemetria.get("vz_ms", 0.0)
            v_horiz = math.hypot(vx, vy)
            yaw_rel = self.get_yaw_relativo_deg()

            self._csv_writer.writerow([
                f"{t_rel:.3f}",
                estado,
                evento,
                f"{self.pos_x:.4f}",
                f"{self.pos_y:.4f}",
                f"{self.pos_z:.4f}",
                f"{vx:.4f}",
                f"{vy:.4f}",
                f"{vz:.4f}",
                f"{v_horiz:.4f}",
                f"{yaw_rel:.2f}",
                self.telemetria.get("battery_percent", 0),
                f"{tempo_pairado:.2f}",
                detalhe
            ])
            self._csv_file.flush()

    def conectar(self, abrir_video: bool = False, timeout_s: float = 10.0):
        self._rodando = True

        def _on_open(ws):
            self.ws_conectado = True
            print(f"[INTERFACE DJI] Conectado ao adaptador Android em {self.url_ws}")

        def _on_message(ws, message):
            dados = json.loads(message)
            agora = time.monotonic()
            with self._lock:
                self.telemetria = dados
                self.ultimo_pacote_ts = agora

                if self.yaw_inicial_deg is None and dados.get("connected", False):
                    self.yaw_inicial_deg = dados.get("yaw_deg", 0.0)

                # Integração de odometria 2D no referencial local da missão
                if self._ultimo_t_odometria is not None and dados.get("is_flying", False):
                    dt = agora - self._ultimo_t_odometria
                    if 0.0 < dt < 0.5:
                        yaw_rad = math.radians(self.get_yaw_relativo_deg())
                        vx_body = dados.get("vx_ms", 0.0)
                        vy_body = dados.get("vy_ms", 0.0)
                        vx_mundo = vx_body * math.cos(yaw_rad) - vy_body * math.sin(yaw_rad)
                        vy_mundo = vx_body * math.sin(yaw_rad) + vy_body * math.cos(yaw_rad)
                        self.pos_x += vx_mundo * dt
                        self.pos_y += vy_mundo * dt

                self.pos_z = dados.get("altitude_m", 0.0)
                self._ultimo_t_odometria = agora

        def _on_close(ws, code, msg):
            self.ws_conectado = False
            print("[INTERFACE DJI] Conexao WebSocket encerrada.")

        self._ws_app = websocket.WebSocketApp(
            self.url_ws,
            on_open=_on_open,
            on_message=_on_message,
            on_close=_on_close
        )
        threading.Thread(target=self._ws_app.run_forever, daemon=True).start()

        if abrir_video:
            threading.Thread(target=self._loop_video, daemon=True).start()

        inicio = time.monotonic()
        while not self.ws_conectado and (time.monotonic() - inicio) < timeout_s:
            time.sleep(0.1)

        if not self.ws_conectado:
            raise TimeoutError(f"Nao foi possivel conectar ao celular em {self.url_ws}")

    def _loop_video(self):
        self._cap = cv2.VideoCapture(self.url_video)
        while self._rodando:
            if self._cap.isOpened():
                ret, frame = self._cap.read()
                if ret:
                    with self._lock:
                        self._frame_atual = frame
            else:
                time.sleep(0.05)

    def get_frame(self):
        with self._lock:
            return None if self._frame_atual is None else self._frame_atual.copy()

    def get_yaw_relativo_deg(self) -> float:
        if self.yaw_inicial_deg is None:
            return 0.0
        diff = (self.telemetria.get("yaw_deg", 0.0) - self.yaw_inicial_deg + 180.0) % 360.0 - 180.0
        return diff

    def zerar_odometria_local(self):
        with self._lock:
            self.pos_x = 0.0
            self.pos_y = 0.0
            self.yaw_inicial_deg = self.telemetria.get("yaw_deg", 0.0)

    def enviar_comando(self, cmd: str, **kwargs):
        if self._ws_app and self.ws_conectado:
            pacote = {"cmd": cmd, **kwargs}
            self._ws_app.send(json.dumps(pacote))

    def enviar_velocidade(self, vx: float, vy: float, vz: float, yaw_rate: float = 0.0):
        self.enviar_comando("SET_VELOCITY", vx=float(vx), vy=float(vy), vz=float(vz), yaw_rate=float(yaw_rate))

    def tempo_sem_telemetria_ms(self) -> float:
        if self.ultimo_pacote_ts == 0.0:
            return 0.0
        return (time.monotonic() - self.ultimo_pacote_ts) * 1000.0

    def encerrar(self):
        self._rodando = False
        self.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
        time.sleep(0.1)
        self.enviar_comando("DISABLE_VIRTUAL_STICK")
        if self._ws_app:
            self._ws_app.close()
        if self._cap:
            self._cap.release()
        self._csv_file.close()
        print(f"[INTERFACE DJI] Log salvo em: {self.caminho_log}")