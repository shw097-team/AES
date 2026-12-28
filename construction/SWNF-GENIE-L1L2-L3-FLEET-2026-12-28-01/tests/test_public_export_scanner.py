#!/usr/bin/env python3
"""Negative/positive tests for the public export secret/path scanner."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

TICKET_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TICKET_DIR / "harness"))
import public_export_scan as SCAN  # noqa: E402


class PublicExportScannerTests(unittest.TestCase):
    def test_clean_placeholder_tree_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "README.md").write_text(
                "Placeholders <HOME> and <AES_WORKSPACE>; synthetic email codex-main@local.invalid.\n",
                encoding="utf-8",
            )
            res = SCAN.scan_tree(root)
            self.assertTrue(res["ok"], res)
            self.assertEqual(res["files_scanned"], 1)
            self.assertEqual(res["allowed_emails_ignored"], 1)

    def test_token_and_local_path_hit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            drive = "C" + ":"
            token = "gh" + "p_" + "A" * 30
            text = drive + "\\" + "Users" + "\\" + "fake\\private\n" + token + "\n"
            (root / "unsafe.txt").write_text(text, encoding="utf-8")
            res = SCAN.scan_tree(root)
            self.assertFalse(res["ok"])
            rules = {h["rule"] for h in res["hits"]}
            self.assertIn("windows_drive_path", rules)
            self.assertIn("github_token", rules)
            self.assertNotIn(token, json.dumps(res))

    def test_excluded_agent_profile_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            d = root / ("claude-" + "config") / "sessions"
            d.mkdir(parents=True)
            (d / "state.key").write_text("x", encoding="utf-8")
            res = SCAN.scan_tree(root)
            self.assertFalse(res["ok"])
            self.assertTrue(res["exclusion_hits"])

    def test_runtime_id_field_hit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            field = "runtime" + "Id"
            text = "{ " + json.dumps(field) + ": " + json.dumps("abc123") + " }\n"
            (root / "runtime.json").write_text(text, encoding="utf-8")
            res = SCAN.scan_tree(root)
            self.assertFalse(res["ok"])
            self.assertIn("local_runtime_id_field", {h["rule"] for h in res["hits"]})


if __name__ == "__main__":
    unittest.main()
