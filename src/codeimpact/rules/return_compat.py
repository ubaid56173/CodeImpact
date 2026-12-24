"""Return-value / type drift between baseline and modified functions.

Proposal example: return ``float`` becomes ``dict`` while callers still treat
the result like a number.
"""

from __future__ import annotations

from codeimpact.middle_end.impact import format_path, impact_paths_bfs
from codeimpact.middle_end.types_infer import dominant_return_type
from codeimpact.reporting.models import Finding, Severity
from codeimpact.rules.base import Rule, RuleContext

# Simple incompatibility map for the student demo (not a full type lattice).
_INCOMPATIBLE = {
    ("float", "dict"),
    ("int", "dict"),
    ("float", "list"),
    ("int", "list"),
    ("str", "dict"),
    ("dict", "float"),
    ("dict", "int"),
    ("list", "int"),
    ("None", "dict"),
}


def _normalize(label: str | None) -> str | None:
    if label is None:
        return None
    # Strip common annotation sugar: Optional[float] still contains float — keep raw.
    return label.replace(" ", "")


def _is_incompatible(old: str | None, new: str | None) -> bool:
    if not old or not new:
        return False
    o, n = _normalize(old), _normalize(new)
    assert o and n
    if o == n:
        return False
    # Annotation text changed to a clearly different simple name
    simple_old = o.split("[")[0].split(".")[-1]
    simple_new = n.split("[")[0].split(".")[-1]
    if (simple_old, simple_new) in _INCOMPATIBLE:
        return True
    if simple_old != simple_new and {simple_old, simple_new} <= {
        "int",
        "float",
        "str",
        "bool",
        "dict",
        "list",
        "tuple",
        "None",
        "NoneType",
    }:
        return True
    return False


class ReturnCompatibilityRule(Rule):
    id = "return_compat"
    description = "Detect return annotation / inferred-type drift after a change"

    def run(self, ctx: RuleContext) -> list[Finding]:
        findings: list[Finding] = []
        if ctx.baseline is None:
            return findings

        for change in ctx.changes:
            if change.change_type != "modified":
                continue
            if not change.baseline or not change.modified:
                continue
            old_t = dominant_return_type(change.baseline)
            new_t = dominant_return_type(change.modified)
            if not _is_incompatible(old_t, new_t):
                continue

            # Confidence drops when we relied on inference instead of annotations.
            confidence = 0.9
            if not change.baseline.return_annotation or not change.modified.return_annotation:
                confidence = 0.65

            paths = impact_paths_bfs(ctx.graph, change.qualname, max_paths=5)
            callers = list(ctx.graph.predecessors(change.qualname)) if change.qualname in ctx.graph else []
            findings.append(
                Finding(
                    rule_id=self.id,
                    message=(
                        f"return type/shape of {change.qualname} changed "
                        f"from {old_t!r} to {new_t!r}; {len(callers)} direct caller(s) may break"
                    ),
                    severity=Severity.WARNING,
                    confidence=confidence,
                    file=change.modified.file,
                    line=change.modified.lineno,
                    function=change.qualname,
                    evidence={
                        "old_type": old_t,
                        "new_type": new_t,
                        "callers": callers,
                        "impact_paths": [format_path(p) for p in paths[:5]],
                    },
                )
            )
        return findings
