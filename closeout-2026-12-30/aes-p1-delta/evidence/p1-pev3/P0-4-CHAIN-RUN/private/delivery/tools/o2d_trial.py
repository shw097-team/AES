#!/usr/bin/env python3
"""O2D trial registry: freeze the protocol, record all attempts, never fake PASS.

O2D compares A native / B-core / B-qualified (and gap-only C) under identical
fixture, model, oracle, permissions, environment and limits.  Each lane needs
the original three runs and all twelve AMBP metrics; a missing value stays
NOT_MEASURED and blocks an OVE verdict.

  python o2d_trial.py freeze --protocol p.json --registry r.json
  python o2d_trial.py record --registry r.json --result result.json
  python o2d_trial.py report --registry r.json --out report.json
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

METRICS = ["outcome_success_rate", "false_completion_rate", "intent_drift",
           "first_pass_acceptance", "self_repair_success", "human_interventions",
           "context_recovery", "regression_rate", "execution_cost",
           "wall_clock_duration", "integration_overhead", "evidence_completeness"]
LANES = ["A", "B-core", "B-qualified"]
RUNS = 3


def _measured_number(value) -> bool:
    """A metric is a finite real number.  ``bool`` is an ``int``, not a measure."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def freeze(protocol):
    problems = []
    for key in ("fixture_sha256", "rubric", "seed", "limits"):
        if not protocol.get(key):
            problems.append(f"MISSING:{key}")
    if protocol.get("lanes") != LANES:
        problems.append("LANES_MISMATCH")
    if protocol.get("runs_per_lane") != RUNS:
        problems.append("RUNS_MISMATCH")
    if protocol.get("metrics") != METRICS:
        problems.append("METRICS_MISMATCH")
    if problems:
        raise SystemExit(json.dumps({"verdict": "FAIL", "problems": problems}))
    return {"kind": "O2D_REGISTRY", "protocol": protocol,
            "protocol_digest": digest(protocol), "trials": []}


def record(registry, result):
    problems = []
    lane, run = result.get("lane"), result.get("run")
    if lane not in registry["protocol"]["lanes"]:
        problems.append("UNKNOWN_LANE")
    if not isinstance(run, int) or not 1 <= run <= RUNS:
        problems.append("RUN_OUT_OF_RANGE")
    if result.get("fixture_sha256") != registry["protocol"]["fixture_sha256"]:
        problems.append("FIXTURE_MISMATCH")
    metrics = result.get("metrics") or {}
    if sorted(metrics) != sorted(METRICS):
        problems.append("METRICS_INCOMPLETE")
    for k, v in metrics.items():
        if v != "NOT_MEASURED" and not _measured_number(v):
            problems.append(f"METRIC_TYPE:{k}")
    if not result.get("raw_refs"):
        problems.append("RAW_REFS_MISSING")
    if any(t["lane"] == lane and t["run"] == run for t in registry["trials"]):
        problems.append("DUPLICATE_TRIAL")
    if problems:
        raise SystemExit(json.dumps({"verdict": "FAIL", "problems": sorted(set(problems))}))
    registry["trials"].append(result)
    registry["trials"].sort(key=lambda t: (t["lane"], t["run"]))
    return registry


def report(registry):
    trials = registry["trials"]
    reasons = []
    counts = {lane: sum(1 for t in trials if t["lane"] == lane) for lane in LANES}
    per_lane = {}
    for lane in LANES:
        lane_trials = [t for t in trials if t["lane"] == lane]
        complete = [m for m in METRICS
                    if len(lane_trials) == RUNS
                    and all(_measured_number((t["metrics"] or {}).get(m))
                            for t in lane_trials)]
        per_lane[lane] = {
            "runs": len(lane_trials),
            "metrics_measured": sorted(complete),
            "metrics_not_measured": sorted(set(METRICS) - set(complete)),
            "durations": [t.get("duration_seconds") for t in lane_trials],
            "integration_overhead": [(t["metrics"] or {}).get("integration_overhead")
                                     for t in lane_trials],
            "hard_gates_all": all(all(v for v in (t.get("hard_gates") or {}).values())
                                  for t in lane_trials) if lane_trials else False,
        }
    for lane, n in counts.items():
        if n != RUNS:
            reasons.append(f"RUNS:{lane}={n}/{RUNS}")
    measured, not_measured = {}, []
    for metric in METRICS:
        values = [t["metrics"].get(metric) for t in trials]
        if len(values) < len(LANES) * RUNS or any(v == "NOT_MEASURED" or not _measured_number(v)
                                                  for v in values):
            not_measured.append(metric)
        else:
            measured[metric] = values
    if not_measured:
        reasons.append("NOT_MEASURED:" + ",".join(not_measured))
    hard = [t.get("hard_gates") or {} for t in trials]
    if any(not all(bool(v) for v in h.values()) for h in hard if h):
        reasons.append("HARD_GATE_FAIL")
    if any(not h for h in hard):
        reasons.append("HARD_GATES_MISSING")
    verdict = "MEASURED" if not reasons else "NOT_MEASURED"
    return {"kind": "O2D_REPORT", "protocol_digest": registry["protocol_digest"],
            "counts": counts, "measured_metrics": sorted(measured),
            "not_measured": not_measured, "reasons": reasons,
            "per_lane": per_lane,
            "verdict": verdict}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--protocol", required=True)
    f.add_argument("--registry", required=True)
    r = sub.add_parser("record")
    r.add_argument("--registry", required=True)
    r.add_argument("--result", required=True)
    p = sub.add_parser("report")
    p.add_argument("--registry", required=True)
    p.add_argument("--out", default="report.json")
    args = ap.parse_args()
    if args.cmd == "freeze":
        protocol = json.loads(Path(args.protocol).read_text(encoding="utf-8"))
        reg = freeze(protocol)
        Path(args.registry).write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8", newline="\n")
        print("frozen", reg["protocol_digest"][:16])
        return 0
    reg = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    if args.cmd == "record":
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
        reg = record(reg, result)
        Path(args.registry).write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8", newline="\n")
        print("recorded", result["lane"], result["run"])
        return 0
    out = report(reg)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"], "reasons": out["reasons"]}))
    return 0 if out["verdict"] == "MEASURED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
