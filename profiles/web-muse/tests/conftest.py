from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest


HERE = Path(__file__).resolve().parent
PROFILE_DIR = HERE.parent
DISCOVERY_FIXTURES = PROFILE_DIR / "fixtures" / "discovery-2026-12-16"
if str(PROFILE_DIR) not in sys.path:
    sys.path.insert(0, str(PROFILE_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from fake_net import (  # noqa: E402
    CONNECTProxy, TLSOriginServer, generate_tls_material,
)


@pytest.fixture(scope="session")
def tls_material(tmp_path_factory):
    return generate_tls_material(tmp_path_factory.mktemp("web_muse_tls"))


class NetBundle:
    def __init__(self, origin: TLSOriginServer, proxy: CONNECTProxy, ca_crt: Path):
        self.origin = origin
        self.proxy = proxy
        self.ca_crt = ca_crt

    def set_route(self, host: str, path: str, status: int = 200,
                  body: str = "", headers: dict | None = None, delay: float = 0):
        self.origin.set_route(host, path, {
            "status": status, "body": body,
            "headers": dict(headers or {"Content-Type": "text/plain; charset=utf-8"}),
            "delay": delay,
        })


def default_routes():
    lite_body = (DISCOVERY_FIXTURES / "ddg-lite-public-doctype.html").read_text(encoding="utf-8")
    challenge_body = (DISCOVERY_FIXTURES / "ddg-html-bot-challenge.html").read_text(encoding="utf-8")
    return {
        ("lite.duckduckgo.com", "/lite/"): {
            "status": 200,
            "headers": {"Content-Type": "text/html; charset=UTF-8"},
            "body": lite_body,
        },
        ("html.duckduckgo.com", "/html/"): {
            "status": 202,
            "headers": {"Content-Type": "text/html; charset=utf-8"},
            "body": challenge_body,
        },
        ("approved.example.test", "/doc.md"): {
            "status": 200,
            "headers": {"Content-Type": "text/markdown; charset=utf-8"},
            "body": (
                "# Approved Fixture\n"
                "Statement: CKRS is a Composable Knowledge & Research Stack.\n"
                "Statement: bridge retrieval uses coverage label BRIDGE_RETRIEVAL_NOT_CKRS_U1.\n"
                "Repository count: 10 directly related repositories.\n"
            ),
        },
        ("second.example.test", "/note.md"): {
            "status": 200,
            "headers": {"Content-Type": "text/markdown; charset=utf-8"},
            "body": (
                "# Second Independent Fixture\n"
                "Independent statement: CKRS is a Composable Knowledge & Research Stack.\n"
            ),
        },
        ("blocked.example.test", "/secret.md"): {
            "status": 200,
            "headers": {"Content-Type": "text/markdown; charset=utf-8"},
            "body": "# Previously Blocked\nA redirect target that needs explicit approval.\n",
        },
        ("redirect.example.test", "/start"): {
            "status": 302,
            "headers": {"Location": "https://blocked.example.test/secret.md"},
            "body": "",
        },
        ("partial.example.test", "/big"): {
            "status": 200,
            "headers": {"Content-Type": "text/markdown; charset=utf-8"},
            "body": "# Big\n" + ("A" * 5000) + "\n",
        },
        ("error.example.test", "/fail"): {
            "status": 500,
            "headers": {"Content-Type": "text/plain"},
            "body": "server error\n",
        },
        ("slow.example.test", "/slow"): {
            "status": 200,
            "headers": {"Content-Type": "text/plain; charset=utf-8"},
            "body": "# Slow\nslow fixture content\n",
        },
    }


@pytest.fixture
def net(tls_material, monkeypatch):
    origin = TLSOriginServer(tls_material, default_routes())
    proxy = CONNECTProxy(origin.port)
    monkeypatch.setenv("SSL_CERT_FILE", str(tls_material["ca_crt"]))
    monkeypatch.setenv("HTTPS_PROXY", proxy.url)
    monkeypatch.setenv("https_proxy", proxy.url)
    monkeypatch.setenv("HTTP_PROXY", proxy.url)
    monkeypatch.setenv("http_proxy", proxy.url)
    bundle = NetBundle(origin, proxy, tls_material["ca_crt"])
    try:
        yield bundle
    finally:
        proxy.close()
        origin.close()


def make_policy(path: Path, *, allowed_roots=None, timeout_seconds=0.5,
                max_response_bytes=2048, max_redirects=3) -> Path:
    import json
    path.parent.mkdir(parents=True, exist_ok=True)
    policy = {
        "schema_version": 1,
        "allowed_roots": list(allowed_roots or ["base.example.test"]),
        "method": "GET",
        "credentials_allowed": False,
        "write_allowed": False,
        "timeout_seconds": timeout_seconds,
        "max_response_bytes": max_response_bytes,
        "max_redirects": max_redirects,
        "allow_http": False,
        "allow_private_ips": False,
        "transport": "http-connect-proxy-tls-verified-web-muse",
    }
    path.write_text(json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
