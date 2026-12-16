"""Local TLS origin + HTTP CONNECT proxy for hermetic web-muse tests.

The bridge intentionally does not resolve target hostnames itself (that is what
lets it work in fake-IP/proxy environments). In tests the CONNECT proxy routes
all allowlisted fixture hosts to one local TLS origin whose certificate carries
the fixture SANs.
"""

from __future__ import annotations

import os
import select
import shutil
import socket
import ssl
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


FIXTURE_HOSTS = [
    "lite.duckduckgo.com",
    "html.duckduckgo.com",
    "approved.example.test",
    "second.example.test",
    "base.example.test",
    "redirect.example.test",
    "blocked.example.test",
    "partial.example.test",
    "slow.example.test",
    "error.example.test",
    "aif.example.test",
    "docs.example.test",
    "github.com",
    "raw.githubusercontent.com",
    "sub.approved.example.test",
    "www.bing.com",
]


def find_openssl() -> str:
    found = shutil.which("openssl")
    if found:
        return found
    candidates = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "mingw64" / "bin" / "openssl.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "usr" / "bin" / "openssl.exe",
    ]
    for p in candidates:
        if p.is_file():
            return str(p)
    raise RuntimeError("openssl executable not found for TLS test fixture")


def generate_tls_material(out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    openssl = find_openssl()

    def run(args):
        proc = subprocess.run([openssl, *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"openssl failed: {args}\n{proc.stdout}\n{proc.stderr}")

    ca_key = out_dir / "ca.key"
    ca_crt = out_dir / "ca.crt"
    server_key = out_dir / "server.key"
    server_csr = out_dir / "server.csr"
    san_cnf = out_dir / "san.cnf"
    server_crt = out_dir / "server.crt"
    run(["genrsa", "-out", str(ca_key), "2048"])
    run(["req", "-x509", "-new", "-nodes", "-key", str(ca_key), "-sha256",
         "-days", "2", "-subj", "/CN=CKRS Web-Muse Test CA", "-out", str(ca_crt)])
    run(["genrsa", "-out", str(server_key), "2048"])
    alt_lines = [f"DNS.{i}={host}" for i, host in enumerate(FIXTURE_HOSTS, start=1)]
    san_cnf.write_text(
        "[req]\n"
        "distinguished_name=dn\n"
        "req_extensions=v3_req\n"
        "prompt=no\n"
        "[dn]\n"
        "CN=html.duckduckgo.com\n"
        "[v3_req]\n"
        "subjectAltName=@alt\n"
        "[alt]\n" + "\n".join(alt_lines) + "\n",
        encoding="utf-8",
    )
    run(["req", "-new", "-key", str(server_key), "-out", str(server_csr),
         "-config", str(san_cnf)])
    run(["x509", "-req", "-in", str(server_csr), "-CA", str(ca_crt),
         "-CAkey", str(ca_key), "-CAcreateserial", "-out", str(server_crt),
         "-days", "2", "-sha256", "-extensions", "v3_req", "-extfile", str(san_cnf)])
    return {"ca_crt": ca_crt, "ca_key": ca_key, "server_crt": server_crt, "server_key": server_key}


class _OriginHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, addr, handler, routes, requests):
        super().__init__(addr, handler)
        self.routes = routes
        self.requests = requests
        self.route_lock = threading.Lock()


class _OriginHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003
        return

    def _handle(self):
        host = (self.headers.get("Host") or "").split(":")[0].lower().rstrip(".")
        path = urlsplit(self.path).path
        req = {
            "method": self.command,
            "host": host,
            "path": path,
            "raw_path": self.path,
            "headers": {k.lower(): v for k, v in self.headers.items()},
        }
        self.server.requests.append(req)
        route = self.server.routes.get((host, path))
        if route is None:
            route = self.server.routes.get(host)
        if route is None:
            status, headers, body = 404, {"Content-Type": "text/plain"}, b"not found\n"
        else:
            result = route(req) if callable(route) else route
            status = int(result.get("status", 200))
            headers = dict(result.get("headers") or {})
            body = result.get("body", b"")
            if isinstance(body, str):
                body = body.encode("utf-8")
            delay = float(result.get("delay", 0) or 0)
            if delay:
                time.sleep(delay)
        try:
            self.send_response(status)
            if "Content-Length" not in headers:
                headers["Content-Length"] = str(len(body))
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    do_GET = _handle
    do_HEAD = _handle


class TLSOriginServer:
    def __init__(self, cert: dict, routes: dict | None = None):
        self.routes = dict(routes or {})
        self.requests: list[dict] = []
        self.httpd = _OriginHTTPServer(("127.0.0.1", 0), _OriginHandler, self.routes, self.requests)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(cert["server_crt"]), keyfile=str(cert["server_key"]))
        self.httpd.socket = ctx.wrap_socket(self.httpd.socket, server_side=True)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def set_route(self, host: str, path: str, response: dict):
        with self.httpd.route_lock:
            self.httpd.routes[(host.lower(), path)] = response

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)


