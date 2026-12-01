---
marp: true
theme: default
paginate: true
size: 16:9
header: 'P2/PSI3442 — Missão Balões com DJI Mini 4 Pro'
footer: 'Arthur · Isis · Larissa — 04/12/2026'
---

# Missão Balões com DJI Mini 4 Pro
## P2/PSI3442 — Projeto de Sistemas Embarcados

**Arthur Santos Alencar — 13684745**  
**Isis Katherine Jardim Alves Moreira — 14580626**  
**Larissa Scomparim Sueiro — 14587234**  
**Entrega final — 04/12/2026**  

<!-- Tempo: 15 s. Falar: apresentar a equipe, o problema e o objetivo da missão. Evidência: nenhuma. Pergunta provável: qual é o critério de sucesso? Resposta: 0 < d ≤ 0,05 m por 60 s, sem colisão. -->

---

# O problema: 5 cm por 60 segundos
## Identificar, aproximar, permanecer e passar ao próximo alvo

- Identificar balões de cores-alvo em uma sala de aula.
- Aproximar até 0 < d ≤ 0,05 m entre a bexiga e o envelope do drone, incluindo hélices.
- Permanecer 60 s contínuos, sem colisão; reiniciar se sair da faixa, perder o alvo ou colidir.
- Dois projetos: P01–P06 (familiarização) e R01–R09 (balões).
- Simulação é preparação; a evidência exigida é o voo real.

**Critério de sucesso:** 0 < d ≤ 0,05 m / por 60 s contínuos / sem colisão

<!-- Tempo: 45 s. Falar: explicar o risco baloeiro, a distância e o tempo. Evidência: [INSERIR foto da sala/balões]. Pergunta provável: por que 5 cm? Resposta: é o critério do enunciado; a incerteza da medição precisa ser declarada. -->

---

# Método: sistêmico + espiral
## Do conceito à verificação, com revisão a cada ciclo

- Ciclo 1 — conceito: fronteira, requisitos, riscos e critérios.
- Ciclo 2 — arquitetura: níveis 0/1/2, interfaces e estados.
- Ciclo 3 — implementação: níveis 3/4, módulos e contratos.
- Ciclo 4 — verificação: cenários, métricas, falhas e revisão.
- Malha fechada: imagem → percepção → decisão → comando → movimento.

**Por que espiral?:** Risco controlado: / P1 primeiro, / depois P2

<!-- Tempo: 30 s. Falar: o método não é linear; cada ciclo revisa requisitos e riscos. Evidência: nenhuma. Pergunta provável: onde entra a IA? Resposta: apoio à modelagem/código, com revisão da equipe. -->

---

# Nível 0 — fronteira do sistema
## Drone + aplicação de missão; atores, energia e informação


![w:900](nivel0.png)

> Operador, estação de solo, simulador, bateria e ambiente. A verdade de referência do simulador não entra no algoritmo (R05).

<!-- Tempo: 60 s. Falar: o drone é caixa-preta; a aplicação de missão faz parte do sistema de interesse. Destacar o isolamento da verdade de referência. Evidência: nivel0.png. Pergunta provável: o simulador substitui o voo? Resposta: não, é preparação. -->

---

# Nível 1 — sete macroblocos
## A mesma decomposição da P1, atualizada para o Mini 4 Pro


![w:900](nivel1.png)

> Energia, sensoriamento/percepção, processamento, comunicação, atuação, estrutura e carga útil. Malha fechada nos fluxos.

<!-- Tempo: 60 s. Falar: percorrer os sete blocos e apontar a malha fechada. Evidência: nivel1.png. Pergunta provável: onde está a visão? Resposta: sensoriamento/percepção, com câmera real ou simulada. -->

---

# Nível 2 — subsistemas
## 18 subsistemas derivados dos sete macroblocos


![w:900](nivel2.png)

> Composição estrutural sem setas: cada bloco do nível 1 é detalhado em subsistemas funcionais.

<!-- Tempo: 45 s. Falar: o nível 2 mostra o que cada macrobloco faz internamente. Evidência: nivel2.png. Pergunta provável: por que sem fluxos? Resposta: para evitar emaranhado; os contratos estão no nível 4. -->

---

# Nível 3 — módulos e serviços
## 37 módulos/classes/serviços alocados às funções do nível 2


![w:900](nivel3.png)

> Cada função do nível 2 aponta para módulos implementáveis. As interfaces e erros são fixados no nível 4.

<!-- Tempo: 45 s. Falar: o nível 3 é a ponte para o código; os nomes dos módulos correspondem às classes/serviços previstos. Evidência: nivel3.png. Pergunta provável: isso já é código? Resposta: não, é arquitetura. -->

---

# Nível 4 — contratos das funções folha
## 13 funções com entradas, saídas, taxa, erro e teste


![w:900](nivel4.png)

