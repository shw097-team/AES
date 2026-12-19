"""r5 native-collaboration plan layer.

execplan.json is the single source of truth for a CKRS task's
collaboration form (GOAL / EXECPLAN / todo / O0-O8 are projections).
Lane receipts are tamper-evident, not tamper-proof: the host has no
native subagent receipt, so lanes are pre-registered before spawn and
verified by artifact existence, hash and mtime ordering.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

MODES = ("thin", "quick", "adaptive", "standard", "exhaustive")
LANE_FLOOR = {"thin": 0, "quick": 1, "adaptive": 2, "standard": 2, "exhaustive": 3}
LANE_MIN_BYTES = {"thin": 0, "quick": 800, "adaptive": 2000, "standard": 2500,
                  "exhaustive": 3000}
DAG_NODES = ["O0_local", "O1_lanes", "O2_coverage", "O3_synthesis",
             "O4_gap", "O5_evidence", "O6_challenge", "O7_report",
             "O8_closeout"]


def classify_mode(*, est_sources=0, cross_document=False, stakes="normal",
                  decomposable=True):
    """Mode from measurable pre-task features. Minimal prompt length is
    NOT a feature: a short prompt can be a deep task."""
    if stakes not in ("normal", "high"):
        raise ValueError(f"unknown stakes {stakes}")
    if est_sources < 0:
        raise ValueError("est_sources must be >= 0")
    if cross_document or est_sources >= 40 or stakes == "high":
        return "exhaustive" if (cross_document and est_sources >= 40) else "standard"
    if est_sources >= 15 or decomposable:
        return "adaptive"
    return "quick"


def new_execplan(*, task_id, goal_ref, question, mode, budget=None):
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode}")
    return {
        "schema_version": 1,
        "kind": "WebMuseExecPlan",
        "task_id": task_id,
        "goal_ref": goal_ref,
        "question": question,
        "mode": mode,
        "lane_floor": LANE_FLOOR[mode],
        "dag": [{"node": n, "status": "pending"} for n in DAG_NODES],
        "budget": budget or {"searches_max": 90, "opens_max": 60,
                              "lanes_max": 4, "wall_seconds_max": 900},
        "lanes": [],
        "created_at_epoch": time.time(),
        "truth_source": "execplan.json",
        "projections": ["GOAL", "EXECPLAN.md", "todo", "core O0-O8"],
        "receipt_class": "TAMPER_EVIDENT_NOT_HOST_RECEIPT",
    }


def register_lane(plan, *, lane_id, role, artifact_path):
    if any(l["lane_id"] == lane_id for l in plan["lanes"]):
        raise ValueError(f"lane {lane_id} already registered")
    resolved = str(Path(artifact_path).resolve())
    if any(str(Path(l["artifact_path"]).resolve()) == resolved
           for l in plan["lanes"]):
        raise ValueError("artifact_path already bound to another lane")
    if len(plan["lanes"]) >= plan["budget"].get("lanes_max", 4):
        raise ValueError("lanes_max exceeded")
    plan["lanes"].append({
        "lane_id": lane_id, "role": role,
        "artifact_path": str(artifact_path),
        "registered_at_epoch": time.time(),
        "status": "registered",
    })
    return plan


def verify_lanes(plan, *, deliver_at_epoch=None):
    """Fail-closed lane verification: floor, existence, hash, mtime order."""
    deliver_at_epoch = deliver_at_epoch or time.time()
    errors, verified = [], []
    if len(plan["lanes"]) < plan["lane_floor"]:
        errors.append(
            f"LANE_FLOOR:{len(plan['lanes'])}<{plan['lane_floor']}")
    for lane in plan["lanes"]:
        p = Path(lane["artifact_path"])
        if not p.is_file() or p.stat().st_size == 0:
            errors.append(f"LANE_ARTIFACT_MISSING:{lane['lane_id']}")
            continue
        min_bytes = LANE_MIN_BYTES.get(plan.get("mode", "adaptive"), 2000)
        if p.stat().st_size < min_bytes:
            errors.append(
                f"LANE_TOO_SHALLOW:{lane['lane_id']}:"
                f"{p.stat().st_size}<{min_bytes}")
            continue
        mtime = p.stat().st_mtime
        if mtime < lane["registered_at_epoch"] - 1:
            errors.append(f"LANE_MTIME_BEFORE_REGISTER:{lane['lane_id']}")
            continue
        if mtime > deliver_at_epoch + 1:
            errors.append(f"LANE_MTIME_AFTER_DELIVER:{lane['lane_id']}")
            continue
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if lane.get("sha256") and lane["sha256"] != digest:
            errors.append(f"LANE_HASH_DRIFT:{lane['lane_id']}")
            continue
        lane["sha256"] = digest
        lane["status"] = "verified"
        verified.append(lane["lane_id"])
    return {"ok": not errors, "errors": errors, "verified": verified,
            "receipt_class": plan["receipt_class"]}


def local_leg_disclosure(meta):
    """S5: a degraded local leg must surface in deliverables, not pass
    silently."""
    leg = (meta or {}).get("local_leg") or {}
    degraded = (leg.get("qmd_vsearch_rounds", 0) >= 1
                and not leg.get("local_hits"))
    return "LOCAL_LEG_DEGRADED" if degraded else "LOCAL_LEG_OK"


def cost_summary(events):
    """Ledger-derived counts (program counted, not META self-report)."""
    counts = {}
    for e in events or []:
        kind = e.get("event") or e.get("kind") or "unknown"
        counts[kind] = counts.get(kind, 0) + 1
    return {"event_counts": counts,
            "token_cost": "UNMEASURED_HOST_NO_INTERFACE"}
