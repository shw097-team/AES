#!/usr/bin/env python3
"""Isolated HTTP contract fixture. Caller-supplied account header is NOT auth."""
from __future__ import annotations

import argparse
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DATASETS = {
    "dataset_alpha": {
        "owner": "alice",
        "docs": [
            {
                "document_id": "alpha-doc-1",
                "chunk_id": "alpha-doc-1#c1",
                "revision": "rev-1",
                "title": "Alpha Operations",
                "locator": "kb://dataset_alpha/alpha-doc-1/page=1#c1",
                "text": "ALPHA-KB-7010 checkpoint wal durability note.",
            }
        ],
    },
    "dataset_beta": {
        "owner": "bob",
        "docs": [
            {
                "document_id": "beta-doc-1",
                "chunk_id": "beta-doc-1#c1",
                "revision": "rev-2",
                "title": "Beta Research",
                "locator": "kb://dataset_beta/beta-doc-1/page=4#c1",
                "text": "BETA-KB-8802 independent dataset finding.",
            }
        ],
    },
}

LOG = []
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _deny_write(self):
        LOG.append({"method": self.command, "path": self.path, "mutated": False})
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
        account = (self.headers.get("X-CKRS-Account") or "").strip()
        qs = parse_qs(parsed.query)
        LOG.append({"method": "GET", "path": parsed.path, "account": account,
                    "dataset": (qs.get("dataset") or [None])[0]})
        if parsed.path == "/v1/health":
            return self._send(200, {"ok": True, "read_only": True})
        if parsed.path == "/v1/_log":
            return self._send(200, {"log": LOG})
        if not account:
            return self._send(401, {"error": "ACCOUNT_REQUIRED"})
        if parsed.path == "/v1/datasets":
            allowed = [{"dataset_id": k, "revision": v["docs"][0]["revision"]}
                       for k, v in DATASETS.items() if v["owner"] == account]
            return self._send(200, {"account": account, "datasets": allowed,
                                    "acl": "UNAUTHENTICATED_HEADER_CONTRACT_FIXTURE"})
        if parsed.path in ("/v1/search", "/v1/retrieve"):
            dataset = (qs.get("dataset") or [""])[0]
            if dataset not in DATASETS:
                return self._send(404, {"error": "DATASET_NOT_FOUND"})
            if DATASETS[dataset]["owner"] != account:
                return self._send(403, {"error": "ACCESS_DENIED",
                                        "dataset": dataset})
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
                            "acl_evidence": "FIXTURE_HEADER_MATCH_NOT_AUTH",
                        })
                return self._send(200, {"dataset": dataset, "query": q,
                                        "hits": hits,
                                        "acl": "UNAUTHENTICATED_HEADER_CONTRACT_FIXTURE"})
            document_id = (qs.get("document_id") or [""])[0]
            chunk_id = (qs.get("chunk_id") or [""])[0]
            for d in docs:
                if d["document_id"] == document_id and d["chunk_id"] == chunk_id:
                    return self._send(200, {
                        "dataset": dataset, "document": d,
                        "acl": "UNAUTHENTICATED_HEADER_CONTRACT_FIXTURE"})
            return self._send(404, {"error": "CHUNK_NOT_FOUND"})
        return self._send(404, {"error": "NOT_FOUND"})


def make_server(host: str = "127.0.0.1", port: int = 0):
    return ThreadingHTTPServer((host, port), Handler)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--port-file")
    args = ap.parse_args()
    srv = make_server("127.0.0.1", args.port)
    port = srv.server_address[1]
    if args.port_file:
        from pathlib import Path
        Path(args.port_file).write_text(str(port), encoding="utf-8")
    print(json.dumps({"url": f"http://127.0.0.1:{port}", "port": port}),
          flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
