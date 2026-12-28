#!/usr/bin/env python3
"""Render the L3 checker brief into an isolated run directory with a subject copy."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

TEMPLATE = C.L1L2_DIR / "templates" / "CHECKER-BRIEF.template.md"
SUBJECT_SRC = C.EVIDENCE / "subject"


def render(ticket_id: str, seat_id: str, route: str, run_dir: Path) -> dict[str, Any]:
    run_dir.mkdir(parents=True, exist_ok=True)
    subj = C.read_json(C.CONTROL / "CHECKER-SUBJECT.json")
    subj_manifest = C.read_json(SUBJECT_SRC / "SUBJECT-MANIFEST.json")
    copied = run_dir / "subject"
    if copied.exists():
        # Copy is deterministic; replace only if it is our own subject copy.
        if copied.is_dir():
            shutil.rmtree(copied)
        else:
            copied.unlink()
    shutil.copytree(SUBJECT_SRC, copied)
    # Verify the copied content mapping matches the sealed subject mapping.
    mapping: dict[str, str] = {}
    for name, expected_sha in (subj_manifest.get("files") or {}).items():
        p = copied / name
        if not p.is_file():
            raise SystemExit(f"subject copy missing: {name}")
        observed = C.sha256_file(p)
        if observed != expected_sha:
            raise SystemExit(f"subject copy hash mismatch: {name}")
        mapping[name] = observed
    recomputed = C.sha256_text(C.canonical_json(mapping))
    if recomputed != subj.get("subject_sha256"):
        raise SystemExit(f"subject fingerprint mismatch: {recomputed} != {subj.get('subject_sha256')}")

    text = TEMPLATE.read_text(encoding="utf-8")
    values = {
        "{{TICKET_ID}}": ticket_id,
        "{{SEAT_ID}}": seat_id,
        "{{ROUTE}}": route,
        "{{STANDARD_VERSION}}": C.STANDARD_VERSION,
        "{{STANDARD_PATH}}": str(C.STANDARD_BASIS),
        "{{STANDARD_SHA256}}": C.STANDARD_SHA256,
        "{{SUBJECT_ID}}": str(subj["subject_id"]),
        "{{SUBJECT_SHA256}}": str(subj["subject_sha256"]),
        "{{SUBJECT_DIR}}": str(copied),
    }
    for k, v in values.items():
        text = text.replace(k, v)
    if "{{" in text or "}}" in text:
        raise SystemExit("unrendered template placeholder remains")
    brief = run_dir / "brief.md"
    brief.write_text(text, encoding="utf-8", newline="\n")
    record = {
        "schema": "SWNF_L3_CHECKER_BRIEF_RENDER_V1",
        "rendered_at_utc": C.utc_now(),
        "ticket_id": ticket_id,
        "seat_id": seat_id,
        "route": route,
        "template_path": str(TEMPLATE),
        "template_sha256": C.sha256_file(TEMPLATE),
        "brief_path": str(brief),
        "brief_sha256": C.sha256_file(brief),
        "subject_source": str(SUBJECT_SRC),
        "subject_copy": str(copied),
        "subject_id": subj["subject_id"],
        "subject_sha256": subj["subject_sha256"],
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "prior_classification_present": True,
        "prior_classification_content_provided": False,
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(run_dir / "brief-render.json", record)
    return record


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket-id", required=True)
    ap.add_argument("--seat-id", required=True)
    ap.add_argument("--route", required=True)
    ap.add_argument("--run-dir", required=True)
    args = ap.parse_args()
    rec = render(args.ticket_id, args.seat_id, args.route, Path(args.run_dir))
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
