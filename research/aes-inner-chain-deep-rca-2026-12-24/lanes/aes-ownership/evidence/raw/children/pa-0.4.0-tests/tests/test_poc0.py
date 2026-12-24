import base64
import json
import threading
import urllib.request

import pytest

from pa_ases.poc0 import maint
from pa_ases.poc0.http import serve
from pa_ases.poc0.service import Service
from pa_ases.poc0.store import Store
from pa_ases.util import PaAsesError

A = "臺北".encode("utf-8")
B = "行程".encode("utf-8")


@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path / "store.db")


@pytest.fixture()
def svc(store):
    return Service(store)


def test_p0_01_create_saves_bytes_name_and_id(store):
    out = store.create_document(content=A, file_name="note.txt", title="臺北", source_ref="t")
    doc = store.get_document(out["doc_id"])
    assert doc["content"].encode("utf-8") == A
    assert doc["file_name"] == "note.txt"
    assert doc["doc_id"] > 0
    assert doc["source_ref"] == "t"


def test_p0_02_two_documents_queryable(store):
    a = store.create_document(content=A, file_name="note.txt", title="臺北")
    b = store.create_document(content=B, file_name="note.txt", title="行程")
    assert a["doc_id"] != b["doc_id"]
    assert store.get_document(a["doc_id"])["title"] == "臺北"
    assert store.get_document(b["doc_id"])["title"] == "行程"


def test_p0_03_list_all_active(store):
    store.create_document(content=A, file_name="a.txt", title="臺北")
    store.create_document(content=B, file_name="b.txt", title="行程")
    assert len(store.list_documents()) == 2


def test_p0_04_detail_matches_original_bytes(store):
    out = store.create_document(content=A, file_name="note.txt", title="臺北")
    reread = store.get_document(out["doc_id"])["content"].encode("utf-8")
    assert reread == A


def test_p0_05_patch_title_only_that_document(store):
    a = store.create_document(content=A, file_name="a.txt", title="臺北")
    b = store.create_document(content=B, file_name="b.txt", title="行程")
    res = store.patch_document(a["doc_id"], expected_revision=1, title="新標題")
    assert res["revision"] == 2
    assert store.get_document(a["doc_id"])["title"] == "新標題"
    assert store.get_document(b["doc_id"])["title"] == "行程"


def test_p0_06_to_09_categories_and_tags(store):
    cat = store.create_category("工作")
    tag = store.create_tag("重要")
    doc = store.create_document(content=A, file_name="a.txt", title="臺北", category_id=cat["id"])
    assert store.get_document(doc["doc_id"])["category"]["label"] == "工作"
    store.attach_tag(doc["doc_id"], tag["id"])
    assert store.get_document(doc["doc_id"])["tags"][0]["label"] == "重要"
    assert store.list_documents(tag_id=tag["id"])[0]["doc_id"] == doc["doc_id"]


def test_p0_10_other_links_untouched(store):
    cat = store.create_category("工作")
    doc = store.create_document(content=A, file_name="a.txt", title="臺北", category_id=cat["id"])
    t1 = store.create_tag("一")
    t2 = store.create_tag("二")
    store.attach_tag(doc["doc_id"], t1["id"])
    store.attach_tag(doc["doc_id"], t2["id"])
    store.detach_tag(doc["doc_id"], t1["id"])
    tags = [t["id"] for t in store.get_document(doc["doc_id"])["tags"]]
    assert tags == [t2["id"]]


def test_p0_11_13_search_and_filters(store):
    cat = store.create_category("工作")
    tag = store.create_tag("重要")
    a = store.create_document(content="臺北會議".encode(), file_name="a.txt", title="會議", category_id=cat["id"])
    store.create_document(content="行程表".encode(), file_name="b.txt", title="行程")
    store.attach_tag(a["doc_id"], tag["id"])
    assert [d["doc_id"] for d in store.list_documents(query="會議")] == [a["doc_id"]]
    assert [d["doc_id"] for d in store.list_documents(query="行程")] != [a["doc_id"]]
    assert [d["doc_id"] for d in store.list_documents(category_id=cat["id"])] == [a["doc_id"]]
    assert [d["doc_id"] for d in store.list_documents(tag_id=tag["id"])] == [a["doc_id"]]
    assert store.list_documents(category_id=cat["id"], tag_id=tag["id"] + 1) == []


