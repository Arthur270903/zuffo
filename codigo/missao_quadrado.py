import math
import time
from config_loader import carregar_e_validar_config
from drone_interface import DJIAdapterClient

# USE "127.0.0.1" PARA O SIMULADOR 3D OU TROQUE PELO IP DO CELULAR NO VOO REAL
IP_CELULAR = "192.168.15.91"


def limitar(valor: float, minimo: float, maximo: float) -> float:
    return max(minimo, min(maximo, valor))


def executar_missao_1():
    cfg = carregar_e_validar_config("config_missao.json")
    p1 = cfg["projeto_1_familiarizacao"]
    tol = p1["tolerancias_aprovadas"]
    timeouts = p1["timeouts_s"]
    falhas_cfg = cfg["projeto_2_missao_baloes"]["tratamento_falhas"]

    # Parâmetros aprovados em P01-P05
    tempo_alvo_vertice = float(p1["tempo_permanencia_vertice_s"])
    tol_xy = float(tol["posicao_horizontal_xy_m"])
    tol_z = float(tol["altura_z_m"])
    vel_max_pairado = float(tol["velocidade_max_pairado_ms"])
    vel_max_pouso = float(tol["velocidade_vertical_max_pouso_suave_ms"])
    alt_confirm_pouso = float(tol["altura_confirmacao_pouso_m"])
    timeout_com_ms = float(falhas_cfg["timeout_perda_comunicacao_ms"])
    bat_minima = int(falhas_cfg["bateria_minima_retorno_percent"])

    # Sequência obrigatória de vértices (P02 e P03): A -> B -> C -> D -> A
    vertices_dict = p1["vertices_locais_m"]
    sequencia = [
        ("A_INICIAL", vertices_dict["A"], True),   # Decola até A e paira 60s
        ("B",         vertices_dict["B"], True),   # Vai para B e paira 60s
        ("C",         vertices_dict["C"], True),   # Vai para C e paira 60s
        ("D",         vertices_dict["D"], True),   # Vai para D e paira 60s
        ("A_RETORNO", vertices_dict["A"], False),  # Retorna a A sem 2ª espera de 60s (P03)
    ]

    drone = DJIAdapterClient(IP_CELULAR, cfg, nome_missao="projeto1_quadrado")
    drone.conectar(abrir_video=False)

    # Aguarda confirmação de aeronave conectada ao controle RC-N2
    print("[MISSAO 1] Aguardando telemetria do DJI Mini 4 Pro...")
    while not drone.telemetria.get("connected", False):
        time.sleep(0.2)

    drone.zerar_odometria_local()
    drone.registrar_log("INICIO", "MISSAO_INICIADA", detalhe="Odometria zerada no ponto de decolagem")

    # Ganhos do controlador proporcional de posição (m/s por metro de erro)
    KP_XY = 0.85
    KP_Z = 0.90
    VEL_MAX_DESLOCAMENTO = 0.35  # m/s seguro para sala de aula

    estado = "DECOLAGEM"
    indice_vertice = 0
    inicio_estado = time.monotonic()
    inicio_pairado = None
    dt_ciclo = 0.05  # 20 Hz

    try:
        # 1. Comando de decolagem automática e ativação do Virtual Stick
        drone.enviar_comando("TAKEOFF")
        drone.registrar_log(estado, "CMD_TAKEOFF_ENVIADO")
        time.sleep(3.5)
        drone.enviar_comando("ENABLE_VIRTUAL_STICK")
        time.sleep(0.5)

        while True:
            t_agora = time.monotonic()
            tempo_no_estado = t_agora - inicio_estado

            # --- SUPERVISÃO GLOBAL DE SEGURANÇA E FALHAS (P06 / R07) ---
            if not drone.ws_conectado or drone.tempo_sem_telemetria_ms() > timeout_com_ms:
                estado = "FALHA_COMUNICACAO"
                drone.registrar_log(estado, "PERDA_COMUNICACAO", detalhe=f"Sem pacotes ha {drone.tempo_sem_telemetria_ms():.0f} ms")
                print(f"[FALHA] Perda de comunicacao! Acionando pouso de seguranca.")
                drone.enviar_comando("LAND")
                break

            bat_atual = drone.telemetria.get("battery_percent", 100)
            if bat_atual > 0 and bat_atual <= bat_minima and estado not in ("POUSO", "CONCLUIDO"):
                estado = "FALHA_BATERIA"
                drone.registrar_log(estado, "BATERIA_BAIXA", detalhe=f"Bateria em {bat_atual}%")
                print(f"[FALHA] Bateria baixa ({bat_atual}%). Abortando para pouso seguro.")
                drone.enviar_comando("LAND")
                break

            if tempo_no_estado > timeouts["tempo_max_total_missao"]:
                estado = "FALHA_TIMEOUT"
                drone.registrar_log(estado, "TIMEOUT_MISSAO")
                drone.enviar_comando("LAND")
                break

            # --- MÁQUINA DE ESTADOS DO PROJETO 1 ---
            if estado == "DECOLAGEM":
                alvo_z = float(p1["altura_alvo_m"])
                erro_z = alvo_z - drone.pos_z
                vz_cmd = limitar(KP_Z * erro_z, -0.4, 0.5)
                drone.enviar_velocidade(0.0, 0.0, vz_cmd, 0.0)

                if abs(erro_z) <= tol_z:
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    estado = "DESLOCAMENTO"
                    inicio_estado = t_agora
                    nome_v, coords, _ = sequencia[indice_vertice]
                    drone.registrar_log(estado, "ALTURA_DECOLAGEM_ATINGIDA", detalhe=f"Indo para {nome_v} {coords}")
                    print(f"[MISSAO 1] Altura {drone.pos_z:.2f}m atingida. Iniciando sequencia de vertices.")

            elif estado == "DESLOCAMENTO":
                nome_v, (tx, ty, tz), exigir_60s = sequencia[indice_vertice]
                ex = tx - drone.pos_x
                ey = ty - drone.pos_y
                ez = tz - drone.pos_z

                # Converte erro do referencial mundial para o referencial do corpo do drone
                yaw_rad = math.radians(drone.get_yaw_relativo_deg())
                ex_body = ex * math.cos(yaw_rad) + ey * math.sin(yaw_rad)
                ey_body = -ex * math.sin(yaw_rad) + ey * math.cos(yaw_rad)

                vx_cmd = limitar(KP_XY * ex_body, -VEL_MAX_DESLOCAMENTO, VEL_MAX_DESLOCAMENTO)
                vy_cmd = limitar(KP_XY * ey_body, -VEL_MAX_DESLOCAMENTO, VEL_MAX_DESLOCAMENTO)
                vz_cmd = limitar(KP_Z * ez, -0.35, 0.35)
                drone.enviar_velocidade(vx_cmd, vy_cmd, vz_cmd, 0.0)

                erro_xy = math.hypot(ex, ey)
                vel_h = math.hypot(drone.telemetria.get("vx_ms", 0.0), drone.telemetria.get("vy_ms", 0.0))

                if erro_xy <= tol_xy and abs(ez) <= tol_z and vel_h <= vel_max_pairado:
                    if exigir_60s:
                        estado = "PERMANENCIA_60S"
                        inicio_pairado = t_agora
                        inicio_estado = t_agora
                        drone.registrar_log(estado, f"INICIO_60S_{nome_v}", 0.0, f"Alvo=({tx},{ty},{tz})")
                        print(f"[VERTICE {nome_v}] Estabilizado! Iniciando contagem de 60s...")
                    else:
                        # Retorno final ao vértice A -> estabilizado, inicia pouso suave (P03/P04)
                        estado = "POUSO"
                        inicio_estado = t_agora
                        drone.registrar_log(estado, "RETORNO_A_CONCLUIDO", 0.0, "Iniciando pouso suave")
                        print("[MISSAO 1] Retorno ao vertice A concluido. Iniciando pouso suave...")

            elif estado == "PERMANENCIA_60S":
                nome_v, (tx, ty, tz), _ = sequencia[indice_vertice]
                ex = tx - drone.pos_x
                ey = ty - drone.pos_y
                ez = tz - drone.pos_z

                # Mantém malha fechada ativa para segurar o drone no vértice
                yaw_rad = math.radians(drone.get_yaw_relativo_deg())
                ex_body = ex * math.cos(yaw_rad) + ey * math.sin(yaw_rad)
                ey_body = -ex * math.sin(yaw_rad) + ey * math.cos(yaw_rad)
                vx_cmd = limitar(KP_XY * ex_body, -0.20, 0.20)
                vy_cmd = limitar(KP_XY * ey_body, -0.20, 0.20)
                vz_cmd = limitar(KP_Z * ez, -0.20, 0.20)
                drone.enviar_velocidade(vx_cmd, vy_cmd, vz_cmd, 0.0)

                erro_xy = math.hypot(ex, ey)
                vel_h = math.hypot(drone.telemetria.get("vx_ms", 0.0), drone.telemetria.get("vy_ms", 0.0))

                # Requisito P05: reinicia a contagem se exceder tolerâncias declaradas
                if erro_xy > tol_xy or abs(ez) > tol_z or vel_h > vel_max_pairado:
                    inicio_pairado = t_agora
                    drone.registrar_log(
                        estado,
                        f"REINICIO_60S_{nome_v}",
                        0.0,
                        f"Violacao tol: err_xy={erro_xy:.3f}m, err_z={abs(ez):.3f}m, vel={vel_h:.3f}m/s"
                    )
                    print(f"[AVISO {nome_v}] Tolerancia excedida! Reiniciando contagem de 60s.")
                else:
                    duracao_continua = t_agora - inicio_pairado
                    drone.registrar_log(estado, "AMOSTRA_PAIRADO", duracao_continua, f"Vertice {nome_v}")

                    if duracao_continua >= tempo_alvo_vertice:
                        drone.registrar_log(estado, f"VERTICE_{nome_v}_CONCLUIDO", duracao_continua)
                        print(f"[VERTICE {nome_v}] 60.0s continuos concluidos com sucesso!")
                        indice_vertice += 1
                        estado = "DESLOCAMENTO"
                        inicio_estado = t_agora

            elif estado == "POUSO":
                # Requisito P04: descida controlada respeitando limite de velocidade vertical no toque
                vz_descida = -min(0.18, vel_max_pouso * 0.85)
                drone.enviar_velocidade(0.0, 0.0, vz_descida, 0.0)
                drone.registrar_log(estado, "DESCIDA_CONTROLADA", 0.0, f"vz={drone.telemetria.get('vz_ms', 0.0):.3f}m/s")

                if drone.pos_z <= alt_confirm_pouso or not drone.telemetria.get("is_flying", True):
                    drone.enviar_velocidade(0.0, 0.0, 0.0, 0.0)
                    drone.enviar_comando("LAND")
                    time.sleep(2.0)
                    estado = "CONCLUIDO"
                    drone.registrar_log(estado, "POUSO_SUAVE_CONFIRMADO", 0.0, f"z_final={drone.pos_z:.3f}m")
                    print("[MISSAO 1] Pouso suave confirmado! Missao finalizada.")
                    break

            time.sleep(dt_ciclo)

    except KeyboardInterrupt:
        print("\n[INTERROMPIDO] Operador abortou via teclado. Acionando pouso...")
        drone.registrar_log("ABORTADO_OPERADOR", "CTRL_C_PRESSIONADO")
        drone.enviar_comando("LAND")
    finally:
        drone.encerrar()


if __name__ == "__main__":
    executar_missao_1()