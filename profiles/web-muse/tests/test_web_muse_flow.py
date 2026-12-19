from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

import pytest

from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import WebMuseError


def make_service(tmp_path, net, **policy_opts):
    policy = make_policy(tmp_path / "policy.json", **policy_opts)
    return WebMuseService(tmp_path / "data", policy_path=policy)


def task_dir(service: WebMuseService, task_id: str) -> Path:
    return service.tasks_dir / task_id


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


def standard_flow_to_fetch(tmp_path, net):
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task(
        "What is CKRS and how is bridge retrieval labeled?",
        "flow-scope", ["approved.example.test", "second.example.test"],
        search_query="CKRS Composable Knowledge", retries=1,
    )
    assert st["brief"]["status"] == "READY_FOR_RESEARCH"
    assert st["current_state"] == "discovery"
    st = service.discover(st["task_id"])
    assert st["current_state"] == "approval"
    assert st["discovery"]["candidate_count"] == 3
    assert st["discovery"]["coverage_label"] == "BRIDGE_DISCOVERY_NOT_CKRS_U1"
    tid = st["task_id"]
    st = service.approve(tid, candidate_ids=["cand-001", "cand-002"], actor="user")
    assert set(st["approvals"]["approved_hosts"]) == {"approved.example.test", "second.example.test"}
    records = st["approvals"]["records"]
    assert any(r.get("basis") == "USER_EXPLICIT_APPROVAL_WITHIN_TASK_SCOPE" for r in records)
    assert len(st["approvals"]["candidate_approvals"]) == 2
    st = service.fetch(tid)
    assert st["current_state"] == "grading"
    assert len(st["fetches"]) == 2
    assert all(f["status"] == "HIT" for f in st["fetches"])
    assert all(f["receipt_validated"] is True for f in st["fetches"])
    assert all(f["coverage_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1" for f in st["fetches"])
    return service, tid, st


def test_full_flow_grading_delivery_and_receipt_provenance(tmp_path, net):
    service, tid, st = standard_flow_to_fetch(tmp_path, net)
    tdir = task_dir(service, tid)
    synth = {
        "conclusion_md": "CKRS 由兩個獨立來源描述為 Composable Knowledge & Research Stack；其餘量化主張證據不足，保持不驗證。",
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
                "contrary": [],
                "contrary_disposition": "UNRESOLVED",
            },
            {
                "claim_id": "C2",
                "text": "Repository count: 10 directly related repositories.",
                "material": True,
                "challenge_query": "REPO-COUNT-CONFLICT",
                "support": [
                    find_citation(tdir, "fetch-001", "10 directly related repositories"),
                ],
                "quantitative": True,
            },
            {
                "claim_id": "C3",
                "text": "The comparison proves all 19 repositories are accessible.",
                "material": True,
                "challenge_query": "ACCESS-19-CONFLICT",
                "support": [],
                "quantitative": True,
            },
        ],
        "unresolved_gaps": ["Muse 未能驗證的組織存取範圍"],
    }
    st = service.synthesize(tid, synth)
    assert st["completed"] is True
    assert st["current_state"] == "delivery"
    grading = st["grading"]
    assert grading["research_status"] == "LIMITED"
    claims = {c["claim_id"]: c for c in grading["claims"]}
    assert claims["C1"]["status"] == "VERIFIED"
    assert claims["C1"]["independent_support_count"] == 2
    assert claims["C2"]["status"] == "INSUFFICIENT"
    assert claims["C3"]["status"] == "UNVERIFIED"
    assert all(c["status"] != "VERIFIED" for c in grading["claims"] if c["claim_id"] != "C1")

    result = json.loads((tdir / "grading" / "evidence-result.json").read_text(encoding="utf-8"))
    snaps = {s["source_id"]: s for s in result["snapshot_ledger"]["snapshots"]}
    assert snaps and all(s["provenance_complete"] is True for s in snaps.values())
    assert all(s["provenance_basis"] == "REAL_FILE_SHA256_AND_LINE" for s in snaps.values())
    assert result["tri_source_coverage_receipt"]["families"]["web"]["outcome"] == "HIT"
    assert result["tri_source_coverage_receipt"]["families"]["knowledge"]["outcome"] == "NOT_CONFIGURED"
    assert result["tri_source_coverage_receipt"]["families"]["memory"]["outcome"] == "NOT_CONFIGURED"
    assert result["research_status"] != "COMPLETE"
    assert any(c.get("retrieval_label") == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
               for c in result["tri_source_coverage_receipt"]["channels"])

    deliv = tdir / "deliverables"
    for name in ("conclusion.md", "claim-grades-table.md", "claim-grades.json",
                 "coverage-ledger.json", "unresolved-gaps.md",
                 "delivery-manifest.json", "ckrs-web-muse-bundle.zip"):
        assert (deliv / name).is_file(), name
    conclusion = (deliv / "conclusion.md").read_text(encoding="utf-8")
    assert "**LIMITED**" in conclusion
    assert "BRIDGE_RETRIEVAL_NOT_CKRS_U1" in conclusion
    assert "OWNER_AUTHORIZED_PROFILE_RELEASE" in conclusion
    assert "ADDITIVE_PROFILE_NOT_PRIMARY" in conclusion
    assert "PRIMARY_RELEASED" in conclusion
    assert "file:snapshots/fetch-001/" in conclusion
    table = (deliv / "claim-grades-table.md").read_text(encoding="utf-8")
    assert "C1" in table and "C2" in table and "C3" in table
    assert "INSUFFICIENT" in table and "UNVERIFIED" in table
    first_snap = next((tdir / "snapshots" / "fetch-001").glob("*.md"))
    snap_sha = hashlib.sha256(first_snap.read_bytes()).hexdigest()
    assert snap_sha in table
    receipt = json.loads(next((tdir / "snapshots" / "fetch-001").glob("*.receipt.json")).read_text(encoding="utf-8"))
    assert receipt["snapshot_sha256"] == snap_sha
    first_receipt_sha = hashlib.sha256(
        next((tdir / "snapshots" / "fetch-001").glob("*.receipt.json")).read_bytes()
    ).hexdigest()
    assert first_receipt_sha in table
    gaps = (deliv / "unresolved-gaps.md").read_text(encoding="utf-8")
    assert "C2" in gaps and "C3" in gaps
    assert "knowledge" in gaps and "NOT_CONFIGURED" in gaps
    ledger = json.loads((deliv / "coverage-ledger.json").read_text(encoding="utf-8"))
    assert ledger["kind"] == "WebMuseCoverageLedger"
    assert ledger["status"]["research_status"] == "LIMITED"
    assert ledger["status"]["formal_release"] == "OWNER_AUTHORIZED_PROFILE_RELEASE"
    assert ledger["status"]["profile_placement"] == "ADDITIVE_PROFILE_NOT_PRIMARY"
    assert ledger["status"]["base_core"]["primary_status"] == "PRIMARY_RELEASED"
    assert ledger["status"]["retrieval_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
    assert ledger["decision_digest"] == grading["decision_digest"]
    assert ledger["claim_grades"][0]["support_refs"][0]["source_digest"] == hashlib.sha256(
        Path(tdir / ledger["claim_grades"][0]["support_refs"][0]["locator"][5:].rsplit(":", 1)[0]).read_bytes()
    ).hexdigest()
    manifest = json.loads((deliv / "delivery-manifest.json").read_text(encoding="utf-8"))
    assert manifest["formal_release"] == "OWNER_AUTHORIZED_PROFILE_RELEASE"
    assert manifest["profile_placement"] == "ADDITIVE_PROFILE_NOT_PRIMARY"
    assert manifest["base_core"]["primary_status"] == "PRIMARY_RELEASED"
    assert manifest["research_status"] == "LIMITED"
    assert len(manifest["files"]) == 5
    with zipfile.ZipFile(deliv / "ckrs-web-muse-bundle.zip") as zf:
        names = set(zf.namelist())
        assert {"conclusion.md", "claim-grades-table.md", "coverage-ledger.json",
                "unresolved-gaps.md", "delivery-manifest.json"} <= names
    # Download boundary: only known deliverables, and bytes match files.
    data, fname, ctype = service.get_download(tid, "conclusion.md")
    assert fname == "conclusion.md" and data == (deliv / "conclusion.md").read_bytes()
    assert "markdown" in ctype
    with pytest.raises(WebMuseError):
        service.get_download(tid, "../task.json")


def test_real_provenance_rejects_forged_locator_and_tampered_snapshot(tmp_path, net):
    service, tid, st = standard_flow_to_fetch(tmp_path, net)
    tdir = task_dir(service, tid)
    good = find_citation(tdir, "fetch-001", "Composable Knowledge & Research Stack")
    bad = dict(good)
    bad["excerpt"] = "THIS EXCERPT IS NOT ON THE LINE"
    synth_bad = {
        "conclusion_md": "x", "claims": [{
            "claim_id": "C1", "text": "x", "support": [bad],
        }], "unresolved_gaps": [],
    }
    with pytest.raises(WebMuseError) as ei:
        service.synthesize(tid, synth_bad)
    assert ei.value.code == "SYNTHESIS_LOCATOR_EXCERPT_MISMATCH"
    assert not (tdir / "grading" / "evidence-result.json").exists()

    snap = next((tdir / "snapshots" / "fetch-001").glob("*.md"))
    snap.write_bytes(snap.read_bytes() + b"\nTAMPERED\n")
    synth = {
        "conclusion_md": "x", "claims": [{
            "claim_id": "C1", "text": "x", "support": [good],
        }], "unresolved_gaps": [],
    }
    with pytest.raises(WebMuseError) as ei2:
        service.synthesize(tid, synth)
    assert ei2.value.code == "SNAPSHOT_DIGEST_MISMATCH"
    assert not (tdir / "grading" / "evidence-result.json").exists()


def test_approval_model_out_of_scope_stops_and_records(tmp_path, net):
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task("approval model", "scope-1", ["approved.example.test"])
    tid = st["task_id"]
    st = service.discover(tid)
    assert st["current_state"] == "approval"
    # blocked.example.test is a discovery candidate outside the initial task scope.
    st = service.approve(tid, candidate_ids=["cand-003"], actor="agent")
    assert st["approvals"]["approved_hosts"] == []
    assert len(st["approvals"]["pending_hosts"]) == 1
    p = st["approvals"]["pending_hosts"][0]
    assert p["host"] == "blocked.example.test" and p["status"] == "PENDING"
    assert any(r.get("basis") == "AGENT_CANNOT_APPROVE_OUTSIDE_USER_TASK_SCOPE"
               for r in st["approvals"]["records"])
    with pytest.raises(WebMuseError) as ei:
        service.fetch(tid)
    assert ei.value.code == "TASK_BUSY" or ei.value.code == "PENDING_APPROVALS"
    # User without explicit confirmation still cannot approve out-of-scope host.
    st = service.approve(tid, hosts=["blocked.example.test"], actor="user", user_confirmed=False)
    assert st["approvals"]["approved_hosts"] == []
    assert st["approvals"]["pending_hosts"][0]["status"] == "PENDING"
    # Explicit user confirmation is recorded and leaves an approval trail.
    st = service.approve(tid, hosts=["blocked.example.test"], actor="user", user_confirmed=True)
    assert st["approvals"]["approved_hosts"] == ["blocked.example.test"]
    assert st["approvals"]["pending_hosts"] == []
    assert any(r.get("basis") == "USER_EXPLICIT_OVERRIDE_OUTSIDE_INITIAL_SCOPE"
               for r in st["approvals"]["records"])
    cand3 = next(c for c in st["discovery"]["candidates"] if c["candidate_id"] == "cand-003")
    assert cand3["approval_status"] == "approved"
    # Fetch receipt records extra_hosts_approved for the user-approved host.
    st = service.fetch(tid)
    rec = st["fetches"][0]
    assert rec["approved_hosts"] == ["blocked.example.test"]
    assert rec["status"] == "HIT" and rec["receipt_validated"] is True


def test_redirect_host_requires_user_approval_then_resumes(tmp_path, net):
    net.set_route(
        "lite.duckduckgo.com", "/lite/",
        headers={"Content-Type": "text/html; charset=utf-8"},
        body=(
            "<html><body>"
            '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fredirect.example.test%2Fstart&amp;rut=x">R</a>'
            "</body></html>"
        ),
    )
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task("redirect test", "scope-redir", ["redirect.example.test"])
    tid = st["task_id"]
    st = service.discover(tid)
    assert st["discovery"]["candidates"][0]["host"] == "redirect.example.test"
    st = service.approve(tid, candidate_ids=["cand-001"], actor="agent")
    assert st["approvals"]["approved_hosts"] == ["redirect.example.test"]
    assert any(r.get("basis") == "WITHIN_USER_TASK_SCOPE_AUTO_APPROVED"
               for r in st["approvals"]["records"])
    st = service.fetch(tid)
    assert st["current_state"] == "approval"
    assert len(st["approvals"]["pending_hosts"]) == 1
    assert st["approvals"]["pending_hosts"][0]["host"] == "blocked.example.test"
    assert st["fetches"][0]["status"] == "APPROVAL_REQUIRED"
    # Verify no fetch to the blocked host happened before explicit approval.
    assert not any(r["host"] == "blocked.example.test" for r in net.origin.requests)
    st = service.approve(tid, hosts=["blocked.example.test"], actor="user", user_confirmed=True)
    assert st["approvals"]["pending_hosts"] == []
    assert "blocked.example.test" in st["approvals"]["approved_hosts"]
    st = service.fetch(tid)
    assert st["current_state"] == "grading"
    final = [f for f in st["fetches"] if f["status"] == "HIT"]
    assert len(final) == 1 and final[0]["redirects"] == 1
    snap = next((task_dir(service, tid) / final[0]["snapshot_rel"]).parent.glob("*.md"))
    assert "Previously Blocked" in snap.read_text(encoding="utf-8")


def test_honest_blocked_and_never_complete_on_failed_coverage(tmp_path, net):
    net.set_route(
        "lite.duckduckgo.com", "/lite/",
        headers={"Content-Type": "text/html; charset=utf-8"},
        body=(
            "<html><body>"
            '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Ferror.example.test%2Ffail&amp;rut=x">E</a>'
            "</body></html>"
        ),
    )
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task("blocked coverage", "scope-blocked", ["error.example.test"])
    tid = st["task_id"]
    service.discover(tid)
    service.approve(tid, candidate_ids=["cand-001"], actor="agent")
    st = service.fetch(tid)
    assert st["current_state"] == "grading"
    assert st["fetches"][0]["status"] == "HTTP_500"
    st = service.synthesize(tid, {"conclusion_md": "未能取得任何證據，維持 BLOCKED。", "claims": [], "unresolved_gaps": []})
    assert st["grading"]["research_status"] == "BLOCKED"
    assert st["grading"]["research_status"] != "COMPLETE"
    assert st["completed"] is True
    conclusion = (task_dir(service, tid) / "deliverables" / "conclusion.md").read_text(encoding="utf-8")
    assert "**BLOCKED**" in conclusion
    assert "COMPLETE" not in conclusion
    ledger = json.loads((task_dir(service, tid) / "deliverables" / "coverage-ledger.json").read_text(encoding="utf-8"))
    assert ledger["status"]["research_status"] == "BLOCKED"
    assert ledger["coverage_families"]["web"]["outcome"] == "ERROR"
    gaps = (task_dir(service, tid) / "deliverables" / "unresolved-gaps.md").read_text(encoding="utf-8")
    assert "fetch HTTP_500" in gaps and "web" in gaps


def test_reject_pending_marks_fetch_terminal_and_avoids_loop(tmp_path, net):
    net.set_route(
        "lite.duckduckgo.com", "/lite/",
        headers={"Content-Type": "text/html; charset=utf-8"},
        body=(
            "<html><body>"
            '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fredirect.example.test%2Fstart&amp;rut=x">R</a>'
            "</body></html>"
        ),
    )
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task("reject redirect", "scope-reject", ["redirect.example.test"])
    tid = st["task_id"]
    service.discover(tid)
    service.approve(tid, candidate_ids=["cand-001"], actor="agent")
    st = service.fetch(tid)
    pid = st["approvals"]["pending_hosts"][0]["pending_id"]
    st = service.reject_pending(tid, pid)
    assert st["approvals"]["pending_hosts"] == []
    assert st["current_state"] == "grading"
    assert any(r["status"] == "SKIPPED" for r in st["fetches"])
    # No repeated pending loop: synthesize can proceed and returns BLOCKED.
    st = service.synthesize(tid, {"conclusion_md": "redirect rejected; blocked.", "claims": [], "unresolved_gaps": []})
    assert st["grading"]["research_status"] == "BLOCKED"


def test_timeout_retry_receipts_in_service_flow(tmp_path, net):
    net.proxy.delay_first_by_host["lite.duckduckgo.com"] = [0.6]
    net.proxy.delay_first_by_host["approved.example.test"] = [0.6]
    service = make_service(tmp_path, net, allowed_roots=["base.example.test"],
                           timeout_seconds=0.2, max_response_bytes=4096)
    st = service.create_task("slow discovery", "scope-slow", ["approved.example.test"],
                             search_query="CKRS slow", retries=1)
    tid = st["task_id"]
    st = service.discover(tid)
    disc = json.loads((task_dir(service, tid) / "discovery.json").read_text(encoding="utf-8"))
    assert disc["attempts"] == 2 and disc["retry_count"] == 1
    assert st["current_state"] == "approval"
    st = service.approve(tid, candidate_ids=["cand-001"], actor="agent")
    st = service.fetch(tid)
    rec = st["fetches"][0]
    assert rec["status"] == "HIT"
    assert rec["attempts"] == 2 and rec["retry_count"] == 1