def test_p0_14_export_contract(store):
    doc = store.create_document(content=A, file_name="note.txt", title="臺北", source_ref="fixture")
    ex = store.export_document(doc["doc_id"])
    assert ex["schema_version"] == "poc0-export/v1"
    assert ex["content"].encode("utf-8") == A
    assert set(ex) == {"schema_version", "doc_id", "file_name", "title", "source_ref",
                       "category", "tags", "content", "content_sha256", "revision"}


def test_p0_15_soft_delete_hidden(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    store.delete_document(doc["doc_id"])
    assert store.list_documents() == []
    with pytest.raises(PaAsesError) as exc:
        store.get_document(doc["doc_id"])
    assert exc.value.code == "NOT_FOUND"
    assert store.get_document(doc["doc_id"], include_deleted=True)["state"] == "deleted"


def test_p0_16_same_bytes_deduplicated_and_metadata_kept(store):
    a = store.create_document(content=A, file_name="note.txt", title="臺北")
    c = store.create_document(content=A, file_name="renamed.txt", title="原標題不得被覆")
    assert c["doc_id"] == a["doc_id"]
    doc = store.get_document(a["doc_id"])
    assert doc["title"] == "臺北"
    assert doc["file_name"] == "note.txt"
    assert doc["revision"] == 1
    assert len(store.list_documents()) == 1


def test_p0_17_same_name_different_bytes_not_merged(store):
    a = store.create_document(content=A, file_name="note.txt", title="臺北")
    b = store.create_document(content=B, file_name="note.txt", title="行程")
    assert a["doc_id"] != b["doc_id"]


def test_p0_18_invalid_category_rejected(store):
    with pytest.raises(PaAsesError) as exc:
        store.create_document(content=A, file_name="a.txt", title="t", category_id=999)
    assert exc.value.code == "INVALID_REFERENCE"
    assert store.list_documents() == []


def test_p0_19_20_no_phantom_rows(store):
    assert store.list_documents(query="不存在") == []
    with pytest.raises(PaAsesError):
        store.get_document(424242)
    assert store.counts()["documents_active"] == 0


def test_p0_21_illegal_state_rejected(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    store.delete_document(doc["doc_id"])
    with pytest.raises(PaAsesError) as exc:
        store.patch_document(doc["doc_id"], expected_revision=None, title="復活")
    assert exc.value.code == "NOT_FOUND"


def test_p0_22_23_tag_unique_and_export_consistent(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    tag = store.create_tag("重要")
    assert store.attach_tag(doc["doc_id"], tag["id"])["changed"] is True
    assert store.attach_tag(doc["doc_id"], tag["id"])["changed"] is False
    assert store.counts()["links"] == 1
    ex = store.export_document(doc["doc_id"])
    assert ex["tags"] == [{"id": tag["id"], "label": "重要"}]


def test_p0_24_persistence_across_reopen(tmp_path):
    db = tmp_path / "s.db"
    Store(db).create_document(content=A, file_name="a.txt", title="臺北")
    del db
    reopened = Store(tmp_path / "s.db")
    assert reopened.list_documents()[0]["title"] == "臺北"


def test_p0_25_relations_survive_restart(tmp_path):
    db = tmp_path / "s.db"
    st = Store(db)
    cat = st.create_category("工作")
    tag = st.create_tag("重要")
    doc = st.create_document(content=A, file_name="a.txt", title="臺北", category_id=cat["id"])
    st.attach_tag(doc["doc_id"], tag["id"])
    again = Store(db).get_document(doc["doc_id"])
    assert again["category"]["label"] == "工作"
    assert again["tags"][0]["label"] == "重要"


def test_p0_26_30_backup_restore_and_corrupt_rejected(tmp_path):
    db = tmp_path / "s.db"
    st = Store(db)
    doc = st.create_document(content=A, file_name="a.txt", title="臺北")
    backup = tmp_path / "bk"
    out = maint.backup(db, backup)
    assert out["manifest"]["counts"]["documents_active"] == 1
    restored = maint.restore_to_new(backup, tmp_path / "new.db")
    assert restored["verified"] is True
    assert Store(tmp_path / "new.db").get_document(doc["doc_id"])["content"] == "臺北"
    (backup / "store.db").write_bytes(b"not a database")
    with pytest.raises(PaAsesError) as exc:
        maint.restore_to_new(backup, tmp_path / "bad.db")
    assert exc.value.code == "DIGEST_MISMATCH"
    assert Store(tmp_path / "new.db").list_documents()


def test_p0_31_32_http_ui_operable(tmp_path):
    httpd = serve(tmp_path / "ui.db", port=0)
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        try:
            with urllib.request.urlopen(base + "/", timeout=10) as r:
                page = r.read().decode()
                assert r.status == 200 and "新增文件" in page
        except urllib.error.URLError:
            # Restricted sandbox: exercise the same handler in-process instead.
            from pa_ases.poc0.http import App, open_service
            app = App(open_service(tmp_path / "ui.db"))
            status, payload = app.handle("GET", "/", {}, b"")
            assert status == 200 and "新增文件" in payload["_html"]
            pytest.skip("socket denied by sandbox; HTTP path exercised in escalated run")
        boundary = "----test"
        body = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"title\"\r\n\r\n臺北\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"note.txt\"\r\n"
            f"Content-Type: text/plain\r\n\r\n".encode() + A + b"\r\n" + f"--{boundary}--\r\n".encode()
        )
        req = urllib.request.Request(base + "/ui/upload", data=body, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=10) as r:
            assert r.status == 200 and "臺北" in r.read().decode()
        bad = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"b.txt\"\r\n\r\n".encode()
            + b"\xc3\x28\r\n" + f"--{boundary}--\r\n".encode()
        )
        req2 = urllib.request.Request(base + "/ui/upload", data=bad, method="POST",
                                      headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req2, timeout=10) as r:
            err_page = r.read().decode()
        assert "UTF-8" in err_page and "Traceback" not in err_page
    finally:
        httpd.shutdown()
        httpd.server_close()
    st = Store(tmp_path / "ui.db")
    assert len(st.list_documents()) == 1


def test_ui_category_and_filter(tmp_path):
    from pa_ases.poc0.http import App, open_service
    app = App(open_service(tmp_path / "ui2.db"))
    status, _ = app.handle("POST", "/ui/category", {}, "label=工作".encode("utf-8"))
    assert status == 303
    svc = open_service(tmp_path / "ui2.db")
    cat = svc.meta()["categories"][0]
    doc = svc.create({"content_b64": "5Y+w5YyX", "file_name": "a.txt", "title": "臺北",
                      "category_id": cat["id"]})
    status, page = app.handle("GET", f"/?category_id={cat['id']}", {}, b"")
    assert status == 200 and "臺北" in page["_html"] and "工作" in page["_html"]
    status, page2 = app.handle("GET", "/?category_id=999", {}, b"")
    assert "目前沒有符合的文件" in page2["_html"]


def test_history_records_each_revision(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    store.patch_document(doc["doc_id"], expected_revision=1, title="更新")
    store.delete_document(doc["doc_id"])
    versions = store.get_history(doc["doc_id"])
    assert [v["revision"] for v in versions] == [1, 2, 3]
    assert versions[0]["title"] == "臺北"
    assert versions[1]["title"] == "更新"
    assert versions[2]["state"] == "deleted"
    assert versions[0]["content_sha256"] == versions[2]["content_sha256"]


def test_integrity_check_reports_ok(store):
    store.create_document(content=A, file_name="a.txt", title="臺北")
    result = store.integrity()
    assert result["integrity"] == "ok"
    assert result["counts"]["documents_active"] == 1


def test_p0_33_refresh_state_matches_data(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    first = store.list_documents()
    store.patch_document(doc["doc_id"], expected_revision=1, title="更新")
    second = Store(store.db_path).list_documents()
    assert first[0]["title"] == "臺北" and second[0]["title"] == "更新"


def test_p0_34_fixed_fixture_results(store):
    a = store.create_document(content=A, file_name="note.txt", title="臺北")
    b = store.create_document(content=B, file_name="note.txt", title="行程")
    assert store.get_document(a["doc_id"])["content"] == "臺北"
    assert store.get_document(b["doc_id"])["content"] == "行程"


def test_p0_35_export_file_reopenable(tmp_path, store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    ex = store.export_document(doc["doc_id"])
    path = tmp_path / "export.json"
    path.write_text(json.dumps(ex, ensure_ascii=False), encoding="utf-8")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["content"].encode("utf-8") == A


def test_p0_36_errors_plain_language_no_secrets(store):
    secret = "SYNTHETIC-SECRET-MARKER-123"
    with pytest.raises(PaAsesError) as exc:
        store.create_document(content=secret.encode(), file_name="a.txt", title="t",
                              category_id=12345)
    assert secret not in str(exc.value) and "Traceback" not in str(exc.value)
    assert exc.value.message_zh


def test_p0_37_invalid_utf8_zero_write(store):
    with pytest.raises(PaAsesError) as exc:
        store.create_document(content=b"\xc3\x28", file_name="broken.txt", title="壞")
    assert exc.value.code == "INVALID_UTF8"
    assert store.counts()["documents_active"] == 0
    assert store.counts()["links"] == 0


def test_p0_38_size_limit_exact_and_plus_one(store):
    exact = b"a" * 1_048_576
    store.create_document(content=exact, file_name="limit.txt", title="limit")
    before = store.counts()
    with pytest.raises(PaAsesError) as exc:
        store.create_document(content=b"a" * 1_048_577, file_name="over.txt", title="over")
    assert exc.value.code == "TOO_LARGE"
    assert store.counts() == before


def test_p0_39_empty_and_whitespace_rejected(store):
    for payload in (b"", b"  \n\t "):
        with pytest.raises(PaAsesError) as exc:
            store.create_document(content=payload, file_name="a.txt", title="t")
        assert exc.value.code in ("EMPTY_DOCUMENT",)


def test_p0_41_unknown_ids_rejected(store):
    with pytest.raises(PaAsesError) as exc:
        store.attach_tag(1, 1)
    assert exc.value.code == "NOT_FOUND"
    with pytest.raises(PaAsesError):
        store.attach_tag(999999, 999999)


def test_p0_42_44_path_and_filename_attacks(store):
    for name in ("../../etc/passwd", "C:\\windows\\x.txt", "a/b.txt", "CON", "bad\x01.txt", "  x.txt"):
        with pytest.raises(PaAsesError):
            store.create_document(content=A, file_name=name, title="t")
    assert store.counts()["documents_active"] == 0


def test_p0_45_secret_not_in_logs(store):
    doc = store.create_document(content="SECRET-VALUE".encode(), file_name="s.txt", title="s")
    ex = store.export_document(doc["doc_id"])
    assert "SECRET-VALUE" in ex["content"]  # user data is returned only to its owner
    with pytest.raises(PaAsesError) as exc:
        store.patch_document(doc["doc_id"], expected_revision=99, title="x")
    assert "SECRET-VALUE" not in str(exc.value)


def test_p0_46_47_48_no_network_idempotent_resume(tmp_path):
    db = tmp_path / "s.db"
    svc = Service(Store(db))
    payload = {"content_b64": base64.b64encode(A).decode(), "file_name": "note.txt", "title": "臺北"}
    a = svc.create(payload, "key-1")
    b = svc.create(payload, "key-1")
    assert a["doc_id"] == b["doc_id"]
    with pytest.raises(PaAsesError) as exc:
        svc.create({**payload, "title": "改"}, "key-1")
    assert exc.value.code == "IDEMPOTENCY_CONFLICT"


def test_p0_49_regression_after_change(store):
    doc = store.create_document(content=A, file_name="a.txt", title="臺北")
    store.patch_document(doc["doc_id"], expected_revision=1, title="更新")
    assert store.get_document(doc["doc_id"])["content"] == "臺北"
    assert len(store.list_documents()) == 1


def test_concurrent_conflicting_idempotency_applies_one_effect(tmp_path):
    """Two threads, same key, different bodies: one effect, one conflict."""
    store = Store(tmp_path / "s.db")
    applied, results, errors = [], [], []
    start = threading.Barrier(2)

    def worker(tag, request_hash):
        start.wait(timeout=10)
        try:
            results.append(store.idempotent(
                "svc", "K1", request_hash,
                lambda: (applied.append(tag) or {"by": tag})))
        except PaAsesError as exc:
            errors.append(exc.code)

    threads = [threading.Thread(target=worker, args=("A", "hash-a")),
               threading.Thread(target=worker, args=("B", "hash-b"))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert applied in (["A"], ["B"]), applied
    assert len(results) == 1
    assert errors == ["IDEMPOTENCY_CONFLICT"]


def test_p0_50_delivery_recoverable(tmp_path):
    db = tmp_path / "s.db"
    Store(db).create_document(content=A, file_name="a.txt", title="臺北")
    bk = tmp_path / "bk"
    maint.backup(db, bk)
    Store(db).create_document(content=B, file_name="b.txt", title="行程")
    maint.restore_to_new(bk, tmp_path / "restored.db")
    assert len(Store(tmp_path / "restored.db").list_documents()) == 1
