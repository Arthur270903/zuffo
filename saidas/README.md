# P2/PSI3442 — Missão Balões com DJI Mini 4 Pro

**Projeto:** modelagem e demonstração em voo real do risco baloeiro com DJI Mini 4 Pro.

**Integrantes (nome e NUSP):**
- Arthur Santos Alencar — 13684745
- Isis Katherine Jardim Alves Moreira — 14580626
- Larissa Scomparim Sueiro — 14587234

**Entrega intermediária:** 27/11/2026
**Entrega final:** 04/12/2026

## 1. Escopo

Este pacote cobre:

1. modelo SysML v2 dos **níveis 0, 1, 2, 3 e 4**;
2. arquitetura dos dois projetos: exercício preliminar P01–P06 e missão dos
   balões R01–R09;
3. requisitos, interfaces, hipóteses, tolerâncias, plano de testes e matriz de
   rastreabilidade;
4. resolução completa em `RESOLUCAO.md`;
5. apresentação de 15 minutos em Markdown/Marp e PPTX, com backup para Q&A.

Código executável do adaptador DJI, simulação em execução e evidências de voo
real pertencem à entrega final e não foram inventados aqui.

## 2. Arquivos

| Arquivo | Descrição |
|---|---|
| `missao_baloes_niveis.sysml` | Modelo editável dos níveis 0 e 1: itens, portas, atores, contexto, sete macroblocos, requisitos, estados e views. |
| `nivel_n.sysml` | Níveis 2, 3 e 4: subsistemas, módulos, contratos de funções folha e `EstadoMissaoP2`. |
| `nivel0.*` … `nivel4.*` | Diagramas em DOT, SVG e PNG gerados a partir dos modelos. |
| `build_saidas.py` | Valida os dois modelos e regenera os cinco diagramas. |
| `validacao.txt` | Saída da validação estrita. |
| `RESOLUCAO.md` | Resolução completa da prova. |
| `apresentacao.md` | Roteiro Marp de 17 slides + 4 backups, com notas e tempos. |
| `apresentacao.pptx` | Versão PowerPoint. |
| `build_apresentacao.py` | Gera Markdown, imagens auxiliares, `.fodp`, `.pptx` e `.pdf`. |
| `HISTORICO_CHAT.md` | Contexto e decisões da sessão. |

Os arquivos da P1 (F450) na pasta raiz foram preservados como referência de
estilo e estrutura.

## 3. Adaptação da P1 para o Mini 4 Pro

| Aspecto | P1 / F450 | P2 / Mini 4 Pro |
|---|---|---|
| Localização | GNSS externo | visão/VPS + barômetro e fusão; sem presumir retorno GNSS em ambiente interno |
| Comando | rádio 2,4 GHz | DJI Mobile SDK para Android, via controle e dispositivo compatíveis |
| Percepção | sensores de estado | câmera como sensor da missão; cores, iluminação e oclusão |
| Carga útil | genérica | aplicação de missão separada do adaptador DJI |
| Ambiente | pressão, vento, gravidade | sala com paredes, piso, teto, mobiliário, iluminação e balões |
| Teste | não modelado | simulador como ambiente de teste, com verdade de referência isolada |
| Evento | empuxo/calor | distância relativa ao balão e evento “balão concluído” com identificação persistente |

## 4. Nível 0 — fronteira do sistema

O sistema de interesse é o **DJI Mini 4 Pro mais a aplicação de missão**.
Interlocutores: operador, estação de solo, simulador, bateria de voo e ambiente.

Fluxos:

- operador ↔ drone: comandos de início/interrupção e indicadores;
- estação ↔ drone: comandos/parâmetros e telemetria;
- simulador ↔ drone: configuração do cenário e imagem sintética;
- ambiente → drone: cena da câmera e variáveis ambientais;
- bateria → drone: energia;
- drone → ambiente: empuxo e calor.

A verdade de referência do simulador fica no simulador e **não** entra no
algoritmo (R05).

As setas usam a paleta dos diagramas da P1: âmbar = energia, azul =
informação/imagem, vermelho = comando, verde-azulado = telemetria/status e
violeta = saída física. O roteamento é ortogonal.

## 5. Nível 1 — sete macroblocos

