"""Targeted risky patterns — deep nesting is a simple, explainable example."""

from __future__ import annotations

import ast

from codeimpact.reporting.models import Finding, Severity
from codeimpact.rules.base import Rule, RuleContext

_NESTING_NODES = (ast.If, ast.For, ast.While, ast.With, ast.Try)


def _max_nesting(node: ast.AST, depth: int = 0) -> int:
    best = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, _NESTING_NODES):
            best = max(best, _max_nesting(child, depth + 1))
        else:
            best = max(best, _max_nesting(child, depth))
    return best


class DeepNestingRule(Rule):
    id = "deep_nesting"
    description = "Warn when control-flow nesting is deeper than a threshold"

    def __init__(self, max_depth: int = 3) -> None:
        self.max_depth = max_depth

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
            depth = _max_nesting(tree.body[0])
            if depth <= self.max_depth:
                continue
            findings.append(
                Finding(
                    rule_id=self.id,
                    message=(
                        f"{fn.qualname} has nesting depth {depth} "
                        f"(threshold {self.max_depth}); consider refactoring"
                    ),
                    severity=Severity.INFO,
                    confidence=0.7,
                    file=fn.file,
                    line=fn.lineno,
                    function=fn.qualname,
                    evidence={"depth": depth, "threshold": self.max_depth},
                )
            )
        return findings
