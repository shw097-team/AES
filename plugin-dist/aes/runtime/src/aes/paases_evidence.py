"""Validation of PA-ASES candidate assurance/delivery receipts (R2-P7)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import evidence
from .control_ledger import canonical_digest, is_hex64, require_hex64, safe_write_json
from .orchestration import AESError, _scope_overlap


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


def validate_assure_receipt(receipt, *, raw_root: str | Path | None = None,
                            expected_subject_digest: str | None = None,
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
    cases = doc.get("cases")
    if not isinstance(cases, list) or len(cases) != len(exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "cases 數量與 exact_set 不符")
    by_id = {}
    for c in cases:
        if not isinstance(c, dict) or c.get("case_id") not in exact:
            raise AESError("ASSURE_RECEIPT_INVALID", "case 不屬於 exact_set")
        if c.get("exit") != 0:
            raise AESError("ASSURE_RECEIPT_INVALID", f"{c.get('case_id')} exit != 0")
        by_id[c["case_id"]] = c
    if set(by_id) != set(exact):
        raise AESError("ASSURE_RECEIPT_INVALID", "cases 未完整覆蓋 exact_set")
    if strict and expected_subject_digest is None:
        raise AESError("ASSURE_RECEIPT_INVALID", "strict 模式必須提供 expected_subject_digest（trusted expected subject）")
    root = Path(raw_root).resolve() if raw_root is not None else (base or Path.cwd())
    for cid in exact:
        c = by_id[cid]
        raw_ref = c.get("raw_ref")
        if strict and not (isinstance(raw_ref, str) and raw_ref.strip()):
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} 必須提供 raw_ref")
        if strict and not (isinstance(c.get("raw_sha256"), str) and is_hex64(c["raw_sha256"])):
            raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} 必須提供 raw_sha256（64 hex）")
        if raw_ref:
            p = _safe_rel_file(root, raw_ref)
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if c.get("raw_sha256") and c["raw_sha256"] != digest:
                raise AESError("ASSURE_RECEIPT_INVALID", f"{cid} raw_sha256 不符")
            if strict and c["raw_sha256"] != digest:
                raise AESError("ASSURE_RECEIPT_INVALID", f"strict 模式 {cid} raw_sha256 不符")
    return {"ok": True, "kind": "PAASES_ASSURANCE_RECORD", "verdict": "PASS",
            "subject_tree_digest": subject_digest, "exact_set": exact,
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
