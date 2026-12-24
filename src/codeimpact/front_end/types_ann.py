"""Turn AST annotation nodes into short readable strings.

Used by the extractor and by the tiny type-inference pass.
"""

from __future__ import annotations

import ast


def annotation_to_str(node: ast.AST | None) -> str | None:
    """Pretty-print a type annotation expression, or None if missing."""
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


def infer_literal_type(node: ast.AST | None) -> str | None:
    """Very small inference over literals (must-have depth for the course).

    This is *not* mypy. We only recognize obvious constants so return-shape
    drift (float vs dict) is easy to demo.
    """
    if node is None:
        return None
    if isinstance(node, ast.Constant):
        value = node.value
        if value is None:
            return "None"
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, int):
            return "int"
        if isinstance(value, float):
            return "float"
        if isinstance(value, str):
            return "str"
        if isinstance(value, bytes):
            return "bytes"
        return type(value).__name__
    if isinstance(node, ast.Dict):
        return "dict"
    if isinstance(node, ast.List):
        return "list"
    if isinstance(node, ast.Tuple):
        return "tuple"
    if isinstance(node, ast.Set):
        return "set"
    if isinstance(node, ast.Name):
        # Bare name — unknown without a full type checker
        return f"name:{node.id}"
    if isinstance(node, ast.Call):
        # Returning a call result — low confidence later
        return "call_result"
    if isinstance(node, ast.BinOp):
        left = infer_literal_type(node.left)
        right = infer_literal_type(node.right)
        sides = {left, right}
        # amount * 1.0 → float (good enough for the proposal demo)
        if "float" in sides:
            return "float"
        if "int" in sides and not ({"dict", "list", "str", "tuple"} & sides):
            return "int"
        return "binop"
    return None
