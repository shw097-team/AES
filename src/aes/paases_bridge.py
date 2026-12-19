"""Read-only verifier for PA-ASES Blueprint Compiler bundles (AMBP)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .orchestration import AESError, canonical_json


def verify_bundle(bundle_dir: str | Path) -> dict:
    root = Path(bundle_dir)
    bp = root / "bundle.json"
    if not bp.is_file():
        raise AESError("BUNDLE_INVALID", "缺少 bundle.json")
    try:
        bundle = json.loads(bp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("BUNDLE_INVALID", f"bundle.json 無效：{exc}") from exc
    for key in ("schema_version", "mission_id", "revision", "base_ref", "target_ref",
                "acceptance_ref", "scope_ref", "scope_state", "files", "bundle_digest"):
        if key not in bundle:
            raise AESError("BUNDLE_INVALID", f"bundle 缺少 {key}")
    if bundle["schema_version"] != 1:
        raise AESError("BUNDLE_INVALID", "schema_version 必須是 1")
    if bundle["scope_state"] not in ("OPEN", "HOLD"):
        raise AESError("BUNDLE_INVALID", "scope_state 必須是 OPEN/HOLD")
    files = bundle["files"]
    if not isinstance(files, list) or len(files) < 5:
        raise AESError("BUNDLE_INVALID", "files 至少需 5 個成員")
    listed = set()
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise AESError("BUNDLE_INVALID", "files 成員格式不符")
        rel = item["path"]
        if ".." in Path(rel).parts or Path(rel).is_absolute() or "\\" in rel:
            raise AESError("BUNDLE_INVALID", f"不安全成員路徑：{rel}")
        target = root / rel
        if not target.is_file():
            raise AESError("BUNDLE_MEMBER_MISSING", f"缺少成員 {rel}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != item.get("sha256"):
            raise AESError("BUNDLE_DIGEST_MISMATCH", f"成員 hash 不符：{rel}")
        listed.add(rel)
    allowed = listed | {"bundle.json", "revision.json"}
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = p.relative_to(root).as_posix()
            if rel not in allowed:
                raise AESError("BUNDLE_UNEXPECTED_MEMBER", f"未申報成員：{rel}")
    body = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    recomputed = hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()
    if recomputed != bundle["bundle_digest"]:
        raise AESError("BUNDLE_DIGEST_MISMATCH", "bundle_digest 不符")
    if "content_digest" in bundle:
        cbody = {k: v for k, v in bundle.items()
                 if k not in ("bundle_digest", "content_digest", "created_at")}
        cdig = hashlib.sha256(canonical_json(cbody).encode("utf-8")).hexdigest()
        if cdig != bundle["content_digest"]:
            raise AESError("BUNDLE_DIGEST_MISMATCH", "content_digest 不符")
    return {
        "ok": True,
        "bundle_digest": bundle["bundle_digest"],
        "content_digest": bundle.get("content_digest"),
        "mission_id": bundle["mission_id"],
        "revision": bundle["revision"],
        "scope_state": bundle["scope_state"],
        "files_verified": len(listed),
        "file_paths": sorted(listed),
    }
