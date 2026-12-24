"""Optional Graphviz export for demos (works without Streamlit)."""

from __future__ import annotations

from pathlib import Path

import networkx as nx


def to_dot(graph: nx.DiGraph, highlight: set[str] | None = None) -> str:
    """Return Graphviz DOT text. Highlight nodes (e.g. changed + impacted)."""
    highlight = highlight or set()
    lines = [
        "digraph codeimpact {",
        "  rankdir=LR;",
        '  node [shape=box, fontname="Helvetica"];',
    ]
    for node in graph.nodes:
        if node in highlight:
            lines.append(f'  "{node}" [style=filled, fillcolor="#cfe8dc"];')
        else:
            lines.append(f'  "{node}";')
    for u, v in graph.edges:
        lines.append(f'  "{u}" -> "{v}";')
    lines.append("}")
    return "\n".join(lines)


def write_dot(graph: nx.DiGraph, path: str | Path, highlight: set[str] | None = None) -> Path:
    out = Path(path)
    out.write_text(to_dot(graph, highlight=highlight), encoding="utf-8")
    return out
