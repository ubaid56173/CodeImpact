"""Stage 1 — walk a project directory and load ``.py`` source files.

We never execute the target project. We only read text so analysis stays static.
"""

from __future__ import annotations

from pathlib import Path


def iter_python_files(root: str | Path) -> list[Path]:
    """Return all ``.py`` files under ``root``, skipping common junk folders."""
    root_path = Path(root).resolve()
    skip_dirs = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        "node_modules",
        ".tox",
        "dist",
        "build",
        ".mypy_cache",
    }
    files: list[Path] = []
    for path in sorted(root_path.rglob("*.py")):
        if any(part in skip_dirs for part in path.parts):
            continue
        files.append(path)
    return files


def module_name_for(file_path: Path, root: Path) -> str:
    """Convert ``billing/utils.py`` under root into module name ``billing.utils``.

    Top-level ``billing.py`` becomes ``billing``.
    """
    rel = file_path.resolve().relative_to(root.resolve())
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) if parts else rel.stem


def read_sources(root: str | Path) -> dict[str, tuple[Path, str]]:
    """Load every Python file.

    Returns mapping: module_name -> (absolute Path, source text).
    """
    root_path = Path(root).resolve()
    result: dict[str, tuple[Path, str]] = {}
    for path in iter_python_files(root_path):
        module = module_name_for(path, root_path)
        text = path.read_text(encoding="utf-8")
        result[module] = (path, text)
    return result
