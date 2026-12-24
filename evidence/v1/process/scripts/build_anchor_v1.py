#!/usr/bin/env python3
"""Build external detached trust anchor for r14 full-scope finalize/E2E."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope, trust_anchors  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_digest(root: Path) -> str:
    entries = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            entries.append({"path": p.relative_to(root).as_posix(), "sha256": sha(p)})
    return hashlib.sha256(
        json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def main() -> int:
    fs = AES / "evidence/r14/full-scope"
    scope = json.loads((AES / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    oracle = json.loads((AES / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    ledger = json.loads((fs / "ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((fs / "binding.json").read_text(encoding="utf-8"))
    review = json.loads((fs / "fsar-review.json").read_text(encoding="utf-8"))
    snap = json.loads((fs / "snapshot-MANIFEST.json").read_text(encoding="utf-8"))
    subj, _ = full_scope._subject_from_root(AES)
    tcb_files = [f"src/aes/{p.name}" for p in sorted((AES / "src/aes").glob("*.py"))]
    tcb_files += ["scripts/full_scope_gate.py", "scripts/secret_scan.py"]
    tcb = {rel: sha(AES / rel) for rel in tcb_files if (AES / rel).is_file()}
    raw = {p.name: sha(p) for p in sorted((fs / "raw").glob("*.json"))}
    evidence_pins = {}
    for rel in (
        "evidence/r14/full-scope/fsar-review.json",
        "evidence/r14/full-scope/fsar-review-raw.md",
        "evidence/r14/capability-routing-decisions.json",
        "evidence/r14/loop-audit.json",
        "evidence/r12/loop-audit.json",
        "evidence/r12/secret-scan.json",
        "evidence/r12/install-probe.json",
        "evidence/r12/capability-routing-decisions.json",
        "evidence/v1/security/secret-scan.json",
        "evidence/v1/delivery/install-readback.json",
        "evidence/v1/delivery/remote-readback.json",
        "evidence/v1/audits/final-gate.json",
        "evidence/v1/review/review.json",
    ):
        if (AES / rel).is_file():
            evidence_pins[rel] = sha(AES / rel)
    ev_r12_aes = AES / "evidence/r12/pytest-aes.txt"
    if ev_r12_aes.is_file():
        evidence_pins["evidence/r12/pytest-aes.txt"] = {
            "allowed_summaries": [
                "271 passed, 3 skipped", "272 passed, 3 skipped",
                "272 passed, 2 skipped", "274 passed, 3 skipped",
                "275 passed, 2 skipped", "276 passed, 3 skipped",
                "277 passed, 2 skipped",
            ]
        }
    for sub in ("evidence/r14/capabilities", "evidence/r14/dogfood"):
        d = AES / sub
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                    evidence_pins[p.relative_to(AES).as_posix()] = sha(p)
    zp = trust_anchors.release_zip_path(AES)
    if not zp.is_file():
        raise SystemExit(f"current release ZIP missing: {zp}")
    anchor = {
        "schema_version": 1,
        "kind": "AES_EXTERNAL_TRUST_ANCHOR",
        "root_mode": "repo",
        "revision": "2026.12.23-r14",
        "product_version": "1.0.0",
        "tcb_sha256": tcb,
        "contract": {
            "sources_sha256": scope["source_manifest_sha256"],
            "scope_digest": full_scope.scope_digest(scope),
            "oracle_digest": full_scope.oracle_digest(oracle),
            "cases_sha256": sha(AES / "AMBP/acceptance/cases.tsv"),
            "plan_digest": binding["plan_digest"],
        },
        "candidate": {
            "subject_digest": subj,
            "build_digest": subj,
        },
        "release": {
            "sha256": sha(zp),
            "bytes": zp.stat().st_size,
            "plugin_dist_tree_digest": tree_digest(AES / "plugin-dist/aes"),
        },
        "ledger": {
            "ledger_digest": full_scope.ledger_digest(ledger),
            "binding_digest": binding["binding_digest"],
            "raw": raw,
        },
        "evidence": evidence_pins,
        "snapshot": {
            "snapshot_digest": snap["snapshot_digest"],
            "manifest_sha256": sha(fs / "snapshot-MANIFEST.json"),
            "brief_sha256": sha(fs / "fsar-review-raw.md"),
        },
        "review": {
            "review_digest": review["review_digest"],
            "raw_sha256": review["raw_sha256"],
            "reviewer_context_id": review["reviewer_context_id"],
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    anchor["anchor_digest"] = canonical_digest(anchor)
    out = WS / "trust-store/r14-anchor.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(anchor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"anchor": str(out), "root_mode": "repo", "tcb_files": len(tcb),
                      "raw_files": len(raw), "evidence_pins": len(evidence_pins)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
