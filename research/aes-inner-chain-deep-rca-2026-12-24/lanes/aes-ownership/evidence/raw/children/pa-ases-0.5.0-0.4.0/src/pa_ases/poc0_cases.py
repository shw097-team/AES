"""Formal PoC0 acceptance set: SRC04:P0-01..P0-50.

Every case computes an explicit boolean ``ok`` from observed state. There is
no unconditional success path: the runner's verdict is the conjunction of the
checks written in each case body.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from .cases import Ctx, _multipart, _post, _serve
from .poc0 import maint
from .poc0.store import Store
from .util import PaAsesError, sha256_bytes

A = "臺北".encode("utf-8")
B = "行程".encode("utf-8")


def _st(ctx: Ctx) -> Store:
    return Store(ctx.workdir / f"{ctx.case_id.replace(':','_')}.db")


def _doc(st: Store, data: bytes = A, name: str = "note.txt", title: str = "臺北", **kw) -> dict:
    return st.create_document(content=data, file_name=name, title=title, **kw)


def _ok(ok: bool, **kw) -> dict:
    return {"ok": bool(ok), **kw}


def _error_code(fn) -> tuple[str | None, bool]:
    try:
        fn()
    except PaAsesError as exc:
        return exc.code, True
    return None, False


def p01(ctx):
    st = _st(ctx)
    out = _doc(st, source_ref="fixture:A")
    d = st.get_document(out["doc_id"])
    ok = (d["content"].encode("utf-8") == A and d["file_name"] == "note.txt"
          and d["doc_id"] > 0 and d["source_ref"] == "fixture:A")
    return _ok(ok, doc_id=d["doc_id"], file_name=d["file_name"], sha=d["content_sha256"])


def p02(ctx):
    st = _st(ctx)
    a = _doc(st, A, "a.txt", "臺北")
    b = _doc(st, B, "b.txt", "行程")
    ok = (a["doc_id"] != b["doc_id"]
          and st.get_document(a["doc_id"])["title"] == "臺北"
          and st.get_document(b["doc_id"])["title"] == "行程")
    return _ok(ok, ids=[a["doc_id"], b["doc_id"]])


def p03(ctx):
    st = _st(ctx)
    _doc(st, A, "a.txt", "臺北")
    _doc(st, B, "b.txt", "行程")
    items = st.list_documents()
    return _ok(len(items) == 2, count=len(items), titles=[d["title"] for d in items])


def p04(ctx):
    st = _st(ctx)
    out = _doc(st)
    raw = st.get_document(out["doc_id"])["content"].encode("utf-8")
    return _ok(raw == A and sha256_bytes(raw) == sha256_bytes(A),
               expected_bytes=A.hex(), observed_sha256=sha256_bytes(raw))


def p05(ctx):
    st = _st(ctx)
    a = _doc(st, A, "a.txt", "臺北")
    b = _doc(st, B, "b.txt", "行程")
    r = st.patch_document(a["doc_id"], expected_revision=1, title="新標題")
    ok = (r["revision"] == 2 and r["changed"] is True
          and st.get_document(a["doc_id"])["title"] == "新標題"
          and st.get_document(b["doc_id"])["title"] == "行程")
    return _ok(ok, revision=r["revision"])


def p06(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    doc = _doc(st, category_id=cat["id"])
    d = st.get_document(doc["doc_id"])
    return _ok(d["category"] is not None and d["category"]["id"] == cat["id"], category=cat)


def p07(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    other = st.create_category("生活")
    d1 = _doc(st, A, "a.txt", "臺北", category_id=cat["id"])
    d2 = _doc(st, B, "b.txt", "行程", category_id=other["id"])
    ids = [d["doc_id"] for d in st.list_documents(category_id=cat["id"])]
    return _ok(ids == [d1["doc_id"]] and d2["doc_id"] not in ids, ids=ids)


def p08(ctx):
    st = _st(ctx)
    tag = st.create_tag("重要")
    doc = _doc(st)
    st.attach_tag(doc["doc_id"], tag["id"])
    tags = st.get_document(doc["doc_id"])["tags"]
    return _ok(len(tags) == 1 and tags[0]["id"] == tag["id"], tag=tag)


def p09(ctx):
    st = _st(ctx)
    tag = st.create_tag("重要")
    a = _doc(st, A, "a.txt", "臺北")
    b = _doc(st, B, "b.txt", "行程")
    st.attach_tag(a["doc_id"], tag["id"])
    ok = len(st.get_document(a["doc_id"])["tags"]) == 1 and st.get_document(b["doc_id"])["tags"] == []
    return _ok(ok)


def p10(ctx):
    st = _st(ctx)
    doc = _doc(st)
    t1 = st.create_tag("一")
    t2 = st.create_tag("二")
    st.attach_tag(doc["doc_id"], t1["id"])
    st.attach_tag(doc["doc_id"], t2["id"])
    st.detach_tag(doc["doc_id"], t1["id"])
    tags = [t["id"] for t in st.get_document(doc["doc_id"])["tags"]]
    return _ok(tags == [t2["id"]], tags=tags)


def p11(ctx):
    st = _st(ctx)
    a = _doc(st, "臺北會議記錄".encode(), "a.txt", "會議")
    _doc(st, "行程表".encode(), "b.txt", "行程")
    hits = st.list_documents(query="會議")
    return _ok([d["doc_id"] for d in hits] == [a["doc_id"]], hits=[d["doc_id"] for d in hits])


def p12(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    d1 = _doc(st, A, "a.txt", "臺北", category_id=cat["id"])
    d2 = _doc(st, B, "b.txt", "行程")
    ids = [d["doc_id"] for d in st.list_documents(category_id=cat["id"])]
    return _ok(ids == [d1["doc_id"]] and d2["doc_id"] not in ids, ids=ids)


def p13(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    tag = st.create_tag("重要")
    d1 = _doc(st, A, "a.txt", "臺北", category_id=cat["id"])
    st.attach_tag(d1["doc_id"], tag["id"])
    d2 = _doc(st, B, "b.txt", "行程", category_id=cat["id"])
    ids = [d["doc_id"] for d in st.list_documents(category_id=cat["id"], tag_id=tag["id"])]
    return _ok(ids == [d1["doc_id"]] and d2["doc_id"] not in ids, ids=ids)


def p14(ctx):
    st = _st(ctx)
    doc = _doc(st, source_ref="fixture")
    ex = st.export_document(doc["doc_id"])
    keys = {"schema_version", "doc_id", "file_name", "title", "source_ref",
            "category", "tags", "content", "content_sha256", "revision"}
    return _ok(set(ex) == keys and ex["schema_version"] == "poc0-export/v1", fields=sorted(ex))


def p15(ctx):
    st = _st(ctx)
    doc = _doc(st)
    st.delete_document(doc["doc_id"])
    listed = [d["doc_id"] for d in st.list_documents()]
    found, raised = _error_code(lambda: st.get_document(doc["doc_id"]))
    ok = doc["doc_id"] not in listed and raised and found == "NOT_FOUND"
    ok = ok and st.get_document(doc["doc_id"], include_deleted=True)["state"] == "deleted"
    return _ok(ok, listed=listed, error=found)


def p16(ctx):
    st = _st(ctx)
    a = _doc(st, A, "note.txt", "臺北")
    c = _doc(st, A, "renamed.txt", "原標題不得被覆")
    d = st.get_document(a["doc_id"])
    ok = (c["doc_id"] == a["doc_id"] and d["title"] == "臺北"
          and d["file_name"] == "note.txt" and d["revision"] == 1
          and len(st.list_documents()) == 1)
    return _ok(ok, doc_id=a["doc_id"], revision=d["revision"], active=len(st.list_documents()))


def p17(ctx):
    st = _st(ctx)
    a = _doc(st, A, "note.txt", "臺北")
    b = _doc(st, B, "note.txt", "行程")
    return _ok(a["doc_id"] != b["doc_id"] and len(st.list_documents()) == 2,
               ids=[a["doc_id"], b["doc_id"]])


def p18(ctx):
    st = _st(ctx)
    code, raised = _error_code(lambda: _doc(st, category_id=999))
    ok = raised and code == "INVALID_REFERENCE" and st.counts()["documents_active"] == 0
    return _ok(ok, error=code, rows=st.counts()["documents_active"])


def p19(ctx):
    st = _st(ctx)
    code, raised = _error_code(lambda: st.get_document(424242))
    ok = raised and code == "NOT_FOUND" and st.counts()["documents_active"] == 0
    return _ok(ok, error=code)


def p20(ctx):
    st = _st(ctx)
    items = st.list_documents(query="不存在")
    return _ok(items == [] and st.counts()["documents_active"] == 0, hits=len(items))


def p21(ctx):
    st = _st(ctx)
    doc = _doc(st)
    st.delete_document(doc["doc_id"])
    code, raised = _error_code(
        lambda: st.patch_document(doc["doc_id"], expected_revision=None, title="復活"))
    ok = (raised and code == "NOT_FOUND"
          and st.get_document(doc["doc_id"], include_deleted=True)["state"] == "deleted")
    return _ok(ok, error=code)


def p22(ctx):
    st = _st(ctx)
    doc = _doc(st)
    tag = st.create_tag("重要")
    first = st.attach_tag(doc["doc_id"], tag["id"])
    second = st.attach_tag(doc["doc_id"], tag["id"])
    ok = first["changed"] is True and second["changed"] is False and st.counts()["links"] == 1
    return _ok(ok, links=st.counts()["links"])


def p23(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    tag = st.create_tag("重要")
    doc = _doc(st, A, "note.txt", "臺北", source_ref="fixture", category_id=cat["id"])
    st.attach_tag(doc["doc_id"], tag["id"])
    ex = st.export_document(doc["doc_id"])
    ok = (ex["doc_id"] == doc["doc_id"] and ex["content"].encode() == A
          and ex["category"]["id"] == cat["id"] and ex["tags"][0]["id"] == tag["id"]
          and ex["content_sha256"] == sha256_bytes(A))
    return _ok(ok, sha=ex["content_sha256"])


def p24(ctx):
    st = _st(ctx)
    out = _doc(st, B, "note.txt", "行程")
    db = st.db_path
    del st
    again = Store(db)
    return _ok(again.get_document(out["doc_id"])["content"] == "行程", doc_id=out["doc_id"])


def p25(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    tag = st.create_tag("重要")
    doc = _doc(st, category_id=cat["id"])
    st.attach_tag(doc["doc_id"], tag["id"])
    again = Store(st.db_path).get_document(doc["doc_id"])
    ok = (again["category"]["label"] == "工作" and len(again["tags"]) == 1
          and again["tags"][0]["label"] == "重要")
    return _ok(ok)


def p26(ctx):
    st = _st(ctx)
    before = st.counts()
    try:
        with st.transaction() as cur:
            cur.execute(
                "INSERT INTO documents(file_name,title,source_ref,content,content_sha256,revision,state,created_at,updated_at)"
                " VALUES('x.txt','t','',X'41',?,'1','active','t','t')", (sha256_bytes(b"A"),))
            raise RuntimeError("simulated crash before commit")
    except RuntimeError:
        pass
    after = st.counts()
    return _ok(before == after, before=before, after=after)


def p27(ctx):
    st = _st(ctx)
    _doc(st, A, "a.txt", "臺北")
    out = maint.backup(st.db_path, ctx.workdir / "bk")
    m = out["manifest"]
    fields = {"schema_version", "store_id", "store_revision", "db_sha256", "byte_count", "counts"}
    ok = fields.issubset(m) and (ctx.workdir / "bk" / "state.json").is_file() \
        and len(m["db_sha256"]) == 64
    return _ok(ok, fields=sorted(m))


def p28(ctx):
    st = _st(ctx)
    cat = st.create_category("工作")
    tag = st.create_tag("重要")
    doc = _doc(st, category_id=cat["id"])
    st.attach_tag(doc["doc_id"], tag["id"])
    before = st.snapshot_state()
    maint.backup(st.db_path, ctx.workdir / "bk")
    restored = maint.restore_to_new(ctx.workdir / "bk", ctx.workdir / "new.db")
    after = Store(ctx.workdir / "new.db").snapshot_state()
    ok = before == after and restored["verified"] is True
    return _ok(ok, documents=len(after["documents"]))


def p29(ctx):
    st = _st(ctx)
    doc = _doc(st)
    maint.backup(st.db_path, ctx.workdir / "bk")
    original = (ctx.workdir / "bk" / "store.db").read_bytes()
    (ctx.workdir / "bk" / "store.db").write_bytes(b"corrupt")
    code, raised = _error_code(lambda: maint.restore_to_new(ctx.workdir / "bk", st.db_path))
    live_ok = [d["doc_id"] for d in Store(st.db_path).list_documents()] == [doc["doc_id"]]
    (ctx.workdir / "bk" / "store.db").write_bytes(original)
    return _ok(raised and code == "DIGEST_MISMATCH" and live_ok, error=code, live_ok=live_ok)


def p30(ctx):
    st = _st(ctx)
    first = _doc(st, A, "a.txt", "臺北")
    maint.backup(st.db_path, ctx.workdir / "bk")
    _doc(st, B, "b.txt", "行程")
    maint.restore_to_new(ctx.workdir / "bk", ctx.workdir / "restored.db")
    ids = [d["doc_id"] for d in Store(ctx.workdir / "restored.db").list_documents()]
    return _ok(ids == [first["doc_id"]], ids=ids)


def p31(ctx):
    from .cases import p0_31
    return p0_31(ctx)


def p32(ctx):
    from .cases import p0_32
    return p0_32(ctx)


def p33(ctx):
    st = _st(ctx)
    doc = _doc(st, A, "a.txt", "臺北")
    first = st.list_documents()[0]["title"]
    st.patch_document(doc["doc_id"], expected_revision=1, title="更新")
    second = Store(st.db_path).list_documents()[0]["title"]
    return _ok(first == "臺北" and second == "更新", first=first, after_refresh=second)


def p34(ctx):
    st = _st(ctx)
    a = _doc(st, A, "note.txt", "臺北")
    b = _doc(st, B, "note.txt", "行程")
    ca = st.get_document(a["doc_id"])["content"]
    cb = st.get_document(b["doc_id"])["content"]
    return _ok(ca == "臺北" and cb == "行程", a=ca, b=cb)


def p35(ctx):
    st = _st(ctx)
    doc = _doc(st)
    ex = st.export_document(doc["doc_id"])
    path = ctx.workdir / "export.json"
    path.write_text(json.dumps(ex, ensure_ascii=False), encoding="utf-8")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    ok = loaded["content"].encode("utf-8") == A and loaded["content_sha256"] == sha256_bytes(A)
    return _ok(ok, bytes=len(loaded["content"].encode("utf-8")))


def p36(ctx):
    st = _st(ctx)
    secret = "SYNTHETIC-SECRET-MARKER-123"
    code, raised = _error_code(
        lambda: _doc(st, secret.encode(), "a.txt", "t", category_id=12345))
    message = ""
    try:
        _doc(st, secret.encode(), "a.txt", "t", category_id=12345)
    except PaAsesError as exc:
        message = exc.message_zh
    ok = (raised and code == "INVALID_REFERENCE" and message
          and secret not in message and "Traceback" not in message)
    return _ok(ok, error=code)


def p37(ctx):
    st = _st(ctx)
    code, raised = _error_code(lambda: _doc(st, b"\xc3\x28", "broken.txt", "壞"))
    ok = (raised and code == "INVALID_UTF8"
          and st.counts()["documents_active"] == 0 and st.counts()["links"] == 0)
    return _ok(ok, error=code)


def p38(ctx):
    st = _st(ctx)
    exact = _doc(st, b"a" * 1_048_576, "limit.txt", "limit")
    before = st.counts()
    code, raised = _error_code(lambda: _doc(st, b"a" * 1_048_577, "over.txt", "over"))
    ok = raised and code == "TOO_LARGE" and exact["doc_id"] > 0 and st.counts() == before
    return _ok(ok, error=code, counts=st.counts())


def p39(ctx):
    st = _st(ctx)
    codes = []
    for payload in (b"", b" \n\t "):
        code, raised = _error_code(lambda p=payload: _doc(st, p, "a.txt", "t"))
        codes.append(code if raised else "ACCEPTED")
    ok = codes == ["EMPTY_DOCUMENT", "EMPTY_DOCUMENT"] and st.counts()["documents_active"] == 0
    return _ok(ok, codes=codes)


def p40(ctx):
    st = _st(ctx)
    _doc(st)
    os.chmod(st.db_path, stat.S_IREAD)
    try:
        code, raised = _error_code(lambda: _doc(st, B, "b.txt", "行程"))
    finally:
        os.chmod(st.db_path, stat.S_IREAD | stat.S_IWRITE)
    ok = (raised and code == "STORAGE_FAILED"
          and [d["title"] for d in Store(st.db_path).list_documents()] == ["臺北"])
    return _ok(ok, error=code)


def p41(ctx):
    st = _st(ctx)
    before = st.counts()
    code, raised = _error_code(lambda: st.attach_tag(999999, 999999))
    ok = raised and code == "NOT_FOUND" and st.counts() == before
    return _ok(ok, error=code)


def p42(ctx):
    st = _st(ctx)
    rejected = []
    for name in ("../../etc/passwd", "C:\\windows\\x.txt", "a/b.txt", "..\\x.txt"):
        code, raised = _error_code(lambda n=name: _doc(st, A, n, "t"))
        rejected.append(raised and code in ("PATH_DENIED", "INVALID_REFERENCE"))
    ok = all(rejected) and st.counts()["documents_active"] == 0
    return _ok(ok, rejected=rejected)


def p43(ctx):
    import socket
    real = socket.socket

    class Blocked(socket.socket):
        def __init__(self, *a, **k):
            raise RuntimeError("network attempted")

    socket.socket = Blocked
    try:
        st = _st(ctx)
        _doc(st)
        st.list_documents(query="臺")
        no_network = True
    except RuntimeError:
        no_network = False
    finally:
        socket.socket = real
    return _ok(no_network)


def p44(ctx):
    st = _st(ctx)
    rejected = []
    for name in ("CON", "a\x01b.txt", "  x.txt", "x:y.txt"):
        code, raised = _error_code(lambda n=name: _doc(st, A, n, "t"))
        rejected.append(raised)
    return _ok(all(rejected) and st.counts()["documents_active"] == 0, rejected=rejected)


def p45(ctx):
    st = _st(ctx)
    marker = "SYNTHETIC-SECRET-MARKER-123"
    doc = _doc(st, marker.encode(), "s.txt", "s")
    try:
        st.patch_document(doc["doc_id"], expected_revision=99, title="x")
        message = ""
    except PaAsesError as exc:
        message = str(exc) + exc.message_zh
    log = ctx.workdir / "events.log"
    logged = log.read_text(encoding="utf-8", errors="ignore") if log.exists() else ""
    ok = marker not in message and marker not in logged
    return _ok(ok)


def p46(ctx):
    st = _st(ctx)
    before = st.counts()
    code, raised = _error_code(lambda: st.delete_document(777))
    return _ok(raised and code == "NOT_FOUND" and st.counts() == before, error=code)


def p47(ctx):
    root = ctx.product_root
    if root is None:
        return _ok(False, reason="no product root")
    path = Path(root) / "delivery" / "START-HERE.md"
    if not path.is_file():
        return _ok(False, reason="START-HERE missing")
    text = path.read_text(encoding="utf-8")
    ok = ("start-poc0.ps1" in text and "127.0.0.1" in text
          and any("\u4e00" <= ch <= "\u9fff" for ch in text))
    return _ok(ok, bytes=len(text))


def p48(ctx):
    from .cases import p0_48
    return p0_48(ctx)


def p49(ctx):
    st = _st(ctx)
    doc = _doc(st, A, "a.txt", "臺北")
    cat = st.create_category("歸檔")
    st.patch_document(doc["doc_id"], expected_revision=1, category_id=cat["id"], set_category=True)
    d = st.get_document(doc["doc_id"])
    ok = (d["category"]["label"] == "歸檔" and d["content"] == "臺北"
          and len(st.list_documents()) == 1
          and st.export_document(doc["doc_id"])["content_sha256"] == sha256_bytes(A))
    return _ok(ok, revision=d["revision"])


def p50(ctx):
    from .deliver import build_dist, install, rollback
    root = ctx.product_root
    if root is None:
        return _ok(False, reason="no product root")
    dist = ctx.workdir / "dist"
    dest = ctx.workdir / "installed"
    m1 = build_dist(Path(root), dist)
    r1 = install(dist, dest)
    entry = (dest / "delivery" / "START-HERE.md").read_text(encoding="utf-8")
    install(dist, dest)
    back = rollback(dest)
    ok = (all(x["ok"] for x in r1["readback"]) and bool(entry)
          and back["restored_version"] == r1["version"] and len(m1["dist_digest"]) == 64)
    return _ok(ok, version=r1["version"], dist_digest=m1["dist_digest"])


RUNNERS = {f"SRC04:P0-{i:02d}": globals()[f"p{i:02d}"] for i in range(1, 51)}
POC0_IDS = list(RUNNERS)
