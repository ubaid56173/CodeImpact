from pathlib import Path

from codeimpact.pipeline import run_analysis


def test_shop_signature_and_return_findings(fixtures_root: Path) -> None:
    result = run_analysis(
        fixtures_root / "shop_modified",
        baseline=fixtures_root / "shop_baseline",
    )
    rule_ids = {f.rule_id for f in result.findings}
    assert "signature_compat" in rule_ids
    assert "return_compat" in rule_ids

    sig = next(f for f in result.findings if f.rule_id == "signature_compat")
    assert sig.severity.value == "error"
    assert sig.confidence >= 0.9
    assert "calculate_total" in sig.message or sig.evidence.get("callee") == "billing.calculate_total"

    ret = next(f for f in result.findings if f.rule_id == "return_compat")
    assert ret.evidence["old_type"] in {"float", None} or "float" in str(ret.evidence["old_type"])
    # inferred float vs dict
    assert ret.evidence["new_type"] == "dict"


def test_import_chain_signature(fixtures_root: Path) -> None:
    result = run_analysis(
        fixtures_root / "import_chain_b",
        baseline=fixtures_root / "import_chain_a",
    )
    assert any(f.rule_id == "signature_compat" for f in result.findings)
