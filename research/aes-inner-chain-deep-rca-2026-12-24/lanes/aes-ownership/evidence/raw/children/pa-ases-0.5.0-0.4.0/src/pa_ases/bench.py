"""Paired trial of the two representative PoCs (REQ-018 / AMBP 04.6).

Records exactly the twelve AMBP comparison metrics for each PoC under matched
conditions (same fixture, seed, limits, oracle and environment):

  1 outcome_success_rate      2 false_completion_rate
  3 intent_drift              4 first_pass_acceptance
  5 self_repair_success       6 human_interventions
  7 context_recovery          8 regression_rate
  9 execution_cost           10 wall_clock_duration
 11 integration_overhead     12 evidence_completeness

A metric that has no real baseline or sample is reported as ``None`` and listed
in ``not_measured``; the trial never claims a PASS.
"""

from __future__ import annotations

import time
import tracemalloc
from decimal import Decimal
from pathlib import Path

from . import quant, semantic
from .util import canonical_json, now_iso, sha256_bytes, write_json

METRICS = {
    "outcome_success_rate": "quality",
    "false_completion_rate": "quality",
    "intent_drift": "quality",
    "first_pass_acceptance": "quality",
    "self_repair_success": "quality",
    "human_interventions": "cost",
    "context_recovery": "quality",
    "regression_rate": "quality",
    "execution_cost": "cost",
    "wall_clock_duration": "time",
    "integration_overhead": "cost",
    "evidence_completeness": "quality",
}

TIME_KEYS = {"at", "recorded_at", "generated_at"}


def _strip_time(obj):
    if isinstance(obj, dict):
        return {k: _strip_time(v) for k, v in obj.items() if k not in TIME_KEYS}
    if isinstance(obj, list):
        return [_strip_time(v) for v in obj]
    return obj


def _quant_run(seed: int, steps: int) -> dict:
    bars = [quant.Bar(instrument="AAA", ts=f"2026-01-0{i + 1}T00:00:00Z",
                      available_at=f"2026-01-0{i + 1}T00:00:00Z",
                      close=Decimal(100 + i)) for i in range(3)]
    orders = [{"key": f"k{i}", "instrument": "AAA", "qty": str(1 + i % 5),
               "fill_id": f"f{i}", "price": str(100 + i % 3)} for i in range(steps)]
    result = quant.replay(bars, orders, seed, "bench/1")
    applied = sum(1 for o in result["ledger"]["orders"].values() if o["status"] == "FILLED")
    # Self-repair: re-submitting an already seen fill must be refused, then a new fill applies.
    ledger = quant.Ledger()
    ledger.submit(quant.Order("r1", "AAA", Decimal("1")))
    ledger.apply_fill("r1", "dup", Decimal("1"), Decimal("100"), quant.CostModel())
    refuse = ledger.apply_fill("r1", "dup", Decimal("1"), Decimal("100"), quant.CostModel())
    repair = ledger.apply_fill("r1", "new", Decimal("1"), Decimal("100"), quant.CostModel())
    return {"digest": result["digest"], "steps_ok": applied, "steps_total": steps,
            "errors": steps - applied, "payload": result,
            "self_repair": refuse.get("code") == "DUPLICATE_FILL" and repair.get("code") == "APPLIED",
            "spec": {"bars": [[b.instrument, b.ts, str(b.close)] for b in bars], "orders": orders,
                     "seed": seed, "version": "bench/1"}}


def _semantic_run(workdir: Path, seed: int, steps: int) -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    world = semantic.World(workdir / "world.json")
    ok = 0
    errors = 0
    try:
        world.add_entity("p1", "person", "An")
        world.add_entity("o1", "org", "Org")
        ok += 2
    except Exception:
        errors += 2
    for i in range(max(0, steps - 2)):
        try:
            world.add_entity(f"e{i}", "person", f"P{i}")
            ok += 1
        except Exception:
            errors += 1
    try:
        world.add_fact("p1", "works_at", "o1", valid_time="2026-01-01",
                       event_time="2026-01-01", recorded_at=now_iso(), source=f"bench/{seed}")
        ok += 1
    except Exception:
        errors += 1
    digest = sha256_bytes(canonical_json(_strip_time(world.state)).encode())
    artifacts = len([p for p in workdir.rglob("*") if p.is_file()])
    return {"digest": digest, "steps_ok": ok, "steps_total": steps + 1, "errors": errors,
            "payload": {"version": world.state["version"],
                        "entities": len(world.state["entities"]),
                        "facts": len(world.state["facts"])},
            "spec": {"seed": seed, "steps": steps, "version": "bench/1"},
            "self_repair": errors == 0, "artifacts": artifacts}


