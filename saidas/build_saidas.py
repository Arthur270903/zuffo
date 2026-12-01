#!/usr/bin/env python3
"""Gera os diagramas SysML v2 (Níveis 0 a 4) do DJI Mini 4 Pro (P2).

Mesmo leiaute e paleta dos diagramas da P1: os modelos
`missao_baloes_niveis.sysml` e `nivel_n.sysml` são validados pelo compilador
`sysml` (OpenSysML), os textos, blocos e contratos são lidos dos modelos e o
DOT é montado aqui. Níveis 2 e 3 usam grade sem setas; o nível 4 usa uma
tabela de contratos.
"""

from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "missao_baloes_niveis.sysml"
MODEL_N = ROOT / "nivel_n.sysml"

# Paleta A — sóbria/técnica.
INK = "#0F172A"
INK_SOFT = "#475569"
BORDER = "#334155"
MUTED = "#64748B"
PANEL = "#F8FAFC"
WHITE = "#FFFFFF"

ENERGIA = "#B45309"
INFORMACAO = "#1D4ED8"
CONTROLE = "#9F1239"
TELEMETRIA = "#0F766E"
FISICO = "#6D28D9"
ESTRUTURA = "#334155"

ITEM_COLOR = {
    "EnergiaEletrica": ENERGIA,
    "DadosSensores": INFORMACAO,
    "DadosMissao": INFORMACAO,
    "SinalCamera": INFORMACAO,
    "ImagemSimulada": INFORMACAO,
    "ConfiguracaoCenario": INFORMACAO,
    "VariavelAmbiental": INFORMACAO,
    "SinalControle": CONTROLE,
    "ComandoRC": CONTROLE,
    "ComandoEstacaoSolo": CONTROLE,
    "Telemetria": TELEMETRIA,
    "IndicacaoStatus": TELEMETRIA,
    "EmpuxoTorque": FISICO,
    "CalorDissipado": FISICO,
}

N1_TITLES = {
    "energia": "1. Sistema de Energia",
    "sensoriamento": "2. Sensoriamento e Percepção (câmera/alvos)",
    "processamento": "3. Processamento, Estimativa e Planejamento",
    "comunicacao": "4. Comunicação (Mobile SDK)",
    "atuacao": "5. Atuação e Controle de Voo",
    "estrutura": "6. Estrutura Mecânica",
    "cargaUtil": "7. Carga Útil e Registro",
}

N1_COLORS = {
    "energia": ENERGIA,
    "sensoriamento": INFORMACAO,
    "processamento": CONTROLE,
    "comunicacao": CONTROLE,
    "atuacao": FISICO,
    "estrutura": ESTRUTURA,
    "cargaUtil": TELEMETRIA,
}

N0_TITLES = {
    "drone": "Drone DJI Mini 4 Pro",
    "operador": "Operador",
    "estacao": "Estação de Solo",
    "simulador": "Simulador (teste)",
    "bateria": "Bateria de Voo",
    "ambiente": "Ambiente (sala)",
}

N0_COLORS = {
    "drone": INK,
    "operador": CONTROLE,
    "estacao": TELEMETRIA,
    "simulador": INFORMACAO,
    "bateria": ENERGIA,
    "ambiente": FISICO,
}

N2_TITLES = {
    "MonitoramentoBateria": "1.1 Monitoramento da bateria",
    "RegulacaoDistribuicao": "1.2 Regulação e distribuição",
    "AquisicaoImagens": "2.1 Aquisição de imagens",
    "DeteccaoClassificacao": "2.2 Detecção e classificação",
    "FusaoSensorial": "2.3 Fusão sensorial",
    "EstimacaoDistancia": "3.1 Estimação de distância",
    "PlanejamentoMissao": "3.2 Planejamento da missão",
    "SupervisaoSeguranca": "3.3 Supervisão e segurança",
    "RegistroEventos": "3.4 Registro de eventos",
    "AdaptadorDjiSdk": "4.1 Adaptador DJI Mobile SDK",
    "TelemetriaEnlace": "4.2 Telemetria e enlace",
    "CarregamentoConfiguracao": "4.3 Carregamento de configuração",
    "ControleTrajetoria": "5.1 Controle de trajetória e pairado",
    "ComandoMotores": "5.2 Comando de ESCs e motores",
    "ChassiBracos": "6.1 Chassi e braços",
    "SuportesCamera": "6.2 Suportes e fixação da câmera",
    "CameraMissao": "7.1 Câmera da missão",
    "LoggerExportacao": "7.2 Logger e exportação",
}


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def normalize_doc(text: str) -> str:
    text = re.sub(r"^\s*\*", "", text, flags=re.MULTILINE)
    return re.sub(r"\s+", " ", text).strip()


