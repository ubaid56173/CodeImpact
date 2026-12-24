from pathlib import Path

from codeimpact.front_end.ast_extract import extract_module


def test_extract_shop_baseline(fixtures_root: Path) -> None:
    path = fixtures_root / "shop_baseline" / "billing.py"
    source = path.read_text(encoding="utf-8")
    functions = extract_module("billing", path, source)

    assert "billing.calculate_total" in functions
    assert "billing.print_invoice" in functions

    calc = functions["billing.calculate_total"]
    assert [p.name for p in calc.params] == ["amount"]
    assert calc.required_positional_count == 1

    invoice = functions["billing.print_invoice"]
    assert any(c.callee_name == "calculate_total" for c in invoice.calls)
