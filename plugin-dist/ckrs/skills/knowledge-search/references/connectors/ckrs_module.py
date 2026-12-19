"""C04 read-only KB connector and pinned U1 GET-only public Web transport."""

from __future__ import annotations

import argparse
import gzip
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import time
import urllib.parse
import zlib
from pathlib import Path

from ckrs_runtime.core import (
    CliError, SCHEMA_VERSION, bundled_config_path, read_file_checked,
    sha256_bytes, utc_now, write_json_atomic,
)
from ckrs_runtime import r5_contracts as r5


TRANSPORT_POLICY_KEYS = {
    "allowed_roots", "method", "credentials_allowed", "write_allowed",
    "timeout_seconds", "max_response_bytes", "max_redirects",
}


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


class TransportBlocked(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


def _load_json_file(path: Path) -> tuple[dict, Path]:
    raw, resolved, truncated = read_file_checked(path, max_bytes=1024 * 1024)
    if truncated:
        raise CliError("POLICY_TOO_LARGE", "policy 超過大小限制", 2)
    return json.loads(raw.decode("utf-8-sig")), resolved


def _validate_u1_policy(data: dict) -> dict:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise CliError("U1_POLICY_INVALID", "U1 policy schema_version != 1", 2)
    missing = TRANSPORT_POLICY_KEYS - set(data)
    if missing:
        raise CliError("U1_POLICY_INVALID",
                       f"缺 U1 欄位：{','.join(sorted(missing))}", 2)
    if data.get("method") != "GET":
        raise CliError("U1_POLICY_INVALID", "U1 method 只能是 GET", 2)
    if data.get("credentials_allowed") is not False or data.get(
            "write_allowed") is not False:
        raise CliError("U1_POLICY_INVALID",
                       "U1 禁止 credentials/write；變更需 CR05", 2)
    if float(data["timeout_seconds"]) <= 0 or float(data["timeout_seconds"]) > 30:
        raise CliError("U1_POLICY_INVALID", "U1 timeout 必須在 (0,30]", 2)
    if int(data["max_response_bytes"]) <= 0 or int(data["max_response_bytes"]) > 262144:
        raise CliError("U1_POLICY_INVALID", "U1 max_response_bytes ≤ 262144", 2)
    if int(data["max_redirects"]) < 0 or int(data["max_redirects"]) > 5:
        raise CliError("U1_POLICY_INVALID", "U1 max_redirects 不合法", 2)
    roots = data.get("allowed_roots")
    if not isinstance(roots, list) or not roots or not all(
            isinstance(x, str) and x.strip() for x in roots):
        raise CliError("U1_POLICY_INVALID", "U1 allowed_roots 不可為空", 2)
    return data


def _host_allowed(host: str, roots: list[str]) -> bool:
    host = host.lower().rstrip(".")
    for root in roots:
        r = root.lower().rstrip(".")
        if r.startswith("*."):
            if host.endswith(r[1:]) and host != r[2:]:
                return True
        elif host == r:
            return True
    return False


def _resolve_public(host: str, port: int, resolver=None) -> list[str]:
    resolver = resolver or socket.getaddrinfo
    try:
        infos = resolver(host, port, type=socket.SOCK_STREAM)
    except Exception as exc:  # noqa: BLE001
        raise TransportBlocked("DNS_RESOLUTION_FAILED", str(exc)) from exc
    ips = []
    for info in infos:
        ip = info[4][0]
        try:
            addr = ipaddress.ip_address(ip)
        except ValueError as exc:
            raise TransportBlocked("DNS_INVALID_IP", ip) from exc
        if not addr.is_global or addr.is_private or addr.is_loopback or \
                addr.is_link_local or addr.is_reserved or addr.is_multicast or \
                addr.is_unspecified:
            raise TransportBlocked("PRIVATE_OR_NON_GLOBAL_IP", ip)
        if str(addr) == "169.254.169.254":
            raise TransportBlocked("METADATA_IP_BLOCKED", ip)
        ips.append(str(addr))
    if not ips:
        raise TransportBlocked("DNS_NO_RESULTS", host)
    return list(dict.fromkeys(ips))


class PinnedSocketBackend:
    """Real GET-only HTTP(S) socket pinned to an already-verified IP."""

    def open(self, parsed, pinned_ip: str, remaining: float):
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        sock = socket.create_connection((pinned_ip, port), timeout=remaining)
        try:
            if parsed.scheme == "https":
                ctx = ssl.create_default_context()
                sock = ctx.wrap_socket(sock, server_hostname=parsed.hostname)
            sock.sendall(_u1_request_bytes(parsed))
            resp = http.client.HTTPResponse(sock, method="GET")
            resp.begin()
            headers = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, headers, resp, sock
        except Exception:
            try:
                sock.close()
            except Exception:  # noqa: BLE001
                pass
            raise


def _u1_request_bytes(parsed) -> bytes:
    """Fixed GET-only request headers; no credential/cookie/proxy headers."""
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {parsed.netloc}\r\n"
        "User-Agent: CKRS/0.1 (U1 GET-only)\r\n"
        "Accept: */*\r\n"
        "Accept-Encoding: identity\r\n"
        "Connection: close\r\n\r\n"
    )
    return request.encode("ascii", errors="strict")


