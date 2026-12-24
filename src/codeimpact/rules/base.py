"""Plugin rule engine — each check is a small class (must-have improvement e).

Adding a new analysis means subclassing ``Rule`` and registering it, the same
spirit as separate compiler optimization passes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import networkx as nx

from codeimpact.ingest.change_detect import FunctionChange
from codeimpact.reporting.models import Finding, ProjectModel


@dataclass
class RuleContext:
    """Everything a rule may read. Rules must not mutate presentation state."""

    project: ProjectModel  # usually the *modified* snapshot
    graph: nx.DiGraph
    baseline: ProjectModel | None = None
    changes: list[FunctionChange] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


class Rule(ABC):
    """Base class for one static-analysis check."""

    id: str = "base"
    description: str = ""

    @abstractmethod
    def run(self, ctx: RuleContext) -> list[Finding]:
        raise NotImplementedError


class RuleRegistry:
    """Simple plugin registry."""

    def __init__(self) -> None:
        self._rules: dict[str, Rule] = {}

    def register(self, rule: Rule) -> None:
        self._rules[rule.id] = rule

    def get(self, rule_id: str) -> Rule | None:
        return self._rules.get(rule_id)

    def all_rules(self) -> list[Rule]:
        return list(self._rules.values())

    def run_all(self, ctx: RuleContext) -> list[Finding]:
        findings: list[Finding] = []
        for rule in self._rules.values():
            findings.extend(rule.run(ctx))
        return findings


def default_registry() -> RuleRegistry:
    """Built-in rules shipped with CodeImpact."""
    # Local imports keep module import light and avoid cycles.
    from codeimpact.rules.dead_code import DeadCodeRule
    from codeimpact.rules.opt_loops import ExpensiveCallInLoopRule
    from codeimpact.rules.return_compat import ReturnCompatibilityRule
    from codeimpact.rules.risky_patterns import DeepNestingRule
    from codeimpact.rules.signature_compat import SignatureCompatibilityRule

    registry = RuleRegistry()
    for rule in (
        SignatureCompatibilityRule(),
        ReturnCompatibilityRule(),
        DeadCodeRule(),
        ExpensiveCallInLoopRule(),
        DeepNestingRule(),
    ):
        registry.register(rule)
    return registry
