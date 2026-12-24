from pathlib import Path

from codeimpact.pipeline import run_analysis
from codeimpact.reporting.html_report import write_html_report
from codeimpact.reporting.json_report import write_json_report


def test_json_and_html_reports(fixtures_root: Path, tmp_path: Path) -> None:
    result = run_analysis(
        fixtures_root / "shop_modified",
        baseline=fixtures_root / "shop_baseline",
    )
    report = result.to_report_dict()
    json_path = write_json_report(report, tmp_path / "report.json")
    html_path = write_html_report(report, tmp_path / "report.html")
    assert json_path.exists() and json_path.stat().st_size > 0
    html = html_path.read_text(encoding="utf-8")
    assert "CodeImpact" in html
    assert "signature_compat" in html
    assert "severityFilter" in html
