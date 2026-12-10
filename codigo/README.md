# PSI3442 - Documentação da Aplicação

## 1. Visão geral do sistema

O projeto desenvolve uma solução de controle e execução de missões para o **DJI Mini 4 Pro**, no contexto da disciplina PSI3442 - Projetos de Sistemas Embarcados.

A solução foi dividida em dois programas, executados em dispositivos diferentes:

1. **Adaptador Android (PSI3442_Mini4Adapter):** aplicativo Kotlin instalado no celular. Integra-se ao controle DJI e ao drone por meio do DJI Mobile SDK V5. Expõe a telemetria, os comandos de voo e o vídeo da câmera.
2. **Aplicação de Missão Python (pasta atual):** executada no notebook. Lê a configuração, conecta-se ao celular, processa a câmera, estima posição/distância, executa a lógica das missões e registra os resultados.

O Python não precisa conhecer as bibliotecas nativas da DJI, ele conversa com o adaptador Android por WebSocket com mensagens JSON e HTTP com vídeo MJPEG.

### 1.1. Arquitetura física e lógica

```text
[DJI Mini 4 Pro]
       |
       | OcuSync 4 (O4)
       v
[Controle DJI RC-N2 / RC-N3]
       |
       | Cabo USB-C
       v
[Celular Android — PSI3442_Mini4Adapter]
       |
       +---- WebSocket :8080 ---- Telemetria JSON (~20 Hz)
       |                          Comandos JSON de voo
       |
       |
       +---- HTTP MJPEG :8081 --- Vídeo da câmera
                                  |
                                  v
                         [Notebook - Scripts]
                                  |
                    +-------------+-------------+
                    |                           |
              Missão 1: Quadrado          Missão 2: Balões
                    |                           |
                    +-------- Logs CSV --------+
```

### 1.2. Por que existem dois programas?

O aplicativo Android funciona como uma ponte entre o DJI Mini 4 Pro e a aplicação Python, utilizando o SDK da DJI para acessar e controlar o drone, além de disponibilizar os dados de telemetria e vídeo ao computador. Assim, é possível testar e executar a lógica das missões sem precisar interagir diretamente com o hardware ou bibliotecas da DJI.

---

## 2. Estrutura atual da pasta


```text
codigo/
├── config_loader.py
├── config_missao.json
├── drone_interface.py
├── missao_baloes.py
├── missao_quadrado.py
├── simulador_3d.py
├── teste_app_bancada.py
└── PSI3442_Mini4Adapter.zip
```

A pasta reúne quatro tipos de arquivos:

- **Configuração:** `config_missao.json`
- **Infraestrutura compartilhada:** `config_loader.py` e `drone_interface.py`
- **Execução, simulação e validação:** `missao_quadrado.py`, `missao_baloes.py`, `simulador_3d.py` e `teste_app_bancada.py`
- **ZIP do aplicativo:** `PSI3442_Mini4Adapter.zip`

As missões reutilizam a infraestrutura comum, evitando duplicar a comunicação com o celular, a leitura de telemetria e o registro de dados.

### 2.1. `config_missao.json` - Configuração central

Concentra parâmetros da aeronave e das missões. A ideia é manter valores ajustáveis fora do código Python, de modo que uma calibração ou alteração de parâmetro não exija editar a lógica da missão. Entre os dados previstos estão:

**Metadados e aeronave**
- Identificação do projeto e da missão.
- Modelo da aeronave: DJI Mini 4 Pro.
- Dimensões de referência da aeronave, incluindo hélices.
- Semente aleatória, quando aplicável aos testes reproduzíveis.

**Projeto 1 - Familiarização / quadrado**
- Altura de voo desejada: referência de 1,80 m.
- Comprimento do lado do quadrado: referência de 1,50 m.
- Coordenadas ou deslocamentos dos vértices A, B, C e D.
- Tempo de permanência em cada vértice: 60 s contínuos.
- Tolerâncias de posição horizontal e vertical.
- Limite de velocidade durante o pairado.
- Limite de velocidade vertical para pouso suave.
- Timeouts e limites de segurança.

**Projeto 2 - Missão dos balões**
- Cores classificadas como alvo e como não alvo.
- Intervalos HSV usados na segmentação de cores.
- Área mínima e circularidade mínima para aceitar um objeto como balão.
- Diâmetro real de referência do balão.
- Distância focal horizontal da câmera, em pixels.
- Distância física entre a câmera e a extremidade frontal/envelope das hélices.
- Faixa de distância livre desejada: `0 < d ≤ 0,05 m`.
- Tempo de permanência: 60 s contínuos.
- Parâmetros de aproximação, afastamento e tratamento de falhas.


