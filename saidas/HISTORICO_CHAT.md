# Histórico do chat — P2/PSI3442 (DJI Mini 4 Pro e balões)

> Registro de contexto e decisões para retomar o trabalho caso a sessão seja
> interrompida. Não substitui o relatório `RESOLUCAO.md` nem a apresentação.

## 1. Objetivo

Resolver a prova P2/PSI3442 a partir dos níveis 0 e 1 já existentes e entregar:

- modelo SysML v2 com decomposição até o **nível 4**;
- resolução completa em `RESOLUCAO.md`;
- apresentação de **15 minutos** em Markdown/Marp e PPTX;
- histórico do chat (este arquivo).

A entrega intermediária considerada é a de **27/11/2026**; a prova completa é a
de **04/12/2026**.

## 2. Integrantes

- Arthur Santos Alencar — 13684745
- Isis Katherine Jardim Alves Moreira — 14580626
- Larissa Scomparim Sueiro — 14587234

## 3. Decisões tomadas

1. **Mesmo desenho da P1.** Manter a paleta, o enquadramento `«ibd»`, a
   legenda, as caixas arredondadas e o roteamento ortogonal dos diagramas
   originais do F450. Mudar apenas o drone e os parâmetros do P2.
2. **Sem emaranhado de setas.** O nível 0 e o nível 1 mantêm o layout enxuto
   da P1 (6 e 7 blocos). Níveis 2 e 3 usam grades de decomposição sem setas
   visíveis; o nível 4 usa tabela de contratos.
3. **Nível 2** = subsistemas funcionais; **nível 3** = módulos/classes/serviços;
   **nível 4** = funções folha com contrato, taxa, unidade, erro e teste.
4. **Sem evidência inventada.** Não há logs, fotos ou vídeos reais; os espaços
   de evidência ficam como `[INSERIR ...]`.
5. **Simulador como ambiente de teste.** A verdade de referência do simulador
   fica isolada e não entra no algoritmo de percepção (R05).
6. **Tolerâncias propostas:** horizontal ±0,20 m; altitude 1,80 ±0,10 m;
   pairado |v| ≤ 0,10 m/s; toque |vz| ≤ 0,30 m/s; evento 0 < d ≤ 0,05 m por
   60 s contínuos.

## 4. Estrutura do modelo

### Nível 0 — contexto

Drone DJI Mini 4 Pro como caixa-preta, com operador, estação de solo,
simulador, bateria de voo e ambiente (sala). Fluxos: comandos, telemetria,
imagem sintética, configuração de cenário, cena, variáveis ambientais, energia,
empuxo e calor.

### Nível 1 — sete macroblocos

1. Sistema de Energia
2. Sensoriamento e Percepção
3. Processamento, Estimativa e Planejamento
4. Comunicação (Mobile SDK)
5. Atuação e Controle de Voo
6. Estrutura Mecânica
7. Carga Útil e Registro

### Nível 2 — subsistemas

1.1 Monitoramento da bateria; 1.2 Regulação/distribuição; 2.1 Aquisição de
imagens; 2.2 Detecção/classificação; 2.3 Fusão sensorial; 3.1 Estimação de
distância; 3.2 Planejamento; 3.3 Supervisão; 3.4 Registro; 4.1 Adaptador DJI;
4.2 Telemetria/enlace; 4.3 Configuração; 5.1 Controle de trajetória; 5.2
Comando de motores; 6.1 Chassi/braços; 6.2 Suportes da câmera; 7.1 Câmera da
missão; 7.2 Logger/exportação.

### Nível 3 — módulos

`CameraService`, `FrameBuffer`, `ColorDetector`, `BalloonClassifier`,
`SensorFusion`, `AttitudeEstimator`, `PoseEstimator`, `DistanceEstimator`,
`TargetSelector`, `MissionPlanner`, `TrajectoryGenerator`, `SafetySupervisor`,
`FailureHandler`, `EventLogger`, `LogExporter`, `DjiSdkAdapter`,
`CommandDispatcher`, `TelemetryService`, `LinkMonitor`, `ConfigLoader`,
`ConfigValidator`, `HoverController`, `FlightCommandMapper`, `EscController`,
`MotorMixer`, `FrameModel`, `ArmModel`, `CameraMount`, `VibrationIsolator`,
`CameraPayload`, `FrameRecorder`, `MissionLog`, `ExportService`,
`BatteryMonitor`, `ChargeEstimator`, `PowerDistribution`, `VoltageRegulator`.

### Nível 4 — funções folha

`CarregarConfiguracao`, `CapturarFrame`, `DetectarBaloes`, `ClassificarCor`,
`EstimarPose`, `EstimarDistancia`, `SelecionarAlvo`, `PlanejarAproximacao`,
`GerarComandoVoo`, `Supervisionar`, `ControlarPermanencia`, `RegistrarEvento`,
`EnviarComando`. Cada uma tem entradas/saídas tipadas e documentação de taxa,
unidade, erro tratado e teste.

## 5. Arquivos produzidos

| Arquivo | Conteúdo |
|---|---|
| `saidas/missao_baloes_niveis.sysml` | Níveis 0 e 1, requisitos, estados e views. |
| `saidas/nivel_n.sysml` | Níveis 2, 3 e 4, contratos e views. |
| `saidas/build_saidas.py` | Valida e gera os DOT/PNG/SVG dos cinco níveis. |
| `saidas/nivel0.*` a `nivel4.*` | Diagramas e fontes DOT/SVG. |
| `saidas/validacao.txt` | Saída da validação estrita. |
| `saidas/README.md` | Documentação técnica resumida. |
| `saidas/RESOLUCAO.md` | Resolução completa da prova. |
| `saidas/apresentacao.md` | Roteiro de 17 slides + backup. |
| `saidas/apresentacao.pptx` | Versão PowerPoint. |
| `saidas/build_apresentacao.py` | Gera o `.fodp` e o `.pptx` via LibreOffice. |
| `saidas/HISTORICO_CHAT.md` | Este registro. |

## 6. Comandos

```bash
cd /home/arthur/projects/zuffo

# Validar o modelo completo
sysml -strict -validate saidas/missao_baloes_niveis.sysml saidas/nivel_n.sysml

# Gerar diagramas 0 a 4
python3 saidas/build_saidas.py

# Gerar apresentação
python3 saidas/build_apresentacao.py
```

## 7. Estado no momento deste registro

- Modelo dos níveis 0 e 1 validado.
- Modelo dos níveis 2, 3 e 4 criado e validado.
- Diagramas 0 a 4 gerados.
- `RESOLUCAO.md` concluído.
- `apresentacao.md` com 21 páginas (17 slides + 4 backups) concluído.
- `apresentacao.pptx` e `apresentacao.pdf` gerados via LibreOffice.
- Nenhuma evidência real de voo; placeholders explícitos.

## 8. Cuidados

- Não afirmar que houve voo real, log real ou vídeo real.
- Separar claramente simulação, bancada e voo real.
- O renderizador dos diagramas é um gerador DOT alimentado pelo modelo SysML;
  a validação semântica é feita pelo `sysml`.
- O `sysml` está em `/home/arthur/.local/bin/sysml`; Graphviz e LibreOffice
  estão disponíveis.
