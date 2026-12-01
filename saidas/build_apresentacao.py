#!/usr/bin/env python3
"""Gera a apresentação P2/PSI3442 em Markdown (Marp) e PPTX.

O PPTX é produzido a partir de um `.fodp` (OpenDocument flat XML) gerado
aqui e convertido pelo LibreOffice. Não depende de python-pptx, pandoc ou
marp. As imagens dos níveis 0–4 são embutidas no `.fodp` em base64.
"""

from __future__ import annotations

import base64
import html
import io
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
MD = ROOT / "apresentacao.md"
FODP = ROOT / "apresentacao.fodp"
PPTX = ROOT / "apresentacao.pptx"
PDF = ROOT / "apresentacao.pdf"

# Paleta dos diagramas.
INK = "#0F172A"
INK_SOFT = "#475569"
MUTED = "#64748B"
PANEL = "#F1F5F9"
BORDER = "#CBD5E1"
WHITE = "#FFFFFF"
ENERGIA = "#B45309"
INFORMACAO = "#1D4ED8"
CONTROLE = "#9F1239"
TELEMETRIA = "#0F766E"
FISICO = "#6D28D9"

PAGE_W = 33.867  # cm (16:9)
PAGE_H = 19.05


SLIDES = [
    {
        "layout": "cover",
        "title": "Missão Balões com DJI Mini 4 Pro",
        "subtitle": "P2/PSI3442 — Projeto de Sistemas Embarcados",
        "lines": [
            "Arthur Santos Alencar — 13684745",
            "Isis Katherine Jardim Alves Moreira — 14580626",
            "Larissa Scomparim Sueiro — 14587234",
            "Entrega final — 04/12/2026",
        ],
        "note": (
            "Tempo: 15 s. Falar: apresentar a equipe, o problema e o objetivo "
            "da missão. Evidência: nenhuma. Pergunta provável: qual é o "
            "critério de sucesso? Resposta: 0 < d ≤ 0,05 m por 60 s, sem colisão."
        ),
    },
    {
        "layout": "text",
        "title": "O problema: 5 cm por 60 segundos",
        "subtitle": "Identificar, aproximar, permanecer e passar ao próximo alvo",
        "bullets": [
            "Identificar balões de cores-alvo em uma sala de aula.",
            "Aproximar até 0 < d ≤ 0,05 m entre a bexiga e o envelope do drone, incluindo hélices.",
            "Permanecer 60 s contínuos, sem colisão; reiniciar se sair da faixa, perder o alvo ou colidir.",
            "Dois projetos: P01–P06 (familiarização) e R01–R09 (balões).",
            "Simulação é preparação; a evidência exigida é o voo real.",
        ],
        "key_label": "Critério de sucesso",
        "key": "0 < d ≤ 0,05 m\npor 60 s contínuos\nsem colisão",
        "note": (
            "Tempo: 45 s. Falar: explicar o risco baloeiro, a distância e o "
            "tempo. Evidência: [INSERIR foto da sala/balões]. Pergunta "
            "provável: por que 5 cm? Resposta: é o critério do enunciado; a "
            "incerteza da medição precisa ser declarada."
        ),
    },
    {
        "layout": "text",
        "title": "Método: sistêmico + espiral",
        "subtitle": "Do conceito à verificação, com revisão a cada ciclo",
        "bullets": [
            "Ciclo 1 — conceito: fronteira, requisitos, riscos e critérios.",
            "Ciclo 2 — arquitetura: níveis 0/1/2, interfaces e estados.",
            "Ciclo 3 — implementação: níveis 3/4, módulos e contratos.",
            "Ciclo 4 — verificação: cenários, métricas, falhas e revisão.",
            "Malha fechada: imagem → percepção → decisão → comando → movimento.",
        ],
        "key_label": "Por que espiral?",
        "key": "Risco controlado:\nP1 primeiro,\ndepois P2",
        "note": (
            "Tempo: 30 s. Falar: o método não é linear; cada ciclo revisa "
            "requisitos e riscos. Evidência: nenhuma. Pergunta provável: onde "
            "entra a IA? Resposta: apoio à modelagem/código, com revisão da equipe."
        ),
    },
    {
        "layout": "image",
        "title": "Nível 0 — fronteira do sistema",
        "subtitle": "Drone + aplicação de missão; atores, energia e informação",
        "image": "nivel0.png",
        "caption": (
            "Operador, estação de solo, simulador, bateria e ambiente. "
            "A verdade de referência do simulador não entra no algoritmo (R05)."
        ),
        "note": (
            "Tempo: 60 s. Falar: o drone é caixa-preta; a aplicação de missão "
            "faz parte do sistema de interesse. Destacar o isolamento da "
            "verdade de referência. Evidência: nivel0.png. Pergunta provável: "
            "o simulador substitui o voo? Resposta: não, é preparação."
        ),
    },
    {
        "layout": "image",
        "title": "Nível 1 — sete macroblocos",
        "subtitle": "A mesma decomposição da P1, atualizada para o Mini 4 Pro",
        "image": "nivel1.png",
        "caption": (
            "Energia, sensoriamento/percepção, processamento, comunicação, "
            "atuação, estrutura e carga útil. Malha fechada nos fluxos."
        ),
        "note": (
            "Tempo: 60 s. Falar: percorrer os sete blocos e apontar a malha "
            "fechada. Evidência: nivel1.png. Pergunta provável: onde está a "
            "visão? Resposta: sensoriamento/percepção, com câmera real ou simulada."
        ),
    },
    {
        "layout": "image",
        "title": "Nível 2 — subsistemas",
        "subtitle": "18 subsistemas derivados dos sete macroblocos",
        "image": "nivel2.png",
        "caption": (
            "Composição estrutural sem setas: cada bloco do nível 1 é "
            "detalhado em subsistemas funcionais."
        ),
        "note": (
            "Tempo: 45 s. Falar: o nível 2 mostra o que cada macrobloco faz "
            "internamente. Evidência: nivel2.png. Pergunta provável: por que "
            "sem fluxos? Resposta: para evitar emaranhado; os contratos estão no nível 4."
        ),
    },
    {
        "layout": "image",
        "title": "Nível 3 — módulos e serviços",
        "subtitle": "37 módulos/classes/serviços alocados às funções do nível 2",
        "image": "nivel3.png",
        "caption": (
            "Cada função do nível 2 aponta para módulos implementáveis. "
            "As interfaces e erros são fixados no nível 4."
        ),
        "note": (
            "Tempo: 45 s. Falar: o nível 3 é a ponte para o código; os nomes "
            "dos módulos correspondem às classes/serviços previstos. Evidência: "
            "nivel3.png. Pergunta provável: isso já é código? Resposta: não, é arquitetura."
        ),
    },
    {
        "layout": "image",
        "title": "Nível 4 — contratos das funções folha",
        "subtitle": "13 funções com entradas, saídas, taxa, erro e teste",
        "image": "nivel4.png",
        "caption": (
            "Exemplo: EstimarDistancia recebe detecções + pose, publica a 10 Hz "
            "e trata detecção inválida/geometria inconsistente."
        ),
        "note": (
            "Tempo: 60 s. Falar: o nível 4 fecha a decomposição; cada folha é "
            "implementável e verificável. Evidência: nivel4.png. Pergunta "
            "provável: por que parar no nível 4? Resposta: as folhas já têm contrato testável."
        ),
    },
    {
        "layout": "image_right",
        "title": "Projeto 1 — trajetória e critérios",
        "subtitle": "A(0,0) → B(1,50,0) → C(1,50,1,50) → D(0,1,50) → A",
        "bullets": [
            "Altura de 1,80 m em todos os vértices.",
            "60 s contínuos em A, B, C e D; sem segunda espera no retorno a A.",
            "Tolerâncias: ±0,20 m; 1,80 ±0,10 m; |v| ≤ 0,10 m/s; |vz| ≤ 0,30 m/s.",
            "Contagem reinicia se a tolerância for excedida.",
        ],
        "image": "trajetoria_p1.png",
        "caption": "Quadrado de 1,50 m, visto de cima.",
        "note": (
            "Tempo: 45 s. Falar: percorrer o quadrado e citar as tolerâncias. "
            "Evidência: [INSERIR log P1]. Pergunta provável: por que 60 s em "
            "cada vértice? Resposta: é o P03; o retorno a A não exige segunda espera."
        ),
    },
    {
        "layout": "text",
        "title": "Projeto 1 — o que será demonstrado",
        "subtitle": "Decolagem, quadrado, permanências, retorno e pouso",
        "bullets": [
            "Decolagem vertical e estabilização em A.",
            "A→B→C→D→A com quatro permanências de 60 s.",
            "Retorno, pouso suave e confirmação por telemetria.",
            "Métricas: erro de altura, trajetória, fechamento, tempos e vz no toque.",
            "Evidência: [INSERIR log P1] e [INSERIR vídeo P1].",
        ],
        "key_label": "Antes do P2",
        "key": "P01–P06\ncomprovados\nem voo real",
        "note": (
            "Tempo: 45 s. Falar: o P1 é critério de progressão; não é opcional. "
            "Evidência: placeholders. Pergunta provável: e se o quadrado não "
            "fechar? Resposta: registrar o erro e reiniciar a permanência afetada."
        ),
    },
    {
        "layout": "text",
        "title": "Projeto 2 — percepção",
        "subtitle": "Câmera real, cores-alvo e rejeição de não alvo",
        "bullets": [
            "Câmera do Mini 4 Pro; FOV e resolução documentados.",
            "Segmentação HSV + filtro de área + confirmação temporal.",
            "Iluminação e oclusão: busca ativa e não contagem de tempo inválido.",
            "Falsos positivos/negativos medidos em matriz de confusão.",
            "Evidência: [INSERIR imagens de detecção] e [INSERIR matriz].",
        ],
        "key_label": "Erro crítico",
        "key": "Não contar\num balão\nnão alvo",
        "note": (
            "Tempo: 60 s. Falar: a percepção é a entrada da malha; explicar "
            "HSV, confirmação e oclusão. Evidência: placeholders. Pergunta "
            "provável: como lidar com luz ruim? Resposta: exposição, filtros e confirmação temporal."
        ),
    },
    {
        "layout": "text",
        "title": "Projeto 2 — distância e incerteza",
        "subtitle": "0 < d ≤ 0,05 m por 60 s, com referência independente",
        "bullets": [
            "d = menor distância entre a bexiga e o envelope, incluindo hélices.",
            "Estimativa: tamanho aparente + calibração da câmera + pose.",
            "Incerteza: calibração, segmentação, pose, deformação e tempo.",
            "Referência independente (laser/estação total) só para avaliação (R05).",
            "Contagem reinicia ao sair da faixa, perder alvo ou colidir.",
        ],
        "key_label": "Não confundir",
        "key": "Estimativa\nnão é\nevidência",
        "note": (
            "Tempo: 60 s. Falar: o critério de 5 cm exige método de medição e "
            "incerteza; a referência não pode alimentar o algoritmo. Evidência: "
            "[INSERIR planilha de referência]. Pergunta provável: qual a precisão? "
            "Resposta: declarar o orçamento de incerteza; não presumir centímetros."
        ),
    },
    {
        "layout": "text",
        "title": "Projeto 2 — controle e supervisão",
        "subtitle": "Busca, seleção, aproximação, permanência, afastamento",
        "bullets": [
            "Controle relativo ao alvo; acompanha movimento lento do balão.",
            "Supervisão: obstáculos, não alvo, tempo, enlace e bateria.",
            "Falha: abortar, pairar ou pousar seguro; sem GNSS como solução interna.",
            "Estados: espera, decolagem, busca, seleção, aproximação, permanência, afastamento, retorno, pouso, concluído, falha.",
            "Evidência: [INSERIR log P2] e [INSERIR vídeo P2].",
        ],
        "key_label": "Segurança",
        "key": "Uma colisão\nnão é\nneutralização",
        "note": (
            "Tempo: 60 s. Falar: a supervisão é o que impede o drone de insistir "
            "em uma condição inválida. Evidência: placeholders. Pergunta "
            "provável: como voltar sem GNSS? Resposta: referência local e pouso seguro."
        ),
    },
    {
        "layout": "image_right",
        "title": "Integração DJI — caminho e limites",
        "subtitle": "Aplicação Android ↔ controle ↔ enlace ↔ aeronave",
        "bullets": [
            "Lógica de missão separada do adaptador DJI Mobile SDK.",
            "Latência, timeout e perda de enlace documentados.",
            "Testes sem aeronave, mocks e voo real identificados separadamente.",
            "[INSERIR versão do SDK e APIs efetivamente exercitadas].",
            "[INSERIR evidência de compilação/execução no dispositivo].",
        ],
        "image": "arquitetura_dji.png",
        "caption": "Adaptador e simulador compartilham as interfaces da missão.",
        "note": (
            "Tempo: 45 s. Falar: a aplicação não roda no controlador de voo; "
            "roda no Android e comanda via SDK. Evidência: placeholders. Pergunta "
            "provável: qual SDK? Resposta: DJI Mobile SDK para Android, versão a documentar."
        ),
    },
    {
        "layout": "text",
        "title": "Verificação — cenários e métricas",
        "subtitle": "Plano antes da demonstração; resultados sem invenção",
        "bullets": [
            "P1: altura, trajetória, fechamento, 4×60 s e vz no toque.",
            "P2: 1 balão; múltiplos + não alvo; ausência; iluminação/oclusão; alvo perto de obstáculo; perda de detecção; perda de enlace/tempo.",
            "Métricas: acertos/erros, alvos concluídos, eventos indevidos, colisões, tempo, distância mínima e erro de estimação.",
            "Resultados: [INSERIR tabela] — nenhum número foi inventado.",
        ],
        "key_label": "Regra",
        "key": "Simulação e voo\nem tabelas\nseparadas",
        "note": (
            "Tempo: 60 s. Falar: os cenários vêm do item 52; cada um tem métrica "
            "e critério. Evidência: tabela a preencher. Pergunta provável: já"
            "têm resultados? Resposta: não; esta entrega é modelo + plano + apresentação."
        ),
    },
    {
        "layout": "text",
        "title": "Rastreabilidade — requisito → função → teste",
        "subtitle": "A matriz completa está no relatório",
        "bullets": [
            "P01 → HoverController → T-P01; P03 → ControlarPermanencia → T-P03.",
            "P05 → SafetySupervisor → T-P05; P06 → modelo + logs → validação.",
            "R02 → ColorDetector → T-R02; R04 → DistanceEstimator/Hover → T-R04/T-R09.",
            "R05 → DistanceEstimator → T-R10; R07 → FailureHandler → T-R07/T-R08.",
            "Limitação: código e voo real ainda são pendências desta entrega.",
        ],
        "key_label": "Matriz",
        "key": "15 requisitos\nmapeados\npara testes",
        "note": (
            "Tempo: 30 s. Falar: cada requisito tem função, elemento, arquivo "
            "previsto e teste. Evidência: RESOLUCAO.md. Pergunta provável: onde "
            "está a matriz? Resposta: seção 13 do relatório."
        ),
    },
    {
        "layout": "text",
        "title": "Conclusão",
        "subtitle": "O que está pronto, o que falta e como reproduzir",
        "bullets": [
            "Modelo SysML 0–4 validado com `sysml -strict`.",
            "Arquitetura dos dois projetos e critérios quantitativos definidos.",
            "Falta: código do adaptador, ensaios e voo real com evidências.",
            "Reprodutibilidade e uso de IA declarados no relatório.",
            "Próximo passo: executar P1, depois P2, registrando logs e vídeo.",
        ],
        "key_label": "Próximo passo",
        "key": "P1 em voo real\nantes do\nP2",
        "note": (
            "Tempo: 20 s. Falar: fechar com o que foi entregue e o que depende "
            "de voo. Evidência: nenhuma. Pergunta provável: qual o maior risco? "
            "Resposta: iluminação/oclusão e latência do SDK."
        ),
    },
    {
        "layout": "text",
        "title": "Backup B1 — estados da missão",
        "subtitle": "EstadoMissaoP2 e transições de falha",
        "bullets": [
            "Nominais: espera → decolagem → busca → seleção → aproximação → permanência → afastamento → busca.",
            "Término: busca → retorno → pouso → concluído.",
            "Falha: decolagem, busca, seleção, aproximação, permanência, afastamento e retorno.",
            "O timer de 60 s só conta em permanência com alvo confirmado e d na faixa.",
        ],
        "key_label": "Modelo",
        "key": "EstadoMissaoP2\nno nível n",
        "note": "Backup para perguntas sobre estados e transições de falha.",
    },
    {
        "layout": "text",
        "title": "Backup B2 — contratos de interface",
        "subtitle": "Entradas e saídas das funções críticas",
        "bullets": [
            "EstimarDistancia: DetectionSet + PoseEstimate → DistanceEstimate (10 Hz).",
            "Supervisionar: estado + distância + obstáculos + bateria + enlace → SafetyVerdict (10 Hz).",
            "ControlarPermanencia: distância + tempo → HoverCommand (10–20 Hz).",
            "EnviarComando: FlightCommand → CommandAck (timeout/perda de enlace).",
        ],
        "key_label": "Contrato",
        "key": "Tipos, taxa,\nerro e teste\nno nível 4",
        "note": "Backup para perguntas sobre interfaces e taxas.",
    },
    {
        "layout": "text",
        "title": "Backup B3 — incerteza da distância",
        "subtitle": "Orçamento e validação independente",
        "bullets": [
            "u_d² = u_cal² + u_seg² + u_pose² + u_deform² + u_tempo².",
            "Calibração da câmera, segmentação da bexiga, pose, deformação e sincronização.",
            "Referência: laser/trena ou estação total, fora do algoritmo.",
            "Critério: 60 s contínuos em 0 < d ≤ 0,05 m, sem colisão.",
        ],
        "key_label": "R05",
        "key": "A referência\nnão alimenta\no detector",
        "note": "Backup para perguntas sobre incerteza e isolamento da verdade.",
    },
    {
        "layout": "text",
        "title": "Backup B4 — testes de falha",
        "subtitle": "O que induzir e o que observar",
        "bullets": [
            "Perda de detecção: timer reinicia; busca ativa; sem contagem indevida.",
            "Alvo perto de obstáculo: margem de segurança e abortar se necessário.",
            "Perda de enlace: timeout, pairar e pouso seguro.",
            "Bateria baixa/tempo excedido: retorno ou pouso seguro.",
            "Registrar evento, estado, distância, tempo e ação tomada.",
        ],
        "key_label": "Evidência",
        "key": "Log + vídeo\ndo caso\nde falha",
        "note": "Backup para perguntas sobre tratamento de falhas.",
    },
]


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def md_slide(slide: dict) -> str:
    lines: list[str] = []
    if slide["layout"] == "cover":
        lines.append(f"# {slide['title']}")
        lines.append(f"## {slide['subtitle']}")
        lines.append("")
        for line in slide.get("lines", []):
            lines.append(f"**{line}**  ")
    else:
        lines.append(f"# {slide['title']}")
        if slide.get("subtitle"):
            lines.append(f"## {slide['subtitle']}")
        lines.append("")
        for bullet in slide.get("bullets", []):
            lines.append(f"- {bullet}")
        if slide.get("image"):
            lines.append("")
            lines.append(f"![w:900]({slide['image']})")
        if slide.get("caption"):
            lines.append("")
            lines.append(f"> {slide['caption']}")
        if slide.get("key"):
            lines.append("")
            lines.append(f"**{slide.get('key_label', 'Mensagem-chave')}:** " + slide["key"].replace("\n", " / "))
    lines.append("")
    lines.append(f"<!-- {slide['note']} -->")
    return "\n".join(lines)