class U1Client:
    def __init__(self, policy: dict, backend=None, resolver=None,
                 clock=time.monotonic):
        self.policy = _validate_u1_policy(policy)
        self.backend = backend or PinnedSocketBackend()
        self.resolver = resolver or socket.getaddrinfo
        self.clock = clock

    def get(self, url: str, method: str = "GET") -> dict:
        if method != "GET":
            return self._rejected("METHOD_NOT_ALLOWED",
                                  "U1 only permits GET", url)
        original_url = url
        deadline = self.clock() + float(self.policy["timeout_seconds"])
        redirects = []
        current = url
        max_redir = int(self.policy["max_redirects"])
        for hop in range(max_redir + 1):
            parsed = urllib.parse.urlsplit(current)
            if parsed.scheme not in ({"https"} | ({"http"} if self.policy.get(
                    "allow_http") else set())) or not parsed.hostname:
                return self._rejected("URL_SCHEME_OR_HOST_INVALID",
                                      f"scheme={parsed.scheme}", original_url)
            if parsed.username or parsed.password:
                return self._rejected("URL_CREDENTIALS_FORBIDDEN", "", original_url)
            host = parsed.hostname.lower()
            if not _host_allowed(host, self.policy["allowed_roots"]):
                return self._rejected("HOST_NOT_ALLOWED", host, original_url)
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            remaining = deadline - self.clock()
            if remaining <= 0:
                return self._blocked_result("TIMEOUT", "deadline", original_url,
                                            redirects)
            try:
                ips = _resolve_public(host, port, self.resolver)
            except TransportBlocked as exc:
                return self._blocked_result(exc.reason, exc.detail,
                                            original_url, redirects)
            pinned_ip = ips[0]
            try:
                status, headers, response, sock = self.backend.open(
                    parsed, pinned_ip, remaining)
            except (socket.timeout, TimeoutError):
                return self._blocked_result("TIMEOUT", "socket timeout",
                                            original_url, redirects)
            except TransportBlocked as exc:
                return self._blocked_result(exc.reason, exc.detail,
                                            original_url, redirects)
            except Exception as exc:  # noqa: BLE001
                return self._blocked_result("TRANSPORT_ERROR",
                                            f"{type(exc).__name__}: {exc}",
                                            original_url, redirects)
            redirects.append({
                "hop": hop, "url": current, "pinned_ip": pinned_ip,
                "status": status,
            })
            if status in (301, 302, 303, 307, 308):
                try:
                    response.close()
                    sock.close()
                except Exception:  # noqa: BLE001
                    pass
                location = headers.get("location")
                if not location:
                    return self._rejected("REDIRECT_NO_LOCATION", "", original_url)
                if hop >= max_redir:
                    return self._rejected("REDIRECT_LIMIT", location, original_url)
                nxt = urllib.parse.urljoin(current, location)
                np = urllib.parse.urlsplit(nxt)
                nh = (np.hostname or "").lower()
                if np.scheme not in ({"https"} | ({"http"} if self.policy.get(
                        "allow_http") else set())) or not _host_allowed(
                        nh, self.policy["allowed_roots"]):
                    return self._blocked_result(
                        "REDIRECT_TARGET_BLOCKED", nh, original_url, redirects)
                try:
                    _resolve_public(nh, np.port or (
                        443 if np.scheme == "https" else 80), self.resolver)
                except TransportBlocked as exc:
                    return self._blocked_result(
                        exc.reason, f"redirect:{exc.detail}", original_url,
                        redirects)
                current = nxt
                continue
            if status in (401, 403, 407):
                self._close(response, sock)
                return self._blocked_result(
                    "AUTH_REQUIRED_NOT_ALLOWED", f"HTTP {status}",
                    original_url, redirects)
            if status < 200 or status >= 300:
                self._close(response, sock)
                return self._blocked_result("HTTP_STATUS", str(status),
                                            original_url, redirects)
            cap = int(self.policy["max_response_bytes"])
            collected = bytearray()
            truncated = False
            try:
                while True:
                    if self.clock() > deadline:
                        return self._blocked_result(
                            "TIMEOUT", "body deadline", original_url, redirects)
                    chunk = response.read(min(8192, cap + 1 - len(collected)))
                    if not chunk:
                        break
                    collected.extend(chunk)
                    if len(collected) > cap:
                        truncated = True
                        collected = collected[:cap]
                        break
            except (socket.timeout, TimeoutError):
                return self._blocked_result("TIMEOUT", "body timeout",
                                            original_url, redirects)
            finally:
                self._close(response, sock)
            encoding = (headers.get("content-encoding") or "").lower()
            raw = bytes(collected)
            if encoding in ("gzip", "deflate"):
                try:
                    d = zlib.decompressobj(16 + zlib.MAX_WBITS
                                           if encoding == "gzip" else zlib.MAX_WBITS)
                    decoded = d.decompress(raw, cap + 1)
                    if len(decoded) > cap or d.unconsumed_tail:
                        truncated = True
                        decoded = decoded[:cap]
                    raw = decoded
                except Exception:  # noqa: BLE001
                    return self._blocked_result("DECOMPRESSION_ERROR", encoding,
                                                original_url, redirects)
            if len(raw) > cap:
                truncated = True
                raw = raw[:cap]
            has_entity = bool(re.search(rb"<!\s*ENTITY\b", raw, re.IGNORECASE))
            doctypes = list(re.finditer(rb"<!\s*DOCTYPE\b([^>]*)>", raw,
                                        re.IGNORECASE | re.DOTALL))
            unsafe_doctype = any(
                b"[" in m.group(1)
                or b"SYSTEM" in m.group(1).upper()
                or b"PUBLIC" in m.group(1).upper()
                for m in doctypes)
            html_doctype = bool(doctypes) and all(
                re.fullmatch(rb"\s*html\s*", m.group(1), re.IGNORECASE)
                for m in doctypes)
            if (has_entity or unsafe_doctype
                    or (doctypes and not (
                        "text/html" in (headers.get("content-type") or "").lower()
                        and html_doctype))):
                return self._blocked_result(
                    "XML_DTD_OR_ENTITY_REJECTED", "DTD/entity in fetched bytes",
                    original_url, redirects)
            text = raw.decode("utf-8-sig", errors="replace")
            safe_headers = {
                k: headers[k] for k in (
                    "content-type", "content-length", "last-modified", "date")
                if k in headers
            }
            return {
                "ok": not truncated,
                "status": "PARTIAL" if truncated else "HIT",
                "reason": "MAX_RESPONSE_BYTES_EXCEEDED" if truncated else None,
                "original_url": original_url, "final_url": current,
                "retrieved_at": utc_now(),
                "published_at": headers.get("last-modified"),
                "status_code": status,
                "bytes": len(raw), "truncated": truncated,
                "content_sha256": sha256_bytes(raw),
                "content_type": headers.get("content-type"),
                "content_text": text,
                "raw_bytes_private": raw,
                "safe_headers": safe_headers,
                "redirects": redirects,
                "transport_policy": {
                    "method": "GET", "credentials_sent": False,
                    "cookies_sent": False, "proxy_env_used": False,
                    "timeout_seconds": self.policy["timeout_seconds"],
                    "max_response_bytes": cap,
                    "allowed_roots": list(self.policy["allowed_roots"]),
                    "max_redirects": max_redir,
                    "pinned_ip": pinned_ip,
                },
            }

    @staticmethod
    def _close(response, sock):
        try:
            response.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass

    @staticmethod
    def _rejected(reason: str, detail: str, url: str) -> dict:
        return {
            "ok": False, "status": "REJECTED", "reason": reason,
            "detail": detail, "original_url": url, "results": [],
            "transport_policy": {"method": "GET", "credentials_sent": False,
                                 "cookies_sent": False},
        }

    @staticmethod
    def _blocked_result(reason: str, detail: str, url: str, redirects) -> dict:
        return {
            "ok": False,
            "status": "SKIPPED" if reason in (
                "HOST_NOT_ALLOWED", "PRIVATE_OR_NON_GLOBAL_IP",
                "METADATA_IP_BLOCKED", "REDIRECT_TARGET_BLOCKED",
                "AUTH_REQUIRED_NOT_ALLOWED") else "ERROR",
            "reason": reason, "detail": detail, "original_url": url,
            "redirects": redirects, "results": [],
            "transport_policy": {"method": "GET", "credentials_sent": False,
                                 "cookies_sent": False},
        }