### 2.2. `config_loader.py` - Leitura e validação da configuração

Carrega o JSON e verifica se os parâmetros obrigatórios estão presentes, são coerentes e respeitam os limites definidos pelo projeto. Os scripts de missão devem carregar a configuração por meio deste módulo, em vez de abrir e interpretar o JSON separadamente.

Comando de verificação usado durante o desenvolvimento:

```bash
python -c "from config_loader import carregar_e_validar_config; print('Config OK:', carregar_e_validar_config()['metadados'])"
```

### 2.3. `drone_interface.py` - Interface de comunicação com o drone

Oferece às missões uma interface Python única para comunicação com o adaptador Android. Assim, a missão não deve precisar manipular diretamente sockets, mensagens JSON ou a URL do vídeo em todos os pontos do código.

Funções do script:

**Comunicação WebSocket**
- Conectar ao celular na porta `8080`.
- Receber telemetria enviada pelo Android (aprox. 20Hz)
- Manter os dados mais recentes disponíveis para a lógica da missão.
- Enviar comandos JSON ao adaptador.

**Recepção de vídeo**
- Abrir o stream HTTP MJPEG na porta `8081`.
- Disponibilizar frames para processamento pelo OpenCV.
- Isolar a leitura da câmera da lógica de controle da missão.

**Comandos**
- Enviar comandos como `TAKEOFF`, `LAND`, `ENABLE_VIRTUAL_STICK`, `DISABLE_VIRTUAL_STICK`, `SET_VELOCITY` e `SET_OBSTACLE_AVOIDANCE`.
- Padronizar o formato das mensagens enviadas ao celular.

**Odometria local**
- Estimar a posição local do drone integrando as velocidades recebidas.
- Transformar velocidades do referencial do corpo para o referencial local usando o ângulo de yaw.
- Manter uma estimativa de posição `(x, y, z)` e orientação relativa, conforme a implementação.

**Registro CSV**
- Criar arquivos de log na pasta `logs/`.
- Registrar amostras de telemetria e estado da missão.
- Incluir timestamp, estado atual, eventos, pose estimada, velocidades, bateria e temporizadores, conforme implementado.
- Preservar parâmetros da configuração junto aos registros para rastreabilidade e reprodução dos ensaios.

### 2.4. `missao_quadrado.py` - Projeto 1: familiarização

Execução da missão de voo básico, percorrendo um quadrado e permanecendo nos vértices pelo tempo especificado. O fluxo funcional esperado é:

1. **DECOLAGEM:** solicitar a decolagem e subir até a altura de referência.
2. **PAIRADO_A:** estabilizar no vértice A e cumprir os 60 s.
3. **MOVIMENTO_B / PAIRADO_B:** deslocar-se até B e cumprir os 60 s.
4. **MOVIMENTO_C / PAIRADO_C:** deslocar-se até C e cumprir os 60 s.
5. **MOVIMENTO_D / PAIRADO_D:** deslocar-se até D e cumprir os 60 s.
6. **RETORNO_A:** voltar ao vértice inicial.
7. **POUSO:** executar descida controlada.
8. **CONCLUÍDO:** encerrar a missão e fechar os registros.

**Importante:** os 60s devem ser contínuos. Se o erro de posição, o erro vertical ou a velocidade exceder os limites configurados, a contagem daquele vértice deve ser zerada e reiniciada quando as condições voltarem a ser atendidas. A missão também deve monitorar perda de comunicação, bateria abaixo do limite e timeout global. Uma anomalia deve levar à ação segura prevista no projeto.

### 2.5. `missao_baloes.py` - Projeto 2: missão dos balões

Detecção de balões, distinguindo alvos de objetos não alvo e estimando a distância livre até a região frontal das hélices para executar a ação exigida.

**Percepção visual**
- Receber frames da câmera por meio de `drone_interface.py`.
- Converter a imagem de BGR para HSV.
- Aplicar as faixas HSV definidas em `config_missao.json`.
- Separar `cores_alvo` e `cores_nao_alvo`.
- Usar operações morfológicas para reduzir ruído.
- Filtrar objetos por área mínima.
- Avaliar circularidade para rejeitar objetos que não tenham formato aproximadamente circular.

A circularidade discutida é:

```text
C = 4πA / P²
```

em que `A` é a área do contorno e `P` é seu perímetro. O objeto é aceito quando a circularidade atende ao mínimo configurado.

**Estimativa de distância**
A estimativa usa o modelo pinhole da câmera. A distância até o centro do balão é estimada a partir da distância focal, do diâmetro real conhecido do balão e do diâmetro aparente em pixels.

