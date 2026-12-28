#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import l1l2  # noqa: E402


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def base_label(**over):
    d = {
        "schema": "SWNF_L2_DISPATCH_LABEL_V1",
        "ticket_id": "WO-TEST-001",
        "ticket_kind": "AES",
        "single_clear_ticket": True,
        "who": {"executor_seat": "codex-main", "reviewer_seat": "seat2-claude-code"},
        "track": "fleet-l1l2-l3",
        "ticket": {"summary": "unit test work order", "work_order_path": "x.json"},
        "decision_return": {
            "authority": "AES_LEDGER_PLUS_SEAT2",
            "ledger_ref": "shared#segment=test",
            "checker_seat": "seat2-claude-code",
        },
        "l2_authority": "DISPATCH_ONLY",
        "l2_judges_completion": False,
    }
    d.update(over)
    return d


def base_wo(**over):
    d = {
        "schema": "SWNF_WORK_ORDER_V1",
        "work_order_id": "WO-TEST-001",
        "ticket_kind": "AES",
        "title": "unit test",
        "owner_authority_ref": "test",
        "scope": "test",
        "acceptance": ["x"],
        "subject_ref": "subject",
        "status": "READY",
    }
    d.update(over)
    return d


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


class LabelRoutingTests(unittest.TestCase):
    def test_aes_default_on_even_single_clear(self):
        ok, errors, route = l1l2.validate_label(base_label(single_clear_ticket=True))
        self.assertTrue(ok, errors)
        self.assertEqual(route, "L2_GM_DISPATCH")

    def test_aes_direct_bypass_rejected(self):
        label = base_label(route="DIRECT_L3_NON_AES")
        ok, errors, route = l1l2.validate_label(label)
        self.assertFalse(ok)
        self.assertEqual(route, "L2_GM_DISPATCH")
        self.assertTrue(any("cannot bypass L2" in e for e in errors))

    def test_non_aes_single_clear_direct(self):
        label = base_label(ticket_kind="NON_AES", single_clear_ticket=True)
        ok, errors, route = l1l2.validate_label(label)
        self.assertTrue(ok, errors)
        self.assertEqual(route, "DIRECT_L3_NON_AES")

    def test_non_aes_not_single_clear_goes_l2(self):
        label = base_label(ticket_kind="NON_AES", single_clear_ticket=False)
        ok, errors, route = l1l2.validate_label(label)
        self.assertTrue(ok, errors)
        self.assertEqual(route, "L2_GM_DISPATCH")

    def test_l2_cannot_judge_completion(self):
        label = base_label(l2_judges_completion=True)
        ok, errors, _ = l1l2.validate_label(label)
        self.assertFalse(ok)
        self.assertTrue(any("l2_judges_completion" in e for e in errors))

    def test_new_owner_gate_forbidden(self):
        label = base_label(new_owner_acceptance_gate=True)
        ok, errors, _ = l1l2.validate_label(label)
        self.assertFalse(ok)
        self.assertTrue(any("forbidden authority" in e for e in errors))

    def test_decision_authority_must_be_aes_plus_seat2(self):
        label = base_label()
        label["decision_return"]["authority"] = "L2_ONLY"
        ok, errors, _ = l1l2.validate_label(label)
        self.assertFalse(ok)
        self.assertTrue(any("AES_LEDGER_PLUS_SEAT2" in e for e in errors))


class DispatchAndProjectionTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.ledger = self.root / "SHARED-RECEIPT-ACCOUNT.jsonl"
        self.out = self.root / "l1l2"
        self.label = self.root / "label.json"
        self.wo = self.root / "wo.json"
        write_json(self.label, base_label(ticket={"summary": "real test", "work_order_path": str(self.wo)}))
        write_json(self.wo, base_wo())

    def tearDown(self):
        self.td.cleanup()

    def _ns(self, **kw):
        import argparse
        return argparse.Namespace(**kw)

    def _dispatch(self, label=None, wo=None):
        label = label or self.label
        wo = wo or self.wo
        return l1l2.cmd_dispatch(self._ns(label=str(label), work_order=str(wo), ledger=str(self.ledger), out_root=str(self.out)))

    def _project(self, pdir=None):
        return l1l2.cmd_project(self._ns(ledger=str(self.ledger), dir=str(pdir or (self.out / "projection"))))

    def _verify(self, pdir=None):
        return l1l2.cmd_verify_projection(self._ns(ledger=str(self.ledger), dir=str(pdir or (self.out / "projection"))))

    def test_dispatch_writes_record_and_own_segment_only(self):
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self._dispatch()
        self.assertEqual(rc, 0)
        rec = self.out / "dispatches" / "WO-TEST-001.json"
        self.assertTrue(rec.is_file())
        data = json.loads(rec.read_text(encoding="utf-8"))
        self.assertEqual(data["routing_decision"], "L2_GM_DISPATCH")
        self.assertFalse(data["l2_judges_completion"])
        events = l1l2._load_own_segment(self.ledger)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "L2_DISPATCH")
        self.assertEqual(l1l2._verify_own_chain(events), [])

    def test_dispatch_retry_is_idempotent_and_does_not_append_twice(self):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self._dispatch(), 0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(self._dispatch(), 0)
        out = json.loads(buf.getvalue())
        self.assertTrue(out["ok"])
        self.assertTrue(out["idempotent"])
        events = l1l2._load_own_segment(self.ledger)
        self.assertEqual(len(events), 1)

    def test_non_aes_single_clear_does_not_dispatch_or_write(self):
        import contextlib, io
        label = base_label(ticket_kind="NON_AES", single_clear_ticket=True)
        write_json(self.label, label)
        write_json(self.wo, base_wo(ticket_kind="NON_AES"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self._dispatch()
        self.assertEqual(rc, 0)
        self.assertFalse((self.out / "dispatches" / "WO-TEST-001.json").exists())
        self.assertFalse(self.ledger.exists())
        out = json.loads(buf.getvalue())
        self.assertFalse(out["dispatched_by_l2"])
        self.assertEqual(out["routing_decision"], "DIRECT_L3_NON_AES")

    def test_projection_rebuild_after_delete_is_byte_identical_and_truth_kept(self):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self._dispatch()
            self._project()
        pdir = self.out / "projection"
        digest1 = json.loads((pdir / "PROJECTION.digest.json").read_text(encoding="utf-8"))["core_digest"]
        ledger_hash_before = sha256_file(self.ledger)
        shutil.rmtree(pdir)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = self._verify()
        self.assertEqual(rc, 1)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = self._project()
        self.assertEqual(rc, 0)
        digest2 = json.loads((pdir / "PROJECTION.digest.json").read_text(encoding="utf-8"))["core_digest"]
        self.assertEqual(digest1, digest2)
        self.assertEqual(sha256_file(self.ledger), ledger_hash_before)

    def test_projection_tamper_is_detected_and_canonical_wins(self):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self._dispatch()
            self._project()
        pdir = self.out / "projection"
        cur = pdir / "CURRENT.json"
        doc = json.loads(cur.read_text(encoding="utf-8"))
        doc["ledger_event_count"] = 999
        cur.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self._verify(), 1)
            self.assertEqual(self._project(), 0)
            self.assertEqual(self._verify(), 0)
        fixed = json.loads(cur.read_text(encoding="utf-8"))
        self.assertEqual(fixed["ledger_event_count"], 1)
        conflicts = (pdir / "CONFLICTS.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(conflicts), 1)
        c = json.loads(conflicts[0])
        self.assertEqual(c["resolution"], "CANONICAL_LEDGER_WINS")

    def test_projection_jsonl_is_append_only_on_new_events(self):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self._dispatch()
            self._project()
        pdir = self.out / "projection"
        before = (pdir / "PROJECTION.jsonl").read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            l1l2.append_shared_event(self.ledger, "T03_DOGFOOD_RESULT", {"ok": True, "verdict": "recorded", "ticket_id": "WO-TEST-001"}, task_id="T03")
            self.assertEqual(self._verify(), 1)
            self.assertEqual(self._project(), 0)
            self.assertEqual(self._verify(), 0)
        after = (pdir / "PROJECTION.jsonl").read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertEqual(len(after.splitlines()), 2)
        self.assertGreater(len(after), len(before))

    def test_projection_ignores_other_segments(self):
        import contextlib, io
        other = {
            "schema": "SWNF_SHARED_RECEIPT_EVENT_V1",
            "segment_id": "OTHER-TRACK",
            "event_type": "OTHER",
            "payload": {"ok": True},
            "event_digest": "sha256:" + "1" * 64,
        }
        self.ledger.write_text(l1l2.canon(other) + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self._dispatch()
            self._project()
        cur = json.loads((self.out / "projection" / "CURRENT.json").read_text(encoding="utf-8"))
        self.assertEqual(cur["ledger_event_count"], 1)
        self.assertEqual(cur["projection_entry_count"], 1)


if __name__ == "__main__":
    unittest.main()
