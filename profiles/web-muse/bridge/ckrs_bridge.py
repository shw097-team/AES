#!/usr/bin/env python3
"""CKRS-Muse bridge for the web-muse profile.

This is the profile-local, hardened derivative of the supplied
`ckrs-muse-bridge` v0.2 (2026-12-16). It provides only the proxy-aware retrieval
leg: discovery -> approved host fetch -> labeled snapshot + receipt. It never
patches CKRS U1 or weakens its allowlist/caps.

Contract (must remain aligned with CKRS U1):
- GET only, HTTPS only
- exact-host allowlist only (no wildcard roots)
- 30 second timeout cap per attempt and 256 KiB response cap
- redirects re-checked hop by hop, max 5
- no credentials sent to origin; proxy auth is only for CONNECT
- end-to-end TLS hostname verification
- timeout/connection retries (bounded)
- XML DTD/entity rejection and bounded decompression
- coverage label BRIDGE_RETRIEVAL_NOT_CKRS_U1 (never CKRS U1 HIT)
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import html
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, unquote, urljoin, urlsplit


BRIDGE_VERSION = "ckrs-muse-bridge/0.2-webmuse.1"
COVERAGE_LABEL = "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
DISCOVERY_LABEL = "BRIDGE_DISCOVERY_NOT_CKRS_U1"
DISCOVERY_HOST = "lite.duckduckgo.com"
DISCOVERY_PATH = "/lite/"
# Ordered keyless discovery endpoints. The first entry is the primary; later
# entries are only probed when the primary yields zero candidates or a hard
# transport/status failure. Evidence for this ordering (2026-12-16): with the
# bridge's own User-Agent, lite.duckduckgo.com returned 10 real result links
# (HTML 4.01 PUBLIC doctype) while html.duckduckgo.com returned a 202 anomaly
# page with zero result links.
DISCOVERY_FALLBACKS = (("html.duckduckgo.com", "/html/"),)
# U8 second index: Bing RSS (fixture shape in fixtures/discovery-2026-12-16)
BING_RSS_ENDPOINT = ("www.bing.com", "/search")
MAX_TIMEOUT_SECONDS = 30.0
MAX_RESPONSE_BYTES = 262144
MAX_REDIRECTS = 5
MAX_RETRIES = 5
MAX_DISCOVERY_LIMIT = 25
MAX_PROXY_HEADER_BYTES = 65536


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_sha256(obj) -> str:
    data = json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return sha256_bytes(data)


class BridgeError(RuntimeError):
    code = "BRIDGE_ERROR"
    output_status = "ERROR"
    exit_code = 3
    http_status = None

    def __init__(self, code: str | None = None, message: str = "",
                 *, http_status: int | None = None):
        if code:
            self.code = code
        super().__init__(message or self.code)
        if http_status is not None:
            self.http_status = int(http_status)


class PolicyError(BridgeError):
    code = "POLICY_INVALID"
    output_status = "REJECTED"
    exit_code = 3


class Rejected(BridgeError):
    code = "URL_REJECTED"
    output_status = "REJECTED"
    exit_code = 3


class ApprovalRequired(BridgeError):
    code = "HOST_NOT_APPROVED"
    output_status = "APPROVAL_REQUIRED"
    exit_code = 4

    def __init__(self, host: str, url: str, message: str = "",
                 *, requested_from: str | None = None,
                 redirect_chain: list[dict] | None = None):
        self.host = host
        self.url = url
        self.requested_from = requested_from
        self.redirect_chain = list(redirect_chain or [])
        super().__init__(self.code, message or f"host not approved: {host}")


class HTTPStatusError(BridgeError):
    code = "HTTP_STATUS"
    output_status = "ERROR"
    exit_code = 3

    def __init__(self, status: int):
        self.status = int(status)
        super().__init__("HTTP_STATUS", f"HTTP {status}", http_status=status)


def _valid_hostname(host: str) -> bool:
    labels = host.split(".")
    if not (2 <= len(labels) <= 127):
        return False
    for label in labels:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label):
            return False
    return True


def normalize_host(value) -> str:
    """Normalize and validate an exact DNS hostname (no IP literals)."""
    if not isinstance(value, str):
        raise PolicyError("HOST_INVALID", "host must be a string")
    host = value.strip().lower().rstrip(".")
    if not host or len(host) > 253 or any(ord(c) < 33 or ord(c) == 127 for c in host):
        raise PolicyError("HOST_INVALID", f"invalid host: {value!r}")
    literal = host.strip("[]")
    try:
        ipaddress.ip_address(literal)
    except ValueError:
        pass
    else:
        raise PolicyError("IP_LITERAL_HOST_FORBIDDEN", host)
    if (host in {"localhost", "metadata.google.internal"}
            or host.endswith((".localhost", ".local", ".internal", ".home.arpa"))):
        raise PolicyError("LOCAL_HOST_FORBIDDEN", host)
    if not _valid_hostname(host):
        raise PolicyError("HOST_INVALID", host)
    return host


def validate_policy(raw: dict) -> dict:
    if not isinstance(raw, dict) or raw.get("schema_version") != 1:
        raise PolicyError("U1_POLICY_INVALID", "policy schema_version must be 1")
    required = {
        "allowed_roots", "method", "credentials_allowed", "write_allowed",
        "timeout_seconds", "max_response_bytes", "max_redirects",
    }
    missing = sorted(required - set(raw))
    if missing:
        raise PolicyError("U1_POLICY_INVALID", f"missing policy keys: {missing}")
    if raw.get("method") != "GET":
        raise PolicyError("U1_POLICY_INVALID", "method must be GET")
    if raw.get("credentials_allowed") is not False:
        raise PolicyError("U1_POLICY_INVALID", "credentials_allowed must be false")
    if raw.get("write_allowed") is not False:
        raise PolicyError("U1_POLICY_INVALID", "write_allowed must be false")
    if raw.get("allow_http") is True:
        raise PolicyError("U1_POLICY_INVALID", "allow_http must remain false")
    if raw.get("allow_private_ips") is True:
        raise PolicyError("U1_POLICY_INVALID", "allow_private_ips must remain false")
    try:
        timeout = float(raw["timeout_seconds"])
        cap = int(raw["max_response_bytes"])
        max_redirects = int(raw["max_redirects"])
    except Exception as exc:  # noqa: BLE001
        raise PolicyError("U1_POLICY_INVALID", f"numeric policy invalid: {exc}") from exc
    if not (0 < timeout <= MAX_TIMEOUT_SECONDS):
        raise PolicyError("U1_POLICY_INVALID", "timeout_seconds must be in (0,30]")
    if not (0 < cap <= MAX_RESPONSE_BYTES):
        raise PolicyError("U1_POLICY_INVALID", "max_response_bytes must be in (0,262144]")
    if not (0 <= max_redirects <= MAX_REDIRECTS):
        raise PolicyError("U1_POLICY_INVALID", "max_redirects must be in [0,5]")
    roots = raw.get("allowed_roots")
    if not isinstance(roots, list) or not roots:
        raise PolicyError("U1_POLICY_INVALID", "allowed_roots must be a non-empty list")
    normalized: list[str] = []
    for item in roots:
        if not isinstance(item, str) or not item.strip():
            raise PolicyError("U1_POLICY_INVALID", "allowed_roots entries must be nonblank strings")
        if item.strip().startswith("*."):
            raise PolicyError("U1_POLICY_INVALID", "wildcard allowed_roots are forbidden")
        host = normalize_host(item)
        if host not in normalized:
            normalized.append(host)
    policy = copy.deepcopy(raw)
    policy["allowed_roots"] = normalized
    return policy


def load_policy(path: str | Path) -> dict:
    p = Path(path)
    try:
        raw = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise PolicyError("POLICY_READ_FAILED", f"{type(exc).__name__}: {exc}") from exc
    return validate_policy(raw)


def parse_proxy(env_name: str) -> dict | None:
    raw = os.environ.get(env_name) or os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    if not raw or not raw.strip():
        return None
    p = urlsplit(raw.strip())
    if p.scheme != "http" or not p.hostname:
        raise BridgeError("PROXY_CONFIG_INVALID", "proxy must be an http:// CONNECT proxy URL")
    try:
        port = p.port or 3128
    except ValueError as exc:
        raise BridgeError("PROXY_CONFIG_INVALID", str(exc)) from exc
    username = unquote(p.username) if p.username else None
    password = unquote(p.password) if p.password else ""
    return {
        "host": p.hostname, "port": port,
        "username": username, "password": password,
    }


def connect_tunnel(proxy: dict, host: str, port: int, timeout: float) -> socket.socket:
    sock = socket.create_connection((proxy["host"], proxy["port"]), timeout=timeout)
    sock.settimeout(timeout)
    try:
        request = (
            f"CONNECT {host}:{port} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
        )
        if proxy.get("username") is not None:
            raw_cred = f"{proxy['username']}:{proxy.get('password') or ''}".encode("utf-8")
            request += "Proxy-Authorization: Basic " + base64.b64encode(raw_cred).decode("ascii") + "\r\n"
        request += "Connection: close\r\n\r\n"
        sock.sendall(request.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            if len(buf) > MAX_PROXY_HEADER_BYTES:
                raise BridgeError("PROXY_HEADER_TOO_LARGE", "CONNECT response header too large")
            chunk = sock.recv(4096)
            if not chunk:
                raise ConnectionError("proxy closed connection during CONNECT")
            buf += chunk
        head = buf.split(b"\r\n\r\n", 1)[0]
        status_line = head.split(b"\r\n", 1)[0].decode("ascii", errors="replace")
        m = re.match(r"^HTTP/\d(?:\.\d)?\s+(\d{3})\b", status_line)
        if not m or m.group(1) != "200":
            raise BridgeError("PROXY_CONNECT_REFUSED", status_line)
        return sock
    except Exception:
        try:
            sock.close()
        except OSError:
            pass
        raise


def parse_target_url(url: str, allowed_roots: list[str]) -> dict:
    if not isinstance(url, str) or not url.strip():
        raise Rejected("URL_INVALID", "url must be nonblank")
    p = urlsplit(url.strip())
    if p.scheme != "https" or not p.hostname:
        raise Rejected("URL_SCHEME_OR_HOST_INVALID", f"scheme={p.scheme!r}")
    if p.username or p.password:
        raise Rejected("URL_CREDENTIALS_FORBIDDEN", "URL userinfo is forbidden")
    try:
        host = normalize_host(p.hostname)
    except PolicyError as exc:
        raise Rejected(exc.code, f"invalid target host: {p.hostname!r}") from exc
    try:
        port = p.port or 443
    except ValueError as exc:
        raise Rejected("URL_PORT_INVALID", str(exc)) from exc
    if not (1 <= port <= 65535):
        raise Rejected("URL_PORT_INVALID", str(port))
    if host not in allowed_roots:
        raise ApprovalRequired(host, url.strip())
    path = p.path or "/"
    if p.query:
        path += "?" + p.query
    try:
        path.encode("ascii")
    except UnicodeEncodeError as exc:
        raise Rejected("URL_NON_ASCII_PATH", "percent-encode the URL path") from exc
    return {"url": url.strip(), "host": host, "port": port, "path": path}


def _safe_headers(headers: dict) -> dict:
    return {
        k: headers[k] for k in ("content-type", "content-length", "last-modified", "date")
        if k in headers
    }


def fetch_once(url: str, policy: dict, proxy: dict) -> dict:
    target = parse_target_url(url, policy["allowed_roots"])
    timeout = float(policy["timeout_seconds"])
    cap = int(policy["max_response_bytes"])
    deadline = time.monotonic() + timeout
    raw_sock = connect_tunnel(proxy, target["host"], target["port"],
                              max(0.001, deadline - time.monotonic()))
    tls = None
    resp = None
    try:
        ctx = ssl.create_default_context()
        if ctx.verify_mode != ssl.CERT_REQUIRED or not ctx.check_hostname:
            raise BridgeError("TLS_CONTEXT_UNSAFE", "TLS verification is not enforced")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("deadline exceeded before TLS handshake")
        raw_sock.settimeout(remaining)
        tls = ctx.wrap_socket(raw_sock, server_hostname=target["host"])
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("deadline exceeded during TLS handshake")
        tls.settimeout(remaining)
        host_header = target["host"] if target["port"] == 443 else f"{target['host']}:{target['port']}"
        request = (
            f"GET {target['path']} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            f"User-Agent: {BRIDGE_VERSION}\r\n"
            "Accept: text/html,text/plain,application/json;q=0.9,*/*;q=0.1\r\n"
            "Accept-Encoding: identity\r\n"
            "Connection: close\r\n\r\n"
        )
        tls.sendall(request.encode("ascii"))
        resp = http.client.HTTPResponse(tls, method="GET")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("deadline exceeded before response headers")
        tls.settimeout(remaining)
        resp.begin()
        status = int(resp.status)
        headers = {k.lower(): v for k, v in resp.getheaders()}
        collected = bytearray()
        truncated = False
        if 200 <= status < 300:
            while len(collected) <= cap:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("deadline exceeded while reading body")
                tls.settimeout(remaining)
                chunk = resp.read(min(8192, cap + 1 - len(collected)))
                if not chunk:
                    break
                collected.extend(chunk)
                if len(collected) > cap:
                    truncated = True
                    collected = collected[:cap]
                    break
        raw = bytes(collected)
        return {
            "target": target, "status_code": status, "headers": headers,
            "headers_safe": _safe_headers(headers), "raw_body": raw,
            "truncated": truncated,
        }
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:  # noqa: BLE001
                pass
        if tls is not None:
            try:
                tls.close()
            except Exception:  # noqa: BLE001
                pass
        try:
            raw_sock.close()
        except Exception:  # noqa: BLE001
            pass


def _decode_body(body: bytes, headers: dict, cap: int, truncated: bool,
                 *, allow_public_html_doctype: bool = False) -> tuple[bytes, bool, str]:
    encoding = (headers.get("content-encoding") or "").strip().lower()
    raw = body
    if encoding in ("gzip", "deflate"):
        try:
            wbits = 16 + zlib.MAX_WBITS if encoding == "gzip" else zlib.MAX_WBITS
            dec = zlib.decompressobj(wbits)
            out = dec.decompress(raw, cap + 1)
            if len(out) > cap or dec.unconsumed_tail:
                truncated = True
                out = out[:cap]
            raw = out
        except Exception as exc:  # noqa: BLE001
            raise BridgeError("DECOMPRESSION_ERROR", f"{encoding}: {exc}") from exc
    elif encoding not in ("", "identity"):
        raise BridgeError("UNSUPPORTED_CONTENT_ENCODING", encoding)
    if len(raw) > cap:
        truncated = True
        raw = raw[:cap]
    content_type = (headers.get("content-type") or "").lower()
    html_content = "text/html" in content_type or "application/xhtml+xml" in content_type
    if re.search(rb"<!\s*ENTITY\b", raw, re.IGNORECASE):
        raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "ENTITY declaration in fetched bytes")
    doctypes = list(re.finditer(rb"<!\s*DOCTYPE\b([^>]*)>", raw, re.IGNORECASE | re.DOTALL))
    for m in doctypes:
        decl = m.group(1)
        upper = decl.upper()
        if b"[" in decl:
            raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "internal DTD subset in fetched bytes")
        if b"ENTITY" in upper:
            raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "ENTITY declaration in DOCTYPE")
        if b"SYSTEM" in upper:
            raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "SYSTEM doctype is forbidden")
        if not html_content:
            raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "doctype on non-HTML content")
        if not re.match(rb"html\b", decl.strip(), re.IGNORECASE):
            raise BridgeError("XML_DTD_OR_ENTITY_REJECTED", "non-HTML doctype")
        if b"PUBLIC" in upper and not allow_public_html_doctype:
            raise BridgeError(
                "XML_DTD_OR_ENTITY_REJECTED",
                "PUBLIC doctype is allowed only for discovery HTML",
            )
    return raw, truncated, content_type


def _fetch_with_hops(url: str, policy: dict, proxy: dict, retries: int,
                     *, allow_public_html_doctype: bool = False) -> dict:
    original_url = url
    current = url
    redirects: list[dict] = []
    attempts = 0
    retry_count = 0
    max_redirects = int(policy["max_redirects"])
    while True:
        response = None
        last_exc = None
        for attempt in range(retries + 1):
            attempts += 1
            try:
                response = fetch_once(current, policy, proxy)
                break
            except ApprovalRequired as exc:
                exc.requested_from = exc.requested_from or (current if redirects else None)
                exc.redirect_chain = list(redirects)
                raise
            except (TimeoutError, socket.timeout, ConnectionError,
                    http.client.IncompleteRead, http.client.RemoteDisconnected) as exc:
                last_exc = exc
                if attempt < retries:
                    retry_count += 1
                    continue
                raise BridgeError(
                    "TRANSPORT_RETRY_EXHAUSTED",
                    f"{type(exc).__name__}: {exc}",
                ) from exc
            except ssl.SSLCertVerificationError as exc:
                raise BridgeError("TLS_VERIFICATION_FAILED", str(exc)) from exc
            except ssl.SSLError as exc:
                raise BridgeError("TLS_ERROR", str(exc)) from exc
        if response is None:
            raise BridgeError("TRANSPORT_ERROR", str(last_exc or "unknown transport error"))
        status = response["status_code"]
        headers = response["headers"]
        if status in (301, 302, 303, 307, 308):
            location = headers.get("location")
            if not location:
                raise BridgeError("REDIRECT_NO_LOCATION", f"HTTP {status}")
            if len(redirects) >= max_redirects:
                raise BridgeError("TOO_MANY_REDIRECTS", f"max_redirects={max_redirects}")
            nxt = urljoin(current, location)
            redirects.append({
                "hop": len(redirects) + 1,
                "from": current,
                "to": nxt,
                "status": status,
            })
            try:
                parse_target_url(nxt, policy["allowed_roots"])
            except ApprovalRequired as exc:
                exc.requested_from = current
                exc.redirect_chain = list(redirects)
                raise
            current = nxt
            continue
        if status in (401, 403, 407):
            raise BridgeError("AUTH_REQUIRED_NOT_ALLOWED", f"HTTP {status}", http_status=status)
        if not (200 <= status < 300):
            raise HTTPStatusError(status)
        cap = int(policy["max_response_bytes"])
        raw_body, truncated, content_type = _decode_body(
            response["raw_body"], headers, cap, response["truncated"],
            allow_public_html_doctype=allow_public_html_doctype,
        )
        return {
            "original_url": original_url,
            "final_url": current,
            "status_code": status,
            "headers": headers,
            "headers_safe": response["headers_safe"],
            "content_type": headers.get("content-type", ""),
            "raw_body": raw_body,
            "truncated": truncated,
            "attempts": attempts,
            "retry_count": retry_count,
            "redirects": redirects,
        }


def to_text(body: bytes, content_type: str) -> str:
    text = body.decode("utf-8-sig", errors="replace")
    if "html" in (content_type or "").lower():
        text = re.sub(r"(?is)<(script|style).*?</\1>", " ", text)
        text = re.sub(r"(?s)<[^>]+>", " ", text)
        text = html.unescape(text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def _result_base(command: str, policy: dict, extra_hosts: list[str],
                 policy_path: str, proxy_present: bool, proxy_env: str) -> dict:
    return {
        "schema_version": 1,
        "kind": "BridgeDiscoveryReceipt" if command == "discover" else "BridgeFetchReceipt",
        "bridge": BRIDGE_VERSION,
        "coverage_label": DISCOVERY_LABEL if command == "discover" else COVERAGE_LABEL,
        "created_at": utc_now(),
        "policy_sha256": canonical_sha256(policy),
        "policy_path_recorded": False,
        "timeout_seconds": policy["timeout_seconds"],
        "max_response_bytes": policy["max_response_bytes"],
        "max_redirects": policy["max_redirects"],
        "base_allowed_roots": list(policy["allowed_roots"]),
        "extra_hosts_approved": sorted(set(extra_hosts)),
        "proxy_env_name": proxy_env,
        "proxy_env_used": proxy_present,
        "credentials_sent_to_origin": False,
    }


def cmd_fetch(args: argparse.Namespace) -> tuple[dict, int]:
    base_policy = load_policy(args.config)
    extra_hosts = []
    for item in args.allow_host or []:
        host = normalize_host(item)
        if host not in extra_hosts:
            extra_hosts.append(host)
    proxy = parse_proxy(args.proxy_env)
    result = _result_base("fetch", base_policy, extra_hosts, args.config,
                          proxy is not None, args.proxy_env)
    result.update({
        "original_url": args.url,
        "final_url": args.url,
        "http_status": None,
        "status": "ERROR",
        "coverage_label": COVERAGE_LABEL,
        "snapshot_file": None,
        "snapshot_sha256": None,
        "snapshot_bytes": 0,
        "bytes": 0,
        "truncated": False,
        "redirects": 0,
        "redirect_chain": [],
        "attempts": 0,
        "retry_count": 0,
        "proxy_credentials_used": bool(proxy and proxy.get("username") is not None),
        "tls_verification": "CERT_REQUIRED+check_hostname",
        "approval_source": args.approval_source,
    })
    if proxy is None:
        result.update({"ok": False, "status": "SKIPPED", "reason": "NO_PROXY_CONFIGURED"})
        return result, 2
    effective_policy = copy.deepcopy(base_policy)
    effective_policy["allowed_roots"] = sorted(
        set(base_policy["allowed_roots"]) | set(extra_hosts)
    )
    try:
        fetched = _fetch_with_hops(args.url, effective_policy, proxy, args.retries)
    except ApprovalRequired as exc:
        result.update({
            "ok": False,
            "status": "APPROVAL_REQUIRED",
            "reason": "HOST_NOT_APPROVED",
            "approval_required_host": exc.host,
            "approval_required_url": exc.url,
            "requested_from": exc.requested_from,
            "redirect_chain": exc.redirect_chain,
            "redirects": len(exc.redirect_chain),
        })
        return result, 4
    except BridgeError as exc:
        result.update({
            "ok": False,
            "status": f"HTTP_{exc.http_status}" if exc.http_status else exc.output_status,
            "reason": exc.code,
            "message": str(exc),
            "http_status": exc.http_status,
        })
        return result, exc.exit_code
    except Exception as exc:  # noqa: BLE001
        result.update({
            "ok": False, "status": "ERROR", "reason": "INTERNAL_ERROR",
            "message": f"{type(exc).__name__}: {exc}",
        })
        return result, 3

    status = "PARTIAL" if fetched["truncated"] else "HIT"
    body = fetched["raw_body"]
    content_type = fetched["content_type"]
    text = to_text(body, content_type)
    # Snapshot bytes are deterministic for identical response bytes; the
    # volatile retrieval timestamp lives only in the receipt.
    snapshot_content = (
        "# Snapshot (ckrs-muse-bridge retrieval, not CKRS U1)\n"
        f"Coverage-Label: {COVERAGE_LABEL}\n"
        f"Original-URL: {fetched['original_url']}\n"
        f"Final-URL: {fetched['final_url']}\n"
        f"HTTP-Status: {fetched['status_code']}\n"
        f"Truncated: {str(bool(fetched['truncated'])).lower()}\n\n"
        f"{text}\n"
    )
    snapshot_bytes = snapshot_content.encode("utf-8")
    snapshot_sha = sha256_bytes(snapshot_bytes)
    final_host = urlsplit(fetched["final_url"]).hostname or "snapshot"
    host_slug = re.sub(r"[^A-Za-z0-9]+", "_", final_host + urlsplit(fetched["final_url"]).path).strip("_")
    host_slug = host_slug[:72] or "snapshot"
    url_hash = sha256_bytes((fetched["original_url"] + "\0" + fetched["final_url"]).encode("utf-8"))[:8]
    base_name = f"{host_slug}_{url_hash}"
    snapshot_name = base_name + ".md"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    snapshot_path = out / snapshot_name
    snapshot_path.write_bytes(snapshot_bytes)
    result.update({
        "ok": status == "HIT",
        "status": status,
        "reason": "MAX_RESPONSE_BYTES_EXCEEDED" if fetched["truncated"] else None,
        "final_url": fetched["final_url"],
        "http_status": fetched["status_code"],
        "content_type": content_type,
        "snapshot_file": snapshot_name,
        "snapshot_sha256": snapshot_sha,
        "snapshot_bytes": len(snapshot_bytes),
        "bytes": len(body),
        "truncated": bool(fetched["truncated"]),
        "redirects": len(fetched["redirects"]),
        "redirect_chain": fetched["redirects"],
        "attempts": fetched["attempts"],
        "retry_count": fetched["retry_count"],
        "retrieved_at": utc_now(),
        "transport": "http_connect_proxy_tls_verified",
        "headers": fetched["headers_safe"],
    })
    receipt_path = out / (base_name + ".receipt.json")
    _write_json(receipt_path, result)
    result_copy = dict(result)
    result_copy["receipt_file"] = receipt_path.name
    return result_copy, (0 if status in ("HIT", "PARTIAL") else 3)


def _discovery_url(host: str, path: str, query: str) -> str:
    return f"https://{host}{path}?q={quote_plus(query)}"


def _parse_discovery_candidates(raw_html: str, base_allowed_roots: list[str],
                                limit: int) -> list[dict]:
    urls: list[str] = []
    for m in re.finditer(r"""uddg=([^&"'<>\s]+)""", html.unescape(raw_html)):
        candidate = unquote(m.group(1)).strip()
        if candidate.startswith("https://") and candidate not in urls:
            urls.append(candidate)
    candidates = []
    for url in urls[:limit]:
        try:
            host = normalize_host(urlsplit(url).hostname or "")
        except PolicyError:
            continue
        candidates.append({
            "candidate_id": f"cand-{len(candidates) + 1:03d}",
            "url": url,
            "host": host,
            "already_in_base_allowlist": host in base_allowed_roots,
            "approved": False,
        })
    return candidates


def _parse_bing_rss_candidates(raw_xml: str, base_allowed_roots: list[str],
                               limit: int) -> list[dict]:
    urls: list[str] = []
    for m in re.finditer(r"<link>(https://[^<\s]+)</link>", html.unescape(raw_xml)):
        candidate = m.group(1).strip()
        if "bing.com" in (urlsplit(candidate).hostname or ""):
            continue
        if candidate not in urls:
            urls.append(candidate)
    candidates = []
    for url in urls[:limit]:
        try:
            host = normalize_host(urlsplit(url).hostname or "")
        except PolicyError:
            continue
        candidates.append({
            "candidate_id": f"cand-{len(candidates) + 1:03d}",
            "url": url, "host": host,
            "already_in_base_allowlist": host in base_allowed_roots,
            "approved": False,
        })
    return candidates


def cmd_discover(args: argparse.Namespace) -> tuple[dict, int]:
    base_policy = load_policy(args.config)
    proxy = parse_proxy(args.proxy_env)
    limit = max(1, min(int(args.limit), MAX_DISCOVERY_LIMIT))
    engine = getattr(args, "engine", "ddg") or "ddg"
    endpoints = [BING_RSS_ENDPOINT] if engine == "bing-rss" else [(DISCOVERY_HOST, DISCOVERY_PATH), *DISCOVERY_FALLBACKS]
    primary_host, primary_path = endpoints[0]
    result = _result_base("discover", base_policy, [], args.config,
                          proxy is not None, args.proxy_env)
    result.update({
        "ok": False, "status": "ERROR", "reason": None,
        "query": args.query, "limit": limit, "engine": engine,
        "search_host": primary_host,
        "search_endpoint": _discovery_url(primary_host, primary_path, args.query),
        "search_endpoints": [_discovery_url(h, p, args.query) for h, p in endpoints],
        "search_attempts": [],
        "search_host_used": None,
        "http_status": None,
        "response_bytes": 0,
        "response_sha256": None,
        "attempts": 0, "retry_count": 0, "redirects": 0,
        "candidates": [],
    })
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if proxy is None:
        result.update({"status": "SKIPPED", "reason": "NO_PROXY_CONFIGURED"})
        _write_json(out_dir / "discovery.json", result)
        return result, 2
    search_policy = copy.deepcopy(base_policy)
    search_policy["allowed_roots"] = sorted(
        set(base_policy["allowed_roots"]) | {h for h, _p in endpoints}
    )
    attempts: list[dict] = []
    chosen = None
    chosen_candidates: list[dict] = []
    for idx, (host, path) in enumerate(endpoints):
        url = (_discovery_url(host, path, args.query) + "&format=rss"
               if engine == "bing-rss" else _discovery_url(host, path, args.query))
        attempt = {
            "host": host, "endpoint": url, "status": "ERROR", "reason": None,
            "http_status": None, "bytes": 0, "sha256": None,
            "candidate_count": 0, "truncated": False,
            "attempts": 0, "retry_count": 0,
        }
        fetched = None
        try:
            fetched = _fetch_with_hops(
                url, search_policy, proxy,
                args.retries if idx == 0 else 0,
                allow_public_html_doctype=True,
            )
        except ApprovalRequired as exc:
            attempt.update({
                "status": "APPROVAL_REQUIRED", "reason": "HOST_NOT_APPROVED",
                "approval_required_host": exc.host,
                "approval_required_url": exc.url,
            })
        except BridgeError as exc:
            attempt.update({
                "status": f"HTTP_{exc.http_status}" if exc.http_status else exc.output_status,
                "reason": exc.code, "message": str(exc),
                "http_status": exc.http_status,
            })
        except Exception as exc:  # noqa: BLE001
            attempt.update({"status": "ERROR", "reason": "INTERNAL_ERROR",
                            "message": f"{type(exc).__name__}: {exc}"})
        if fetched is not None:
            body = fetched["raw_body"]
            parser = _parse_bing_rss_candidates if engine == "bing-rss" else _parse_discovery_candidates
            candidates = parser(
                body.decode("utf-8-sig", errors="replace"),
                base_policy["allowed_roots"], limit,
            )
            attempt.update({
                "status": "HIT" if candidates else "EMPTY",
                "http_status": fetched["status_code"],
                "bytes": len(body),
                "sha256": sha256_bytes(body),
                "candidate_count": len(candidates),
                "truncated": bool(fetched["truncated"]),
                "attempts": fetched["attempts"],
                "retry_count": fetched["retry_count"],
            })
            if candidates and chosen is None:
                chosen = fetched
                chosen_candidates = candidates
        attempts.append(attempt)
        if chosen is not None:
            break
    result["search_attempts"] = attempts
    primary = attempts[0]
    result.update({
        "http_status": primary.get("http_status"),
        "response_bytes": primary.get("bytes") or 0,
        "response_sha256": primary.get("sha256"),
        "attempts": primary.get("attempts") or 0,
        "retry_count": primary.get("retry_count") or 0,
    })
    if chosen is None:
        empty_attempts = [a for a in attempts if a.get("status") == "EMPTY"]
        if empty_attempts:
            result.update({
                "status": "DISCOVERY_EMPTY",
                "reason": "NO_CANDIDATES",
                "message": "keyless discovery endpoints returned no candidate URLs",
                "truncated": any(bool(a.get("truncated")) for a in empty_attempts),
            })
        else:
            first = attempts[0]
            result.update({
                "status": "DISCOVERY_FAILED",
                "reason": "ALL_ENDPOINTS_FAILED",
                "message": "; ".join(
                    f"{a.get('host')}: {a.get('status')} {a.get('reason') or ''}".strip()
                    for a in attempts
                ),
                "primary_failure": {
                    "status": first.get("status"),
                    "reason": first.get("reason"),
                    "http_status": first.get("http_status"),
                },
            })
        _write_json(out_dir / "discovery.json", result)
        return result, 3
    result.update({
        "ok": not chosen["truncated"],
        "status": "PARTIAL" if chosen["truncated"] else "HIT",
        "reason": "MAX_RESPONSE_BYTES_EXCEEDED" if chosen["truncated"] else None,
        "truncated": bool(chosen["truncated"]),
        "final_url": chosen["final_url"],
        "http_status": chosen["status_code"],
        "response_bytes": len(chosen["raw_body"]),
        "response_sha256": sha256_bytes(chosen["raw_body"]),
        "attempts": chosen["attempts"],
        "retry_count": chosen["retry_count"],
        "redirects": len(chosen["redirects"]),
        "redirect_chain": chosen["redirects"],
        "search_host_used": urlsplit(chosen["original_url"]).hostname,
        "candidates": chosen_candidates,
        "candidate_count": len(chosen_candidates),
        "candidate_urls": [c["url"] for c in chosen_candidates],
        "retrieved_at": utc_now(),
        "limitations": [
            "Discovery search index is not itself evidence; candidates must be approved and fetched.",
            "Coverage label BRIDGE_DISCOVERY_NOT_CKRS_U1 is never CKRS U1 HIT.",
        ],
    })
    _write_json(out_dir / "discovery.json", result)
    return result, 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ckrs-muse-bridge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "discover"):
        p = sub.add_parser(name)
        p.add_argument("--config", required=True, help="CKRS U1 policy JSON")
        p.add_argument("--out", required=True, help="output directory")
        p.add_argument("--proxy-env", default="https_proxy")
        p.add_argument("--retries", type=int, default=2)
        if name == "fetch":
            p.add_argument("--url", required=True)
            p.add_argument("--allow-host", action="append", default=[])
            p.add_argument("--approval-source", default="discovery_candidate",
                           choices=("discovery_candidate", "operator_seeded", "jit_fetch"))
        else:
            p.add_argument("--query", required=True)
            p.add_argument("--limit", type=int, default=10)
            p.add_argument("--engine", default="ddg", choices=("ddg", "bing-rss"))
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.retries < 0 or args.retries > MAX_RETRIES:
        print(json.dumps({"ok": False, "status": "REJECTED",
                          "reason": "INVALID_RETRIES"},
                         ensure_ascii=False))
        return 2
    try:
        if args.cmd == "fetch":
            result, code = cmd_fetch(args)
        else:
            result, code = cmd_discover(args)
    except BridgeError as exc:
        result = {
            "ok": False,
            "status": exc.output_status,
            "reason": exc.code,
            "message": str(exc),
            "http_status": exc.http_status,
        }
        code = exc.exit_code
    except Exception as exc:  # noqa: BLE001
        result = {
            "ok": False, "status": "ERROR", "reason": "INTERNAL_ERROR",
            "message": f"{type(exc).__name__}: {exc}",
        }
        code = 3
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
