"""Stdlib HTTP server and JSON API for the CKRS web-muse profile."""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import CORE_VERSION, PROFILE_ID, __version__
from .util import (
    BASE_CORE_PRIMARY_STATUS, BRIDGE_RETRIEVAL_LABEL, FORMAL_RELEASE,
    PROFILE_PLACEMENT, RELEASE_CLASS, STAGES,
    WebMuseError, read_json,
)


MAX_BODY_BYTES = 4 * 1024 * 1024


class WebMuseHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address, handler_class, service, static_dir: Path):
        super().__init__(server_address, handler_class)
        self.service = service
        self.static_dir = Path(static_dir)


class WebMuseHandler(BaseHTTPRequestHandler):
    server_version = "CKRWebMuse/1"

    def log_message(self, fmt, *args):  # noqa: A003
        # Keep test/CLI output quiet; the application has its own event ledger.
        return

    @property
    def service(self):
        return self.server.service

    def _send(self, status: int, body: bytes, content_type: str,
              extra_headers: dict | None = None) -> None:
        self.send_response(int(status))
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, obj) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(status, data, "application/json; charset=utf-8")

    def _error(self, exc: Exception) -> None:
        if isinstance(exc, WebMuseError):
            self._json(exc.status_code, {
                "ok": False,
                "error": {"code": exc.code, "message": exc.message},
            })
        else:
            self._json(500, {
                "ok": False,
                "error": {"code": "INTERNAL_ERROR", "message": f"{type(exc).__name__}: {exc}"},
            })

    def _read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError as exc:
            raise WebMuseError("BAD_CONTENT_LENGTH", "invalid Content-Length", 400) from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise WebMuseError("BODY_TOO_LARGE", f"max body is {MAX_BODY_BYTES} bytes", 413)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            obj = json.loads(raw.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise WebMuseError("BAD_JSON", str(exc), 400) from exc
        if not isinstance(obj, dict):
            raise WebMuseError("JSON_OBJECT_REQUIRED", "request body must be a JSON object", 400)
        return obj

    def do_GET(self):  # noqa: N802
        try:
            path = urlsplit(self.path).path
            if path in ("/", "/index.html"):
                return self._serve_static("index.html")
            if path.startswith("/static/"):
                return self._serve_static(unquote(path[len("/static/"):]))
            if path == "/api/profile":
                profile = read_json(self.server.static_dir.parent / "profile.json")
                return self._json(200, {
                    "ok": True,
                    "profile": profile,
                    "runtime": {
                        "profile_id": PROFILE_ID, "profile_version": __version__,
                        "core_version": CORE_VERSION,
                        "formal_release": FORMAL_RELEASE,
                        "profile_placement": PROFILE_PLACEMENT,
                        "base_core_version": CORE_VERSION,
                        "base_core_primary_status": BASE_CORE_PRIMARY_STATUS,
                        "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
                        "release_class": RELEASE_CLASS,
                    },
                    "states": [{"key": k, "label": label} for k, label in STAGES],
                })
            if path == "/api/tasks":
                return self._json(200, {"ok": True, "tasks": self.service.list_tasks()})
            m = re.fullmatch(r"/api/tasks/([^/]+)", path)
            if m:
                return self._json(200, self.service.get_task(unquote(m.group(1))))
            m = re.fullmatch(r"/api/tasks/([^/]+)/download/([^/]+)", path)
            if m:
                data, filename, ctype = self.service.get_download(
                    unquote(m.group(1)), unquote(m.group(2)),
                )
                return self._send(200, data, ctype, {
                    "Content-Disposition": f'attachment; filename="{filename}"',
                })
            raise WebMuseError("NOT_FOUND", path, 404)
        except Exception as exc:  # noqa: BLE001
            self._error(exc)

    def _serve_static(self, relative: str) -> None:
        if not relative or ".." in relative or "/" in relative or "\\" in relative:
            raise WebMuseError("STATIC_NOT_FOUND", relative, 404)
        p = (self.server.static_dir / relative).resolve()
        try:
            p.relative_to(self.server.static_dir.resolve())
        except ValueError as exc:
            raise WebMuseError("STATIC_PATH_UNSAFE", relative, 400) from exc
        if not p.is_file():
            raise WebMuseError("STATIC_NOT_FOUND", relative, 404)
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".json": "application/json; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(p.suffix.lower(), "application/octet-stream")
        self._send(200, p.read_bytes(), ctype)

    def do_POST(self):  # noqa: N802
        try:
            path = urlsplit(self.path).path
            if path == "/api/tasks":
                body = self._read_json_body()
                state = self.service.create_task(
                    body.get("question"), body.get("scope_id"),
                    body.get("authorized_hosts"),
                    search_query=body.get("search_query"),
                    retries=body.get("retries", 2),
                )
                return self._json(201, state)
            m = re.fullmatch(r"/api/tasks/([^/]+)/(discover|approve|fetch|synthesize|reject-pending)", path)
            if not m:
                raise WebMuseError("NOT_FOUND", path, 404)
            task_id = unquote(m.group(1))
            action = m.group(2)
            body = self._read_json_body()
            if action == "discover":
                state = self.service.start_background(task_id, "discover")
                return self._json(202, state)
            if action == "approve":
                state = self.service.approve(
                    task_id,
                    candidate_ids=body.get("candidate_ids"),
                    urls=body.get("urls"),
                    hosts=body.get("hosts"),
                    actor=body.get("actor") or "user",
                    user_confirmed=bool(body.get("user_confirmed", False)),
                )
                return self._json(200, state)
            if action == "reject-pending":
                state = self.service.reject_pending(task_id, body.get("pending_id"))
                return self._json(200, state)
            if action == "fetch":
                state = self.service.start_background(task_id, "fetch")
                return self._json(202, state)
            if action == "synthesize":
                synthesis = body.get("synthesis") if isinstance(body.get("synthesis"), dict) else body
                state = self.service.start_background(task_id, "synthesize", synthesis)
                return self._json(202, state)
            raise WebMuseError("NOT_FOUND", path, 404)
        except Exception as exc:  # noqa: BLE001
            self._error(exc)


def create_server(service, host: str = "127.0.0.1", port: int = 8765,
                  static_dir: Path | None = None) -> WebMuseHTTPServer:
    static = Path(static_dir) if static_dir is not None else (Path(__file__).resolve().parents[1] / "static")
    return WebMuseHTTPServer((host, int(port)), WebMuseHandler, service, static)


def serve(service, host: str = "127.0.0.1", port: int = 8765) -> None:
    srv = create_server(service, host=host, port=port)
    addr = srv.server_address
    print(json.dumps({
        "ok": True, "serving": f"http://{addr[0]}:{addr[1]}",
        "profile": PROFILE_ID, "profile_version": __version__,
        "formal_release": FORMAL_RELEASE,
        "profile_placement": PROFILE_PLACEMENT,
        "base_core_version": CORE_VERSION,
        "base_core_primary_status": BASE_CORE_PRIMARY_STATUS,
        "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
    }, ensure_ascii=False), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
