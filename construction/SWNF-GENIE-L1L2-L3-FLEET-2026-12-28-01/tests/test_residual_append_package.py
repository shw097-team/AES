#!/usr/bin/env python3
"""Negative/positive tests for the T08 residual append package (no AES writes)."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "fleet" / "l1l2-lite" / "residual-append" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import p1_gate as G  # noqa: E402
import preflight as PF  # noqa: E402
import shared_event as SE  # noqa: E402

PKG = ROOT / "fleet" / "l1l2-lite" / "residual-append"


def clean_fixture() -> dict:
    closure = {
        "kind": "AES_P1_CLOSURE",
        "ok": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "subject_digest": "a" * 64,
        "file_count": 100,
        "closure_digest": "b" * 64,
    }
    freeze = {
        "kind": "AES_PEV3_FREEZE_BEFORE_REVIEW",
        "subject_digest": "a" * 64,
        "file_count": 100,
        "self_check_sha256": "c" * 64,
    }
    recon = {
        "closure_digest": "b" * 64,
        "subject_digest": "a" * 64,
        "file_count": 100,
        "all_five_conditions_fully_met": True,
        "technical_pass": True,
        "ambp_r23_validation": {"gate_a_pass": True},
        "external_review": {"final_verdict": "PASS"},
        "open_holds": [],
        "overall_state": "CLEAN_HANDOFF",
        "owner_acceptance": "ACCEPTED",
    }
    return {"closure": closure, "freeze": freeze, "recon": recon}


class ResidualPacketTests(unittest.TestCase):
    def setUp(self) -> None:
        self.packet = json.loads((PKG / "PACKET.json").read_text(encoding="utf-8"))
        self.pin = (PKG / "PACKET.sha256").read_text(encoding="ascii").strip()

    def test_real_packet_valid_and_pinned(self) -> None:
        res = PF.validate_packet(
            self.packet,
            workspace_root=ROOT,
            pin_sha256=self.pin,
            packet_path=PKG / "PACKET.json",
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual([r["residual_id"] for r in res["records"]], [f"R-FLEET-0{i}" for i in range(1, 7)])

    def test_missing_four_columns_rejected(self) -> None:
        p = copy.deepcopy(self.packet)
        del p["records"][1]["four_columns"]["compensation"]
        res = PF.validate_packet(p, workspace_root=ROOT, pin_sha256=self.pin, packet_path=PKG / "PACKET.json")
        self.assertFalse(res["ok"])
        self.assertIn("record_field_and_ref_validation", res["errors"])

    def test_absolute_or_parent_path_rejected(self) -> None:
        p = copy.deepcopy(self.packet)
        p["records"][1]["evidence_refs"] = ["/etc/passwd"]
        ok, err = PF.safe_workspace_ref_exists(ROOT, p["records"][1]["evidence_refs"][0])
        self.assertFalse(ok)
        # Also verify the validator's full result is negative.
        res = PF.validate_packet(p, workspace_root=ROOT, pin_sha256=self.pin, packet_path=PKG / "PACKET.json")
        self.assertFalse(res["ok"])
        self.assertIn("absolute_path_forbidden", json.dumps(res["record_errors"]))

    def test_r_fleet_01_cannot_be_proposed(self) -> None:
        p = copy.deepcopy(self.packet)
        p["records"][0]["p1_clean_action"] = "PROPOSE"
        res = PF.validate_packet(p, workspace_root=ROOT, pin_sha256=self.pin, packet_path=PKG / "PACKET.json")
        self.assertFalse(res["ok"])
        self.assertIn("r_fleet_01_must_be_s_open_blocker_not_proposed", json.dumps(res["record_errors"]))

    def test_preauth_deadline_and_forbidden_class(self) -> None:
        preauth = {
            "max_days_by_level": {"L": 180, "M": 90, "S": 30},
            "max_impact_quantity_by_level": {"L": 100, "M": 25, "S": 0},
            "forbidden_classes": ["critical", "p0", "blocking", "fail_open", "ledger"],
        }
        res = PF.validate_against_preauth_and_deadlines(
            self.packet["records"], preauth=preauth, now_s="2026-12-29T00:00:00Z",
            subject_digest="d" * 64,
        )
        self.assertTrue(res["ok"], res)
        bad = copy.deepcopy(self.packet["records"])
        bad[1]["deadline_absolute"] = "2027-06-30T00:00:00Z"
        bad[2]["residual_class"] = "critical"
        res2 = PF.validate_against_preauth_and_deadlines(
            bad, preauth=preauth, now_s="2026-12-29T00:00:00Z", subject_digest="d" * 64,
        )
        self.assertFalse(res2["ok"])
        self.assertIn("R-FLEET-02_deadline_exceeds_level_cap", res2["errors"])
        self.assertIn("R-FLEET-03_forbidden_class:critical", res2["errors"])

    def test_plan_actions_is_idempotent(self) -> None:
        records = self.packet["records"]
        first = PF.plan_actions({}, records)
        self.assertEqual(first[0]["action"], "RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED")
        self.assertEqual(sum(1 for x in first if x["action"] == "PROPOSE"), 5)
        state = {f"R-FLEET-0{i}": {"status": "PROPOSED"} for i in (2, 3, 4)}
        second = PF.plan_actions(state, records)
        self.assertEqual(sum(1 for x in second if x["action"] == "PROPOSE"), 2)
        self.assertEqual(sum(1 for x in second if x["action"] == "SKIP_ALREADY_IN_LEDGER"), 3)
        state_all = {f"R-FLEET-0{i}": {"status": "PROPOSED"} for i in range(2, 7)}
        third = PF.plan_actions(state_all, records)
        self.assertEqual(sum(1 for x in third if x["action"] == "PROPOSE"), 0)
        self.assertEqual(sum(1 for x in third if x["action"] == "SKIP_ALREADY_IN_LEDGER"), 5)


class GateTests(unittest.TestCase):
    def _eval(self, mut=None):
        f = clean_fixture()
        if mut:
            mut(f)
        return G.derive_gates(
            closure=f["closure"], freeze=f["freeze"], recon=f["recon"],
            observed_subject="a" * 64, observed_file_count=100,
            closure_sha256="c" * 64, closeout_texts=["CLEAN_HANDOFF complete"],
            git_clean=True,
        )

    def test_clean_fixture_passes_all_gates(self) -> None:
        res = self._eval()
        self.assertTrue(res["clean"], res)

    def test_p1_hold_and_recon_stale_block(self) -> None:
        cases = {
            "subject_mismatch": lambda f: f["closure"].__setitem__("subject_digest", "x" * 64),
            "stale_recon": lambda f: f["recon"].__setitem__("closure_digest", "old"),
            "hold_open": lambda f: f["recon"].__setitem__("open_holds", [{"id": "HOLD"}]),
            "state_hold": lambda f: f["recon"].__setitem__("overall_state", "HOLD_PARTIAL"),
            "review_reject": lambda f: f["recon"]["external_review"].__setitem__("final_verdict", "REJECT"),
            "gate_a_false": lambda f: f["recon"]["ambp_r23_validation"].__setitem__("gate_a_pass", False),
            "freeze_mismatch": lambda f: f["freeze"].__setitem__("self_check_sha256", "z" * 64),
            "all_five_false": lambda f: f["recon"].__setitem__("all_five_conditions_fully_met", False),
        }
        for name, mut in cases.items():
            with self.subTest(name=name):
                res = self._eval(mut)
                self.assertFalse(res["clean"], name)

    def test_closeout_hold_token_and_git_dirty_block(self) -> None:
        f = clean_fixture()
        res = G.derive_gates(
            closure=f["closure"], freeze=f["freeze"], recon=f["recon"],
            observed_subject="a" * 64, observed_file_count=100,
            closure_sha256="c" * 64, closeout_texts=["HOLD_PARTIAL_CONVERGENCE_DELIVERY"],
            git_clean=True,
        )
        self.assertFalse(res["clean"])
        self.assertFalse(res["gates"]["G8_no_open_holds_or_hold_tokens"])
        res2 = G.derive_gates(
            closure=f["closure"], freeze=f["freeze"], recon=f["recon"],
            observed_subject="a" * 64, observed_file_count=100,
            closure_sha256="c" * 64, closeout_texts=["clean"], git_clean=False,
        )
        self.assertFalse(res2["gates"]["G10_aes_worktree_clean"])


class SharedEventTests(unittest.TestCase):
    def test_shared_event_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ledger = Path(td) / "ledger.jsonl"
            key = "test-idem-key"
            a = SE.append_event(ledger, "TEST_EVENT", {"x": 1, "idempotency_key": key}, task_id="T08", idempotency_key=key)
            b = SE.append_event(ledger, "TEST_EVENT", {"x": 2, "idempotency_key": key}, task_id="T08", idempotency_key=key)
            self.assertTrue(a["appended"])
            self.assertFalse(b["appended"])
            v = SE.verify_segment(ledger)
            self.assertTrue(v["ok"])
            self.assertEqual(v["event_count"], 1)


if __name__ == "__main__":
    unittest.main()
