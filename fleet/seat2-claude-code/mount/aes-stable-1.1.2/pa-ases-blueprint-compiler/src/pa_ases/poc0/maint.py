"""Backup, restore-to-new and verified switch (same repo, no extra service)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ..util import PaAsesError, atomic_write_text, now_iso, sha256_bytes, sha256_file, write_json
from .store import Store, write_db_copy


def backup(db_path: Path, out_dir: Path) -> dict:
    db_path = Path(db_path)
    if not db_path.is_file():
        raise PaAsesError("NOT_FOUND", "找不到資料庫")
    store = Store(db_path)
    state = store.snapshot_state()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    copy = out_dir / "store.db"
    write_db_copy(db_path, copy)
    if sha256_file(copy) != sha256_file(db_path):
        # sqlite page layout can differ; compare logical state instead
        if Store(copy).snapshot_state() != state:
            raise PaAsesError("STORAGE_FAILED", "備份讀回與原庫不一致")
    manifest = {
        "schema_version": 1,
        "store_id": state["store_id"],
        "store_revision": state["store_revision"],
        "db_sha256": sha256_file(copy),
        "byte_count": copy.stat().st_size,
        "counts": store.counts(),
        "created_at": now_iso(),
    }
    write_json(out_dir / "manifest.json", manifest)
    write_json(out_dir / "state.json", state)
    return {"backup_dir": str(out_dir), "manifest": manifest}


def restore_to_new(backup_dir: Path, target_db: Path) -> dict:
    backup_dir = Path(backup_dir)
    store_db = backup_dir / "store.db"
    manifest_path = backup_dir / "manifest.json"
    state_path = backup_dir / "state.json"
    for p in (store_db, manifest_path, state_path):
        if not p.is_file():
            raise PaAsesError("NOT_FOUND", f"備份缺少 {p.name}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if sha256_file(store_db) != manifest.get("db_sha256"):
        raise PaAsesError("DIGEST_MISMATCH", "備份 digest 不符，拒絕還原")
    expected_state = json.loads(state_path.read_text(encoding="utf-8"))
    conn = sqlite3.connect(store_db)
    try:
        check = conn.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        conn.close()
    if check != "ok":
        raise PaAsesError("STORAGE_FAILED", "備份資料庫完整性檢查失敗")
    target_db = Path(target_db)
    target_db.parent.mkdir(parents=True, exist_ok=True)
    write_db_copy(store_db, target_db)
    actual = Store(target_db).snapshot_state()
    if actual != expected_state:
        raise PaAsesError("STORAGE_FAILED", "還原後狀態與備份不符")
    return {"restored_db": str(target_db), "store_revision": actual["store_revision"],
            "documents": len(actual["documents"]), "verified": True}


def switch_after_verify(pointer: Path, current_db: Path, candidate_db: Path, backup_dir: Path) -> dict:
    """Verify the candidate against its backup, then atomically move the pointer."""
    expected = json.loads((Path(backup_dir) / "state.json").read_text(encoding="utf-8"))
    actual = Store(candidate_db).snapshot_state()
    if actual != expected:
        raise PaAsesError("STORAGE_FAILED", "候選庫與已驗證備份不符，拒絕切換")
    pointer = Path(pointer)
    previous = None
    if pointer.is_file():
        previous = json.loads(pointer.read_text(encoding="utf-8"))
    payload = {
        "schema_version": 1,
        "current_db": str(Path(candidate_db).resolve()),
        "store_revision": actual["store_revision"],
        "switched_at": now_iso(),
        "last_known_good": str(Path(current_db).resolve()),
        "verification": {"backup_state_sha256": sha256_bytes(json.dumps(expected, sort_keys=True, ensure_ascii=False).encode())},
    }
    atomic_write_text(pointer, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return {"pointer": str(pointer), "current_db": payload["current_db"],
            "last_known_good": payload["last_known_good"], "previous": previous}