Depois, calcula-se a distância livre entre o balão e o envelope frontal das hélices:

```text
d_livre = Z_centro − R_balao − L_camera→helice
```

Onde:
- `Z_centro`: distância estimada da câmera ao centro do balão.
- `R_balao`: raio real do balão.
- `L_camera→helice`: deslocamento físico entre a câmera e a extremidade frontal das hélices.

A meta discutida é manter `0 < d_livre ≤ 0,05 m`, com valor nominal de aproximadamente 3 cm.

**Máquina de estados esperada**
1. `DECOLAGEM`
2. `BUSCA_ALVO`: varredura controlada, procurando um balão válido.
3. `APROXIMACAO_FINA`: centralização do alvo e avanço com velocidade adaptativa.
4. `PERMANENCIA_60S`: manutenção da distância livre na faixa exigida durante 60 s contínuos.
5. `AFASTAMENTO_POS_ALVO`: recuo e registro do alvo/setor concluído para evitar revisita.
6. Retorno, encerramento da busca e `POUSO`.

Se o alvo desaparecer ou a distância sair da faixa durante a permanência, o temporizador é reiniciado. Ao concluir um balão, a missão registra o alvo como concluído, se afasta e procura outro.

**Painel de observabilidade**
A missão deve exibir uma janela OpenCV com:
- Vídeo ao vivo.
- Bounding boxes verdes para alvos, azul para balões concluídos e vermelhas para objetos não-alvo.
- Estado atual da máquina de estados.
- Distância livre estimada.
- Cronômetro de permanência.
- Alertas de falha.

Os eventos e dados também devem ser registrados em CSV.

### 2.6. `teste_app_bancada.py` - Teste da ponte Android/Python

Valida a comunicação entre o notebook e o aplicativo Android sem precisar executar uma missão real, como uma validação utilitária de bancada. Ele deve:
- Conectar ao WebSocket do celular (`ws://IP_DO_CELULAR:8080`).
- Receber telemetria e medir a frequência de pacotes.
- Verificar se a taxa recebida está próxima de 20 Hz.
- Enviar uma sequência de comandos de teste.
- Permitir conferir no log do aplicativo Android se os comandos chegaram ao adaptador.

Comandos usados no ensaio:
- `TAKEOFF`
- `ENABLE_VIRTUAL_STICK`
- `SET_VELOCITY`
- `SET_OBSTACLE_AVOIDANCE`
- `LAND`

### 2.7. `simulador_3d.py` - Gêmeo Digital e Simulação 3D

Permite validar a lógica completa de `missao_quadrado.py` e `missao_baloes.py` diretamente no computador, sem necessidade de conectar a aeronave física ou o celular Android.

**Arquitetura e funcionamento**
- **Emulação do Adaptador Android:** sobe localmente um servidor WebSocket na porta `8080` (enviando telemetria a ~20 Hz e processando comandos de voo) e um servidor HTTP MJPEG na porta `8081`.
- **Física cinemática 3D:** integra a posição `(x, y, z)` e orientação do drone com dinâmica de 1ª ordem e ruído gaussiano leve configurável.
- **Renderização dupla em OpenCV:**
  - *Esquerda (Câmera frontal):* projeta os balões e objetos distratores usando modelo *pinhole* 3D $\rightarrow$ 2D com a mesma distância focal configurada no JSON.
  - *Direita (Visão externa 3D orbital):* exibe o ambiente em perspectiva com o quadrado de referência do Projeto 1, rastro 3D do drone, balões e um **cronômetro independente de permanência** que monitora o tempo contínuo em cada vértice ou balão (0 a 60s).

**Controles interativos na janela do simulador**
- `W` / `A` / `S` / `D` e `+` / `-`: orbitar e ajustar o zoom da câmera externa 3D.
- `1`, `2`, `3`: alternar entre cenários de teste (1 balão-alvo; múltiplos balões + distrator quadrado + cor proibida; ou ausência de alvos).
- `O`: torna os balões invisíveis.
- `B`: simula queda crítica de bateria (15%).
- `R`: reseta para condições iniciais
- `Q`: encerrar o simulador.

---

## 3. Aplicativo Android — `PSI3442_Mini4Adapter`

Instalado no celular, funciona como intermediário entre o drone DJI e a aplicação Python, permitindo o envio de comandos e o recebimento de telemetria e vídeo.

- Desenvolvido em Kotlin, utilizando DJI Mobile SDK V5 (versão 5.10.0).
- Compatível com Android a partir da API 24.
- Utiliza conexão USB-C com o controle DJI RC-N2 ou RC-N3.

