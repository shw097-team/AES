"""Blueprint bundle contract: build, validate, import (S02/S03)."""

from __future__ import annotations

import os
from pathlib import Path

from .util import (
    PaAsesError,
    PathGuard,
    atomic_write_text,
    canonical_json,
    native_path,
    now_iso,
    read_file_bytes,
    read_json,
    sha256_bytes,
    sha256_file,
    write_file_bytes,
    write_json,
)

SCHEMA_VERSION = 1
SCOPE_STATES = {"OPEN", "HOLD"}
BUNDLE_FILES = "bundle.json"
CONTENT_SKIP = {"bundle_digest", "content_digest", "created_at"}
PACK_ROLES = {
    "packs/01-intent-outcomes.md": "pack01",
    "packs/02-domain-requirements.md": "pack02",
    "packs/03-architecture-contracts.md": "pack03",
    "packs/04-implementation-verification.md": "pack04",
}


def content_digest(bundle: dict) -> str:
    """Stable semantic identity: excludes wall-clock and digest fields.

    ``bundle_digest`` keeps the historical definition (all fields except
    itself).  ``content_digest`` is additive so existing bundles, the frozen
    harness and historical evidence stay valid.
    """
    return sha256_bytes(canonical_json(
        {k: v for k, v in bundle.items() if k not in CONTENT_SKIP}).encode("utf-8"))


