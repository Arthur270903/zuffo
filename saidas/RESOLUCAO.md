# P2/PSI3442 — Resolução completa

**Projeto:** modelagem e demonstração em voo real do risco baloeiro com DJI Mini 4 Pro
**Disciplina:** PSI3442 — Projeto de Sistemas Embarcados
**Entrega intermediária:** 27/11/2026
**Entrega final:** 04/12/2026
**Equipe:**
- Arthur Santos Alencar — 13684745
- Isis Katherine Jardim Alves Moreira — 14580626
- Larissa Scomparim Sueiro — 14587234

---

## Resumo executivo

Este documento resolve a prova em três camadas:

1. **Modelo SysML v2** com os níveis 0, 1, 2, 3 e 4. O nível 0 delimita o
   sistema; o nível 1 decompõe o drone em sete macroblocos; os níveis 2 e 3
   detalham subsistemas e módulos; o nível 4 fixa contratos de funções folha
   implementáveis e verificáveis.
2. **Arquitetura dos dois projetos**: exercício preliminar P01–P06 e missão dos
   balões R01–R09, com a mesma base de comando, supervisão e registro.
3. **Plano de verificação e apresentação**, com critérios quantitativos,
   cenários exigidos, matriz de rastreabilidade e transparência sobre o que é
   modelo, o que é simulação e o que depende de voo real.

**Limite desta entrega:** não há logs, fotos ou vídeos de voo real disponíveis.
Todos os espaços de evidência estão marcados como `[INSERIR ...]`. Nenhum
resultado de voo foi inventado. A solução descreve o método de medição, os
critérios de aceitação e o que deve ser comprovado na demonstração.

---

## 1. Problema, objetivo e escopo

O risco baloeiro é usado como exercício de percepção, planejamento e controle
autônomo. O DJI Mini 4 Pro deve identificar balões de cores determinadas em uma
sala de aula e aproximar-se até que a menor distância entre a superfície da
bexiga e o envelope externo do drone — incluindo o volume das hélices — fique
no intervalo:

```text
0 < d ≤ 0,05 m
```

A “destruição” é simbólica: o drone deve permanecer pairando, sem colisão,
por **60 segundos contínuos** nessa faixa. Depois deve procurar o próximo
alvo, até concluir todos ou atingir uma condição de término/interrupção.

O trabalho tem dois projetos sequenciais:

| Projeto | Objetivo | Critério de progressão |
|---|---|---|
| 1 — familiarização | decolagem, quadrado de 1,50 m, 1,80 m de altura, 60 s em cada vértice, retorno e pouso suave | comprovar P01–P06 antes do voo real do Projeto 2 |
| 2 — balões | busca, seleção, aproximação, permanência de 60 s em 0 < d ≤ 0,05 m, afastamento e próximo alvo | demonstração em voo real com pelo menos um balão |

### 1.1 Hipóteses de trabalho

- Sala de aula com paredes, piso, teto, mobiliário e iluminação artificial.
- Pelo menos um balão disponibilizado pelos docentes; pode haver vários.
- Cores-alvo e não alvo configuradas em arquivo; a equipe propõe, como exemplo,
  alvo vermelho e azul, e não alvo verde, amarelo e branco. A configuração
  efetiva será a documentada antes do teste.
- Balões fixados por fio ao piso ou a suportes, com deslocamento residual
  pequeno. Se forem soltos, o controlador precisa rastrear o alvo; essa
  hipótese será declarada no relatório de ensaio.
- O piloto/operador inicia e interrompe a missão, mas não pilota
  continuamente. A tarefa autônoma é executada pela aplicação.
- Não há verdade de referência do simulador alimentando o detector ou o
  planejador. A referência independente é usada apenas para avaliação (R05).

### 1.2 Referencial e envelope

Para P01, o ponto de referência geométrico adotado é o **centro do chassi,
na interseção dos eixos dos motores**. A altura é medida do piso até esse
ponto; o offset em relação à parte inferior do trem de pouso é medido e
documentado. Todas as alturas do Projeto 1 usam o mesmo referencial.

Para R04, o envelope externo é uma caixa envolvente conservadora do drone,
incluindo hélices, medida com o equipamento em configuração de voo. O valor
numérico usado no algoritmo será o documentado no arquivo de configuração; não
será tratado como precisão centimétrica sem calibração.

---

## 2. Método: sistêmico e espiral

O desenvolvimento segue o método sistêmico e o modelo espiral, com quatro
ciclos:

