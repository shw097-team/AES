#!/usr/bin/env python3
"""Create seal/CONTENT-SEAL.json from the final MANIFEST.sha256 and receipts.

The seal fingerprint is sha256(MANIFEST.sha256); MANIFEST covers every content
file in the seat directory except itself and seal/**. This file lives under
seal/ and is therefore not part of the manifest it describes (no circularity).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

SEAT = Path(__file__).resolve().parents[1]
MANIFEST = SEAT / "MANIFEST.sha256"
SEAL_DIR = SEAT / "seal"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def read_manifest() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        mapping[rel] = digest
    return mapping


def main() -> int:
    mapping = read_manifest()
    missing = [rel for rel in mapping if not (SEAT / rel).is_file()]
    bad = [rel for rel, digest in mapping.items() if (SEAT / rel).is_file() and sha256_file(SEAT / rel) != digest]
    if missing or bad:
        raise SystemExit(f"manifest verification failed before seal: missing={missing[:5]} bad={bad[:5]}")
    sealed_bytes = sum((SEAT / rel).stat().st_size for rel in mapping)
    tree_canonical = sha256_bytes(
        json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )
    trial = json.loads((SEAT / "receipts" / "TRIAL-RECEIPT.json").read_text(encoding="utf-8"))
    mount = json.loads((SEAT / "receipts" / "MOUNT-RECEIPT.json").read_text(encoding="utf-8"))
    handoff = SEAT / "HANDOFF.md"
    out = {
        "schema_version": 1,
        "kind": "L3_SEAT2_CONTENT_SEAL",
        "seat_id": "seat2-claude-code",
        "sealed_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "path_in_repo": "fleet/seat2-claude-code",
        "manifest_path": "MANIFEST.sha256",
        "manifest_sha256": sha256_file(MANIFEST),
        "manifest_entries": len(mapping),
        "sealed_bytes": sealed_bytes,
        "sealed_tree_canonical_sha256": tree_canonical,
        "excluded_from_manifest": ["MANIFEST.sha256", "seal/**"],
        "exclusion_note": "seal/** holds post-seal evidence receipts (CONTENT-SEAL.json, REMOTE-READBACK.json) that record the manifest digest and cannot be included in it without circularity; the remote branch commit/tree binds them.",
        "trial_receipt": {
            "path": "receipts/TRIAL-RECEIPT.json",
            "sha256": sha256_file(SEAT / "receipts" / "TRIAL-RECEIPT.json"),
            "run_id": trial.get("run_id"),
            "overall_status": trial.get("overall_status"),
            "items": [{ "id": i.get("id"), "result": i.get("result") } for i in trial.get("items", [])],
            "owner_blockers": trial.get("owner_blockers"),
            "critical_failures": trial.get("critical_failures"),
        },
        "mount_receipt": {
            "path": "receipts/MOUNT-RECEIPT.json",
            "sha256": sha256_file(SEAT / "receipts" / "MOUNT-RECEIPT.json"),
            "overall_status": mount.get("overall_status"),
            "ok": mount.get("ok"),
            "components": [
                {
                    "name": c.get("name"),
                    "version": c.get("version"),
                    "files": c.get("files"),
                    "tree_canonical_sha256": c.get("observed_tree_canonical_sha256"),
                    "match": c.get("match"),
                }
                for c in mount.get("components", [])
            ],
        },
        "handoff": {"path": "HANDOFF.md", "sha256": sha256_file(handoff)},
        "model": {
            "primary_id": "deepseek-v4.1-flash",
            "canonical_id": "deepseek/deepseek-v4.1-flash-1214",
            "display_name": "DeepSeek V4.1 Flash 1214",
            "claude_code_effective_context_window": 200000,
            "claude_code_max_output_tokens": 32000,
        },
        "auth": {"env_var": "OPENCODE_API_KEY", "value_recorded": False},
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
        "boundaries": {
            "p0_untouched": True,
            "frozen_evidence_untouched": True,
            "fleet_not_expanded": True,
            "genie_not_connected": True,
            "p0_case_not_closed": True,
            "orca_gui_not_opened_or_focused": True,
            "global_codex_cache_not_modified": True,
        },
    }
    SEAL_DIR.mkdir(parents=True, exist_ok=True)
    (SEAL_DIR / "CONTENT-SEAL.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({"ok": True, "manifest_sha256": out["manifest_sha256"], "entries": out["manifest_entries"], "bytes": out["sealed_bytes"], "tree_canonical": tree_canonical}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
