#!/usr/bin/env python3
"""Actual v1 Mission Gate E2E using the r14 full-scope ledger/binding/FSAR."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES").resolve()
sys.path.insert(0, str(ROOT / "src"))

from aes import control_ledger as ledger, full_scope, orchestrator  # noqa: E402
from aes.control_ledger import canonical_digest, utcnow  # noqa: E402


def _read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main() -> int:
    os.chdir(ROOT)
    fs = ROOT / "evidence/r14/full-scope"
    scope = _read(ROOT / "AMBP/full_scope/scope.json")
    oracle = _read(ROOT / "AMBP/full_scope/oracle-lock.json")
    led = _read(fs / "ledger.json")
    binding = _read(fs / "binding.json")
    review = _read(fs / "fsar-review.json")
    ev = full_scope.evaluate_execution(scope, oracle, led, review, binding,
                                       root=ROOT, require_review=True)
    if not ev.get("ok"):
        print(json.dumps({"ok": False, "stage": "full_scope_eval",
                          "errors": ev.get("errors")}, ensure_ascii=False, indent=2))
        return 1
    raw_src = fs / "fsar-review-raw.md"
    with tempfile.TemporaryDirectory() as td:
        state = Path(td) / "state.db"
        bundle_path = fs / "e2e-full-scope-bundle.json"
        try:
            bundle = {"contract": scope, "oracle": oracle, "ledger": led,
                      "review": review, "binding": binding}
            bundle_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
            full_scope.register_evidence(
                state, bundle, runner_path=ROOT / "scripts/full_scope_gate.py", root=ROOT)
            rs = hashlib.sha256(raw_src.read_bytes()).hexdigest()
            rr = {
                "schema_version": 1, "kind": "REVIEWER_RECEIPT",
                "receipt_id": "rev-e2e-r14",
                "reviewer_context_id": review["reviewer_context_id"],
                "maker_context_id": binding["maker_context_id"],
                "fresh_context": True, "read_only": True, "no_repair": True,
                "candidate_digest": binding["subject_digest"],
                "plan_digest": binding["plan_digest"],
                "oracle_digest": binding["oracle_digest"],
                "verdict": "ACCEPT",
                "raw_ref": raw_src.relative_to(ROOT).as_posix(),
                "raw_digest": rs,
            }
            rr["digest"] = canonical_digest(rr)
            cases = [c for o in scope["outcomes"]
                     if o["necessity"] == "REQUIRED" for c in o["cases"]]
            goal = "d" * 64
            activation_id, plan_id = "act-e2e-v1-r14", "plan-e2e-v1-r14"
            with ledger.tx(state) as con:
                con.execute(
                    "INSERT INTO plan_revisions(plan_id,revision,mission_id,base_digest,goal_id,"
                    "status,digest,plan_json,actor,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (plan_id, 13, "AES", "0" * 64, "goal-e2e-v1", "ACTIVE",
                     binding["plan_digest"], "{}", "main", utcnow()))
                con.execute(
                    "INSERT INTO activations(mission_id,activation_id,receipt_digest,mode,"
                    "goal_digest,plan_digest,lane_matrix_digest,created_at,digest,receipt_json,"
                    "plan_id,plan_revision,state) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    ("AES", activation_id, "0" * 64, "M2", goal, binding["plan_digest"],
                     "0" * 64, utcnow(), "0" * 64, "{}", plan_id, 13, "ACTIVE"))
                ledger.bump_revision(con)
            acc = {
                "schema_version": 1, "kind": "ACCEPTANCE_RECEIPT", "mission_id": "AES",
                "activation_id": activation_id, "plan_id": plan_id, "plan_revision": 13,
                "plan_digest": binding["plan_digest"], "goal_digest": goal,
                "subject_digest": binding["subject_digest"],
                "exact_cases": sorted(cases), "oracle_digest": binding["oracle_digest"],
                "test_raw_ref": raw_src.relative_to(ROOT).as_posix(),
                "fresh_review_ref": raw_src.relative_to(ROOT).as_posix(),
                "test_raw_sha256": rs,
                "round_no": 1, "verdict": "ACCEPTED",
                "maker_context_id": binding["maker_context_id"],
                "reviewer_receipt": rr, "acceptance_scope": "MISSION",
                "full_scope_ref": bundle_path.relative_to(ROOT).as_posix(),
                "expected_state_revision": 1,
            }
            acc["digest"] = canonical_digest(acc)
            out1 = orchestrator.verify_accept(state, acc)
            con_rev = sqlite3.connect(state)
            new_rev = int(con_rev.execute(
                "SELECT value FROM ledger_meta WHERE key='state_revision'").fetchone()[0])
            con_rev.close()
            acc2 = dict(acc)
            acc2["expected_state_revision"] = new_rev
            acc2.pop("digest")
            acc2["digest"] = canonical_digest(acc2)
            out2 = orchestrator.verify_accept(state, acc2)
        finally:
            bundle_path.unlink(missing_ok=True)
        con = sqlite3.connect(state)
        mission_state = con.execute(
            "SELECT state FROM mission_states WHERE mission_id='AES'").fetchone()[0]
        con.close()
        result = {
            "schema_version": 1, "kind": "AES_MISSION_ACCEPTANCE_E2E",
            "ok": bool(out1.get("accepted") and out1.get("terminal")
                       and mission_state == "ACCEPTED" and out2.get("reused")),
            "first_terminal": out1.get("terminal"), "mission_state": mission_state,
            "binding_id": out1.get("binding", {}).get("binding_id"),
            "plan_revision": 13, "idempotent_reuse": out2.get("reused"),
            "full_scope_result": ev.get("status"), "required_cases": len(cases),
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    (fs / "mission-acceptance-e2e.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
