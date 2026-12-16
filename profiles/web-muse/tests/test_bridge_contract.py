from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import make_policy


PROFILE_DIR = Path(__file__).resolve().parents[1]
BRIDGE = PROFILE_DIR / "bridge" / "ckrs_bridge.py"
DISCOVERY_FIXTURES = PROFILE_DIR / "fixtures" / "discovery-2026-12-16"


def run_bridge(args: list[str], env: dict | None = None):
    base_env = dict(env) if env is not None else dict(os.environ)
    base_env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    full_env = base_env
    proc = subprocess.run(
        [sys.executable, "-B", str(BRIDGE), *args],
        env=full_env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=60, check=False,
    )
    try:
        body = json.loads(proc.stdout)
    except Exception:
        body = {"ok": False, "status": "NO_JSON", "stdout": proc.stdout, "stderr": proc.stderr}
    return proc, body


def fetch_args(url, policy, out, allow_hosts=(), retries=0):
    args = ["fetch", "--url", url, "--config", str(policy), "--out", str(out),
            "--retries", str(retries)]
    for h in allow_hosts:
        args.extend(["--allow-host", h])
    return args


def test_policy_validation_rejects_weakened_u1_contract(tmp_path):
    base = {
        "schema_version": 1, "allowed_roots": ["base.example.test"],
        "method": "GET", "credentials_allowed": False, "write_allowed": False,
        "timeout_seconds": 30, "max_response_bytes": 262144,
        "max_redirects": 3, "allow_http": False, "allow_private_ips": False,
    }
    bad_variants = [
        {"method": "POST"},
        {"credentials_allowed": True},
        {"write_allowed": True},
        {"timeout_seconds": 31},
        {"max_response_bytes": 262145},
        {"max_redirects": 6},
        {"allowed_roots": ["*.example.test"]},
        {"allowed_roots": ["127.0.0.1"]},
        {"allow_http": True},
        {"allow_private_ips": True},
        {"allowed_roots": []},
    ]
    out = tmp_path / "out"
    for idx, patch in enumerate(bad_variants):
        cfg = dict(base)
        cfg.update(patch)
        policy = tmp_path / f"bad-{idx}.json"
        policy.write_text(json.dumps(cfg), encoding="utf-8")
        proc, body = run_bridge(fetch_args("https://base.example.test/x", policy, out))
        assert proc.returncode != 0, (idx, patch, body)
        assert body.get("ok") is False
        assert body.get("status") == "REJECTED"
        assert body.get("reason") in (
            "U1_POLICY_INVALID", "POLICY_INVALID",
            "IP_LITERAL_HOST_FORBIDDEN", "LOCAL_HOST_FORBIDDEN", "HOST_INVALID",
        )


