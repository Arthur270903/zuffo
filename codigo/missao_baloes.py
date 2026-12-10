import math
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from config_loader import carregar_e_validar_config
from drone_interface import DJIAdapterClient

# USE "127.0.0.1" PARA O SIMULADOR 3D OU TROQUE PELO IP DO CELULAR NO VOO REAL
IP_CELULAR = "192.168.15.91"


@dataclass
class BalaoDetectado:
    cor: str
    eh_alvo: bool
    centro_x: int
    centro_y: int
    diametro_px: float
    area_px: float
    circularidade: float
    distancia_livre_m: float
    bbox: Tuple[int, int, int, int]
    ja_concluido: bool = False


def limitar(valor: float, minimo: float, maximo: float) -> float:
    return max(minimo, min(maximo, valor))


class DetectorBaloes:
    def __init__(self, config: Dict[str, Any]):
        p2 = config["projeto_2_missao_baloes"]
        visao = p2["percepcao_cores_hsv"]

        self.cores_alvo_dict = {
            k.lower(): v for k, v in visao["cores_alvo"].items() if v.get("habilitado", True)
        }
        self.cores_nao_alvo_dict = {
            k.lower(): v for k, v in visao["cores_nao_alvo"].items()
        }
        self.area_min_px = float(visao["area_minima_contorno_px"])
        self.circ_min = float(visao["circularidade_minima"])

        # Calcula distância focal horizontal f_x a partir do FOV (82.1°) e resolução (1280 px) do JSON
        res_w, _ = visao["resolucao_camera"]
        fov_rad = math.radians(float(visao["fov_horizontal_graus"]))
        self.focal_x_px = (res_w / 2.0) / math.tan(fov_rad / 2.0)

        # Raio médio da bexiga e deslocamento câmera -> ponta das hélices desdobradas (R04/R05)
        cenario_sim = config.get("simulacao", {}).get("cenario_baloes", [])
        self.raio_balao_m = float(cenario_sim[0]["raio_m"]) if cenario_sim else 0.14
        self.diametro_balao_m = self.raio_balao_m * 2.0
        self.offset_camera_helice_m = 0.115

    def _criar_mascara_cor(self, hsv_img: np.ndarray, defini: Dict[str, Any]) -> np.ndarray:
        mascara_total = np.zeros(hsv_img.shape[:2], dtype=np.uint8)
        for idx in (1, 2):
            k_min, k_max = f"faixa_{idx}_min", f"faixa_{idx}_max"
            if k_min in defini and k_max in defini:
                lower = np.array(defini[k_min], dtype=np.uint8)
                upper = np.array(defini[k_max], dtype=np.uint8)
                mascara_total = cv2.bitwise_or(mascara_total, cv2.inRange(hsv_img, lower, upper))

        # Limpeza morfológica para remover ruído de fundo
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mascara_total = cv2.morphologyEx(mascara_total, cv2.MORPH_OPEN, kernel)
        mascara_total = cv2.morphologyEx(mascara_total, cv2.MORPH_CLOSE, kernel)
        return mascara_total

    def detectar(self, frame_bgr: np.ndarray) -> List[BalaoDetectado]:
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        resultados: List[BalaoDetectado] = []

        todas_cores = (
            [(c, d, True) for c, d in self.cores_alvo_dict.items()]
            + [(c, d, False) for c, d in self.cores_nao_alvo_dict.items()]
        )

        for nome_cor, defini, eh_alvo in todas_cores:
            mascara = self._criar_mascara_cor(hsv, defini)
            contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            for cnt in contornos:
                area = cv2.contourArea(cnt)
                if area < self.area_min_px:
                    continue

                perimetro = cv2.arcLength(cnt, True)
                if perimetro <= 0:
                    continue

                # 1. Circularidade (Quadrado <= 0.785; Círculo >= 0.85)
                circularidade = (4.0 * math.pi * area) / (perimetro * perimetro)
                if circularidade < max(self.circ_min, 0.83):
                    continue

                # 2. Razão de aspecto e preenchimento do círculo envolvente
                x, y, w, h = cv2.boundingRect(cnt)
                aspect_ratio = float(w) / max(float(h), 1.0)
                if not (0.80 <= aspect_ratio <= 1.25):
                    continue

                (cx, cy), raio_px = cv2.minEnclosingCircle(cnt)
                area_circulo_px = math.pi * (raio_px ** 2)
                if area_circulo_px > 0 and (area / area_circulo_px) < 0.75:
                    continue

                diametro_px = max(2.0 * raio_px, 1.0)

                # Ajusta f_x proporcionalmente caso o frame recebido tenha largura diferente de 1280 px
                escala_w = frame_bgr.shape[1] / 1280.0
                f_efetivo = self.focal_x_px * escala_w

                # Modelo Pinhole: distância da câmera até o centro geométrico da esfera
                z_centro_m = (f_efetivo * self.diametro_balao_m) / diametro_px
                # Distância livre entre a superfície frontal do balão e o envelope das hélices
                dist_livre_m = z_centro_m - self.raio_balao_m - self.offset_camera_helice_m

                resultados.append(
                    BalaoDetectado(
                        cor=nome_cor,
                        eh_alvo=eh_alvo,
                        centro_x=int(cx),
                        centro_y=int(cy),
                        diametro_px=diametro_px,
                        area_px=area,
                        circularidade=circularidade,
                        distancia_livre_m=dist_livre_m,
                        bbox=(x, y, w, h),
                        ja_concluido=False,
                    )
                )

        # Ordena do mais próximo para o mais distante
        resultados.sort(key=lambda b: b.distancia_livre_m)
        return resultados