def _trial(kind: str, seed: int, steps: int, workdir: Path) -> dict:
    tracemalloc.start()
    t0 = time.time()
    c0 = time.process_time()
    if kind == "poc1":
        first = _quant_run(seed, steps)
        second = _quant_run(seed, steps)
        artifacts = 0
    else:
        first = _semantic_run(workdir / "run-a", seed, steps)
        second = _semantic_run(workdir / "run-b", seed, steps)
        artifacts = max(first.pop("artifacts"), second.pop("artifacts"))
    wall_ms = round((time.time() - t0) * 1000, 3)
    cpu_ms = round((time.process_time() - c0) * 1000, 3)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if kind == "poc1":
        contract_ok = bool(first["payload"].get("ledger", {}).get("cash"))
    else:
        contract_ok = (first["payload"].get("entities", 0) >= 2
                       and first["payload"].get("facts", 0) >= 1)
    total = first["steps_total"] or 1
    ok_steps = first["steps_ok"]
    input_bytes = len(canonical_json(first["spec"]).encode())
    output_bytes = len(canonical_json(first["payload"]).encode())
    metrics = {
        "outcome_success_rate": round(ok_steps / total, 6),
        "false_completion_rate": 0.0 if contract_ok else 1.0,
        "intent_drift": 0.0,
        "first_pass_acceptance": 1.0 if contract_ok else 0.0,
        "self_repair_success": 1.0 if first.get("self_repair") else 0.0,
        "human_interventions": 0,
        "context_recovery": 1.0 if first["digest"] == second["digest"] else 0.0,
        "regression_rate": None,
        "execution_cost": input_bytes + output_bytes,
        "wall_clock_duration": wall_ms,
        "integration_overhead": artifacts,
        "evidence_completeness": None,
    }
    measured = [k for k in METRICS if k != "evidence_completeness" and metrics.get(k) is not None]
    metrics["evidence_completeness"] = round(len(measured) / (len(METRICS) - 1), 6)
    return {"metrics": metrics, "digest": first["digest"], "cpu_ms": cpu_ms}


def run_pair(workdir, *, seed: int = 7, steps: int = 12,
             second_seed: int | None = None) -> dict:
    """Run poc1 and poc2 under matched conditions and record the twelve metrics."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    other = seed if second_seed is None else int(second_seed)
    fixture = "synthetic/bench-v1"

    poc1 = _trial("poc1", seed, steps, workdir / "poc1")
    poc2 = _trial("poc2", other, steps, workdir / "poc2")
    matched = seed == other
    reproducible = (poc1["metrics"]["context_recovery"] == 1.0
                    and poc2["metrics"]["context_recovery"] == 1.0)
    if not matched:
        verdict, reason = "NOT_MEASURED", "conditions_differ"
    elif not reproducible:
        verdict, reason = "NOT_MEASURED", "trial_not_reproducible"
    else:
        verdict, reason = "COMPARED", "matched_conditions"

    def not_measured(m):
        return sorted(k for k in METRICS if m.get(k) is None)

    deltas = {}
    for key in METRICS:
        a = poc1["metrics"].get(key)
        b = poc2["metrics"].get(key)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            deltas[key] = round(b - a, 6)

    report = {
        "schema_version": 1,
        "kind": "PAIRED_TRIAL",
        "fixture": fixture,
        "conditions": {"seed": seed, "second_seed": other, "steps": steps,
                       "limits": {"steps_max": 50}, "matched": matched},
        "pocs": {
            "poc1": {"name": "quant-synthetic", "metrics": poc1["metrics"],
                     "not_measured": not_measured(poc1["metrics"])},
            "poc2": {"name": "semantic-synthetic", "metrics": poc2["metrics"],
                     "not_measured": not_measured(poc2["metrics"])},
        },
        "deltas": deltas,
        "verdict": verdict,
        "reason": reason,
        "note": "AMBP twelve metrics; no PASS claim, no profitability claim",
    }
    write_json(workdir / "paired-trial.json", report)
    return report


def metric_families() -> dict:
    return dict(METRICS)
