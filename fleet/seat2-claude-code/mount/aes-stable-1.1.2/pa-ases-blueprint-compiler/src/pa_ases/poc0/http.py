"""Private local HTTP surface: JSON API plus a Traditional-Chinese HTML UI."""

from __future__ import annotations

import html
import json
import re
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from ..util import PaAsesError, sha256_bytes
from .service import Service, open_service

ERROR_ZH = {
    "TOO_LARGE": "檔案太大（上限 1 MB）",
    "INVALID_UTF8": "內容必須是有效的 UTF-8 文字檔",
    "EMPTY_DOCUMENT": "文件內容不可空白",
    "PATH_DENIED": "檔名或路徑不合法",
    "INVALID_REFERENCE": "關聯對象不存在或格式不符",
    "NOT_FOUND": "找不到資料",
    "VERSION_CONFLICT": "資料已被修改，請重新整理後再試",
    "DUPLICATE_DELETED": "相同內容的舊文件已刪除，未建立新檔",
    "IDEMPOTENCY_CONFLICT": "重複請求但內容不同，已拒絕",
    "STORAGE_FAILED": "儲存失敗，既有資料未變更",
}

PAGE = """<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · PA-ASES 文件庫</title>
<style>
 body{{font-family:"Microsoft JhengHei",system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1c1f23}}
 header{{background:#1f3b57;color:#fff;padding:14px 20px;display:flex;gap:16px;align-items:center}}
 header a{{color:#dbe9f5;text-decoration:none}}
 main{{max-width:900px;margin:24px auto;background:#fff;padding:24px;border-radius:10px;box-shadow:0 1px 4px #0002}}
 table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #e3e6ea;padding:8px;text-align:left}}
 input,textarea,select{{font:inherit;padding:6px;width:100%;box-sizing:border-box}}
 button{{font:inherit;padding:7px 14px;background:#1f6feb;color:#fff;border:0;border-radius:6px;cursor:pointer}}
 .flash{{background:#e6f4ea;border:1px solid #b7dfc2;padding:10px;border-radius:6px;margin-bottom:16px}}
 .err{{background:#fdecea;border:1px solid #f5c2c0;padding:10px;border-radius:6px;margin-bottom:16px}}
 .pre{{white-space:pre-wrap;background:#f8f9fa;border:1px solid #e3e6ea;padding:12px;border-radius:6px}}
 .muted{{color:#666;font-size:.9em}}
</style></head><body>
<header><strong>PA-ASES 私人文件庫</strong>
<a href="/">首頁</a><a href="/new">新增文件</a><a href="/api">API 說明</a>
<span class="muted" style="margin-left:auto;color:#b9c6d2">本機私人使用</span></header>
<main>{body}</main></body></html>"""


def esc(value) -> str:
    return html.escape("" if value is None else str(value))


