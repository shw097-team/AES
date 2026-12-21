"""Read-only verifier for PA-ASES Blueprint Compiler bundles (AMBP)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .orchestration import AESError, canonical_json

_SHA64 = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_MEMBERS = (
    "packs/01-intent-outcomes.md",
    "packs/02-domain-requirements.md",
    "packs/03-architecture-contracts.md",
    "packs/04-implementation-verification.md",
    "dag.tsv",
)
_EXTRA_ALLOWED = {"bundle.json"}
_LEGAL_MEMBERS = set(_REQUIRED_MEMBERS) | {"discovery.json"}


def _safe_member_path(rel) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/"):
        return False
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return False
    return p.as_posix() == rel


def verify_bundle(bundle_dir: str | Path) -> dict:
    root = Path(bundle_dir)
    if not root.is_dir():
        raise AESError("BUNDLE_INVALID", "bundle 目錄不存在")
    bp = root / "bundle.json"
    if not bp.is_file():
        raise AESError("BUNDLE_INVALID", "缺少 bundle.json")
    try:
        bundle = json.loads(bp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("BUNDLE_INVALID", f"bundle.json 無效：{exc}") from exc
    if not isinstance(bundle, dict):
        raise AESError("BUNDLE_INVALID", "bundle.json 必須是 object")
    for key in ("schema_version", "mission_id", "revision", "base_ref", "target_ref",
                "acceptance_ref", "scope_ref", "scope_state", "files", "bundle_digest"):
        if key not in bundle:
            raise AESError("BUNDLE_INVALID", f"bundle 缺少 {key}")
    if bundle["schema_version"] != 1 or isinstance(bundle["schema_version"], bool):
        raise AESError("BUNDLE_INVALID", "schema_version 必須是 1")
    for key in ("mission_id", "revision", "base_ref", "target_ref", "acceptance_ref", "scope_ref"):
        if not isinstance(bundle[key], str) or not bundle[key].strip():
            raise AESError("BUNDLE_INVALID", f"{key} 必須是非空字串")
    if bundle["scope_state"] not in ("OPEN", "HOLD"):
        raise AESError("BUNDLE_INVALID", "scope_state 必須是 OPEN/HOLD")
    if not isinstance(bundle["bundle_digest"], str) or not _SHA64.match(bundle["bundle_digest"]):
        raise AESError("BUNDLE_INVALID", "bundle_digest 必須是 64 hex")
    files = bundle["files"]
    if not isinstance(files, list) or len(files) < len(_REQUIRED_MEMBERS):
        raise AESError("BUNDLE_INVALID", "files 至少需 5 個必要成員")
    listed: set[str] = set()
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise AESError("BUNDLE_INVALID", "files 成員格式不符")
        rel = item["path"]
        if not _safe_member_path(rel):
            raise AESError("BUNDLE_INVALID", f"不安全成員路徑：{rel!r}")
        if rel not in _LEGAL_MEMBERS:
            raise AESError("BUNDLE_INVALID", f"非法成員（不在版本化合法 exact member profile）：{rel}")
        if rel in listed:
            raise AESError("BUNDLE_DUPLICATE_MEMBER", f"重複成員：{rel}")
        role = item.get("role")
        if not isinstance(role, str) or not role.strip():
            raise AESError("BUNDLE_INVALID", f"成員缺少 role：{rel}")
        sha = item.get("sha256")
        if not isinstance(sha, str) or not _SHA64.match(sha):
            raise AESError("BUNDLE_INVALID", f"成員 sha256 不合法：{rel}")
        target = root / rel
        if target.is_symlink() or not target.is_file():
            raise AESError("BUNDLE_MEMBER_MISSING", f"缺少成員 {rel}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != sha:
            raise AESError("BUNDLE_DIGEST_MISMATCH", f"成員 hash 不符：{rel}")
        listed.add(rel)
    missing_required = [m for m in _REQUIRED_MEMBERS if m not in listed or not (root / m).is_file()]
    if missing_required:
        raise AESError("BUNDLE_MISSING_REQUIRED_MEMBER", "缺少必要成員：" + ",".join(missing_required))
    allowed = listed | _EXTRA_ALLOWED
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            raise AESError("BUNDLE_INVALID", f"bundle 不得含 symlink：{rel}")
        if p.is_file():
            if "__pycache__" in p.parts or p.name == ".DS_Store":
                continue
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
        "required_members_verified": True,
    }
