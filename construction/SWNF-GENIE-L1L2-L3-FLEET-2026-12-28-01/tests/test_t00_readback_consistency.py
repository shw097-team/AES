#!/usr/bin/env python3
"""Negative/positive consistency checks for T00 READBACK supersession (finding F-01)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READBACK = ROOT / "evidence" / "T00" / "READBACK.json"
SUPERSESSION = ROOT / "evidence" / "T00" / "READBACK-SUPERSESSION-R1.json"

STALE_STATUSES = {
    "UNSEALED_FIRST_SHOW_GAP",
    "CURRENT_HANDOFF_NOT_COVERED_BY_SEAL",
}


def uncovered_stale_disagreements(readback: dict, supersession: dict) -> list[str]:
    """Return stale disagreement IDs that are not explicitly superseded."""
    stale = [
        d.get("id")
        for d in (readback.get("claim_receipt_disagreements") or [])
        if isinstance(d, dict) and d.get("status") in STALE_STATUSES
    ]
    superseded = {
        s.get("id")
        for s in (supersession.get("stale_disagreement_supersession") or [])
        if isinstance(s, dict) and s.get("superseded") is True and s.get("superseded_by")
    }
    return sorted(x for x in stale if x not in superseded)


class T00ReadbackConsistencyTests(unittest.TestCase):
    def test_real_readback_has_supersession_for_every_stale_disagreement(self) -> None:
        readback = json.loads(READBACK.read_text(encoding="utf-8"))
        supersession = json.loads(SUPERSESSION.read_text(encoding="utf-8"))
        self.assertTrue((readback.get("first_show_seal_coverage") or {}).get("first_show_in_manifest"))
        self.assertEqual(uncovered_stale_disagreements(readback, supersession), [])
        self.assertTrue(any(s.get("segment_seq") == 1 and s.get("checks_passed") == 21 for s in supersession["segments"]))
        self.assertTrue(any(s.get("segment_seq") == 2 and s.get("checks_passed") == 24 for s in supersession["segments"]))

    def test_negative_uncovered_stale_disagreement_is_rejected(self) -> None:
        readback = {
            "claim_receipt_disagreements": [
                {"id": "D-T00-99", "status": "UNSEALED_FIRST_SHOW_GAP"}
            ]
        }
        supersession = {"stale_disagreement_supersession": []}
        self.assertEqual(uncovered_stale_disagreements(readback, supersession), ["D-T00-99"])

    def test_negative_missing_superseded_by_field_is_rejected(self) -> None:
        readback = {
            "claim_receipt_disagreements": [
                {"id": "D-T00-03", "status": "UNSEALED_FIRST_SHOW_GAP"}
            ]
        }
        supersession = {
            "stale_disagreement_supersession": [
                {"id": "D-T00-03", "superseded": True}
            ]
        }
        self.assertEqual(uncovered_stale_disagreements(readback, supersession), ["D-T00-03"])


if __name__ == "__main__":
    unittest.main()
