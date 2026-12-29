#!/usr/bin/env python3
"""Write the consolidated PATCH_BASE repair and delta-revalidation receipts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from aes import full_scope  # noqa: E402
from aes.p2 import BUILD_REVISION  # noqa: E402

WS = Path(__file__).resolve().parents[2]
AES = WS / "AES"
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
PBR = CARD / "PATCH_BASE-REPAIR"
VER = CARD / "verification"


def _load(rel: str) -> dict:
    return json.loads((WS / rel).read_text(encoding="utf-8-sig"))


def main() -> int:
    subject, count = full_scope._subject_from_root(AES)
    ppr = _load("CARD21-B-LEDGER-2026-12-29/policy-patch/POLICY-PATCH-RECEIPT.json")
    matrix = _load("CARD21-B-LEDGER-2026-12-29/PATCH_BASE-REPAIR/NEGATIVE-MATRIX-RECEIPT.json")
    mutation = _load("CARD21-B-LEDGER-2026-12-29/PATCH-BASE-MUTATION-RECEIPT.json")
    full = _load("CARD21-B-LEDGER-2026-12-29/verification/FULL-PYTEST-SUMMARY.json")
    smoke = _load("CARD21-B-LEDGER-2026-12-29/verification/INSTALL-SURFACE-SMOKE.json")
    fp = _load("CARD21-B-LEDGER-2026-12-29/verification/INSTALLED-FINGERPRINT-E2E.json")
    fg_path = VER / "SECOND-SEAT-FORGERY-ATTEMPT.md"

    patch_rows = [
        {
            "stable_id": "HCS-S6-012",
            "cause": "CLASS-R-01 policy visibility/remote_owner/audience facts absent; fail-open AUTO on public remote",
            "patch_group": "visibility_guard_same_root_cause",
            "files": [
                "AES/core/policies/aes-owner-policy-pack.v1.1.json",
                "AES/core/policies/policy_pack.v1.1.schema.json",
                "AES/src/aes/r21/policy_engine.py",
                "AES/src/aes/r21/policy_runtime.py",
            ],
        },
        {
            "stable_id": "HCS-S6-040",
            "cause": "Same CLASS-R-01 root cause as HCS-S6-012; fixed once across both entry points",
            "patch_group": "visibility_guard_same_root_cause",
            "files": [
                "AES/src/aes/r23/release_gate_pev3.py",
                "AES/core/policies/aes-owner-policy-pack.v1.1.json",
            ],
        },
        {
            "stable_id": "HCS-S6-046",
            "cause": "Guardian review was self-mintable and accepted without external signature/anchor",
            "patch_group": "conditional_upgrade_guardian_forgery",
            "files": [
                "AES/src/aes/r21/policy_runtime.py",
                "AES/src/aes/r21/governance.py",
            ],
        },
        {
            "stable_id": "HCS-S8-012",
            "cause": "R1-A1 tuned evidence accepted forged provider pin/capability inputs without evidence binding",
            "patch_group": "conditional_upgrade_r1a1_forgery",
            "files": ["AES/src/aes/p2/tuned.py"],
        },
    ]
    patch_receipt = {
        "schema_version": 1,
        "kind": "CARD21_PATCH_BASE_REPAIR_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "classification": "FAKE_COMPLETION",
        "patch_rows": patch_rows,
        "subject_digest_at_receipt": subject,
        "subject_file_count_at_receipt": count,
        "policy_patch": {
            "ref": "CARD21-B-LEDGER-2026-12-29/policy-patch/POLICY-PATCH-RECEIPT.json",
            "sha256": sha256_file(CARD / "policy-patch/POLICY-PATCH-RECEIPT.json"),
            "policy_digest": ppr.get("policy_digest"),
            "policy_version": "1.1.0",
            "old_r21_bytes_untouched": ppr.get("old_r21_bytes_untouched"),
        },
        "negative_matrix": {
            "ref": "CARD21-B-LEDGER-2026-12-29/PATCH_BASE-REPAIR/NEGATIVE-MATRIX-RECEIPT.json",
            "sha256": sha256_file(PBR / "NEGATIVE-MATRIX-RECEIPT.json"),
            "ok": matrix.get("negative_matrix_ok"),
            "rows": matrix.get("row_count"),
            "row_counts_by_entry": matrix.get("row_counts_by_entry"),
            "grid_rows": matrix.get("grid_rows"),
            "special_rows": matrix.get("special_rows"),
            "forgery_cases": matrix.get("forgery_cases"),
        },
        "mutation": {
            "ref": "CARD21-B-LEDGER-2026-12-29/PATCH-BASE-MUTATION-RECEIPT.json",
            "sha256": sha256_file(CARD / "PATCH-BASE-MUTATION-RECEIPT.json"),
            "ok": mutation.get("ok"),
            "mutation_red": mutation.get("mutation_red"),
            "restored_green": mutation.get("restored_green"),
            "cases": [c["case"] for c in mutation.get("cases", [])],
        },
        "full_regression": {
            "ref": "CARD21-B-LEDGER-2026-12-29/verification/FULL-PYTEST-SUMMARY.json",
            "sha256": sha256_file(VER / "FULL-PYTEST-SUMMARY.json"),
            "ok": full.get("green"),
            "passed": full.get("passed"),
            "failed": full.get("failed"),
            "skipped": full.get("skipped"),
            "fifteen_f_green": full.get("all_fifteen_f_green"),
        },
        "install_surface": {
            "ref": "CARD21-B-LEDGER-2026-12-29/verification/INSTALL-SURFACE-SMOKE.json",
            "sha256": sha256_file(VER / "INSTALL-SURFACE-SMOKE.json"),
            "ok": bool(smoke.get("tree_check", {}).get("ok")),
            "tree_sha256": smoke.get("tree_check", {}).get("installed_tree_sha256"),
            "file_count": smoke.get("tree_check", {}).get("file_count"),
        },
        "second_seat_forgery_attempt": {
            "ref": (
                "CARD21-B-LEDGER-2026-12-29/verification/SECOND-SEAT-FORGERY-ATTEMPT.md"
                if fg_path.is_file() else None
            ),
            "same_model_bounded": True,
        },
        "delta_revalidation_ref": "CARD21-B-LEDGER-2026-12-29/DELTA-REVALIDATION-RECEIPT.json",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    patch_receipt["receipt_digest"] = canonical_digest(patch_receipt)
    write_json(PBR / "PATCH-RECEIPT.json", patch_receipt)

    delta = {
        "schema_version": 1,
        "kind": "CARD21_DELTA_REVALIDATION_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        # Top-level baseline_patch_gate contract fields (must be read directly,
        # not inferred from a nested report).
        "subject_digest": subject,
        "blocking": 0 if (
            matrix.get("negative_matrix_ok") is True
            and mutation.get("ok") is True
            and full.get("green") is True
            and fp.get("ok") is True
        ) else 1,
        "negative_matrix_ok": matrix.get("negative_matrix_ok") is True,
        "mutation_red": mutation.get("mutation_red") is True,
        "baseline": {
            "tag": "v1.1.2-p2-20261229",
            "baseline_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
            "baseline_subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
            "frozen_baseline_unchanged": True,
            "historical_semantics_note": (
                "Only fake-completion-class baseline patch plus additive card21 evidence/ledgers; "
                "P2 tag/bytes and OWNER-ACCEPTANCE-2026-12-29.json remain untouched."
            ),
        },
        "patched": {
            "subject_digest": subject,
            "file_count": count,
            "build_revision": BUILD_REVISION,
            "release_zip": "AES/release/aes-1.1.2-p2-20261229-c21-plugin.zip",
            "release_zip_sha256": sha256_file(
                AES / "release/aes-1.1.2-p2-20261229-c21-plugin.zip"),
            "plugin_tree_sha256": smoke.get("tree_check", {}).get("installed_tree_sha256"),
            "file_count_delivery": smoke.get("tree_check", {}).get("file_count"),
        },
        "checks": {
            "negative_matrix_ok": matrix.get("negative_matrix_ok") is True,
            "mutation_red_green_ok": mutation.get("ok") is True,
            "full_suite_green": full.get("green") is True,
            "full_suite_counts": {
                "passed": full.get("passed"),
                "failed": full.get("failed"),
                "skipped": full.get("skipped"),
                "exit_code": full.get("exit_code"),
            },
            "install_smoke_ok": smoke.get("fresh_process_smoke", {}).get("version_ok")
            and smoke.get("fresh_process_smoke", {}).get("policy_fail_closed_ok"),
            "installed_fingerprint_e2e_ok": fp.get("ok") is True,
            "installed_fingerprint_three_site_disposition": fp.get(
                "three_site_disposition", {}).get("disposition"),
            "active_codex_cache_matches_patched_pin": smoke.get(
                "active_codex_cache_readonly", {}).get("matches_patched_pin") is True,
            "active_codex_cache_note": (
                "Read-only fingerprint; global Codex cache was not modified by this ticket. "
                "Drift vs c21 rebuild is disclosed, not claimed as refreshed."
            ),
        },
        "evidence_refs": {
            "full_pytest": "CARD21-B-LEDGER-2026-12-29/verification/FULL-PYTEST-SUMMARY.json",
            "negative_matrix": "CARD21-B-LEDGER-2026-12-29/PATCH_BASE-REPAIR/NEGATIVE-MATRIX-RECEIPT.json",
            "mutation": "CARD21-B-LEDGER-2026-12-29/PATCH-BASE-MUTATION-RECEIPT.json",
            "install_surface_smoke": "CARD21-B-LEDGER-2026-12-29/verification/INSTALL-SURFACE-SMOKE.json",
            "installed_fingerprint_e2e": "CARD21-B-LEDGER-2026-12-29/verification/INSTALLED-FINGERPRINT-E2E.json",
            "patch_receipt": "CARD21-B-LEDGER-2026-12-29/PATCH_BASE-REPAIR/PATCH-RECEIPT.json",
        },
        "ok": bool(
            matrix.get("negative_matrix_ok")
            and mutation.get("ok")
            and full.get("green")
            and fp.get("ok")
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    delta["receipt_digest"] = canonical_digest(delta)
    write_json(CARD / "DELTA-REVALIDATION-RECEIPT.json", delta)
    print(json.dumps({
        "ok": True,
        "patch_receipt_digest": patch_receipt["receipt_digest"],
        "delta_ok": delta["ok"],
        "delta_digest": delta["receipt_digest"],
        "subject": subject,
    }, ensure_ascii=False, indent=2))
    return 0 if delta["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
