#!/usr/bin/env python3
"""Aggregate three-arm validity, treatment, blind quality, ceiling and cost."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path


PROTOCOL = Path(__file__).resolve().parent.parent / "protocol"
ARMS = ("ckrs061", "ckrs050", "native")
RETRIEVAL_SUBCOMMANDS = {
    "search", "search-batch", "engineering-research",
}
METRICS = (
    "activity_seconds", "elapsed_seconds",
    "total_tokens", "aggregate_total_tokens",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def mean(values):
    values = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return sum(values) / len(values) if values else None


def nearest_p90(values):
    vals = sorted(v for v in values if isinstance(v, (int, float)))
    if not vals:
        return None
    idx = min(len(vals) - 1, max(0, math.ceil(0.9 * len(vals)) - 1))
    return vals[idx]


def _all_files(delivery: Path, name: str) -> list[Path]:
    if not delivery.is_dir():
        return []
    return [p for p in delivery.rglob(name) if p.is_file()]


def analyze_cell_activation(cell: dict, arm: str) -> dict:
    events = cell.get("main_orchestration_events") or []
    tools = [e for e in events if e.get("type") == "tool"]
    cli = [e for e in events if e.get("type") == "cli"]
    by_role: dict[str, list[dict]] = {}
    for ev in tools:
        role = ev.get("role")
        if role:
            by_role.setdefault(role, []).append(ev)
    by_sub: dict[str, list[dict]] = {}
    for ev in cli:
        by_sub.setdefault(ev.get("subcommand"), []).append(ev)
    boot = by_sub.get("research-bootstrap", [])
    verify = by_sub.get("host-receipt-verify", [])
    activation = [e for e in verify if e.get("phase") == "activation"]
    completion = [e for e in verify if e.get("phase") == "completion"]
    closeout = by_sub.get("research-closeout", [])
    retrieval = [
        e for sub, rows in by_sub.items() if sub in RETRIEVAL_SUBCOMMANDS
        for e in rows
    ]
    goal = by_role.get("goal", [])
    plan = by_role.get("plan", [])
    spawn = by_role.get("spawn", [])
    wait = by_role.get("wait", [])
    close = by_role.get("close", [])

    delivery = cell.get("_delivery_path")
    delivery = Path(delivery) if delivery else None
    gate_states = []
    artifact_names = set()
    if delivery is not None and delivery.is_dir():
        for gate_path in _all_files(delivery, "research-gate.json"):
            artifact_names.add("research-gate.json")
            try:
                gate = read_json(gate_path)
                if isinstance(gate.get("status"), str):
                    gate_states.append(gate["status"])
            except Exception:
                gate_states.append("INVALID")
        for name in (
            "execplan.json", "goal-card.json", "bootstrap-receipt.json",
            "host-activation.json", "host-completion.json",
        ):
            if _all_files(delivery, name):
                artifact_names.add(name)

    def min_seq(rows):
        return min((e.get("seq", 0) for e in rows), default=None)

    def max_seq(rows):
        return max((e.get("seq", 0) for e in rows), default=None)

    boot_seq = min_seq(boot)
    act_seq = min_seq(activation)
    comp_seq = min_seq(completion)
    close_seq = min_seq(closeout)
    retr_seq = min_seq(retrieval)
    goal_seq = min_seq(goal)
    plan_seq = min_seq(plan)

    spawn_before = [
        e for e in spawn if act_seq is not None and e.get("seq", 0) < act_seq
    ]
    spawn_ids = []
    for ev in spawn_before:
        ident = ev.get("agent_id") or ev.get("call_id") or f"seq:{ev.get('seq')}"
        spawn_ids.append(str(ident))
    spawn_ids = list(dict.fromkeys(spawn_ids))
    exact_ids = all(e.get("agent_id") for e in spawn_before)
    if exact_ids:
        def ids_of(ev: dict) -> set[str]:
            out = set()
            if ev.get("agent_id"):
                out.add(str(ev["agent_id"]))
            for value in ev.get("agent_ids") or []:
                out.add(str(value))
            return out

        completed_ids = []
        for ident in spawn_ids:
            s = [
                e["seq"] for e in spawn_before
                if str(e.get("agent_id")) == ident
            ]
            w = [
                e["seq"] for e in wait
                if ident in ids_of(e)
            ]
            c = [
                e["seq"] for e in close
                if ident in ids_of(e)
            ]
            if s and w and c and min(s) < min(w) and min(w) < min(c):
                completed_ids.append(ident)
    else:
        # IDs unavailable in one or more calls: use distinct call counts and
        # timing, and report that exact identity matching was unavailable.
        first_spawn = min_seq(spawn_before)
        w_after = [e for e in wait if first_spawn is not None and e.get("seq", 0) > first_spawn]
        c_after = [
            e for e in close
            if first_spawn is not None and e.get("seq", 0) > first_spawn
        ]
        completed_ids = [
            f"unmatched-lane-{i+1}" for i in range(min(
                len(spawn_ids), len(w_after), len(c_after)))
        ]
    exact_lane_matching = exact_ids

    checks = {
        "bootstrap_present": bool(boot),
        "activation_verify_present": bool(activation),
        "completion_verify_present": bool(completion),
        "closeout_present": bool(closeout),
        "retrieval_present": bool(retrieval),
        "bootstrap_before_activation": (
            boot_seq is not None and act_seq is not None and boot_seq < act_seq
        ),
        "goal_present_before_activation": (
            bool(goal) and (goal_seq is not None and act_seq is not None and goal_seq < act_seq)
        ),
        "plan_present_before_activation": (
            bool(plan) and (plan_seq is not None and act_seq is not None and plan_seq < act_seq)
        ),
        "portable_execplan_artifact_present": "execplan.json" in artifact_names,
        "at_least_two_spawns_before_activation": len(spawn_ids) >= 2,
        "at_least_two_completed_lanes": len(completed_ids) >= 2,
        "activation_before_retrieval": (
            act_seq is not None and retr_seq is not None and act_seq < retr_seq
        ),
        "completion_after_activation": (
            comp_seq is not None and act_seq is not None and comp_seq > act_seq
        ),
        "closeout_after_completion_and_retrieval": (
            close_seq is not None and comp_seq is not None
            and (retr_seq is None or close_seq > retr_seq)
            and (
                close_seq > comp_seq
                or (
                    "COMPLETED" in gate_states
                    and close_seq > (act_seq or 0)
                )
            )
        ),
        "gate_file_status_completed_or_absent": (
            not gate_states or "COMPLETED" in gate_states
        ),
    }
    plan_ok = (
        checks["plan_present_before_activation"]
        or checks["portable_execplan_artifact_present"]
    )
    required = [
        "bootstrap_present", "activation_verify_present",
        "completion_verify_present", "closeout_present", "retrieval_present",
        "bootstrap_before_activation", "goal_present_before_activation",
        "at_least_two_spawns_before_activation", "at_least_two_completed_lanes",
        "activation_before_retrieval", "completion_after_activation",
        "closeout_after_completion_and_retrieval",
        "gate_file_status_completed_or_absent",
    ]
    full_orchestration_ok = all(checks[k] for k in required) and plan_ok
    gate_signals_present = any((
        bool(boot), bool(activation), bool(completion), bool(closeout),
        bool(goal), bool(plan), bool(spawn),
    ))
    atomic_ok = bool(
        int(cell.get("ckrs_cli_invocation_count") or 0) >= 1
        and int(cell.get("non_research_atomic_count") or 0) > 0
        and not gate_signals_present
    )
    ok = full_orchestration_ok or atomic_ok
    reasons = [k for k in required if not checks[k]]
    if not plan_ok:
        reasons.append("plan_missing")
    if atomic_ok:
        reasons = []
        mode = "non_research_atomic_lookup"
    elif full_orchestration_ok:
        mode = "full_native_orchestration"
    else:
        mode = "invalid"
    return {
        "arm": arm,
        "ok": ok,
        "mode": mode,
        "reasons": reasons,
        "full_orchestration_ok": full_orchestration_ok,
        "atomic_lookup_ok": atomic_ok,
        "non_research_atomic_marker_count": int(
            cell.get("non_research_atomic_count") or 0),
        "checks": checks,
        "plan_mode": (
            "native_plan" if checks["plan_present_before_activation"]
            else ("portable_execplan_fallback" if plan_ok else "missing")
        ),
        "event_counts": {
            "tool_events": len(tools),
            "cli_events": len(cli),
            "goal_tool_calls": len(goal),
            "plan_tool_calls": len(plan),
            "spawn_calls_total": len(spawn),
            "spawn_calls_before_activation": len(spawn_before),
            "distinct_spawn_lanes": len(spawn_ids),
            "completed_lanes": len(completed_ids),
            "wait_calls_total": len(wait),
            "close_calls_total": len(close),
            "bootstrap_calls": len(boot),
            "activation_verify_calls": len(activation),
            "completion_verify_calls": len(completion),
            "closeout_calls": len(closeout),
            "retrieval_calls": len(retrieval),
        },
        "exact_lane_id_matching": exact_lane_matching,
        "gate_states": gate_states,
        "artifact_names": sorted(artifact_names),
        "first_retrieval_seq": retr_seq,
        "activation_seq": act_seq,
        "discipline_note": (
            "Rollout cross-check is observational/structural; host receipt "
            "verifier does not cryptographically authenticate host events."
        ),
    }


def cell_treatment(cell: dict, arm: str) -> dict:
    if arm == "ckrs061":
        return analyze_cell_activation(cell, arm)
    if arm == "ckrs050":
        cli = int(cell.get("ckrs_cli_invocation_count") or 0)
        skill = int(cell.get("ckrs_skill_read_count") or 0)
        return {
            "arm": arm,
            "ok": cli >= 1 or skill >= 1,
            "reasons": [] if (cli >= 1 or skill >= 1) else ["NO_V050_ACTIVITY"],
            "ckrs_cli_invocation_count": cli,
            "ckrs_skill_read_count": skill,
        }
    cli = int(cell.get("ckrs_cli_invocation_count") or 0)
    skill = int(cell.get("ckrs_skill_read_count") or 0)
    bad_paths = [
        p for p in (cell.get("delivery_files") or [])
        if "ckrs" in str(p).casefold()
    ]
    contamination_events = [
        e for e in (cell.get("main_orchestration_events") or [])
        if e.get("type") == "cli"
    ]
    return {
        "arm": arm,
        "ok": bool(cli == 0 and skill == 0 and not bad_paths and not contamination_events),
        "reasons": [] if (cli == 0 and skill == 0 and not bad_paths and not contamination_events)
        else ["NATIVE_CKRS_ACTIVITY"],
        "ckrs_cli_invocation_count": cli,
        "ckrs_skill_read_count": skill,
        "ckrs_paths": bad_paths[:20],
        "cli_events": len(contamination_events),
    }


def validate_judge(path: Path, mapping: dict, tasks_by_id: dict,
                   dimensions: list[str]) -> dict:
    raw = read_json(path)
    errors: list[str] = []
    cases = raw.get("cases")
    prefs = raw.get("task_preferences")
    if not isinstance(cases, dict):
        raise ValueError("cases must be object")
    if set(cases) != set(mapping):
        errors.append("case set mismatch")
    normalized = {}
    for case_id, info in mapping.items():
        row = cases.get(case_id)
        if not isinstance(row, dict):
            errors.append(f"{case_id}: missing")
            continue
        task_id = info["task_id"]
        if row.get("task_id") != task_id:
            errors.append(f"{case_id}: task_id mismatch")
        scores = row.get("scores")
        if not isinstance(scores, dict) or set(scores) != set(dimensions):
            errors.append(f"{case_id}: dimension keys mismatch")
            scores = {}
        clean_scores = {}
        for dim in dimensions:
            val = scores.get(dim)
            if isinstance(val, bool) or not isinstance(val, int) or not 0 <= val <= 4:
                errors.append(f"{case_id}/{dim}: invalid score {val!r}")
                val = 0
            clean_scores[dim] = val
        point_ids = [
            p["point_id"] for p in tasks_by_id[task_id]["required_points"]
        ]
        covered = row.get("required_points_covered")
        if not isinstance(covered, list) or any(p not in point_ids for p in covered):
            errors.append(f"{case_id}: required_points_covered invalid")
            covered = []
        covered = sorted(set(covered), key=point_ids.index)
        crit = row.get("critical_errors", 0)
        if isinstance(crit, bool) or not isinstance(crit, int) or crit < 0:
            errors.append(f"{case_id}: critical_errors invalid")
            crit = 0
        normalized[case_id] = {
            "task_id": task_id,
            "total": sum(clean_scores.values()),
            "scores": clean_scores,
            "required_points_covered": covered,
            "required_points_total": len(point_ids),
            "critical_errors": crit,
            "critical_error_notes": row.get("critical_error_notes") or [],
            "strengths": row.get("strengths") or "",
            "weaknesses": row.get("weaknesses") or "",
        }
    if not isinstance(prefs, dict):
        errors.append("task_preferences must be object")
        prefs = {}
    if set(prefs) != set(tasks_by_id):
        errors.append("task_preferences task set mismatch")
    norm_prefs = {}
    for task_id in tasks_by_id:
        entry = prefs.get(task_id) or {}
        preferred = entry.get("preferred_case")
        candidates = [
            cid for cid, info in mapping.items() if info["task_id"] == task_id
        ]
        if preferred not in candidates + ["tie"]:
            errors.append(f"{task_id}: invalid preferred_case {preferred!r}")
            preferred = "tie"
        arm = "tie" if preferred == "tie" else mapping[preferred]["arm"]
        norm_prefs[task_id] = {
            "preferred_case": preferred,
            "preferred_arm": arm,
            "reason": entry.get("reason") or "",
        }
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "source_ref": path.name,
        "source_sha256": sha256_file(path),
        "cases": normalized,
        "task_preferences": norm_prefs,
    }


def nearest_values(rows: list[float]):
    return {
        "mean": round(mean(rows), 4) if rows else None,
        "p90": nearest_p90(rows),
        "max": max(rows) if rows else None,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.out_root
    tasks_doc = read_json(PROTOCOL / "tasks.json")
    rubric = read_json(PROTOCOL / "rubric.json")
    arms_doc = read_json(PROTOCOL / "arms-config.json")
    tasks_by_id = {t["task_id"]: t for t in tasks_doc["tasks"]}
    task_ids = list(tasks_by_id)
    dimensions = rubric["dimensions"]
    cell_mapping = read_json(out / "control" / "mapping.json")
    mapping = read_json(
        out / "judge_input" / "control" / "rfc_mapping.json"
    )["cases"]
    cells = []
    for cid, info in sorted(cell_mapping.items()):
        cell = read_json(out / "cells" / cid / "cell.json")
        cell["_delivery_path"] = str(out / "cells" / cid / "delivery")
        cells.append((cid, cell))

    validity_errors = []
    validations = read_json(out / "control" / "preflight.json").get("validations", [])
    val_by_home = {
        (v.get("arm"), v.get("home_ref")): v for v in validations
    }
    for cid, cell in cells:
        if not cell.get("valid"):
            validity_errors.append(f"{cid}: cell.valid false")
        if cell.get("exit_code") != 0 or cell.get("timed_out"):
            validity_errors.append(f"{cid}: exit/timeout")
        if cell.get("infrastructure_errors", 0) != 0:
            validity_errors.append(f"{cid}: infrastructure error")
        if cell.get("seed_mutated"):
            validity_errors.append(f"{cid}: seed mutated")
        main = cell.get("main_rollout") or {}
        if not main.get("task_complete") or main.get("total_tokens") is None:
            validity_errors.append(f"{cid}: incomplete telemetry")
        key = (cell["arm"], cell.get("home_ref"))
        val = val_by_home.get(key)
        if not val:
            validity_errors.append(f"{cid}: missing home validation {key}")
            continue
        if val.get("auth_json_present") is not True:
            validity_errors.append(f"{cid}: auth present false")
        if cell["arm"] == "native":
            if val.get("ckrs_absent") is not True:
                validity_errors.append(f"{cid}: native CKRS absent false")
        else:
            expected = arms_doc["arms"][cell["arm"]]
            if (val.get("installed_version") != expected["version"]
                    or val.get("installed_tree_sha256") != expected["tree_sha256"]):
                validity_errors.append(f"{cid}: version/tree mismatch")
    if len(cells) != len(task_ids) * 3:
        validity_errors.append(f"expected {len(task_ids) * 3} cells, got {len(cells)}")
    probe = read_json(out / "preflight" / "runtime_probe.json")
    runtime_probe_ok = probe.get("ok") is True
    if not runtime_probe_ok:
        validity_errors.append("runtime probe not ok")
    validity_ok = not validity_errors

    activation = {}
    treatment_ok = True
    for cid, cell in cells:
        arm = cell["arm"]
        rec = cell_treatment(cell, arm)
        activation[cid] = rec
        if not rec["ok"]:
            treatment_ok = False

    j1 = validate_judge(out / "judges" / "j1_result.json", mapping,
                        tasks_by_id, dimensions)
    j2 = validate_judge(out / "judges" / "j2_result.json", mapping,
                        tasks_by_id, dimensions)
    judges = {"j1": j1, "j2": j2}
    blind_audits = {}
    blind_ok = True
    for judge in ("j1", "j2"):
        audit = read_json(out / "judge_input" / "control" / f"blind-audit-{judge}.json")
        blind_audits[judge] = audit
        if audit.get("ok") is not True:
            blind_ok = False

    by_arm: dict[str, dict[str, list[float]]] = {
        arm: {metric: [] for metric in METRICS} for arm in ARMS
    }
    per_task_cost = {}
    for cid, cell in cells:
        arm = cell["arm"]
        task_id = cell["task_id"]
        main = cell.get("main_rollout") or {}
        row = {
            "activity_seconds": main.get("activity_seconds"),
            "elapsed_seconds": cell.get("elapsed_seconds"),
            "total_tokens": main.get("total_tokens"),
            "aggregate_total_tokens": cell.get("aggregate_total_tokens"),
        }
        for metric, value in row.items():
            if isinstance(value, (int, float)):
                by_arm[arm][metric].append(float(value))
        per_task_cost.setdefault(task_id, {}).setdefault(arm, row)
    pooled = {
        arm: {metric: mean(by_arm[arm][metric]) for metric in METRICS}
        for arm in ARMS
    }
    pooled_ratios = {}
    for comp_arm, base_arm in (
        ("ckrs061", "native"), ("ckrs050", "native"), ("ckrs061", "ckrs050"),
    ):
        pooled_ratios[f"{comp_arm}_over_{base_arm}"] = {
            metric: (
                round(pooled[comp_arm][metric] / pooled[base_arm][metric], 4)
                if pooled[base_arm][metric] and pooled[comp_arm][metric] is not None
                else None
            )
            for metric in METRICS
        }
    task_ratio = {}
    for comp_arm, base_arm in (
        ("ckrs061", "native"), ("ckrs050", "native"), ("ckrs061", "ckrs050"),
    ):
        key = f"{comp_arm}_over_{base_arm}"
        task_ratio[key] = {}
        for metric in METRICS:
            ratios = []
            for task_id in task_ids:
                c = per_task_cost[task_id].get(comp_arm, {}).get(metric)
                n = per_task_cost[task_id].get(base_arm, {}).get(metric)
                if isinstance(c, (int, float)) and isinstance(n, (int, float)) and n:
                    ratios.append(round(c / n, 4))
            task_ratio[key][metric] = nearest_values(ratios)

    score_stats = {}
    preference_counts = {
        "j1": {arm: 0 for arm in (*ARMS, "tie")},
        "j2": {arm: 0 for arm in (*ARMS, "tie")},
        "combined": {arm: 0 for arm in (*ARMS, "tie")},
    }
    preference_matrix = {tid: {} for tid in task_ids}
    for label, judge in judges.items():
        arms_stat = {}
        for arm in ARMS:
            vals = []
            crit = 0
            covered = 0
            possible = 0
            for cid, row in judge["cases"].items():
                if mapping[cid]["arm"] != arm:
                    continue
                vals.append(row["total"])
                crit += row["critical_errors"]
                covered += len(row["required_points_covered"])
                possible += row["required_points_total"]
            arms_stat[arm] = {
                "count": len(vals),
                "case_sum": sum(vals),
                "case_mean": round(mean(vals), 4) if vals else None,
                "critical_errors": crit,
                "coverage": round(covered / possible, 4) if possible else None,
                "covered": covered,
                "possible": possible,
            }
        score_stats[label] = arms_stat
        for task_id, pref in judge["task_preferences"].items():
            arm = pref["preferred_arm"]
            preference_counts[label][arm] += 1
            preference_counts["combined"][arm] += 1
            preference_matrix[task_id][label] = pref

    ceiling = {}
    ceiling_errors = []
    for label, judge in judges.items():
        ceiling[label] = {}
        for arm in ARMS:
            totals = [
                row["total"] for cid, row in judge["cases"].items()
                if mapping[cid]["arm"] == arm
            ]
            m = mean(totals)
            rate = sum(1 for v in totals if v >= 32) / len(totals) if totals else 0
            mean_ratio = (m / 32.0) if m is not None else None
            ceiling[label][arm] = {
                "count": len(totals),
                "mean": round(m, 4) if m is not None else None,
                "ceiling_count": sum(1 for v in totals if v >= 32),
                "ceiling_rate": round(rate, 4),
                "mean_over_max": round(mean_ratio, 4) if mean_ratio is not None else None,
            }
            if rate >= 0.25:
                ceiling_errors.append(f"{label}/{arm}: ceiling rate {rate}")
            if m is not None and m >= 0.9 * 32:
                ceiling_errors.append(f"{label}/{arm}: mean >= 90%")
    ceiling_ok = not ceiling_errors

    def compare(a: str, b: str) -> dict:
        both_judges_higher = all(
            score_stats[j][a]["case_mean"] > score_stats[j][b]["case_mean"]
            for j in ("j1", "j2")
        )
        pref_votes = preference_counts["combined"][a] > preference_counts["combined"][b]
        critical_zero = sum(
            score_stats[j][a]["critical_errors"] for j in ("j1", "j2")
        ) == 0
        coverage_non_inferior = all(
            score_stats[j][a]["coverage"] >= score_stats[j][b]["coverage"]
            for j in ("j1", "j2")
        )
        return {
            "both_judges_case_mean_higher": both_judges_higher,
            "preference_votes_strictly_more": pref_votes,
            "critical_errors_zero": critical_zero,
            "coverage_non_inferior": coverage_non_inferior,
            "pass": bool(
                both_judges_higher and pref_votes and critical_zero
                and coverage_non_inferior
            ),
        }

    quality_vs_native = compare("ckrs061", "native")
    quality_vs_050 = compare("ckrs061", "ckrs050")

    def cost_block(ratios: dict) -> dict:
        wall = ratios.get("activity_seconds")
        main = ratios.get("total_tokens")
        agg = ratios.get("aggregate_total_tokens")
        return {
            "mean_within_4x": bool(
                wall is not None and main is not None and agg is not None
                and wall <= 4.0 and main <= 4.0 and agg <= 4.0
            ),
            "mean_within_2x_stretch": bool(
                wall is not None and main is not None and agg is not None
                and wall <= 2.0 and main <= 2.0 and agg <= 2.0
            ),
        }

    cost_vs_native = cost_block(pooled_ratios["ckrs061_over_native"])
    tail_vs_native = all(
        (row.get("p90") is not None and row["p90"] <= 4.0
         and row.get("max") is not None and row["max"] <= 4.0)
        for metric, row in task_ratio["ckrs061_over_native"].items()
        if metric in ("activity_seconds", "total_tokens", "aggregate_total_tokens")
    )
    cost_vs_native["task_p90_and_max_within_4x"] = tail_vs_native
    cost_vs_050 = cost_block(pooled_ratios["ckrs061_over_ckrs050"])

    if not validity_ok:
        verdict = "INVALID"
    elif not treatment_ok:
        verdict = "INVALID_TREATMENT"
    elif not blind_ok:
        verdict = "INVALID_BLINDING"
    elif not ceiling_ok:
        verdict = "EVAL_INVALID_CEILING"
    elif not quality_vs_native["pass"]:
        verdict = "QUALITY_NOT_PROVEN"
    elif cost_vs_native["mean_within_4x"]:
        verdict = "QUALITY_PILOT_PASS_VS_NATIVE_COST_MEAN_WITHIN_4X"
    else:
        verdict = "QUALITY_PILOT_PASS_VS_NATIVE_COST_MEAN_OVER_4X"

    result = {
        "schema_version": 1,
        "kind": "CKRSV061ThreeArmResult",
        "verdict": verdict,
        "scope": (
            "4 public-RFC tasks x 3 arms x 1 repeat = 12 cells; "
            "2 fresh-context blind judges; personal/community directional pilot"
        ),
        "evaluated_at": datetime.now().astimezone().isoformat(),
        "protocol_manifest_sha256": sha256_file(PROTOCOL / "protocol-manifest.json"),
        "arms_config_sha256": sha256_file(PROTOCOL / "arms-config.json"),
        "run_meta": read_json(out / "run-meta.json"),
        "gates": {
            "validity": {"pass": validity_ok, "errors": validity_errors},
            "treatment": {"pass": treatment_ok},
            "blind": {
                "pass": blind_ok,
                "j1": blind_audits["j1"],
                "j2": blind_audits["j2"],
            },
            "ceiling": {
                "pass": ceiling_ok,
                "errors": ceiling_errors,
                "by_judge_and_arm": ceiling,
            },
            "quality_vs_native": quality_vs_native,
            "quality_upgrade_vs_050": quality_vs_050,
            "cost_vs_native": cost_vs_native,
            "cost_vs_050": cost_vs_050,
        },
        "activation": activation,
        "activation_summary": {
            arm: {
                "cells": sum(1 for c in cells if c[1]["arm"] == arm),
                "pass": sum(
                    1 for cid, cell in cells
                    if cell["arm"] == arm and activation[cid]["ok"]
                ),
                "mode_counts": {
                    mode: sum(
                        1 for cid, cell in cells
                        if cell["arm"] == arm
                        and activation[cid].get("mode") == mode
                    )
                    for mode in (
                        "full_native_orchestration",
                        "non_research_atomic_lookup",
                        "invalid",
                    )
                } if arm == "ckrs061" else {},
            }
            for arm in ARMS
        },
        "judges": {
            label: {
                "source_ref": judge["source_ref"],
                "source_sha256": judge["source_sha256"],
                "stats": score_stats[label],
                "cases": judge["cases"],
                "task_preferences": judge["task_preferences"],
            }
            for label, judge in judges.items()
        },
        "preference_counts": preference_counts,
        "preference_matrix": preference_matrix,
        "cost": {
            "pooled_means": pooled,
            "pooled_ratios": pooled_ratios,
            "task_ratios": task_ratio,
            "per_task": per_task_cost,
        },
        "limitations": [
            "4 tasks x 1 repeat = 12 cells is a cost-constrained directional pilot, not a formal held-out benchmark.",
            "Single model and single public-RFC corpus; cannot generalize to all research domains.",
            "Logical CODEX_HOME/cwd isolation is not an OS security boundary.",
            "Blind evaluation is subjective and uses the same model family in fresh contexts.",
            "Host-receipt verification is structural, not cryptographic host attestation.",
            "Task-level p90 with 4 tasks is effectively the max and is reported with that limitation.",
        ],
    }
    write_json(out / "result.json", result)
    md = [
        "# CKRS v0.6.1 / v0.5.0 / Native — 三臂實測結果摘要",
        "",
        f"Verdict: **{verdict}**",
        "",
        "| Gate | Pass |",
        "|---|---|",
        f"| validity | {validity_ok} |",
        f"| treatment | {treatment_ok} |",
        f"| blind | {blind_ok} |",
        f"| ceiling | {ceiling_ok} |",
        f"| quality vs Native | {quality_vs_native['pass']} |",
        f"| upgrade vs v0.5.0 | {quality_vs_050['pass']} |",
        f"| cost mean ≤4× Native | {cost_vs_native['mean_within_4x']} |",
        "",
        "| Metric | CKRS v0.6.1 | CKRS v0.5.0 | Native | v0.6.1/Native | v0.5.0/Native | v0.6.1/v0.5.0 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for metric in METRICS:
        md.append(
            f"| {metric} | {pooled['ckrs061'][metric]} | {pooled['ckrs050'][metric]} | "
            f"{pooled['native'][metric]} | {pooled_ratios['ckrs061_over_native'][metric]}× | "
            f"{pooled_ratios['ckrs050_over_native'][metric]}× | "
            f"{pooled_ratios['ckrs061_over_ckrs050'][metric]}× |"
        )
    md += [
        "",
        "## Judge case means /32",
        "",
        "| Judge | v0.6.1 | v0.5.0 | Native |",
        "|---|---:|---:|---:|",
    ]
    for label in ("j1", "j2"):
        md.append(
            f"| {label} | {score_stats[label]['ckrs061']['case_mean']} | "
            f"{score_stats[label]['ckrs050']['case_mean']} | "
            f"{score_stats[label]['native']['case_mean']} |"
        )
    md += [
        "",
        f"Combined preferences: {preference_counts['combined']}",
        f"Activation pass counts: {result['activation_summary']}",
    ]
    (out / "RESULT_SUMMARY.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "verdict": verdict,
        "gates": result["gates"],
        "activation_summary": result["activation_summary"],
        "pooled_ratios": pooled_ratios,
        "preference_counts": preference_counts,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
