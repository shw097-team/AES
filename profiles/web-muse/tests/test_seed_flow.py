"""R2/R4: operator-seeded path when keyless discovery is empty or fails."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import WebMuseError


PROFILE_DIR = Path(__file__).resolve().parents[1]
DISCOVERY_FIXTURES = PROFILE_DIR / "fixtures" / "discovery-2026-12-16"


def find_citation(action_dir: Path, fetch_id: str, substring: str) -> dict:
    snaps = sorted((action_dir / "snapshots" / fetch_id).glob("*.md"))
    assert len(snaps) == 1, snaps
    lines = snaps[0].read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(lines, start=1):
        if substring in line:
            return {
                "fetch_id": fetch_id, "line": idx, "excerpt": substring,
                "authority": "official", "freshness": "current",
            }
    raise AssertionError(f"substring not found in {snaps[0]}: {substring!r}")


def test_discovery_empty_then_operator_seed_completes_flow(tmp_path, net):
    challenge = (DISCOVERY_FIXTURES / "ddg-html-bot-challenge.html").read_text(encoding="utf-8")
    net.set_route("lite.duckduckgo.com", "/lite/", status=200,
                  headers={"Content-Type": "text/html; charset=utf-8"}, body=challenge)
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    service = WebMuseService(tmp_path / "data", policy_path=policy)
    st = service.create_task(
        "What is CKRS and how is bridge retrieval labeled?",
        "seed-scope", ["approved.example.test", "second.example.test"],
        search_query="CKRS Composable Knowledge", retries=0,
    )
    tid = st["task_id"]
    tdir = service.tasks_dir / tid

    with pytest.raises(WebMuseError) as ei:
        service.discover(tid)
    assert ei.value.code == "DISCOVERY_EMPTY"
    st = service.get_task(tid)
    assert st["current_state"] == "discovery"
    assert st["discovery"]["status"] == "DISCOVERY_EMPTY"
    assert st["discovery"]["effective_state"] == "EMPTY"
    assert st["discovery"]["response_bytes"] > 0
    assert len(st["discovery"]["response_sha256"]) == 64

    # Out-of-scope seed never auto-approves: it becomes an explicit pending host.
    st = service.approve(tid, urls=["https://blocked.example.test/secret.md"],
                         actor="user")
    assert st["approvals"]["approved_hosts"] == []
    assert len(st["approvals"]["pending_hosts"]) == 1
    pending = st["approvals"]["pending_hosts"][0]
    assert pending["host"] == "blocked.example.test"
    assert pending["kind"] == "OPERATOR_SEED_APPROVAL"
    assert pending["source"] == "operator_seeded"
    st = service.reject_pending(tid, pending["pending_id"])
    assert st["approvals"]["pending_hosts"] == []

    # U1: subdomain of an authorized root inherits scope, basis recorded.
    st = service.approve(tid, urls=["https://sub.approved.example.test/doc.md"],
                         actor="user")
    assert st["approvals"]["approved_hosts"] == ["sub.approved.example.test"]
    sub = st["approvals"]["candidate_approvals"][0]
    assert sub["host_basis"] == "SUBDOMAIN_INHERITED"
    assert sub["authorized_root"] == "approved.example.test"

    # In-scope seeds approve directly and are marked operator_seeded.
    st = service.approve(tid, urls=[
        "https://approved.example.test/doc.md",
        "https://second.example.test/note.md",
    ], actor="user")
    assert st["approvals"]["approved_urls"] == [
        "https://approved.example.test/doc.md",
        "https://second.example.test/note.md",
        "https://sub.approved.example.test/doc.md",
    ]
    assert st["approvals"]["operator_seeded_urls"] == st["approvals"]["approved_urls"]
    assert st["approvals"]["discovery_status"] == "DISCOVERY_EMPTY"
    assert all(c["operator_seeded"] for c in st["approvals"]["candidate_approvals"])
    assert all(c["source"] == "operator_seeded" for c in st["approvals"]["candidate_approvals"])
    discovery_stage = next(s for s in st["stages"] if s["key"] == "discovery")
    assert discovery_stage["status"] == "done"
    assert discovery_stage["detail"]["skipped"] is True
    assert discovery_stage["detail"]["skipped_reason"] == "skipped_operator_seeded"
    assert st["current_state"] == "fetch"

    net.set_route("sub.approved.example.test", "/doc.md", status=200,
                  headers={"Content-Type": "text/markdown; charset=utf-8"},
                  body="# Sub Fixture\nSubdomain inherited scope fixture.\n")
    st = service.fetch(tid)
    assert st["current_state"] == "grading"
    assert len(st["fetches"]) == 3
    assert all(f["status"] == "HIT" for f in st["fetches"])
    assert all(f["operator_seeded"] is True for f in st["fetches"])
    assert all(f["source"] == "operator_seeded" for f in st["fetches"])
    for rec in st["fetches"]:
        receipt = json.loads(
            (tdir / rec["receipt_rel"]).read_text(encoding="utf-8")
        )
        assert receipt["approval_source"] == "operator_seeded"
        assert receipt["coverage_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"

    synth = {
        "conclusion_md": (
            "CKRS 由兩個獨立種子來源描述為 Composable Knowledge & Research Stack；"
            "量化與存取主張證據不足，維持不驗證。本任務 discovery 為 EMPTY，"
            "來源由操作者以授權主機 URL 種子提供。"
        ),
        "claims": [
            {
                "claim_id": "C1",
                "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
                "material": True,
                "challenge_query": "NO-COUNTEREVIDENCE-TOKEN",
                "support": [
                    find_citation(tdir, "fetch-001", "Composable Knowledge & Research Stack"),
                    find_citation(tdir, "fetch-002", "Composable Knowledge & Research Stack"),
                ],
            },
            {
                "claim_id": "C2",
                "text": "Repository count: 10 directly related repositories.",
                "material": True,
                "quantitative": True,
                "challenge_query": "REPO-COUNT-CONFLICT",
                "support": [
                    find_citation(tdir, "fetch-001", "10 directly related repositories"),
                ],
            },
            {
                "claim_id": "C3",
                "text": "All previously blocked hosts were fetched.",
                "material": True,
                "challenge_query": "BLOCKED-HOST-CONFLICT",
                "support": [],
            },
        ],
        "unresolved_gaps": ["種子來源未經 discovery 索引交叉確認"],
    }
    st = service.synthesize(tid, synth)
    assert st["completed"] is True
    assert st["grading"]["research_status"] == "LIMITED"
    claims = {c["claim_id"]: c for c in st["grading"]["claims"]}
    assert claims["C1"]["status"] == "VERIFIED"
    assert claims["C2"]["status"] == "INSUFFICIENT"
    assert claims["C3"]["status"] == "UNVERIFIED"

    ledger = json.loads(
        (tdir / "deliverables" / "coverage-ledger.json").read_text(encoding="utf-8")
    )
    assert ledger["discovery"]["status"] == "DISCOVERY_EMPTY"
    assert ledger["discovery"]["effective_state"] == "SEEDED"
    assert ledger["discovery"]["discovery_hit"] is False
    assert ledger["discovery"]["operator_seeded"] is True
    assert ledger["discovery"]["operator_seed_urls"] == [
        "https://approved.example.test/doc.md",
        "https://second.example.test/note.md",
        "https://sub.approved.example.test/doc.md",
    ]
    assert ledger["discovery"]["response_sha256"] == st["discovery"]["response_sha256"]
    assert ledger["status"]["discovery_effective_state"] == "SEEDED"
    assert ledger["status"]["retrieval_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
    assert any(
        c.get("retrieval_label") == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
        for c in ledger["coverage_channels"]
    )
    assert all(f["operator_seeded"] is True for f in ledger["fetches"])

    conclusion = (tdir / "deliverables" / "conclusion.md").read_text(encoding="utf-8")
    assert "SEEDED" in conclusion
    assert "operator_seeded `true`" in conclusion
    assert "BRIDGE_RETRIEVAL_NOT_CKRS_U1" in conclusion
    gaps = (tdir / "deliverables" / "unresolved-gaps.md").read_text(encoding="utf-8")
    assert "C2" in gaps and "C3" in gaps


def test_failed_discovery_seed_records_failed_state_then_seeded(tmp_path, net):
    net.set_route("lite.duckduckgo.com", "/lite/", status=500,
                  headers={"Content-Type": "text/plain"}, body="server error\n")
    net.set_route("html.duckduckgo.com", "/html/", status=500,
                  headers={"Content-Type": "text/plain"}, body="server error\n")
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    service = WebMuseService(tmp_path / "data", policy_path=policy)
    st = service.create_task(
        "Failed discovery with operator seed",
        "seed-failed", ["approved.example.test", "second.example.test"],
        search_query="CKRS failed discovery", retries=0,
    )
    tid = st["task_id"]
    tdir = service.tasks_dir / tid
    with pytest.raises(WebMuseError) as ei:
        service.discover(tid)
    assert ei.value.code == "DISCOVERY_FAILED"
    st = service.get_task(tid)
    assert st["discovery"]["status"] == "DISCOVERY_FAILED"
    assert st["discovery"]["effective_state"] == "FAILED"
    assert st["discovery"]["search_attempts"][0]["status"] == "HTTP_500"

    st = service.approve(tid, urls=[
        "https://approved.example.test/doc.md",
        "https://second.example.test/note.md",
    ], actor="user")
    assert st["approvals"]["discovery_status"] == "DISCOVERY_FAILED"
    discovery_stage = next(s for s in st["stages"] if s["key"] == "discovery")
    assert discovery_stage["detail"]["effective_status"] == "SEEDED"
    st = service.fetch(tid)
    assert all(f["status"] == "HIT" for f in st["fetches"])
    assert all(f["discovery_status"] == "DISCOVERY_FAILED" for f in st["fetches"])

    synth = {
        "conclusion_md": "discovery 為 FAILED；兩個 operator seed 來源支持 C1。",
        "claims": [{
            "claim_id": "C1",
            "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
            "material": True,
            "challenge_query": "NO-COUNTER-TOKEN-FAILED",
            "support": [
                find_citation(tdir, "fetch-001", "Composable Knowledge & Research Stack"),
                find_citation(tdir, "fetch-002", "Composable Knowledge & Research Stack"),
            ],
        }],
        "unresolved_gaps": ["discovery 失敗，來源由操作者種子提供"],
    }
    st = service.synthesize(tid, synth)
    assert st["completed"] is True
    assert st["grading"]["research_status"] == "LIMITED"
    assert st["grading"]["claims"][0]["status"] == "VERIFIED"
    ledger = json.loads(
        (tdir / "deliverables" / "coverage-ledger.json").read_text(encoding="utf-8")
    )
    assert ledger["discovery"]["status"] == "DISCOVERY_FAILED"
    assert ledger["discovery"]["effective_state"] == "SEEDED"
    assert ledger["discovery"]["discovery_hit"] is False
    assert ledger["discovery"]["operator_seeded"] is True
    assert ledger["status"]["discovery_effective_state"] == "SEEDED"
    conclusion = (tdir / "deliverables" / "conclusion.md").read_text(encoding="utf-8")
    assert "SEEDED" in conclusion
