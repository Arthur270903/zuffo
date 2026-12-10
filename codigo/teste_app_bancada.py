import json
import threading
import time
import websocket

# IP EXIBIDO NA TELA DO CELULAR
IP_CELULAR = "192.168.15.91"
URL_WS = f"ws://{IP_CELULAR}:8080"

telemetria_atual = {}
contador_pacotes = 0
ws_app = None

def on_open(ws):
    print(f"[CONECTADO] Ponte WebSocket estabelecida com {URL_WS}!")

def on_message(ws, message):
    global telemetria_atual, contador_pacotes
    telemetria_atual = json.loads(message)
    contador_pacotes += 1

def on_error(ws, error):
    print(f"[ERRO WS] {error}")

def on_close(ws, close_status_code, close_msg):
    print("[DESCONECTADO] Conexao WebSocket encerrada.")

def enviar_comando(cmd: str, **kwargs):
    if ws_app and ws_app.sock and ws_app.sock.connected:
        pacote = {"cmd": cmd, **kwargs}
        ws_app.send(json.dumps(pacote))
        print(f"[ENVIADO -> CELULAR] {pacote}")
    else:
        print("[AVISO] WebSocket nao conectado.")

# Inicia recepção em thread paralela
ws_app = websocket.WebSocketApp(
    URL_WS,
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)
threading.Thread(target=ws_app.run_forever, daemon=True).start()

# Aguarda conexão e taxa de amostragem
time.sleep(2.0)
print(f"\n--- Teste 1: Taxa de Telemetria ---")
print(f"Pacotes recebidos em 2s: {contador_pacotes} (Esperado: ~40 pacotes @ 20 Hz)")
print(f"Ultimo pacote recebido: {telemetria_atual}\n")

# Teste 2: Envio de comandos (Observe os logs aparecendo na tela do celular!)
print("--- Teste 2: Envio de Comandos de Missao ---")
enviar_comando("TAKEOFF")
time.sleep(1.0)

enviar_comando("ENABLE_VIRTUAL_STICK")
time.sleep(1.0)

enviar_comando("SET_VELOCITY", vx=0.25, vy=0.0, vz=0.0, yaw_rate=0.0)
time.sleep(1.0)

enviar_comando("SET_OBSTACLE_AVOIDANCE", enable=False)
time.sleep(1.0)

enviar_comando("LAND")
time.sleep(1.0)

print("\nTeste concluido! Verifique na tela do celular se os comandos apareceram no log.")
ws_app.close()