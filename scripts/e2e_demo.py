#!/usr/bin/env python3
"""AES v0.1.0 E2E demo: real CLI invocations producing evidence/e2e receipts.

Run:  python scripts/e2e_demo.py
No network, no writes to PA-ASES_Workspace or CKRS_Workspace.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "evidence" / "e2e"
ENV = os.environ.copy()
ENV["PYTHONPATH"] = str(ROOT / "src")


def cli(*args, expect=(0,)):
    p = subprocess.run([sys.executable, "-m", "aes", *map(str, args)], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", env=ENV, timeout=120)
    if p.returncode not in expect:
        raise SystemExit(f"CLI failed {args}: rc={p.returncode}\n{p.stdout}\n{p.stderr}")
    return p.returncode, json.loads(p.stdout)


def dump(name: str, obj) -> Path:
    p = E2E / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    E2E.mkdir(parents=True, exist_ok=True)
    summary = {"ok": True, "product": "AES", "version": "0.1.0", "steps": {}}

    # 1) host probe against the real observed tool list
    tools_file = ROOT / "evidence" / "external" / "host-tools-2026-12-19.json"
    _, hp = cli("host-probe", "--tools-file", tools_file, "--out", E2E / "host-probe.json")
    summary["steps"]["host_probe"] = {"ok": hp["ok"], "status": hp["status"],
                                      "plan_available": hp["plan_available"], "plan_mode": hp["plan_mode"],
                                      "missing": hp["missing"]}
    assert hp["ok"] is True and hp["plan_available"] is False

    # 2) plan validate (real CLI) on an AES exec plan
    plan_dir = E2E / "plan"
    plan_dir.mkdir(parents=True, exist_ok=True)
    goal = {
        "goal_id": "goal-aes-first-usable", "mission_id": "AES",
        "objective": "Deliver first usable AES (AMBP + CLI + tests + evidence + GitHub push)",
        "constraints": ["read-only PA-ASES_Workspace and CKRS_Workspace", "max 5 full-stack loops",
                        "no fabricated evidence or release claim"],
        "verification": ["pytest passes", "AMBP bundle verified", "CKRS 0.6.1 binding verified", "push readback"],
        "stop_conditions": ["5 loop cap", "safety violation", "Owner cancellation"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:aes-first-usable",
        "source": "PORTABLE_GOAL",
    }
    execplan = {
        "plan_id": "aes-first-usable-plan", "plan_version": 1, "goal_id": "goal-aes-first-usable",
        "status": "ACTIVE", "change_reason": "first usable AES v0.1.0",
        "tasks": [
            {"id": "T01", "depends_on": [], "lane": "main", "write_scope": ["AMBP/README.md"], "expected": "goal/authorization frozen"},
            {"id": "T02", "depends_on": ["T01"], "lane": "main", "write_scope": ["AMBP/blueprint", "AMBP/bundle"], "expected": "AMBP compiled"},
            {"id": "T03", "depends_on": ["T01"], "lane": "lane-core", "write_scope": ["src/aes/orchestration.py"], "expected": "validators tests green"},
            {"id": "T04", "depends_on": ["T01"], "lane": "lane-core", "write_scope": ["src/aes/round_guard.py"], "expected": "round/effect tests green"},
            {"id": "T05", "depends_on": ["T03", "T04"], "lane": "main", "write_scope": ["src/aes/cli.py"], "expected": "CLI + doctor + manifest"},
        ],
    }
    (plan_dir / "goal-card.json").write_text(json.dumps(goal, ensure_ascii=False, indent=2), encoding="utf-8")
    (plan_dir / "execplan.json").write_text(json.dumps(execplan, ensure_ascii=False, indent=2), encoding="utf-8")
    _, pv = cli("plan", "validate", "--plan", plan_dir / "execplan.json", "--goal-card", plan_dir / "goal-card.json")
    dump("plan-validate.json", pv)
    summary["steps"]["plan_validate"] = {"ok": pv["ok"], "topological_order": pv["topological_order"]}
    assert pv["ok"] is True and pv["topological_order"] == ["T01", "T02", "T03", "T04", "T05"]

    # 3) round guard + strategy + effect demo (real CLI, temp state)
    actions = []
    with tempfile.TemporaryDirectory(prefix="aes-e2e-") as td:
        state = Path(td) / "state.db"
        base = ["--state", str(state), "--mission", "demo-m1"]
        deadline = time.time() + 600
        actions.append(("init", cli("round", "init", *base, "--binding", "b1", "--deadline", deadline)[1]))
        actions.append(("begin1", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish1_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "1",
                                               "--candidate", "c1", "--outcome", "FAILED")[1]))
        actions.append(("begin2", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish2_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "2",
                                               "--candidate", "c2", "--outcome", "FAILED")[1]))
        actions.append(("begin3", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish3_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "3",
                                               "--candidate", "c3", "--outcome", "FAILED")[1]))
        rc4, err4 = cli("round", "begin", *base, "--binding", "b1", expect=(2,))
        actions.append(("begin4_refused", err4))
        # strategy cap
        actions.append(("strategy1", cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s1")[1]))
        actions.append(("strategy2", cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s2")[1]))
        _, err_s3 = cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s3", expect=(2,))
        actions.append(("strategy3_refused", err_s3))
        # effect unknown -> reconcile -> retry once
        ef = ["--state", str(state)]
        actions.append(("effect_begin", cli("effect", "begin", *ef, "--mission", "demo-m1", "--effect-id", "e1", "--attempt-id", "a1")[1]))
        actions.append(("effect_unknown", cli("effect", "unknown", *ef, "--effect-id", "e1", "--attempt-id", "a1", "--reason", "crash")[1]))
        _, err_block = cli("effect", "begin", *ef, "--mission", "demo-m1", "--effect-id", "e1", "--attempt-id", "a2", expect=(2,))
        actions.append(("effect_blocked_unknown", err_block))
        actions.append(("effect_reconcile_applied", cli("effect", "reconcile", *ef, "--effect-id", "e1", "--outcome", "APPLIED", "--evidence", "receiver readback row=1")[1]))
        actions.append(("effect_reused", cli("effect", "begin", *ef, "--mission", "demo-m1", "--effect-id", "e1", "--attempt-id", "a3")[1]))
        actions.append(("final_status", cli("round", "status", *base)[1]))
    dump("round-effect-demo.json", {"ok": True, "note": "real CLI demo on temp SQLite state", "actions": actions})
    summary["steps"]["round_guard"] = {"ok": True, "round3_state": actions[6][1]["state"],
                                        "fourth_begin_refused": err4["error"]["code"]}
    assert actions[6][1]["state"] == "EXHAUSTED" and err4["error"]["code"] == "TERMINAL_STATE"

    # 4) CKRS 0.6.1 binding (completed real CKRS gate run copied into evidence/external)
    ckrs_run = ROOT / "evidence" / "external" / "ckrs-run-2026-12-19"
    if (ckrs_run / "research-gate.json").is_file():
        goal_sha = sha(plan_dir / "goal-card.json")
        plan_sha = sha(plan_dir / "execplan.json")
        _, bind = cli("bind-ckrs", "--run-dir", ckrs_run, "--mission-id", "AES",
                      "--goal-digest", goal_sha, "--plan-digest", plan_sha,
                      "--out", E2E / "ckrs-binding-receipt.json")
        summary["steps"]["ckrs_binding"] = {"ok": bind["ok"], "gate": bind["child_ckrs_run"]["gate_status"],
                                             "completion_bound": bind["checks"]["completion_receipt_bound"]}
        assert bind["ok"] is True and bind["checks"]["run_binding_verified"] is True
    else:
        summary["steps"]["ckrs_binding"] = {"ok": False, "reason": "external CKRS run copy missing"}

    # 5) CEE synthetic demo (labelled synthetic; not a real study)
    cee_dir = E2E / "cee-synthetic-study"
    if cee_dir.exists():
        shutil.rmtree(cee_dir)
    reg = {
        "name": "synthetic-cee-demo (NOT A REAL STUDY)", "arms": ["N", "P", "C", "J"],
        "threshold_delta": 1.0, "noninferiority_epsilon": 0.5, "alpha": 0.05, "confidence": 0.95,
        "trial_cap": 16, "method": "paired", "seed": 7,
        "decision_rule": "G0->G1->G2; interaction I=QJ-QP-QC+QN; PASS only if CI_low>0 and J>N,P,C",
        "stopping_rule": "stop on G0 violation, budget cap or trial_cap",
        "benchmark": "synthetic 4-pair demo", "dataset_digest": "0" * 64,
    }
    # Write registration/trials via files to exercise CLI paths
    reg_file = E2E / "cee-preregister.json"
    dump("cee-preregister.json", reg)
    _, pre = cli("cee", "preregister", "--study", cee_dir, "--record-file", reg_file)
    hold_file = E2E / "cee-holdout.synthetic.txt"
    hold_file.write_text("synthetic holdout marker\n", encoding="utf-8")
    cli("cee", "seal-holdout", "--study", cee_dir, "--path", hold_file)
    # NOTE: open-holdout is intentionally NOT called before final read; demo seals only.
    qualities = {("N", 0): 80.0, ("P", 0): 81.0, ("C", 0): 81.0, ("J", 0): 84.0}
    costs = {"N": 100.0, "P": 105.0, "C": 105.0, "J": 90.0}
    trials = []
    for pair in range(4):
        for arm in ("N", "P", "C", "J"):
            trials.append({"pair_id": f"pair-{pair}", "arm": arm,
                           "metrics": {"quality": qualities[(arm, 0)] - pair * 0.0,
                                       "critical_errors": 0, "fake_pass": 0, "evidence_valid": True,
                                       "cost": costs[arm]}})
    for i, t in enumerate(trials):
        tf = E2E / "cee-trial.tmp.json"
        tf.write_text(json.dumps(t), encoding="utf-8")
        cli("cee", "record-trial", "--study", cee_dir, "--record-file", tf)
    tf.unlink(missing_ok=True)
    _, ev = cli("cee", "evaluate", "--study", cee_dir)
    dump("cee-synthetic-demo.json", {"synthetic": True,
          "note": "Deterministic synthetic demo data only; NOT evidence of AES effectiveness or 1+1>2.",
          "registration_digest": pre["study"]["digest"], "evaluation": ev})
    summary["steps"]["cee_demo"] = {"synthetic": True, "verdict": ev.get("verdict"),
                                     "g0": ev.get("g0"), "g1": ev.get("g1"), "g2": ev.get("g2")}

    # 6) AMBP bundle verification
    sys.path.insert(0, str(ROOT / "src"))
    from aes.paases_bridge import verify_bundle
    b = verify_bundle(ROOT / "AMBP" / "bundle")
    dump("ambp-bundle-verify.json", b)
    summary["steps"]["ambp_bundle"] = {"ok": b["ok"], "bundle_digest": b["bundle_digest"],
                                       "files_verified": b["files_verified"]}
    assert b["ok"] is True

    summary["limitations"] = [
        "Host probe uses caller-supplied tool list; not host attestation.",
        "CKRS binding is structural TEST_ENV_ONLY (host_authenticity_verified=false).",
        "CEE demo uses synthetic values only; no effectiveness or 1+1>2 claim.",
    ]
    dump("e2e-summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
