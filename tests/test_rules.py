from pathlib import Path

from codeimpact.pipeline import run_analysis


def test_loop_call_rule(fixtures_root: Path) -> None:
    result = run_analysis(fixtures_root / "loop_call")
    assert any(f.rule_id == "call_in_loop" for f in result.findings)


def test_missing_annotation_lower_confidence(fixtures_root: Path) -> None:
    result = run_analysis(
        fixtures_root / "missing_annotation_modified",
        baseline=fixtures_root / "missing_annotation_baseline",
    )
    ret = [f for f in result.findings if f.rule_id == "return_compat"]
    assert ret
    assert ret[0].confidence < 0.9