def doc_bullets(doc: str) -> list[str]:
    """Quebra a doc em frases curtas, uma por bullet."""
    if not doc:
        return []
    parts = re.split(r"\.\s+", doc.strip())
    return [p.strip().rstrip(".") for p in parts if p.strip()]


def block_body(text: str, brace: int) -> str:
    depth = 0
    for i in range(brace, len(text)):
        char = text[i]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[brace + 1 : i]
    raise ValueError("bloco sem fechamento")


def part_docs(text: str) -> dict[str, str]:
    docs: dict[str, str] = {}
    for match in re.finditer(r"part def (\w+)\s*\{", text):
        name = match.group(1)
        body = block_body(text, match.end() - 1)
        doc = re.search(r"doc /\*(.*?)\*/", body, re.DOTALL)
        if doc:
            docs[name] = normalize_doc(doc.group(1))
    return docs


def context(text: str, name: str) -> tuple[dict[str, str], list[dict[str, str]]]:
    match = re.search(rf"part def {name}\s*\{{", text)
    if not match:
        raise ValueError(f"part def {name} não encontrado")
    body = block_body(text, match.end() - 1)
    parts = dict(re.findall(r"part (\w+)\s*:\s*(\w+)\s*;", body))
    flows = [
        {"item": item, "src": src, "dst": dst}
        for item, src, _src_port, dst, _dst_port in re.findall(
            r"flow of (\w+) from (\w+)\.(\w+) to (\w+)\.(\w+);", body
        )
    ]
    return parts, flows


def label_html(
    title: str,
    bullets: list[str],
    color: str,
    *,
    title_pt: int = 12,
    bullet_pt: int = 10,
    columns: int = 1,
) -> str:
    if columns == 1:
        rows = [
            f'<tr><td align="left"><font color="{color}" point-size="{title_pt}">'
            f"<b>{esc(title)}</b></font></td></tr>"
        ]
        for bullet in bullets:
            rows.append(
                f'<tr><td align="left"><font point-size="{bullet_pt}">'
                f"• {esc(bullet)}</font></td></tr>"
            )
        return (
            '<table border="0" cellborder="0" cellspacing="0" cellpadding="2">'
            + "".join(rows)
            + "</table>"
        )

    buckets: list[list[str]] = [[] for _ in range(columns)]
    for index, bullet in enumerate(bullets):
        buckets[index % columns].append(bullet)
    cells = []
    for bucket in buckets:
        content = "<br/>".join(f"• {esc(bullet)}" for bullet in bucket)
        cells.append(
            f'<td align="left"><font point-size="{bullet_pt}">{content}</font></td>'
        )
    rows = [
        f'<tr><td align="left" colspan="{columns}"><font color="{color}" '
        f'point-size="{title_pt}"><b>{esc(title)}</b></font></td></tr>',
        "<tr>" + "".join(cells) + "</tr>",
    ]
    return (
        '<table border="0" cellborder="0" cellspacing="0" cellpadding="3">'
        + "".join(rows)
        + "</table>"
    )


def actor_html(title: str, lines: list[str], color: str) -> str:
    rows = [
        f'<tr><td align="left"><font color="{color}" point-size="11">'
        f"<b>{esc(title)}</b></font></td></tr>"
    ]
    for line in lines:
        rows.append(
            f'<tr><td align="left"><font point-size="9" color="{INK_SOFT}">'
            f"{esc(line)}</font></td></tr>"
        )
    return (
        '<table border="0" cellborder="0" cellspacing="0" cellpadding="2">'
        + "".join(rows)
        + "</table>"
    )


def stub_html(title: str, subtitle: str = "") -> str:
    rows = [
        f'<tr><td align="left"><font point-size="9"><b>{esc(title)}</b></font></td></tr>'
    ]
    if subtitle:
        rows.append(
            f'<tr><td align="left"><font point-size="8" color="{INK_SOFT}">'
            f"{esc(subtitle)}</font></td></tr>"
        )
    return (
        '<table border="0" cellborder="0" cellspacing="0" cellpadding="2">'
        + "".join(rows)
        + "</table>"
    )