| Ciclo | Pergunta | Artefatos |
|---|---|---|
| 1 — conceito | qual é o sistema, a fronteira e o risco? | nível 0, requisitos, hipóteses, critérios de aceitação |
| 2 — arquitetura | como decompor e alocar funções? | níveis 1–2, interfaces, estados, plano de testes |
| 3 — implementação | como realizar cada função folha? | níveis 3–4, contratos, módulos, taxas, erros |
| 4 — verificação | como provar e revisar? | cenários, métricas, logs, análise de falhas, revisão |

A espiral é explícita na progressão: primeiro o exercício preliminar, com
risco controlado e trajetória conhecida; depois a missão dos balões, com
percepção e decisão em malha fechada. Cada ciclo revisa requisitos e riscos
antes de avançar.

### 2.1 Malha fechada exigida

```text
cena → imagem → percepção/classificação → estimativa de estado e distância
     → decisão/planejamento → comando de voo → movimento → nova imagem
```

A malha é representada no nível 1 pelos fluxos entre sensoriamento,
processamento e atuação, e no nível 4 pelos contratos `CapturarFrame`,
`DetectarBaloes`, `EstimarDistancia`, `PlanejarAproximacao`,
`GerarComandoVoo` e `Supervisionar`.

---

## 3. Requisitos e critérios de aceitação

### 3.1 Projeto 1 — P01 a P06

| Requisito | Critério de aceitação | Evidência |
|---|---|---|
| P01 | decolagem vertical até 1,80 m, com referencial declarado | log de altitude e vídeo `[INSERIR]` |
| P02 | quadrado de 1,50 m: A(0;0;1,80), B(1,50;0;1,80), C(1,50;1,50;1,80), D(0;1,50;1,80) | log de posição e trajetória `[INSERIR]` |
| P03 | 60 s contínuos em A, B, C e D; sem segunda espera no retorno a A | log de permanência `[INSERIR]` |
| P04 | retorno ao ponto inicial e pouso suave | log de toque e vídeo `[INSERIR]` |
| P05 | tolerâncias declaradas antes do teste e não ampliadas depois | tabela de tolerâncias + logs |
| P06 | modelo SysML 0/1/n, implementação executável, configuração, logs e evidências | este modelo + pacote de código/logs `[INSERIR]` |

Tolerâncias propostas para P05:

| Grandeza | Limite proposto |
|---|---|
| erro horizontal de posição | ±0,20 m |
| altitude de referência | 1,80 ± 0,10 m |
| velocidade de pairado | \|v_horizontal\| ≤ 0,10 m/s |
| velocidade vertical no toque | \|v_z\| ≤ 0,30 m/s |

A contagem de 60 s reinicia se qualquer tolerância for excedida. As tolerâncias
serão submetidas aos docentes na entrega intermediária e não poderão ser
ampliadas retrospectivamente.

### 3.2 Projeto 2 — R01 a R09

| Requisito | Critério de aceitação | Evidência |
|---|---|---|
| R01 | configuração carregada de arquivo documentado: cores, tempos, limites, condições iniciais, cenário | arquivo `config` + teste de validação |
| R02 | detectar e classificar balões nas imagens da câmera em voo real; justificar FOV, resolução, iluminação e oclusão | imagens rotuladas + matriz de confusão `[INSERIR]` |
| R03 | busca, seleção, aproximação, confirmação, afastamento e próximo alvo, até concluir ou abortar | log de missão + vídeo `[INSERIR]` |
| R04 | 0 < d ≤ 0,05 m por 60 s contínuos, sem colisão; reinício ao sair da faixa/perder alvo/colidir; sem contagem duplicada | log de distância e tempo + referência independente `[INSERIR]` |
| R05 | estimar distância com observações disponíveis; justificar incerteza; referência não entra no algoritmo | análise de incerteza + teste de isolamento |
| R06 | evitar paredes, teto, piso, mobiliário e balões não selecionados; definir margens | log de proximidade/colisão `[INSERIR]` |
| R07 | tratar ausência de alvos, perda de detecção, distância inválida, tempo excedido, perda de comunicação e energia insuficiente | testes de falha `[INSERIR]` |
| R08 | painel com estado, alvo, distância, tempo, eventos e falhas; logs exportáveis | captura de tela + CSV/JSON `[INSERIR]` |
| R09 | execução documentada em outro computador, com dependências, versões, parâmetros e sementes | README + ambiente limpo `[INSERIR]` |

### 3.3 Condições de término e segurança

- **Concluído:** todos os alvos válidos foram contabilizados ou o operador
  encerrou.
- **Abortar:** bateria abaixo do limite, perda de enlace acima do tempo
  limite, obstáculo na trajetória, distância inválida persistente ou tempo
  total excedido.
- **Pouso seguro:** reduzir velocidade vertical, descer no ponto atual se o
  retorno não for seguro e confirmar o toque por telemetria.