| # | Bloco | Conteúdo P2 |
|---|---|---|
| 1 | Sistema de Energia | armazena, regula e distribui; monitora tensão e carga |
| 2 | Sensoriamento e Percepção | adquire imagens, detecta/classifica balões por cor, mede estado e ambiente |
| 3 | Processamento, Estimativa e Planejamento | estima distância, planeja busca/aproximação/afastamento, supervisiona falhas e registra eventos |
| 4 | Comunicação (Mobile SDK) | recebe comandos e envia telemetria/parâmetros |
| 5 | Atuação e Controle de Voo | ESCs, motores, trajetória, pairado, pouso suave, empuxo e torque |
| 6 | Estrutura Mecânica | chassi, braços e suportes do Mini 4 Pro |
| 7 | Carga Útil e Registro | câmera da missão e logs com alvo, distância e tempo |

As funções exigidas no item 35 (adquirir, perceber/classificar, estimar,
planejar, controlar, supervisionar e registrar) estão distribuídas nesses
blocos. A malha fechada imagem → percepção → decisão → comando → movimento
aparece nos fluxos entre sensoriamento, processamento e atuação.

## 6. Níveis 2, 3 e 4

- **Nível 2:** 18 subsistemas funcionais, de 1.1 monitoramento da bateria a
  7.2 logger/exportação.
- **Nível 3:** 37 módulos/classes/serviços, como `CameraService`,
  `ColorDetector`, `DistanceEstimator`, `SafetySupervisor`, `DjiSdkAdapter`,
  `HoverController` e `EventLogger`.
- **Nível 4:** 13 funções folha com contrato de entrada/saída, taxa, unidade,
  erro tratado e teste previsto. Exemplos: `EstimarDistancia` (10 Hz),
  `Supervisionar` (10 Hz) e `EnviarComando` (timeout/perda de enlace).

A justificativa da profundidade é que cada folha do nível 4 pode ser
implementada e testada isoladamente. Detalhes de algoritmo pertencem ao código
e aos testes, não ao modelo.

## 7. Hipóteses e critérios

**Referencial e medição**

- Referencial local com origem no ponto de decolagem; vértices A(0; 0; 1,80),
  B(1,50; 0; 1,80), C(1,50; 1,50; 1,80), D(0; 1,50; 1,80), em metros.
- Ponto de referência de altitude: **centro geométrico do chassi, na
  interseção dos eixos dos motores**; o offset em relação à superfície
  inferior do trem de pouso é medido e documentado. Todas as alturas usam o
  mesmo referencial.
- Distância `d` do R04: menor distância entre a superfície da bexiga e o
  envelope externo do drone, incluindo hélices. Estimativa por câmera
  monocular com geometria do balão e parâmetros intrínsecos calibrados;
  referência independente (régua/laser) serve apenas para validação.

**Tolerâncias propostas para P05** (submeter aos docentes antes dos testes; não
ampliáveis depois)

| Grandeza | Valor proposto |
|---|---|
| Posição horizontal | ±0,20 m |
| Altitude | 1,80 m ±0,10 m |
| Velocidade em voo pairado | \|v_horizontal\| ≤ 0,10 m/s |
| Velocidade vertical no toque | \|v_z\| ≤ 0,30 m/s |
| Janela de permanência | 60 s contínuos |
| Faixa do evento | 0 < d ≤ 0,05 m |

**Outras hipóteses**

- Balões podem ser fixos ou móveis; se móveis, o controle mantém posição
  relativa ao alvo.
- Pelo menos um balão-alvo; cores-alvo, quantidade, dimensões e distribuição
  vêm de arquivo de configuração; cores não alvo entram nos testes.
- Perda de detecção superior a 0,5 s, distância inválida, comunicação perdida
  por mais de 2 s, energia abaixo de 25 % ou tempo de missão excedido levam a
  espera, recuperação ou aborto seguro — sem retorno automático por GNSS.
- Margens de obstáculos e balões não alvo são declaradas antes dos testes,
  distintas da faixa de aproximação do alvo.

## 8. Plano de testes

