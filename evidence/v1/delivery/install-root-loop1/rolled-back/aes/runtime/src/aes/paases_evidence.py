"""Validation of PA-ASES candidate assurance/delivery receipts (R2-P7)."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from . import evidence
from .control_ledger import canonical_digest, is_hex64, require_hex64, safe_write_json
from .orchestration import AESError, _scope_overlap

TRUSTED_ASSURANCE_RAW_ENV = "AES_ASSURANCE_RAW_ROOT"
_EVIDENCE_DIMENSIONS = ("semantic_alignment", "independence", "challenge")
_EVIDENCE_FAILURE_STATES = {
    "false", "0", "no", "none", "null",
    "not_performed", "not performed", "never_performed",
    "failed", "fail", "failure", "error",
    "vacuous", "vacuous_challenge", "vacuous_query",
    "missing", "unknown", "insufficient", "not_assessed", "not assessed",
    "blocked", "invalid", "invalid_or_unbound", "unbound", "unverified",
    "not_run", "not run",
    "one_origin", "single_origin", "same_origin", "same_origin_only",
    "no_valid_support", "no_independent_support", "not_independent",
    "invalid_or_missing",
}
_EVIDENCE_STATUS_SUFFIXES = {
    "status", "state", "ok", "passed", "pass", "result", "verdict",
    "outcome", "verified", "evidence", "alignment", "check",
}


def _load(obj, base_dir: Path | None = None) -> tuple[dict, Path | None]:
    if isinstance(obj, (str, Path)):
        p = Path(obj).resolve()
        if not p.is_file():
            raise AESError("FILE_MISSING", f"receipt 不存在：{p}")
        try:
            return json.loads(p.read_text(encoding="utf-8-sig")), p.parent
        except Exception as exc:  # noqa: BLE001
            raise AESError("RECEIPT_INVALID", f"receipt JSON 無效：{exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("RECEIPT_INVALID", "receipt 必須是物件或檔案")
    return obj, base_dir


def _safe_rel_file(base: Path, ref: str) -> Path:
    if not isinstance(ref, str) or not ref.strip():
        raise AESError("RECEIPT_INVALID", "路徑引用必須是非空字串")
    p = Path(ref.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or ":" in ref:
        raise AESError("RECEIPT_INVALID", f"不安全路徑：{ref!r}")
    target = (base / p).resolve()
    try:
        target.relative_to(base.resolve())
    except ValueError as exc:
        raise AESError("RECEIPT_INVALID", f"路徑越界：{ref!r}") from exc
    if not target.is_file():
        raise AESError("RECEIPT_INVALID", f"引用檔案不存在：{ref}")
    return target


def _strict_rel_file(root: Path, ref: str) -> Path:
    """Resolve a strict raw reference without following symlinks or escaping root."""
    if not isinstance(ref, str) or not ref.strip():
        raise AESError("ASSURE_RECEIPT_INVALID", "strict raw_ref 必須是非空字串")
    if "\\" in ref or ":" in ref or ref.startswith("/") or ref.startswith("~"):
        raise AESError("ASSURE_RECEIPT_INVALID", f"不安全 strict raw_ref：{ref!r}")
    rel = Path(ref)
    if rel.is_absolute() or any(part in ("", ".", "..") for part in rel.parts):
        raise AESError("ASSURE_RECEIPT_INVALID", f"不安全 strict raw_ref：{ref!r}")
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict raw_ref 不得為 symlink：{ref!r}")
        if not cur.exists():
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict raw_ref 不存在：{ref!r}")
    try:
        resolved = cur.resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, ValueError) as exc:
        raise AESError("ASSURE_RECEIPT_INVALID", f"strict raw_ref 路徑越界：{ref!r}") from exc
    if resolved.is_symlink() or not resolved.is_file():
        raise AESError("ASSURE_RECEIPT_INVALID", f"strict raw_ref 不是一般檔案：{ref!r}")
    return resolved


def _resolve_strict_raw_root(raw_root: str | Path | None) -> Path:
    candidate = raw_root
    if candidate is None:
        env = os.environ.get(TRUSTED_ASSURANCE_RAW_ENV, "").strip()
        if env:
            candidate = env
    if candidate is None:
        raise AESError(
            "ASSURE_RECEIPT_INVALID",
            f"strict 模式必須提供明確 trusted raw_root（參數或 {TRUSTED_ASSURANCE_RAW_ENV}）；"
            "不得 fallback 到 receipt/群組目錄",
        )
    p = Path(candidate)
    try:
        if p.is_symlink() or not p.is_dir():
            raise AESError("ASSURE_RECEIPT_INVALID", "strict trusted raw_root 不得為 symlink 且必須是目錄")
        root = p.resolve(strict=True)
    except AESError:
        raise
    except OSError as exc:
        raise AESError("ASSURE_RECEIPT_INVALID", f"strict raw_root 無效：{exc}") from exc
    if not root.is_dir():
        raise AESError("ASSURE_RECEIPT_INVALID", "strict raw_root 不存在或不是目錄")
    return root


def _evidence_key_is_status(key: str) -> bool:
    k = key.casefold().replace("-", "_")
    if k in _EVIDENCE_DIMENSIONS:
        return True
    for dim in _EVIDENCE_DIMENSIONS:
        if k.startswith(dim + "_"):
            return k[len(dim) + 1:] in _EVIDENCE_STATUS_SUFFIXES
        if k.endswith("_" + dim):
            return k[:-(len(dim) + 1)] in _EVIDENCE_STATUS_SUFFIXES
    return False


def _evidence_value_failed(value) -> bool:
    if value is None or value is False:
        return True
    if value is True:
        return False
    if isinstance(value, str):
        norm = " ".join(value.strip().casefold().replace("-", "_").split())
        return (not norm) or norm in _EVIDENCE_FAILURE_STATES
    if isinstance(value, list):
        return any(_evidence_value_failed(v) for v in value)
    if isinstance(value, dict):
        # A dict shaped like an evidence axis/result is checked by its explicit
        # status/boolean fields rather than trusting a structural wrapper only.
        for raw_key, val in value.items():
            if not isinstance(raw_key, str):
                continue
            key = raw_key.casefold().replace("-", "_")
            if key in ("passed", "ok", "aligned", "performed", "verified"):
                if val is not True:
                    return True
            elif key == "vacuous":
                if val is True:
                    return True
            elif key in ("status", "state", "result", "outcome", "verdict"):
                if _evidence_value_failed(val):
                    return True
            elif key in ("independent_support_count", "independent_support_origins",
                         "independent_count", "origin_count"):
                if isinstance(val, bool) or not isinstance(val, int) or val < 2:
                    return True
            elif key == "independent_check":
                if val is False:
                    return True
        triggered = any(value.get(k) is True for k in
                        ("triggered", "required", "challenge_required"))
        if triggered and value.get("ran") is not True:
            return True
        return False
    return False


def _check_evidence_statuses(doc: dict, *, strict: bool) -> None:
    if not strict:
        return

    def walk(obj, where: str):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if isinstance(key, str) and _evidence_key_is_status(key):
                    if _evidence_value_failed(value):
                        raise AESError(
                            "ASSURE_RECEIPT_INVALID",
                            f"strict evidence 狀態未通過：{where}.{key}={value!r}",
                        )
                walk(value, f"{where}.{key}")
        elif isinstance(obj, list):
            for idx, item in enumerate(obj):
                walk(item, f"{where}[{idx}]")

    walk(doc, "receipt")


def validate_assure_receipt(receipt, *, raw_root: str | Path | None = None,
                            expected_subject_digest: str | None = None,
                            expected_exact_ids: list[str] | tuple[str, ...] | None = None,
                            strict: bool = False) -> dict:
    doc, base = _load(receipt)
    if doc.get("kind") != "PAASES_ASSURANCE_RECORD":
        raise AESError("ASSURE_RECEIPT_INVALID", "不是 PAASES_ASSURANCE_RECORD")
    if doc.get("verdict") != "PASS" or doc.get("failures") or doc.get("problems"):
        raise AESError("ASSURE_RECEIPT_INVALID", "assure verdict 非 PASS 或有 failures/problems")
    subject_digest = doc.get("subject_tree_digest")
    require_hex64(subject_digest, "ASSURE_RECEIPT_INVALID", "subject_tree_digest")
    if expected_subject_digest is not None and subject_digest != expected_subject_digest:
        raise AESError("ASSURE_RECEIPT_INVALID", "subject_tree_digest 不符")
    exact = doc.get("exact_set")
    if not isinstance(exact, list) or not exact or len(set(exact)) != len(exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "exact_set 非空且唯一")
    if any(not isinstance(cid, str) or not cid.strip() for cid in exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "exact_set 必須是非空字串陣列")
    expected_ids = None
    if expected_exact_ids is not None:
        if not isinstance(expected_exact_ids, (list, tuple, set)):
            raise AESError("ASSURE_RECEIPT_INVALID", "expected_exact_ids 必須是 ID 陣列")
        expected_ids = list(expected_exact_ids)
        if (not expected_ids
                or any(not isinstance(cid, str) or not cid.strip() for cid in expected_ids)
                or len(set(expected_ids)) != len(expected_ids)):
            raise AESError("ASSURE_RECEIPT_INVALID",
                           "expected_exact_ids 必須是非空、唯一、非空字串陣列")
        if len(exact) != len(expected_ids) or set(exact) != set(expected_ids):
            raise AESError("ASSURE_RECEIPT_INVALID",
                           "receipt.exact_set 與 trusted expected_exact_ids 不完全相等")
    cases = doc.get("cases")
    if not isinstance(cases, list) or len(cases) != len(exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "cases 數量與 exact_set 不符")
    by_id = {}
    for idx, c in enumerate(cases):
        if not isinstance(c, dict) or c.get("case_id") not in exact:
            raise AESError("ASSURE_RECEIPT_INVALID", "case 不屬於 exact_set")
        cid = c.get("case_id")
        if cid in by_id:
            raise AESError("ASSURE_RECEIPT_INVALID", f"case 重複：{cid!r}")
        if c.get("exit") != 0:
            raise AESError("ASSURE_RECEIPT_INVALID", f"{cid} exit != 0")
        by_id[cid] = c
        _check_evidence_statuses(c, strict=strict)
    if set(by_id) != set(exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "cases 未完整覆蓋 exact_set")
    _check_evidence_statuses(doc, strict=strict)
    if strict and expected_subject_digest is None:
        raise AESError("ASSURE_RECEIPT_INVALID", "strict 模式必須提供 expected_subject_digest（trusted expected subject）")
    if strict and expected_ids is None:
        raise AESError("ASSURE_RECEIPT_INVALID",
                       "strict 模式必須提供 expected_exact_ids（trusted expected IDs）")
    if strict:
        root = _resolve_strict_raw_root(raw_root)
    else:
        root = Path(raw_root).resolve() if raw_root is not None else (base or Path.cwd())
    for cid in exact:
        c = by_id[cid]
        raw_ref = c.get("raw_ref")
        if strict and not (isinstance(raw_ref, str) and raw_ref.strip()):
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} 必須提供 raw_ref")
        if strict and not (isinstance(c.get("raw_sha256"), str) and is_hex64(c["raw_sha256"])):
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} 必須提供 raw_sha256（64 hex）")
        if raw_ref:
            if strict:
                p = _strict_rel_file(root, raw_ref)
            else:
                p = _safe_rel_file(root, raw_ref)
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if c.get("raw_sha256") and c["raw_sha256"] != digest:
                raise AESError("ASSURE_RECEIPT_INVALID", f"{cid} raw_sha256 不符")
            if strict and c["raw_sha256"] != digest:
                raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} raw_sha256 不符")
    return {"ok": True, "kind": "PAASES_ASSURANCE_RECORD", "verdict": "PASS",
            "subject_tree_digest": subject_digest, "exact_set": exact,
            "expected_exact_ids": expected_ids,
            "case_count": len(exact), "strict": bool(strict), "receipt": doc}


def validate_install_receipt(receipt, *, base_dir: str | Path | None = None,
                             expected_dist_digest: str | None = None) -> dict:
    doc, base = _load(receipt, Path(base_dir) if base_dir else None)
    if doc.get("kind") != "PAASES_INSTALL_RECEIPT":
        raise AESError("INSTALL_RECEIPT_INVALID", "不是 PAASES_INSTALL_RECEIPT")
    dist_digest = doc.get("dist_digest")
    require_hex64(dist_digest, "INSTALL_RECEIPT_INVALID", "dist_digest")
    if expected_dist_digest is not None and dist_digest != expected_dist_digest:
        raise AESError("INSTALL_RECEIPT_INVALID", "dist_digest 不符")
    readback = doc.get("readback")
    if not isinstance(readback, list) or not readback or any(not isinstance(r, dict) or r.get("ok") is not True for r in readback):
        raise AESError("INSTALL_RECEIPT_INVALID", "readback 必須全 ok")
    if doc.get("file_count") != len(readback):
        raise AESError("INSTALL_RECEIPT_INVALID", "file_count 與 readback 不符")
    if not isinstance(doc.get("version"), str) or not doc["version"].strip():
        raise AESError("INSTALL_RECEIPT_INVALID", "version 必須非空")
    if doc.get("receipt_digest"):
        body = {k: v for k, v in doc.items() if k != "receipt_digest"}
        if doc["receipt_digest"] != canonical_digest(body):
            raise AESError("INSTALL_RECEIPT_INVALID", "receipt_digest 不符")
    return {"ok": True, "kind": "PAASES_INSTALL_RECEIPT", "version": doc["version"],
            "dist_digest": dist_digest, "file_count": len(readback)}


def verify_integration_manifest(manifest_path: str | Path, run_dir: str | Path) -> dict:
    mv = evidence.verify_manifest(manifest_path, run_dir)
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    return {"ok": mv["ok"], "kind": "AESIntegrationEvidenceManifest",
            "format": "AES_DELIVERY_MANIFEST", "manifest_sha256": evidence.sha256_file(Path(manifest_path)),
            "file_count": manifest.get("file_count"), "verification": mv}


def build_integration_manifest(run_dir: str | Path, out: str | Path,
                               exclude: list[str] | None = None) -> dict:
    rec = evidence.build_manifest(run_dir, out, exclude=exclude or [])
    mv = evidence.verify_manifest(out, run_dir)
    receipt = {
        "schema_version": 1,
        "kind": "AESIntegrationEvidenceManifest",
        "ok": bool(rec.get("ok") and mv.get("ok")),
        "manifest_ref": Path(out).name,
        "manifest_sha256": rec.get("manifest_sha256"),
        "file_count": rec.get("file_count"),
        "total_bytes": rec.get("total_bytes"),
        "verification": mv,
        "scope": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    return receipt