def test_unapproved_exact_host_rejected_and_approved_recorded(net, tmp_path):
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"])
    out = tmp_path / "fetch-1"
    url = "https://approved.example.test/doc.md"
    proc, body = run_bridge(fetch_args(url, policy, out))
    assert proc.returncode == 4
    assert body["ok"] is False and body["status"] == "APPROVAL_REQUIRED"
    assert body["approval_required_host"] == "approved.example.test"
    assert not any(r["host"] == "approved.example.test" for r in net.origin.requests)

    # Exact host only: a subdomain is not authorized by the parent approval.
    proc2, body2 = run_bridge(fetch_args(
        "https://sub.approved.example.test/doc.md", policy, tmp_path / "sub",
        allow_hosts=["approved.example.test"],
    ))
    assert proc2.returncode == 4 and body2["status"] == "APPROVAL_REQUIRED"

    # Explicit approval is recorded in extra_hosts_approved; no credentials leak.
    out2 = tmp_path / "fetch-2"
    proc3, body3 = run_bridge(fetch_args(url, policy, out2, allow_hosts=["approved.example.test"]))
    assert proc3.returncode == 0, body3
    assert body3["ok"] is True and body3["status"] == "HIT"
    assert body3["extra_hosts_approved"] == ["approved.example.test"]
    assert body3["base_allowed_roots"] == ["base.example.test"]
    assert body3["coverage_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
    assert body3["extra_hosts_approved"] != body3["base_allowed_roots"]
    snap = out2 / body3["snapshot_file"]
    rcpt = out2 / body3["receipt_file"]
    assert snap.is_file() and rcpt.is_file()
    snap_sha = hashlib.sha256(snap.read_bytes()).hexdigest()
    assert body3["snapshot_sha256"] == snap_sha
    receipt = json.loads(rcpt.read_text(encoding="utf-8"))
    assert receipt["kind"] == "BridgeFetchReceipt"
    assert receipt["snapshot_sha256"] == snap_sha
    assert receipt["credentials_sent_to_origin"] is False
    reqs = [r for r in net.origin.requests if r["host"] == "approved.example.test"]
    assert reqs and all(r["method"] == "GET" for r in reqs)
    assert all("authorization" not in r["headers"] for r in reqs)
    assert all("cookie" not in r["headers"] for r in reqs)
    assert all("proxy-authorization" not in r["headers"] for r in reqs)
    assert "Composable Knowledge & Research Stack" in snap.read_text(encoding="utf-8")

    # Non-https, URL userinfo and IP-literal/local hosts are rejected.
    proc4, body4 = run_bridge(fetch_args(
        "http://approved.example.test/doc.md", policy, tmp_path / "http",
        allow_hosts=["approved.example.test"],
    ))
    assert proc4.returncode == 3 and body4["status"] == "REJECTED"
    proc5, body5 = run_bridge(fetch_args(
        "https://user:pass@approved.example.test/doc.md", policy, tmp_path / "creds",
        allow_hosts=["approved.example.test"],
    ))
    assert proc5.returncode == 3 and body5["reason"] == "URL_CREDENTIALS_FORBIDDEN"
    proc6, body6 = run_bridge(fetch_args(
        "https://127.0.0.1/x", policy, tmp_path / "ip", allow_hosts=["127.0.0.1"],
    ))
    assert proc6.returncode != 0 and body6["status"] == "REJECTED"


def test_redirect_rechecks_allowlist_and_pauses_for_approval(net, tmp_path):
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["redirect.example.test"])
    proc, body = run_bridge(fetch_args(
        "https://redirect.example.test/start", policy, tmp_path / "r1", retries=0,
    ))
    assert proc.returncode == 4
    assert body["status"] == "APPROVAL_REQUIRED"
    assert body["approval_required_host"] == "blocked.example.test"
    assert body["requested_from"] == "https://redirect.example.test/start"
    assert len(body["redirect_chain"]) == 1
    assert body["redirect_chain"][0]["to"] == "https://blocked.example.test/secret.md"
    assert not any(r["host"] == "blocked.example.test" for r in net.origin.requests)

    proc2, body2 = run_bridge(fetch_args(
        "https://redirect.example.test/start", policy, tmp_path / "r2",
        allow_hosts=["blocked.example.test"], retries=0,
    ))
    assert proc2.returncode == 0, body2
    assert body2["status"] == "HIT" and body2["redirects"] == 1
    assert body2["final_url"] == "https://blocked.example.test/secret.md"
    assert body2["extra_hosts_approved"] == ["blocked.example.test"]


def test_timeout_retries_for_discovery_and_fetch(net, tmp_path):
    policy = make_policy(tmp_path / "policy.json", timeout_seconds=0.15, max_response_bytes=2048)
    net.proxy.delay_first_by_host["slow.example.test"] = [0.6]
    net.proxy.delay_first_by_host["lite.duckduckgo.com"] = [0.6]
    proc, body = run_bridge(fetch_args(
        "https://slow.example.test/slow", policy, tmp_path / "slow",
        allow_hosts=["slow.example.test"], retries=1,
    ))
    assert proc.returncode == 0, body
    assert body["status"] == "HIT"
    assert body["attempts"] == 2 and body["retry_count"] == 1
    assert sum(1 for c in net.proxy.connects if c["host"] == "slow.example.test") == 2

    disc_out = tmp_path / "disc"
    proc2, body2 = run_bridge([
        "discover", "--query", "CKRS AIF", "--config", str(policy),
        "--out", str(disc_out), "--retries", "1", "--limit", "10",
    ])
    assert proc2.returncode == 0, body2
    assert body2["ok"] is True and body2["status"] == "HIT"
    assert body2["attempts"] == 2 and body2["retry_count"] == 1
    assert [c["host"] for c in body2["candidates"]] == [
        "approved.example.test", "second.example.test", "blocked.example.test",
    ]
    disc_file = json.loads((disc_out / "discovery.json").read_text(encoding="utf-8"))
    assert disc_file["kind"] == "BridgeDiscoveryReceipt"
    assert disc_file["coverage_label"] == "BRIDGE_DISCOVERY_NOT_CKRS_U1"
    assert disc_file["candidate_count"] == 3