def write_markdown() -> None:
    header = (
        "---\n"
        "marp: true\n"
        "theme: default\n"
        "paginate: true\n"
        "size: 16:9\n"
        "header: 'P2/PSI3442 — Missão Balões com DJI Mini 4 Pro'\n"
        "footer: 'Arthur · Isis · Larissa — 04/12/2026'\n"
        "---\n\n"
    )
    body = "\n\n---\n\n".join(md_slide(slide) for slide in SLIDES)
    MD.write_text(header + body + "\n", encoding="utf-8")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    base = "/usr/share/fonts/truetype/dejavu/DejaVuSans"
    path = base + ("-Bold.ttf" if bold else ".ttf")
    return ImageFont.truetype(path, size)


def make_trajectory() -> None:
    width, height = 1200, 800
    img = Image.new("RGB", (width, height), WHITE)
    draw = ImageDraw.Draw(img)
    left, top, size = 190, 110, 520

    draw.rectangle([left, top, left + size, top + size], outline=BORDER, width=3)
    for i in range(5):
        x = left + size * i / 4
        y = top + size * i / 4
        draw.line([(x, top), (x, top + size)], fill="#E2E8F0", width=1)
        draw.line([(left, y), (left + size, y)], fill="#E2E8F0", width=1)

    pts = {
        "A": (left, top + size),
        "B": (left + size, top + size),
        "C": (left + size, top),
        "D": (left, top),
    }
    order = ["A", "B", "C", "D", "A"]
    for a, b in zip(order, order[1:]):
        x1, y1 = pts[a]
        x2, y2 = pts[b]
        draw.line([(x1, y1), (x2, y2)], fill=INFORMACAO, width=6)
        # seta
        dx, dy = x2 - x1, y2 - y1
        length = max((dx * dx + dy * dy) ** 0.5, 1)
        ux, uy = dx / length, dy / length
        px, py = x2 - 22 * ux, y2 - 22 * uy
        draw.polygon(
            [(x2, y2), (px - 10 * uy, py + 10 * ux), (px + 10 * uy, py - 10 * ux)],
            fill=INFORMACAO,
        )
    for name, (x, y) in pts.items():
        draw.ellipse([x - 9, y - 9, x + 9, y + 9], fill=WHITE, outline=CONTROLE, width=4)
        draw.text((x + 14, y - 30), name, fill=CONTROLE, font=font(30, True))

    draw.text((left + size / 2 - 70, top + size + 70), "1,50 m", fill=INK_SOFT, font=font(24))
    draw.line([(left, top + size + 40), (left + size, top + size + 40)], fill=INK_SOFT, width=2)
    draw.text((left - 110, top + size / 2), "1,50 m", fill=INK_SOFT, font=font(24))
    draw.line([(left - 45, top), (left - 45, top + size)], fill=INK_SOFT, width=2)
    draw.text((left, 30), "Trajetória vista de cima — altura 1,80 m", fill=INK, font=font(30, True))
    draw.text((left, 730), "60 s em A, B, C e D; retorno a A sem segunda espera.", fill=MUTED, font=font(20))
    img.save(ROOT / "trajetoria_p1.png")


