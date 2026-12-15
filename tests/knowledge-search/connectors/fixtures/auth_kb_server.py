#!/usr/bin/env python3
"""Isolated representative read-only KB service with HMAC bearer identity + server ACL.

This is deliberately distinct from the older unauthenticated header contract
fixture. The client receives only per-user bearer tokens; the server verifies
signature/expiry and computes dataset ACL from its own identity table.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


DATASETS = {
    "dataset_alpha": {
        "owner": "alice",
        "docs": [{
            "document_id": "alpha-doc-1",
            "chunk_id": "alpha-doc-1#c1",
            "revision": "rev-1",
            "title": "Alpha Operations",
            "locator": "kb://dataset_alpha/alpha-doc-1/page=1#c1",
            "text": "ALPHA-KB-7010 checkpoint wal durability note.",
        }],
    },
    "dataset_beta": {
        "owner": "bob",
        "docs": [{
            "document_id": "beta-doc-1",
            "chunk_id": "beta-doc-1#c1",
            "revision": "rev-2",
            "title": "Beta Research",
            "locator": "kb://dataset_beta/beta-doc-1/page=4#c1",
            "text": "BETA-KB-8802 independent dataset finding.",
        }],
    },
}
IDENTITIES = {"alice": "dataset_alpha", "bob": "dataset_beta"}
LOG = []


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def mint_token(secret: bytes, subject: str, ttl_seconds: int = 300) -> str:
    if subject not in IDENTITIES:
        raise ValueError("unknown subject")
    payload = json.dumps({
        "sub": subject, "iat": int(time.time()),
        "exp": int(time.time()) + ttl_seconds,
        "aud": "ckrs-isolated-representative-rag",
    }, separators=(",", ":")).encode("utf-8")
    body = _b64(payload)
    sig = _b64(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    return f"{body}.{sig}"


def verify_token(secret: bytes, token: str):
    try:
        body, sig = token.split(".", 1)
        expected = _b64(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None, "BAD_SIGNATURE"
        payload = json.loads(_unb64(body).decode("utf-8"))
        if payload.get("aud") != "ckrs-isolated-representative-rag":
            return None, "BAD_AUDIENCE"
        if int(payload.get("exp") or 0) < int(time.time()):
            return None, "TOKEN_EXPIRED"
        sub = payload.get("sub")
        if sub not in IDENTITIES:
            return None, "UNKNOWN_SUBJECT"
        return sub, None
    except Exception:  # noqa: BLE001
        return None, "MALFORMED_TOKEN"


class Handler(BaseHTTPRequestHandler):
    server_version = "CKRSAuthKB/1.0"
    secret = b""
    audit_path: Path | None = None

    def log_message(self, fmt, *args):
        pass

    def _audit(self, entry: dict):
        LOG.append(entry)
        if self.audit_path:
            with self.audit_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _deny_write(self):
        self._audit({"method": self.command, "path": self.path, "mutated": False,
                     "decision": "READ_ONLY_405"})
        self._send(405, {"error": "READ_ONLY_CONNECTOR", "method": self.command})

    def do_POST(self):
        self._deny_write()

    def do_PUT(self):
        self._deny_write()

    def do_PATCH(self):
        self._deny_write()

    def do_DELETE(self):
        self._deny_write()

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        auth = self.headers.get("Authorization") or ""
        token = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        subject, error = verify_token(self.secret, token) if token else (None, "MISSING_TOKEN")
        token_hash = hashlib.sha256(token.encode()).hexdigest()[:16] if token else None
        base_log = {
            "method": "GET", "path": parsed.path, "token_hash": token_hash,
            "verified_subject": subject, "dataset": (qs.get("dataset") or [None])[0],
            "header_account_present": bool(self.headers.get("X-CKRS-Account")),
        }
        if parsed.path == "/v1/health":
            return self._send(200, {"ok": True, "read_only": True,
                                    "identity_provider": "HMAC_BEARER_V1"})
        if parsed.path == "/v1/_log":
            if not subject:
                return self._send(401, {"error": error or "TOKEN_REQUIRED"})
            return self._send(200, {"log": LOG})
        if not subject:
            self._audit({**base_log, "decision": "UNAUTHORIZED",
                         "reason": error})
            return self._send(401, {"error": error or "TOKEN_REQUIRED",
                                    "auth": {"identity_provider": "HMAC_BEARER_V1",
                                             "verified_subject": None,
                                             "server_acl": "ENFORCED",
                                             "acl_decision": "DENY"}})
        auth_obj = {
            "identity_provider": "HMAC_BEARER_V1",
            "verified_subject": subject,
            "server_acl": "ENFORCED",
            "acl_decision": "ALLOW",
        }
        if parsed.path == "/v1/datasets":
            allowed = [{"dataset_id": k, "revision": v["docs"][0]["revision"]}
                       for k, v in DATASETS.items() if v["owner"] == subject]
            self._audit({**base_log, "decision": "ALLOW",
                         "datasets": [d["dataset_id"] for d in allowed]})
            return self._send(200, {"account": subject, "datasets": allowed,
                                    "acl": "SIGNED_BEARER_SERVER_ACL_ENFORCED",
                                    "auth": auth_obj})
        if parsed.path in ("/v1/search", "/v1/retrieve"):
            dataset = (qs.get("dataset") or [""])[0]
            if dataset not in DATASETS:
                self._audit({**base_log, "decision": "NOT_FOUND"})
                return self._send(404, {"error": "DATASET_NOT_FOUND"})
            if DATASETS[dataset]["owner"] != subject:
                self._audit({**base_log, "decision": "ACCESS_DENIED"})
                return self._send(403, {
                    "error": "ACCESS_DENIED", "dataset": dataset,
                    "auth": {**auth_obj, "acl_decision": "DENY"}})
            docs = DATASETS[dataset]["docs"]
            if parsed.path == "/v1/search":
                q = (qs.get("q") or [""])[0].casefold()
                hits = []
                for d in docs:
                    if q in d["text"].casefold() or q in d["title"].casefold() or not q:
                        hits.append({
                            "document_id": d["document_id"],
                            "chunk_id": d["chunk_id"],
                            "revision": d["revision"],
                            "title": d["title"],
                            "excerpt": d["text"],
                            "original_locator": d["locator"],
                            "acl_evidence": "SERVER_TOKEN_SUBJECT_ACL_ALLOWED",
                        })
                self._audit({**base_log, "decision": "ALLOW",
                             "hits": len(hits)})
                return self._send(200, {
                    "dataset": dataset, "query": q, "hits": hits,
                    "acl": "SIGNED_BEARER_SERVER_ACL_ENFORCED", "auth": auth_obj})
            document_id = (qs.get("document_id") or [""])[0]
            chunk_id = (qs.get("chunk_id") or [""])[0]
            for d in docs:
                if d["document_id"] == document_id and d["chunk_id"] == chunk_id:
                    self._audit({**base_log, "decision": "ALLOW"})
                    return self._send(200, {
                        "dataset": dataset, "document": d,
                        "acl": "SIGNED_BEARER_SERVER_ACL_ENFORCED",
                        "auth": auth_obj})
            return self._send(404, {"error": "CHUNK_NOT_FOUND"})
        return self._send(404, {"error": "NOT_FOUND"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port-file", type=Path, required=True)
    ap.add_argument("--secret-file", type=Path, required=True)
    ap.add_argument("--audit-file", type=Path, required=True)
    args = ap.parse_args()
    Handler.secret = args.secret_file.read_bytes().strip()
    Handler.audit_path = args.audit_file
    args.audit_file.write_text("", encoding="utf-8")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    args.port_file.write_text(str(srv.server_address[1]), encoding="utf-8")
    print(json.dumps({"url": f"http://127.0.0.1:{srv.server_address[1]}",
                      "port": srv.server_address[1],
                      "identity_provider": "HMAC_BEARER_V1"}), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