def test_partial_cap_dtd_rejection_and_no_proxy(net, tmp_path):
    policy = make_policy(tmp_path / "policy.json", max_response_bytes=1000)
    proc, body = run_bridge(fetch_args(
        "https://partial.example.test/big", policy, tmp_path / "partial",
        allow_hosts=["partial.example.test"], retries=0,
    ))
    assert proc.returncode == 0, body
    assert body["status"] == "PARTIAL" and body["ok"] is False
    assert body["truncated"] is True and body["bytes"] == 1000
    snap = tmp_path / "partial" / body["snapshot_file"]
    assert snap.is_file()
    assert hashlib.sha256(snap.read_bytes()).hexdigest() == body["snapshot_sha256"]

    net.set_route(
        "approved.example.test", "/doc.md", status=200,
        headers={"Content-Type": "text/plain; charset=utf-8"},
        body='<!DOCTYPE x [<!ENTITY a "boom">]><x>&a;</x>',
    )
    proc2, body2 = run_bridge(fetch_args(
        "https://approved.example.test/doc.md", policy, tmp_path / "dtd",
        allow_hosts=["approved.example.test"], retries=0,
    ))
    assert proc2.returncode != 0 and body2["ok"] is False
    assert body2["reason"] == "XML_DTD_OR_ENTITY_REJECTED"

    env_clean = {**os.environ}
    for key in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        env_clean.pop(key, None)
    proc3, body3 = run_bridge(
        fetch_args("https://approved.example.test/doc.md", policy, tmp_path / "noproxy",
                   allow_hosts=["approved.example.test"]),
        env=env_clean,
    )
    assert proc3.returncode == 2 and body3["status"] == "SKIPPED"
    assert body3["reason"] == "NO_PROXY_CONFIGURED"


def test_proxy_credentials_only_used_for_connect(net, tmp_path, monkeypatch):
    policy = make_policy(tmp_path / "policy.json")
    monkeypatch.setenv("HTTPS_PROXY", f"http://bridgeuser:bridgepass@127.0.0.1:{net.proxy.port}")
    monkeypatch.setenv("https_proxy", f"http://bridgeuser:bridgepass@127.0.0.1:{net.proxy.port}")
    proc, body = run_bridge(fetch_args(
        "https://approved.example.test/doc.md", policy, tmp_path / "authproxy",
        allow_hosts=["approved.example.test"], retries=0,
    ))
    assert proc.returncode == 0, body
    assert body["proxy_credentials_used"] is True
    connect = [c for c in net.proxy.connects if c["host"] == "approved.example.test"][-1]
    assert connect["has_proxy_authorization"] is True
    req = [r for r in net.origin.requests if r["host"] == "approved.example.test"][-1]
    assert "proxy-authorization" not in req["headers"]
    assert "authorization" not in req["headers"]
    serialized = json.dumps(body, ensure_ascii=False)
    assert "bridgeuser" not in serialized and "bridgepass" not in serialized