> Exemplo: EstimarDistancia recebe detecções + pose, publica a 10 Hz e trata detecção inválida/geometria inconsistente.

<!-- Tempo: 60 s. Falar: o nível 4 fecha a decomposição; cada folha é implementável e verificável. Evidência: nivel4.png. Pergunta provável: por que parar no nível 4? Resposta: as folhas já têm contrato testável. -->

---

# Projeto 1 — trajetória e critérios
## A(0,0) → B(1,50,0) → C(1,50,1,50) → D(0,1,50) → A

- Altura de 1,80 m em todos os vértices.
- 60 s contínuos em A, B, C e D; sem segunda espera no retorno a A.
- Tolerâncias: ±0,20 m; 1,80 ±0,10 m; |v| ≤ 0,10 m/s; |vz| ≤ 0,30 m/s.
- Contagem reinicia se a tolerância for excedida.

![w:900](trajetoria_p1.png)

> Quadrado de 1,50 m, visto de cima.

<!-- Tempo: 45 s. Falar: percorrer o quadrado e citar as tolerâncias. Evidência: [INSERIR log P1]. Pergunta provável: por que 60 s em cada vértice? Resposta: é o P03; o retorno a A não exige segunda espera. -->

---

# Projeto 1 — o que será demonstrado
## Decolagem, quadrado, permanências, retorno e pouso

- Decolagem vertical e estabilização em A.
- A→B→C→D→A com quatro permanências de 60 s.
- Retorno, pouso suave e confirmação por telemetria.
- Métricas: erro de altura, trajetória, fechamento, tempos e vz no toque.
- Evidência: [INSERIR log P1] e [INSERIR vídeo P1].

**Antes do P2:** P01–P06 / comprovados / em voo real

<!-- Tempo: 45 s. Falar: o P1 é critério de progressão; não é opcional. Evidência: placeholders. Pergunta provável: e se o quadrado não fechar? Resposta: registrar o erro e reiniciar a permanência afetada. -->

---

# Projeto 2 — percepção
## Câmera real, cores-alvo e rejeição de não alvo

- Câmera do Mini 4 Pro; FOV e resolução documentados.
- Segmentação HSV + filtro de área + confirmação temporal.
- Iluminação e oclusão: busca ativa e não contagem de tempo inválido.
- Falsos positivos/negativos medidos em matriz de confusão.
- Evidência: [INSERIR imagens de detecção] e [INSERIR matriz].

**Erro crítico:** Não contar / um balão / não alvo

<!-- Tempo: 60 s. Falar: a percepção é a entrada da malha; explicar HSV, confirmação e oclusão. Evidência: placeholders. Pergunta provável: como lidar com luz ruim? Resposta: exposição, filtros e confirmação temporal. -->

---

# Projeto 2 — distância e incerteza
## 0 < d ≤ 0,05 m por 60 s, com referência independente

- d = menor distância entre a bexiga e o envelope, incluindo hélices.
- Estimativa: tamanho aparente + calibração da câmera + pose.
- Incerteza: calibração, segmentação, pose, deformação e tempo.
- Referência independente (laser/estação total) só para avaliação (R05).
- Contagem reinicia ao sair da faixa, perder alvo ou colidir.

**Não confundir:** Estimativa / não é / evidência

<!-- Tempo: 60 s. Falar: o critério de 5 cm exige método de medição e incerteza; a referência não pode alimentar o algoritmo. Evidência: [INSERIR planilha de referência]. Pergunta provável: qual a precisão? Resposta: declarar o orçamento de incerteza; não presumir centímetros. -->

---

# Projeto 2 — controle e supervisão
## Busca, seleção, aproximação, permanência, afastamento

- Controle relativo ao alvo; acompanha movimento lento do balão.
- Supervisão: obstáculos, não alvo, tempo, enlace e bateria.
- Falha: abortar, pairar ou pousar seguro; sem GNSS como solução interna.
- Estados: espera, decolagem, busca, seleção, aproximação, permanência, afastamento, retorno, pouso, concluído, falha.
- Evidência: [INSERIR log P2] e [INSERIR vídeo P2].

**Segurança:** Uma colisão / não é / neutralização

<!-- Tempo: 60 s. Falar: a supervisão é o que impede o drone de insistir em uma condição inválida. Evidência: placeholders. Pergunta provável: como voltar sem GNSS? Resposta: referência local e pouso seguro. -->

---

# Integração DJI — caminho e limites
## Aplicação Android ↔ controle ↔ enlace ↔ aeronave

- Lógica de missão separada do adaptador DJI Mobile SDK.
- Latência, timeout e perda de enlace documentados.
- Testes sem aeronave, mocks e voo real identificados separadamente.
- [INSERIR versão do SDK e APIs efetivamente exercitadas].
- [INSERIR evidência de compilação/execução no dispositivo].

![w:900](arquitetura_dji.png)

> Adaptador e simulador compartilham as interfaces da missão.

