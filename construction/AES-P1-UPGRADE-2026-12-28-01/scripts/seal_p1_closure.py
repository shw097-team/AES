"""Seal the additive P1 closure: subject-bound closure digest, freeze-before-
review receipt, trust preflight, and the single-UAC preverified install
package.

Ordering contract:
  1. All non-evidence/non-release/non-plugin-dist repo bytes are final.
  2. Compute the P1 subject (same exclusions as the P0 full-scope runner).
  3. Write evidence/p1-pev3/P1-CLOSURE.json binding that subject.
  4. Freeze-before-review binds the closure file hash + subject.
  5. Preflight re-verifies freeze binding, pyc absence and repo/plugin parity.
  6. Preverified install package is sealed from that preflight; phase0 check
     is read-only and never elevates.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402
from aes.r23 import trust_root_slice as trs  # noqa: E402

NOW = "2026-12-28T00:00:00Z"
CLAIM = "TEST_ENV_ONLY"


def cjson(o) -> str:
    return json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def main() -> int:
    subject_digest, file_count = full_scope._subject_from_root(AES)
    closure = {
        "schema_version": 1,
        "kind": "AES_P1_CLOSURE",
        "ok": True,
        "subject_digest": subject_digest,
        "file_count": file_count,
        "created_at": NOW,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "note": (
            "P1 additive closure binding current subject; P0 evidence/tag/"
            "subject untouched and not refrozen. Full test receipts stored "
            "under evidence/ (excluded from subject)."
        ),
    }
    body = {k: v for k, v in closure.items() if k != "closure_digest"}
    closure["closure_digest"] = __import__("hashlib").sha256(
        cjson(body).encode("utf-8")).hexdigest()
    ev = AES / "evidence/p1-pev3"
    ev.mkdir(parents=True, exist_ok=True)
    clamp = ev / "P1-CLOSURE.json"
    clamp.write_bytes((json.dumps(closure, ensure_ascii=False, indent=2,
                                  sort_keys=True) + "\n").encode("utf-8"))

    fr = trs.freeze_before_review(
        AES, subject_digest=subject_digest,
        self_check_path="evidence/p1-pev3/P1-CLOSURE.json",
        freeze_path=AES / "evidence/p1-pev3/P1-FREEZE-BEFORE-REVIEW.json",
        file_count=file_count, now=NOW)
    if not fr.get("ok"):
        print(json.dumps({"freeze": fr}, ensure_ascii=False))
        return 1

    pf = trs.canonical_preflight(
        AES,
        freeze_path="evidence/p1-pev3/P1-FREEZE-BEFORE-REVIEW.json",
        expected_subject_digest=subject_digest)
    ops = [
        {"op_id": "P1-OP-01", "source": "bootstrap/run_custody_worker.py",
         "target": "C:/ProgramData/AES/p1/run_custody_worker.py",
         "backup_target": "C:/ProgramData/AES/p1/backup/run_custody_worker.py",
         "requires_admin": True},
        {"op_id": "P1-OP-02", "source": "core/AES.lock.json",
         "target": "C:/ProgramData/AES/p1/AES.lock.json",
         "backup_target": "C:/ProgramData/AES/p1/backup/AES.lock.json",
         "requires_admin": True},
    ]
    pkg = trs.build_preverified_install_package(
        AES, operations=ops, preflight=pf, now=NOW)
    p0 = trs.phase0_check(pkg, AES)

    slice_doc = {
        "schema_version": 1,
        "kind": "AES_P1_TRUST_ROOT_SLICE",
        "created_at": NOW,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
        "status": "PACKAGE_PREVERIFIED_ELEVATION_NOT_EXECUTED_OWNER_GATE",
        "uac_elevations_executed": 0,
        "owner_permission_gate_required_for_elevation": True,
        "single_uac": ("at most one elevation; phase0 read-only all checks "
                       "before first write; refuse if preflight fails"),
        "p1_freeze_protocol": ("trust_root_slice.freeze_before_review + "
                               "verify_freeze_binding"),
        "preflight": pf,
        "preverified_install_package": pkg,
        "phase0_readonly_check": p0,
        "write_probe_mechanism": ("real OS attempt with nonce+tree unchanged; "
                                  "marker-only rejected"),
        "signing_acl_chain": ("P0 reviewer accounts/CNG/trust-store frozen "
                              "standby; guardian routine pipeline retired "
                              "timer not repaired"),
        "credential_account_convergence": ("no credential values read/printed/"
                                           "moved/written; nonexportable keys "
                                           "untouched"),
        "dispositions_ref": "evidence/p1-pev3/R-04..R-14-DISPOSITION.tsv",
    }
    for name, doc in (
        ("TRUST-ROOT-SLICE.json", slice_doc),
        ("PREVERIFIED-INSTALL-PACKAGE.json", pkg),
    ):
        (ev / name).write_bytes((json.dumps(doc, ensure_ascii=False, indent=2,
                                            sort_keys=True) + "\n").encode("utf-8"))

    # Mirror the ledger summary into evidence for the report paths.
    src = AES / "AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json"
    if src.is_file():
        (ev / "P1-RESIDUAL-LEDGER-SUMMARY.json").write_bytes(src.read_bytes())

    print(json.dumps({
        "subject_digest": subject_digest, "file_count": file_count,
        "closure_digest": closure["closure_digest"],
        "freeze_digest": fr["freeze_digest"],
        "preflight_ok": pf["ok"], "preflight_digest": pf["preflight_digest"],
        "preflight_failed": pf["failed_checks"],
        "package_digest": pkg["package_digest"],
        "elevation_permitted": pkg["elevation_permitted"],
        "phase0_ok": p0["ok"], "phase0_errors": p0["errors"],
    }, ensure_ascii=False, indent=2))
    return 0 if (pf["ok"] and pkg["elevation_permitted"] and p0["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