def make_dji_link() -> None:
    width, height = 1200, 520
    img = Image.new("RGB", (width, height), WHITE)
    draw = ImageDraw.Draw(img)
    boxes = [
        ("Aplicação\nAndroid", "missão", left := 40, 150, 250, 150),
        ("Controle\nremoto", "compatível", 380, 150, 200, 150),
        ("Enlace\nDJI", "ar ↔ solo", 670, 150, 160, 150),
        ("Mini 4 Pro", "câmera/sensores", 920, 150, 220, 150),
    ]
    for title, sub, x, y, w, h in boxes:
        draw.rounded_rectangle([x, y, x + w, y + h], radius=18, fill=PANEL, outline=BORDER, width=3)
        title_box = draw.multiline_textbbox((0, 0), title, font=font(24, True), align="center")
        tw = title_box[2] - title_box[0]
        draw.multiline_text((x + (w - tw) / 2, y + 25), title, fill=INK, font=font(24, True), align="center")
        sw = draw.textlength(sub, font=font(17))
        draw.text((x + (w - sw) / 2, y + h - 45), sub, fill=INK_SOFT, font=font(17))
    for x1, x2, color in [(290, 380, INFORMACAO), (580, 670, INFORMACAO), (830, 920, INFORMACAO)]:
        draw.line([(x1, 225), (x2, 225)], fill=color, width=7)
        draw.polygon([(x2, 225), (x2 - 18, 214), (x2 - 18, 236)], fill=color)
        draw.line([(x2, 275), (x1, 275)], fill=TELEMETRIA, width=7)
        draw.polygon([(x1, 275), (x1 + 18, 264), (x1 + 18, 286)], fill=TELEMETRIA)
    draw.text((40, 55), "Caminho de integração e adaptação", fill=INK, font=font(30, True))
    draw.text((40, 360), "DJI Mobile SDK", fill=INFORMACAO, font=font(22, True))
    draw.text((40, 392), "MissionPlanner / SafetySupervisor / HoverController", fill=INK_SOFT, font=font(18))
    draw.text((40, 440), "SimulatorAdapter implementa as mesmas interfaces para teste.", fill=MUTED, font=font(18))
    img.save(ROOT / "arquitetura_dji.png")


