"""Detect which functions changed between baseline and modified snapshots.

Must-have improvement (c): prefer folder snapshots; also support ``git diff``
when the target itself is a git repository.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from codeimpact.reporting.models import FunctionInfo, ProjectModel


@dataclass
class FunctionChange:
    """One function that differs between baseline and modified."""

    qualname: str
    change_type: str  # added | removed | modified
    baseline: FunctionInfo | None = None
    modified: FunctionInfo | None = None
    reasons: list[str] | None = None


def _signature_key(fn: FunctionInfo) -> tuple:
    """Comparable signature fingerprint (names + defaults + return annotation)."""
    params = tuple((p.name, p.has_default, p.kind, p.annotation) for p in fn.params)
    return (params, fn.return_annotation)


def _return_shape_key(fn: FunctionInfo) -> tuple:
    """Rough return shape from inferred types / annotations."""
    inferred = tuple(sorted({r.inferred_type for r in fn.returns if r.inferred_type}))
    return (fn.return_annotation, inferred)


def compare_projects(baseline: ProjectModel, modified: ProjectModel) -> list[FunctionChange]:
    """Diff two fully-extracted project models by function qualname."""
    changes: list[FunctionChange] = []
    base_keys = set(baseline.functions)
    mod_keys = set(modified.functions)

    for name in sorted(mod_keys - base_keys):
        changes.append(
            FunctionChange(qualname=name, change_type="added", modified=modified.functions[name])
        )
    for name in sorted(base_keys - mod_keys):
        changes.append(
            FunctionChange(qualname=name, change_type="removed", baseline=baseline.functions[name])
        )
    for name in sorted(base_keys & mod_keys):
        b = baseline.functions[name]
        m = modified.functions[name]
        reasons: list[str] = []
        if _signature_key(b) != _signature_key(m):
            reasons.append("signature")
        if _return_shape_key(b) != _return_shape_key(m):
            reasons.append("return_shape")
        # Body change heuristic: different source length / text
        if (b.source or "") != (m.source or ""):
            if "signature" not in reasons and "return_shape" not in reasons:
                reasons.append("body")
            elif "body" not in reasons and (b.source or "") != (m.source or ""):
                reasons.append("body")
        if reasons:
            changes.append(
                FunctionChange(
                    qualname=name,
                    change_type="modified",
                    baseline=b,
                    modified=m,
                    reasons=reasons,
                )
            )
    return changes


def changed_files_via_git(repo_root: str | Path, base_ref: str = "HEAD~1") -> list[str]:
    """Return paths of ``.py`` files changed in ``git diff base_ref``.

    If git is unavailable or the folder is not a repo, returns an empty list
    (caller should fall back to snapshot compare).
    """
    root = Path(repo_root).resolve()
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", base_ref, "--", "*.py"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return []
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip().endswith(".py")]


def filter_changes_to_files(
    changes: list[FunctionChange], rel_files: set[str]
) -> list[FunctionChange]:
    """Optional helper: keep only changes whose file path appears in git diff."""
    if not rel_files:
        return changes
    kept: list[FunctionChange] = []
    for ch in changes:
        fn = ch.modified or ch.baseline
        if fn is None:
            continue
        # Compare by suffix so absolute vs relative still matches.
        if any(fn.file.endswith(rel) or rel.endswith(Path(fn.file).name) for rel in rel_files):
            kept.append(ch)
    return kept or changes
