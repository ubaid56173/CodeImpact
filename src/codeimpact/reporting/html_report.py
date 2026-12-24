"""Interactive HTML report via Jinja2 (must-have presentation layer)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, PackageLoader, select_autoescape


def render_html_report(report: dict[str, Any]) -> str:
    env = Environment(
        loader=PackageLoader("codeimpact", "reporting/templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("report.html.j2")
    rule_ids = sorted({f.get("rule_id", "") for f in report.get("findings", []) if f.get("rule_id")})
    return template.render(report=report, rule_ids=rule_ids)


def write_html_report(report: dict[str, Any], path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html_report(report), encoding="utf-8")
    return out