### 3.1. Componentes principais

| Arquivo | Função |
|---|---|
| `DJIMissionApplication.kt` | Inicialização do aplicativo e carregamento das bibliotecas nativas. |
| `DJIDroneController.kt` | Gerencia a conexão com o drone, telemetria, câmera e comandos de voo. |
| `CommandWebSocketServer.kt` | Recebe comandos Python e transmite telemetria pela porta 8080. |
| `MjpegVideoServer.kt` | Disponibiliza o vídeo da câmera pela porta 8081. |
| `MainActivity.kt` | Gerencia a tela principal, permissões, status, informações e botão de emergência. |
| `activity_main.xml` | Define o layout da interface. |
| `AndroidManifest.xml` | Configura permissões e características do aplicativo. |

### 3.2. Funcionamento

O aplicativo disponibiliza duas conexões locais:

- **WebSocket (porta 8080):** comunicação bidirecional, transmitindo telemetria a aproximadamente 20 Hz e recebendo comandos de voo enviados pelo Python.
- **HTTP MJPEG (porta 8081):** transmissão do vídeo da câmera, convertido para JPEG, a aproximadamente 20 FPS.

A telemetria inclui informações como altitude, velocidade, orientação, bateria e estado de conexão. Os comandos permitem decolar, pousar, habilitar o Virtual Stick e controlar as velocidades do drone.

### 3.3. Interface e segurança

A tela principal apresenta o IP do celular, os endereços de conexão, o estado do drone, a telemetria e os logs de operação. Também possui um botão de emergência, que interrompe os comandos do Virtual Stick e devolve o controle ao piloto.

Em caso de desconexão com o Python, o aplicativo envia velocidades zero ao drone como medida de segurança.

---

## 4. Comunicação entre Android e Python

O celular e o computador devem estar conectados à mesma rede local. O IP utilizado é exibido na tela do aplicativo e pode mudar conforme a conexão.

| Serviço | Endereço | Finalidade |
|---|---|---|
| WebSocket | `ws://IP_DO_CELULAR:8080` | Comandos e telemetria. |
| HTTP MJPEG | `http://IP_DO_CELULAR:8081/stream.mjpg` | Transmissão do vídeo. |

Os comandos são enviados em formato JSON. Os principais são:

| Comando | Função |
|---|---|
| `TAKEOFF` | Solicita decolagem. |
| `LAND` | Solicita pouso. |
| `ENABLE_VIRTUAL_STICK` | Habilita controle por software. |
| `DISABLE_VIRTUAL_STICK` | Desabilita controle por software. |
| `SET_VELOCITY` | Define velocidades nos eixos e rotação. |
| `SET_OBSTACLE_AVOIDANCE` | Ativa ou desativa o desvio de obstáculos. |

---

## 5. Execução

### 5.1. Preparação

1. Conectar o celular ao controle DJI por USB-C.
2. Ligar o controle e o drone.
3. Abrir o aplicativo `PSI3442_Mini4Adapter` no celular.
4. Aguardar a inicialização e o registro do DJI SDK.
5. Verificar se o aplicativo reconheceu o drone e se os serviços de comunicação estão ativos.
6. Conectar o computador à mesma rede local do celular.
7. Copiar o IP exibido no aplicativo e conferir se está atualizado nos arquivos de configuração/scripts.

### 5.2. Verificar a configuração

Na pasta `codigo`, executar:

```bash
python -c "from config_loader import carregar_e_validar_config; print('Config OK:', carregar_e_validar_config()['metadados'])"
```

Esse comando verifica se o arquivo `config_missao.json` pode ser carregado e se os parâmetros obrigatórios estão válidos. Em seguida, testar a comunicação com:

```bash
python teste_app_bancada.py
```

### 5.3. Executar as missões

Após confirmar a comunicação e as condições de segurança:

**Projeto 1 — Percurso quadrado**

```bash
python missao_quadrado.py
```

**Projeto 2 — Missão dos balões**

```bash
python missao_baloes.py
```

Os scripts utilizam os parâmetros de `config_missao.json` e a interface de comunicação definida em `drone_interface.py`. Durante a execução, são apresentados os dados relevantes da missão e gerados registros CSV na pasta `logs`.

### 5.4. Execução em Ambiente Simulado (`simulador_3d.py`)

Para testar as missões sem o drone físico:

1. Definir o IP_CELULAR como "127.0.0.1" nos scripts `missao_quadrado.py` e `missao_baloes.py`.
2. Iniciar o simulador em um primeiro terminal:

```bash
python simulador_3d.py
```

3. Em um segundo terminal, executar a missão desejada (ver 5.3).