class App:
    def __init__(self, service: Service):
        self.service = service

    # ---- routing -------------------------------------------------
    def handle(self, method: str, raw_path: str, headers: dict, body: bytes):
        parsed = urlparse(raw_path)
        path = parsed.path.rstrip("/") or "/"
        qs = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        if path.startswith("/v1/"):
            return self._api(method, path, qs, headers, body)
        return self._ui(method, path, qs, headers, body)

    # ---- JSON API ------------------------------------------------
    def _api(self, method, path, qs, headers, body):
        try:
            data = json.loads(body.decode("utf-8")) if body else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self._err(400, PaAsesError("SCHEMA_UNSUPPORTED", "請求不是有效 JSON"), path)
        key = headers.get("x-idempotency-key") or headers.get("X-Idempotency-Key")
        try:
            if path == "/v1/health":
                return 200, {"ok": True, "store_revision": self.service.store.store_revision()}
            if path == "/v1/meta":
                return 200, self.service.meta()
            if path == "/v1/documents":
                if method == "GET":
                    return 200, self.service.list(
                        qs.get("query", ""),
                        int(qs["category_id"]) if qs.get("category_id") else None,
                        int(qs["tag_id"]) if qs.get("tag_id") else None,
                    )
                if method == "POST":
                    return 201, self.service.create(data, key)
            m = re.fullmatch(r"/v1/documents/(\d+)", path)
            if m:
                doc_id = int(m.group(1))
                if method == "GET":
                    return 200, self.service.detail(doc_id)
                if method == "PATCH":
                    return 200, self.service.patch(doc_id, data, key)
                if method == "DELETE":
                    return 200, self.service.delete(doc_id, data, key)
            m = re.fullmatch(r"/v1/documents/(\d+)/export", path)
            if m and method == "GET":
                return 200, self.service.export(int(m.group(1)))
            m = re.fullmatch(r"/v1/documents/(\d+)/history", path)
            if m and method == "GET":
                return 200, self.service.history(int(m.group(1)))
            if path == "/v1/categories" and method == "POST":
                return 201, self.service.category(data.get("label", ""))
            if path == "/v1/tags" and method == "POST":
                return 201, self.service.tag(data.get("label", ""))
            m = re.fullmatch(r"/v1/documents/(\d+)/tags/(\d+)", path)
            if m:
                doc_id, tag_id = int(m.group(1)), int(m.group(2))
                if method == "PUT":
                    return 200, self.service.attach(doc_id, tag_id)
                if method == "DELETE":
                    return 200, self.service.detach(doc_id, tag_id)
            return self._err(404, PaAsesError("NOT_FOUND", "沒有這個 API"), path)
        except PaAsesError as exc:
            code = 409 if exc.code in ("VERSION_CONFLICT", "IDEMPOTENCY_CONFLICT", "DUPLICATE_DELETED") else (
                413 if exc.code == "TOO_LARGE" else (404 if exc.code == "NOT_FOUND" else 400))
            return self._err(code, exc, path)

    def _err(self, status, exc: PaAsesError, path):
        payload = {"code": exc.code, "message_zh": exc.message_zh,
                   "request_ref": sha256_bytes((path + str(time.time())).encode())[:12]}
        return status, payload

    # ---- HTML UI -------------------------------------------------
    def _ui(self, method, path, qs, headers, body):
        flash, error = qs.get("ok"), qs.get("err")
        try:
            if method == "GET" and path == "/":
                return self._page("首頁", self._list_body(qs, flash, error))
            if method == "GET" and path == "/new":
                return self._page("新增文件", self._new_body(error))
            if method == "POST" and path == "/ui/upload":
                fields, files = _parse_multipart(headers, body)
                f = files.get("file")
                if not f or not f[1]:
                    raise PaAsesError("INVALID_REFERENCE", "請選擇一個 UTF-8 文字檔")
                result = self.service.create({
                    "content_b64": __import__("base64").b64encode(f[1]).decode("ascii"),
                    "file_name": f[0] or fields.get("file_name", "document.txt"),
                    "title": fields.get("title", ""),
                    "source_ref": fields.get("source_ref", ""),
                    "category_id": int(fields["category_id"]) if fields.get("category_id") else None,
                })
                return 303, {"Location": f"/doc/{result['doc_id']}?ok=" + ("已存在相同內容，未重複建立" if result.get("deduplicated") else "已儲存")}
            m = re.fullmatch(r"/doc/(\d+)", path)
            if m and method == "GET":
                return self._page("文件", self._detail_body(int(m.group(1)), flash, error))
            m = re.fullmatch(r"/doc/(\d+)/export", path)
            if m and method == "GET":
                data = self.service.export(int(m.group(1)))
                return 200, {"_raw": json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
                             "_type": "application/json; charset=utf-8",
                             "_download": f"export-{data['doc_id']}.json"}
            if method == "POST":
                m = re.fullmatch(r"/ui/doc/(\d+)/title", path)
                if m:
                    fields = _parse_form(body)
                    out = self.service.patch(int(m.group(1)), {
                        "title": fields.get("title", ""),
                        "expected_revision": int(fields.get("expected_revision") or 0) or None,
                    })
                    return 303, {"Location": f"/doc/{m.group(1)}?ok=已更新標題（版本 {out['revision']}）"}
                m = re.fullmatch(r"/ui/doc/(\d+)/tag", path)
                if m:
                    fields = _parse_form(body)
                    tag = self.service.tag(fields.get("label", ""))
                    self.service.attach(int(m.group(1)), tag["id"])
                    return 303, {"Location": f"/doc/{m.group(1)}?ok=已加上標籤"}
                m = re.fullmatch(r"/ui/doc/(\d+)/delete", path)
                if m:
                    self.service.delete(int(m.group(1)))
                    return 303, {"Location": "/?ok=文件已刪除（可由備份復原）"}
                if path == "/ui/category":
                    fields = _parse_form(body)
                    out = self.service.category(fields.get("label", ""))
                    return 303, {"Location": "/?ok=分類已建立：" + out["label"]}
                if path == "/ui/tag":
                    fields = _parse_form(body)
                    out = self.service.tag(fields.get("label", ""))
                    return 303, {"Location": "/?ok=標籤已建立：" + out["label"]}
            if method == "GET" and path == "/api":
                return self._page("API 說明", self._api_body())
            return self._page("找不到", "<h2>找不到頁面</h2><p><a href='/'>回首页</a></p>"), 404
        except PaAsesError as exc:
            msg = exc.message_zh
            if path.startswith("/ui/"):
                return 303, {"Location": "/?err=" + msg}
            return self._page("錯誤", f"<div class='err'>{esc(msg)}<br><span class='muted'>代碼：{esc(exc.code)}</span></div><p><a href='/'>回首页</a></p>"), 400

    def _page(self, title, body, status=200):
        return status, {"_html": PAGE.format(title=esc(title), body=body)}

    def _list_body(self, qs, flash, error):
        cat_raw, tag_raw = qs.get("category_id", ""), qs.get("tag_id", "")
        cat_id = int(cat_raw) if cat_raw.isdigit() else None
        tag_id = int(tag_raw) if tag_raw.isdigit() else None
        items = self.service.list(qs.get("query", ""), cat_id, tag_id)["items"]
        meta = self.service.meta()
        cats = "".join(
            f"<option value='{c['id']}'{' selected' if c['id'] == cat_id else ''}>{esc(c['label'])}</option>"
            for c in meta["categories"])
        tags = "".join(
            f"<option value='{t['id']}'{' selected' if t['id'] == tag_id else ''}>#{esc(t['label'])}</option>"
            for t in meta["tags"])
        rows = "".join(
            f"<tr><td>{d['doc_id']}</td><td><a href='/doc/{d['doc_id']}'>{esc(d['title'])}</a></td>"
            f"<td>{esc(d['file_name'])}</td><td>{d['revision']}</td></tr>" for d in items
        ) or "<tr><td colspan='4' class='muted'>目前沒有符合的文件</td></tr>"
        return (
            (f"<div class='flash'>{esc(flash)}</div>" if flash else "") +
            (f"<div class='err'>{esc(error)}</div>" if error else "") +
            "<form method='get' action='/'><label>搜尋標題或內容<input name='query' value='"
            + esc(qs.get("query", "")) + "'></label>"
            "<p><label>分類<select name='category_id'><option value=''>（全部）</option>" + cats + "</select></label> "
            "<label>標籤<select name='tag_id'><option value=''>（全部）</option>" + tags + "</select></label> "
            "<button>篩選</button></p></form>"
            "<div style='display:flex;gap:24px;margin:12px 0'>"
            "<form method='post' action='/ui/category'><label>新增分類<input name='label' placeholder='例如：工作'></label><button>建立</button></form>"
            "<form method='post' action='/ui/tag'><label>新增標籤<input name='label' placeholder='例如：重要'></label><button>建立</button></form>"
            "</div>"
            "<table><tr><th>編號</th><th>標題</th><th>檔名</th><th>版本</th></tr>" + rows + "</table>"
        )

    def _new_body(self, error):
        cats = self.service.meta()["categories"]
        opts = "".join(f"<option value='{c['id']}'>{esc(c['label'])}</option>" for c in cats)
        return (
            (f"<div class='err'>{esc(error)}</div>" if error else "") +
            "<form method='post' action='/ui/upload' enctype='multipart/form-data'>"
            "<p><label>選擇 UTF-8 文字檔<input type='file' name='file' required></label></p>"
            "<p><label>標題（可留空，預設用檔名）<input name='title'></label></p>"
            "<p><label>來源說明<input name='source_ref'></label></p>"
            "<p><label>分類（可留空）<select name='category_id'><option value=''>（無）</option>" + opts + "</select></label></p>"
            "<p><button>儲存</button></p></form>"
        )

    def _detail_body(self, doc_id, flash, error):
        d = self.service.detail(doc_id)
        tags = " ".join(f"<span>#{esc(t['label'])}</span>" for t in d["tags"]) or "<span class='muted'>（無標籤）</span>"
        versions = self.service.history(doc_id)["versions"]
        hist_rows = "".join(
            f"<tr><td>{v['revision']}</td><td>{esc(v['title'])}</td><td>{esc(v['state'])}</td>"
            f"<td class='muted'>{esc(v['created_at'])}</td></tr>" for v in versions)
        return (
            (f"<div class='flash'>{esc(flash)}</div>" if flash else "") +
            (f"<div class='err'>{esc(error)}</div>" if error else "") +
            f"<h2>{esc(d['title'])}</h2>"
            f"<p class='muted'>編號 {d['doc_id']} · 版本 {d['revision']} · 檔名 {esc(d['file_name'])}"
            + (f" · 分類 {esc(d['category']['label'])}" if d.get("category") else "") + "</p>"
            f"<div class='pre'>{esc(d['content'])}</div><p>標籤：{tags}</p>"
            f"<p><a href='/doc/{doc_id}/export'>下載 JSON 匯出</a></p>"
            f"<h3>修改標題</h3><form method='post' action='/ui/doc/{doc_id}/title'>"
            f"<input type='hidden' name='expected_revision' value='{d['revision']}'>"
            f"<input name='title' value='{esc(d['title'])}'><p><button>更新</button></p></form>"
            f"<h3>加上標籤</h3><form method='post' action='/ui/doc/{doc_id}/tag'>"
            "<input name='label' placeholder='標籤名稱'><p><button>加上</button></p></form>"
            f"<h3>刪除</h3><form method='post' action='/ui/doc/{doc_id}/delete'>"
            "<p class='muted'>刪除後一般列表不再顯示；檔案可由備份還原。</p><p><button>刪除這份文件</button></p></form>"
            "<h3>版本歷史</h3><table><tr><th>版本</th><th>標題</th><th>狀態</th><th>時間</th></tr>"
            + (hist_rows or "<tr><td colspan='4' class='muted'>尚無歷史</td></tr>") + "</table>"
        )

    def _api_body(self):
        return ("<h2>本機 JSON API</h2><p>全部在同一台本機；寫入操作可帶 <code>X-Idempotency-Key</code>。</p>"
                "<ul><li>GET /v1/health</li><li>GET /v1/meta</li>"
                "<li>GET|POST /v1/documents</li><li>GET|PATCH|DELETE /v1/documents/{id}</li>"
                "<li>GET /v1/documents/{id}/export</li><li>POST /v1/categories · POST /v1/tags</li>"
                "<li>PUT|DELETE /v1/documents/{id}/tags/{tagId}</li></ul>"
                "<p>錯誤回應：<code>{code, message_zh, request_ref}</code>，不含內部堆疊。</p>")