class GerenciadorAlvosConcluidos:
    """Evita revisitar o mesmo balão já concluído usando posição estimada e azimute (R03/R06)."""

    def __init__(self, raio_exclusao_m: float = 0.60):
        self.raio_exclusao_m = raio_exclusao_m
        self.alvos_registrados: List[Tuple[float, float, str]] = []

    def registrar_concluido(self, pos_x: float, pos_y: float, yaw_deg: float, dist_m: float, cor: str):
        yaw_rad = math.radians(yaw_deg)
        alvo_x = pos_x + dist_m * math.cos(yaw_rad)
        alvo_y = pos_y + dist_m * math.sin(yaw_rad)
        self.alvos_registrados.append((alvo_x, alvo_y, cor))

    def ja_foi_concluido(self, pos_x: float, pos_y: float, yaw_deg: float, dist_m: float) -> bool:
        yaw_rad = math.radians(yaw_deg)
        cand_x = pos_x + dist_m * math.cos(yaw_rad)
        cand_y = pos_y + dist_m * math.sin(yaw_rad)
        for ax, ay, _ in self.alvos_registrados:
            if math.hypot(cand_x - ax, cand_y - ay) <= self.raio_exclusao_m:
                return True
        return False


def desenhar_painel_observabilidade(
    frame: np.ndarray,
    deteccoes: List[BalaoDetectado],
    estado: str,
    tempo_pairado: float,
    tempo_alvo_s: float,
    alvos_concluidos: int,
    telemetria: Dict[str, Any],
    alerta: str = "",
) -> np.ndarray:
    painel = frame.copy()
    h, w, _ = painel.shape

    # Desenha caixas nos balões detectados diferenciando Pendente, Concluído e Não-Alvo (R02 / R08)
    for b in deteccoes:
        x, y, bw, bh = b.bbox
        if b.ja_concluido:
            cor_bgr = (255, 200, 0)  # Ciano para balão já neutralizado
            tipo_txt = "CONCLUIDO"
        elif b.eh_alvo:
            cor_bgr = (0, 255, 0)    # Verde para alvo ativo/pendente
            tipo_txt = "ALVO"
        else:
            cor_bgr = (0, 0, 255)    # Vermelho para cor proibida
            tipo_txt = "IGNORAR"

        cv2.rectangle(painel, (x, y), (x + bw, y + bh), cor_bgr, 2)
        cv2.circle(painel, (b.centro_x, b.centro_y), 4, cor_bgr, -1)
        label = f"{tipo_txt} ({b.cor}) d={b.distancia_livre_m*100:.1f}cm"
        cv2.putText(painel, label, (x, max(y - 8, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, cor_bgr, 2)

    # Mira central da câmera
    cv2.line(painel, (w // 2 - 20, h // 2), (w // 2 + 20, h // 2), (255, 255, 0), 1)
    cv2.line(painel, (w // 2, h // 2 - 20), (w // 2, h // 2 + 20), (255, 255, 0), 1)

    # Barra superior de telemetria e estado
    cv2.rectangle(painel, (0, 0), (w, 85), (15, 23, 42), -1)
    linha1 = f"ESTADO: {estado} | Alvos Concluidos: {alvos_concluidos} | Bat: {telemetria.get('battery_percent', 0)}%"
    linha2 = f"Alt: {telemetria.get('altitude_m', 0.0):.2f}m | Timer 60s: {tempo_pairado:.1f} / {tempo_alvo_s:.0f}s"
    cv2.putText(painel, linha1, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.putText(painel, linha2, (10, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (56, 189, 248), 2)

    if alerta:
        cv2.rectangle(painel, (0, h - 40), (w, h), (0, 0, 180), -1)
        cv2.putText(painel, f"ALERTA: {alerta}", (10, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    return painel


def executar_missao_2():
    cfg = carregar_e_validar_config("config_missao.json")
    p2 = cfg["projeto_2_missao_baloes"]
    aprox = p2["aproximacao_e_permanencia"]
    falhas = p2["tratamento_falhas"]
    obs_cfg = cfg["observabilidade_e_logs"]

    # Parâmetros configuráveis alinhados com config_missao.json (R01, R04, R06, R07)
    d_min_m = float(aprox["distancia_minima_m"])
    d_max_m = float(aprox["distancia_maxima_m"])
    d_alvo_m = (d_min_m + d_max_m) / 2.0  # Centro da faixa segura (~0.0275 m = 2.75 cm)
    tempo_perm_alvo_s = float(aprox["tempo_permanencia_alvo_s"])
    dist_afastamento_m = float(aprox["distancia_afastamento_pos_conclusao_m"])
    alt_busca_m = 1.50

    timeout_busca_s = float(falhas["timeout_busca_sem_alvos_s"])
    timeout_perda_det_s = float(falhas["timeout_perda_deteccao_s"])
    timeout_com_ms = float(falhas["timeout_perda_comunicacao_ms"])
    bat_minima = int(falhas["bateria_minima_retorno_percent"])
    exibir_janela = bool(obs_cfg.get("salvar_frames_anotados", True))

    detector = DetectorBaloes(cfg)
    gerenciador_alvos = GerenciadorAlvosConcluidos(raio_exclusao_m=0.60)
    drone = DJIAdapterClient(IP_CELULAR, cfg, nome_missao="projeto2_baloes")
    drone.conectar(abrir_video=True)

    print("[MISSAO 2] Aguardando conexao com DJI Mini 4 Pro e stream de video...")
    while not drone.telemetria.get("connected", False):
        time.sleep(0.2)

    drone.zerar_odometria_local()
    cores_habilitadas = list(detector.cores_alvo_dict.keys())
    drone.registrar_log("INICIO", "MISSAO_2_INICIADA", detalhe=f"Cores alvo={cores_habilitadas}")

    estado = "DECOLAGEM"
    inicio_estado = time.monotonic()
    inicio_pairado: Optional[float] = None
    ultimo_visto_ts = time.monotonic()
    sensor_obstaculo_ativo = True
    alerta_atual = ""
    dt_ciclo = 0.05  # 20 Hz

    try:
        drone.enviar_comando("TAKEOFF")
        drone.registrar_log(estado, "CMD_TAKEOFF_ENVIADO")
        time.sleep(3.5)
        drone.enviar_comando("ENABLE_VIRTUAL_STICK")
        time.sleep(0.5)

        while True:
            t_agora = time.monotonic()
            tempo_no_estado = t_agora - inicio_estado

            # --- SUPERVISÃO GLOBAL DE FALHAS (R07) ---
            if not drone.ws_conectado or drone.tempo_sem_telemetria_ms() > timeout_com_ms:
                estado = "FALHA_COMUNICACAO"
                drone.registrar_log(estado, "PERDA_COMUNICACAO", detalhe="Timeout WebSocket")
                drone.enviar_comando("LAND")
                break

            bat = drone.telemetria.get("battery_percent", 100)
            if bat > 0 and bat <= bat_minima and estado not in ("RETORNO_E_POUSO", "CONCLUIDO"):
                estado = "FALHA_BATERIA"
                alerta_atual = f"BATERIA BAIXA ({bat}%) -> POUSANDO"
                drone.registrar_log(estado, "BATERIA_BAIXA", detalhe=alerta_atual)
                drone.enviar_comando("LAND")
                break

            # Captura e processa imagem da câmera
            frame = drone.get_frame()
            deteccoes: List[BalaoDetectado] = []
            alvos_validos: List[BalaoDetectado] = []
            img_w, img_h = 1280, 720

            if frame is not None:
                img_h, img_w, _ = frame.shape
                deteccoes = detector.detectar(frame)
                yaw_rel = drone.get_yaw_relativo_deg()

                for b in deteccoes:
                    if b.eh_alvo:
                        if gerenciador_alvos.ja_foi_concluido(
                            drone.pos_x, drone.pos_y, yaw_rel, b.distancia_livre_m
                        ):
                            b.ja_concluido = True
                        else:
                            alvos_validos.append(b)

            tempo_pairado_atual = (t_agora - inicio_pairado) if inicio_pairado is not None else 0.0

            # --- MÁQUINA DE ESTADOS DA MISSÃO 2 ---
            if estado == "DECOLAGEM":
                erro_z = alt_busca_m - drone.pos_z
                vz_cmd = limitar(0.9 * erro_z, -0.4, 0.5)
                drone.enviar_velocidade(0.0, 0.0, vz_cmd, 0.0)

                if abs(erro_z) <= 0.12:
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    estado = "BUSCA_ALVO"
                    inicio_estado = t_agora
                    drone.registrar_log(estado, "INICIANDO_VARREDURA", detalhe="Buscando baloes alvo")

            elif estado == "BUSCA_ALVO":
                # Reativa desvio de obstáculos durante a rotação de busca por segurança
                if not sensor_obstaculo_ativo:
                    drone.enviar_comando("SET_OBSTACLE_AVOIDANCE", enable=True)
                    sensor_obstaculo_ativo = True

                if alvos_validos:
                    alvo = alvos_validos[0]
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    estado = "APROXIMACAO_FINA"
                    inicio_estado = t_agora
                    ultimo_visto_ts = t_agora
                    alerta_atual = ""
                    drone.registrar_log(
                        estado,
                        "ALVO_DETECTADO",
                        detalhe=f"Cor={alvo.cor}, dist={alvo.distancia_livre_m:.3f}m",
                    )
                else:
                    # Gira suavemente para varrer o ambiente
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 18.0)
                    if tempo_no_estado > timeout_busca_s:
                        # Nenhum novo balão encontrado -> encerra missão e pousa (R06/R07)
                        estado = "RETORNO_E_POUSO"
                        inicio_estado = t_agora
                        alerta_atual = "NENHUM NOVO ALVO ENCONTRADO"
                        drone.registrar_log(
                            estado,
                            "BUSCA_ENCERRADA",
                            detalhe=f"Total concluidos={len(gerenciador_alvos.alvos_registrados)}",
                        )

            elif estado == "APROXIMACAO_FINA":
                if not alvos_validos:
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    if (t_agora - ultimo_visto_ts) > timeout_perda_det_s:
                        estado = "BUSCA_ALVO"
                        inicio_estado = t_agora
                        alerta_atual = "ALVO PERDIDO NA APROXIMACAO -> REBUSCANDO"
                        drone.registrar_log(estado, "PERDA_DETECCAO_APROX")
                else:
                    ultimo_visto_ts = t_agora
                    alvo = alvos_validos[0]

                    # Abaixo de 0.65 m, desliga sensor horizontal para permitir chegar a <= 5 cm (R04)
                    if alvo.distancia_livre_m < 0.65 and sensor_obstaculo_ativo:
                        drone.enviar_comando("SET_OBSTACLE_AVOIDANCE", enable=False)
                        sensor_obstaculo_ativo = False
                        drone.registrar_log(estado, "SENSOR_OBSTACULO_DESATIVADO", detalhe="Permite aproximacao <= 5cm")

                    # Erros normalizados de centralização na imagem (-1 a +1)
                    err_x_img = (alvo.centro_x - (img_w / 2.0)) / (img_w / 2.0)
                    err_y_img = (alvo.centro_y - (img_h / 2.0)) / (img_h / 2.0)
                    err_dist = alvo.distancia_livre_m - d_alvo_m

                    # Velocidade frontal reduz automaticamente conforme chega perto do balão
                    vel_max_avanco = 0.25 if alvo.distancia_livre_m > 0.30 else 0.10
                    vx_cmd = limitar(0.65 * err_dist, -0.12, vel_max_avanco)
                    vy_cmd = limitar(0.25 * err_x_img, -0.15, 0.15)
                    vz_cmd = limitar(-0.30 * err_y_img, -0.15, 0.15)
                    yaw_cmd = limitar(25.0 * err_x_img, -20.0, 20.0)

                    drone.enviar_velocidade(vx_cmd, vy_cmd, vz_cmd, yaw_cmd)

                    # Verifica se entrou na faixa exigida: 0 < d <= 5 cm e centralizado (R04)
                    if 0.0 < alvo.distancia_livre_m <= d_max_m and abs(err_x_img) < 0.18:
                        estado = "PERMANENCIA_60S"
                        inicio_pairado = t_agora
                        inicio_estado = t_agora
                        alerta_atual = ""
                        drone.registrar_log(
                            estado,
                            "INICIO_60S_BALAO",
                            0.0,
                            f"Cor={alvo.cor}, d={alvo.distancia_livre_m*100:.2f}cm",
                        )

            elif estado == "PERMANENCIA_60S":
                if not alvos_validos:
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    if (t_agora - ultimo_visto_ts) > timeout_perda_det_s:
                        # Perdeu o balão durante a contagem -> zera cronômetro e rebusca (R04/R07)
                        inicio_pairado = None
                        estado = "BUSCA_ALVO"
                        inicio_estado = t_agora
                        alerta_atual = "PERDA DETECCAO NOS 60S -> CONTAGEM REINICIADA"
                        drone.registrar_log(estado, "REINICIO_60S_PERDA_VISAO")
                else:
                    ultimo_visto_ts = t_agora
                    alvo = alvos_validos[0]

                    # Mantém controle fino ativo para compensar downwash das hélices
                    err_x_img = (alvo.centro_x - (img_w / 2.0)) / (img_w / 2.0)
                    err_y_img = (alvo.centro_y - (img_h / 2.0)) / (img_h / 2.0)
                    err_dist = alvo.distancia_livre_m - d_alvo_m

                    vx_cmd = limitar(0.50 * err_dist, -0.08, 0.08)
                    vy_cmd = limitar(0.20 * err_x_img, -0.10, 0.10)
                    vz_cmd = limitar(-0.25 * err_y_img, -0.10, 0.10)
                    yaw_cmd = limitar(20.0 * err_x_img, -15.0, 15.0)
                    drone.enviar_velocidade(vx_cmd, vy_cmd, vz_cmd, yaw_cmd)

                    # Verifica se violou o limite de 5 cm (R04)
                    if not (0.0 < alvo.distancia_livre_m <= d_max_m):
                        inicio_pairado = t_agora
                        alerta_atual = f"FORA DE 5CM ({alvo.distancia_livre_m*100:.1f}cm) -> REINICIANDO 60S"
                        drone.registrar_log(
                            estado,
                            "REINICIO_60S_DISTANCIA",
                            0.0,
                            f"d={alvo.distancia_livre_m*100:.2f}cm",
                        )
                    else:
                        alerta_atual = ""
                        duracao = t_agora - inicio_pairado
                        drone.registrar_log(
                            estado,
                            "AMOSTRA_BALAO_60S",
                            duracao,
                            f"Cor={alvo.cor}, d={alvo.distancia_livre_m*100:.2f}cm",
                        )

                        if duracao >= tempo_perm_alvo_s:
                            # Alvo concluído! Registra e afasta para buscar o próximo (R03/R06)
                            gerenciador_alvos.registrar_concluido(
                                drone.pos_x,
                                drone.pos_y,
                                drone.get_yaw_relativo_deg(),
                                alvo.distancia_livre_m,
                                alvo.cor,
                            )
                            drone.registrar_log(
                                estado,
                                "BALAO_CONCLUIDO",
                                duracao,
                                f"Alvo #{len(gerenciador_alvos.alvos_registrados)} ({alvo.cor}) finalizado",
                            )
                            inicio_pairado = None
                            estado = "AFASTAMENTO_POS_ALVO"
                            inicio_estado = t_agora

            elif estado == "AFASTAMENTO_POS_ALVO":
                # Recua suavemente por tempo calculado para atingir distancia_afastamento_pos_conclusao_m
                vel_recuo = 0.25
                tempo_recuo = dist_afastamento_m / vel_recuo
                if tempo_no_estado < tempo_recuo:
                    drone.enviar_velocidade(-vel_recuo, 0.0, 0.0, 0.0)
                else:
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    drone.enviar_comando("SET_OBSTACLE_AVOIDANCE", enable=True)
                    sensor_obstaculo_ativo = True
                    estado = "BUSCA_ALVO"
                    inicio_estado = t_agora
                    drone.registrar_log(estado, "AFASTAMENTO_CONCLUIDO", detalhe="Retomando busca por proximo alvo")

            elif estado == "RETORNO_E_POUSO":
                drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                drone.enviar_comando("LAND")
                time.sleep(2.5)
                estado = "CONCLUIDO"
                drone.registrar_log(
                    estado,
                    "MISSAO_2_FINALIZADA",
                    detalhe=f"Total de baloes concluidos: {len(gerenciador_alvos.alvos_registrados)}",
                )
                break

            # Atualiza painel visual de observabilidade (R08)
            if exibir_janela and frame is not None:
                painel = desenhar_painel_observabilidade(
                    frame,
                    deteccoes,
                    estado,
                    tempo_pairado_atual,
                    tempo_perm_alvo_s,
                    len(gerenciador_alvos.alvos_registrados),
                    drone.telemetria,
                    alerta_atual,
                )
                cv2.imshow("PSI3442 - Observabilidade Missao 2 (Baloes)", painel)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    raise KeyboardInterrupt

            time.sleep(dt_ciclo)

    except KeyboardInterrupt:
        print("\n[INTERROMPIDO] Operador abortou via teclado. Acionando pouso seguro...")
        drone.registrar_log("ABORTADO_OPERADOR", "CTRL_C_OU_TECLA_Q")
        drone.enviar_comando("LAND")
    finally:
        cv2.destroyAllWindows()
        drone.encerrar()


if __name__ == "__main__":
    executar_missao_2()