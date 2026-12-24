"""Structured JSON export — must-have machine-readable report."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_json_report(data: dict[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    return out


def dumps_json_report(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2) + "\n"