- **Sem GNSS como solução interna:** o retorno automático por GNSS não é
  presumido válido em sala; a referência é local (visão/IMU/barômetro).

---

## 4. Nível 0 — fronteira do sistema

O sistema de interesse é o **DJI Mini 4 Pro mais a aplicação de missão**. A
fronteira separa:

| Elemento | Papel |
|---|---|
| Operador | inicia/interrompe e acompanha indicadores; não pilota continuamente |
| Estação de solo | aplicativo Android com DJI Mobile SDK; comandos, parâmetros, telemetria e logs |
| Simulador | ambiente de teste opcional; cena sintética e configuração de cenário |
| Bateria de voo | energia elétrica |
| Ambiente | sala, mobiliário, iluminação, balões alvo/não alvo, pressão e vento |
| Drone | câmera, sensores, firmware, adaptador SDK, propulsão e estrutura |

Fluxos representados no modelo:

- operador ↔ drone: comandos de início/interrupção e indicadores;
- estação ↔ drone: comandos/parâmetros e telemetria;
- simulador ↔ drone: configuração do cenário e imagem sintética;
- ambiente → drone: cena da câmera e variáveis ambientais;
- bateria → drone: energia;
- drone → ambiente: empuxo/torque e calor.

A verdade de referência do simulador fica no simulador e **não** possui fluxo
para o algoritmo. Essa separação é a base de R05.

**Figura:** `nivel0.png` (fonte `nivel0.dot`, vetor `nivel0.svg`).

---

## 5. Nível 1 — sete macroblocos

| # | Bloco | Funções principais | Alocação |
|---|---|---|---|
| 1 | Sistema de Energia | armazenar, regular, distribuir, monitorar tensão e carga | bateria, regulação, distribuição |
| 2 | Sensoriamento e Percepção | adquirir imagens, detectar/classificar balões, medir estado e ambiente | câmera, IMU, barômetro, módulo de visão |
| 3 | Processamento, Estimativa e Planejamento | estimar pose/distância, planejar busca/aproximação/afastamento, supervisionar e registrar | aplicação de missão |
| 4 | Comunicação (Mobile SDK) | receber comandos, enviar telemetria/eventos, carregar configuração | adaptador DJI e enlace |
| 5 | Atuação e Controle de Voo | controlar trajetória, pairado e pouso; comandar ESCs/motores | controlador de voo via SDK |
| 6 | Estrutura Mecânica | chassi, braços, suportes e fixação da câmera | Mini 4 Pro |
| 7 | Carga Útil e Registro | câmera da missão, logs e exportação | câmera + logger |

As funções exigidas no item 35 do enunciado — adquirir, perceber/classificar,
estimar, planejar, controlar, supervisionar e registrar — estão distribuídas
nesses sete blocos. A malha fechada aparece nos fluxos
`sensoriamento → processamento → atuação` e no retorno físico
`atuação → ambiente → câmera`.

**Figura:** `nivel1.png` (fonte `nivel1.dot`, vetor `nivel1.svg`).

---

## 6. Níveis 2, 3 e 4

**Ambiente de modelagem:** o modelo é texto SysML v2 editável, validado com
OpenSysML `sysml v0.11.0` em modo estrito. As vistas legíveis foram geradas
por um script DOT alimentado pelo próprio modelo (`build_saidas.py`), pois o
SysON não estava instalado no ambiente. A semântica (blocos, partes, portas,
fluxos, requisitos, estados e contratos) vem do modelo; o script apenas
desenha. Isso está declarado para não confundir o modelo com a imagem.

### 6.1 Nível 2 — subsistemas funcionais

| Nível 1 | Nível 2 |
|---|---|
| 1. Energia | 1.1 monitoramento da bateria; 1.2 regulação e distribuição |
| 2. Sensoriamento e Percepção | 2.1 aquisição de imagens; 2.2 detecção/classificação; 2.3 fusão sensorial |
| 3. Processamento, Estimativa e Planejamento | 3.1 estimação de distância; 3.2 planejamento; 3.3 supervisão; 3.4 registro |
| 4. Comunicação | 4.1 adaptador DJI; 4.2 telemetria/enlace; 4.3 carregamento de configuração |
| 5. Atuação e Controle de Voo | 5.1 controle de trajetória/pairado; 5.2 comando de ESCs/motores |
| 6. Estrutura Mecânica | 6.1 chassi/braços; 6.2 suportes e fixação da câmera |
| 7. Carga Útil e Registro | 7.1 câmera da missão; 7.2 logger/exportação |

**Figura:** `nivel2.png`.

### 6.2 Nível 3 — módulos, classes e serviços

