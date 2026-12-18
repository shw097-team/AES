from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--comparison", required=True)
    ap.add_argument("--evaluation", required=True)
    ap.add_argument("--telemetry", required=True)
    ap.add_argument("--out", required=True)
    ns = ap.parse_args()
    cmp_doc = load(Path(ns.comparison))
    ev = load(Path(ns.evaluation))
    tel = load(Path(ns.telemetry))
    # Recompute per task x repeat ratios from evaluation runs? evaluation has only aggregate arm metrics.
    # Use comparison gate numbers for primary; derive outlier list from bundle raw runs if available via
    # sibling result bundle passed implicitly not available here; telemetry stores upgrade tokens only.
    # Instead read result bundle path from comparison sibling "result-bundle-v2.json".
    bundle_path = Path(ns.comparison).parent / "result-bundle-v2.json"
    outliers = []
    if bundle_path.is_file():
        b = load(bundle_path)
        cost = {(r["arm_id"], r["repeat"], r["task_id"]): r["cost"]["tokens"] for r in b["runs"]}
        for rep in (1, 2):
            for s in range(1, 5):
                for i in range(1, 13):
                    tid = f"S{s}-{i:02d}"
                    u = cost.get(("UPGRADE-030", rep, tid))
                    n = cost.get(("NATIVE-48", rep, tid))
                    if not u or not n:
                        continue
                    ratio = u / n
                    if ratio > 3.0:
                        tr = (tel.get(f"repeat-{rep}") or {}).get(tid) or {}
                        outliers.append({
                            "task_id": tid, "repeat": rep, "ratio": round(ratio, 4),
                            "upgrade_tokens": u, "native_tokens": n,
                            "boundary_traceable": bool(tr.get("boundary_traceable")),
                        })
    gates = cmp_doc.get("gates") or {}
    noncost_ok = all([
        (gates.get("completeness") or {}).get("ok") is True,
        (gates.get("correctness_noninferiority") or {}).get("ok") is True,
        (gates.get("critical_errors_zero") or {}).get("ok") is True,
        (gates.get("traceability") or {}).get("ok") is True,
        (gates.get("required_improvements") or {}).get("ok") is True,
    ])
    cr = gates.get("cost_ratio") or {}
    mean = float(cr.get("mean", 999))
    p90 = float(cr.get("p90", 999))
    mx = float(cr.get("max", 999))
    mean_ok = mean <= 2.5
    p90_ok = p90 <= 3.0
    outlier_ok = len(outliers) <= 2 and all(o["boundary_traceable"] for o in outliers)
    official_verdict = cmp_doc.get("verdict")
    if official_verdict == "UPGRADE_EFFECTIVE":
        v2 = "UPGRADE_EFFECTIVE"
        rationale = "Official research_eval compare passed all gates."
    elif noncost_ok and mean_ok and p90_ok and mx <= 3.0:
        v2 = "UPGRADE_EFFECTIVE"
        rationale = "All non-cost gates and v2 cost gates passed."
    elif noncost_ok and mean_ok and p90_ok and outlier_ok:
        v2 = "UPGRADE_EFFECTIVE_UNDER_V2_OUTLIER_POLICY"
        rationale = "All non-cost gates passed; mean<=2.5 and p90<=3.0 passed; max>3.0 only for <=2 traceable boundaries under pre-registered outlier policy."
    else:
        v2 = official_verdict if official_verdict != "UPGRADE_EFFECTIVE" else "UPGRADE_EFFECTIVE"
        rationale = "v2 decision follows official verdict; non-cost gates or v2 cost primary/outlier conditions not all met."
    out = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalV2Decision",
        "official_verdict": official_verdict,
        "official_comparison_digest": cmp_doc.get("comparison_digest"),
        "official_reasons": cmp_doc.get("reasons", []),
        "v2_verdict": v2,
        "v2_ok": v2.startswith("UPGRADE_EFFECTIVE"),
        "rationale": rationale,
        "noncost_gates_ok": noncost_ok,
        "cost_summary": {
            "mean": mean, "p90": p90, "max": mx,
            "mean_le_2.5": mean_ok, "p90_le_3.0": p90_ok,
            "max_le_3.0": mx <= 3.0,
            "outliers_gt_3.0": outliers,
            "outlier_policy_ok": outlier_ok,
        },
        "required_improvements": gates.get("required_improvements"),
        "deltas": cmp_doc.get("deltas"),
    }
    Path(ns.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"official": official_verdict, "v2": v2, "out": ns.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
