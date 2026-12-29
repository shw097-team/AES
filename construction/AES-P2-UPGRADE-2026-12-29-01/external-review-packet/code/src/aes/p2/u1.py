"""AE-P2-03: U1/bridge channel, safe GET-only fetcher and evidence metrics."""
from __future__ import annotations

import hashlib
import http.client
import ipaddress
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..r21 import evaluation as ev
from ..r21.common import CLAIM_CEILING, canonical_digest, sha256_bytes

DEFAULT_MAX_BYTES = 256 * 1024
DEFAULT_TIMEOUT_S = 30.0

# Strict outbound header allowlist: anything else (including every
# credential-shaped header) is rejected before a request is constructed.
SAFE_REQUEST_HEADERS = frozenset({
    "accept", "accept-encoding", "accept-language", "user-agent",
    "cache-control", "if-none-match", "if-modified-since",
})
_CREDENTIAL_QUERY_RE = re.compile(
    r"(?:token|secret|password|passwd|api_?key|access_?key|credential|"
    r"cookie|session|signature|auth|bearer)"
)


class U1FetchError(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bridge_channel_decision(ckrs_root: str | Path | None = None) -> dict[str, Any]:
    """Acknowledge the CKRS bridge without pretending it is a U1 HIT."""
    base = ev.decide_u1_channel(ckrs_root)
    status = base.get("status")
    return {
        "schema_version": 1,
        "kind": "AES_P2_U1_CHANNEL_DECISION",
        "channel": "CKRS_U1_LOCAL_BRIDGE",
        "owner": base.get("owner"),
        "configured": status == "CONFIGURED",
        "status": ("BRIDGE_ACKNOWLEDGED" if status == "CONFIGURED" else "NOT_CONFIGURED"),
        "partial": status != "CONFIGURED",
        "bridge_acknowledged": status == "CONFIGURED",
        "bridge_kind": "LOCAL_CKRS_BRIDGE" if status == "CONFIGURED" else None,
        "u1_hit_claimed": False,
        "fabricated_no_match": False,
        "base_channel": base,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def validate_ledger_bridge(ledger_path: str | Path, *, raw_root: str | Path | None = None,
                           ckrs_root: str | Path | None = None,
                           runner: Callable | None = None) -> dict[str, Any]:
    receipt = ev.validate_ledger_via_ckrs(
        ledger_path, raw_root=raw_root, ckrs_root=ckrs_root, runner=runner)
    return _wrap_bridge_receipt(dict(receipt))


def evidence_span_bridge(raw_file: str | Path, quote: str, *, sha256: str | None = None,
                         locator: str | None = None,
                         ckrs_root: str | Path | None = None,
                         runner: Callable | None = None) -> dict[str, Any]:
    receipt = ev.evidence_span_via_ckrs(
        raw_file, quote, sha256=sha256, locator=locator, ckrs_root=ckrs_root,
        runner=runner)
    return _wrap_bridge_receipt(dict(receipt))


def _wrap_bridge_receipt(base: dict[str, Any]) -> dict[str, Any]:
    wrapper = {
        "schema_version": 1,
        "kind": "AES_P2_U1_BRIDGE_RECEIPT",
        "bridge_acknowledged": base.get("channel_status") == "CONFIGURED",
        "u1_hit_claimed": False,
        "channel": "LOCAL_CKRS_BRIDGE",
        "base_receipt": base,
        "base_receipt_digest": base.get("digest") or canonical_digest(base),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    wrapper["receipt_digest"] = canonical_digest(wrapper)
    return wrapper


def _is_public_ip(ip: ipaddress._BaseAddress) -> bool:
    return bool(ip.is_global) and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    )


def _is_credential_query_key(key: str) -> bool:
    k = re.sub(r"[-\s]", "_", str(key).casefold())
    if k in {"key", "sig", "auth", "token", "secret", "password", "passwd",
             "pwd", "apikey", "api_key", "cookie", "session", "signature",
             "credential", "credentials", "authorization", "bearer"}:
        return True
    return bool(_CREDENTIAL_QUERY_RE.search(k)) or k.endswith("_key")


def _credential_query_keys(url: str) -> list[str]:
    parsed = urllib.parse.urlsplit(url)
    return [str(k) for k, _v in urllib.parse.parse_qsl(
        parsed.query, keep_blank_values=True) if _is_credential_query_key(k)]


def _actual_request_credentials_sent(req: urllib.request.Request, url: str) -> bool:
    """Derive credential transmission from the actual outgoing request."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.username or parsed.password:
        return True
    if _credential_query_keys(url):
        return True
    for k, _v in req.header_items():
        if str(k).casefold() not in SAFE_REQUEST_HEADERS:
            return True
    return False


class SafeHttpGetFetcher:
    """GET-only, credential-free, allowlisted, SSRF/redirect/size bounded fetcher.

    No proxy is used; no Authorization/Cookie header is ever added.  A caller
    cannot choose a method.  Redirects are refused.
    """

    def __init__(
        self,
        *,
        allowed_hosts: list[str],
        max_bytes: int = DEFAULT_MAX_BYTES,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        resolver: Callable[[str, int], list[tuple]] | None = None,
        opener: Callable[[urllib.request.Request, float, str], Any] | None = None,
    ):
        if not allowed_hosts or not all(isinstance(h, str) and h.strip() for h in allowed_hosts):
            raise U1FetchError("ALLOWLIST_REQUIRED")
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) \
                or not (1 <= max_bytes <= DEFAULT_MAX_BYTES):
            raise U1FetchError("MAX_BYTES_INVALID", "must be 1..262144")
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) \
                or not (0 < timeout_s <= DEFAULT_TIMEOUT_S):
            raise U1FetchError("TIMEOUT_INVALID", "must be >0 and <=30s")
        self.allowed_hosts = {h.strip().casefold() for h in allowed_hosts}
        self.max_bytes = max_bytes
        self.timeout_s = float(timeout_s)
        self.resolver = resolver or (lambda host, port: socket.getaddrinfo(
            host, port, type=socket.SOCK_STREAM))
        self.opener = opener or self._default_open
        self._last_pinned_ip: str | None = None

    @staticmethod
    def _default_open(req: urllib.request.Request, timeout: float, pinned_ip: str):
        parsed = urllib.parse.urlsplit(req.full_url)
        host = parsed.hostname or ""
        port = parsed.port or 443
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        class _PinnedHTTPSConnection(http.client.HTTPSConnection):
            def __init__(self, h, p, ip, timeout_s):
                super().__init__(h, p, timeout=timeout_s,
                                 context=ssl.create_default_context())
                self._pinned_ip = ip

            def connect(self):  # noqa: D401
                raw = socket.create_connection(
                    (self._pinned_ip, self.port), self.timeout)
                self.sock = self._context.wrap_socket(
                    raw, server_hostname=self.host)

        class _Resp:
            def __init__(self, conn, resp, url):
                self._conn = conn
                self._resp = resp
                self.status = resp.status
                self.headers = resp.headers
                self._url = url

            def read(self, n=-1):
                return self._resp.read(n)

            def geturl(self):
                return self._url

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                try:
                    self._resp.close()
                finally:
                    self._conn.close()
                return False

        conn = _PinnedHTTPSConnection(host, port, pinned_ip, timeout)
        conn.request("GET", path, headers=dict(req.headers))
        return _Resp(conn, conn.getresponse(), req.full_url)

    def _validate_url(self, url: str) -> tuple[str, int]:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https":
            raise U1FetchError("SCHEME_NOT_ALLOWED_HTTPS_ONLY")
        if parsed.username or parsed.password:
            raise U1FetchError("URL_CREDENTIALS_FORBIDDEN")
        qkeys = _credential_query_keys(url)
        if qkeys:
            raise U1FetchError("QUERY_CREDENTIALS_FORBIDDEN", ",".join(qkeys))
        host = (parsed.hostname or "").strip().casefold()
        if not host:
            raise U1FetchError("HOST_MISSING")
        if host not in self.allowed_hosts:
            raise U1FetchError("HOST_NOT_IN_ALLOWLIST")
        if host.endswith(".local") or host == "localhost":
            raise U1FetchError("SSRF_PRIVATE_OR_LOCAL_HOST")
        port = parsed.port or 443
        if port != 443:
            raise U1FetchError("PORT_NOT_ALLOWED", str(port))
        try:
            infos = self.resolver(host, port)
        except Exception as exc:  # noqa: BLE001
            raise U1FetchError("DNS_RESOLUTION_FAILED", str(exc)) from exc
        if not infos:
            raise U1FetchError("DNS_NO_RESULTS")
        public_ips: list[str] = []
        for info in infos:
            sockaddr = info[4] if len(info) >= 5 else ()
            ip_text = sockaddr[0] if sockaddr else ""
            try:
                ip = ipaddress.ip_address(ip_text)
            except ValueError:
                raise U1FetchError("DNS_INVALID_IP")
            if _is_public_ip(ip):
                public_ips.append(str(ip))
                continue
            raise U1FetchError("SSRF_PRIVATE_OR_LOCAL_IP_BLOCKED", str(ip))
        if not public_ips:
            raise U1FetchError("SSRF_NO_PUBLIC_IP")
        self._last_pinned_ip = public_ips[0]
        return host, port

    def fetch(
        self,
        url: str,
        *,
        store: Any = None,
        ref_id: str | None = None,
        operator_fed: bool = False,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        recv = _utcnow()
        safe_headers: dict[str, str] = {}
        for k, v in (headers or {}).items():
            key_s = str(k).strip()
            kl = key_s.casefold()
            if "\r" in key_s or "\n" in key_s or "\r" in str(v) or "\n" in str(v):
                raise U1FetchError("HEADER_INJECTION_FORBIDDEN")
            if kl not in SAFE_REQUEST_HEADERS:
                if _CREDENTIAL_QUERY_RE.search(re.sub(r"[-\s]", "_", kl)) or \
                        kl in {"authorization", "proxy-authorization", "cookie",
                               "x-api-key", "api-key", "x-auth-token", "private-token"}:
                    raise U1FetchError("CREDENTIAL_HEADERS_FORBIDDEN", key_s)
                raise U1FetchError("UNSAFE_HEADER_FORBIDDEN", key_s)
            safe_headers[key_s] = str(v)
        req = None
        credentials_sent = False
        request_sent = False
        try:
            self._last_pinned_ip = None
            self._validate_url(url)
            pinned_ip = self._last_pinned_ip or ""
            req = urllib.request.Request(url, headers=safe_headers, method="GET")
            credentials_sent = _actual_request_credentials_sent(req, url)
            if credentials_sent:
                raise U1FetchError("CREDENTIAL_TRANSMISSION_FORBIDDEN")
            request_sent = True
            with self.opener(req, self.timeout_s, pinned_ip) as resp:
                status = int(getattr(resp, "status", 200))
                if 300 <= status < 400:
                    raise U1FetchError("REDIRECT_BLOCKED", str(status))
                data = resp.read(self.max_bytes + 1)
                if len(data) > self.max_bytes:
                    raise U1FetchError("RESPONSE_TOO_LARGE", str(len(data)))
                final_url = getattr(resp, "geturl", lambda: url)()
                if final_url != url:
                    # A redirect that changes URL is never accepted.
                    raise U1FetchError("REDIRECT_BLOCKED", str(final_url))
                headers_out = {}
                raw_headers = getattr(resp, "headers", None)
                if raw_headers is not None:
                    for k in ("content-type", "content-length", "etag"):
                        if raw_headers.get(k) is not None:
                            headers_out[k] = raw_headers.get(k)
        except U1FetchError as exc:
            return self._error_receipt(
                url, exc.code, recv, str(exc),
                credentials_sent=credentials_sent, request_sent=request_sent)
        except urllib.error.HTTPError as exc:
            code = "REDIRECT_BLOCKED" if 300 <= int(exc.code or 0) < 400 else "HTTP_ERROR"
            return self._error_receipt(
                url, code, recv, str(exc.code),
                credentials_sent=credentials_sent, request_sent=request_sent)
        except Exception as exc:  # noqa: BLE001
            msg = str(exc).lower()
            code = ("TIMEOUT" if isinstance(exc, (TimeoutError, socket.timeout))
                    or "timeout" in msg or "timed out" in msg else "FETCH_FAILED")
            return self._error_receipt(
                url, code, recv, f"{type(exc).__name__}:{exc}",
                credentials_sent=credentials_sent, request_sent=request_sent)
        body_sha = sha256_bytes(data)
        receipt = {
            "schema_version": 1,
            "kind": "AES_P2_U1_HTTP_GET_RECEIPT",
            "ok": True,
            "method": "GET",
            "url": url,
            "host": urllib.parse.urlsplit(url).hostname,
            "status_code": status,
            "bytes": len(data),
            "body_sha256": body_sha,
            "max_bytes": self.max_bytes,
            "timeout_s": self.timeout_s,
            "redirect_followed": False,
            "credentials_sent": credentials_sent,
            "request_sent": request_sent,
            "outgoing_header_names": sorted(
                {str(k).casefold() for k, _v in req.header_items()}) if req is not None else [],
            "query_param_names": sorted(
                str(k) for k, _v in urllib.parse.parse_qsl(
                    urllib.parse.urlsplit(url).query, keep_blank_values=True)),
            "u1_hit_claimed": False,
            "channel": "GET_ONLY_SAFE_FETCHER",
            "operator_fed": bool(operator_fed),
            "pinned_public_ip": pinned_ip,
            "received_at": recv,
            "response_headers": headers_out,
            "evidence_ref": None,
            "raw_receipt_sha256": None,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        if store is not None:
            rid = ref_id or ("u1-" + body_sha[:16])
            stored = store.store_new(data, ref_id=rid, operator_fed=operator_fed)
            receipt["evidence_ref"] = {
                "ref_id": rid,
                "sha256": stored["sha256"],
                "path": stored["path"],
                "dropped_duplicate": stored["dropped_duplicate"],
            }
        receipt["raw_receipt_sha256"] = canonical_digest(receipt)
        return receipt

    def _error_receipt(self, url: str, code: str, recv: str, detail: str,
                       *, credentials_sent: bool = False,
                       request_sent: bool = False) -> dict[str, Any]:
        receipt = {
            "schema_version": 1,
            "kind": "AES_P2_U1_HTTP_GET_RECEIPT",
            "ok": False,
            "method": "GET",
            "url": url,
            "error_code": code,
            "detail": detail,
            "redirect_followed": False,
            "credentials_sent": bool(credentials_sent),
            "request_sent": bool(request_sent),
            "u1_hit_claimed": False,
            "received_at": recv,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        receipt["raw_receipt_sha256"] = canonical_digest(receipt)
        return receipt


def measure_evidence_directory(root: str | Path) -> dict[str, Any]:
    """Measure actual evidence file count and content duplication ratio."""
    rootp = Path(root)
    ignored_names = {"operator-fed-manifest.json", "index.json"}
    files = ([p for p in sorted(rootp.rglob("*"))
              if p.is_file() and p.name not in ignored_names]
             if rootp.is_dir() else [])
    seen: dict[str, int] = {}
    sizes: dict[str, int] = {}
    total = 0
    for p in files:
        data = p.read_bytes()
        total += len(data)
        dg = hashlib.sha256(data).hexdigest()
        seen[dg] = seen.get(dg, 0) + 1
        sizes[dg] = len(data)
    dup_extra_bytes = sum((count - 1) * sizes[dg]
                          for dg, count in seen.items() if count > 1)
    unique = len(seen)
    operator_fed_ratio = None
    om = rootp / "operator-fed-manifest.json"
    if om.is_file():
        try:
            flags = json.loads(om.read_text(encoding="utf-8")).get("files")
        except Exception:
            flags = None
        if isinstance(flags, dict) and files:
            fed = sum(1 for p in files
                      if flags.get(p.relative_to(rootp).as_posix()) is True)
            operator_fed_ratio = round(fed / len(files), 6)
    return {
        "schema_version": 1,
        "kind": "AES_P2_EVIDENCE_DIRECTORY_METRICS",
        "root": str(rootp),
        "file_count": len(files),
        "unique_content_count": unique,
        "duplicate_content_count": len(files) - unique,
        "total_bytes": total,
        "duplicate_extra_bytes": dup_extra_bytes,
        "duplication_ratio": round(dup_extra_bytes / total, 6) if total else 0.0,
        "duplication_definition": "EXTRA_DUPLICATE_COPIES_BYTES_OVER_TOTAL_BYTES",
        "operator_fed_ratio": operator_fed_ratio,
        "claim_ceiling": CLAIM_CEILING,
    }


class PersistentEvidenceStore(ev.EvidenceStore):
    """Disk-persisted index over the existing content-addressed EvidenceStore."""

    def __init__(self, root: str | Path):
        super().__init__(root)
        self.index_path = self.root / "index.json"
        self._load()

    def _load(self) -> None:
        if not self.index_path.is_file():
            return
        try:
            doc = json.loads(self.index_path.read_text(encoding="utf-8"))
        except Exception:
            return
        if isinstance(doc, dict) and isinstance(doc.get("records"), dict):
            self.records.update(doc["records"])
            self.by_digest.update(doc.get("by_digest") or {})

    def _persist(self) -> None:
        doc = {
            "schema_version": 1,
            "kind": "AES_P2_PERSISTENT_EVIDENCE_INDEX",
            "records": self.records,
            "by_digest": self.by_digest,
        }
        self.index_path.write_text(
            json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")

    def store_new(self, body: bytes, *, ref_id: str, operator_fed: bool = False,
                  historical: bool = False, pinned: bool = False) -> dict:
        rec = super().store_new(body, ref_id=ref_id, operator_fed=operator_fed,
                                historical=historical, pinned=pinned)
        self._persist()
        return rec

    def metrics(self) -> dict:
        out = super().metrics()
        files = [p for p in self.root.rglob("*") if p.is_file() and p.name != "index.json"]
        out["evidence_file_count"] = len(files)
        return out


class U1ReceiptLedger:
    """Append-only hash-chained raw receipt ledger (one JSONL file)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, receipt: dict[str, Any]) -> dict[str, Any]:
        prev = "0" * 64
        if self.path.is_file():
            lines = [ln for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                prev = json.loads(lines[-1])["line_hash"]
        body = {
            "schema_version": 1,
            "prev_hash": prev,
            "receipt": receipt,
            "receipt_sha256": canonical_digest(receipt),
            "claim_ceiling": CLAIM_CEILING,
        }
        body["line_hash"] = canonical_digest(body)
        with self.path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(body, ensure_ascii=False, sort_keys=True) + "\n")
        return body

    def verify_chain(self) -> dict[str, Any]:
        errors: list[str] = []
        prev = "0" * 64
        count = 0
        if self.path.is_file():
            for i, line in enumerate(self.path.read_text(encoding="utf-8").splitlines()):
                if not line.strip():
                    continue
                count += 1
                try:
                    row = json.loads(line)
                except Exception:
                    errors.append(f"LINE_{i}_UNREADABLE")
                    continue
                if row.get("prev_hash") != prev:
                    errors.append(f"LINE_{i}_PREV_HASH_MISMATCH")
                body = {k: v for k, v in row.items() if k != "line_hash"}
                if row.get("line_hash") != canonical_digest(body):
                    errors.append(f"LINE_{i}_HASH_MISMATCH")
                if row.get("receipt_sha256") != canonical_digest(row.get("receipt") or {}):
                    errors.append(f"LINE_{i}_RECEIPT_HASH_MISMATCH")
                prev = row.get("line_hash") or prev
        return {"ok": not errors, "errors": errors, "count": count, "head_hash": prev,
                "claim_ceiling": CLAIM_CEILING}


__all__ = [
    "DEFAULT_MAX_BYTES", "DEFAULT_TIMEOUT_S", "SafeHttpGetFetcher",
    "PersistentEvidenceStore", "U1FetchError", "U1ReceiptLedger",
    "bridge_channel_decision", "evidence_span_bridge",
    "measure_evidence_directory", "validate_ledger_bridge",
]
