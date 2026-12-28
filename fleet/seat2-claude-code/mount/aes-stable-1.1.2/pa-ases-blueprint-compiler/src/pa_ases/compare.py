"""Comparable-run gate and soft-metric honesty (SRC04:T27 / SRC04:T28).

Two runs may only be compared when dataset, run and version match.  A judge
verdict can never turn a hard failure into a pass.  Soft metrics without a real
baseline are reported as NOT_MEASURED instead of being invented.
"""

from __future__ import annotations

KEYS = ("dataset", "run_id", "version")


def comparison(a: dict, b: dict) -> dict:
    differing = [k for k in KEYS if (a or {}).get(k) != (b or {}).get(k)]
    if differing:
        return {"comparable": False, "verdict": "NOT_COMPARABLE",
                "differing": differing,
                "note": "不同 dataset/run/version 不得互相抵銷"}
    ma = dict((a or {}).get("metrics") or {})
    mb = dict((b or {}).get("metrics") or {})
    deltas = {k: round(mb[k] - ma[k], 6)
              for k in sorted(set(ma) & set(mb))
              if isinstance(ma[k], (int, float)) and isinstance(mb[k], (int, float))}
    if (b or {}).get("hard_gates") is False:
        return {"comparable": True, "verdict": "HARD_FAIL", "deltas": deltas,
                "judge": (b or {}).get("judge"),
                "note": "硬 gate 先成立；judge 不抵硬 fail"}
    soft = {}
    baseline = dict((b or {}).get("baseline") or {})
    for key, value in sorted(((b or {}).get("soft") or {}).items()):
        base = baseline.get(key)
        if base is None:
            soft[key] = {"value": value, "baseline": None, "delta": None,
                         "status": "NOT_MEASURED"}
        else:
            soft[key] = {"value": value, "baseline": base,
                         "delta": round(value - base, 6), "status": "MEASURED"}
    return {"comparable": True, "verdict": "COMPARED", "deltas": deltas, "soft": soft,
            "not_measured": sorted(k for k, v in soft.items() if v["status"] == "NOT_MEASURED")}