def make_assets() -> None:
    make_trajectory()
    make_dji_link()


def image_bytes(path: Path, max_width: int = 1800) -> tuple[bytes, int, int]:
    with Image.open(path) as image:
        image = image.convert("RGB")
        if image.width > max_width:
            ratio = max_width / image.width
            image = image.resize((max_width, int(image.height * ratio)), Image.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        return buffer.getvalue(), image.width, image.height


def par(text: str, style: str = "Pbody") -> str:
    return f'<text:p text:style-name="{style}">{esc(text)}</text:p>'


def text_frame(
    x: float,
    y: float,
    w: float,
    h: float,
    paragraphs: list[str],
    *,
    style: str = "grText",
    name: str = "Texto",
) -> str:
    return (
        f'<draw:frame draw:name="{esc(name)}" text:anchor-type="page" '
        f'draw:style-name="{style}" svg:x="{x:.3f}cm" svg:y="{y:.3f}cm" '
        f'svg:width="{w:.3f}cm" svg:height="{h:.3f}cm">'
        '<draw:text-box>'
        + "".join(paragraphs)
        + "</draw:text-box></draw:frame>"
    )


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    style: str,
    name: str = "Forma",
) -> str:
    return (
        f'<draw:rect draw:name="{esc(name)}" text:anchor-type="page" '
        f'draw:style-name="{style}" svg:x="{x:.3f}cm" svg:y="{y:.3f}cm" '
        f'svg:width="{w:.3f}cm" svg:height="{h:.3f}cm"/>'
    )


