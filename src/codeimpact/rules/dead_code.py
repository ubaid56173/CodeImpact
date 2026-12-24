"""Dead / unreachable code via per-function CFG reachability."""

from __future__ import annotations

from codeimpact.middle_end.cfg import find_unreachable_lines
from codeimpact.reporting.models import Finding, Severity
from codeimpact.rules.base import Rule, RuleContext


class DeadCodeRule(Rule):
    id = "dead_code"
    description = "Flag unreachable statements using a basic control-flow graph"

    def run(self, ctx: RuleContext) -> list[Finding]:
        findings: list[Finding] = []
        # Prefer analyzing modified/changed functions; fall back to whole project.
        targets = []
        if ctx.changes:
            for ch in ctx.changes:
                fn = ch.modified or ctx.project.functions.get(ch.qualname)
                if fn is not None:
                    targets.append(fn)
        else:
            targets = list(ctx.project.functions.values())

        seen: set[str] = set()
        for fn in targets:
            if fn.qualname in seen:
                continue
            seen.add(fn.qualname)
            if not fn.source:
                continue
            dead_blocks = find_unreachable_lines(fn.qualname, fn.source)
            if dead_blocks:
                # One finding represents one unreachable region.  The CFG may
                # contain several blocks for consecutive dead statements; showing
                # each block separately overcounts a single dead-code issue.
                first = dead_blocks[0]
                findings.append(Finding(
                    rule_id=self.id,
                    message=f"unreachable code in {fn.qualname} (CFG reachability)",
                    severity=Severity.WARNING,
                    confidence=0.85,
                    file=fn.file,
                    line=first.get("lineno"),
                    function=fn.qualname,
                    evidence={"cfg_blocks": dead_blocks},
                ))
        return findings