<!-- Tempo: 45 s. Falar: a aplicação não roda no controlador de voo; roda no Android e comanda via SDK. Evidência: placeholders. Pergunta provável: qual SDK? Resposta: DJI Mobile SDK para Android, versão a documentar. -->

---

# Verificação — cenários e métricas
## Plano antes da demonstração; resultados sem invenção

- P1: altura, trajetória, fechamento, 4×60 s e vz no toque.
- P2: 1 balão; múltiplos + não alvo; ausência; iluminação/oclusão; alvo perto de obstáculo; perda de detecção; perda de enlace/tempo.
- Métricas: acertos/erros, alvos concluídos, eventos indevidos, colisões, tempo, distância mínima e erro de estimação.
- Resultados: [INSERIR tabela] — nenhum número foi inventado.

**Regra:** Simulação e voo / em tabelas / separadas

<!-- Tempo: 60 s. Falar: os cenários vêm do item 52; cada um tem métrica e critério. Evidência: tabela a preencher. Pergunta provável: játêm resultados? Resposta: não; esta entrega é modelo + plano + apresentação. -->

---

# Rastreabilidade — requisito → função → teste
## A matriz completa está no relatório

- P01 → HoverController → T-P01; P03 → ControlarPermanencia → T-P03.
- P05 → SafetySupervisor → T-P05; P06 → modelo + logs → validação.
- R02 → ColorDetector → T-R02; R04 → DistanceEstimator/Hover → T-R04/T-R09.
- R05 → DistanceEstimator → T-R10; R07 → FailureHandler → T-R07/T-R08.
- Limitação: código e voo real ainda são pendências desta entrega.

**Matriz:** 15 requisitos / mapeados / para testes

<!-- Tempo: 30 s. Falar: cada requisito tem função, elemento, arquivo previsto e teste. Evidência: RESOLUCAO.md. Pergunta provável: onde está a matriz? Resposta: seção 13 do relatório. -->

---

# Conclusão
## O que está pronto, o que falta e como reproduzir

- Modelo SysML 0–4 validado com `sysml -strict`.
- Arquitetura dos dois projetos e critérios quantitativos definidos.
- Falta: código do adaptador, ensaios e voo real com evidências.
- Reprodutibilidade e uso de IA declarados no relatório.
- Próximo passo: executar P1, depois P2, registrando logs e vídeo.

**Próximo passo:** P1 em voo real / antes do / P2

<!-- Tempo: 20 s. Falar: fechar com o que foi entregue e o que depende de voo. Evidência: nenhuma. Pergunta provável: qual o maior risco? Resposta: iluminação/oclusão e latência do SDK. -->

---

# Backup B1 — estados da missão
## EstadoMissaoP2 e transições de falha

- Nominais: espera → decolagem → busca → seleção → aproximação → permanência → afastamento → busca.
- Término: busca → retorno → pouso → concluído.
- Falha: decolagem, busca, seleção, aproximação, permanência, afastamento e retorno.
- O timer de 60 s só conta em permanência com alvo confirmado e d na faixa.

**Modelo:** EstadoMissaoP2 / no nível n

<!-- Backup para perguntas sobre estados e transições de falha. -->

---

# Backup B2 — contratos de interface
## Entradas e saídas das funções críticas

- EstimarDistancia: DetectionSet + PoseEstimate → DistanceEstimate (10 Hz).
- Supervisionar: estado + distância + obstáculos + bateria + enlace → SafetyVerdict (10 Hz).
- ControlarPermanencia: distância + tempo → HoverCommand (10–20 Hz).
- EnviarComando: FlightCommand → CommandAck (timeout/perda de enlace).

**Contrato:** Tipos, taxa, / erro e teste / no nível 4

<!-- Backup para perguntas sobre interfaces e taxas. -->

---

# Backup B3 — incerteza da distância
## Orçamento e validação independente

- u_d² = u_cal² + u_seg² + u_pose² + u_deform² + u_tempo².
- Calibração da câmera, segmentação da bexiga, pose, deformação e sincronização.
- Referência: laser/trena ou estação total, fora do algoritmo.
- Critério: 60 s contínuos em 0 < d ≤ 0,05 m, sem colisão.

**R05:** A referência / não alimenta / o detector

<!-- Backup para perguntas sobre incerteza e isolamento da verdade. -->

---

# Backup B4 — testes de falha
## O que induzir e o que observar

- Perda de detecção: timer reinicia; busca ativa; sem contagem indevida.
- Alvo perto de obstáculo: margem de segurança e abortar se necessário.
- Perda de enlace: timeout, pairar e pouso seguro.
- Bateria baixa/tempo excedido: retorno ou pouso seguro.
- Registrar evento, estado, distância, tempo e ação tomada.

**Evidência:** Log + vídeo / do caso / de falha

<!-- Backup para perguntas sobre tratamento de falhas. -->
