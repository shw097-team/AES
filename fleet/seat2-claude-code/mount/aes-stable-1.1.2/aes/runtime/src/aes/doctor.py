"""Read-only doctor helpers, including optional intent-fidelity status."""
from __future__ import annotations

import json
from pathlib import Path

from .orchestration import AESError, load_profile


def current_ambp_bundle_dir(repo: str | Path) -> Path | None:
    """Locate the bundle for the current lock/profile revision, not legacy r14."""
    root = Path(repo).resolve()
    revision = None
    lock_p = root / "core" / "AES.lock.json"
    if lock_p.is_file():
        try:
            lock = json.loads(lock_p.read_text(encoding="utf-8-sig"))
            revision = (lock.get("components") or {}).get("AES", {}).get("ambp_revision")
        except Exception:  # noqa: BLE001
            revision = None
    if isinstance(revision, str) and revision:
        for child in sorted((root / "AMBP").glob("r*"), reverse=True):
            src = child / "sources.json"
            if not (child / "bundle").is_dir() or not src.is_file():
                continue
            try:
                doc = json.loads(src.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                continue
            if doc.get("revision") == revision:
                return child / "bundle"
    for rel in ("AMBP/r18/bundle", "AMBP/r17/bundle", "AMBP/bundle"):
        if (root / rel).is_dir():
            return root / rel
    return None


def run_doctor(root: str | Path | None = None, *, ckrs_root: str | Path | None = None,
               intent_ledger: str | Path | dict | None = None) -> dict:
    repo = Path(root).resolve() if root else Path(__file__).resolve().parents[2]
    checks: dict[str, dict] = {}
    ok = True
    try:
        prof = load_profile(repo)
        checks["profile"] = {"ok": True, "profile": prof["profile"],
                             "version": prof.get("product_version")}
    except AESError as exc:
        checks["profile"] = {"ok": False, "error": exc.code, "message": exc.message}
        ok = False
    bundle_dir = current_ambp_bundle_dir(repo)
    if bundle_dir is not None and bundle_dir.is_dir():
        try:
            from .paases_bridge import verify_bundle
            b = verify_bundle(bundle_dir)
            checks["ambp_bundle"] = {"ok": True, "bundle_digest": b["bundle_digest"],
                                     "revision": b["revision"], "files_verified": b["files_verified"]}
        except Exception as exc:  # noqa: BLE001
            checks["ambp_bundle"] = {"ok": False, "error": getattr(exc, "code", type(exc).__name__),
                                     "message": str(exc)}
            ok = False
    else:
        checks["ambp_bundle"] = {"ok": False, "error": "BUNDLE_MISSING"}
        ok = False
    if intent_ledger is not None:
        try:
            from .intent_binding_v1 import (load_intent_ledger,
                                            resolve_intent_trust_context,
                                            validate_intent_ledger)
            ledger_path = None if isinstance(intent_ledger, dict) else Path(intent_ledger)
            doc = intent_ledger if isinstance(intent_ledger, dict) else load_intent_ledger(intent_ledger)
            pins, ev_root = resolve_intent_trust_context(
                ledger_path=ledger_path, root=repo)
            val = validate_intent_ledger(doc, trusted_pins=pins,
                                         evidence_root=ev_root)
            checks["intent_fidelity"] = {
                "ok": True, "status": "VALID", "ledger_digest": val["ledger_digest"],
                "active_atom_count": val["active_atom_count"],
            }
        except AESError as exc:
            checks["intent_fidelity"] = {"ok": False, "status": "FAIL", "error": exc.code}
            ok = False
    else:
        checks["intent_fidelity"] = {"ok": None, "status": "UNVERIFIED_LEGACY",
                                     "note": "no intent ledger provided; legacy read-only"}
    return {
        "schema_version": 1,
        "kind": "AES_DOCTOR_RECEIPT",
        "ok": ok,
        "checks": checks,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "limitations": ["doctor is read-only and structural; no host attestation or release grant"],
    }