def node_line(
    node_id: str,
    label: str,
    color: str,
    *,
    kind: str = "block",
    penwidth: float = 1.5,
) -> str:
    if kind == "system":
        style = '"rounded,filled"'
        fillcolor = WHITE
        border = INK
        width = 1.8
    elif kind == "actor":
        style = '"rounded,dashed,filled"'
        fillcolor = PANEL
        border = color
        width = 1.2
    elif kind == "stub":
        style = '"rounded,dashed,filled"'
        fillcolor = PANEL
        border = MUTED
        width = 1.1
    else:
        style = '"rounded,filled"'
        fillcolor = WHITE
        border = color
        width = penwidth
    return (
        f'  "{node_id}" [label=<{label}>, color="{border}", fontcolor="{INK}", '
        f'style={style}, fillcolor="{fillcolor}", penwidth={width}];'
    )


def header(title: str, subtitle: str, frame_label: str) -> list[str]:
    return [
        "digraph G {",
        (
            "  graph [rankdir=TB, splines=ortho, nodesep=0.55, ranksep=0.95, "
            f'bgcolor="{WHITE}", pad=0.35, fontname="Arial", fontcolor="{INK}", '
            "newrank=true, compound=true];"
        ),
        (
            "  node [shape=box, style=\"rounded,filled\", "
            f'fillcolor="{WHITE}", color="{BORDER}", fontname="Arial", '
            f'fontsize=11, fontcolor="{INK}", penwidth=1.4, margin="0.12,0.08"];'
        ),
        (
            "  edge [color=\"" + BORDER + '", fontname="Arial", fontsize=9, '
            f'fontcolor="{INK_SOFT}", penwidth=1.6, arrowhead=vee, arrowsize=0.8];'
        ),
        (
            '  label=<<table border="0" cellborder="0" cellspacing="0" cellpadding="2">'
            f'<tr><td align="center"><font point-size="19"><b>{esc(title)}</b></font></td></tr>'
            f'<tr><td align="center"><font point-size="10.5" color="{INK_SOFT}">'
            f"{esc(subtitle)}</font></td></tr></table>>;"
        ),
        "  labelloc=t;",
        "  labeljust=c;",
        "",
        "  subgraph cluster_frame {",
        f'    label=<<b>«ibd»</b> {esc(frame_label)}>;',
        "    labeljust=l;",
        "    labelloc=t;",
        "    fontsize=11;",
        f'    fontcolor="{BORDER}";',
        '    style="rounded,filled";',
        f'    fillcolor="{WHITE}";',
        f'    color="{BORDER}";',
        "    penwidth=1.2;",
        "    margin=14;",
        "",
    ]


def legend_node(items: list[tuple[str, str]]) -> str:
    cells = ['<td align="left"><font point-size="9"><b>Legenda:</b></font></td>']
    for name, color in items:
        cells.append(
            f'<td align="left"><font color="{color}" point-size="10">━━</font> '
            f'<font point-size="9" color="{INK_SOFT}">{esc(name)}</font></td>'
        )
    return (
        '    legend [shape=plaintext, style="", label=<<table border="0" '
        'cellborder="0" cellspacing="0" cellpadding="4"><tr>'
        + "".join(cells)
        + "</tr></table>>];"
    )


def add_edges(
    lines: list[str],
    flows: list[dict[str, str]],
    *,
    constraints: set[tuple[str, str]] | None = None,
    aliases: dict[str, str] | None = None,
) -> None:
    constraints = constraints or set()
    aliases = aliases or {}
    seen: set[tuple[str, str, str]] = set()
    for flow in flows:
        src = aliases.get(flow["src"], flow["src"])
        dst = aliases.get(flow["dst"], flow["dst"])
        color = ITEM_COLOR.get(flow["item"], BORDER)
        key = (src, dst, color)
        if key in seen:
            continue
        seen.add(key)
        extra = ", constraint=false" if (src, dst) in constraints else ""
        lines.append(f'  "{src}" -> "{dst}" [color="{color}"{extra}];')


