"""Detect ceiling-saturated evaluation scores before interpreting quality."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def check_scores(
        data, max_score: float = 32.0, threshold: float = 0.25,
        mean_ratio: float = 0.9) -> dict:
    cases = data.get("cases") if isinstance(data, dict) else data
    reasons: list[str] = []
    if (not math.isfinite(max_score) or max_score <= 0
            or not math.isfinite(threshold)
            or not 0 <= threshold <= 1
            or not math.isfinite(mean_ratio)
            or not 0 <= mean_ratio <= 1):
        return {
            "ok": False, "kind": "CeilingGate",
            "status": "EVAL_INVALID_CEILING",
            "error_code": "EVAL_INVALID_CEILING",
            "reasons": ["THRESHOLD_INVALID"],
        }
    if not isinstance(cases, list) or not cases:
        return {
            "ok": False, "kind": "CeilingGate", "status": "EVAL_INVALID_CEILING",
            "error_code": "EVAL_INVALID_CEILING",
            "reasons": ["CASES_MISSING"],
        }
    groups: dict[str, list[float]] = {}
    case_sets: dict[str, list[str]] = {}
    for item in cases:
        if not isinstance(item, dict):
            reasons.append("CASE_ROW_INVALID")
            continue
        arm = item.get("arm")
        total = item.get("total")
        if arm not in ("ckrs", "native"):
            reasons.append(f"ARM_INVALID:{arm}")
            continue
        case_id = item.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            reasons.append(f"CASE_ID_INVALID:{arm}")
            continue
        if isinstance(total, bool) or not isinstance(total, (int, float)):
            reasons.append(f"TOTAL_INVALID:{arm}")
            continue
        if not math.isfinite(total):
            reasons.append(f"TOTAL_NON_FINITE:{arm}:{case_id}")
            continue
        if total < 0 or total > max_score:
            reasons.append(f"TOTAL_OUT_OF_RANGE:{arm}:{case_id}")
            continue
        labels = case_sets.setdefault(arm, [])
        if case_id in labels:
            reasons.append(f"DUPLICATE_CASE_ID:{arm}:{case_id}")
            continue
        labels.append(case_id)
        groups.setdefault(arm, []).append(float(total))
    arms: dict[str, dict] = {}
    for arm in ("ckrs", "native"):
        values = groups.get(arm) or []
        if not values:
            reasons.append(f"ARM_MISSING:{arm}")
            continue
        count = len(values)
        mean = sum(values) / count
        ceiling_count = sum(1 for value in values if value >= max_score)
        rate = ceiling_count / count
        arms[arm] = {
            "count": count, "mean": round(mean, 6),
            "ceiling_count": ceiling_count,
            "ceiling_rate": round(rate, 6),
        }
        if rate >= threshold:
            reasons.append(f"CEILING_RATE_AT_OR_ABOVE_THRESHOLD:{arm}:{rate:.4f}")
        if mean >= mean_ratio * max_score:
            reasons.append(f"MEAN_AT_OR_ABOVE_90_PERCENT:{arm}:{mean:.4f}")
    if "ckrs" in case_sets and "native" in case_sets:
        if set(case_sets["ckrs"]) != set(case_sets["native"]):
            reasons.append("CASE_COVERAGE_MISMATCH_BETWEEN_ARMS")
    ok = not reasons
    return {
        "schema_version": 1, "kind": "CeilingGate",
        "ok": ok,
        "status": "CEILING_OK" if ok else "EVAL_INVALID_CEILING",
        "error_code": None if ok else "EVAL_INVALID_CEILING",
        "max_score": max_score, "threshold": threshold,
        "mean_ratio": mean_ratio, "arms": arms,
        "reasons": sorted(set(reasons)),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ceiling_gate.py")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("--input", type=Path, required=True)
    c.add_argument("--max-score", type=float, default=32.0)
    c.add_argument("--threshold", type=float, default=0.25)
    c.add_argument("--out", type=Path, required=True)
    ns = p.parse_args(argv)
    try:
        def _reject_constant(value: str):
            raise ValueError(f"non-finite JSON constant: {value}")
        data = json.loads(
            ns.input.read_text(encoding="utf-8-sig"),
            parse_constant=_reject_constant)
        result = check_scores(data, ns.max_score, ns.threshold)
    except Exception as exc:  # noqa: BLE001
        result = {"ok": False, "kind": "CeilingGate",
                  "status": "EVAL_INVALID_CEILING",
                  "error_code": "EVAL_INVALID_CEILING",
                  "reasons": [f"INPUT_INVALID:{type(exc).__name__}"]}
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    ns.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
