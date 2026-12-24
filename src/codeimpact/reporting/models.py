"""Shared data models for analysis results.

Every rule returns a list of ``Finding`` objects. Severity and confidence
are must-have fields so the viva can discuss false positives honestly.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    """How serious a finding is for the developer."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Finding:
    """One static-analysis result with evidence the student can show in a demo."""

    rule_id: str
    message: str
    severity: Severity
    # 0.0 .. 1.0 — lower when we guessed (e.g. missing annotations)
    confidence: float
    file: str | None = None
    line: int | None = None
    function: str | None = None
    # Extra structured context (impact paths, expected vs actual, etc.)
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass
class ParamInfo:
    """One function parameter extracted from an ``ast.arguments`` node."""

    name: str
    annotation: str | None = None
    has_default: bool = False
    kind: str = "positional"  # positional | vararg | kwonly | kwarg


@dataclass
class CallSite:
    """A call expression found inside some function body."""

    callee_name: str  # raw name as written in source (may need import resolve)
    lineno: int
    arg_count: int
    keyword_names: list[str] = field(default_factory=list)
    # Fully-qualified callee after import/symbol resolution (if known)
    resolved_callee: str | None = None
    is_resolved: bool = False


@dataclass
class ReturnInfo:
    """A return statement inside a function."""

    lineno: int
    annotation_hint: str | None = None  # from function return annotation
    inferred_type: str | None = None  # from tiny type-inference pass
    source_snippet: str | None = None


@dataclass
class FunctionInfo:
    """Everything we extract about one ``def`` / nested ``def``."""

    qualname: str  # e.g. module.fn or module.outer.inner
    name: str
    module: str
    file: str
    lineno: int
    end_lineno: int | None
    params: list[ParamInfo] = field(default_factory=list)
    return_annotation: str | None = None
    returns: list[ReturnInfo] = field(default_factory=list)
    calls: list[CallSite] = field(default_factory=list)
    # Nested function defs found inside this function (qualnames)
    nested: list[str] = field(default_factory=list)
    # Source text of the function (useful for HTML snippets)
    source: str | None = None

    @property
    def required_positional_count(self) -> int:
        """How many positional args a caller must supply (no default)."""
        return sum(1 for p in self.params if p.kind == "positional" and not p.has_default)

    @property
    def max_positional_count(self) -> int | None:
        """Max positional args, or None if *args accepts any number."""
        if any(p.kind == "vararg" for p in self.params):
            return None
        return sum(1 for p in self.params if p.kind in ("positional",))

    def to_dict(self) -> dict[str, Any]:
        return {
            "qualname": self.qualname,
            "name": self.name,
            "module": self.module,
            "file": self.file,
            "lineno": self.lineno,
            "end_lineno": self.end_lineno,
            "params": [asdict(p) for p in self.params],
            "return_annotation": self.return_annotation,
            "returns": [asdict(r) for r in self.returns],
            "calls": [asdict(c) for c in self.calls],
            "nested": self.nested,
        }


@dataclass
class ProjectModel:
    """In-memory model of one analyzed project snapshot."""

    root: str
    functions: dict[str, FunctionInfo] = field(default_factory=dict)
    # module name -> absolute file path
    modules: dict[str, str] = field(default_factory=dict)
    # unresolved call descriptions for honesty in reports
    unresolved_calls: list[dict[str, Any]] = field(default_factory=list)
    parse_errors: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "modules": self.modules,
            "functions": {k: v.to_dict() for k, v in self.functions.items()},
            "unresolved_calls": self.unresolved_calls,
            "parse_errors": self.parse_errors,
        }
