from pathlib import Path

from codeimpact.middle_end.cycles import find_cycles
from codeimpact.middle_end.impact import impact_callers
from codeimpact.pipeline import analyze_path


def test_impact_includes_print_invoice(fixtures_root: Path) -> None:
    _project, _table, graph = analyze_path(fixtures_root / "shop_modified")
    callers = impact_callers(graph, "billing.calculate_total")
    assert "billing.print_invoice" in callers


def test_recursive_pair_has_cycle(fixtures_root: Path) -> None:
    _project, _table, graph = analyze_path(fixtures_root / "recursive_pair")
    cycles = find_cycles(graph)
    flat = {frozenset(c) for c in cycles}
    assert frozenset({"sample.a", "sample.b"}) in flat or any(
        set(c) == {"sample.a", "sample.b"} for c in cycles
    )