def build_n0(text: str, docs: dict[str, str]) -> str:
    parts, flows = context(text, "ContextoNivel0")
    lines = header(
        "Nível 0 — Contexto do Drone DJI Mini 4 Pro",
        "Visão caixa-preta: fronteira do sistema e interfaces externas",
        "ContextoNivel0 — Nível 0",
    )

    for usage in ["drone", "operador", "estacao", "simulador", "bateria", "ambiente"]:
        definition = parts[usage]
        bullets = doc_bullets(docs.get(definition, ""))
        if usage == "drone":
            label = label_html(N0_TITLES[usage], bullets, INK, title_pt=14, bullet_pt=10)
            lines.append(node_line(usage, label, INK, kind="system"))
        else:
            label = actor_html(N0_TITLES[usage], bullets, N0_COLORS[usage])
            lines.append(node_line(usage, label, N0_COLORS[usage], kind="actor"))

    lines += [
        "",
        "    { rank=same; simulador; operador; }",
        "    { rank=same; bateria; drone; ambiente; }",
        "    { rank=same; estacao; }",
        "",
    ]

    add_edges(
        lines,
        flows,
        constraints={
            ("drone", "operador"),
            ("ambiente", "drone"),
            ("estacao", "drone"),
            ("drone", "simulador"),
        },
    )

    lines += [
        "",
        "    estacao -> legend [style=invis, weight=0];",
        "    { rank=sink; legend; }",
        legend_node(
            [
                ("Energia", ENERGIA),
                ("Sensoriamento", INFORMACAO),
                ("Comando", CONTROLE),
                ("Telemetria / status", TELEMETRIA),
                ("Saída física", FISICO),
            ]
        ),
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def build_n1(text: str, docs: dict[str, str]) -> str:
    parts, flows = context(text, "DroneNivel1")
    lines = header(
        "Nível 1 — Decomposição Funcional do Drone DJI Mini 4 Pro",
        "Sete macroblocos funcionais e fluxos internos; as cores das setas seguem a legenda",
        "DroneNivel1 — Nível 1",
    )

    for usage in [
        "energia",
        "sensoriamento",
        "processamento",
        "atuacao",
        "estrutura",
        "comunicacao",
        "cargaUtil",
    ]:
        definition = parts[usage]
        bullets = doc_bullets(docs.get(definition, ""))
        columns = 3 if usage == "energia" else 1
        label = label_html(
            N1_TITLES[usage],
            bullets,
            N1_COLORS[usage],
            title_pt=12,
            bullet_pt=10,
            columns=columns,
        )
        lines.append(node_line(usage, label, N1_COLORS[usage]))

    # Interfaces externas mostradas como stubs, como na imagem de referência.
    lines += [
        "",
        '    usuario [label=<'
        + stub_html("Comandos do operador", "(Controle / Estação de Solo / SDK)")
        + '>, style="rounded,dashed,filled", fillcolor="'
        + PANEL
        + f'", color="{MUTED}", penwidth=1.1];',
        '    telemetria_ext [label=<'
        + stub_html("Telemetria", "(Estação de Solo)")
        + '>, style="rounded,dashed,filled", fillcolor="'
        + PANEL
        + f'", color="{MUTED}", penwidth=1.1];',
        '    ambiente_ext [label=<'
        + stub_html("Ambiente (sala / obstáculos)")
        + '>, style="rounded,dashed,filled", fillcolor="'
        + PANEL
        + f'", color="{MUTED}", penwidth=1.1];',
        "",
        "    { rank=same; energia; }",
        "    { rank=same; sensoriamento; processamento; atuacao; estrutura; }",
        "    { rank=same; usuario; comunicacao; cargaUtil; ambiente_ext; }",
        "    { rank=same; telemetria_ext; }",
        "",
    ]

    add_edges(
        lines,
        flows,
        constraints={("comunicacao", "processamento")},
    )

    lines += [
        "",
        '    usuario -> comunicacao [color="' + CONTROLE + '"];',
        '    comunicacao -> telemetria_ext [color="' + TELEMETRIA + '"];',
        '    atuacao -> ambiente_ext [color="' + FISICO + '"];',
        "",
        "    atuacao -> estrutura [style=invis, weight=10];",
        "    comunicacao -> cargaUtil [style=invis, weight=5];",
        "    cargaUtil -> ambiente_ext [style=invis, weight=5];",
        "    telemetria_ext -> legend [style=invis, weight=0];",
        "    { rank=sink; legend; }",
        legend_node(
            [
                ("Energia", ENERGIA),
                ("Informação", INFORMACAO),
                ("Controle", CONTROLE),
                ("Telemetria", TELEMETRIA),
                ("Saída física", FISICO),
            ]
        ),
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def part_children(text: str, name: str) -> list[tuple[str, str]]:
    """Devolve os usos `part x : Tipo;` de uma definição de bloco."""
    match = re.search(rf"part def {name}\s*\{{", text)
    if not match:
        raise ValueError(f"part def {name} não encontrado")
    body = block_body(text, match.end() - 1)
    return re.findall(r"part (\w+)\s*:\s*(\w+)\s*;", body)


def first_sentence(text: str, limit: int = 58) -> str:
    sentence = re.split(r"\.\s+", text.strip())[0].rstrip(".")
    if len(sentence) > limit:
        sentence = sentence[: limit - 1].rstrip() + "…"
    return sentence


def grid_ranks(lines: list[str], node_ids: list[str], columns: int) -> None:
    """Distribui nós em grade sem arestas visíveis (evita cruzamentos)."""
    rows = [node_ids[i : i + columns] for i in range(0, len(node_ids), columns)]
    for row in rows:
        lines.append("    { rank=same; " + "; ".join(row) + "; }")
        for left, right in zip(row, row[1:]):
            lines.append(f'    "{left}" -> "{right}" [style=invis, constraint=false, weight=30];')
    for previous, current in zip(rows, rows[1:]):
        lines.append(f'    "{previous[0]}" -> "{current[0]}" [style=invis, weight=8];')


def build_n2(nivel_text: str, docs: dict[str, str]) -> str:
    lines = header(
        "Nível 2 — Subsistemas Funcionais do Drone DJI Mini 4 Pro",
        "Decomposição dos sete macroblocos do nível 1; composição estrutural sem fluxos",
        "DroneNivel2 — Nível 2",
    )

    level1 = part_children(nivel_text, "DroneNivel2")
    node_ids: list[str] = []
    for usage, definition in level1:
        children = part_children(nivel_text, definition)
        bullets = [N2_TITLES.get(child, child) for _child_usage, child in children]
        color = N1_COLORS.get(usage, BORDER)
        label = label_html(
            N1_TITLES.get(usage, usage),
            bullets,
            color,
            title_pt=12,
            bullet_pt=9,
        )
        lines.append(node_line(usage, label, color, penwidth=1.4))
        node_ids.append(usage)

    lines.append("")
    grid_ranks(lines, node_ids, columns=4)
    lines += ["  }", "}"]
    return "\n".join(lines) + "\n"


def build_n3(nivel_text: str, docs: dict[str, str]) -> str:
    lines = header(
        "Nível 3 — Módulos, Classes e Serviços",
        "Cada função do nível 2 é alocada em módulos implementáveis; sem fluxos para evitar cruzamentos",
        "DroneNivel3 — Nível 3",
    )

    level1 = part_children(nivel_text, "DroneNivel2")
    color_of: dict[str, str] = {}
    node_ids: list[str] = []
    for usage, definition in level1:
        color = N1_COLORS.get(usage, BORDER)
        for _child_usage, child in part_children(nivel_text, definition):
            color_of[child] = color

    for definition, color in color_of.items():
        modules = part_children(nivel_text, definition)
        bullets = [f"{module}: {first_sentence(docs.get(module, ''))}" for _u, module in modules]
        label = label_html(
            N2_TITLES.get(definition, definition),
            bullets,
            color,
            title_pt=10,
            bullet_pt=7.5,
        )
        lines.append(node_line(definition, label, color, penwidth=1.2))
        node_ids.append(definition)

    lines.append("")
    grid_ranks(lines, node_ids, columns=4)
    lines += ["  }", "}"]
    return "\n".join(lines) + "\n"


def action_contracts(text: str) -> list[dict[str, object]]:
    contracts: list[dict[str, object]] = []
    for match in re.finditer(r"action def (\w+)\s*\{", text):
        name = match.group(1)
        body = block_body(text, match.end() - 1)
        doc = re.search(r"doc /\*(.*?)\*/", body, re.DOTALL)
        ins = re.findall(r"^\s*in\s+(\w+)\s*:\s*([\w\.]+)\s*;", body, re.MULTILINE)
        outs = re.findall(r"^\s*out\s+(\w+)\s*:\s*([\w\.]+)\s*;", body, re.MULTILINE)
        contracts.append(
            {
                "name": name,
                "doc": normalize_doc(doc.group(1)) if doc else "",
                "in": [tipo for _nome, tipo in ins],
                "out": [tipo for _nome, tipo in outs],
            }
        )
    return contracts


def doc_field(doc: str, label: str) -> str:
    for part in re.split(r"\.\s+", doc):
        if part.startswith(label + ":"):
            return part.split(":", 1)[1].strip().rstrip(".")
    return "—"


def build_n4(nivel_text: str) -> str:
    lines = header(
        "Nível 4 — Contratos das Funções Folha",
        "Entradas, saídas, taxa, unidade, erro tratado e teste previsto para cada função",
        "Nivel4Contratos — Nível 4",
    )

    rows = [
        '<tr>'
        '<td align="left" bgcolor="#E2E8F0"><font point-size="9"><b>Função</b></font></td>'
        '<td align="left" bgcolor="#E2E8F0"><font point-size="9"><b>Entrada → saída</b></font></td>'
        '<td align="left" bgcolor="#E2E8F0"><font point-size="9"><b>Taxa / unidade</b></font></td>'
        '<td align="left" bgcolor="#E2E8F0"><font point-size="9"><b>Erro tratado</b></font></td>'
        '<td align="left" bgcolor="#E2E8F0"><font point-size="9"><b>Teste</b></font></td>'
        "</tr>"
    ]

    for contract in action_contracts(nivel_text):
        name = str(contract["name"])
        doc = str(contract["doc"])
        entradas = ", ".join(contract["in"]) or "—"  # type: ignore[arg-type]
        saidas = ", ".join(contract["out"]) or "—"  # type: ignore[arg-type]
        taxa = f"{doc_field(doc, 'Taxa')} · {doc_field(doc, 'Unidade')}"
        rows.append(
            "<tr>"
            f'<td align="left"><font point-size="8"><b>{esc(name)}</b></font></td>'
            f'<td align="left"><font point-size="8">{esc(entradas)} → {esc(saidas)}</font></td>'
            f'<td align="left"><font point-size="8">{esc(taxa)}</font></td>'
            f'<td align="left"><font point-size="8">{esc(doc_field(doc, "Erro"))}</font></td>'
            f'<td align="left"><font point-size="8">{esc(doc_field(doc, "Teste"))}</font></td>'
            "</tr>"
        )

    table = (
        '<table border="1" cellborder="1" cellspacing="0" cellpadding="5" '
        'color="#94A3B8">'
        + "".join(rows)
        + "</table>"
    )
    lines += [
        "",
        f'    contratos [shape=plaintext, style="", label=<{table}>];',
        "  }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def graphviz(dot: Path, png: Path, svg: Path) -> None:
    subprocess.run(
        ["dot", "-Tpng", "-Gdpi=200", str(dot), "-o", str(png)],
        check=True,
    )
    subprocess.run(["dot", "-Tsvg", str(dot), "-o", str(svg)], check=True)

    # Garante fundo branco opaco no PNG (o Graphviz pode deixar alfa na borda).
    from PIL import Image

    with Image.open(png) as image:
        if image.mode != "RGB":
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.getchannel("A"))
            background.save(png)


def main() -> None:
    subprocess.run(
        ["sysml", "-strict", "-validate", str(MODEL), str(MODEL_N)],
        check=True,
    )

    text = MODEL.read_text(encoding="utf-8")
    nivel_text = MODEL_N.read_text(encoding="utf-8")
    docs = part_docs(text + "\n" + nivel_text)

    diagrams = {
        "nivel0": build_n0(text, docs),
        "nivel1": build_n1(text, docs),
        "nivel2": build_n2(nivel_text, docs),
        "nivel3": build_n3(nivel_text, docs),
        "nivel4": build_n4(nivel_text),
    }

    for stem, dot_text in diagrams.items():
        dot = ROOT / f"{stem}.dot"
        dot.write_text(dot_text, encoding="utf-8")
        graphviz(dot, ROOT / f"{stem}.png", ROOT / f"{stem}.svg")
        print(f"gerado: {dot.name}, {stem}.png, {stem}.svg")


if __name__ == "__main__":
    main()