def cmd_web_fetch(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs web-fetch", add_help=False)
    parser.add_argument("--url", required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--method", default="GET")
    parser.add_argument("--out", type=Path)
    ns = parser.parse_args(args)
    cfg_path = ns.config or bundled_config_path(
        "knowledge", "connectors", "u1-policy.json")
    data, resolved = _load_json_file(cfg_path)
    policy = _validate_u1_policy(data)
    client = U1Client(policy)
    result = client.get(ns.url, method=ns.method)
    raw_bytes = result.pop("raw_bytes_private", None)
    if result.get("status") == "HIT" and isinstance(raw_bytes, bytes) and ns.out:
        raw_dir = ns.out / "u1-raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        content_sha = str(result.get("content_sha256") or "")
        raw_ref = f"u1-raw/{content_sha}.bin"
        (ns.out / raw_ref).write_bytes(raw_bytes)
        transport = result.get("transport_policy") or {}
        receipt = r5.make_direct_receipt(
            str(result.get("original_url") or ns.url),
            content_sha,
            "u1-" + content_sha[:24],
            raw_ref,
            pinned_ip=bool(transport.get("pinned_ip")))
        result.update({
            "acquisition_class": "DIRECT_U1_GET",
            "origin_verified": True,
            "direct_transport_receipt": receipt,
            "capture_hash_basis": "ORIGINAL_HTTP_BODY_SHA256",
            "source_quality": None,
            "source_quality_unverified": True,
            "evidence_class": "DIRECT_U1_GET",
        })
    elif result.get("status") == "HIT":
        result.update({
            "acquisition_class": "DIRECT_U1_GET",
            "origin_verified": False,
            "direct_transport_receipt": "ABSENT",
            "capture_hash_basis": "ORIGINAL_HTTP_BODY_SHA256",
            "source_quality": None,
            "source_quality_unverified": True,
            "evidence_class": "DIRECT_UNVERIFIED",
            "reason": "RAW_CAPTURE_OUTPUT_REQUIRED_FOR_RECEIPT",
        })
    elif result.get("status") == "PARTIAL":
        result.update({
            "acquisition_class": "DIRECT_U1_GET",
            "origin_verified": False,
            "direct_transport_receipt": "ABSENT",
            "capture_hash_basis": "ORIGINAL_HTTP_BODY_SHA256",
            "source_quality": None,
            "source_quality_unverified": True,
            "evidence_class": "DIRECT_UNVERIFIED",
        })
    else:
        result.update({
            "acquisition_class": "DIRECT_U1_GET",
            "origin_verified": False,
            "direct_transport_receipt": "ABSENT",
            "source_quality": None,
            "evidence_class": "DIRECT_UNVERIFIED",
        })
    result = {"schema_version": SCHEMA_VERSION, "kind": "U1WebFetchResult",
              **result}
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "web-fetch.json", result)
    code = 0
    if result.get("status") in ("REJECTED", "ERROR", "SKIPPED"):
        code = 3
    return result, code


def cmd_operator_fed_intake(args: list[str], ctx: dict) -> dict:
    """Record platform/operator-fed public text as non-independent evidence."""
    del ctx
    p = JsonParser(prog="ckrs operator-fed-intake", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    ns = p.parse_args(args)
    raw, _, _ = read_file_checked(ns.input, max_bytes=1024 * 1024)
    record = json.loads(raw.decode("utf-8-sig"))
    result = r5.operator_intake_record(record)
    ns.out.mkdir(parents=True, exist_ok=True)
    write_json_atomic(ns.out / "operator-intake.json", result)
    return {"ok": True, "result": result}


def _kb_request(endpoint: str, path: str, account: str | None, params: dict,
                timeout: float = 10.0, auth_token_file: Path | None = None) -> dict:
    parsed = urllib.parse.urlsplit(endpoint)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise CliError("KB_ENDPOINT_INVALID", "endpoint 必須是 http(s) URL", 2)
    token = None
    if auth_token_file is not None:
        raw_tok, _, _ = read_file_checked(auth_token_file, max_bytes=4096)
        token = raw_tok.decode("utf-8-sig", errors="strict").strip()
        if not token:
            raise CliError("KB_AUTH_TOKEN_EMPTY", "auth token 不可為空", 3)
    elif not account or not account.strip():
        raise CliError("KB_ACCOUNT_REQUIRED", "account 不可為空", 3)
    host = parsed.hostname.lower()
    if host in ("169.254.169.254", "metadata.google.internal"):
        raise CliError("KB_METADATA_BLOCKED", "拒絕 cloud metadata endpoint", 3)
    query = urllib.parse.urlencode(params)
    full_path = path + ("?" + query if query else "")
    # Only GET is implemented; there is deliberately no write path.
    conn_cls = (http.client.HTTPSConnection if parsed.scheme == "https"
                else http.client.HTTPConnection)
    conn = conn_cls(parsed.hostname, parsed.port or (
        443 if parsed.scheme == "https" else 80), timeout=timeout)
    try:
        if token is not None:
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Connection": "close",
            }
        else:
            headers = {
                "X-CKRS-Account": account,
                "Accept": "application/json",
                "Connection": "close",
            }
        conn.request("GET", full_path, headers=headers)
        resp = conn.getresponse()
        body = resp.read(2 * 1024 * 1024)
        try:
            data = json.loads(body.decode("utf-8"))
        except Exception:  # noqa: BLE001
            data = {"raw": body.decode("utf-8", errors="replace")}
        return {"status_code": resp.status, "data": data,
                "method": "GET", "request_path": full_path}
    except OSError as exc:
        return {"status_code": 0, "data": None, "error": f"{type(exc).__name__}: {exc}",
                "method": "GET", "request_path": full_path}
    finally:
        conn.close()


def _kb_op(ns, path: str, params: dict):
    res = _kb_request(ns.endpoint, path, ns.account, params,
                      auth_token_file=ns.auth_token_file)
    server_auth = (res.get("data") or {}).get("auth") if isinstance(res.get("data"), dict) else None
    token_mode = ns.auth_token_file is not None
    base = {
        "schema_version": SCHEMA_VERSION,
        "kind": "ReadOnlyKBConnectorResult",
        "connector": "ckrs_readonly_kb_http",
        "auth_model": ("BEARER_TOKEN_FILE_SERVER_VERIFIED" if token_mode
                       else "CALLER_SUPPLIED_HEADER_FIXTURE_ONLY_NOT_AUTH"),
        "production_auth_verified": False,
        "server_reported_auth": server_auth,
        "method": "GET",
        "write_attempted": False,
        "endpoint": ns.endpoint,
        "account": None if token_mode else ns.account,
        "token_file_used": token_mode,
        "retrieved_at": utc_now(),
        "status_code": res["status_code"],
    }
    if res["status_code"] == 0:
        out = {**base, "ok": False, "status": "UNAVAILABLE",
               "error": {"code": "CONNECTOR_UNAVAILABLE",
                         "message": res.get("error", "")}}
    elif res["status_code"] == 403:
        out = {**base, "ok": False, "status": "ACCESS_DENIED",
               "error": {"code": "ACCESS_DENIED",
                         "message": "server ACL denied account/dataset"}}
    elif res["status_code"] == 401:
        out = {**base, "ok": False, "status": "ACCESS_DENIED",
               "error": {"code": "ACCOUNT_REQUIRED", "message": "account missing"}}
    elif res["status_code"] >= 400:
        out = {**base, "ok": False, "status": "ERROR",
               "error": {"code": f"HTTP_{res['status_code']}",
                         "message": "KB request failed"}}
    else:
        out = {**base, "ok": True, "status": "HIT", "data": res["data"]}
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "kb-result.json", out)
    return out, 0 if out["ok"] else 3


