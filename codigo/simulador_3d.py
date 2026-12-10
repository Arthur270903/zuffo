import asyncio
import json
import math
import random
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional, Set, Tuple

import cv2
import numpy as np
import websockets
from config_loader import carregar_e_validar_config


@dataclass
class ObjetoCena3D:
    nome: str
    cor_nome: str
    cor_bgr: Tuple[int, int, int]
    x: float
    y: float
    z: float
    raio_m: float
    eh_esfera: bool = True
    visivel: bool = True


class RenderizadorSala3D:
    """Motor de projeção 3D em perspectiva usando apenas NumPy e OpenCV."""

    def __init__(self, largura: int = 640, altura: int = 720):
        self.w = largura
        self.h = altura
        self.focal = 620.0
        self.azimute_deg = -42.0
        self.elevacao_deg = 28.0
        self.dist_cam = 5.2
        self.alvo = np.array([0.85, 0.75, 1.15], dtype=float)

    def _calcular_matriz_camera(self) -> Tuple[np.ndarray, np.ndarray]:
        az = math.radians(self.azimute_deg)
        el = math.radians(self.elevacao_deg)

        cam_pos = self.alvo + np.array([
            self.dist_cam * math.cos(el) * math.cos(az),
            self.dist_cam * math.cos(el) * math.sin(az),
            self.dist_cam * math.sin(el),
        ])

        forward = self.alvo - cam_pos
        forward /= np.linalg.norm(forward)

        world_up = np.array([0.0, 0.0, 1.0])
        right = np.cross(forward, world_up)
        if np.linalg.norm(right) < 1e-5:
            right = np.array([1.0, 0.0, 0.0])
        else:
            right /= np.linalg.norm(right)

        down = np.cross(forward, right)
        R = np.vstack([right, down, forward])
        return cam_pos, R

    def projetar_ponto(
        self, pt_3d: np.ndarray, cam_pos: np.ndarray, R: np.ndarray
    ) -> Optional[Tuple[int, int, float]]:
        rel = pt_3d - cam_pos
        p_cam = R @ rel
        z_cam = p_cam[2]
        if z_cam <= 0.15:
            return None
        u = int((self.w * 0.5) + (self.focal * p_cam[0]) / z_cam)
        v = int((self.h * 0.5) + (self.focal * p_cam[1]) / z_cam)
        return u, v, z_cam

    def _linha_3d(self, img: np.ndarray, p1: np.ndarray, p2: np.ndarray, cam_pos, R, cor, espessura=1):
        proj1 = self.projetar_ponto(p1, cam_pos, R)
        proj2 = self.projetar_ponto(p2, cam_pos, R)
        if proj1 and proj2:
            cv2.line(img, (proj1[0], proj1[1]), (proj2[0], proj2[1]), cor, espessura, cv2.LINE_AA)

    def renderizar(self, twin: "DigitalTwinMini4Pro") -> np.ndarray:
        img = np.full((self.h, self.w, 3), (18, 24, 38), dtype=np.uint8)
        cam_pos, R = self._calcular_matriz_camera()

        # 1. Piso quadriculado 3D
        for g in np.arange(-1.0, 3.01, 0.5):
            cor_linha = (55, 68, 92) if abs(g) > 1e-4 else (90, 110, 145)
            self._linha_3d(img, np.array([g, -1.0, 0.0]), np.array([g, 3.0, 0.0]), cam_pos, R, cor_linha, 1)
            self._linha_3d(img, np.array([-1.0, g, 0.0]), np.array([3.0, g, 0.0]), cam_pos, R, cor_linha, 1)

        # Eixos de referência na origem (0,0,0)
        self._linha_3d(img, np.array([0, 0, 0]), np.array([0.45, 0, 0]), cam_pos, R, (60, 60, 230), 2)
        self._linha_3d(img, np.array([0, 0, 0]), np.array([0, 0.45, 0]), cam_pos, R, (60, 220, 60), 2)
        self._linha_3d(img, np.array([0, 0, 0]), np.array([0, 0, 0.45]), cam_pos, R, (240, 160, 60), 2)

        with twin._lock:
            rastro = list(twin.historico_pos)
            drone_pos = np.array([twin.x, twin.y, twin.z])
            drone_yaw = twin.yaw_deg
            objetos_copia = list(twin.objetos)
            bat = twin.battery_percent
            cen = twin.cenario_atual
            obs_on = twin.obstacle_avoidance
            crono_alvo_nome = twin.crono_alvo_ativo
            crono_tempo = twin.crono_tempo_continuo_s
            crono_detalhe = twin.crono_detalhe_texto
            historico_vertices = dict(twin.tempos_concluidos_vertices)
            historico_baloes = dict(twin.tempos_concluidos_baloes)

        # 2. Quadrado alvo do Projeto 1 (1,50 m x 1,50 m a 1,80 m de altura)
        z_q = 1.80
        vertices_q = [
            ("A", np.array([0.0, 0.0, z_q])),
            ("B", np.array([1.5, 0.0, z_q])),
            ("C", np.array([1.5, 1.5, z_q])),
            ("D", np.array([0.0, 1.5, z_q])),
        ]
        for i in range(4):
            nome_v, p_ini = vertices_q[i]
            p_fim = vertices_q[(i + 1) % 4][1]
            self._linha_3d(img, p_ini, p_fim, cam_pos, R, (71, 85, 105), 1)
            self._linha_3d(img, p_ini, np.array([p_ini[0], p_ini[1], 0.0]), cam_pos, R, (40, 50, 70), 1)

            proj_v = self.projetar_ponto(p_ini + np.array([0, 0, 0.08]), cam_pos, R)
            if proj_v:
                concluido = nome_v in historico_vertices
                cor_v = (74, 222, 128) if concluido else (148, 163, 184)
                label_v = f"{nome_v} [OK]" if concluido else nome_v
                cv2.putText(img, label_v, (proj_v[0] - 8, proj_v[1]), cv2.FONT_HERSHEY_SIMPLEX, 0.48, cor_v, 1)

        # 3. Rastro histórico 3D percorrido pelo drone
        if len(rastro) > 1:
            for i in range(1, len(rastro)):
                self._linha_3d(img, np.array(rastro[i - 1]), np.array(rastro[i]), cam_pos, R, (56, 189, 248), 2)

        # 4. Ordena objetos 3D e drone por profundidade (Painter's Algorithm)
        itens_3d = [("DRONE", drone_pos, None)]
        for obj in objetos_copia:
            if obj.visivel:
                itens_3d.append(("OBJ", np.array([obj.x, obj.y, obj.z]), obj))

        itens_3d.sort(key=lambda item: np.linalg.norm(item[1] - cam_pos), reverse=True)

        for tipo, pos_3d, obj in itens_3d:
            if tipo == "OBJ":
                p_chao = np.array([obj.x, obj.y, 0.0])
                proj_chao = self.projetar_ponto(p_chao, cam_pos, R)
                proj_obj = self.projetar_ponto(pos_3d, cam_pos, R)
                if proj_chao and proj_obj:
                    cv2.circle(img, (proj_chao[0], proj_chao[1]), 7, (12, 16, 26), -1)
                    cv2.line(img, (proj_chao[0], proj_chao[1]), (proj_obj[0], proj_obj[1]), (100, 116, 139), 1)

                    raio_tela = max(int((self.focal * obj.raio_m) / proj_obj[2]), 5)
                    if obj.eh_esfera:
                        cv2.circle(img, (proj_obj[0], proj_obj[1]), raio_tela, obj.cor_bgr, -1, cv2.LINE_AA)
                        cv2.circle(img, (proj_obj[0], proj_obj[1]), raio_tela, (255, 255, 255), 1, cv2.LINE_AA)
                        cv2.circle(
                            img,
                            (proj_obj[0] - raio_tela // 3, proj_obj[1] - raio_tela // 3),
                            max(raio_tela // 5, 2),
                            (255, 255, 255),
                            -1,
                        )
                    else:
                        cv2.rectangle(
                            img,
                            (proj_obj[0] - raio_tela, proj_obj[1] - raio_tela),
                            (proj_obj[0] + raio_tela, proj_obj[1] + raio_tela),
                            obj.cor_bgr,
                            -1,
                        )
                    tag_obj = f"{obj.cor_nome} [OK]" if obj.nome in historico_baloes else obj.cor_nome
                    cv2.putText(
                        img,
                        tag_obj,
                        (proj_obj[0] + raio_tela + 4, proj_obj[1] + 4),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.45,
                        (74, 222, 128) if obj.nome in historico_baloes else (226, 232, 240),
                        1,
                    )

            elif tipo == "DRONE":
                p_chao_d = np.array([drone_pos[0], drone_pos[1], 0.0])
                proj_chao_d = self.projetar_ponto(p_chao_d, cam_pos, R)
                proj_d = self.projetar_ponto(drone_pos, cam_pos, R)
                if proj_chao_d and proj_d:
                    cv2.circle(img, (proj_chao_d[0], proj_chao_d[1]), 9, (10, 15, 25), -1)
                    self._linha_3d(img, p_chao_d, drone_pos, cam_pos, R, (56, 189, 248), 1)

                yaw_rad = math.radians(drone_yaw)
                c, s = math.cos(yaw_rad), math.sin(yaw_rad)
                rot_z = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])

                bracos_locais = [
                    np.array([0.13, 0.15, 0.0]),
                    np.array([0.13, -0.15, 0.0]),
                    np.array([-0.13, 0.15, 0.0]),
                    np.array([-0.13, -0.15, 0.0]),
                ]
                for b_loc in bracos_locais:
                    p_motor = drone_pos + (rot_z @ b_loc)
                    self._linha_3d(img, drone_pos, p_motor, cam_pos, R, (226, 232, 240), 2)
                    proj_m = self.projetar_ponto(p_motor, cam_pos, R)
                    if proj_m:
                        r_helice = max(int((self.focal * 0.075) / proj_m[2]), 4)
                        cv2.circle(img, (proj_m[0], proj_m[1]), r_helice, (56, 189, 248), 1, cv2.LINE_AA)

                p_frente = drone_pos + (rot_z @ np.array([0.28, 0.0, 0.0]))
                self._linha_3d(img, drone_pos, p_frente, cam_pos, R, (34, 197, 94), 3)

        # 5. HUD Superior de Telemetria
        cv2.rectangle(img, (0, 0), (self.w, 112), (12, 18, 30), -1)
        cv2.putText(img, f"VISAO EXTERNA 3D | CENARIO {cen}", (14, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.60, (255, 255, 255), 2)
        cv2.putText(
            img,
            f"Pos 3D: ({drone_pos[0]:.2f}, {drone_pos[1]:.2f}, {drone_pos[2]:.2f}) m | Yaw: {drone_yaw:.1f} deg",
            (14, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            (56, 189, 248),
            1,
        )
        cv2.putText(
            img,
            f"Bateria: {bat:.0f}% | Sensor Obstaculo: {'ATIVO' if obs_on else 'OFF (<5cm)'}",
            (14, 74),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.50,
            (74, 222, 128),
            1,
        )
        cv2.putText(
            img,
            "Cam 3D: [W/A/S/D] Orbitar | [+/-] Zoom | [1/2/3] Cenarios | [O] Oclusao | [B] Bat | [R] Reset",
            (14, 98),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.39,
            (148, 163, 184),
            1,
        )

        # 6. Painel Inferior: CRONÔMETRO DE PERMANÊNCIA (VÉRTICES E BALÕES)
        cv2.rectangle(img, (0, self.h - 115), (self.w, self.h), (12, 18, 30), -1)
        cv2.line(img, (0, self.h - 115), (self.w, self.h - 115), (56, 189, 248), 2)

        if crono_alvo_nome:
            cor_timer = (74, 222, 128) if crono_tempo >= 60.0 else (250, 204, 21)
            cv2.putText(
                img,
                f"CRONOMETRO ATIVO [{crono_alvo_nome}]: {crono_tempo:05.1f} s / 60.0 s",
                (14, self.h - 82),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                cor_timer,
                2,
            )
            # Barra de progresso visual de 0 a 60s
            progresso = min(1.0, crono_tempo / 60.0)
            cv2.rectangle(img, (14, self.h - 68), (self.w - 14, self.h - 52), (30, 41, 59), -1)
            cv2.rectangle(img, (14, self.h - 68), (14 + int((self.w - 28) * progresso), self.h - 52), cor_timer, -1)
        else:
            cv2.putText(
                img,
                "CRONOMETRO: Aguardando estabilizacao em vertice ou balao (<= 5 cm)...",
                (14, self.h - 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.50,
                (148, 163, 184),
                1,
            )

        resumo_v = " ".join([f"{k}:{v:.0f}s" for k, v in historico_vertices.items()]) or "nenhum"
        resumo_b = " ".join([f"{k}:{v:.0f}s" for k, v in historico_baloes.items()]) or "nenhum"
        cv2.putText(
            img,
            f"Concluidos (>=60s) -> Vertices: [{resumo_v}] | Baloes: [{resumo_b}]",
            (14, self.h - 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.44,
            (203, 213, 225),
            1,
        )
        if crono_detalhe:
            cv2.putText(img, crono_detalhe, (14, self.h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (56, 189, 248), 1)

        return img


class DigitalTwinMini4Pro:
    def __init__(self, cfg: Dict):
        self.cfg = cfg
        meta = cfg.get("metadados", {})
        random.seed(meta.get("semente_aleatoria", 42))
        np.random.seed(meta.get("semente_aleatoria", 42))

        # Lê parâmetros diretamente da estrutura do config_missao.json
        p1 = cfg["projeto_1_familiarizacao"]
        self.vertices_p1 = p1["vertices_locais_m"]
        tol_p1 = p1["tolerancias_aprovadas"]
        self.tol_xy = float(tol_p1["posicao_horizontal_xy_m"])
        self.tol_z = float(tol_p1["altura_z_m"])
        self.vel_max_pairado = float(tol_p1["velocidade_max_pairado_ms"])

        p2 = cfg["projeto_2_missao_baloes"]
        hsv_cfg = p2["percepcao_cores_hsv"]
        res_w, _ = hsv_cfg["resolucao_camera"]
        fov_rad = math.radians(float(hsv_cfg["fov_horizontal_graus"]))
        self.focal_x = (res_w / 2.0) / math.tan(fov_rad / 2.0)
        self.offset_helice = 0.115

        cenario_sim = cfg.get("simulacao", {}).get("cenario_baloes", [])
        self.raio_balao_padrao = float(cenario_sim[0]["raio_m"]) if cenario_sim else 0.14
        self.cores_alvo_set = {k.lower() for k, v in hsv_cfg["cores_alvo"].items() if v.get("habilitado", True)}

        # Estado físico
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.yaw_deg = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.vz = 0.0
        self.yaw_rate = 0.0

        self.cmd_vx = 0.0
        self.cmd_vy = 0.0
        self.cmd_vz = 0.0
        self.cmd_yaw_rate = 0.0

        self.is_flying = False
        self.virtual_stick = False
        self.obstacle_avoidance = True
        self.battery_percent = 95.0
        self.ruido_ativo = True
        self.cenario_atual = 2
        self.historico_pos: List[Tuple[float, float, float]] = []
        self._ultimo_registro_rastro = 0.0

        # Estado do Cronômetro Independente do Simulador
        self.crono_alvo_ativo: Optional[str] = None
        self.crono_inicio_ts: Optional[float] = None
        self.crono_tempo_continuo_s: float = 0.0
        self.crono_detalhe_texto: str = ""
        self.tempos_concluidos_vertices: Dict[str, float] = {}
        self.tempos_concluidos_baloes: Dict[str, float] = {}

        self.img_w = 640
        self.img_h = 720
        self.frame_jpeg: bytes = b""
        self._lock = threading.Lock()

        self.objetos: List[ObjetoCena3D] = []
        self.carregar_cenario(2)

    def carregar_cenario(self, num_cenario: int):
        with self._lock:
            self.cenario_atual = num_cenario
            r = self.raio_balao_padrao
            if num_cenario == 1:
                self.objetos = [
                    ObjetoCena3D("Balao_1", "vermelho", (20, 20, 235), 2.0, 0.0, 1.50, r, True, True),
                ]
            elif num_cenario == 2:
                self.objetos = [
                    ObjetoCena3D("Balao_1", "vermelho", (20, 20, 235), 1.9, 0.35, 1.50, r, True, True),
                    ObjetoCena3D("Balao_2", "azul", (235, 90, 20), 0.2, 2.1, 1.50, r, True, True),
                    ObjetoCena3D("Proibido", "amarelo", (15, 225, 240), 1.6, -0.75, 1.50, r, True, True),
                    ObjetoCena3D("Caixa", "vermelho", (20, 20, 235), 1.8, -1.4, 1.50, 0.16, False, True),
                ]
            elif num_cenario == 3:
                self.objetos = [
                    ObjetoCena3D("Proibido", "amarelo", (15, 225, 240), 1.8, 0.2, 1.50, r, True, True),
                ]
            print(f"[SIMULADOR 3D] Cenario {num_cenario} carregado.")

    def resetar_drone(self):
        with self._lock:
            self.x = self.y = self.z = self.yaw_deg = 0.0
            self.vx = self.vy = self.vz = self.yaw_rate = 0.0
            self.cmd_vx = self.cmd_vy = self.cmd_vz = self.cmd_yaw_rate = 0.0
            self.is_flying = False
            self.virtual_stick = False
            self.battery_percent = 95.0
            self.historico_pos.clear()
            self.crono_alvo_ativo = None
            self.crono_inicio_ts = None
            self.crono_tempo_continuo_s = 0.0
            self.crono_detalhe_texto = ""
            self.tempos_concluidos_vertices.clear()
            self.tempos_concluidos_baloes.clear()
            for obj in self.objetos:
                obj.visivel = True
        print("[SIMULADOR 3D] Drone e cronometros resetados.")

    def processar_comando(self, data: Dict):
        cmd = data.get("cmd", "")
        with self._lock:
            if cmd == "TAKEOFF":
                self.is_flying = True
                if self.z < 0.2:
                    self.z = 1.20
                print("[SIMULADOR 3D] TAKEOFF executado.")
            elif cmd == "LAND":
                self.is_flying = False
                self.virtual_stick = False
                self.z = 0.0
                self.vx = self.vy = self.vz = self.yaw_rate = 0.0
                self.cmd_vx = self.cmd_vy = self.cmd_vz = self.cmd_yaw_rate = 0.0
                print("[SIMULADOR 3D] LAND executado.")
            elif cmd == "ENABLE_VIRTUAL_STICK":
                self.virtual_stick = True
            elif cmd == "DISABLE_VIRTUAL_STICK":
                self.virtual_stick = False
                self.cmd_vx = self.cmd_vy = self.cmd_vz = self.cmd_yaw_rate = 0.0
            elif cmd == "SET_VELOCITY":
                self.cmd_vx = float(data.get("vx", 0.0))
                self.cmd_vy = float(data.get("vy", 0.0))
                self.cmd_vz = float(data.get("vz", 0.0))
                self.cmd_yaw_rate = float(data.get("yaw_rate", 0.0))
            elif cmd == "SET_OBSTACLE_AVOIDANCE":
                self.obstacle_avoidance = bool(data.get("enable", True))

    def _atualizar_cronometro_interno(self, agora: float):
        """Monitora em tempo real se o drone está estabilizado em algum vértice (P03) ou balão <= 5 cm (R04)."""
        if not self.is_flying:
            self.crono_alvo_ativo = None
            self.crono_inicio_ts = None
            self.crono_tempo_continuo_s = 0.0
            self.crono_detalhe_texto = ""
            return

        vel_h = math.hypot(self.vx, self.vy)
        alvo_detectado = None
        detalhe = ""

        # 1. Verifica proximidade a algum balão-alvo (0 < d_livre <= 5 cm) à frente do drone
        yaw_rad = math.radians(self.yaw_deg)
        cos_y, sin_y = math.cos(yaw_rad), math.sin(yaw_rad)
        for obj in self.objetos:
            if not obj.visivel or not obj.eh_esfera or obj.cor_nome.lower() not in self.cores_alvo_set:
                continue
            dx = obj.x - self.x
            dy = obj.y - self.y
            dz = obj.z - self.z
            z_cam = dx * cos_y + dy * sin_y
            x_cam = -dx * sin_y + dy * cos_y
            d_livre = z_cam - obj.raio_m - self.offset_helice
            if 0.0 < d_livre <= 0.05 and abs(x_cam) <= 0.12 and abs(dz) <= 0.15:
                alvo_detectado = obj.nome
                detalhe = f"Distancia livre real ate helices: {d_livre*100:.2f} cm (Meta: <= 5.0 cm)"
                break

        # 2. Se não estiver em um balão, verifica se está estabilizado em um vértice A, B, C ou D (Projeto 1)
        if alvo_detectado is None and vel_h <= self.vel_max_pairado:
            for nome_v, (vx_alvo, vy_alvo, vz_alvo) in self.vertices_p1.items():
                err_xy = math.hypot(self.x - vx_alvo, self.y - vy_alvo)
                err_z = abs(self.z - vz_alvo)
                if err_xy <= self.tol_xy and err_z <= self.tol_z:
                    alvo_detectado = f"Vertice_{nome_v}"
                    detalhe = f"Erro XY: {err_xy*100:.1f} cm | Erro Z: {err_z*100:.1f} cm | Vel: {vel_h:.3f} m/s"
                    break

        # Atualiza contagem contínua
        if alvo_detectado is not None:
            if self.crono_alvo_ativo != alvo_detectado:
                self.crono_alvo_ativo = alvo_detectado
                self.crono_inicio_ts = agora
                self.crono_tempo_continuo_s = 0.0
            else:
                self.crono_tempo_continuo_s = agora - self.crono_inicio_ts
                if self.crono_tempo_continuo_s >= 60.0:
                    if alvo_detectado.startswith("Vertice_"):
                        letra = alvo_detectado.split("_")[1]
                        self.tempos_concluidos_vertices[letra] = self.crono_tempo_continuo_s
                    else:
                        self.tempos_concluidos_baloes[alvo_detectado] = self.crono_tempo_continuo_s
            self.crono_detalhe_texto = detalhe
        else:
            self.crono_alvo_ativo = None
            self.crono_inicio_ts = None
            self.crono_tempo_continuo_s = 0.0
            self.crono_detalhe_texto = ""

    def passo_fisica(self, dt: float):
        with self._lock:
            agora = time.monotonic()
            if not self.is_flying:
                self._atualizar_cronometro_interno(agora)
                return

            alpha = min(1.0, dt / 0.12)
            ruido_v = random.gauss(0.0, 0.008) if self.ruido_ativo else 0.0
            ruido_y = random.gauss(0.0, 0.008) if self.ruido_ativo else 0.0

            if self.virtual_stick:
                self.vx += alpha * (self.cmd_vx - self.vx) + ruido_v
                self.vy += alpha * (self.cmd_vy - self.vy) + ruido_y
                self.vz += alpha * (self.cmd_vz - self.vz)
                self.yaw_rate += alpha * (self.cmd_yaw_rate - self.yaw_rate)
            else:
                self.vx *= (1.0 - alpha)
                self.vy *= (1.0 - alpha)
                self.vz *= (1.0 - alpha)
                self.yaw_rate *= (1.0 - alpha)

            self.yaw_deg = (self.yaw_deg + self.yaw_rate * dt + 180.0) % 360.0 - 180.0
            yaw_rad = math.radians(self.yaw_deg)

            vx_mundo = self.vx * math.cos(yaw_rad) - self.vy * math.sin(yaw_rad)
            vy_mundo = self.vx * math.sin(yaw_rad) + self.vy * math.cos(yaw_rad)

            self.x += vx_mundo * dt
            self.y += vy_mundo * dt
            self.z = max(0.0, self.z + self.vz * dt)
            self.battery_percent = max(0.0, self.battery_percent - 0.04 * dt)

            self._atualizar_cronometro_interno(agora)

            if agora - self._ultimo_registro_rastro > 0.25:
                self.historico_pos.append((self.x, self.y, self.z))
                if len(self.historico_pos) > 350:
                    self.historico_pos.pop(0)
                self._ultimo_registro_rastro = agora

    def renderizar_camera_drone(self) -> np.ndarray:
        """Renderiza a visão embarcada da câmera frontal (modelo Pinhole 3D -> 2D)."""
        img = np.full((self.img_h, self.img_w, 3), (218, 224, 230), dtype=np.uint8)
        horizonte_y = int(self.img_h * 0.52 + (self.z - 1.5) * 90)
        horizonte_y = max(0, min(self.img_h, horizonte_y))
        cv2.rectangle(img, (0, horizonte_y), (self.img_w, self.img_h), (168, 176, 185), -1)
        cv2.line(img, (0, horizonte_y), (self.img_w, horizonte_y), (130, 138, 148), 2)

        escala_f = self.img_w / 1280.0
        f_efetiva = self.focal_x * escala_f

        with self._lock:
            yaw_rad = math.radians(self.yaw_deg)
            cos_y, sin_y = math.cos(yaw_rad), math.sin(yaw_rad)

            visiveis = []
            for obj in self.objetos:
                if not obj.visivel:
                    continue
                dx = obj.x - self.x
                dy = obj.y - self.y
                dz = obj.z - self.z

                z_cam = dx * cos_y + dy * sin_y
                x_cam = -dx * sin_y + dy * cos_y
                y_cam = -dz

                if z_cam > 0.14:
                    visiveis.append((z_cam, x_cam, y_cam, obj))

            visiveis.sort(key=lambda item: item[0], reverse=True)

            for z_cam, x_cam, y_cam, obj in visiveis:
                u = int((self.img_w / 2.0) + (f_efetiva * x_cam) / z_cam)
                v = int((self.img_h / 2.0) + (f_efetiva * y_cam) / z_cam)
                raio_px = int((f_efetiva * obj.raio_m) / z_cam)

                if -raio_px <= u <= self.img_w + raio_px and -raio_px <= v <= self.img_h + raio_px:
                    if obj.eh_esfera:
                        cv2.circle(img, (u, v), max(raio_px, 2), obj.cor_bgr, -1, cv2.LINE_AA)
                        cv2.circle(
                            img,
                            (u - raio_px // 3, v - raio_px // 3),
                            max(raio_px // 6, 1),
                            (255, 255, 255),
                            -1,
                        )
                    else:
                        cv2.rectangle(img, (u - raio_px, v - raio_px), (u + raio_px, v + raio_px), obj.cor_bgr, -1)

        _, jpeg = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        with self._lock:
            self.frame_jpeg = jpeg.tobytes()

        cv2.putText(img, "CAMERA FRONTAL DJI MINI 4 PRO (:8081)", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 41, 59), 2)
        return img

    def get_telemetria_dict(self) -> Dict:
        with self._lock:
            return {
                "timestamp_ms": int(time.time() * 1000),
                "connected": True,
                "is_flying": self.is_flying,
                "virtual_stick": self.virtual_stick,
                "altitude_m": round(self.z, 4),
                "vx_ms": round(self.vx, 4),
                "vy_ms": round(self.vy, 4),
                "vz_ms": round(self.vz, 4),
                "yaw_deg": round(self.yaw_deg, 2),
                "battery_percent": int(round(self.battery_percent)),
            }


def iniciar_servidor_mjpeg(twin: DigitalTwinMini4Pro, port: int = 8081):
    class MjpegHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=--boundary")
            self.end_headers()
            try:
                while True:
                    frame = twin.frame_jpeg
                    if frame:
                        self.wfile.write(b"--boundary\r\n")
                        self.wfile.write(b"Content-Type: image/jpeg\r\n")
                        self.wfile.write(f"Content-Length: {len(frame)}\r\n\r\n".encode())
                        self.wfile.write(frame)
                        self.wfile.write(b"\r\n")
                    time.sleep(0.05)
            except Exception:
                pass

        def log_message(self, format, *args):
            pass

    server = ThreadingHTTPServer(("0.0.0.0", port), MjpegHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def iniciar_servidor_ws(twin: DigitalTwinMini4Pro, port: int = 8080):
    clientes: Set = set()

    async def handler(websocket):
        clientes.add(websocket)
        print("[SIMULADOR 3D] Cliente Python conectado!")
        try:
            async for message in websocket:
                twin.processar_comando(json.loads(message))
        except Exception:
            pass
        finally:
            clientes.discard(websocket)
            twin.processar_comando({"cmd": "SET_VELOCITY", "vx": 0.0, "vy": 0.0, "vz": 0.0, "yaw_rate": 0.0})

    async def broadcast_loop():
        while True:
            if clientes:
                payload = json.dumps(twin.get_telemetria_dict())
                await asyncio.gather(*(c.send(payload) for c in list(clientes)), return_exceptions=True)
            await asyncio.sleep(0.05)

    async def main_ws():
        async with websockets.serve(handler, "0.0.0.0", port):
            await broadcast_loop()

    threading.Thread(target=lambda: asyncio.run(main_ws()), daemon=True).start()


def executar_simulador():
    cfg = carregar_e_validar_config("config_missao.json")
    twin = DigitalTwinMini4Pro(cfg)
    render_3d = RenderizadorSala3D(largura=640, altura=720)

    iniciar_servidor_mjpeg(twin, 8081)
    iniciar_servidor_ws(twin, 8080)

    print("[SIMULADOR 3D] Pronto! WebSocket em ws://127.0.0.1:8080 | MJPEG em http://127.0.0.1:8081/stream.mjpg")

    ultimo_t = time.monotonic()
    while True:
        agora = time.monotonic()
        dt = agora - ultimo_t
        ultimo_t = agora

        twin.passo_fisica(dt)
        img_drone = twin.renderizar_camera_drone()
        img_sala_3d = render_3d.renderizar(twin)

        tela = np.hstack([img_drone, img_sala_3d])
        cv2.imshow("PSI3442 - Digital Twin 3D (Camera Embarcada + Sala 3D)", tela)

        tecla = cv2.waitKey(30) & 0xFF
        if tecla == ord("q"):
            break
        elif tecla == ord("a"):
            render_3d.azimute_deg -= 5.0
        elif tecla == ord("d"):
            render_3d.azimute_deg += 5.0
        elif tecla == ord("w"):
            render_3d.elevacao_deg = min(80.0, render_3d.elevacao_deg + 4.0)
        elif tecla == ord("s"):
            render_3d.elevacao_deg = max(5.0, render_3d.elevacao_deg - 4.0)
        elif tecla in (ord("+"), ord("=")):
            render_3d.dist_cam = max(2.2, render_3d.dist_cam - 0.35)
        elif tecla == ord("-"):
            render_3d.dist_cam = min(10.0, render_3d.dist_cam + 0.35)
        elif tecla == ord("1"):
            twin.carregar_cenario(1)
        elif tecla == ord("2"):
            twin.carregar_cenario(2)
        elif tecla == ord("3"):
            twin.carregar_cenario(3)
        elif tecla == ord("o"):
            with twin._lock:
                for obj in twin.objetos:
                    obj.visivel = not obj.visivel
        elif tecla == ord("b"):
            with twin._lock:
                twin.battery_percent = 15.0
        elif tecla == ord("r"):
            twin.resetar_drone()

    cv2.destroyAllWindows()


if __name__ == "__main__":
    executar_simulador()