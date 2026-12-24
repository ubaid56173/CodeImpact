"""Signature compatibility between baseline and modified functions.

Classic example from the proposal:
``calculate_total(amount)`` → ``calculate_total(amount, tax)``
while callers still pass one argument.
"""

from __future__ import annotations

from codeimpact.middle_end.impact import format_path, impact_paths_bfs
from codeimpact.reporting.models import Finding, FunctionInfo, Severity
from codeimpact.rules.base import Rule, RuleContext


def _call_compatible(fn: FunctionInfo, arg_count: int, keywords: list[str]) -> str | None:
    """Return an error message if the call does not match ``fn``, else None."""
    required = fn.required_positional_count
    maximum = fn.max_positional_count
    has_varargs = any(p.kind == "vararg" for p in fn.params)
    has_kwargs = any(p.kind == "kwarg" for p in fn.params)

    if arg_count < required:
        return (
            f"missing required arguments: call passes {arg_count}, "
            f"but {fn.qualname} requires {required}"
        )
    if maximum is not None and arg_count > maximum and not has_varargs:
        return (
            f"too many positional arguments: call passes {arg_count}, "
            f"but {fn.qualname} accepts at most {maximum}"
        )

    known = {p.name for p in fn.params}
    if not has_kwargs:
        for kw in keywords:
            if kw not in known:
                return f"unexpected keyword argument '{kw}' for {fn.qualname}"
    return None


class SignatureCompatibilityRule(Rule):
    id = "signature_compat"
    description = "Flag call sites incompatible with a modified function signature"

    def run(self, ctx: RuleContext) -> list[Finding]:
        findings: list[Finding] = []
        if not ctx.changes:
            return findings

        for change in ctx.changes:
            if change.change_type == "removed":
                # Callers of a removed function are high severity.
                for caller in ctx.graph.predecessors(change.qualname) if change.qualname in ctx.graph else []:
                    cfn = ctx.project.functions.get(caller)
                    findings.append(
                        Finding(
                            rule_id=self.id,
                            message=f"function {change.qualname} was removed but {caller} still calls it",
                            severity=Severity.ERROR,
                            confidence=0.9,
                            file=cfn.file if cfn else None,
                            function=caller,
                            evidence={"change_type": "removed"},
                        )
                    )
                continue

            if change.change_type not in {"modified", "added"}:
                continue
            if change.change_type == "modified" and change.reasons and "signature" not in change.reasons:
                # Still check call sites against current signature — useful after AI edits.
                pass

            target = change.modified or ctx.project.functions.get(change.qualname)
            if target is None:
                continue

            # Check every resolved call edge into this function in the *modified* project.
            for caller_qn, _, data in ctx.graph.in_edges(change.qualname, data=True):
                caller = ctx.project.functions.get(caller_qn)
                if caller is None:
                    continue
                # Find matching call site(s)
                for call in caller.calls:
                    if call.resolved_callee != change.qualname:
                        continue
                    problem = _call_compatible(target, call.arg_count, call.keyword_names)
                    if problem is None:
                        continue
                    paths = impact_paths_bfs(ctx.graph, change.qualname, max_paths=5)
                    findings.append(
                        Finding(
                            rule_id=self.id,
                            message=problem,
                            severity=Severity.ERROR,
                            confidence=0.95,
                            file=caller.file,
                            line=call.lineno,
                            function=caller_qn,
                            evidence={
                                "callee": change.qualname,
                                "arg_count": call.arg_count,
                                "params": [p.name for p in target.params],
                                "impact_paths": [format_path(p) for p in paths[:5]],
                                "change_reasons": change.reasons or [],
                            },
                        )
                    )
        return findings