def _parse_form(body: bytes) -> dict:
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return {}
    return {k: v[0] for k, v in parse_qs(text, keep_blank_values=True).items()}


def _parse_multipart(headers, body: bytes):
    ctype = headers.get("content-type") or headers.get("Content-Type") or ""
    m = re.search(r"boundary=(?:\"([^\"]+)\"|([^;]+))", ctype)
    if not m:
        return {}, {}
    boundary = (m.group(1) or m.group(2)).strip().encode()
    fields, files = {}, {}
    for part in body.split(b"--" + boundary):
        if b"\r\n\r\n" not in part:
            continue
        head, data = part.split(b"\r\n\r\n", 1)
        if data.endswith(b"\r\n"):
            data = data[:-2]
        head_txt = head.decode("utf-8", "replace")
        nm = re.search(r'name="([^"]*)"', head_txt)
        fm = re.search(r'filename="([^"]*)"', head_txt)
        if not nm:
            continue
        name = nm.group(1)
        if fm:
            files[name] = (unicodedata.normalize("NFC", fm.group(1)), data)
        else:
            fields[name] = data.decode("utf-8", "replace")
    return fields, files


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "PAASES-PoC0/0.1"

        def _run(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            headers = {k.lower(): v for k, v in self.headers.items()}
            status, payload = app.handle(method, self.path, headers, body)
            if isinstance(payload, dict) and "_html" in payload:
                raw, ctype = payload["_html"].encode("utf-8"), "text/html; charset=utf-8"
                extra = {}
            elif isinstance(payload, dict) and "_raw" in payload:
                raw, ctype = payload["_raw"], payload.get("_type", "application/octet-stream")
                extra = {"Content-Disposition": f'attachment; filename="{payload["_download"]}"'} if payload.get("_download") else {}
            elif isinstance(payload, dict) and "Location" in payload:
                self.send_response(status)
                self.send_header("Location", quote(payload["Location"], safe="/?=&:;,"))
                self.end_headers()
                return
            else:
                raw, ctype, extra = json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", {}
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in extra.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            self._run("GET")

        def do_POST(self):
            self._run("POST")

        def do_PATCH(self):
            self._run("PATCH")

        def do_DELETE(self):
            self._run("DELETE")

        def do_PUT(self):
            self._run("PUT")

        def log_message(self, fmt, *args):
            return

    return Handler


def serve(db_path: Path, host: str = "127.0.0.1", port: int = 0):
    service = open_service(db_path)
    httpd = ThreadingHTTPServer((host, port), make_handler(App(service)))
    return httpd