| Subsistema | Módulos |
|---|---|
| 1.1 Monitoramento | `BatteryMonitor`, `ChargeEstimator` |
| 1.2 Regulação/distribuição | `PowerDistribution`, `VoltageRegulator` |
| 2.1 Aquisição | `CameraService`, `FrameBuffer` |
| 2.2 Detecção/classificação | `ColorDetector`, `BalloonClassifier` |
| 2.3 Fusão | `SensorFusion`, `AttitudeEstimator` |
| 3.1 Estimação | `PoseEstimator`, `DistanceEstimator` |
| 3.2 Planejamento | `TargetSelector`, `MissionPlanner`, `TrajectoryGenerator` |
| 3.3 Supervisão | `SafetySupervisor`, `FailureHandler` |
| 3.4 Registro | `EventLogger`, `LogExporter` |
| 4.1 Adaptador DJI | `DjiSdkAdapter`, `CommandDispatcher` |
| 4.2 Telemetria/enlace | `TelemetryService`, `LinkMonitor` |
| 4.3 Configuração | `ConfigLoader`, `ConfigValidator` |
| 5.1 Trajetória | `HoverController`, `FlightCommandMapper` |
| 5.2 Motores | `EscController`, `MotorMixer` |
| 6.1 Chassi | `FrameModel`, `ArmModel` |
| 6.2 Suportes | `CameraMount`, `VibrationIsolator` |
| 7.1 Câmera | `CameraPayload`, `FrameRecorder` |
| 7.2 Logger | `MissionLog`, `ExportService` |

**Figura:** `nivel3.png`.

### 6.3 Nível 4 — contratos das funções folha

O nível 4 é o nível de implementação: cada função tem entradas e saídas
tipadas, taxa, unidade, erro tratado e teste previsto. A tabela completa está
em `nivel4.png`; o resumo abaixo destaca as funções críticas.

| Função | Contrato resumido | Taxa | Erro tratado |
|---|---|---|---|
| `CarregarConfiguracao` | arquivo → configuração + validação | início | arquivo inválido, campo ausente, versão |
| `CapturarFrame` | → frame | 30 fps | timeout, frame corrompido, câmera ausente |
| `DetectarBaloes` | frame + config → detecções | 10 Hz | imagem vazia, baixa luz, resolução |
| `ClassificarCor` | detecções → classe + confiança | 10 Hz | cor fora da lista, ambiguidade |
| `EstimarPose` | sensores + frame → pose | 20 Hz | sensor ausente, salto de medida |
| `EstimarDistancia` | detecções + pose → distância | 10 Hz | detecção inválida, geometria inconsistente |
| `SelecionarAlvo` | detecções + estado → alvo | 10 Hz | nenhum alvo, alvo perdido |
| `PlanejarAproximacao` | alvo + pose + distância → waypoint | 10 Hz | alvo perdido, obstáculo, limite de área |
| `GerarComandoVoo` | plano + pose → comando | 20–50 Hz | comando fora de limite, enlace |
| `Supervisionar` | estado + distância + obstáculos + bateria + enlace → veredito | 10 Hz | colisão iminente, energia, enlace |
| `ControlarPermanencia` | distância + tempo → comando de pairado | 10–20 Hz | saiu da faixa, alvo perdido, tempo |
| `RegistrarEvento` | evento → confirmação | por evento | disco cheio, arquivo corrompido |
| `EnviarComando` | comando → confirmação | por comando | timeout, perda de enlace, recusa |

**Justificativa da profundidade:** o nível 4 é suficiente porque cada folha
pode ser implementada, testada isoladamente e conectada por contrato. Não é
necessário descer a detalhes de algoritmo dentro do SysML; esses detalhes
pertencem ao código e aos testes.

---

## 7. Projeto 1 — trajetória, controle e verificação

### 7.1 Trajetória

Referencial local com origem no ponto de decolagem, eixo X para a primeira
aresta, Y perpendicular e Z vertical. Sequência adotada:

```text
A(0,00; 0,00; 1,80)
B(1,50; 0,00; 1,80)
C(1,50; 1,50; 1,80)
D(0,00; 1,50; 1,80)
A(0,00; 0,00; 1,80)
```

Sequência: decolar até A; pairar 60 s em A; A→B; 60 s em B; B→C; 60 s em C;
C→D; 60 s em D; D→A; estabilizar e pousar. Não há segunda espera de 60 s em A.

### 7.2 Controle

- Decolagem vertical com rampa de velocidade e limite de altura.
- Deslocamento por waypoints com limite de velocidade horizontal.
- Pairado com controle de posição e compensação de deriva lenta.
- Pouso com redução controlada de `vz`; confirmação por telemetria.
- Reinício do timer de permanência se posição, altitude ou velocidade
  excederem as tolerâncias.