def test_discovery_empty_is_explicit_and_public_doctype_is_discovery_only(net, tmp_path):
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"])
    challenge = (DISCOVERY_FIXTURES / "ddg-html-bot-challenge.html").read_text(encoding="utf-8")
    net.set_route("lite.duckduckgo.com", "/lite/", status=200,
                  headers={"Content-Type": "text/html; charset=utf-8"}, body=challenge)
    disc_out = tmp_path / "empty-disc"
    proc, body = run_bridge([
        "discover", "--query", "MCP latest specification", "--config", str(policy),
        "--out", str(disc_out), "--retries", "0", "--limit", "10",
    ])
    assert proc.returncode == 3, body
    assert body["ok"] is False
    assert body["status"] == "DISCOVERY_EMPTY"
    assert body["reason"] == "NO_CANDIDATES"
    assert body["search_host"] == "lite.duckduckgo.com"
    assert body["http_status"] == 200
    assert body["response_bytes"] > 0
    assert len(body["response_sha256"]) == 64
    assert [a["status"] for a in body["search_attempts"]] == ["EMPTY", "EMPTY"]
    persisted = json.loads((disc_out / "discovery.json").read_text(encoding="utf-8"))
    assert persisted["status"] == "DISCOVERY_EMPTY"
    assert persisted["response_sha256"] == body["response_sha256"]

    # Restore the real-shape PUBLIC-doctype result page: discovery accepts it.
    lite_body = (DISCOVERY_FIXTURES / "ddg-lite-public-doctype.html").read_text(encoding="utf-8")
    net.set_route("lite.duckduckgo.com", "/lite/", status=200,
                  headers={"Content-Type": "text/html; charset=utf-8"}, body=lite_body)
    proc2, body2 = run_bridge([
        "discover", "--query", "MCP latest specification", "--config", str(policy),
        "--out", str(tmp_path / "doctype-disc"), "--retries", "0", "--limit", "10",
    ])
    assert proc2.returncode == 0, body2
    assert body2["status"] == "HIT"
    assert body2["search_host_used"] == "lite.duckduckgo.com"
    assert [c["host"] for c in body2["candidates"]] == [
        "approved.example.test", "second.example.test", "blocked.example.test",
    ]

    # Evidence fetches stay strict: PUBLIC doctype is rejected for fetch.
    net.set_route(
        "approved.example.test", "/doc.md", status=200,
        headers={"Content-Type": "text/html; charset=utf-8"},
        body=lite_body,
    )
    proc3, body3 = run_bridge(fetch_args(
        "https://approved.example.test/doc.md", policy, tmp_path / "public-fetch",
        allow_hosts=["approved.example.test"], retries=0,
    ))
    assert proc3.returncode == 3, body3
    assert body3["reason"] == "XML_DTD_OR_ENTITY_REJECTED"

    # SYSTEM doctype remains rejected even for discovery.
    net.set_route("lite.duckduckgo.com", "/lite/", status=200,
                  headers={"Content-Type": "text/html; charset=utf-8"},
                  body='<!DOCTYPE html SYSTEM "about:legacy-compat"><html><body>x</body></html>')
    proc4, body4 = run_bridge([
        "discover", "--query", "system doctype", "--config", str(policy),
        "--out", str(tmp_path / "system-disc"), "--retries", "0", "--limit", "10",
    ])
    assert proc4.returncode != 0, body4
    assert body4["search_attempts"][0]["reason"] == "XML_DTD_OR_ENTITY_REJECTED"

    # HTTP failures are FAILED, not silently reported as an empty result set.
    net.set_route("lite.duckduckgo.com", "/lite/", status=500,
                  headers={"Content-Type": "text/plain"}, body="server error\n")
    net.set_route("html.duckduckgo.com", "/html/", status=500,
                  headers={"Content-Type": "text/plain"}, body="server error\n")
    proc5, body5 = run_bridge([
        "discover", "--query", "server errors", "--config", str(policy),
        "--out", str(tmp_path / "failed-disc"), "--retries", "0", "--limit", "10",
    ])
    assert proc5.returncode == 3, body5
    assert body5["status"] == "DISCOVERY_FAILED"
    assert body5["reason"] == "ALL_ENDPOINTS_FAILED"
    assert [a["status"] for a in body5["search_attempts"]] == ["HTTP_500", "HTTP_500"]
