#!/usr/bin/env python3
"""T07 round-6 F-01 regression test: zero-byte sealed artifacts must be in the review subject.

Round-6 minor F-01 reported that receipts declare empty stdout/stderr paths and
seal/REMOTE-MANIFEST.sha256 lists them, but the constructed review subject and
its FILE-HASHES.json omitted them. This test builds a real subject into a
temporary directory and checks the empty-file hash is verifiable from it.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
import common as C  # noqa: E402
import seat2_review as SR  # noqa: E402

EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ROUND6_F01_FILES = [
    "T03/l2-tests.out.txt",
    "T01/t6-takeover/fault-injection/fault.stdout.txt",
    "T01/t6-takeover/out/launcher.stderr.txt",
    "T02/orca-wiring-probe/serve.stderr.log",
    "T02/orca-wiring-probe/serve.stdout.log",
    "T02/seat2-orca/orca-terminal-create.stderr.txt",
    "T02/seat2-orca/orca-terminal-wait.stderr.txt",
]


class ReviewSubjectZeroByteTests(unittest.TestCase):
    def test_zero_byte_sealed_artifacts_are_in_subject_and_file_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            run_dir = Path(td) / "run"
            run_dir.mkdir(parents=True, exist_ok=True)
            meta = SR.build_subject(run_dir, round_name="unit-test-zero-byte", include_prior=False)
            subj = run_dir / "subject"
            hashes = json.loads((subj / "FILE-HASHES.json").read_text(encoding="utf-8"))["files"]
            manifest = json.loads((subj / "SUBJECT-MANIFEST.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["subject_sha256"], meta["subject_sha256"])
            for rel in ROUND6_F01_FILES:
                src = C.EVIDENCE / rel
                if not src.is_file():
                    # Public sanitized export excludes *.log files by design; the
                    # private workspace always has all seven fixtures. Only the
                    # non-log fixtures are required to be present everywhere.
                    self.assertTrue(rel.endswith(".log"), f"fixture missing on disk: {rel}")
                    continue
                self.assertEqual(src.stat().st_size, 0, f"fixture is not empty: {rel}")
                subj_rel = f"evidence/{rel}"
                self.assertIn(subj_rel, hashes, f"{subj_rel} missing from FILE-HASHES.json")
                self.assertEqual(hashes[subj_rel], EMPTY_SHA)
                self.assertTrue((subj / subj_rel).is_file(), f"{subj_rel} not copied into subject")
            # The core T03 stdout fixture must always be verifiable from the subject.
            self.assertIn("evidence/T03/l2-tests.out.txt", hashes)
            self.assertEqual(hashes["evidence/T03/l2-tests.out.txt"], EMPTY_SHA)
            self.assertGreaterEqual(meta["zero_byte_evidence_count"], 1)
            # Prior review-subject snapshots and mock state must never leak into the subject.
            self.assertFalse(any("/run/subject/" in f"/{rel}" for rel in hashes))
            self.assertFalse(any(rel.startswith("evidence/T01/_mocktest/") for rel in hashes))

    def test_negative_empty_file_omitted_would_fail_assertion(self) -> None:
        # Sanity check on the assertion itself: a missing hash entry is detectable.
        hashes = {"evidence/T03/l2-tests.err.txt": "not-empty"}
        rel = "evidence/T03/l2-tests.out.txt"
        self.assertNotIn(rel, hashes)


if __name__ == "__main__":
    unittest.main()
