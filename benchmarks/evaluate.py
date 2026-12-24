#!/usr/bin/env python3
"""Evaluate CodeImpact on labeled benchmark cases (must-have improvement f).

Precision here is defined per case as:
  TP = expected rule IDs that fired at least once
  FP = other rule IDs that fired (excluding informational helpers if desired)
  precision = TP / (TP + FP) when denominator > 0

This is a student-scale metric for the final report — not a research claim.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codeimpact.pipeline import run_analysis  # noqa: E402


def main() -> int:
    expected = json.loads((ROOT / "benchmarks" / "expected.json").read_text(encoding="utf-8"))
    rows = []
    total_tp = total_fp = 0
    for name, spec in expected.items():
        baseline = ROOT / spec["baseline"] if spec.get("baseline") else None
        modified = ROOT / spec["modified"]
        result = run_analysis(modified, baseline=baseline)
        fired = {f.rule_id for f in result.findings}
        want = set(spec["expected_rule_ids"])
        tp = len(want & fired)
        # Count unexpected *compatibility/dead* style rules as FP; keep opt rules soft.
        hard = {"signature_compat", "return_compat", "dead_code"}
        fp = len((fired & hard) - want)
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        total_tp += tp
        total_fp += fp
        rows.append(
            {
                "case": name,
                "expected": sorted(want),
                "fired": sorted(fired),
                "tp": tp,
                "fp": fp,
                "precision": round(precision, 3),
            }
        )

    overall = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 1.0
    table = {"cases": rows, "overall_precision": round(overall, 3)}
    out = ROOT / "benchmarks" / "precision_table.json"
    out.write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(table, indent=2))
    print(f"\nWrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