### 7.3 Verificação

| Teste | Procedimento | Métrica | Critério |
|---|---|---|---|
| T-P01 | decolagem e estabilização em A | altura média, erro máximo | 1,80 ± 0,10 m |
| T-P02 | A→B→C→D→A | erro de posição, fechamento do quadrado | ±0,20 m |
| T-P03 | 4 permanências | tempo contínuo por vértice | ≥ 60 s cada |
| T-P04 | retorno e pouso | `vz` no toque, confirmação | ≤ 0,30 m/s |
| T-P05 | análise dos logs | violações de tolerância | nenhuma não tratada |
| T-P06 | inspeção do modelo e logs | validação SysML + arquivos | sem erros |

Evidência: `[INSERIR log de voo P1]`, `[INSERIR vídeo P1]`.

---

## 8. Projeto 2 — percepção, distância, planejamento e supervisão

### 8.1 Percepção

- Câmera do Mini 4 Pro, com FOV e resolução documentados.
- Segmentação por cor em HSV, com limites configuráveis e filtro de área.
- Classificação de bexiga por forma/cor e rejeição de cores não alvo.
- Tratamento de iluminação: normalização, exposição e limite de ruído.
- Oclusão: confirmação temporal e busca ativa; se o alvo sumir, não contar
  tempo e passar por recuperação.
- Falsos positivos: exigir confirmação em múltiplos frames e consistência de
  posição.

### 8.2 Distância e incerteza

A distância `d` é a menor distância entre a superfície da bexiga e o envelope
externo do drone, incluindo hélices. O algoritmo estima `d` apenas com
observações disponíveis:

- tamanho aparente da bexiga e calibração da câmera;
- pose/atitude e altitude;
- consistência temporal entre frames.

A incerteza é declarada como orçamento:

```text
u_d² = u_cal² + u_seg² + u_pose² + u_deform² + u_tempo²
```

Onde `u_cal` é a incerteza de calibração, `u_seg` a segmentação, `u_pose` a
pose, `u_deform` a deformação da bexiga e `u_tempo` a sincronização. A
referência independente (régua laser/trena ou estação total) é usada **apenas
para avaliação** e não é fornecida ao detector/planejador.

Critério de aceitação: 60 s contínuos com `0 < d ≤ 0,05 m`, sem colisão; a
contagem reinicia se sair da faixa, perder a confirmação do alvo ou colidir.
A identificação do balão é persistente para impedir contagem duplicada.

### 8.3 Planejamento e controle

- Busca por varredura, com waypoints e limite de área.
- Seleção do alvo válido mais próximo e estável.
- Aproximação com redução de velocidade e margem de segurança.
- Permanência com controle relativo ao alvo; se o balão se mover, acompanhar.
- Afastamento após conclusão, com distância mínima de segurança.
- Próximo alvo; se não houver, retornar/pousar.
- Supervisão de obstáculos, cores não alvo, tempo, enlace e energia.

### 8.4 Estados

O modelo `EstadoMissaoP2` cobre: espera, decolagem, busca, seleção,
aproximação, permanência, afastamento, retorno, pouso, concluído e falha.
Transições de falha saem de decolagem, busca, seleção, aproximação,
permanência, afastamento e retorno.

### 8.5 Verificação

| Teste | Cenário | Métrica | Critério |
|---|---|---|---|
| T-R01 | configuração válida/inválida | campos, faixas, versão | carrega ou rejeita com erro claro |
| T-R02 | um balão alvo | detecção, classificação | alvo correto, sem falso positivo |
| T-R03 | múltiplos alvos + não alvo | alvos concluídos, eventos indevidos | nenhum não alvo contado |
| T-R04 | ausência de alvos | término seguro | sem aproximação indevida |
| T-R05 | iluminação/oclusão desfavorável | detecção, recuperação | não contar tempo inválido |
| T-R06 | alvo perto de obstáculo | distância mínima, colisões | margem respeitada |
| T-R07 | perda de detecção | reinício do timer | contagem reiniciada |
| T-R08 | perda de comunicação/tempo | resposta da supervisão | abortar/pousar seguro |
| T-R09 | 60 s válidos | tempo contínuo, `d` | ≥ 60 s em 0 < d ≤ 0,05 m |
| T-R10 | referência independente | erro de estimação | incerteza declarada e compatível |

Evidência: `[INSERIR logs P2]`, `[INSERIR vídeo P2]`,
`[INSERIR captura do painel]`.

---

## 9. Integração com a plataforma DJI

Caminho de integração:

```text
aplicação Android ↔ controle remoto compatível ↔ enlace DJI ↔ aeronave
```

A lógica de missão fica separada do adaptador DJI:

```text
MissionPlanner / SafetySupervisor / HoverController
        ↓ interfaces
DjiSdkAdapter (Android/Kotlin)  ←→  DJI Mobile SDK
        ↑
SimulatorAdapter (teste)
```

Pontos a documentar no pacote final:

- versão do DJI Mobile SDK, controle remoto e dispositivo Android;
- APIs efetivamente compiladas e exercitadas;
- latência de comando e de telemetria;
- comportamento em perda de enlace;
- o que foi testado sem aeronave, com mock, e o que foi validado em voo;
- lacunas e impacto sobre os requisitos.

**Não confundir:** a aplicação de missão não é código instalado no controlador
de voo. Ela roda no dispositivo Android e comanda a aeronave pelo SDK.

---

## 10. Simulação versus voo real

A simulação é usada como preparação e teste de falhas, mas **não substitui** a
demonstração em voo real dos dois projetos.

| Aspecto | Simulação | Voo real |
|---|---|---|
| tempo | relógio do simulador | tempo real |
| verdade de referência | disponível para avaliação, isolada do algoritmo | medida independente |
| câmera | sintética, com ruído e oclusão configuráveis | câmera real, iluminação real |
| dinâmica | modelo simplificado, documentado | aeronave real |
| evidência | resultados identificados como simulação | logs e vídeo reais |

Toda tabela de resultados deve indicar o ambiente. Nenhum resultado de
simulação será apresentado como voo real.

---

## 11. Plano de testes consolidado

### 11.1 Projeto 1

1. Verificar bateria, hélices, calibração e área livre.
2. Decolar e estabilizar em A; registrar altura.
3. Executar A→B→C→D→A com permanências de 60 s.
4. Registrar posição, altitude, velocidade e eventos.
5. Retornar, pousar e confirmar o toque.
6. Analisar erros de altura, trajetória, fechamento, tempos e `vz`.

### 11.2 Projeto 2

1. Carregar configuração e validar cores/limites.
2. Testar percepção em bancada com imagens rotuladas.
3. Testar distância contra referência independente.
4. Executar cenários de um balão, múltiplos + não alvo, ausência,
   iluminação/oclusão, alvo perto de obstáculo, perda de detecção e perda de
   comunicação/tempo.
5. Registrar tempo contínuo válido, distância, colisões, eventos indevidos,
   tempo total e erros de estimação.
6. Repetir com sementes registradas quando houver aleatoriedade.

### 11.3 Critérios de aprovação

- P01–P06 aprovados antes do Projeto 2.
- Nenhuma colisão durante a permanência.
- 60 s contínuos válidos por balão, sem contagem duplicada.
- Nenhum balão não alvo contabilizado.
- Supervisão responde a pelo menos uma falha induzida com segurança.
- Logs exportáveis e rastreáveis ao requisito.

---

## 12. Resultados e evidências

**Status:** não há resultados de voo real nesta entrega. Os espaços abaixo
devem ser preenchidos com os arquivos produzidos na demonstração.

| Evidência | Arquivo | Status |
|---|---|---|
| Log P1 | `[INSERIR log P1]` | pendente de voo |
| Vídeo P1 | `[INSERIR vídeo P1]` | pendente de voo |
| Log P2 | `[INSERIR log P2]` | pendente de voo |
| Vídeo P2 | `[INSERIR vídeo P2]` | pendente de voo |
| Painel | `[INSERIR captura]` | pendente de voo |
| Referência de distância | `[INSERIR planilha]` | pendente de medição |
| Matriz de confusão | `[INSERIR tabela]` | pendente de ensaio |
| Testes de falha | `[INSERIR logs]` | pendente de ensaio |

Nenhum número de desempenho foi inventado. As tabelas de métricas devem ser
preenchidas apenas com dados medidos.

---

## 13. Matriz de rastreabilidade

A coluna “arquivo/função” indica o destino previsto no código; o código e os
logs ainda não fazem parte desta entrega.

