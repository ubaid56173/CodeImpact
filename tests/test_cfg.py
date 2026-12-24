from pathlib import Path

from codeimpact.middle_end.cfg import find_unreachable_lines
from codeimpact.pipeline import run_analysis


def test_dead_after_return_lines(fixtures_root: Path) -> None:
    path = fixtures_root / "dead_after_return" / "sample.py"
    source = path.read_text(encoding="utf-8")
    dead = find_unreachable_lines("sample.oops", source)
    assert dead
    assert any(d.get("lineno") for d in dead)


def test_dead_code_rule(fixtures_root: Path) -> None:
    result = run_analysis(fixtures_root / "dead_after_return")
    assert any(f.rule_id == "dead_code" for f in result.findings)