class CONNECTProxy:
    """Minimal HTTP CONNECT proxy with test controls for timeout/drop retries."""

    def __init__(self, origin_port: int):
        self.origin_port = int(origin_port)
        self.connects: list[dict] = []
        self.drop_first_by_host: dict[str, int] = {}
        self.delay_first_by_host: dict[str, list[float]] = {}
        self._lock = threading.Lock()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(64)
        self._sock.settimeout(0.5)
        self.port = self._sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        self._client_threads: list[threading.Thread] = []

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                client, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            t = threading.Thread(target=self._handle_client, args=(client,), daemon=True)
            self._client_threads.append(t)
            t.start()

    def _read_request(self, client: socket.socket) -> bytes:
        client.settimeout(2.0)
        buf = b""
        while b"\r\n\r\n" not in buf and len(buf) < 65536:
            chunk = client.recv(4096)
            if not chunk:
                break
            buf += chunk
        return buf

    def _handle_client(self, client: socket.socket):
        upstream = None
        try:
            buf = self._read_request(client)
            if not buf:
                return
            head = buf.split(b"\r\n\r\n", 1)[0].decode("ascii", errors="replace")
            lines = head.split("\r\n")
            parts = lines[0].split()
            if len(parts) < 2 or parts[0].upper() != "CONNECT":
                client.sendall(b"HTTP/1.1 405 Method Not Allowed\r\nConnection: close\r\n\r\n")
                return
            target = parts[1]
            host, _, port_s = target.rpartition(":")
            host = host.lower().strip("[]")
            headers = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip()
                       for l in lines[1:] if ":" in l}
            with self._lock:
                self.connects.append({
                    "host": host, "target": target, "headers": headers,
                    "has_proxy_authorization": "proxy-authorization" in headers,
                })
                drop_remaining = self.drop_first_by_host.get(host, 0)
                if drop_remaining > 0:
                    self.drop_first_by_host[host] = drop_remaining - 1
                    drop_now = True
                else:
                    drop_now = False
                delays = self.delay_first_by_host.get(host)
                delay = 0.0
                if delays:
                    delay = float(delays.pop(0))
            if drop_now:
                client.close()
                return
            if delay:
                time.sleep(delay)
            upstream = socket.create_connection(("127.0.0.1", self.origin_port), timeout=5.0)
            client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            self._pump(client, upstream)
        except (OSError, ConnectionError):
            pass
        finally:
            for s in (client, upstream):
                if s is not None:
                    try:
                        s.close()
                    except OSError:
                        pass

    def _pump(self, client: socket.socket, upstream: socket.socket):
        def copy(src, dst):
            try:
                while True:
                    data = src.recv(16384)
                    if not data:
                        break
                    dst.sendall(data)
            except OSError:
                pass
            finally:
                try:
                    dst.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

        t1 = threading.Thread(target=copy, args=(client, upstream), daemon=True)
        t2 = threading.Thread(target=copy, args=(upstream, client), daemon=True)
        t1.start(); t2.start()
        t1.join(timeout=10); t2.join(timeout=10)

    def close(self):
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass
        self._thread.join(timeout=5)
