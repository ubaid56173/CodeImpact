from pathlib import Path

from codeimpact.pipeline import analyze_path


def test_shop_call_edge(fixtures_root: Path) -> None:
    project, _table, graph = analyze_path(fixtures_root / "shop_baseline")
    assert "billing.calculate_total" in project.functions
    assert graph.has_edge("billing.print_invoice", "billing.calculate_total")


def test_import_chain_edge(fixtures_root: Path) -> None:
    project, _table, graph = analyze_path(fixtures_root / "import_chain_a")
    assert graph.has_edge("app.run", "util.helper")
    assert not project.unresolved_calls