| Cenário | Verificação | Evidência prevista |
|---|---|---|
| Projeto 1 | altura 1,80 m, quatro arestas de 1,50 m, 60 s em cada vértice, retorno, pouso suave | telemetria + vídeo + logs |
| Balão único | aproximação, 60 s em 0 < d ≤ 0,05 m, conclusão registrada | log com início/fim e distância validada |
| Múltiplos alvos + não alvo | seleção correta, nenhum evento indevido, identificação persistente | logs e contagem por balão |
| Sem alvos | espera/aborto sem aproximação indevida | log de falha |
| Iluminação/oclusão | classificação e perda de detecção controlada | imagens + logs |
| Alvo perto de obstáculo | margens respeitadas, sem colisão | telemetria + vídeo |
| Perda de detecção | reinício da contagem de 60 s | log de interrupção e retomada |
| Comunicação perdida/tempo | aborto ou pouso seguro | log de falha e telemetria |

Ensaios de falha que possam comprometer o equipamento devem ser feitos em
simulação ou testes controlados sem voo, identificados separadamente.

## 9. Matriz de rastreabilidade (resumo)

A matriz completa está em `RESOLUCAO.md`, seção 13.

| Requisito | Função | Elemento | Código previsto | Teste |
|---|---|---|---|---|
| P01 | decolar/manter altura | HoverController | `HoverController.kt` | T-P01 |
| P02 | quadrado | MissionPlanner | `MissionPlanner.kt` | T-P02 |
| P03 | 60 s por vértice | ControlarPermanencia | `HoverController.kt` | T-P03 |
| P04 | retorno/pouso | FlightCommandMapper | `MissionPlanner.kt` | T-P04 |
| P05 | tolerâncias | SafetySupervisor | `SafetySupervisor.kt` | T-P05 |
| P06 | modelo/logs/estados | todos | `*.sysml`, `*.kt` | validação |
| R01 | configuração | ConfigLoader | `ConfigLoader.kt` | T-R01 |
| R02 | percepção | ColorDetector | `ColorDetector.kt` | T-R02 |
| R03 | autonomia | TargetSelector/Planner | `TargetSelector.kt` | T-R03 |
| R04 | distância/permanência | DistanceEstimator/Hover | `DistanceEstimator.kt` | T-R04 |
| R05 | estimação/incerteza | DistanceEstimator | `DistanceEstimator.kt` | T-R10 |
| R06 | restrições | SafetySupervisor | `SafetySupervisor.kt` | T-R06 |
| R07 | falhas | FailureHandler/LinkMonitor | `FailureHandler.kt` | T-R07 |
| R08 | observabilidade | EventLogger/Telemetry | `TelemetryService.kt` | T-R08 |
| R09 | reprodutibilidade | ConfigLoader/Export | `README.md`, seeds | T-R09 |

## 10. Reprodução

Dependências: `sysml` v0.11.0 (OpenSysML), Graphviz `dot`, Python 3 com Pillow,
LibreOffice.

```bash
cd /home/arthur/projects/zuffo

# Validar os dois modelos
sysml -strict -validate saidas/missao_baloes_niveis.sysml saidas/nivel_n.sysml

# Gerar diagramas 0–4
python3 saidas/build_saidas.py

# Gerar apresentação (Markdown + FODP + PPTX + PDF)
python3 saidas/build_apresentacao.py
```

O `build_saidas.py` aborta se a validação estrita falhar. Os diagramas são
montados por um gerador DOT alimentado pelo modelo SysML; a validação
semântica é feita pelo `sysml`. O `build_apresentacao.py` não depende de
`python-pptx`, `pandoc` ou `marp`: gera um `.fodp` e converte com LibreOffice.

## 11. Transparência no uso de IA

- Ferramenta: OpenCode (agente de codificação), modelo Big Pickle, em
  01/12/2026.
- Prompts principais: adaptar os diagramas da P1 ao Mini 4 Pro; estender a
  decomposição até o nível 4; resolver a prova e montar a apresentação de
  15 min sem inventar evidências.
- Artefatos: modelos SysML, geradores, diagramas, relatório e apresentação.
- Correções: substituição de GNSS/rádio RC por câmera/visão e Mobile SDK;
  inclusão do simulador com verdade isolada; ajuste da sintaxe de estados;
  manutenção do leiaute da P1 para evitar setas cruzadas.
- A responsabilidade pela revisão do modelo, do código, das referências e dos
  resultados permanece com os integrantes.