def image_frame(
    path: Path,
    x: float,
    y: float,
    w: float,
    h: float,
    name: str = "Imagem",
) -> tuple[str, float, float]:
    data, px_w, px_h = image_bytes(path)
    b64 = base64.b64encode(data).decode("ascii")
    frame = (
        f'<draw:frame draw:name="{esc(name)}" text:anchor-type="page" '
        f'draw:style-name="grImage" svg:x="{x:.3f}cm" svg:y="{y:.3f}cm" '
        f'svg:width="{w:.3f}cm" svg:height="{h:.3f}cm">'
        "<draw:image>"
        f"<office:binary-data>{b64}</office:binary-data>"
        "</draw:image></draw:frame>"
    )
    return frame, px_w, px_h


def fitted_box(px_w: int, px_h: int, x: float, y: float, w: float, h: float) -> tuple[float, float, float, float]:
    scale = min(w / px_w, h / px_h)
    width = px_w * scale
    height = px_h * scale
    return x + (w - width) / 2, y + (h - height) / 2, width, height


def slide_xml(slide: dict, index: int, total: int) -> str:
    layout = slide["layout"]
    parts: list[str] = []

    if layout == "cover":
        parts.append(rect(0, 0, PAGE_W, PAGE_H, "grCover", "Fundo"))
        parts.append(rect(1.8, 12.4, 5.4, 0.18, "grAccent", "Linha"))
        parts.append(
            text_frame(
                1.8,
                3.4,
                29.5,
                3.0,
                [par(slide["title"], "PcoverTitle")],
                name="Titulo",
            )
        )
        parts.append(
            text_frame(
                1.9,
                6.5,
                28.0,
                1.4,
                [par(slide["subtitle"], "PcoverSub")],
                name="Subtitulo",
            )
        )
        parts.append(
            text_frame(
                1.9,
                13.0,
                29.0,
                4.0,
                [par(line, "PcoverLine") for line in slide.get("lines", [])],
                name="Equipe",
            )
        )
    else:
        parts.append(rect(0, 0, PAGE_W, 2.55, "grHeader", "Cabecalho"))
        parts.append(rect(0, 2.55, PAGE_W, 0.12, "grAccent", "Linha"))
        parts.append(
            text_frame(
                1.5,
                0.45,
                30.5,
                1.3,
                [par(slide["title"], "Ptitle")],
                name="Titulo",
            )
        )
        if slide.get("subtitle"):
            parts.append(
                text_frame(
                    1.55,
                    1.55,
                    30.0,
                    0.8,
                    [par(slide["subtitle"], "Psubtitle")],
                    name="Subtitulo",
                )
            )

        if layout == "image":
            path = ROOT / slide["image"]
            data, px_w, px_h = image_bytes(path)
            ix, iy, iw, ih = fitted_box(px_w, px_h, 1.4, 3.2, 31.0, 13.0)
            frame, _, _ = image_frame(path, ix, iy, iw, ih, "Diagrama")
            parts.append(frame)
            parts.append(
                text_frame(
                    1.6,
                    16.7,
                    30.6,
                    1.2,
                    [par(slide.get("caption", ""), "Pcaption")],
                    name="Legenda",
                )
            )
        elif layout == "image_right":
            body_w = 15.4
            parts.append(
                text_frame(
                    1.6,
                    3.35,
                    body_w,
                    12.8,
                    [par("• " + b, "Pbody") for b in slide.get("bullets", [])],
                    name="Topicos",
                )
            )
            path = ROOT / slide["image"]
            data, px_w, px_h = image_bytes(path)
            ix, iy, iw, ih = fitted_box(px_w, px_h, 17.4, 3.5, 15.0, 9.6)
            frame, _, _ = image_frame(path, ix, iy, iw, ih, "Diagrama")
            parts.append(frame)
            parts.append(
                text_frame(
                    17.4,
                    13.4,
                    15.0,
                    1.0,
                    [par(slide.get("caption", ""), "Pcaption")],
                    name="Legenda",
                )
            )
        else:
            body_w = 17.4 if slide.get("key") else 29.5
            parts.append(
                text_frame(
                    1.6,
                    3.35,
                    body_w,
                    13.0,
                    [par("• " + b, "Pbody") for b in slide.get("bullets", [])],
                    name="Topicos",
                )
            )
            if slide.get("key"):
                parts.append(rect(21.2, 3.8, 10.6, 7.2, "grCard", "Cartao"))
                parts.append(
                    text_frame(
                        22.0,
                        4.2,
                        9.0,
                        0.8,
                        [par(slide.get("key_label", "Mensagem-chave"), "PcardLabel")],
                        name="RotuloCartao",
                    )
                )
                key_text = slide["key"]
                parts.append(
                    text_frame(
                        22.0,
                        5.2,
                        9.0,
                        4.8,
                        [par(line, "Pcard") for line in key_text.split("\n")],
                        name="TextoCartao",
                    )
                )

        parts.append(rect(1.6, 18.05, 30.7, 0.03, "grFooterLine", "LinhaRodape"))
        parts.append(
            text_frame(
                1.6,
                18.15,
                26.0,
                0.45,
                [par("P2/PSI3442 · Missão Balões · 04/12/2026", "Pfooter")],
                name="Rodape",
            )
        )
        parts.append(
            text_frame(
                29.3,
                18.15,
                3.0,
                0.45,
                [par(f"{index:02d} / {total:02d}", "PfooterRight")],
                name="Numero",
            )
        )

    return (
        f'<draw:page draw:name="Slide{index:02d}" draw:master-page-name="Default">'
        + "".join(parts)
        + "</draw:page>"
    )


