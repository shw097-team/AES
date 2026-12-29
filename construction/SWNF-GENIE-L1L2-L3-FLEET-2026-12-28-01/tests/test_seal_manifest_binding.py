#!/usr/bin/env python3
"""T07 F-07 negative test: delivered files must match the active manifest."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TICKET_REL = "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_sha_manifest(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        h, rel = ln.split("  ", 1)
        out[rel] = h
    return out


def binding_errors(root: Path, mapping: dict[str, str]) -> tuple[list[str], list[str]]:
    missing = []
    mismatched = []
    for rel, expected in mapping.items():
        p = root / rel
        if not p.is_file():
            missing.append(rel)
        elif sha256_file(p) != expected:
            mismatched.append(rel)
    return sorted(missing), sorted(mismatched)


class SealManifestBindingTests(unittest.TestCase):
    def test_active_manifest_binds_all_delivered_files(self) -> None:
        pub_manifest = ROOT / "PUBLIC-MANIFEST.json"
        pub_pin = ROOT / "PUBLIC-MANIFEST.sha256"
        if pub_manifest.is_file() and pub_pin.is_file():
            self.assertEqual(sha256_file(pub_manifest), pub_pin.read_text(encoding="ascii").strip())
            doc = json.loads(pub_manifest.read_text(encoding="utf-8"))
            mapping = {e["path"]: e["public_sha256"] for e in doc["files"]}
            missing, mismatched = binding_errors(ROOT, mapping)
            self.assertEqual(missing, [])
            self.assertEqual(mismatched, [])
            expected_extra_ok = {"PUBLIC-MANIFEST.json", "PUBLIC-MANIFEST.sha256"}
            actual = {
                p.relative_to(ROOT).as_posix()
                for p in ROOT.rglob("*")
                if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
            }
            extra = sorted(actual - set(mapping) - expected_extra_ok)
            self.assertEqual(extra, [])
            for required in (
                f"{TICKET_REL}/evidence/T00/T00-TASK-RECEIPT.json",
                f"{TICKET_REL}/evidence/T01/T01-TASK-RECEIPT.json",
            ):
                self.assertIn(required, mapping)
        else:
            # Private workspace mode: use the seal manifest exactly as produced.
            manifest = ROOT / TICKET_REL / "seal" / "REMOTE-MANIFEST.sha256"
            self.assertTrue(manifest.is_file(), f"missing manifest: {manifest}")
            mapping = parse_sha_manifest(manifest)
            missing, mismatched = binding_errors(ROOT, mapping)
            self.assertEqual(missing, [])
            self.assertEqual(mismatched, [])
            for rel in (
                f"{TICKET_REL}/evidence/T00/T00-TASK-RECEIPT.json",
                f"{TICKET_REL}/evidence/T01/T01-TASK-RECEIPT.json",
                f"{TICKET_REL}/evidence/T03/T03-TASK-RECEIPT.json",
            ):
                self.assertIn(rel, mapping)

    def test_negative_mismatch_and_missing_are_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.txt").write_text("alpha", encoding="utf-8")
            mapping = {
                "a.txt": hashlib.sha256(b"not-alpha").hexdigest(),
                "missing.txt": hashlib.sha256(b"x").hexdigest(),
            }
            missing, mismatched = binding_errors(root, mapping)
            self.assertEqual(missing, ["missing.txt"])
            self.assertEqual(mismatched, ["a.txt"])


if __name__ == "__main__":
    unittest.main()
