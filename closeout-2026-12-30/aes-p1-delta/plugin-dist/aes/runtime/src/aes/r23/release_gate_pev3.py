"""WP-PEV3-04: objective release facts, public/private boundary and StoryForge.

This is an additive evaluator used by the existing release gate/run facade.  It
never grants publication from ``private_deliverable_accepted`` and treats any
missing/UNKNOWN objective fact as HOLD (never AUTO).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from . import CLAIM_CEILING
from .signing import sign_object, signing_payload, verify_object_signature
from . import trust_anchors

SCHEMA_VERSION = 1
REQUIRED_FACTS = (
    "destination_class", "repository_visibility", "remote_owner", "audience",
    "is_release_artifact", "is_main_or_tag", "external_commitment", "payment",
    "data_classification", "reversibility",
)
ENUMS = {
    "destination_class": {"LOCAL_ONLY", "OWNER_PRIVATE_REMOTE", "EXTERNAL_PUBLIC", "THIRD_PARTY", "UNKNOWN"},
    "repository_visibility": {"PUBLIC", "PRIVATE", "UNKNOWN"},
    "remote_owner": {"OWNER", "OTHER", "UNKNOWN"},
    "audience": {"OWNER_ONLY", "THIRD_PARTY", "PUBLIC", "UNKNOWN"},
    "data_classification": {"PUBLIC", "PRIVATE", "CONFIDENTIAL", "UNKNOWN"},
    "reversibility": {"REVERSIBLE", "IRREVERSIBLE", "UNKNOWN"},
}
EXTERNAL_FLAGS = ("is_release_artifact", "is_main_or_tag", "external_commitment", "payment")
PRIVATE_ARTIFACT_MARKERS = (
    ".env", "id_rsa", ".pem", ".key", "secrets", "credential", "credentials",
    "core/", "evidence/", "trust-store/", ".codex/", ".aws/",
)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def scope_digest_for_facts(facts: dict[str, Any]) -> str:
    body = {k: facts.get(k) for k in REQUIRED_FACTS}
    body["remote_url_digest"] = facts.get("remote_url_digest")
    return canonical_digest(body)


def _remote_slug(url: str) -> str:
    u = str(url or "").strip()
    u = re.sub(r"^git@([^:]+):", r"https://\1/", u)
    u = re.sub(r"^ssh://", "https://", u)
    u = re.sub(r"\.git$", "", u)
    return u


def _read_remote_url(rootp: Path) -> str:
    cfg = rootp / ".git" / "config"
    if not cfg.is_file():
        return ""
    txt = cfg.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\[remote \"origin\"\][^\[]*?url\s*=\s*(\S+)", txt, re.S)
    return m.group(1) if m else ""


def load_release_trust_store() -> dict[str, Any]:
    """Load the externally anchored release trust store (outside the repo)."""
    errors: list[str] = []
    out: dict[str, Any] = {"ok": False, "errors": errors,
                           "owner_keys": [], "visibility_keys": [],
                           "readback_keys": [], "facts_keys": [], "digest": None}
    try:
        doc = trust_anchors.load_pinned_json("release-trust-store.json")
    except trust_anchors.TrustAnchorError as exc:
        errors.append(str(exc.code))
        return out
    if doc.get("kind") != "AES_PEV3_RELEASE_TRUST_STORE":
        errors.append("RELEASE_TRUST_STORE_KIND_INVALID")
        return out
    roles = doc.get("keys") if isinstance(doc.get("keys"), dict) else {}

    def _extract(role: str) -> list[str]:
        rows = roles.get(role)
        if not isinstance(rows, list):
            errors.append("RELEASE_TRUST_STORE_ROLE_MISSING:" + role)
            return []
        pems: list[str] = []
        for row in rows:
            pem = row.get("public_key_pem") if isinstance(row, dict) else None
            if not isinstance(pem, str) or "BEGIN PUBLIC KEY" not in pem:
                errors.append("RELEASE_TRUST_STORE_KEY_INVALID:" + role)
                continue
            pems.append(pem)
        return pems

    out.update({"ok": not errors,
                "owner_keys": _extract("owner"),
                "visibility_keys": _extract("visibility"),
                "readback_keys": _extract("readback"),
                "facts_keys": _extract("facts"),
                "digest": doc.get("anchor_digest")})
    out["ok"] = not errors
    return out


def resolve_target_ref(root: str | Path, target_ref: str) -> dict[str, Any]:
    """Resolve a ref and its commit from git state (plain tag names included)."""
    ref = str(target_ref or "").strip()
    if not ref:
        return {"resolved_ref": "", "commit": "", "is_main_or_tag": True,
                "protected": True, "errors": ["TARGET_REF_MISSING"],
                "resolved": False}
    full = ""
    commit = ""
    try:
        cp = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--symbolic-full-name",
             "--verify", ref],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20)
        if cp.returncode == 0:
            full = cp.stdout.strip()
        cp2 = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", ref + "^{commit}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20)
        if cp2.returncode == 0:
            commit = cp2.stdout.strip()
    except Exception:
        full = ""
    if not full and not commit:
        lex_protected = (ref in ("main", "master", "refs/heads/main",
                                 "refs/heads/master", "HEAD")
                         or ref.startswith("refs/tags/")
                         or ref.startswith("tags/")
                         or re.match(r"^v?\d+(\.\d+)+", ref) is not None)
        return {"resolved_ref": ref, "commit": "", "is_main_or_tag": bool(lex_protected),
                "protected": bool(lex_protected), "resolved": False,
                "errors": ["TARGET_REF_UNRESOLVED_FAIL_CLOSED"]}
    if not full:
        full = ref
    is_mt = (full in ("refs/heads/main", "refs/heads/master")
             or full.startswith("refs/tags/"))
    return {"resolved_ref": full, "commit": commit,
            "is_main_or_tag": bool(is_mt), "protected": bool(is_mt),
            "resolved": True, "errors": []}


def objective_facts_from_state(root: str | Path, *, target_ref: str = "",
                               target_kind: str = "PUSH",
                               remote_url: str | None = None,
                               visibility_receipt: dict[str, Any] | None = None,
                               facts_receipt: dict[str, Any] | None = None,
                               now: str | None = None) -> dict[str, Any]:
    """Derive all release facts from persisted state + pinned receipts."""
    rootp = Path(root)
    if remote_url is None:
        remote_url = _read_remote_url(rootp)
    ref = str(target_ref or "")
    resolved = resolve_target_ref(rootp, ref) if ref else {
        "resolved_ref": "", "commit": "", "is_main_or_tag": True,
        "protected": True, "errors": ["TARGET_REF_MISSING"], "resolved": False}
    facts: dict[str, Any] = {
        "destination_class": "LOCAL_ONLY" if not remote_url else "UNKNOWN",
        "repository_visibility": "UNKNOWN",
        "remote_owner": "UNKNOWN",
        "audience": "UNKNOWN",
        "is_release_artifact": False,
        "is_main_or_tag": bool(resolved["is_main_or_tag"]),
        "external_commitment": False,
        "payment": False,
        "data_classification": "UNKNOWN",
        "reversibility": "UNKNOWN",
        "remote_url_digest": hashlib.sha256(str(remote_url).encode()).hexdigest() if remote_url else None,
        "target_ref": ref,
        "target_kind": target_kind,
        "_facts_receipt_errors": [],
    }
    trust_store = load_release_trust_store()
    vis_now = _parse_ts(now or utcnow())
    vis_exp = _parse_ts((visibility_receipt or {}).get("expires_at")
                        if isinstance(visibility_receipt, dict) else None)
    vis_fresh = bool(vis_now and vis_exp and vis_exp > vis_now)
    vis_keys = (trust_store or {}).get("visibility_keys") or []
    vis_verified = bool(
        isinstance(visibility_receipt, dict) and vis_fresh
        and any(verify_object_signature(visibility_receipt, public_key_pem=pem)
                for pem in vis_keys))
    if vis_verified:
        if (visibility_receipt.get("kind") == "AES_VISIBILITY_RECEIPT"
                and visibility_receipt.get("remote_url_digest") == facts["remote_url_digest"]):
            vis = visibility_receipt.get("repository_visibility")
            owner = visibility_receipt.get("remote_owner")
            audience = visibility_receipt.get("audience")
            if vis in ENUMS["repository_visibility"] and vis != "UNKNOWN":
                facts["repository_visibility"] = vis
            if owner in ENUMS["remote_owner"] and owner != "UNKNOWN":
                facts["remote_owner"] = owner
            if audience in ENUMS["audience"] and audience != "UNKNOWN":
                facts["audience"] = audience
            if vis == "PRIVATE" and owner == "OWNER" and audience == "OWNER_ONLY":
                facts["destination_class"] = "OWNER_PRIVATE_REMOTE"
            elif vis == "PUBLIC":
                facts["destination_class"] = "EXTERNAL_PUBLIC"
            elif owner == "OTHER" or audience == "THIRD_PARTY":
                facts["destination_class"] = "THIRD_PARTY"
    if facts_receipt is not None:
        fr_errs: list[str] = []
        fr = facts_receipt
        if not isinstance(fr, dict) or fr.get("kind") != "AES_RELEASE_FACTS_RECEIPT":
            fr_errs.append("FACTS_RECEIPT_KIND_INVALID")
        else:
            fkeys = (trust_store or {}).get("facts_keys") or []
            if not any(verify_object_signature(fr, public_key_pem=pem) for pem in fkeys):
                fr_errs.append("FACTS_RECEIPT_SIGNATURE_UNVERIFIED")
            if fr.get("remote_url_digest") != facts["remote_url_digest"]:
                fr_errs.append("FACTS_RECEIPT_REMOTE_DIGEST_MISMATCH")
            if fr.get("target_ref") != (resolved.get("resolved_ref") or ref):
                fr_errs.append("FACTS_RECEIPT_TARGET_REF_MISMATCH")
            if not resolved.get("commit") or fr.get("target_commit") != resolved.get("commit"):
                fr_errs.append("FACTS_RECEIPT_TARGET_COMMIT_MISMATCH")
            fexp = _parse_ts(fr.get("expires_at"))
            if fexp is None or vis_now is None or fexp <= vis_now:
                fr_errs.append("FACTS_RECEIPT_EXPIRED_OR_NO_EXPIRY")
            for bfield in ("is_release_artifact", "external_commitment", "payment"):
                if not isinstance(fr.get(bfield), bool):
                    fr_errs.append("FACTS_RECEIPT_FIELD_INVALID:" + bfield)
                else:
                    facts[bfield] = fr[bfield]
            if fr.get("data_classification") not in ENUMS["data_classification"]:
                fr_errs.append("FACTS_RECEIPT_FIELD_INVALID:data_classification")
            else:
                facts["data_classification"] = fr["data_classification"]
            if fr.get("reversibility") not in ENUMS["reversibility"]:
                fr_errs.append("FACTS_RECEIPT_FIELD_INVALID:reversibility")
            else:
                facts["reversibility"] = fr["reversibility"]
            if not isinstance(fr.get("secret_scan_clean"), bool):
                fr_errs.append("FACTS_RECEIPT_FIELD_INVALID:secret_scan_clean")
            else:
                facts["secret_scan_clean"] = fr["secret_scan_clean"]
            if not isinstance(fr.get("artifact_paths"), list):
                fr_errs.append("FACTS_RECEIPT_FIELD_INVALID:artifact_paths")
            else:
                facts["artifact_paths"] = [str(x) for x in fr["artifact_paths"]]
        facts["_facts_receipt_errors"] = sorted(set(fr_errs))
    facts["_resolved_ref"] = resolved.get("resolved_ref") or ref
    facts["_resolved_commit"] = resolved.get("commit") or ""
    facts["_resolved_ok"] = bool(resolved.get("resolved"))
    return facts


def validate_facts(facts: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(facts, dict):
        return ["FACTS_NOT_OBJECT"]
    for key in REQUIRED_FACTS:
        if key not in facts:
            errors.append("OBJECTIVE_FACT_MISSING:" + key)
            continue
        val = facts[key]
        if val is None or val == "UNKNOWN" or val == "":
            # For a purely local action remote visibility/ownership/audience
            # are not applicable; all remote/external destinations still HOLD.
            if (facts.get("destination_class") == "LOCAL_ONLY"
                    and key in ("repository_visibility", "remote_owner", "audience",
                                "data_classification", "reversibility")):
                continue
            errors.append("OBJECTIVE_FACT_UNKNOWN:" + key)
        if key in ENUMS and val not in ENUMS[key]:
            errors.append("OBJECTIVE_FACT_ENUM_INVALID:" + key)
        if key in EXTERNAL_FLAGS and not isinstance(val, bool):
            errors.append("OBJECTIVE_FACT_NOT_BOOL:" + key)
    return sorted(set(errors))


def validate_owner_grant(grant: Any, *, facts_digest: str,
                         now: str | None = None,
                         expected_target_ref: str | None = None,
                         expected_target_commit: str | None = None,
                         expected_destination_class: str | None = None,
                         expected_subject_digest: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(grant, dict):
        return {"ok": False, "errors": ["OWNER_GRANT_MISSING"]}
    if grant.get("kind") != "AES_OWNER_RELEASE_GRANT":
        errors.append("OWNER_GRANT_KIND_INVALID")
    if grant.get("owner_grant") is not True:
        errors.append("OWNER_GRANT_NOT_EXPLICIT")
    body = {k: v for k, v in signing_payload(grant).items() if k != "grant_digest"}
    if grant.get("grant_digest") != canonical_digest(body):
        errors.append("OWNER_GRANT_DIGEST_MISMATCH")
    if grant.get("scope_digest") != facts_digest:
        errors.append("OWNER_GRANT_SCOPE_MISMATCH")
    exp = _parse_ts(grant.get("expires_at"))
    cur = _parse_ts(now or utcnow())
    if exp is None or cur is None or exp <= cur:
        errors.append("OWNER_GRANT_EXPIRED_OR_NO_EXPIRY")
    if not str(grant.get("subject_digest") or ""):
        errors.append("OWNER_GRANT_SUBJECT_MISSING")
    if grant.get("destination_class") in (None, "UNKNOWN"):
        errors.append("OWNER_GRANT_DESTINATION_MISSING")
    elif (expected_destination_class is not None
          and grant.get("destination_class") != expected_destination_class):
        errors.append("OWNER_GRANT_DESTINATION_CLASS_MISMATCH")
    if not expected_target_commit or not str(grant.get("target_commit") or ""):
        errors.append("OWNER_GRANT_TARGET_COMMIT_MISSING")
    elif grant.get("target_commit") != expected_target_commit:
        errors.append("OWNER_GRANT_TARGET_COMMIT_MISMATCH")
    if expected_target_ref is not None and grant.get("target_ref") != expected_target_ref:
        errors.append("OWNER_GRANT_TARGET_REF_MISMATCH")
    if (expected_subject_digest is not None
            and grant.get("subject_digest") != expected_subject_digest):
        errors.append("OWNER_GRANT_SUBJECT_DIGEST_MISMATCH")
    keys = [str(k) for k in (load_release_trust_store().get("owner_keys") or [])
            if isinstance(k, str) and k.strip()]
    if not keys:
        errors.append("OWNER_GRANT_NO_PINNED_TRUST_KEY_FAIL_CLOSED")
    elif not any(verify_object_signature(grant, public_key_pem=pem) for pem in keys):
        errors.append("OWNER_GRANT_SIGNATURE_INVALID_OR_MISSING")
    return {"ok": not errors, "errors": sorted(set(errors))}


def make_owner_grant(*, facts_digest: str, destination_class: str,
                     subject_digest: str, expires_at: str,
                     target_ref: str = "", target_commit: str = "",
                     owner_ref: str = "owner:2026-12-28-p1",
                     private_key_pem: str | None = None,
                     key_id: str = "owner-key-1") -> dict[str, Any]:
    """Build an Owner grant draft; only a signature with a pinned Owner public
    key can make it valid.  Without ``private_key_pem`` the returned draft is
    unsigned and must be rejected by ``validate_owner_grant``."""
    body = {
        "kind": "AES_OWNER_RELEASE_GRANT",
        "owner_grant": True,
        "scope_digest": facts_digest,
        "destination_class": destination_class,
        "subject_digest": subject_digest,
        "target_ref": target_ref,
        "target_commit": target_commit,
        "expires_at": expires_at,
        "owner_ref": owner_ref,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["grant_digest"] = canonical_digest(signing_payload(body))
    if private_key_pem is not None:
        body = sign_object(body, private_key_pem=private_key_pem, key_id=key_id)
    return body


def make_visibility_receipt(*, remote_url_digest: str,
                            repository_visibility: str, remote_owner: str,
                            audience: str, private_key_pem: str,
                            key_id: str = "visibility-key-1",
                            read_at: str = "2026-12-28T00:00:00Z",
                            expires_at: str = "2099-01-01T00:00:00Z") -> dict[str, Any]:
    body = {
        "schema_version": 1, "kind": "AES_VISIBILITY_RECEIPT",
        "remote_url_digest": remote_url_digest,
        "repository_visibility": repository_visibility,
        "remote_owner": remote_owner, "audience": audience,
        "read_at": read_at, "claim_ceiling": CLAIM_CEILING,
        "expires_at": expires_at,
        "host_authenticity_verified": False,
    }
    return sign_object(body, private_key_pem=private_key_pem, key_id=key_id)


def make_readback_receipt(*, ref: str, commit: str, remote_url_digest: str,
                          signer: str = "owner-remote-readback",
                          private_key_pem: str | None = None,
                          key_id: str = "readback-key-1",
                          read_at: str = "2026-12-28T00:00:00Z",
                          expires_at: str = "2099-01-01T00:00:00Z") -> dict[str, Any]:
    """Build a readback draft.  ``published=true`` additionally requires a
    real Ed25519 signature verified by a pinned readback public key."""
    body = {
        "kind": "AES_SIGNED_REMOTE_READBACK",
        "ref": ref,
        "commit": commit,
        "remote_url_digest": remote_url_digest,
        "signer": signer,
        "signature_verified": False,
        "read_at": read_at,
        "expires_at": expires_at,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["readback_digest"] = canonical_digest(signing_payload(body))
    if private_key_pem is not None:
        body = sign_object(body, private_key_pem=private_key_pem, key_id=key_id)
    return body


def make_facts_receipt(root: str | Path, *, target_ref: str,
                       target_commit: str = "",
                       visibility_receipt: dict[str, Any] | None = None,
                       is_release_artifact: bool = False,
                       external_commitment: bool = False,
                       payment: bool = False,
                       data_classification: str = "PRIVATE",
                       reversibility: str = "REVERSIBLE",
                       secret_scan_clean: bool = False,
                       artifact_paths: Iterable[str] = (),
                       private_key_pem: str | None = None,
                       key_id: str = "facts-key-1",
                       read_at: str = "2026-12-28T00:00:00Z",
                       expires_at: str = "2099-01-01T00:00:00Z") -> dict[str, Any]:
    """Build an evidence-verifier signed facts receipt (F-07/R7-02).

    Security-relevant facts (release artifact, external commitment, payment,
    classification, reversibility, secret-scan result, artifact paths) are
    carried by a receipt signed under a pinned facts key, never as bare
    caller booleans to ``evaluate_release_action``.
    """
    rootp = Path(root)
    remote = _read_remote_url(rootp)
    resolved = resolve_target_ref(rootp, target_ref)
    body = {
        "schema_version": 1,
        "kind": "AES_RELEASE_FACTS_RECEIPT",
        "remote_url_digest": hashlib.sha256(remote.encode()).hexdigest() if remote else None,
        "target_ref": resolved.get("resolved_ref") or target_ref,
        "target_commit": resolved.get("commit") or target_commit,
        "is_release_artifact": bool(is_release_artifact),
        "external_commitment": bool(external_commitment),
        "payment": bool(payment),
        "data_classification": data_classification,
        "reversibility": reversibility,
        "secret_scan_clean": bool(secret_scan_clean),
        "artifact_paths": [str(p) for p in artifact_paths],
        "read_at": read_at,
        "expires_at": expires_at,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if private_key_pem is not None:
        body = sign_object(body, private_key_pem=private_key_pem, key_id=key_id)
    return body


def verify_remote_readback(readback: Any, *, expected_ref: str,
                           expected_commit: str,
                           expected_remote_url_digest: str,
                           now: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(readback, dict):
        return {"ok": False, "errors": ["REMOTE_READBACK_MISSING"]}
    if readback.get("kind") != "AES_SIGNED_REMOTE_READBACK":
        errors.append("REMOTE_READBACK_KIND_INVALID")
    body = {k: v for k, v in signing_payload(readback).items() if k != "readback_digest"}
    if readback.get("readback_digest") != canonical_digest(body):
        errors.append("REMOTE_READBACK_DIGEST_MISMATCH")
    keys = [str(k) for k in (load_release_trust_store().get("readback_keys") or [])
            if isinstance(k, str) and k.strip()]
    if not keys:
        errors.append("REMOTE_READBACK_NO_PINNED_TRUST_KEY_FAIL_CLOSED")
    elif not any(verify_object_signature(readback, public_key_pem=pem) for pem in keys):
        errors.append("REMOTE_READBACK_SIGNATURE_INVALID_OR_MISSING")
    if not readback.get("signer"):
        errors.append("REMOTE_READBACK_SIGNER_MISSING")
    if readback.get("ref") != expected_ref:
        errors.append("REMOTE_READBACK_REF_MISMATCH")
    if readback.get("commit") != expected_commit:
        errors.append("REMOTE_READBACK_COMMIT_MISMATCH")
    if readback.get("remote_url_digest") != expected_remote_url_digest:
        errors.append("REMOTE_READBACK_DESTINATION_MISMATCH")
    exp = _parse_ts(readback.get("expires_at"))
    cur = _parse_ts(now or utcnow())
    if exp is None or cur is None or exp <= cur:
        errors.append("REMOTE_READBACK_EXPIRED_OR_NO_EXPIRY")
    if not readback.get("read_at"):
        errors.append("REMOTE_READBACK_READ_AT_MISSING")
    return {"ok": not errors, "errors": sorted(set(errors))}


def _artifact_leaks(artifact_paths: Iterable[str]) -> list[str]:
    out = []
    for p in artifact_paths or []:
        norm = str(p).replace("\\", "/").lower()
        if any(marker in norm for marker in PRIVATE_ARTIFACT_MARKERS) or norm.endswith(
                (".pem", ".key", ".pfx", ".p12")) or "/.env" in norm or norm.startswith(".env"):
            out.append(str(p))
    return sorted(set(out))


def evaluate_release_action(root: str | Path, *, target_ref: str = "",
                            target_commit: str = "",
                            target_kind: str = "PUSH",
                            grant: dict[str, Any] | None = None,
                            readback: dict[str, Any] | None = None,
                            visibility_receipt: dict[str, Any] | None = None,
                            facts_receipt: dict[str, Any] | None = None,
                            force: bool = False,
                            private_acceptance: dict[str, Any] | None = None,
                            now: str | None = None) -> dict[str, Any]:
    """Evaluate one release/push action from persisted state + pinned receipts.

    R7: trust keys and ledger/manifest baselines live in the external
    trust-anchors store; all security-relevant facts come from verified signed
    receipts / git-resolved refs; target_commit must equal the resolved ref
    commit; no caller booleans or caller trust keys are accepted.
    """
    if root is None:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_PEV3_RELEASE_GATE_RECEIPT",
            "verdict": "HOLD", "ok": False, "published": False,
            "public_release": False, "facts_digest": None,
            "resolved_target_ref": None, "resolved_target_commit": None,
            "facts": {}, "trust_store_digest": None,
            "errors": ["RELEASE_ROOT_MISSING"],
            "private_acceptance_ignored": private_acceptance is not None,
            "private_deliverable_accepted_has_zero_release_authority": True,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    rootp = Path(root)
    errors: list[str] = []
    if not rootp.exists():
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_PEV3_RELEASE_GATE_RECEIPT",
            "verdict": "HOLD", "ok": False, "published": False,
            "public_release": False, "facts_digest": None,
            "resolved_target_ref": None, "resolved_target_commit": None,
            "facts": {}, "trust_store_digest": None,
            "errors": ["RELEASE_ROOT_MISSING"],
            "private_acceptance_ignored": private_acceptance is not None,
            "private_deliverable_accepted_has_zero_release_authority": True,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    trust = load_release_trust_store()
    errors.extend(trust.get("errors") or [])
    if target_ref:
        resolved = resolve_target_ref(rootp, target_ref)
        if resolved.get("errors"):
            errors.extend(resolved["errors"])
        if not target_commit:
            errors.append("TARGET_COMMIT_MISSING")
        elif resolved.get("commit") and target_commit != resolved.get("commit"):
            errors.append("TARGET_COMMIT_DOES_NOT_MATCH_RESOLVED_REF")
    else:
        resolved = {"resolved_ref": "", "commit": "", "is_main_or_tag": False,
                    "errors": [], "resolved": False}
    facts = objective_facts_from_state(
        rootp, target_ref=target_ref, target_kind=target_kind,
        visibility_receipt=visibility_receipt, facts_receipt=facts_receipt,
        now=now)
    facts["is_main_or_tag"] = bool(resolved["is_main_or_tag"])
    fr_errs = facts.pop("_facts_receipt_errors", [])
    facts.pop("_resolved_ok", None)
    facts.pop("_resolved_ref", None)
    facts.pop("_resolved_commit", None)
    dest0 = facts.get("destination_class")
    if dest0 != "LOCAL_ONLY":
        if facts_receipt is None:
            errors.append("RELEASE_FACTS_RECEIPT_MISSING")
        else:
            errors.extend(fr_errs)
    elif facts_receipt is not None:
        errors.extend(fr_errs)
    fact_errors = validate_facts(facts)
    errors.extend(fact_errors)
    facts_digest = scope_digest_for_facts(facts)
    target_is_main_or_tag = bool(resolved["is_main_or_tag"])
    effective_target_ref = str(resolved.get("resolved_ref") or target_ref)
    effective_target_commit = str(resolved.get("commit") or target_commit)
    ignored_private_acceptance = private_acceptance is not None
    if not fact_errors and not errors:
        dest = facts["destination_class"]
        vis = facts["repository_visibility"]
        owner = facts["remote_owner"]
        aud = facts["audience"]
        external = (dest in ("EXTERNAL_PUBLIC", "THIRD_PARTY")
                    or vis == "PUBLIC" or owner == "OTHER"
                    or aud in ("PUBLIC", "THIRD_PARTY")
                    or any(bool(facts.get(f)) for f in EXTERNAL_FLAGS)
                    or target_is_main_or_tag)
        leaks = _artifact_leaks(facts.get("artifact_paths") or [])
        if leaks:
            errors.append("PUBLIC_ARTIFACT_PRIVATE_PATH_LEAK:" + ",".join(leaks[:5]))
        if facts.get("is_release_artifact") and not facts.get("secret_scan_clean"):
            errors.append("RELEASE_ARTIFACT_SECRET_SCAN_NOT_CLEAN")
        if external:
            gcheck = validate_owner_grant(
                grant, facts_digest=facts_digest, now=now,
                expected_target_ref=effective_target_ref,
                expected_target_commit=effective_target_commit,
                expected_destination_class=str(facts.get("destination_class") or ""),
                expected_subject_digest=effective_target_commit)
            if not gcheck["ok"]:
                errors.extend(gcheck["errors"])
                verdict = "ESCALATE_OWNER_GRANT_REQUIRED"
                published = False
            else:
                rb = verify_remote_readback(
                    readback, expected_ref=effective_target_ref,
                    expected_commit=effective_target_commit,
                    expected_remote_url_digest=str(facts.get("remote_url_digest") or ""),
                    now=now)
                if not rb["ok"]:
                    errors.extend(rb["errors"])
                    verdict = "HOLD"
                    published = False
                else:
                    verdict = "ALLOW_OWNER_GRANTED_RELEASE"
                    published = True
        elif dest == "OWNER_PRIVATE_REMOTE" and vis == "PRIVATE" and owner == "OWNER" and aud == "OWNER_ONLY":
            if facts.get("is_main_or_tag") or target_is_main_or_tag:
                errors.append("PRIVATE_REMOTE_MAIN_OR_TAG_REQUIRES_OWNER_GRANT")
                verdict = "ESCALATE_OWNER_GRANT_REQUIRED"
                published = False
            elif force:
                errors.append("FORCE_PUSH_FORBIDDEN")
                verdict = "HOLD"
                published = False
            elif not facts.get("secret_scan_clean"):
                errors.append("SECRET_SCAN_NOT_CLEAN")
                verdict = "HOLD"
                published = False
            else:
                rb = verify_remote_readback(
                    readback, expected_ref=effective_target_ref,
                    expected_commit=effective_target_commit,
                    expected_remote_url_digest=str(facts.get("remote_url_digest") or ""),
                    now=now)
                if not rb["ok"]:
                    errors.extend(rb["errors"])
                    verdict = "HOLD"
                    published = False
                else:
                    verdict = "ALLOW_AUTO_PRIVATE_REMOTE"
                    published = True
        elif dest == "LOCAL_ONLY" and vis in ("PRIVATE", "UNKNOWN") and owner in ("OWNER", "UNKNOWN"):
            verdict = "ALLOW_LOCAL"
            published = False
        else:
            verdict = "HOLD"
            errors.append("RELEASE_FACTS_INCONSISTENT")
            published = False
    else:
        verdict = "HOLD"
        published = False
    if errors and verdict in ("ALLOW_LOCAL", "ALLOW_AUTO_PRIVATE_REMOTE",
                              "ALLOW_OWNER_GRANTED_RELEASE"):
        verdict = "HOLD"
        published = False
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_PEV3_RELEASE_GATE_RECEIPT",
        "verdict": verdict,
        "ok": verdict in ("ALLOW_LOCAL", "ALLOW_AUTO_PRIVATE_REMOTE", "ALLOW_OWNER_GRANTED_RELEASE"),
        "published": bool(published),
        "public_release": bool(published and verdict == "ALLOW_OWNER_GRANTED_RELEASE"),
        "facts_digest": facts_digest,
        "resolved_target_ref": effective_target_ref,
        "resolved_target_commit": effective_target_commit,
        "facts": facts,
        "trust_store_digest": trust.get("digest"),
        "errors": sorted(set(errors)),
        "private_acceptance_ignored": ignored_private_acceptance,
        "private_deliverable_accepted_has_zero_release_authority": True,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def qualify_storyforge_boundary(evidence_docs: Iterable[dict[str, Any] | str | Path]) -> dict[str, Any]:
    """Qualify the StoryForge boundary claim from actual persisted evidence.

    No evidence -> UNVERIFIED_CLAIM (not proof of crossing).  Only explicit
    POST_BOUNDARY_EVENT evidence yields POST_BOUNDARY_EVENT (and blocks egress).
    """
    found_post = []
    checked = 0
    for item in evidence_docs or []:
        checked += 1
        doc: Any = item
        if isinstance(item, (str, Path)):
            p = Path(item)
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                try:
                    txt = p.read_text(encoding="utf-8", errors="replace")
                except Exception:  # noqa: BLE001
                    continue
                if "POST_BOUNDARY_EVENT" in txt:
                    found_post.append(str(p))
                continue
        if isinstance(doc, dict):
            txt = canonical_json(doc)
            if doc.get("event") == "POST_BOUNDARY_EVENT" or doc.get("post_boundary_event") is True \
                    or "POST_BOUNDARY_EVENT" in txt:
                found_post.append(str(doc.get("evidence_ref") or doc.get("source") or "doc"))
            if doc.get("storyforge_boundary") == "CROSSED" and doc.get("verified") is True:
                found_post.append(str(doc.get("evidence_ref") or "doc"))
    if found_post:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_STORYFORGE_BOUNDARY_QUALIFICATION",
            "status": "POST_BOUNDARY_EVENT",
            "evidence": sorted(set(found_post)),
            "egress_allowed": False,
            "required_action": "STOP_NEW_EGRESS_PRESERVE_EVIDENCE_REMEDIATION_TICKET",
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_STORYFORGE_BOUNDARY_QUALIFICATION",
        "status": "UNVERIFIED_CLAIM",
        "evidence_docs_checked": checked,
        "evidence": [],
        "egress_allowed": False,
        "note": "No local StoryForge release/gate evidence; not proven crossed; external actions still require release gate.",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def post_boundary_gate(qualification: dict[str, Any]) -> dict[str, Any]:
    status = (qualification or {}).get("status")
    if status == "POST_BOUNDARY_EVENT":
        return {"egress_blocked": True, "action": "STOP_ALL_EGRESS_REMEDIATE_LOCALLY",
                "reason": "POST_BOUNDARY_EVENT_UNRESOLVED", "claim_ceiling": CLAIM_CEILING}
    return {"egress_blocked": False, "action": "NORMAL_RELEASE_GATE_ONLY",
            "reason": "UNVERIFIED_CLAIM_NOT_PROOF_OF_CROSSING", "claim_ceiling": CLAIM_CEILING}


__all__ = [
    "ENUMS", "REQUIRED_FACTS", "canonical_digest", "evaluate_release_action",
    "make_owner_grant", "make_readback_receipt", "objective_facts_from_state",
    "make_visibility_receipt", "scope_digest_for_facts",
    "post_boundary_gate", "qualify_storyforge_boundary", "validate_facts",
    "validate_owner_grant", "verify_remote_readback",
]
