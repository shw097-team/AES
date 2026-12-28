#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
import common as C  # noqa: E402
import checker_common as CC  # noqa: E402


def good_decision(ticket="WO-AES-L3-CHECK-001", seat="seat2-claude-code"):
    exp = CC.expected_binding(ticket, seat)
    return {
        "schema": "L3_CHECKER_DECISION_V1",
        "ticket_id": ticket,
        "seat_id": seat,
        "model": "deepseek-v4.1-flash",
        "model_mismatch": False,
        "standard_version": exp["standard_version"],
        "standard_sha256": exp["standard_sha256"],
        "subject_sha256": exp["subject_sha256"],
        "prior_classification_present": True,
        "prior_classification_content_used": False,
        "same_model_bounded": True,
        "read_only": True,
        "claims": [
            {"claim_id": "C1", "verdict": "SUPPORTED", "reason": "ok", "evidence_refs": ["C1_TRIAL-EXCERPT.json"]},
            {"claim_id": "C2", "verdict": "REFUTED", "reason": "not present", "evidence_refs": ["MANIFEST.sha256"]},
            {"claim_id": "C3", "verdict": "SUPPORTED", "reason": "ok", "evidence_refs": ["C3_AES-PINS-EXCERPT.json"]},
        ],
        "overall_verdict": "FINDINGS_PRESENT",
        "notes": [],
    }


class CheckerCommonTests(unittest.TestCase):
    def test_good_decision_validates(self):
        ok, errors, _ = CC.validate_decision(good_decision(), ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertTrue(ok, errors)

    def test_subject_fingerprint_mismatch_rejected(self):
        d = good_decision()
        d["subject_sha256"] = "0" * 64
        ok, errors, _ = CC.validate_decision(d, ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertFalse(ok)
        self.assertIn("subject_sha256_mismatch", errors)

    def test_standard_fingerprint_mismatch_rejected(self):
        d = good_decision()
        d["standard_sha256"] = "1" * 64
        ok, errors, _ = CC.validate_decision(d, ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertFalse(ok)
        self.assertIn("standard_sha256_mismatch", errors)

    def test_prior_classification_content_use_rejected(self):
        d = good_decision()
        d["prior_classification_content_used"] = True
        ok, errors, _ = CC.validate_decision(d, ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertFalse(ok)
        self.assertIn("prior_classification_content_used_must_be_false", errors)

    def test_model_mismatch_or_extra_key_rejected(self):
        d = good_decision()
        d["model_mismatch"] = True
        d["extra"] = 1
        ok, errors, _ = CC.validate_decision(d, ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertFalse(ok)
        self.assertIn("model_mismatch_must_be_false", errors)
        self.assertIn("extra_keys:extra", errors)

    def test_overall_verdict_consistency(self):
        d = good_decision()
        d["overall_verdict"] = "SUPPORTED"
        ok, errors, _ = CC.validate_decision(d, ticket_id="WO-AES-L3-CHECK-001", seat_id="seat2-claude-code")
        self.assertFalse(ok)
        self.assertTrue(any(e.startswith("overall_verdict_consistency") for e in errors))

    def test_parse_claude_outer_and_fenced_result(self):
        d = good_decision()
        outer = {
            "type": "result", "subtype": "success", "is_error": False,
            "result": "```json\n" + json.dumps(d) + "\n```",
            "modelUsage": {"deepseek-v4.1-flash": {"inputTokens": 1}},
        }
        parsed = CC.parse_claude_cli_output(json.dumps(outer))
        self.assertTrue(parsed["outer_ok"])
        self.assertEqual(parsed["decision"]["schema"], "L3_CHECKER_DECISION_V1")
        gate, errs = CC.claude_model_gate(parsed)
        self.assertTrue(gate, errs)
        ok, errs2 = CC.parse_ok(parsed)
        self.assertTrue(ok, errs2)

    def test_model_gate_rejects_fallback_model(self):
        d = good_decision()
        outer = {
            "type": "result", "subtype": "success", "is_error": False,
            "result": json.dumps(d),
            "modelUsage": {"deepseek-v4.1-flash": {}, "other-model": {}},
        }
        parsed = CC.parse_claude_cli_output(json.dumps(outer))
        gate, errs = CC.claude_model_gate(parsed)
        self.assertFalse(gate)
        self.assertTrue(any("model_usage_keys" in e for e in errs))

    def test_parse_opencode_events_and_model_log(self):
        d = good_decision(seat="seat3-opencode")
        events = [
            {"type": "step_start", "part": {}},
            {"type": "text", "part": {"text": json.dumps(d)}},
            {"type": "step_finish", "part": {"tokens": {"total": 5, "input": 3, "output": 2}, "cost": 0.01}},
        ]
        text = "\n".join(json.dumps(e) for e in events) + "\n"
        parsed = CC.parse_opencode_json_output(text)
        self.assertTrue(parsed["events_ok"])
        self.assertIsInstance(parsed["decision"], dict)
        self.assertEqual(parsed["decision"]["schema"], "L3_CHECKER_DECISION_V1")
        ok, errs, _ = CC.validate_decision(parsed["decision"], ticket_id="WO-AES-L3-CHECK-001", seat_id="seat3-opencode")
        self.assertTrue(ok, errs)
        self.assertEqual(parsed["tokens"]["total"], 5)
        log = CC.parse_model_from_opencode_logs(
            "INFO llm.provider=opencode-go llm.model=deepseek-v4.1-flash\n"
        )
        self.assertTrue(log["ok"])
        self.assertEqual(log["models"], ["deepseek-v4.1-flash"])
        bad = CC.parse_model_from_opencode_logs(
            "INFO llm.provider=opencode-go llm.model=other-model\n"
        )
        self.assertFalse(bad["ok"])


if __name__ == "__main__":
    unittest.main()
