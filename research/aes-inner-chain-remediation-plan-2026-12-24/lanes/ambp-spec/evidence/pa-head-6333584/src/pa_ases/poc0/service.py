"""Product service layer: request -> semantics -> JSON payload / error code."""

from __future__ import annotations

import base64
import binascii
from pathlib import Path

from ..util import PaAsesError, canonical_json, sha256_bytes
from .store import Store


class Service:
    def __init__(self, store: Store):
        self.store = store

    # Errors are translated at the HTTP boundary; here they raise PaAsesError.
    def create(self, body: dict, idempotency_key: str | None = None) -> dict:
        def run():
            raw = body.get("content_b64")
            if raw is None:
                raise PaAsesError("INVALID_REFERENCE", "缺少 content_b64")
            try:
                content = base64.b64decode(raw, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise PaAsesError("INVALID_UTF8", "內容不是有效的 base64 位元組") from exc
            return self.store.create_document(
                content=content,
                file_name=body.get("file_name", ""),
                title=body.get("title", ""),
                source_ref=body.get("source_ref", ""),
                category_id=body.get("category_id"),
            )

        request_hash = sha256_bytes(canonical_json({
            "fn": "create",
            "content": body.get("content_b64"),
            "file_name": body.get("file_name"),
            "title": body.get("title"),
            "source_ref": body.get("source_ref"),
            "category_id": body.get("category_id"),
        }).encode())
        return self.store.idempotent("documents.create", idempotency_key, request_hash, run)

    def list(self, query: str = "", category_id=None, tag_id=None) -> dict:
        items = self.store.list_documents(query=query, category_id=category_id, tag_id=tag_id)
        return {"items": items, "count": len(items)}

    def detail(self, doc_id: int) -> dict:
        return self.store.get_document(int(doc_id))

    def export(self, doc_id: int) -> dict:
        return self.store.export_document(int(doc_id))

    def history(self, doc_id: int) -> dict:
        return {"doc_id": int(doc_id), "versions": self.store.get_history(int(doc_id))}

    def patch(self, doc_id: int, body: dict, idempotency_key: str | None = None) -> dict:
        def run():
            return self.store.patch_document(
                int(doc_id),
                expected_revision=body.get("expected_revision"),
                title=body.get("title"),
                category_id=body.get("category_id"),
                set_category=("category_id" in body),
            )
        request_hash = sha256_bytes(canonical_json({"fn": "patch", "id": doc_id, **body}).encode())
        return self.store.idempotent(f"documents.patch.{doc_id}", idempotency_key, request_hash, run)

    def delete(self, doc_id: int, body: dict | None = None, idempotency_key: str | None = None) -> dict:
        body = body or {}

        def run():
            return self.store.delete_document(int(doc_id), expected_revision=body.get("expected_revision"))

        request_hash = sha256_bytes(canonical_json({"fn": "delete", "id": doc_id, **body}).encode())
        return self.store.idempotent(f"documents.delete.{doc_id}", idempotency_key, request_hash, run)

    def category(self, label: str) -> dict:
        return self.store.create_category(label)

    def tag(self, label: str) -> dict:
        return self.store.create_tag(label)

    def attach(self, doc_id: int, tag_id: int) -> dict:
        return self.store.attach_tag(int(doc_id), int(tag_id))

    def detach(self, doc_id: int, tag_id: int) -> dict:
        return self.store.detach_tag(int(doc_id), int(tag_id))

    def meta(self) -> dict:
        return {
            "store_id": self.store.store_id,
            "store_revision": self.store.store_revision(),
            "categories": self.store.list_categories(),
            "tags": self.store.list_tags(),
            "counts": self.store.counts(),
        }


def open_service(db_path: Path) -> Service:
    return Service(Store(Path(db_path)))