def build_bundle(
    out_dir: Path,
    *,
    mission_id: str,
    revision: str,
    base_ref: str,
    target_ref: str,
    acceptance_ref: str,
    scope_ref: str,
    packs: dict[str, str],
    dag_rows: list[dict],
    source_refs: list[dict],
    extra_files: list[tuple[str, str, str]] | None = None,
    scope_state: str = "OPEN",
) -> dict:
    """Write a bundle directory. ``packs`` maps role -> markdown text."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for rel, role in PACK_ROLES.items():
        text = packs.get(role)
        if not text:
            raise PaAsesError("MISSING_MEMBER", f"缺少 {role}")
        target = PathGuard.resolve_within(out_dir, rel)
        atomic_write_text(target, text)
        files.append({"path": rel, "role": role, "sha256": sha256_bytes(text.encode("utf-8"))})

    dag_text = "task_id\tdepends_on\twrite_scope\texpected\n" + "".join(
        f"{r['task_id']}\t{r.get('depends_on','')}\t{r.get('write_scope','')}\t{r.get('expected','')}\n"
        for r in dag_rows
    )
    dag_path = PathGuard.resolve_within(out_dir, "dag.tsv")
    atomic_write_text(dag_path, dag_text)
    files.append({"path": "dag.tsv", "role": "dag", "sha256": sha256_bytes(dag_text.encode("utf-8"))})

    for rel, role, text in (extra_files or []):
        target = PathGuard.resolve_within(out_dir, rel)
        atomic_write_text(target, text)
        files.append({"path": rel, "role": role,
                      "sha256": sha256_bytes(text.encode("utf-8"))})

    bundle = {
        "schema_version": SCHEMA_VERSION,
        "mission_id": mission_id,
        "revision": revision,
        "base_ref": base_ref,
        "target_ref": target_ref,
        "acceptance_ref": acceptance_ref,
        "scope_ref": scope_ref,
        "source_refs": source_refs,
        "scope_state": scope_state,
        "files": files,
        "created_at": now_iso(),
    }
    bundle["content_digest"] = content_digest(bundle)
    bundle["bundle_digest"] = sha256_bytes(canonical_json(bundle).encode("utf-8"))
    write_json(out_dir / BUNDLE_FILES, bundle)
    return bundle


def validate_bundle(bundle_dir: Path) -> dict:
    """Fail-closed validation; returns the bundle dict on success."""
    bundle_dir = Path(bundle_dir)
    meta_path = bundle_dir / BUNDLE_FILES
    if not meta_path.is_file():
        raise PaAsesError("MISSING_MEMBER", "缺少 bundle.json")
    bundle = read_json(meta_path)
    if bundle.get("schema_version") != SCHEMA_VERSION:
        raise PaAsesError("SCHEMA_UNSUPPORTED", "bundle schema_version 不支援")
    for key in ("mission_id", "revision", "base_ref", "target_ref", "acceptance_ref", "scope_ref"):
        if not isinstance(bundle.get(key), str) or not bundle[key]:
            raise PaAsesError("SCHEMA_UNSUPPORTED", f"bundle 缺少 {key}")
    # The execution gate reads scope_state; a bundle that never declares it
    # must not silently become OPEN (fail-closed).
    if bundle.get("scope_state") not in SCOPE_STATES:
        raise PaAsesError("MISSING_SCOPE_STATE",
                          f"bundle scope_state 必須是 {sorted(SCOPE_STATES)} 之一")
    declared = bundle.get("files") or []
    if not declared:
        raise PaAsesError("MISSING_MEMBER", "bundle 檔案清冊為空")
    seen = set()
    for item in declared:
        if not isinstance(item, dict):
            raise PaAsesError("SCHEMA_UNSUPPORTED", "files 成員必須是物件")
        rel = PathGuard.member_name(item.get("path", ""))
        if not isinstance(item.get("role"), str) or not item["role"]:
            raise PaAsesError("MISSING_MEMBER_ROLE", f"成員缺少 role {rel}")
        key = os.path.normcase(rel)
        if key in seen:
            raise PaAsesError("DUPLICATE_MEMBER", f"重複成員 {rel}")
        seen.add(key)
        target = PathGuard.resolve_within(bundle_dir, rel)
        if not target.is_file():
            raise PaAsesError("MISSING_MEMBER", f"缺少成員 {rel}")
        actual = sha256_file(target)
        if actual != item.get("sha256"):
            raise PaAsesError("DIGEST_MISMATCH", f"成員 digest 不符 {rel}")

    # exact inventory: no undeclared files under packs/ or stray dag.tsv
    listed = {os.path.normcase(PathGuard.member_name(p)) for p in seen}
    for extra in bundle_dir.rglob("*"):
        if not extra.is_file():
            continue
        rel = extra.relative_to(bundle_dir).as_posix()
        if rel == BUNDLE_FILES or os.path.normcase(rel) in listed:
            continue
        raise PaAsesError("UNEXPECTED_MEMBER", f"未宣告成員 {rel}")

    recomputed = dict(bundle)
    digest = recomputed.pop("bundle_digest", None)
    if digest != sha256_bytes(canonical_json(recomputed).encode("utf-8")):
        raise PaAsesError("DIGEST_MISMATCH", "bundle 自身 digest 不符")
    return bundle


def content_matches(bundle: dict) -> bool:
    """Consumers that need stable identity compare this against the declared field."""
    declared = bundle.get("content_digest")
    return declared is None or declared == content_digest(bundle)


def import_bundle(bundle_dir: Path, root: Path, *, approval: dict | None = None,
                  snapshot: dict | None = None, formal: bool | None = None) -> dict:
    """Validate then atomically publish a bundle into an execution root.

    On any rejection nothing under ``root`` is touched (the validator runs
    first, the publish is a single directory swap).

    When ``formal`` is omitted, supplying either authority document is a
    formal claim: both are then required and the bundle's ``base_ref`` and
    ``target_ref`` are bound to them.  With neither document this is the
    legacy candidate smoke path and is marked non-formal in the receipt; the
    frozen trusted harness relies on that path inside its own work dir.
    """
    bundle = validate_bundle(bundle_dir)
    if not content_matches(bundle):
        raise PaAsesError("DIGEST_MISMATCH",
                          "content_digest 與 bundle 內容不符")
    dag_member = next((f for f in bundle["files"] if f.get("role") == "dag"), None)
    if dag_member is None:
        raise PaAsesError("DAG_MISSING", "bundle 沒有 dag 成員，無法提供執行指標")
    dag_rel = PathGuard.member_name(dag_member["path"])
    explicit = formal is not None
    if formal is None:
        # A snapshot without approval is a stale/illegal claim; the frozen
        # harness requires that to be refused.  Approval alone is the admitted
        # formal path; neither document is the explicit candidate smoke path.
        if approval is None and snapshot is not None:
            raise PaAsesError("AUTHORITY_REQUIRED",
                              "snapshot 需搭配已核准 approval")
        formal = approval is not None
    if explicit and formal and (approval is None or snapshot is None):
        raise PaAsesError("AUTHORITY_REQUIRED",
                          "正式匯入需要已核准 snapshot 與 approval")
    if formal and approval is None:
        raise PaAsesError("AUTHORITY_REQUIRED", "正式匯入需要已核准 approval")
    if snapshot is not None:
        revision = snapshot.get("revision")
        if not isinstance(revision, str) or not revision:
            raise PaAsesError("SNAPSHOT_INVALID", "主用 snapshot 缺少 revision")
        current = snapshot.get("current") or {}
        allowed = {revision, current.get("ref"), current.get("semantics"),
                   "empty-greenfield"}
        for delta in snapshot.get("ordered_active_deltas") or []:
            if isinstance(delta, dict):
                allowed.add(delta.get("sha256"))
                allowed.add(delta.get("ref"))
        receipt = snapshot.get("implementation_receipt")
        if isinstance(receipt, dict):
            allowed.add(receipt.get("bundle_digest"))
        allowed.discard(None)
        allowed.discard("")
        if bundle.get("base_ref") not in allowed:
            raise PaAsesError("BASE_MISMATCH",
                              "bundle base_ref 與主用 snapshot 不符")
    if approval is not None:
        decision = approval.get("decision")
        if decision not in ("APPROVED_TARGET", "APPROVED"):
            raise PaAsesError("AUTHORITY_REQUIRED", "缺少有效核准")
        subject = approval.get("subject_sha256") or (approval.get("subject") or {}).get("sha256")
        if not isinstance(subject, str) or not subject:
            raise PaAsesError("AUTHORITY_REQUIRED", "核准缺少主體 digest")
        if subject != bundle.get("target_ref"):
            raise PaAsesError("BASE_MISMATCH", "核准主體與 bundle target 不符")

    digest = bundle["bundle_digest"]
    imports = root / "imports"
    dest = imports / digest[:16]
    if dest.is_dir():
        try:
            existing = read_json(dest / "import.json")
        except Exception:
            existing = {}
        if existing.get("bundle_digest") == digest:
            # Re-import of identical content is a no-op; the live copy stays.
            return {"bundle_digest": digest, "path": str(dest),
                    "files": len(bundle["files"]),
                    "dag_ref": f"imports/{digest[:16]}/{dag_rel}"}
    staging = imports / f".stage-{digest[:16]}"
    if staging.exists():
        import shutil
        shutil.rmtree(native_path(staging))
    os.makedirs(native_path(staging), exist_ok=True)
    for item in bundle["files"]:
        rel = PathGuard.member_name(item["path"])
        src = PathGuard.resolve_within(bundle_dir, rel)
        dst = PathGuard.resolve_within(staging, rel)
        write_file_bytes(dst, read_file_bytes(src))
    write_json(staging / "import.json", {
        "schema_version": 1,
        "bundle_digest": digest,
        "mission_id": bundle["mission_id"],
        "revision": bundle["revision"],
        "formal": bool(formal),
        "approval_id": (approval or {}).get("approval_id"),
        "imported_at": now_iso(),
        "readback": {item["path"]: sha256_file(PathGuard.resolve_within(staging, item["path"]))
                     for item in bundle["files"]},
    })
    # readback before publish
    for item in bundle["files"]:
        if sha256_file(PathGuard.resolve_within(staging, item["path"])) != item["sha256"]:
            raise PaAsesError("DIGEST_MISMATCH", "匯入讀回不符，未切換 current")
    if dest.exists():
        import shutil
        old = imports / f".old-{digest[:16]}"
        if old.exists():
            shutil.rmtree(native_path(old))
        os.replace(native_path(dest), native_path(old))
        os.replace(native_path(staging), native_path(dest))
        shutil.rmtree(native_path(old))
    else:
        os.replace(native_path(staging), native_path(dest))
    write_json(root / "current.json", {
        "schema_version": 1,
        "bundle_digest": digest,
        "revision": bundle["revision"],
        "mission_id": bundle["mission_id"],
        "formal": bool(formal),
        "scope_state": bundle["scope_state"],
        "dag_ref": f"imports/{digest[:16]}/{dag_rel}",
        "activated_at": now_iso(),
    })
    return {"bundle_digest": digest, "path": str(dest), "files": len(bundle["files"]),
            "dag_ref": f"imports/{digest[:16]}/{dag_rel}"}
