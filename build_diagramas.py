#!/usr/bin/env python3
"""Gera os diagramas SysML v2 (Níveis 0 e 1) do DJI F450 como DOT, PNG e SVG.

O modelo `drone_f450_niveis.sysml` é validado pelo compilador `sysml`
(OpenSysML). Os textos dos blocos e os fluxos são lidos do próprio modelo; o
leiaute é montado aqui para reproduzir a decomposição funcional da imagem de
referência com linhas ortogonais e uma paleta sóbria.
"""

from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "drone_f450_niveis.sysml"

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
    "SinalGNSS": INFORMACAO,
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
    "sensoriamento": "2. Sistema de Sensoriamento",
    "processamento": "3. Sistema de Processamento e Controle",
    "comunicacao": "4. Sistema de Comunicação",
    "atuacao": "5. Sistema de Atuação",
    "estrutura": "6. Estrutura Mecânica",
    "cargaUtil": "7. Carga Útil (Payload)",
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
    "drone": "Drone DJI F450",
    "piloto": "Piloto",
    "estacao": "Estação de Solo",
    "gnss": "Constelação GNSS",
    "bateria": "Bateria LiPo",
    "ambiente": "Ambiente",
}

N0_COLORS = {
    "drone": INK,
    "piloto": CONTROLE,
    "estacao": TELEMETRIA,
    "gnss": INFORMACAO,
    "bateria": ENERGIA,
    "ambiente": FISICO,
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
        "Nível 0 — Contexto do Drone DJI F450",
        "Visão caixa-preta: fronteira do sistema e interfaces externas",
        "ContextoNivel0 — Nível 0",
    )

    for usage in ["drone", "piloto", "estacao", "gnss", "bateria", "ambiente"]:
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
        "    { rank=same; gnss; piloto; }",
        "    { rank=same; bateria; drone; ambiente; }",
        "    { rank=same; estacao; }",
        "",
    ]

    add_edges(
        lines,
        flows,
        constraints={("drone", "piloto"), ("ambiente", "drone"), ("estacao", "drone")},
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
        "Nível 1 — Decomposição Funcional do Drone DJI F450",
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
        + stub_html("Comandos do usuário", "(Rádio Controle / Estação de Solo)")
        + '>, style="rounded,dashed,filled", fillcolor="'
        + PANEL
        + f'", color="{MUTED}", penwidth=1.1];',
        '    telemetria_ext [label=<'
        + stub_html("Telemetria", "(Estação de Solo)")
        + '>, style="rounded,dashed,filled", fillcolor="'
        + PANEL
        + f'", color="{MUTED}", penwidth=1.1];',
        '    ambiente_ext [label=<'
        + stub_html("Ambiente")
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
    subprocess.run(["sysml", "-strict", "-validate", str(MODEL)], check=True)

    text = MODEL.read_text(encoding="utf-8")
    docs = part_docs(text)

    diagrams = {
        "nivel0": build_n0(text, docs),
        "nivel1": build_n1(text, docs),
    }

    for stem, dot_text in diagrams.items():
        dot = ROOT / f"{stem}.dot"
        dot.write_text(dot_text, encoding="utf-8")
        graphviz(dot, ROOT / f"{stem}.png", ROOT / f"{stem}.svg")
        print(f"gerado: {dot.name}, {stem}.png, {stem}.svg")


if __name__ == "__main__":
    main()