def _kb_parser(prog):
    p = JsonParser(prog=prog, add_help=False)
    p.add_argument("--endpoint", required=True)
    p.add_argument("--account")
    p.add_argument("--auth-token-file", type=Path)
    p.add_argument("--out", type=Path)
    return p


def cmd_kb_datasets(args: list[str], ctx: dict) -> dict:
    del ctx
    ns = _kb_parser("ckrs kb-datasets").parse_args(args)
    if bool(ns.account) == bool(ns.auth_token_file):
        raise CliError("KB_AUTH_MODE_INVALID",
                       "account 與 auth-token-file 必須擇一", 2)
    return _kb_op(ns, "/v1/datasets", {})


def cmd_kb_search(args: list[str], ctx: dict) -> dict:
    del ctx
    p = _kb_parser("ckrs kb-search")
    p.add_argument("--dataset", required=True)
    p.add_argument("--query", required=True)
    ns = p.parse_args(args)
    if bool(ns.account) == bool(ns.auth_token_file):
        raise CliError("KB_AUTH_MODE_INVALID",
                       "account 與 auth-token-file 必須擇一", 2)
    return _kb_op(ns, "/v1/search",
                  {"dataset": ns.dataset, "q": ns.query})


def cmd_kb_retrieve(args: list[str], ctx: dict) -> dict:
    del ctx
    p = _kb_parser("ckrs kb-retrieve")
    p.add_argument("--dataset", required=True)
    p.add_argument("--document-id", required=True)
    p.add_argument("--chunk-id", required=True)
    ns = p.parse_args(args)
    if bool(ns.account) == bool(ns.auth_token_file):
        raise CliError("KB_AUTH_MODE_INVALID",
                       "account 與 auth-token-file 必須擇一", 2)
    return _kb_op(ns, "/v1/retrieve", {
        "dataset": ns.dataset, "document_id": ns.document_id,
        "chunk_id": ns.chunk_id})


def register(api) -> None:
    api.command("web-fetch", cmd_web_fetch,
                "U1 GET-only/no-credential/30s/256KiB/allowlist/SSRF fetcher")
    api.command("operator-fed-intake", cmd_operator_fed_intake,
                "平台/operator-fed 文字 intake：固定 OPERATOR_FED_NOT_DIRECT_FETCH，不升格 DIRECT")
    api.command("kb-datasets", cmd_kb_datasets,
                "唯讀 KB HTTP 合約 connector：自填 header 非真認證，production 未證")
    api.command("kb-search", cmd_kb_search,
                "唯讀 KB 合約搜尋；fixture header 結果不得充 production ACL 正向")
    api.command("kb-retrieve", cmd_kb_retrieve,
                "唯讀知識庫 connector：取回 chunk 與 original locator")
