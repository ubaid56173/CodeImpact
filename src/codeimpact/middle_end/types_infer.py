"""Tiny type-inference pass over literals and annotations.

Must-have improvement (a): enough to demo float→dict return drift without
claiming to be a full type checker.
"""

from __future__ import annotations

import ast

from codeimpact.front_end.types_ann import infer_literal_type
from codeimpact.reporting.models import FunctionInfo, ProjectModel


def _infer_from_snippet(snippet: str | None) -> str | None:
    if not snippet:
        return None
    try:
        expr = ast.parse(snippet, mode="eval").body
    except SyntaxError:
        return None
    return infer_literal_type(expr)


def enrich_returns(fn: FunctionInfo) -> None:
    """Fill ``inferred_type`` on each ReturnInfo.

    Important: function ``source`` is a *snippet*, so AST line numbers inside it
    do not match the original file line numbers stored on ReturnInfo. We therefore
    infer primarily from ``source_snippet`` / return expression text, and fall
    back to walking the snippet AST in order.
    """
    # First pass: infer from the pretty-printed return expression when present.
    for ret in fn.returns:
        ret.annotation_hint = fn.return_annotation
        if ret.inferred_type is None:
            ret.inferred_type = _infer_from_snippet(ret.source_snippet)

    if not fn.source:
        return

    try:
        tree = ast.parse(fn.source)
    except SyntaxError:
        return
    if not tree.body or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
        return
    node = tree.body[0]

    # Second pass: fill any gaps by walking returns in source order.
    inferred_in_order: list[str | None] = []
    for stmt in ast.walk(node):
        if isinstance(stmt, ast.Return):
            inferred_in_order.append(infer_literal_type(stmt.value))

    for ret, inferred in zip(fn.returns, inferred_in_order):
        if ret.inferred_type is None:
            ret.inferred_type = inferred


def enrich_project_types(project: ProjectModel) -> None:
    for fn in project.functions.values():
        enrich_returns(fn)


def dominant_return_type(fn: FunctionInfo) -> str | None:
    """Pick a single label for compatibility checks."""
    if fn.return_annotation:
        return fn.return_annotation
    types = [r.inferred_type for r in fn.returns if r.inferred_type]
    if not types:
        return None
    for preferred in ("dict", "list", "tuple", "str", "float", "int", "bool", "None"):
        if preferred in types:
            return preferred
    return types[0]
