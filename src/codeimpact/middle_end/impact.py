"""Change-impact traversal on the call graph.

If function F changes, every function that can reach F as a *caller*
(transitively) may need review. NetworkX ancestors = nodes with a path to F.
"""

from __future__ import annotations

from collections import deque

import networkx as nx


def direct_callers(graph: nx.DiGraph, func: str) -> list[str]:
    if func not in graph:
        return []
    return sorted(graph.predecessors(func))


def direct_callees(graph: nx.DiGraph, func: str) -> list[str]:
    if func not in graph:
        return []
    return sorted(graph.successors(func))


def impact_callers(graph: nx.DiGraph, func: str) -> list[str]:
    """All transitive callers (ancestors), excluding ``func`` itself."""
    if func not in graph:
        return []
    return sorted(nx.ancestors(graph, func))


def impact_callees(graph: nx.DiGraph, func: str) -> list[str]:
    """All transitive callees (descendants)."""
    if func not in graph:
        return []
    return sorted(nx.descendants(graph, func))


def impact_paths_bfs(graph: nx.DiGraph, target: str, max_paths: int = 20) -> list[list[str]]:
    """List short caller→…→target paths using BFS from each direct caller.

    BFS explores level-by-level, which matches “distance 1, 2, 3…” impact rings
    that are easy to explain in a viva.
    """
    if target not in graph:
        return []
    paths: list[list[str]] = []
    # Walk from every ancestor by searching paths toward target.
    for start in sorted(nx.ancestors(graph, target)):
        try:
            path = nx.shortest_path(graph, start, target)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
        paths.append(path)
        if len(paths) >= max_paths:
            break
    # Always include trivial self path for the changed function
    paths.insert(0, [target])
    return paths


def format_path(path: list[str]) -> str:
    return " → ".join(path)


def bfs_distances_from_callers(graph: nx.DiGraph, target: str) -> dict[str, int]:
    """Distance of each transitive caller from the changed function (via reverse edges)."""
    if target not in graph:
        return {}
    reverse = graph.reverse(copy=False)
    dist: dict[str, int] = {target: 0}
    queue: deque[str] = deque([target])
    while queue:
        node = queue.popleft()
        for nbr in reverse.successors(node):
            if nbr not in dist:
                dist[nbr] = dist[node] + 1
                queue.append(nbr)
    dist.pop(target, None)
    return dist
