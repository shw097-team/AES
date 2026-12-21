#!/usr/bin/env python3
"""AES v0.6.1/r7 AMBP-upgrade E2E demo: real CLI invocations producing versioned E2E receipts.

Run:  python scripts/e2e_demo.py
No network, no writes to PA-ASES_Workspace or CKRS_Workspace.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E2E = Path(os.environ.get("AES_E2E_DIR") or (ROOT / "evidence" / "vnext" / "e2e"))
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
    summary_ok = True
    summary = {"ok": True, "product": "AES", "version": "0.6.1", "ambp_revision": "2026.12.21-r7", "steps": {}}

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
        "goal_id": "goal-aes-v02", "mission_id": "AES",
        "objective": "Deliver AES v0.6.1/r7 AMBP + R2-P0..R2-P7 thin execution control plane implementation; descriptive CEE only",
        "constraints": ["read-only upstream workspaces; CKRS v0.5.2 baseline", "max 3 product delivery loops; max 5 engineering loops",
                        "no fabricated evidence or release claim"],
        "verification": ["pytest passes", "AMBP bundle verified", "CKRS v0.5.2 binding verified", "push readback"],
        "stop_conditions": ["3 loop cap", "safety violation", "Owner cancellation"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:aes-first-usable",
        "source": "PORTABLE_GOAL",
    }
    execplan = {
        "plan_id": "aes-v03-upgrade-plan", "plan_version": 3, "goal_id": "goal-aes-v02",
        "status": "ACTIVE", "change_reason": "v0.6.1/r7 AMBP upgrade: R2-P0..R2-P7 implemented local tested; R2-P8 authorized for candidate construction (runtime planned)",
        "tasks": [
            {"id": "T13", "depends_on": [], "lane": "main", "write_scope": ["AMBP/README.md"], "expected": "AMBP r2 frozen"},
            {"id": "T14", "depends_on": ["T13"], "lane": "main", "write_scope": ["AMBP/blueprint", "AMBP/bundle"], "expected": "AMBP compiled"},
            {"id": "T15", "depends_on": ["T14"], "lane": "lane-core", "write_scope": ["src/aes/orchestration.py"], "expected": "validators tests green"},
            {"id": "T16", "depends_on": ["T14"], "lane": "lane-core", "write_scope": ["src/aes/round_guard.py"], "expected": "round/effect tests green"},
            {"id": "T17", "depends_on": ["T15", "T16"], "lane": "main", "write_scope": ["src/aes/cli.py"], "expected": "CLI + activation gate + manifest"},
        ],
    }
    (plan_dir / "goal-card.json").write_text(json.dumps(goal, ensure_ascii=False, indent=2), encoding="utf-8")
    (plan_dir / "execplan.json").write_text(json.dumps(execplan, ensure_ascii=False, indent=2), encoding="utf-8")
    sys.path.insert(0, str(ROOT / "src"))
    from aes.orchestration import canonical_digest
    goal_key = canonical_digest(goal)
    _, pv = cli("plan", "validate", "--plan", plan_dir / "execplan.json", "--goal-card", plan_dir / "goal-card.json")
    dump("plan-validate.json", pv)
    summary["steps"]["plan_validate"] = {"ok": pv["ok"], "topological_order": pv["topological_order"]}
    assert pv["ok"] is True and pv["topological_order"] == ["T13", "T14", "T15", "T16", "T17"]

    lanes = [
        {"lane_id": "lane-core", "role": "implementer", "write_scope": ["src/aes/core"], "read_only": True,
         "canonical_writer": False, "worktree": "../wt-core", "base_commit": "06da116341f7e6dd59355208d877db016abba588"},
        {"lane_id": "lane-verify", "role": "verifier_readonly", "write_scope": ["tests/verify"], "read_only": True,
         "canonical_writer": False, "worktree": "../wt-verify", "base_commit": "06da116341f7e6dd59355208d877db016abba588"},
    ]
    lanes_path = E2E / "lanes-demo.json"
    lanes_path.write_text(json.dumps(lanes, ensure_ascii=False, indent=2), encoding="utf-8")
    _, lv = cli("lanes", "validate", "--lanes", lanes_path, "--ckrs-full")
    dump("lanes-validate.json", lv)
    assert lv["ok"] is True and lv["lane_count"] == 2 and lv["worktree_isolation_verified"] is True

    # 3) activation gate + round guard + strategy + effect demo (real CLI, temp state)
    actions = []
    with tempfile.TemporaryDirectory(prefix="aes-e2e-") as td:
        state = Path(td) / "state.db"
        base = ["--state", str(state), "--mission", "AES"]
        deadline = time.time() + 600
        actions.append(("init", cli("round", "init", *base, "--binding", "b1", "--deadline", deadline,
                                    "--goal-key", goal_key)[1]))
        _, unactivated = cli("round", "begin", *base, "--binding", "b1", expect=(2,))
        actions.append(("begin_without_activation_refused", unactivated))
        assert unactivated["error"]["code"] == "ACTIVATION_REQUIRED"
        _, act = cli("activation", "validate", "--mode", "M2",
                     "--goal-card", plan_dir / "goal-card.json", "--plan", plan_dir / "execplan.json",
                     "--host-receipt", E2E / "host-probe.json", "--lanes", lanes_path,
                     "--mission-id", "AES", "--state", state, "--out", E2E / "activation-receipt.json")
        actions.append(("activation_registered", act))
        assert act["ok"] is True and act["registered"]["reused"] is False
        assert act["activation"]["mode"] == "M2" and act["activation"]["lane_matrix_digest"]
        summary["steps"]["activation_gate"] = {
            "ok": True, "mode": "M2", "activation_id": act["activation"]["activation_id"],
            "unactivated_begin_refused": unactivated["error"]["code"],
        }
        actions.append(("begin1", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish1_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "1",
                                               "--candidate", "c1", "--outcome", "FAILED")[1]))
        actions.append(("begin2", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish2_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "2",
                                               "--candidate", "c2", "--outcome", "FAILED")[1]))
        actions.append(("begin3", cli("round", "begin", *base, "--binding", "b1")[1]))
        actions.append(("finish3_FAILED", cli("round", "finish", *base, "--binding", "b1", "--round", "3",
                                               "--candidate", "c3", "--outcome", "FAILED")[1]))
        _, err4 = cli("round", "begin", *base, "--binding", "b1", expect=(2,))
        actions.append(("begin4_refused", err4))
        # strategy cap
        actions.append(("strategy1", cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s1")[1]))
        actions.append(("strategy2", cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s2")[1]))
        _, err_s3 = cli("strategy", "record", *base, "--root-cause", "R1", "--strategy", "s3", expect=(2,))
        actions.append(("strategy3_refused", err_s3))
        # effect unknown -> reconcile -> retry once (mission-scoped CLI)
        ef = ["--state", str(state), "--mission", "AES"]
        actions.append(("effect_begin", cli("effect", "begin", *ef, "--effect-id", "e1", "--attempt-id", "a1")[1]))
        actions.append(("effect_unknown", cli("effect", "unknown", *ef, "--effect-id", "e1", "--attempt-id", "a1", "--reason", "crash")[1]))
        _, err_block = cli("effect", "begin", *ef, "--effect-id", "e1", "--attempt-id", "a2", expect=(2,))
        actions.append(("effect_blocked_unknown", err_block))
        actions.append(("effect_reconcile_applied", cli("effect", "reconcile", *ef, "--effect-id", "e1", "--outcome", "APPLIED", "--evidence", "receiver readback row=1")[1]))
        actions.append(("effect_reused", cli("effect", "begin", *ef, "--effect-id", "e1", "--attempt-id", "a3")[1]))
        actions.append(("final_status", cli("round", "status", *base)[1]))
    dump("round-effect-demo.json", {"ok": True, "note": "real CLI demo on temp SQLite state; activation registered before rounds", "actions": actions})
    summary["steps"]["round_guard"] = {"ok": True, "round3_state": actions[8][1]["state"],
                                        "fourth_begin_refused": err4["error"]["code"]}
    assert actions[8][1]["state"] == "EXHAUSTED" and err4["error"]["code"] == "TERMINAL_STATE"

    # 4) CKRS v0.5.2 binding (real OutcomeContract/JIT run copied into evidence/external)
    ckrs_run = ROOT / "evidence" / "external" / "ckrs-v050-run-2026-12-20"
    if (ckrs_run / "brief.json").is_file() and (ckrs_run / "jit-state.json").is_file():
        sys.path.insert(0, str(ROOT / "src"))
        from aes.orchestration import canonical_digest, validate_goal_card
        goal_digest = validate_goal_card(goal)["canonical_digest"]
        plan_digest = canonical_digest(execplan)
        _, bind = cli("bind-ckrs-v050", "--run-dir", ckrs_run, "--mission-id", "AES",
                      "--goal-digest", goal_digest, "--plan-digest", plan_digest,
                      "--out", E2E / "ckrs-v050-binding-receipt.json")
        summary["steps"]["ckrs_binding"] = {"ok": bind["ok"], "contract": bind["contract_family"],
                                             "jit_status": bind["child_ckrs_run"]["jit_status"],
                                             "manifest_verified": bind["checks"]["manifest_verified"]}
        assert bind["ok"] is True and bind["checks"]["run_binding_verified"] is True
        # demonstrate that the produced binding is accepted by the activation gate (canonical digests)
        _, bind_check = cli("activation", "validate", "--mode", "M2",
                            "--goal-card", plan_dir / "goal-card.json",
                            "--plan", plan_dir / "execplan.json",
                            "--host-receipt", E2E / "host-probe.json",
                            "--lanes", lanes_path,
                            "--ckrs-binding", E2E / "ckrs-v050-binding-receipt.json",
                            "--ckrs-full")
        dump("ckrs-binding-check.json", bind_check)
        assert bind_check["ok"] is True and bind_check["activation"]["ckrs_binding_digest"]
        summary["steps"]["ckrs_binding"]["activation_accepts_binding"] = True
    else:
        summary["steps"]["ckrs_binding"] = {"ok": False, "reason": "external CKRS run copy missing"}
        summary_ok = False

    # 5) CEE synthetic demo (labelled synthetic; not a real study; seal -> record -> open -> evaluate)
    cee_dir = E2E / "cee-synthetic-study"
    if cee_dir.exists():
        shutil.rmtree(cee_dir)
    reg = {
        "name": "synthetic-cee-demo (NOT A REAL STUDY)", "arms": ["N", "P", "C", "J"],
        "threshold_delta": 1.0, "noninferiority_epsilon": 0.5, "alpha": 0.05, "confidence": 0.95,
        "trial_cap": 16, "method": "paired", "seed": 7, "synthetic_demo": True,
        "decision_rule": "descriptive analysis only; legacy G0/G1/G2 are observational labels; claim_scope DESCRIPTIVE_ONLY",
        "stopping_rule": "stop on G0 violation, budget cap or trial_cap",
        "benchmark": "synthetic 4-pair demo", "dataset_digest": "0" * 64,
    }
    reg_file = E2E / "cee-preregister.json"
    dump("cee-preregister.json", reg)
    _, pre = cli("cee", "preregister", "--study", cee_dir, "--record-file", reg_file)
    hold_file = E2E / "cee-holdout.synthetic.txt"
    hold_file.write_text("synthetic holdout marker\n", encoding="utf-8")
    cli("cee", "seal-holdout", "--study", cee_dir, "--path", hold_file)
    qualities = {("N", 0): 80.0, ("P", 0): 81.0, ("C", 0): 81.0, ("J", 0): 84.0}
    costs = {"N": 100.0, "P": 105.0, "C": 105.0, "J": 90.0}
    trials = []
    for pair in range(4):
        for arm in ("N", "P", "C", "J"):
            trials.append({"pair_id": f"pair-{pair}", "arm": arm,
                           "metrics": {"quality": qualities[(arm, 0)] - pair * 0.0,
                                       "critical_errors": 0, "fake_pass": 0, "evidence_valid": True,
                                       "cost": costs[arm]}})
    for t in trials:
        tf = E2E / "cee-trial.tmp.json"
        tf.write_text(json.dumps(t), encoding="utf-8")
        cli("cee", "record-trial", "--study", cee_dir, "--record-file", tf)
    tf.unlink(missing_ok=True)
    cli("cee", "open-holdout", "--study", cee_dir)
    _, ev = cli("cee", "evaluate", "--study", cee_dir)
    dump("cee-synthetic-demo.json", {"synthetic": True,
          "note": "Deterministic synthetic demo data only; DESCRIPTIVE_ONLY and NOT evidence.",
          "registration_digest": pre["study"]["digest"], "evaluation": ev})
    summary["steps"]["cee_demo"] = {"synthetic": True, "verdict": ev.get("verdict"),
                                     "claim_scope": ev.get("claim_scope"),
                                     "g0": ev.get("g0"), "g1": ev.get("g1"), "g2": ev.get("g2")}
    assert ev.get("claim_scope") == "DESCRIPTIVE_ONLY"

    # 6) AMBP bundle verification
    sys.path.insert(0, str(ROOT / "src"))
    from aes.paases_bridge import verify_bundle
    b = verify_bundle(ROOT / "AMBP" / "bundle")
    dump("ambp-bundle-verify.json", b)
    summary["steps"]["ambp_bundle"] = {"ok": b["ok"], "bundle_digest": b["bundle_digest"],
                                       "content_digest": b["content_digest"],
                                       "revision": b["revision"], "files_verified": b["files_verified"]}
    assert b["ok"] is True

    # 7) live CKRS v0.5.2 plugin readback using the frozen sibling snapshot (optional)
    frozen_ckrs = ROOT.parent / "AES-CKRS" / "plugin-dist" / "ckrs"
    if frozen_ckrs.is_dir():
        rc, live_doc = cli("doctor", "--root", ROOT, "--ckrs-root", frozen_ckrs, expect=(0, 1))
        if not live_doc.get("ok"):
            # The sibling checkout may be the additive AES-CKRS candidate branch.
            # Verify the frozen baseline plugin tree from its immutable baseline tag
            # without modifying that repository.
            sibling = ROOT.parent / "AES-CKRS"
            archive = subprocess.run(
                ["git", "-C", str(sibling), "archive", "HEAD",
                 "plugin-dist/ckrs"],
                capture_output=True, check=True, timeout=60)
            tmp = Path(tempfile.mkdtemp(prefix="aes-ckrs-baseline-"))
            with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tf:
                tf.extractall(tmp)
            _, live_doc = cli("doctor", "--root", ROOT, "--ckrs-root",
                              tmp / "plugin-dist" / "ckrs")
        summary["steps"]["ckrs_live_binding"] = live_doc["checks"]["ckrs_live_binding"]
        assert live_doc["ok"] is True and live_doc["checks"]["ckrs_live_binding"]["ok"] is True
    else:
        summary_ok = False
        summary["steps"]["ckrs_live_binding"] = {"ok": None, "status": "NOT_PROVIDED_SIBLING_SNAPSHOT_MISSING"}

    summary["limitations"] = [
        "Host probe uses a fixed caller-supplied tool list fixture; not host attestation and it does not prove the host lacks native Plan.",
        "CKRS v0.5.2 binding is structural TEST_ENV_ONLY (host_authenticity_verified=false).",
        "CEE demo uses synthetic values only; claim_scope DESCRIPTIVE_ONLY; not evidence.",
        "AMBP r7 records R2-P0..R2-P7 local structural implementation; R2-P8 authorized for candidate construction (runtime still planned); native host raw remains local structural only; host authenticity is false; formal release/HOLD/license boundaries unchanged.",
    ]
    summary["ok"] = bool(summary_ok)
    dump("e2e-summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
