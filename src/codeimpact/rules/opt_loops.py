"""Optimization advisor: calls inside loops (common AI-generated smell)."""

from __future__ import annotations

import ast

from codeimpact.reporting.models import Finding, Severity
from codeimpact.rules.base import Rule, RuleContext


class ExpensiveCallInLoopRule(Rule):
    id = "call_in_loop"
    description = "Suggest reviewing function calls that appear inside loops"

    def run(self, ctx: RuleContext) -> list[Finding]:
        findings: list[Finding] = []
        for fn in ctx.project.functions.values():
            if not fn.source:
                continue
            try:
                tree = ast.parse(fn.source)
            except SyntaxError:
                continue
            if not tree.body or not isinstance(tree.body[0], (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            # Visit each call once.  Walking every loop independently duplicates
            # calls in nested loops (the inner call is also found from the outer
            # loop), which made the report count the same smell multiple times.
            loop_stack: list[ast.AST] = []

            class _CallVisitor(ast.NodeVisitor):
                def visit_For(self, node: ast.For) -> None:
                    loop_stack.append(node)
                    self.generic_visit(node)
                    loop_stack.pop()

                def visit_While(self, node: ast.While) -> None:
                    loop_stack.append(node)
                    self.generic_visit(node)
                    loop_stack.pop()

                def visit_Call(self, child: ast.Call) -> None:
                    if not loop_stack:
                        self.generic_visit(child)
                        return
                    name = None
                    if isinstance(child.func, ast.Name):
                        name = child.func.id
                    elif isinstance(child.func, ast.Attribute):
                        name = child.func.attr
                    findings.append(Finding(
                        rule_id="call_in_loop",
                        message=(
                            f"call to {name or '<expr>'} inside a loop in {fn.qualname}; "
                            "consider hoisting or caching if this is expensive"
                        ),
                        severity=Severity.INFO,
                        confidence=0.55,
                        file=fn.file,
                        line=getattr(child, "lineno", fn.lineno),
                        function=fn.qualname,
                        evidence={"callee": name},
                    ))

            _CallVisitor().visit(tree.body[0])
        return findings