def build_fodp() -> None:
    total = len(SLIDES)
    pages = "".join(slide_xml(slide, i, total) for i, slide in enumerate(SLIDES, start=1))

    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
 xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
 xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
 xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
 xmlns:xlink="http://www.w3.org/1999/xlink"
 office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.presentation">
 <office:meta>
  <meta:generator xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0">build_apresentacao.py</meta:generator>
  <dc:title xmlns:dc="http://purl.org/dc/elements/1.1/">P2/PSI3442 — Missão Balões com DJI Mini 4 Pro</dc:title>
 </office:meta>
 <office:font-face-decls>
  <style:font-face style:name="Lato" svg:font-family="Lato"/>
  <style:font-face style:name="DejaVu Sans" svg:font-family="DejaVu Sans"/>
 </office:font-face-decls>
 <office:styles>
  <style:default-style style:family="paragraph">
   <style:paragraph-properties fo:orphans="2" fo:widows="2"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="16pt"/>
  </style:default-style>
 </office:styles>
 <office:automatic-styles>
  <style:page-layout style:name="PM1">
   <style:page-layout-properties fo:page-width="{PAGE_W}cm" fo:page-height="{PAGE_H}cm"
    style:print-orientation="landscape" fo:margin-top="0cm" fo:margin-bottom="0cm"
    fo:margin-left="0cm" fo:margin-right="0cm"/>
  </style:page-layout>
  <style:style style:name="dp1" style:family="drawing-page">
   <style:drawing-page-properties draw:fill="solid" draw:fill-color="{WHITE}"
    draw:background-size="full"/>
  </style:style>
  <style:style style:name="grText" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="none" draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grHeader" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="solid" draw:fill-color="{INK}"
    draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grCover" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="solid" draw:fill-color="{INK}"
    draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grAccent" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="solid" draw:fill-color="{ENERGIA}"
    draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grCard" style:family="graphic">
   <style:graphic-properties draw:stroke="solid" svg:stroke-color="{BORDER}"
    svg:stroke-width="0.03cm" draw:fill="solid" draw:fill-color="{PANEL}"
    draw:corner-radius="0.25cm" draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grFooterLine" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="solid" draw:fill-color="{BORDER}"
    draw:shadow="hidden"/>
  </style:style>
  <style:style style:name="grImage" style:family="graphic">
   <style:graphic-properties draw:stroke="none" draw:fill="none" draw:shadow="hidden"/>
  </style:style>

  <style:style style:name="Ptitle" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="Lato" fo:font-size="26pt" fo:font-weight="bold"
    fo:color="{WHITE}"/>
  </style:style>
  <style:style style:name="Psubtitle" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="11.5pt"
    fo:color="#CBD5E1"/>
  </style:style>
  <style:style style:name="Pbody" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0.32cm"
    fo:line-height="112%"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="16pt"
    fo:color="{INK}"/>
  </style:style>
  <style:style style:name="Pcaption" style:family="paragraph">
   <style:paragraph-properties fo:text-align="center" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="11pt"
    fo:color="{INK_SOFT}"/>
  </style:style>
  <style:style style:name="PcardLabel" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="9pt"
    fo:font-weight="bold" fo:color="{MUTED}"/>
  </style:style>
  <style:style style:name="Pcard" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0.12cm"/>
   <style:text-properties fo:font-family="Lato" fo:font-size="15pt"
    fo:font-weight="bold" fo:color="{INK}"/>
  </style:style>
  <style:style style:name="Pfooter" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="8pt"
    fo:color="{MUTED}"/>
  </style:style>
  <style:style style:name="PfooterRight" style:family="paragraph">
   <style:paragraph-properties fo:text-align="end" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="8pt"
    fo:color="{MUTED}"/>
  </style:style>
  <style:style style:name="PcoverTitle" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="Lato" fo:font-size="40pt" fo:font-weight="bold"
    fo:color="{WHITE}"/>
  </style:style>
  <style:style style:name="PcoverSub" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="20pt"
    fo:color="#CBD5E1"/>
  </style:style>
  <style:style style:name="PcoverLine" style:family="paragraph">
   <style:paragraph-properties fo:text-align="start" fo:margin-bottom="0.18cm"/>
   <style:text-properties fo:font-family="DejaVu Sans" fo:font-size="13pt"
    fo:color="#E2E8F0"/>
  </style:style>
 </office:automatic-styles>
 <office:master-styles>
  <style:master-page style:name="Default" style:page-layout-name="PM1"
   draw:style-name="dp1"/>
 </office:master-styles>
 <office:body>
  <office:presentation>
   {pages}
  </office:presentation>
 </office:body>
</office:document>
'''
    FODP.write_text(xml, encoding="utf-8")


def convert() -> None:
    subprocess.run(
        [
            "soffice",
            "--headless",
            "--convert-to",
            "pptx",
            "--outdir",
            str(ROOT),
            str(FODP),
        ],
        check=True,
    )
    subprocess.run(
        [
            "soffice",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(ROOT),
            str(FODP),
        ],
        check=True,
    )


def main() -> None:
    make_assets()
    write_markdown()
    build_fodp()
    convert()
    print(f"gerado: {MD.name}, {FODP.name}, {PPTX.name}, {PDF.name}")
    print(f"slides: {len(SLIDES)}")


if __name__ == "__main__":
    main()
