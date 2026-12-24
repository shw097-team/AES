"""Authoritative document store semantics (one service, one DB per store)."""

from __future__ import annotations

import json
import sqlite3
import threading
import unicodedata
from contextlib import contextmanager
from pathlib import Path

from ..util import PaAsesError, display_basename, now_iso, sha256_bytes

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  file_name TEXT NOT NULL,
  title TEXT NOT NULL,
  source_ref TEXT NOT NULL DEFAULT '',
  content BLOB NOT NULL,
  content_sha256 TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1,
  state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','deleted')),
  category_id INTEGER REFERENCES categories(id),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, label_key TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS tags(id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, label_key TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS document_tags(
  doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL,
  PRIMARY KEY(doc_id, tag_id)
);
CREATE TABLE IF NOT EXISTS idempotency(
  scope TEXT NOT NULL,
  key TEXT NOT NULL,
  request_hash TEXT NOT NULL,
  response_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY(scope, key)
);
CREATE TABLE IF NOT EXISTS document_versions(
  doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  revision INTEGER NOT NULL,
  title TEXT NOT NULL,
  content BLOB NOT NULL,
  content_sha256 TEXT NOT NULL,
  state TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY(doc_id, revision)
);
CREATE INDEX IF NOT EXISTS idx_documents_state ON documents(state);
"""


def label_key(text: str) -> str:
    return unicodedata.normalize("NFC", text).strip().casefold()


class Store:
    def __init__(self, db_path: Path, store_id: str = "poc0"):
        self.db_path = Path(db_path)
        self.store_id = store_id
        # The idempotency check and the insert are separated by the effect
        # itself, so they need one lock; SQLite's INSERT OR IGNORE used to
        # drop the loser's row while its effect had already landed.
        self._idempotency_lock = threading.Lock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as cur:
            cur.executescript(SCHEMA)
            cur.execute("INSERT OR IGNORE INTO meta(key,value) VALUES('store_id',?)", (store_id,))
            cur.execute("INSERT OR IGNORE INTO meta(key,value) VALUES('store_revision','0')", ())

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        try:
            yield conn.cursor()
        finally:
            conn.close()

    @contextmanager
    def transaction(self):
        conn = sqlite3.connect(self.db_path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        cur = conn.cursor()
        try:
            cur.execute("BEGIN IMMEDIATE")
        except sqlite3.Error as exc:
            conn.close()
            raise PaAsesError("STORAGE_FAILED", "資料庫無法寫入，既有資料未變更") from exc
        try:
            yield cur
            cur.execute("COMMIT")
        except PaAsesError:
            cur.execute("ROLLBACK")
            raise
        except sqlite3.Error as exc:
            try:
                cur.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise PaAsesError("STORAGE_FAILED", "儲存失敗，既有資料未變更") from exc
        except Exception:
            cur.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def _meta(self, cur, key):
        row = cur.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

    def store_revision(self) -> int:
        with self.connect() as cur:
            return int(self._meta(cur, "store_revision") or 0)

    def _bump(self, cur) -> int:
        rev = int(self._meta(cur, "store_revision") or 0) + 1
        cur.execute("INSERT OR REPLACE INTO meta(key,value) VALUES('store_revision',?)", (str(rev),))
        return rev

    def _record_version(self, cur, doc_id: int) -> None:
        row = cur.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
        if row is None:
            return
        cur.execute(
            "INSERT OR REPLACE INTO document_versions(doc_id,revision,title,content,content_sha256,state,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (doc_id, row["revision"], row["title"], row["content"], row["content_sha256"],
             row["state"], now_iso()),
        )

    @staticmethod
    def _row_doc(row) -> dict:
        return {
            "doc_id": row["id"],
            "file_name": row["file_name"],
            "title": row["title"],
            "source_ref": row["source_ref"],
            "content_sha256": row["content_sha256"],
            "revision": row["revision"],
            "state": row["state"],
            "category_id": row["category_id"],
        }

    def _decode(self, content: bytes) -> str:
        try:
            return content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise PaAsesError("INVALID_UTF8", "內容必須是有效 UTF-8 文字") from exc

    def create_document(self, *, content: bytes, file_name: str, title: str,
                        source_ref: str = "", category_id: int | None = None) -> dict:
        if not isinstance(content, (bytes, bytearray)):
            raise PaAsesError("INVALID_REFERENCE", "內容必須是位元組")
        content = bytes(content)
        display_basename(file_name)
        if len(content) > 1_048_576:
            raise PaAsesError("TOO_LARGE", "文件超過 1,048,576 bytes 上限")
        text = self._decode(content)
        if not text.strip():
            raise PaAsesError("EMPTY_DOCUMENT", "文件不可為空或全白")
        digest = sha256_bytes(content)
        title = (title or "").strip() or Path(file_name).stem
        with self.transaction() as cur:
            if category_id is not None:
                if not cur.execute("SELECT 1 FROM categories WHERE id=?", (category_id,)).fetchone():
                    raise PaAsesError("INVALID_REFERENCE", "分類不存在")
            existing = cur.execute(
                "SELECT * FROM documents WHERE content_sha256=? ORDER BY id LIMIT 1", (digest,)
            ).fetchone()
            if existing is not None:
                row = cur.execute("SELECT content FROM documents WHERE id=?", (existing["id"],)).fetchone()
                if row and bytes(row["content"]) == content:
                    if existing["state"] == "deleted":
                        raise PaAsesError("DUPLICATE_DELETED", "相同內容已存在但已刪除",
                                          detail=str(existing["id"]))
                    return {"doc_id": existing["id"], "revision": existing["revision"],
                            "deduplicated": True, "store_revision": self.store_revision()}
            ts = now_iso()
            cur.execute(
                "INSERT INTO documents(file_name,title,source_ref,content,content_sha256,revision,state,category_id,created_at,updated_at)"
                " VALUES(?,?,?,?,?,1,'active',?,?,?)",
                (file_name, title, source_ref, content, digest, category_id, ts, ts),
            )
            doc_id = cur.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            self._record_version(cur, doc_id)
            store_rev = self._bump(cur)
            return {"doc_id": doc_id, "revision": 1, "deduplicated": False, "store_revision": store_rev}

    def get_document(self, doc_id: int, *, include_deleted: bool = False) -> dict:
        with self.connect() as cur:
            row = cur.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None or (row["state"] == "deleted" and not include_deleted):
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            out = self._row_doc(row)
            out["content"] = bytes(row["content"]).decode("utf-8", errors="strict")
            if row["category_id"]:
                cat = cur.execute("SELECT id,label FROM categories WHERE id=?", (row["category_id"],)).fetchone()
                out["category"] = {"id": cat["id"], "label": cat["label"]} if cat else None
            else:
                out["category"] = None
            out["tags"] = [
                {"id": r["id"], "label": r["label"]}
                for r in cur.execute(
                    "SELECT t.id,t.label FROM document_tags dt JOIN tags t ON t.id=dt.tag_id"
                    " WHERE dt.doc_id=? ORDER BY t.id", (doc_id,))
            ]
            return out

    def list_documents(self, *, query: str = "", category_id: int | None = None,
                       tag_id: int | None = None) -> list[dict]:
        clauses = ["state='active'"]
        params: list = []
        if category_id is not None:
            clauses.append("category_id=?")
            params.append(category_id)
        if tag_id is not None:
            clauses.append("id IN (SELECT doc_id FROM document_tags WHERE tag_id=?)")
            params.append(tag_id)
        needle = unicodedata.normalize("NFC", (query or "")).strip().casefold()
        with self.connect() as cur:
            rows = cur.execute(
                "SELECT * FROM documents WHERE " + " AND ".join(clauses) + " ORDER BY id", params
            ).fetchall()
            out = []
            for row in rows:
                if needle:
                    hay = (unicodedata.normalize("NFC", row["title"]) + "\n" +
                           unicodedata.normalize("NFC", bytes(row["content"]).decode("utf-8", "replace")))
                    if needle not in hay.casefold():
                        continue
                out.append(self._row_doc(row))
            return out

    def create_category(self, label: str) -> dict:
        label = unicodedata.normalize("NFC", (label or "")).strip()
        if not label:
            raise PaAsesError("INVALID_REFERENCE", "分類名稱不可為空")
        key = label_key(label)
        with self.transaction() as cur:
            row = cur.execute("SELECT id,label FROM categories WHERE label_key=?", (key,)).fetchone()
            if row:
                return {"id": row["id"], "label": row["label"], "created": False}
            cur.execute("INSERT INTO categories(label,label_key) VALUES(?,?)", (label, key))
            cid = cur.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            self._bump(cur)
            return {"id": cid, "label": label, "created": True}

    def create_tag(self, label: str) -> dict:
        label = unicodedata.normalize("NFC", (label or "")).strip()
        if not label:
            raise PaAsesError("INVALID_REFERENCE", "標籤名稱不可為空")
        key = label_key(label)
        with self.transaction() as cur:
            row = cur.execute("SELECT id,label FROM tags WHERE label_key=?", (key,)).fetchone()
            if row:
                return {"id": row["id"], "label": row["label"], "created": False}
            cur.execute("INSERT INTO tags(label,label_key) VALUES(?,?)", (label, key))
            tid = cur.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            self._bump(cur)
            return {"id": tid, "label": label, "created": True}

    def list_categories(self) -> list[dict]:
        with self.connect() as cur:
            return [dict(r) for r in cur.execute("SELECT id,label FROM categories ORDER BY id")]

    def list_tags(self) -> list[dict]:
        with self.connect() as cur:
            return [dict(r) for r in cur.execute("SELECT id,label FROM tags ORDER BY id")]

    def patch_document(self, doc_id: int, *, expected_revision: int | None,
                       title: str | None = None, category_id: int | None = None,
                       set_category: bool = False) -> dict:
        with self.transaction() as cur:
            row = cur.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None or row["state"] == "deleted":
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            if expected_revision is not None and int(expected_revision) != row["revision"]:
                raise PaAsesError("VERSION_CONFLICT", "版本已變更，請重新讀取")
            new_title = row["title"]
            changed = False
            if title is not None:
                new_title = unicodedata.normalize("NFC", title).strip()
                if not new_title:
                    raise PaAsesError("INVALID_REFERENCE", "標題不可為空")
                if new_title != row["title"]:
                    changed = True
            new_cat = row["category_id"]
            if set_category:
                if category_id is not None and not cur.execute(
                    "SELECT 1 FROM categories WHERE id=?", (category_id,)
                ).fetchone():
                    raise PaAsesError("INVALID_REFERENCE", "分類不存在")
                if category_id != row["category_id"]:
                    new_cat = category_id
                    changed = True
            if not changed:
                return {"doc_id": doc_id, "revision": row["revision"], "changed": False}
            cur.execute(
                "UPDATE documents SET title=?,category_id=?,revision=revision+1,updated_at=? WHERE id=?",
                (new_title, new_cat, now_iso(), doc_id),
            )
            self._record_version(cur, doc_id)
            self._bump(cur)
            return {"doc_id": doc_id, "revision": row["revision"] + 1, "changed": True}

    def attach_tag(self, doc_id: int, tag_id: int) -> dict:
        with self.transaction() as cur:
            row = cur.execute("SELECT state FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None or row["state"] == "deleted":
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            if not cur.execute("SELECT 1 FROM tags WHERE id=?", (tag_id,)).fetchone():
                raise PaAsesError("INVALID_REFERENCE", "標籤不存在")
            exists = cur.execute(
                "SELECT 1 FROM document_tags WHERE doc_id=? AND tag_id=?", (doc_id, tag_id)
            ).fetchone()
            if exists:
                return {"doc_id": doc_id, "tag_id": tag_id, "changed": False}
            cur.execute("INSERT INTO document_tags(doc_id,tag_id,created_at) VALUES(?,?,?)",
                        (doc_id, tag_id, now_iso()))
            self._bump(cur)
            return {"doc_id": doc_id, "tag_id": tag_id, "changed": True}

    def detach_tag(self, doc_id: int, tag_id: int) -> dict:
        with self.transaction() as cur:
            row = cur.execute("SELECT state FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None or row["state"] == "deleted":
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            exists = cur.execute(
                "SELECT 1 FROM document_tags WHERE doc_id=? AND tag_id=?", (doc_id, tag_id)
            ).fetchone()
            if not exists:
                raise PaAsesError("NOT_FOUND", "這份文件沒有該標籤")
            cur.execute("DELETE FROM document_tags WHERE doc_id=? AND tag_id=?", (doc_id, tag_id))
            self._bump(cur)
            return {"doc_id": doc_id, "tag_id": tag_id, "changed": True}

    def delete_document(self, doc_id: int, *, expected_revision: int | None = None) -> dict:
        with self.transaction() as cur:
            row = cur.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None or row["state"] == "deleted":
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            if expected_revision is not None and int(expected_revision) != row["revision"]:
                raise PaAsesError("VERSION_CONFLICT", "版本已變更，請重新讀取")
            ts = now_iso()
            cur.execute(
                "UPDATE documents SET state='deleted',deleted_at=?,updated_at=?,revision=revision+1 WHERE id=?",
                (ts, ts, doc_id),
            )
            self._record_version(cur, doc_id)
            self._bump(cur)
            return {"doc_id": doc_id, "state": "deleted", "revision": row["revision"] + 1}

    def export_document(self, doc_id: int) -> dict:
        doc = self.get_document(doc_id)
        raw = self._raw_bytes(doc_id)
        return {
            "schema_version": "poc0-export/v1",
            "doc_id": doc["doc_id"],
            "file_name": doc["file_name"],
            "title": doc["title"],
            "source_ref": doc["source_ref"],
            "category": doc["category"],
            "tags": doc["tags"],
            "content": doc["content"],
            "content_sha256": sha256_bytes(raw),
            "revision": doc["revision"],
        }

    def _raw_bytes(self, doc_id: int) -> bytes:
        with self.connect() as cur:
            row = cur.execute("SELECT content FROM documents WHERE id=?", (doc_id,)).fetchone()
            if row is None:
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            return bytes(row["content"])

    def get_history(self, doc_id: int) -> list[dict]:
        with self.connect() as cur:
            if not cur.execute("SELECT 1 FROM documents WHERE id=?", (doc_id,)).fetchone() \
                    and not cur.execute("SELECT 1 FROM document_versions WHERE doc_id=?", (doc_id,)).fetchone():
                raise PaAsesError("NOT_FOUND", "找不到這份文件")
            return [dict(r) for r in cur.execute(
                "SELECT revision,title,content_sha256,state,created_at FROM document_versions"
                " WHERE doc_id=? ORDER BY revision", (doc_id,))]

    def idempotent(self, scope: str, key: str | None, request_hash: str, fn):
        if not key:
            return fn()
        with self._idempotency_lock:
            with self.connect() as cur:
                row = cur.execute(
                    "SELECT request_hash,response_json FROM idempotency WHERE scope=? AND key=?",
                    (scope, key),
                ).fetchone()
            if row:
                if row["request_hash"] != request_hash:
                    raise PaAsesError("IDEMPOTENCY_CONFLICT", "同一個請求識別碼但內容不同")
                return json.loads(row["response_json"])
            result = fn()
            try:
                with self.connect() as cur:
                    cur.execute(
                        "INSERT INTO idempotency(scope,key,request_hash,response_json,created_at)"
                        " VALUES(?,?,?,?,?)",
                        (scope, key, request_hash,
                         json.dumps(result, ensure_ascii=False), now_iso()),
                    )
            except sqlite3.IntegrityError:
                # Another process won the race: never report success for an
                # effect whose response is not the one the key now describes.
                with self.connect() as cur:
                    row = cur.execute(
                        "SELECT request_hash,response_json FROM idempotency"
                        " WHERE scope=? AND key=?", (scope, key)).fetchone()
                if row and row["request_hash"] == request_hash:
                    return json.loads(row["response_json"])
                raise PaAsesError("IDEMPOTENCY_CONFLICT",
                                  "同一個請求識別碼但內容不同") from None
            return result

    def counts(self) -> dict:
        with self.connect() as cur:
            return {
                "documents_active": cur.execute("SELECT COUNT(*) c FROM documents WHERE state='active'").fetchone()["c"],
                "documents_deleted": cur.execute("SELECT COUNT(*) c FROM documents WHERE state='deleted'").fetchone()["c"],
                "categories": cur.execute("SELECT COUNT(*) c FROM categories").fetchone()["c"],
                "tags": cur.execute("SELECT COUNT(*) c FROM tags").fetchone()["c"],
                "links": cur.execute("SELECT COUNT(*) c FROM document_tags").fetchone()["c"],
                "store_revision": self.store_revision(),
            }

    def snapshot_state(self) -> dict:
        with self.connect() as cur:
            docs = []
            # Materialise the outer rows before the per-row tag query: reusing
            # the same cursor for a nested execute() stopped iteration after
            # the first document, so state/backup silently saw only one row.
            rows = cur.execute("SELECT * FROM documents ORDER BY id").fetchall()
            for row in rows:
                docs.append({
                    "doc_id": row["id"],
                    "file_name": row["file_name"],
                    "title": row["title"],
                    "source_ref": row["source_ref"],
                    "content_sha256": row["content_sha256"],
                    "revision": row["revision"],
                    "state": row["state"],
                    "category_id": row["category_id"],
                    "tags": [r["tag_id"] for r in cur.execute(
                        "SELECT tag_id FROM document_tags WHERE doc_id=? ORDER BY tag_id", (row["id"],))],
                })
            return {
                "store_id": self.store_id,
                "store_revision": self.store_revision(),
                "documents": docs,
                "categories": [dict(r) for r in cur.execute("SELECT id,label FROM categories ORDER BY id")],
                "tags": [dict(r) for r in cur.execute("SELECT id,label FROM tags ORDER BY id")],
            }

    def integrity(self) -> dict:
        with self.connect() as cur:
            check = cur.execute("PRAGMA integrity_check").fetchone()[0]
            return {"integrity": check, "counts": self.counts(),
                    "store_id": self.store_id, "store_revision": self.store_revision()}


def write_db_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(src)
    dst_conn = sqlite3.connect(dst)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
