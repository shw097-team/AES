from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from conftest import make_policy
from web_muse.server import create_server
from web_muse.service import WebMuseService

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
PROFILE_DIR = Path(__file__).resolve().parents[1]
DISCOVERY_FIXTURES = PROFILE_DIR / "fixtures" / "discovery-2026-12-16"


def request(base: str, path: str, method: str = "GET", body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        base + path, data=data, method=method,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    try:
        with _OPENER.open(req, timeout=15) as r:
            raw = r.read()
            return r.status, raw, dict(r.headers.items())
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers.items())


def wait_task(base: str, task_id: str, predicate, timeout: float = 15.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        status, raw, _ = request(base, f"/api/tasks/{task_id}")
        assert status == 200
        last = json.loads(raw)
        if predicate(last):
            return last
        time.sleep(0.1)
    raise AssertionError(f"timeout waiting for task state: {last and last.get('current_state')}")


def test_http_ui_and_full_background_flow(tmp_path, net):
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    service = WebMuseService(tmp_path / "data", policy_path=policy)
    srv = create_server(service, "127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        status, raw, headers = request(base, "/")
        assert status == 200
        html = raw.decode("utf-8")
        for state in ("brief", "discovery", "approval", "fetch", "grading", "delivery"):
            assert f'data-stage="{state}"' in html
        assert "BRIDGE_RETRIEVAL_NOT_CKRS_U1" in html
        assert "OWNER_AUTHORIZED" in html
        assert "CKRS v0.5.0 primary released" in html
        status, raw, headers = request(base, "/static/app.js")
        assert status == 200 and "state-machine" in raw.decode("utf-8")
        status, raw, _ = request(base, "/api/profile")
        assert status == 200
        prof = json.loads(raw)
        assert prof["runtime"]["profile_id"] == "web-muse"
        assert prof["profile"]["status"] == "OWNER_AUTHORIZED_AVAILABLE_PROFILE"
        assert prof["profile"]["profile_placement"] == "ADDITIVE_PROFILE_NOT_PRIMARY"
        assert prof["profile"]["base_core_primary_status"] == "PRIMARY_RELEASED"
        assert prof["runtime"]["formal_release"] == "OWNER_AUTHORIZED_PROFILE_RELEASE"
        assert prof["runtime"]["profile_placement"] == "ADDITIVE_PROFILE_NOT_PRIMARY"
        assert prof["runtime"]["base_core_version"] == "0.5.0"
        assert prof["runtime"]["base_core_primary_status"] == "PRIMARY_RELEASED"
        assert len(prof["states"]) == 6

        status, raw, _ = request(base, "/api/tasks", "POST", {
            "question": "HTTP UI flow: CKRS stack and bridge label",
            "scope_id": "http-ui", "authorized_hosts": ["approved.example.test", "second.example.test"],
            "retries": 1,
        })
        assert status == 201
        st = json.loads(raw)
        tid = st["task_id"]
        assert st["brief"]["status"] == "READY_FOR_RESEARCH"
        status, raw, _ = request(base, f"/api/tasks/{tid}/discover", "POST", {})
        assert status == 202
        st = wait_task(base, tid, lambda s: not s.get("active_job") and s["discovery"]["ok"])
        assert st["current_state"] == "approval"
        status, raw, _ = request(base, f"/api/tasks/{tid}/approve", "POST", {
            "candidate_ids": ["cand-001", "cand-002"], "actor": "user",
        })
        assert status == 200
        st = json.loads(raw)
        assert len(st["approvals"]["approved_urls"]) == 2
        status, raw, _ = request(base, f"/api/tasks/{tid}/fetch", "POST", {})
        assert status == 202
        st = wait_task(base, tid, lambda s: not s.get("active_job") and s["current_state"] == "grading")
        assert all(f["status"] == "HIT" for f in st["fetches"])
        tdir = tmp_path / "data" / "tasks" / tid

        def cite(fetch_id, text):
            snap = next((tdir / "snapshots" / fetch_id).glob("*.md"))
            lines = snap.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines, start=1):
                if text in line:
                    return {"fetch_id": fetch_id, "line": i, "excerpt": text}
            raise AssertionError(text)

        synth = {
            "conclusion_md": "CKRS 定位由兩個獨立來源支持。",
            "claims": [{
                "claim_id": "C1", "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
                "material": True, "challenge_query": "NO-COUNTER-TOKEN",
                "support": [
                    cite("fetch-001", "Composable Knowledge & Research Stack"),
                    cite("fetch-002", "Composable Knowledge & Research Stack"),
                ],
            }],
            "unresolved_gaps": [],
        }
        status, raw, _ = request(base, f"/api/tasks/{tid}/synthesize", "POST", synth)
        assert status == 202
        st = wait_task(base, tid, lambda s: s.get("completed") is True, timeout=20)
        assert st["current_state"] == "delivery"
        assert st["grading"]["research_status"] == "LIMITED"
        assert st["grading"]["claims"][0]["status"] == "VERIFIED"
        assert len(st["downloads"]) == 7

        status, raw, headers = request(base, f"/api/tasks/{tid}/download/conclusion.md")
        assert status == 200
        assert "attachment" in headers.get("Content-Disposition", "")
        assert b"LIMITED" in raw and b"BRIDGE_RETRIEVAL_NOT_CKRS_U1" in raw
        status, raw, _ = request(base, f"/api/tasks/{tid}/download/coverage-ledger.json")
        assert status == 200
        ledger = json.loads(raw)
        assert ledger["kind"] == "WebMuseCoverageLedger"
        status, raw, _ = request(base, f"/api/tasks/{tid}/download/ckrs-web-muse-bundle.zip")
        assert status == 200 and raw[:2] == b"PK"
        status, raw, _ = request(base, f"/api/tasks/{tid}/download/not-allowed.txt")
        assert status == 404
        status, raw, _ = request(base, "/api/tasks")
        assert status == 200 and json.loads(raw)["tasks"][0]["task_id"] == tid
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def test_http_seed_path_after_empty_discovery(tmp_path, net):
    challenge = (DISCOVERY_FIXTURES / "ddg-html-bot-challenge.html").read_text(encoding="utf-8")
    net.set_route("lite.duckduckgo.com", "/lite/", status=200,
                  headers={"Content-Type": "text/html; charset=utf-8"}, body=challenge)
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    service = WebMuseService(tmp_path / "data", policy_path=policy)
    srv = create_server(service, "127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        status, raw, _ = request(base, "/api/tasks", "POST", {
            "question": "HTTP seed path: CKRS stack and bridge label",
            "scope_id": "http-seed",
            "authorized_hosts": ["approved.example.test", "second.example.test"],
            "retries": 0,
        })
        assert status == 201
        tid = json.loads(raw)["task_id"]
        status, _, _ = request(base, f"/api/tasks/{tid}/discover", "POST", {})
        assert status == 202
        st = wait_task(
            base, tid,
            lambda s: not s.get("active_job")
            and (s.get("discovery") or {}).get("status") == "DISCOVERY_EMPTY",
        )
        assert st["current_state"] == "discovery"
        assert st["discovery"]["effective_state"] == "EMPTY"
        assert st["last_error"]["code"] == "DISCOVERY_EMPTY"

        status, raw, _ = request(base, f"/api/tasks/{tid}/approve", "POST", {
            "urls": [
                "https://approved.example.test/doc.md",
                "https://second.example.test/note.md",
            ],
            "actor": "user",
        })
        assert status == 200
        st = json.loads(raw)
        assert len(st["approvals"]["operator_seeded_urls"]) == 2
        assert st["current_state"] == "fetch"

        status, _, _ = request(base, f"/api/tasks/{tid}/fetch", "POST", {})
        assert status == 202
        st = wait_task(base, tid,
                       lambda s: not s.get("active_job") and s["current_state"] == "grading")
        assert all(f["operator_seeded"] is True for f in st["fetches"])
        assert all(f["status"] == "HIT" for f in st["fetches"])

        tdir = tmp_path / "data" / "tasks" / tid

        def cite(fetch_id: str) -> dict:
            snap = next((tdir / "snapshots" / fetch_id).glob("*.md"))
            lines = snap.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines, start=1):
                if "Composable Knowledge & Research Stack" in line:
                    return {"fetch_id": fetch_id, "line": i,
                            "excerpt": "Composable Knowledge & Research Stack"}
            raise AssertionError("excerpt missing")

        synth = {
            "conclusion_md": "兩個 operator seed 來源支持 CKRS 定位；其餘未驗證。",
            "claims": [{
                "claim_id": "C1",
                "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
                "material": True,
                "challenge_query": "NO-COUNTER-TOKEN",
                "support": [cite("fetch-001"), cite("fetch-002")],
            }],
            "unresolved_gaps": ["discovery 為 EMPTY，來源由操作者種子提供"],
        }
        status, _, _ = request(base, f"/api/tasks/{tid}/synthesize", "POST", synth)
        assert status == 202
        st = wait_task(base, tid, lambda s: s.get("completed") is True, timeout=20)
        assert st["grading"]["research_status"] == "LIMITED"
        assert st["grading"]["claims"][0]["status"] == "VERIFIED"
        status, raw, _ = request(
            base, f"/api/tasks/{tid}/download/coverage-ledger.json")
        assert status == 200
        ledger = json.loads(raw)
        assert ledger["discovery"]["effective_state"] == "SEEDED"
        assert ledger["discovery"]["discovery_hit"] is False
        assert ledger["discovery"]["operator_seeded"] is True
        assert len(st["downloads"]) == 7
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)
