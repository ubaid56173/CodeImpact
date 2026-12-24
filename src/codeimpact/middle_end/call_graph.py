"""Build a directed function call graph with NetworkX.

Edge A → B means “function A contains a call that we resolved to B”.
Unresolved calls are recorded on the ProjectModel, not guessed away.
"""

from __future__ import annotations

import networkx as nx

from codeimpact.front_end.imports import resolve_callee
from codeimpact.front_end.symbols import SymbolTable
from codeimpact.reporting.models import ProjectModel


def build_call_graph(project: ProjectModel, table: SymbolTable) -> nx.DiGraph:
    """Construct the call graph and mutate call sites with resolution results."""
    graph = nx.DiGraph()
    known = set(project.functions)

    for qn, fn in project.functions.items():
        graph.add_node(qn, file=fn.file, lineno=fn.lineno, module=fn.module)

    for qn, fn in project.functions.items():
        for call in fn.calls:
            resolved = resolve_callee(table, fn.module, qn, call.callee_name, known)
            if resolved is None:
                call.is_resolved = False
                project.unresolved_calls.append(
                    {
                        "caller": qn,
                        "callee_name": call.callee_name,
                        "file": fn.file,
                        "line": call.lineno,
                        "reason": "unresolved_static_callee",
                    }
                )
                continue
            call.resolved_callee = resolved
            call.is_resolved = True
            graph.add_edge(qn, resolved, lineno=call.lineno, arg_count=call.arg_count)

    return graph


def graph_to_dict(graph: nx.DiGraph) -> dict:
    """JSON-serializable snapshot of the graph."""
    return {
        "nodes": list(graph.nodes),
        "edges": [{"from": u, "to": v, **data} for u, v, data in graph.edges(data=True)],
    }