| Requisito | Função | Elemento de arquitetura | Arquivo/função prevista | Teste/evidência |
|---|---|---|---|---|
| P01 | decolar e manter altura | ControleTrajetoria / HoverController | `HoverController.kt` | T-P01 |
| P02 | quadrado 1,50 m | MissionPlanner / TrajectoryGenerator | `MissionPlanner.kt` | T-P02 |
| P03 | 60 s por vértice | ControlarPermanencia / EventLogger | `HoverController.kt`, `EventLogger.kt` | T-P03 |
| P04 | retorno e pouso | MissionPlanner / FlightCommandMapper | `MissionPlanner.kt` | T-P04 |
| P05 | tolerâncias | SafetySupervisor / EventLogger | `SafetySupervisor.kt` | T-P05 |
| P06 | modelo, logs e estados | todos | `*.sysml`, `*.kt`, logs | validação + T-P06 |
| R01 | configuração | CarregamentoConfiguracao / ConfigValidator | `ConfigLoader.kt` | T-R01 |
| R02 | percepção | AquisicaoImagens / DeteccaoClassificacao | `CameraService.kt`, `ColorDetector.kt` | T-R02 |
| R03 | autonomia | TargetSelector / MissionPlanner | `TargetSelector.kt`, `MissionPlanner.kt` | T-R03 |
| R04 | distância e permanência | EstimarDistancia / ControlarPermanencia / Supervisor | `DistanceEstimator.kt`, `HoverController.kt` | T-R04, T-R09 |
| R05 | estimação e incerteza | EstimarPose / EstimarDistancia | `DistanceEstimator.kt` | T-R10 |
| R06 | restrições | SafetySupervisor / ObstacleMap | `SafetySupervisor.kt` | T-R06 |
| R07 | falhas | FailureHandler / LinkMonitor | `FailureHandler.kt`, `LinkMonitor.kt` | T-R07, T-R08 |
| R08 | observabilidade | EventLogger / TelemetryService | `TelemetryService.kt`, `EventLogger.kt` | T-R08 |
| R09 | reprodutibilidade | ConfigLoader / ExportService | `README.md`, `config.yaml`, seeds | T-R09 |

---

## 14. Riscos, limitações e reprodutibilidade

### 14.1 Riscos principais

| Risco | Impacto | Mitigação |
|---|---|---|
| iluminação variável | falso negativo/positivo | exposição, calibração, confirmação temporal |
| oclusão do balão | perda de alvo | busca ativa, não contar tempo inválido |
| vento/deriva | erro de posição | controle de pairado, margens |
| proximidade de obstáculo | colisão | margem de segurança, supervisão |
| latência do SDK | atraso de comando | limites de velocidade, timeout |
| perda de enlace | comando perdido | link monitor, abortar/pousar |
| bateria insuficiente | interrupção | monitoramento e limite de retorno |
| estimativa de distância | erro no critério de 5 cm | calibração, incerteza, referência independente |

### 14.2 Limitações

- Não há evidência de voo real nesta entrega.
- O modelo não prova precisão centimétrica; a incerteza precisa ser medida.
- A simulação, se usada, tem dinâmica simplificada e não substitui o voo.
- O adaptador DJI e o código de missão ainda precisam ser implementados e
  validados no equipamento real.
- A segurança em sala exige área livre, supervisão humana e limites de
  velocidade.

### 14.3 Reprodutibilidade

- Modelo validado com `sysml v0.11.0` (OpenSysML).
- Diagramas gerados por `build_saidas.py` com Graphviz 2.42.4.
- Apresentação gerada por `build_apresentacao.py` e LibreOffice 25.2.3.2.
- Versões, comandos e arquivos estão no `README.md` e no
  `HISTORICO_CHAT.md`.
- Sementes de aleatoriedade, quando houver, devem ser registradas no arquivo
  de configuração e nos logs.

---

## 15. Uso de inteligência artificial

Ferramenta usada: **OpenCode** (agente de codificação; modelo Big Pickle,
provedor OpenCode), em 01/12/2026. A versão exata do cliente não é exposta na
sessão; o ambiente registra `sysml v0.11.0`, Graphviz 2.42.4, LibreOffice
25.2.3.2 e Python 3.13.5.

Prompts relevantes (resumidos):

1. “Adapte os diagramas da P1 para o DJI Mini 4 Pro e os parâmetros do P2,
   mantendo o mesmo estilo e evitando setas cruzadas.”
2. “Estenda a decomposição SysML até o nível 4, com contratos de funções folha.”
3. “Faça a resolução completa da prova e o esqueleto de uma apresentação de
   15 minutos, sem inventar evidências.”

Artefatos produzidos com apoio de IA:

- `missao_baloes_niveis.sysml` e `nivel_n.sysml`;
- `build_saidas.py` e diagramas 0–4;
- `RESOLUCAO.md`, `apresentacao.md` e `build_apresentacao.py`;
- este histórico.

Correções e responsabilidade: a equipe deve revisar o modelo, o código, as
referências e os resultados; a IA não substitui a validação. O `sysml` foi
executado em modo estrito e não reportou erros. Nenhum log ou resultado de voo
foi gerado por IA.

---

## 16. Justificativa técnico-econômica (até 2 páginas)

