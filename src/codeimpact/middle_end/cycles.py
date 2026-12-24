"""Cycle detection on the call graph (recursion / mutual recursion).

Without this, a naive recursive walk can hang. NetworkX gives simple cycles;
we wrap it with a student-friendly API.
"""

from __future__ import annotations

import networkx as nx


def find_cycles(graph: nx.DiGraph, limit: int = 50) -> list[list[str]]:
    """Return up to ``limit`` simple cycles as lists of function qualnames."""
    cycles: list[list[str]] = []
    try:
        for cycle in nx.simple_cycles(graph):
            cycles.append(cycle)
            if len(cycles) >= limit:
                break
    except nx.NetworkXError:
        return []
    return cycles


def format_cycle(cycle: list[str]) -> str:
    if not cycle:
        return ""
    return " → ".join(cycle + [cycle[0]])
