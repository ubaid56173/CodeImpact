"""Command-line entrypoint — the must-have interface for CodeImpact.

Examples::

    codeimpact analyze ./project --json out.json --html out.html
    codeimpact diff --baseline ./old --target ./new --json report.json
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from codeimpact import __version__
from codeimpact.pipeline import run_analysis
from codeimpact.reporting.html_report import write_html_report
from codeimpact.reporting.json_report import write_json_report

app = typer.Typer(
    add_completion=False,
    help="CodeImpact: static call-graph, change-impact, and AI-code review utility.",
)


@app.callback()
def main() -> None:
    """CodeImpact CLI."""


@app.command("version")
def version() -> None:
    """Print package version."""
    typer.echo(__version__)


@app.command("analyze")
def analyze(
    target: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True, readable=True),
    json_out: Optional[Path] = typer.Option(None, "--json", help="Write JSON report path"),
    html_out: Optional[Path] = typer.Option(None, "--html", help="Write HTML report path"),
) -> None:
    """Analyze one project snapshot (no baseline diff)."""
    result = run_analysis(target)
    report = result.to_report_dict()
    _emit(report, json_out, html_out)
    typer.echo(
        f"Analyzed {len(result.project.functions)} functions, "
        f"{result.graph.number_of_edges()} call edges, "
        f"{len(result.findings)} findings."
    )


@app.command("diff")
def diff(
    target: Path = typer.Option(..., "--target", exists=True, file_okay=False, dir_okay=True),
    baseline: Path = typer.Option(..., "--baseline", exists=True, file_okay=False, dir_okay=True),
    json_out: Optional[Path] = typer.Option(None, "--json", help="Write JSON report path"),
    html_out: Optional[Path] = typer.Option(None, "--html", help="Write HTML report path"),
) -> None:
    """Compare baseline vs modified snapshots and run compatibility rules."""
    result = run_analysis(target, baseline=baseline)
    report = result.to_report_dict()
    _emit(report, json_out, html_out)
    typer.echo(
        f"Changes: {len(result.changes)}; findings: {len(result.findings)}; "
        f"unresolved calls: {len(result.project.unresolved_calls)}."
    )


@app.command("review")
def review(
    target: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True, readable=True),
    baseline: Optional[Path] = typer.Option(None, "--baseline", exists=True, file_okay=False, dir_okay=True),
    json_out: Optional[Path] = typer.Option(None, "--json", help="Write JSON report path"),
    html_out: Optional[Path] = typer.Option(None, "--html", help="Write HTML report path"),
) -> None:
    """Review AI-generated code, optionally against an older snapshot."""
    result = run_analysis(target, baseline=baseline)
    _emit(result.to_report_dict(), json_out, html_out)
    typer.echo(f"Reviewed {len(result.project.modules)} files; {len(result.findings)} findings.")


@app.command("ui")
def ui() -> None:
    """Launch the local Streamlit explorer for any Python project."""
    import subprocess
    import sys

    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "src/codeimpact/viz/streamlit_app.py"],
        check=False,
    )


def _emit(report: dict, json_out: Optional[Path], html_out: Optional[Path]) -> None:
    if json_out is None and html_out is None:
        # Default: print JSON to stdout so the tool is useful in pipelines.
        from codeimpact.reporting.json_report import dumps_json_report

        typer.echo(dumps_json_report(report))
        return
    if json_out is not None:
        write_json_report(report, json_out)
        typer.echo(f"Wrote JSON report: {json_out}")
    if html_out is not None:
        write_html_report(report, html_out)
        typer.echo(f"Wrote HTML report: {html_out}")


if __name__ == "__main__":
    app()