A solução usa o DJI Mini 4 Pro, já disponibilizado para a disciplina, e o DJI
Mobile SDK para Android, gratuito para desenvolvimento. Isso evita a compra de
uma plataforma embarcada dedicada e aproveita câmera, IMU, barômetro, enlace e
controlador de voo já integrados e certificados para operação. O custo
incremental concentra-se em dispositivo Android compatível, materiais do
cenário (balões, suportes, fios) e eventuais sensores de referência para
avaliação. A alternativa de construir um drone próprio exigiria hardware,
calibração, testes de segurança e tempo de integração incompatíveis com o
prazo.

Tecnicamente, a arquitetura separa a lógica de missão do adaptador DJI. Essa
separação reduz o risco de acoplamento, permite testar a missão com um
adaptador simulado e deixa explícito o que depende do SDK e do voo real. O
modelo SysML em níveis 0–4 torna as interfaces e os contratos verificáveis
antes da implementação, o que reduz retrabalho. A opção por uma decomposição
até funções folha — em vez de uma lista de componentes — permite associar cada
requisito a um teste e a uma evidência.

A solução também é conservadora em segurança: a missão é indoor, com limites
de velocidade, margens de obstáculo, supervisão de energia/enlace e pouso
seguro. O critério de 5 cm e 60 s é tratado como requisito de verificação, não
como promessa de precisão: a incerteza da distância é declarada e validada por
referência independente, e a contagem reinicia quando a condição é violada.
Essa escolha é tecnicamente honesta e evita que uma estimativa isolada seja
apresentada como prova.

Economicamente, o maior custo é o tempo de engenharia e o risco de danos ao
equipamento. A estratégia de simulação/bancada antes do voo reduz esse risco,
e a reutilização dos módulos do Projeto 1 no Projeto 2 reduz o esforço de
desenvolvimento. O uso de software aberto (Python, Graphviz, LibreOffice) e de
ferramentas já disponíveis mantém o custo marginal baixo. A contrapartida é a
dependência do SDK proprietário e das limitações do equipamento; essas lacunas
são registradas e testadas explicitamente.

Em síntese, a solução é viável no prazo, reutiliza uma plataforma adequada ao
ambiente indoor, separa responsabilidades e prioriza evidência verificável. O
que ainda falta — código do adaptador, ensaios e voo real — está identificado
como pendência, não como resultado.

### Referências

- DJI. *Mobile SDK Tutorial*. https://developer.dji.com/doc/mobile-sdk-tutorial/en/index.html
- DJI. *Compatibilidade de produtos e SDKs*. https://support.dji.com/help/content?customId=01700000763
- SysON. *MBSE SysON*. https://mbse-syson.org/
- Object Management Group. *SysML v2 Specification*.
- INCOSE. *Systems Engineering Handbook*.
- NASA. *Systems Engineering Handbook*.
- Pressman, R. S. *Engenharia de Software*.
- Documentação local do OpenSysML `sysml v0.11.0`.

---

## 17. Arquivos e reprodução

```bash
cd /home/arthur/projects/zuffo

# 1. Validar o modelo completo (níveis 0 a 4)
sysml -strict -validate saidas/missao_baloes_niveis.sysml saidas/nivel_n.sysml

# 2. Gerar diagramas 0–4
python3 saidas/build_saidas.py

# 3. Gerar apresentação Markdown/PPTX
python3 saidas/build_apresentacao.py
```

| Arquivo | Conteúdo |
|---|---|
| `saidas/missao_baloes_niveis.sysml` | níveis 0 e 1, requisitos, estados e views |
| `saidas/nivel_n.sysml` | níveis 2–4, contratos e estados da missão |
| `saidas/nivel0.*` … `nivel4.*` | diagramas e fontes |
| `saidas/validacao.txt` | validação estrita |
| `saidas/README.md` | documentação técnica |
| `saidas/apresentacao.md` | roteiro de 17 slides + backup |
| `saidas/apresentacao.pptx` | PowerPoint |
| `saidas/build_apresentacao.py` | gerador do PPTX |
| `saidas/HISTORICO_CHAT.md` | histórico da sessão |

---

## 18. Checklist de entrega

- [x] Nível 0 modelado e justificado.
- [x] Nível 1 com sete macroblocos e alocação.
- [x] Nível 2 com subsistemas.
- [x] Nível 3 com módulos/classes/serviços.
- [x] Nível 4 com contratos de funções folha.
- [x] Requisitos P01–P06 e R01–R09.
- [x] Estados da missão e transições de falha.
- [x] Matriz de rastreabilidade.
- [x] Plano de testes com cenários do item 52.
- [x] Apresentação de 15 min (Markdown + PPTX).
- [x] Transparência sobre IA e ausência de evidência real.
- [ ] Logs, fotos e vídeos de voo real (dependem da demonstração).
- [ ] Código do adaptador DJI e da missão (fora do escopo desta entrega).
