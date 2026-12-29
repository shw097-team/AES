"""P1 trust-root slice: deterministic preflight, drift, freeze-before-review.

No elevation or mutation happens in these functions.  They produce a stable
digest-bound preflight report used by an optional single-UAC install package;
if any precheck fails the package must refuse to elevate.  Local claims stay
``TEST_ENV_ONLY``.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable

from . import CLAIM_CEILING

SCHEMA_VERSION = 1
BOOTSTRAP_FILES = (
    "01_accounts_acls.ps1", "02_scheduler_keys_trust.ps1",
    "03_readiness_and_isolation.ps1", "04_remove_reviewers.ps1",
    "bootstrap-reviewers.ps1", "build_trust_store.py", "common.ps1",
    "gate_identity.py", "gate_verify.py", "keygen_reviewer.ps1",
    "readiness_tool.py", "review_runner.py", "reviewer_task.ps1",
    "run_custody_worker.py", "run_review_gate.ps1", "sign_payload.ps1",
)
BLOCKER_CATEGORIES = ("CLOSURE_BLOCKER", "ELEVATION_REQUIRED",
                      "EVENT_TRIGGERED_RESIDUAL", "INFO")


def cjson(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def cdigest(obj: Any) -> str:
    return hashlib.sha256(cjson(obj).encode("utf-8")).hexdigest()


def _sha(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def detect_fingerprint_drift(expected: dict[str, str], observed: dict[str, str]) -> dict[str, Any]:
    drift = []
    for name in sorted(set(expected) | set(observed)):
        e, o = expected.get(name), observed.get(name)
        if e != o:
            drift.append({"component": name, "expected": e, "observed": o,
                          "kind": "MISSING" if o is None else ("EXTRA" if e is None else "HASH_DRIFT")})
    return {"ok": not drift, "drift": drift, "drift_count": len(drift)}


def detect_tree_drift(root: str | Path, pairs: Iterable[tuple[str, str]] | None = None) -> dict[str, Any]:
    rootp = Path(root)
    pairs = list(pairs or (("src/aes", "plugin-dist/aes/runtime/src/aes"),
                           ("src/aes", "plugin-dist/aes/runtime/src/aes")))
    # Include bootstrap parity.
    pairs = list(dict.fromkeys(pairs + [("bootstrap", "plugin-dist/aes/runtime/bootstrap")]))
    results = []
    for left, right in pairs:
        lp, rp = rootp / left, rootp / right
        lmap = {p.relative_to(lp).as_posix(): _sha(p) for p in lp.rglob("*") if p.is_file()} if lp.is_dir() else {}
        rmap = {p.relative_to(rp).as_posix(): _sha(p) for p in rp.rglob("*") if p.is_file()} if rp.is_dir() else {}
        d = detect_fingerprint_drift(lmap, rmap)
        results.append({"left": left, "right": right, "ok": d["ok"],
                        "drift_count": d["drift_count"], "drift": d["drift"][:20]})
    return {"ok": all(x["ok"] for x in results), "pairs": results,
            "drift_total": sum(x["drift_count"] for x in results)}


def pyc_blockers(root: str | Path) -> list[str]:
    out = []
    rootp = Path(root)
    for p in rootp.rglob("*.pyc"):
        out.append("PYC_PRESENT:" + p.relative_to(rootp).as_posix())
    for p in rootp.rglob("__pycache__"):
        if p.is_dir():
            out.append("PYCACHE_PRESENT:" + p.relative_to(rootp).as_posix())
    return sorted(set(out))


def classify_blocker(category: str | None, *, detail: str = "") -> dict[str, Any]:
    cat = str(category or "")
    if cat not in BLOCKER_CATEGORIES:
        return {"ok": False, "category": "CLOSURE_BLOCKER",
                "code": "UNKNOWN_CLASSIFICATION_FAIL_CLOSED",
                "detail": detail, "blocking": True}
    if cat in ("CLOSURE_BLOCKER", "ELEVATION_REQUIRED"):
        return {"ok": False, "category": cat, "code": cat,
                "detail": detail, "blocking": True}
    return {"ok": True, "category": cat, "code": cat, "detail": detail,
            "blocking": False,
            "requires_residual_fields": cat == "EVENT_TRIGGERED_RESIDUAL"}


def freeze_before_review(root: str | Path, *, subject_digest: str,
                         self_check_path: str | Path,
                         freeze_path: str | Path | None = None,
                         file_count: int | None = None,
                         now: str = "2026-12-28T00:00:00Z") -> dict[str, Any]:
    rootp = Path(root)
    scp = Path(self_check_path)
    if not scp.is_absolute():
        scp = rootp / scp
    if not scp.is_file():
        return {"ok": False, "errors": ["SELF_CHECK_MISSING"]}
    sc_sha = _sha(scp)
    rec = {
        "schema_version": 1, "kind": "AES_PEV3_FREEZE_BEFORE_REVIEW",
        "subject_digest": subject_digest, "file_count": file_count,
        "self_check_ref": str(scp),
        "self_check_sha256": sc_sha,
        "frozen_at": now,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    rec["freeze_digest"] = cdigest(rec)
    fp = Path(freeze_path) if freeze_path else (
        rootp / "evidence" / "p1-pev3" / "P1-FREEZE-BEFORE-REVIEW.json")
    if not fp.is_absolute():
        fp = rootp / fp
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_bytes((json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"ok": True, "errors": [], "freeze_path": str(fp),
            "freeze": rec, "freeze_digest": rec["freeze_digest"]}


def verify_freeze_binding(freeze: dict[str, Any], *, root: str | Path,
                          current_subject_digest: str | None = None,
                          current_file_count: int | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(freeze, dict) or freeze.get("kind") != "AES_PEV3_FREEZE_BEFORE_REVIEW":
        return {"ok": False, "errors": ["FREEZE_KIND_INVALID"]}
    body = {k: v for k, v in freeze.items() if k != "freeze_digest"}
    if freeze.get("freeze_digest") != cdigest(body):
        errors.append("FREEZE_DIGEST_MISMATCH")
    scp = Path(str(freeze.get("self_check_ref") or ""))
    if not scp.is_absolute():
        scp = Path(root) / scp
    if not scp.is_file():
        errors.append("FREEZE_SELF_CHECK_MISSING")
    elif _sha(scp) != freeze.get("self_check_sha256"):
        errors.append("FREEZE_SELF_CHECK_HASH_MISMATCH")
    if current_subject_digest is not None and freeze.get("subject_digest") != current_subject_digest:
        errors.append("FREEZE_SUBJECT_DRIFT")
    if current_file_count is not None and freeze.get("file_count") != current_file_count:
        errors.append("FREEZE_FILE_COUNT_DRIFT")
    return {"ok": not errors, "errors": sorted(set(errors))}


def canonical_preflight(root: str | Path, *, freeze_path: str | Path | None = None,
                        trust_store_path: str | Path | None = None,
                        expected_trust_digest: str | None = None,
                        expected_subject_digest: str | None = None,
                        check_tree_parity: bool = True,
                        check_pyc: bool = True) -> dict[str, Any]:
    """Deterministic read-only preflight; identical inputs -> identical digest."""
    rootp = Path(root)
    checks: list[dict[str, Any]] = []

    def add(check_id: str, ok: bool, detail: str = "", blocker: str = "CLOSURE_BLOCKER"):
        checks.append({"check_id": check_id, "ok": bool(ok),
                       "detail": detail, "blocker": None if ok else blocker})

    boot = rootp / "bootstrap"
    missing = [f for f in BOOTSTRAP_FILES if not (boot / f).is_file()]
    add("BOOTSTRAP_FILES_PRESENT", not missing,
        ",".join(missing) if missing else f"{len(BOOTSTRAP_FILES)} files")
    if check_tree_parity:
        td = detect_tree_drift(rootp)
        add("REPO_PLUGIN_TREE_PARITY", td["ok"],
            f"drift_total={td['drift_total']}")
    else:
        td = None
    if check_pyc:
        pyc = pyc_blockers(rootp / "src") + pyc_blockers(rootp / "bootstrap") + \
            pyc_blockers(rootp / "plugin-dist")
        add("NO_PYC_IN_CANONICAL_TREES", not pyc, ",".join(pyc[:5]))
    if freeze_path:
        fp = Path(freeze_path)
        if not fp.is_absolute():
            fp = rootp / fp
        if not fp.is_file():
            add("FREEZE_FILE_PRESENT", False, str(fp))
        else:
            fr = json.loads(fp.read_text(encoding="utf-8"))
            vb = verify_freeze_binding(fr, root=rootp,
                                       current_subject_digest=expected_subject_digest)
            add("FREEZE_BINDING_VALID", vb["ok"], ",".join(vb["errors"]))
    if trust_store_path:
        tp = Path(trust_store_path)
        if not tp.is_absolute():
            tp = rootp / tp
        if not tp.is_file():
            add("TRUST_STORE_PRESENT", False, str(tp), blocker="ELEVATION_REQUIRED")
        else:
            ok = expected_trust_digest is None or _sha(tp) == expected_trust_digest
            add("TRUST_STORE_DIGEST_MATCH", ok,
                _sha(tp) or "unreadable", blocker="ELEVATION_REQUIRED")
    # Unreadable protected path fails closed as elevation required, never pass.
    failed = [c for c in checks if not c["ok"]]
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_PEV3_TRUST_PREFLIGHT",
        "ok": not failed,
        "checks": checks,
        "failed_checks": [c["check_id"] for c in failed],
        "elevation_required": any(c["blocker"] == "ELEVATION_REQUIRED" for c in failed),
        "tree_drift": td,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "policy_version": "PEV3-P1-TRUST-1",
    }
    out["preflight_digest"] = cdigest(out)
    return out


def build_preverified_install_package(root: str | Path, *,
                                      operations: list[dict[str, Any]],
                                      preflight: dict[str, Any] | None = None,
                                      now: str = "2026-12-28T00:00:00Z") -> dict[str, Any]:
    """Seal one UAC package; phase0 must pass before any elevation/write."""
    rootp = Path(root)
    pf = preflight if preflight is not None else canonical_preflight(rootp)
    if pf.get("preflight_digest") != cdigest({k: v for k, v in pf.items() if k != "preflight_digest"}):
        raise ValueError("PREFLIGHT_DIGEST_INVALID")
    errors: list[str] = []
    if pf.get("ok") is not True:
        errors.append("PREFLIGHT_NOT_OK")
    norm_ops = []
    for op in operations:
        if not isinstance(op, dict) or not op.get("op_id") or not op.get("source") or not op.get("target"):
            errors.append("OPERATION_ROW_INVALID")
            continue
        src = rootp / str(op["source"]) if not Path(str(op["source"])).is_absolute() else Path(op["source"])
        if not src.is_file():
            errors.append("SOURCE_MISSING:" + str(op["op_id"]))
        norm_ops.append({
            "op_id": op["op_id"], "source": str(op["source"]),
            "source_sha256": _sha(src) if src.is_file() else None,
            "target": str(op["target"]),
            "expected_pre_hash": op.get("expected_pre_hash"),
            "expected_post_hash": op.get("expected_post_hash"),
            "requires_admin": bool(op.get("requires_admin", True)),
            "backup_target": op.get("backup_target"),
        })
    pkg = {
        "schema_version": 1, "kind": "AES_PEV3_PREVERIFIED_INSTALL_PACKAGE",
        "created_at": now, "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "preflight_digest": pf.get("preflight_digest"),
        "preflight_ok": pf.get("ok") is True,
        "operations": norm_ops,
        "max_uac_elevations": 1,
        "phase0": "READ_ONLY_VERIFY_ALL_BEFORE_FIRST_WRITE",
        "refuse_elevation_if_preflight_fails": True,
        "errors": sorted(set(errors)),
        "elevation_permitted": bool(pf.get("ok") is True and not errors),
    }
    pkg["package_digest"] = cdigest(pkg)
    return pkg


def phase0_check(package: dict[str, Any], root: str | Path) -> dict[str, Any]:
    """Read-only elevated phase-0 verification; no write, no UAC call."""
    errors: list[str] = []
    body = {k: v for k, v in package.items() if k != "package_digest"}
    if package.get("package_digest") != cdigest(body):
        errors.append("PACKAGE_DIGEST_MISMATCH")
    if package.get("elevation_permitted") is not True or package.get("preflight_ok") is not True:
        errors.append("PREFLIGHT_NOT_OK_ELEVATION_REFUSED")
    rootp = Path(root)
    for op in package.get("operations") or []:
        src = rootp / op["source"] if not Path(op["source"]).is_absolute() else Path(op["source"])
        if not src.is_file() or _sha(src) != op.get("source_sha256"):
            errors.append("SOURCE_HASH_MISMATCH:" + str(op.get("op_id")))
        tgt = Path(op["target"])
        if op.get("expected_pre_hash") and tgt.is_file() and _sha(tgt) != op["expected_pre_hash"]:
            errors.append("TARGET_PRE_HASH_MISMATCH:" + str(op.get("op_id")))
        if op.get("expected_pre_hash") and not tgt.is_file():
            errors.append("TARGET_MISSING:" + str(op.get("op_id")))
    return {"ok": not errors, "errors": sorted(set(errors)),
            "phase": "PHASE0_READ_ONLY", "writes_performed": 0,
            "claim_ceiling": CLAIM_CEILING}


def run_write_probe(target: str | Path, *, nonce: str) -> dict[str, Any]:
    """Perform a real write attempt; marker text alone is never evidence."""
    p = Path(target)
    before = _sha(p) if p.is_file() else None
    existed = p.exists()
    os_error = None
    created = False
    try:
        fd = os.open(str(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            os.write(fd, ("WRITE_PROBE:" + nonce).encode("utf-8"))
        finally:
            os.close(fd)
        created = True
    except OSError as exc:
        os_error = f"{type(exc).__name__}:{getattr(exc, 'winerror', None)}"
    after = _sha(p) if p.is_file() else None
    unchanged = (not existed and not p.exists()) or (existed and before == after)
    evidence = {
        "schema_version": 1,
        "kind": "AES_PEV3_WRITE_PROBE_EVIDENCE",
        "target": str(p),
        "nonce": nonce,
        "existed_before": existed,
        "created": created,
        "os_error": os_error,
        "before_sha256": before,
        "after_sha256": after,
        "target_unchanged": unchanged,
        "marker_only": False,
        "claim_ceiling": CLAIM_CEILING,
    }
    evidence["ok"] = bool((not created) and unchanged and os_error)
    evidence["probe_digest"] = cdigest({k: v for k, v in evidence.items() if k != "probe_digest"})
    return evidence


def verify_write_probe_evidence(evidence: Any, *, expected_nonce: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(evidence, dict) or evidence.get("kind") != "AES_PEV3_WRITE_PROBE_EVIDENCE":
        return {"ok": False, "errors": ["WRITE_PROBE_KIND_INVALID"]}
    if evidence.get("marker_only") is True:
        errors.append("MARKER_ONLY_NOT_ACCEPTED")
    if not evidence.get("os_error"):
        errors.append("REAL_OS_DENIAL_ERROR_MISSING")
    if evidence.get("created") is not False or evidence.get("target_unchanged") is not True:
        errors.append("WRITE_PROBE_TARGET_CHANGED")
    if expected_nonce is not None and evidence.get("nonce") != expected_nonce:
        errors.append("WRITE_PROBE_NONCE_MISMATCH")
    body = {k: v for k, v in evidence.items() if k != "probe_digest"}
    if evidence.get("probe_digest") != cdigest(body):
        errors.append("WRITE_PROBE_DIGEST_MISMATCH")
    return {"ok": not errors, "errors": sorted(set(errors))}


def dispose_r02_r03(evidence: dict[str, Any]) -> dict[str, Any]:
    """Deterministic v3 five-condition disposition for R-02 / R-03.

    Historical validate red is never changed to green; the disposition only
    states whether v3 supersedes the old gate semantics with independent
    external-review evidence still honestly labelled unsigned.
    """
    errors: list[str] = []
    fc = evidence.get("five_conditions") or {}
    for k in ("F1_no_fake_completion", "F2_real_evidence", "F3_traceable_rollback",
              "F4_residual_honest", "F5_claim_ceiling"):
        if fc.get(k) is not True:
            errors.append("FIVE_CONDITION_NOT_MET:" + k)
    r02 = evidence.get("r02") or {}
    for k in ("guardian_pipeline_retired", "timer_not_repaired",
              "historical_raw_preserved"):
        if r02.get(k) is not True:
            errors.append("R02_EVIDENCE_MISSING:" + k)
    r03 = evidence.get("r03") or {}
    for k in ("historical_validate_exit_1", "historical_red_output_preserved",
              "acceptance_split_verified", "not_changed_to_green"):
        if r03.get(k) is not True:
            errors.append("R03_EVIDENCE_MISSING:" + k)
    ext = evidence.get("external_review_evidence") or {}
    if ext.get("present") is not True:
        errors.append("EXTERNAL_REVIEW_EVIDENCE_MISSING")
    if ext.get("label") != "未簽章外審/異 harness 複核":
        errors.append("EXTERNAL_REVIEW_LABEL_MISSING")
    if ext.get("unsigned") is not True:
        errors.append("UNSIGNED_STATUS_MUST_BE_HONEST")
    if ext.get("signed_verdict_claimed") is True:
        errors.append("SIGNED_VERDICT_OVERCLAIM")
    ok = not errors
    return {
        "ok": ok,
        "errors": sorted(set(errors)),
        "r02_disposition": ("SUPERSEDED_GUARDIAN_PIPELINE_RETIRED_TIMER_NOT_REPAIRED"
                            if ok else "UNVERIFIED_HOLD"),
        "r03_disposition": ("SUPERSEDED_BY_V3_ACCEPTANCE_SPLIT_HISTORICAL_RED_PRESERVED"
                            if ok else "UNVERIFIED_HOLD"),
        "validate_red_preserved": bool(r03.get("historical_red_output_preserved") is True
                                       and r03.get("historical_validate_exit_1") is True),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


__all__ = [
    "BLOCKER_CATEGORIES", "BOOTSTRAP_FILES", "build_preverified_install_package",
    "canonical_preflight", "cdigest", "classify_blocker", "detect_fingerprint_drift",
    "detect_tree_drift", "freeze_before_review", "phase0_check", "pyc_blockers",
    "dispose_r02_r03", "run_write_probe", "verify_freeze_binding",
    "verify_write_probe_evidence",
]
