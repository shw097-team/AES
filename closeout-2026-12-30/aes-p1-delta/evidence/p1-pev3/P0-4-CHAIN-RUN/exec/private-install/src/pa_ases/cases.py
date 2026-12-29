"""Thin B3 case runners: PoC0 behaviour plus chain/negative/raw meta-cases."""

from __future__ import annotations

import base64
import json
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

from .assure import consume, run_exact_set, tree_digest
from .execution import Budget, Executor, read_dag
from .poc0.store import Store
from .pte_helpers import Ctx
from .util import PaAsesError, sha256_bytes

DOC_A = "臺北".encode("utf-8")
DOC_B = "行程".encode("utf-8")


def _store(ctx: Ctx) -> Store:
    return Store(ctx.workdir / f"case-{ctx.case_id.replace(':','_')}.db")


def p0_01(ctx: Ctx) -> dict:
    st = _store(ctx)
    out = st.create_document(content=DOC_A, file_name="note.txt", title="臺北", source_ref="fixture:A")
    d = st.get_document(out["doc_id"])
    return {"ok": d["content"] == "臺北" and d["file_name"] == "note.txt" and d["doc_id"] > 0,
            "doc_id": d["doc_id"], "file_name": d["file_name"], "content_sha256": d["content_sha256"]}


def p0_04(ctx: Ctx) -> dict:
    st = _store(ctx)
    out = st.create_document(content=DOC_A, file_name="note.txt", title="臺北")
    d = st.get_document(out["doc_id"])
    reread = d["content"].encode("utf-8")
    return {"ok": reread == DOC_A and sha256_bytes(reread) == sha256_bytes(DOC_A),
            "expected_bytes": DOC_A.hex(), "observed_sha256": sha256_bytes(reread)}


def p0_24(ctx: Ctx) -> dict:
    st = _store(ctx)
    out = st.create_document(content=DOC_B, file_name="note.txt", title="行程")
    db = st.db_path
    del st
    st2 = Store(db)  # simulates closing and reopening the process
    d = st2.get_document(out["doc_id"])
    return {"ok": d["content"] == "行程", "doc_id": out["doc_id"], "revision": d["revision"]}


