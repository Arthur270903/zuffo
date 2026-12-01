# Diagramas SysML v2 — DJI F450 (Questão 8)

Modelo: [`drone_f450_niveis.sysml`](drone_f450_niveis.sysml)

Validação: `sysml -strict -validate drone_f450_niveis.sysml` → sem erros.

Os diagramas usam a **paleta A — sóbria/técnica**, fundo e blocos brancos,
bordas em cinza-ardósia e roteamento ortogonal (`splines=ortho`), inspirado na
decomposição funcional da imagem de referência.

## Nível 0 — visão caixa-preta (contexto)

O drone é representado como uma única entidade. As interfaces externas são:

- **Piloto:** comandos do rádio controle (RF 2,4 GHz) e indicadores locais (LEDs/buzzer).
- **Estação de solo:** comandos/parâmetros e telemetria.
- **Constelação GNSS:** sinais de rádio-navegação (L1/L2).
- **Bateria LiPo:** alimentação 3S/4S.
- **Ambiente físico:** pressão, vento, campo magnético, gravidade, empuxo e calor.

![Diagrama SysML Nível 0](nivel0.png)

## Nível 1 — decomposição funcional

Sete macroblocos e os fluxos internos:

1. **Sistema de Energia** — armazena, regula, distribui e monitora a energia.
2. **Sistema de Sensoriamento** — mede o estado do drone e do ambiente (IMU, magnetômetro, barômetro, GPS).
3. **Sistema de Processamento e Controle** — firmware de voo, fusão sensorial, estimativa de atitude/posição e controle/missão.
4. **Sistema de Comunicação** — comandos do rádio controle, telemetria e atualização de parâmetros.
5. **Sistema de Atuação** — ESCs, rotação das hélices, empuxo e torque.
6. **Estrutura Mecânica** — chassi, braços e suportes; sustenta e absorve esforços.
7. **Carga Útil (Payload)** — equipamentos da missão; compartilha energia e comunicação.

As cores das setas seguem a legenda: energia, informação, controle, telemetria e
saída física. As interfaces externas aparecem como caixas tracejadas.

![Diagrama SysML Nível 1](nivel1.png)

## Arquivos vetoriais

- [`nivel0.svg`](nivel0.svg)
- [`nivel1.svg`](nivel1.svg)

Para regerar tudo:

```bash
python3 build_diagramas.py
```
