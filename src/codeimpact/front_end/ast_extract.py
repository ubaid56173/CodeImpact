"""AST extraction — turn Python source into FunctionInfo records.

This is the compiler *front end* after parsing: we walk ``ast`` nodes and
collect definitions, parameters, calls, and returns. We do not execute code.
"""

from __future__ import annotations

import ast
from pathlib import Path

from codeimpact.front_end.types_ann import annotation_to_str
from codeimpact.reporting.models import CallSite, FunctionInfo, ParamInfo, ReturnInfo


def _param_list(args: ast.arguments) -> list[ParamInfo]:
    """Convert ``ast.arguments`` into a flat list of ParamInfo.

    Defaults attach from the *right* of positional args — that is how Python
    stores them on the AST.
    """
    params: list[ParamInfo] = []
    positional = list(args.posonlyargs) + list(args.args)
    default_offset = len(positional) - len(args.defaults)
    for index, arg in enumerate(positional):
        has_default = index >= default_offset
        params.append(
            ParamInfo(
                name=arg.arg,
                annotation=annotation_to_str(arg.annotation),
                has_default=has_default,
                kind="positional",
            )
        )
    if args.vararg is not None:
        params.append(
            ParamInfo(
                name=args.vararg.arg,
                annotation=annotation_to_str(args.vararg.annotation),
                has_default=False,
                kind="vararg",
            )
        )
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        params.append(
            ParamInfo(
                name=arg.arg,
                annotation=annotation_to_str(arg.annotation),
                has_default=default is not None,
                kind="kwonly",
            )
        )
    if args.kwarg is not None:
        params.append(
            ParamInfo(
                name=args.kwarg.arg,
                annotation=annotation_to_str(args.kwarg.annotation),
                has_default=False,
                kind="kwarg",
            )
        )
    return params


def _call_name(node: ast.AST) -> str | None:
    """Best-effort callee name for ``Name`` and ``Attribute`` calls."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _call_name(node.value)
        if base is None:
            return node.attr
        return f"{base}.{node.attr}"
    return None


class _FunctionExtractor(ast.NodeVisitor):
    """Visit a module and record every function (including nested defs)."""

    def __init__(self, module: str, file: str, source: str) -> None:
        self.module = module
        self.file = file
        self.source = source
        self.source_lines = source.splitlines()
        self.functions: dict[str, FunctionInfo] = {}
        self._stack: list[str] = []  # nested qualname stack

    def _qualname(self, name: str) -> str:
        if self._stack:
            return f"{self._stack[-1]}.{name}"
        return f"{self.module}.{name}" if self.module else name

    def _slice_source(self, node: ast.AST) -> str | None:
        lineno = getattr(node, "lineno", None)
        end = getattr(node, "end_lineno", None)
        if lineno is None:
            return None
        end = end or lineno
        return "\n".join(self.source_lines[lineno - 1 : end])

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function(node)

    def _handle_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        qn = self._qualname(node.name)
        info = FunctionInfo(
            qualname=qn,
            name=node.name,
            module=self.module,
            file=self.file,
            lineno=node.lineno,
            end_lineno=getattr(node, "end_lineno", None),
            params=_param_list(node.args),
            return_annotation=annotation_to_str(node.returns),
            source=self._slice_source(node),
        )

        # Collect calls and returns inside this function, but treat nested
        # FunctionDefs separately (they get their own FunctionInfo).
        for child in node.body:
            self._scan_body(child, info)

        self.functions[qn] = info

        # Recurse into nested defs with an updated scope stack.
        self._stack.append(qn)
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nested_qn = self._qualname(child.name)
                info.nested.append(nested_qn)
                self.visit(child)
        self._stack.pop()

    def _scan_body(self, node: ast.AST, info: FunctionInfo) -> None:
        """Walk statements inside ``info``, skipping nested function objects."""
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return
        if isinstance(node, ast.Return):
            info.returns.append(
                ReturnInfo(
                    lineno=node.lineno,
                    annotation_hint=info.return_annotation,
                    source_snippet=ast.unparse(node.value) if node.value is not None else None,
                )
            )
        elif isinstance(node, ast.Call):
            name = _call_name(node.func)
            if name is not None:
                info.calls.append(
                    CallSite(
                        callee_name=name,
                        lineno=node.lineno,
                        arg_count=len(node.args),
                        keyword_names=[kw.arg for kw in node.keywords if kw.arg],
                    )
                )
        for child in ast.iter_child_nodes(node):
            # Nested defs are handled by visit_FunctionDef via the stack.
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            self._scan_body(child, info)


def extract_module(module: str, file: str | Path, source: str) -> dict[str, FunctionInfo]:
    """Parse one module and return its functions keyed by qualname."""
    tree = ast.parse(source, filename=str(file))
    extractor = _FunctionExtractor(module=module, file=str(file), source=source)
    extractor.visit(tree)
    return extractor.functions