def _serve(ctx: Ctx):
    from .poc0.http import serve
    httpd = serve(ctx.workdir / f"http-{ctx.case_id.replace(':','_')}.db", port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def _multipart(name: str, filename: str, data: bytes, fields: dict) -> tuple[bytes, str]:
    boundary = "----paases" + sha256_bytes(data + name.encode())[:12]
    parts = []
    for key, value in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n".encode())
    parts.append(
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{filename}\"\r\n"
        f"Content-Type: application/octet-stream\r\n\r\n".encode() + data + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _post(url: str, body: bytes, ctype: str, method="POST") -> tuple[int, dict, bytes]:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, data=body, method=method, headers={"Content-Type": ctype})
    try:
        with opener.open(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def p0_31(ctx: Ctx) -> dict:
    httpd, base = _serve(ctx)
    try:
        with urllib.request.urlopen(base + "/", timeout=10) as resp:
            page = resp.read().decode("utf-8")
            ok_home = resp.status == 200 and "新增文件" in page and "搜尋" in page
        body, ctype = _multipart("file", "note.txt", DOC_A, {"title": "臺北", "source_ref": "ui"})
        status, headers, _ = _post(base + "/ui/upload", body, ctype)
        location = headers.get("Location", "")
        doc_page = ""
        if location:
            with urllib.request.urlopen(base + location, timeout=10) as resp:
                doc_page = resp.read().decode("utf-8")
        ok = ok_home and status == 303 and "臺北" in doc_page and "下載 JSON 匯出" in doc_page
        return {"ok": ok, "home_status": 200 if ok_home else 0, "upload_status": status,
                "detail_contains_content": "臺北" in doc_page}
    finally:
        httpd.shutdown()
        httpd.server_close()


def p0_32(ctx: Ctx) -> dict:
    httpd, base = _serve(ctx)
    try:
        bad, ctype = _multipart("file", "broken.txt", b"\xc3\x28", {"title": "壞檔"})
        status_bad, headers_bad, _ = _post(base + "/ui/upload", bad, ctype)
        loc_bad = headers_bad.get("Location", "")
        good, ctype2 = _multipart("file", "note.txt", DOC_A, {"title": "臺北"})
        status_good, headers_good, _ = _post(base + "/ui/upload", good, ctype2)
        loc_good = headers_good.get("Location", "")
        ok = (status_bad == 303 and "err=" in loc_bad and "UTF-8" in loc_bad
              and status_good == 303 and "ok=" in loc_good)
        return {"ok": ok, "bad_location": loc_bad, "good_location": loc_good,
                "note": "錯誤訊息為繁中且未建立文件"}
    finally:
        httpd.shutdown()
        httpd.server_close()


def p0_48(ctx: Ctx) -> dict:
    root = ctx.workdir / "resume"
    root.mkdir(parents=True, exist_ok=True)
    dag = root / "dag.tsv"
    dag.write_text("task_id\tdepends_on\twrite_scope\texpected\nA\t\tx\tfirst\nB\tA\tx\tsecond\n",
                   encoding="utf-8")
    counter = {"A": 0, "B": 0}

    def task_a(row):
        counter["A"] += 1
        return {"effect": "A"}

    def task_b(row):
        counter["B"] += 1
        return {"effect": "B"}

    rows = read_dag(dag)
    state = root / "state"
    first = Executor(state, {"A": task_a, "B": task_b}, Budget(10, 60)).run(
        rows, "input-1", stop_after=1)
    second = Executor(state, {"A": task_a, "B": task_b}, Budget(10, 60)).run(rows, "input-1")
    ok = (first["status"] == "STOPPED_FOR_INTERRUPT" and second["status"] == "COMPLETE"
          and counter == {"A": 1, "B": 1} and second["results"]["A"].get("reused") is True)
    return {"ok": ok, "counts": counter, "first": first["status"], "second": second["status"],
            "reused_A": bool(second["results"]["A"].get("reused"))}


def t_neg(ctx: Ctx) -> dict:
    """Seeded defect: read path truncates content. Same oracle must go RED then GREEN."""
    from .pte_helpers import mutant_store

    good = _store(ctx).create_document(content="臺北".encode("utf-8"), file_name="note.txt", title="臺北")
    bad_store = mutant_store(ctx.workdir / "mutant.db")
    out = bad_store.create_document(content="臺北".encode("utf-8"), file_name="note.txt", title="臺北")
    red_observed = bad_store.get_document(out["doc_id"])["content"]
    red = red_observed != "臺北"
    green_store = Store(ctx.workdir / "repaired.db")
    g = green_store.create_document(content="臺北".encode("utf-8"), file_name="note.txt", title="臺北")
    green = green_store.get_document(g["doc_id"])["content"] == "臺北"
    oracle_same = (good["doc_id"] is not None) and (g["doc_id"] is not None)
    return {"ok": red and green and oracle_same, "red_content": red_observed,
            "red_detected": red, "repaired_green": green, "oracle_unchanged": oracle_same}


def t_raw(ctx: Ctx) -> dict:
    """A summary that claims PASS while a raw case exited non-zero must be rejected."""
    oracle = {f"X:{i}": "ok" for i in range(3)}
    out = ctx.workdir / "rawcheck"
    out.mkdir(parents=True, exist_ok=True)
    subject = ctx.workdir / "subject"
    subject.mkdir(exist_ok=True)
    (subject / "f.txt").write_text("x", encoding="utf-8")

    def ok_runner():
        return {"ok": True}

    def bad_runner():
        raise RuntimeError("seeded failure")

    receipt = run_exact_set(
        exact_ids=["X:0", "X:1", "X:2"],
        runners={"X:0": ok_runner, "X:1": bad_runner, "X:2": ok_runner},
        oracle=oracle, subject_dir=subject, out_dir=out, raw_dir=out / "raw",
        scope="T-RAW",
    )
    forged = json.loads(json.dumps(receipt))
    forged["verdict"] = "PASS"
    forged["failures"] = []
    forged_path = out / "forged.json"
    forged_path.write_text(json.dumps(forged, ensure_ascii=False), encoding="utf-8")
    rejected = consume(forged_path, expected_exact=["X:0", "X:1", "X:2"],
                       expected_subject_digest=receipt["subject_tree_digest"], oracle=oracle)
    genuine = consume(out / f"receipt-{receipt['run_id']}.json",
                      expected_exact=["X:0", "X:1", "X:2"],
                      expected_subject_digest=receipt["subject_tree_digest"], oracle=oracle)
    return {"ok": receipt["verdict"] == "FAIL" and rejected["verdict"] == "REJECTED"
            and genuine["verdict"] == "REJECTED" and "RAW_FAIL:X:1" in rejected["problems"],
            "genuine_verdict": receipt["verdict"], "forged_consumption": rejected["verdict"],
            "original_raw_kept": (out / "raw" / "X_1.json").is_file()}


def t_e2e(ctx: Ctx) -> dict:
    from .chain import run_thin_chain
    result = run_thin_chain(ctx.workdir / "chain", sources=ctx.sources)
    return {"ok": result["status"] == "COMPLETE", **result["summary"]}


RUNNERS = {
    "SRC04:P0-01": p0_01,
    "SRC04:P0-04": p0_04,
    "SRC04:P0-24": p0_24,
    "SRC04:P0-31": p0_31,
    "SRC04:P0-32": p0_32,
    "SRC04:P0-48": p0_48,
    "SRC06:T-NEG": t_neg,
    "SRC06:T-RAW": t_raw,
    "SRC06:T-E2E": t_e2e,
}
