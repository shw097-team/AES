"""The PoC0 case bodies must fail when the product is broken."""

from pa_ases import poc0_cases
from pa_ases.cases import Ctx
from pa_ases.poc0.store import Store


def test_p0_04_catches_truncated_content(tmp_path, monkeypatch):
    real = Store.get_document

    def broken(self, doc_id, **kw):
        doc = real(self, doc_id, **kw)
        doc["content"] = doc["content"][:1]
        return doc

    monkeypatch.setattr(Store, "get_document", broken)
    result = poc0_cases.p04(Ctx("SRC04:P0-04", tmp_path))
    assert result["ok"] is False


def test_p0_16_catches_missing_dedupe(tmp_path, monkeypatch):
    real = Store.create_document

    def nodedupe(self, **kw):
        out = real(self, **kw)
        if out.get("deduplicated"):
            with self.connect() as cur:
                cur.execute(
                    "INSERT INTO documents(file_name,title,source_ref,content,content_sha256,"
                    "revision,state,created_at,updated_at) VALUES('dup.txt','dup','',?,?,1,'active','t','t')",
                    (bytes(kw["content"]), __import__("hashlib").sha256(bytes(kw["content"])).hexdigest()),
                )
        return out

    monkeypatch.setattr(Store, "create_document", nodedupe)
    result = poc0_cases.p16(Ctx("SRC04:P0-16", tmp_path))
    assert result["ok"] is False
