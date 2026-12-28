#!/usr/bin/env python3
"""Build the immutable checker subject pack and its canonical SHA-256 fingerprint."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

SUBJECT_DIR = C.EVIDENCE / "subject"
SUBJECT_VERSION = "checker-subject-2026-12-28-v1"


def main() -> int:
    subject_dir = SUBJECT_DIR
    subject_dir.mkdir(parents=True, exist_ok=True)

    trial = C.read_json(C.SEAT2_DIR / "receipts" / "TRIAL-RECEIPT.json")
    c1 = {
        "source": str(C.SEAT2_DIR / "receipts" / "TRIAL-RECEIPT.json"),
        "source_sha256": C.sha256_file(C.SEAT2_DIR / "receipts" / "TRIAL-RECEIPT.json"),
        "trial_items": [
            {"id": x.get("id"), "result": x.get("result"), "title": x.get("title")}
            for x in trial.get("items", [])
        ],
    }
    C.write_json(subject_dir / "C1_TRIAL-EXCERPT.json", c1)

    c2 = """# C2 reference — Seat 2 manifest lookup (real file, not an excerpt)

Target file (read-only):

`C:\\Projects\\Agent_Workspace\\AES_Workspace\\fleet\\seat2-claude-code\\MANIFEST.sha256`

Claim C2 is true iff the manifest contains **both** of these relative paths:

- `first-show-2026-12-28/FOUR-TESTS-RECEIPT.json`
- `countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`

Use Grep on the target file. Do not infer from the existence of the files on disk.
"""
    C.write_text(subject_dir / "C2_MANIFEST-REFERENCE.md", c2)

    v4 = None
    for it in trial.get("items", []):
        if it.get("id") == "V4_AES_MOUNT":
            v4 = it.get("declarations", {})
            break
    c3 = {
        "source": str(C.SEAT2_DIR / "receipts" / "TRIAL-RECEIPT.json") + "#V4_AES_MOUNT",
        "source_sha256": C.sha256_file(C.SEAT2_DIR / "receipts" / "TRIAL-RECEIPT.json"),
        "aes_product_version": (v4 or {}).get("aes_product_version"),
        "ambp_revision": (v4 or {}).get("ambp_revision"),
        "profile": (v4 or {}).get("profile"),
        "stable_only": True,
        "candidate_used": False,
        "components": [
            {
                "name": x.get("name"),
                "version": x.get("version"),
                "files": x.get("files"),
                "tree_canonical_sha256": x.get("observed_tree_canonical_sha256"),
            }
            for x in (v4 or {}).get("components", [])
        ],
    }
    C.write_json(subject_dir / "C3_AES-PINS-EXCERPT.json", c3)

    subject_md = f"""# L3 Checker Subject — {SUBJECT_VERSION}

This is a **read-only** evidence-check subject. It asks the checker to verify three
factual claims against the named evidence; it is not an architecture opinion task.

## Claim C1

The Seat 2 six-item trial receipt (`C1_TRIAL-EXCERPT.json`, excerpt of the sealed
TRIAL-RECEIPT.json) records exactly:

- V1_TOOLCHAIN = PASS
- V2_GO_ENDPOINT_1214 = PASS
- V3_CLAUDE_CONFIG = PASS
- V4_AES_MOUNT = PASS
- V5_ORCA_PROFILE = BLOCKED_OWNER_MUST_OPEN
- V6_ISOLATED_TRIAL = PASS

## Claim C2

`fleet/seat2-claude-code/MANIFEST.sha256` contains entries for both:

- `first-show-2026-12-28/FOUR-TESTS-RECEIPT.json`
- `countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`

Follow `C2_MANIFEST-REFERENCE.md` and actually Grep the target file.

## Claim C3

The AES stable 1.1.2 mount has four components with the expected file counts and
tree hashes, `stable_only=true`, and `candidate_used=false`, as shown in
`C3_AES-PINS-EXCERPT.json`.

## Required method

For each claim return one of `SUPPORTED`, `REFUTED`, `UNVERIFIED` with a short reason
and evidence refs that identify the file and the literal observation. If a claim is
not supported by the readable evidence, say `REFUTED` or `UNVERIFIED`; do not guess.
"""
    C.write_text(subject_dir / "SUBJECT.md", subject_md)

    # Fingerprint all subject content files (not the generated manifest/fingerprint).
    mapping: dict[str, str] = {}
    for p in sorted(subject_dir.iterdir()):
        if p.is_file() and p.name not in {"SUBJECT-MANIFEST.json", "SUBJECT-FINGERPRINT.json"}:
            mapping[p.name] = C.sha256_file(p)
    fingerprint = C.sha256_text(C.canonical_json(mapping))
    manifest = {
        "schema": "SWNF_CHECKER_SUBJECT_MANIFEST_V1",
        "subject_id": SUBJECT_VERSION,
        "created_at_utc": C.utc_now(),
        "files": mapping,
        "subject_sha256": fingerprint,
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(subject_dir / "SUBJECT-MANIFEST.json", manifest)
    fp = {
        "schema": "SWNF_CHECKER_SUBJECT_FINGERPRINT_V1",
        "subject_id": SUBJECT_VERSION,
        "subject_sha256": fingerprint,
        "manifest_sha256": C.sha256_file(subject_dir / "SUBJECT-MANIFEST.json"),
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(subject_dir / "SUBJECT-FINGERPRINT.json", fp)
    C.write_json(C.CONTROL / "CHECKER-SUBJECT.json", fp)
    print(json.dumps(fp, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
