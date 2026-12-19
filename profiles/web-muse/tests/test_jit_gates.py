"""JIT governance gates: fetch gate, claim gate, delivery gate (fail-closed)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import WebMuseError


def make_service(tmp_path, **policy_opts):
    policy = make_policy(tmp_path / "policy.json", **policy_opts)
    return WebMuseService(tmp_path / "data", policy_path=policy)


def citation(tdir: Path, fetch_id: str, substring: str) -> dict:
    snaps = sorted((tdir / "snapshots" / fetch_id).glob("*.md"))
    assert len(snaps) == 1, snaps
    lines = snaps[0].read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(lines, start=1):
        if substring in line:
            return {"fetch_id": fetch_id, "line": idx, "excerpt": substring,
                    "authority": "official", "freshness": "current"}
    raise AssertionError(substring)


def jit_task_with_two_fetches(tmp_path, net):
    service = make_service(tmp_path, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    # Lazy task creation at first fetch: no prior create-task / approval.
    st = service.jit_fetch("https://approved.example.test/doc.md",
                           question="What is CKRS?", scope_id="jit-scope")
    tid = st["task_id"]
    assert st["mode"] == "jit"
    st = service.jit_fetch("https://second.example.test/note.md", task_id=tid)
    return service, tid, st


def test_jit_fetch_gate_lazy_task_and_no_repeat_host_approval(tmp_path, net):
    service, tid, st = jit_task_with_two_fetches(tmp_path, net)
    assert len(st["fetches"]) == 2
    assert all(f["status"] == "HIT" for f in st["fetches"])
    records = st["approvals"]["records"]
    assert {r["host"] for r in records} == {
        "approved.example.test", "second.example.test"}
    assert all(r["basis"] == "JIT_FIRST_FETCH_HOST_APPROVAL" for r in records)
    # Second fetch on an already-approved host: no new approval record.
    st = service.jit_fetch("https://approved.example.test/doc.md", task_id=tid)
    assert len(st["approvals"]["records"]) == 2


def test_jit_mode_mismatch_both_ways(tmp_path, net):
    service = make_service(tmp_path, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.create_task("Q?", "s1", ["approved.example.test"])
    with pytest.raises(WebMuseError) as exc:
        service.jit_fetch("https://approved.example.test/doc.md",
                          task_id=st["task_id"])
    assert exc.value.code == "MODE_MISMATCH"
    st = service.jit_fetch("https://approved.example.test/doc.md",
                           question="Q?", scope_id="s2")
    with pytest.raises(WebMuseError) as exc:
        service.discover(st["task_id"])
    assert exc.value.code == "MODE_MISMATCH"
    with pytest.raises(WebMuseError) as exc:
        service.create_task("Q?", "s3", [], mode="bogus")
    assert exc.value.code == "MODE_INVALID"


def test_claim_gate_marker_lifecycle_and_delivery_fail_closed(tmp_path, net):
    service, tid, _st = jit_task_with_two_fetches(tmp_path, net)
    tdir = service.tasks_dir / tid
    draft = "# 草稿\nCKRS is a Composable Knowledge & Research Stack.\n"
    claims = [
        {"claim_id": "C1", "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
         "material": True, "challenge_query": "NO-COUNTEREVIDENCE-TOKEN",
         "support": [citation(tdir, "fetch-001", "Composable Knowledge & Research Stack"),
                     citation(tdir, "fetch-002", "Composable Knowledge & Research Stack")]},
        {"claim_id": "C2", "text": "Throughput improves 42 percent.",
         "material": True, "quantitative": True, "support": []},
    ]
    gate = service.jit_claims(tid, draft, claims)
    markers = {m["claim_id"]: m for m in gate["markers"]}
    assert markers["C2"]["status"] == "OPEN"
    assert "C1" not in markers
    # Delivery blocked while material marker open and not downgraded.
    with pytest.raises(WebMuseError) as exc:
        service.jit_deliver(tid, draft, claims)
    assert exc.value.code == "JIT_DELIVERY_BLOCKED"
    assert not (tdir / "deliverables" / "delivery-manifest.json").exists()
    # Removing the claim does not delete the marker.
    gate = service.jit_claims(tid, draft, claims[:1])
    markers = {m["claim_id"]: m for m in gate["markers"]}
    assert markers["C2"]["status"] == "OPEN"
    assert markers["C2"].get("claim_removed") is True
    # Downgrade path: marker retained as DOWNGRADED, delivery succeeds.
    st = service.jit_deliver(tid, draft, claims, downgrade_claim_ids=["C2"])
    assert st["completed"] is True
    gate = json.loads((tdir / "jit-claims.json").read_text(encoding="utf-8"))
    markers = {m["claim_id"]: m for m in gate["markers"]}
    assert markers["C2"]["status"] == "DOWNGRADED"
    graded = {c["claim_id"]: c for c in st["grading"]["claims"]}
    assert graded["C1"]["status"] == "VERIFIED"
    assert "C2" not in graded
    for name in ("conclusion.md", "claim-grades-table.md", "claim-grades.json",
                 "coverage-ledger.json", "unresolved-gaps.md",
                 "delivery-manifest.json", "ckrs-web-muse-bundle.zip"):
        assert (tdir / "deliverables" / name).is_file(), name


def test_claim_gate_auto_extract_and_resolve_by_evidence(tmp_path, net):
    service, tid, _st = jit_task_with_two_fetches(tmp_path, net)
    tdir = service.tasks_dir / tid
    draft = ("# 草稿\nRepository count: 10 directly related repositories.\n"
             "這句沒有數字。\n")
    gate = service.jit_claims(tid, draft)  # auto-extract quantitative claims
    assert gate["claims"], "quantitative sentence must be extracted"
    assert any(m["status"] == "OPEN" for m in gate["markers"])
    cid = gate["claims"][0]["claim_id"]
    claims = [{"claim_id": cid,
               "text": "Repository count: 10 directly related repositories.",
               "material": True, "quantitative": True,
               "challenge_query": "REPO-COUNT-CONFLICT",
               "support": [citation(tdir, "fetch-001",
                                    "10 directly related repositories")]}]
    gate = service.jit_claims(tid, draft, claims)
    markers = {m["claim_id"]: m for m in gate["markers"]}
    assert markers[cid]["status"] == "RESOLVED"


def test_jit_ledger_tamper_fails_closed(tmp_path, net):
    service, tid, _st = jit_task_with_two_fetches(tmp_path, net)
    tdir = service.tasks_dir / tid
    ledger = tdir / "jit-ledger.jsonl"
    assert ledger.is_file()
    lines = ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 2
    tampered = json.loads(lines[0])
    tampered["event"] = "forged"
    ledger.write_text(json.dumps(tampered, ensure_ascii=False) + "\n"
                      + "\n".join(lines[1:]) + "\n", encoding="utf-8")
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, "# 草稿\n內容 123。\n")
    assert exc.value.code == "JIT_LEDGER_TAMPERED"


def test_gate_bypasses_closed(tmp_path, net):
    service, tid, _st = jit_task_with_two_fetches(tmp_path, net)
    tdir = service.tasks_dir / tid
    draft = "# 草稿\nThroughput improves 999 percent.\n"
    # Empty explicit claims cannot suppress extraction floor.
    with pytest.raises(WebMuseError) as exc:
        service.jit_deliver(tid, draft, [])
    assert exc.value.code == "JIT_DELIVERY_BLOCKED"
    # Fake support does not resolve markers.
    gate = service.jit_claims(tid, draft, [
        {"claim_id": "C9", "text": "Throughput improves 999 percent.",
         "material": True, "support": ["bogus"]}])
    assert any(m["status"] == "OPEN" for m in gate["markers"])
    # Duplicate claim ids rejected.
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, draft, [
            {"claim_id": "C1", "text": "a 1", "support": []},
            {"claim_id": "C1", "text": "b 2", "support": []}])
    assert exc.value.code == "JIT_CLAIMS_INVALID"
    # Server/background pipeline actions blocked on jit tasks.
    with pytest.raises(WebMuseError) as exc:
        service.start_background(tid, "synthesize", {"conclusion_md": "x",
                                                     "claims": []})
    assert exc.value.code == "MODE_MISMATCH"
    # Actor cannot self-claim user confirmation.
    with pytest.raises(WebMuseError) as exc:
        service.jit_fetch("https://approved.example.test/doc.md",
                          task_id=tid, actor="user")
    assert exc.value.code == "ACTOR_INVALID"
    # Deleting marker ledger is detected via jit ledger cross-check.
    (tdir / "jit-claims.json").unlink()
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, draft, [])
    assert exc.value.code == "JIT_LEDGER_TAMPERED"


def test_downgrade_without_prior_marker_and_reopen(tmp_path, net):
    service, tid, _st = jit_task_with_two_fetches(tmp_path, net)
    draft = "# 草稿\nCKRS is a Composable Knowledge & Research Stack.\n"
    tdir = service.tasks_dir / tid
    claims = [
        {"claim_id": "C1", "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
         "material": True,
         "support": [citation(tdir, "fetch-001", "Composable Knowledge & Research Stack"),
                     citation(tdir, "fetch-002", "Composable Knowledge & Research Stack")]},
        {"claim_id": "C2", "text": "Speed improves 42 percent.",
         "material": True, "support": []},
    ]
    # Direct downgrade (no prior marker) must not crash.
    st = service.jit_deliver(tid, draft, claims, downgrade_claim_ids=["C2"])
    assert st["completed"] is True
    conclusion = (tdir / "deliverables" / "conclusion.md").read_text(encoding="utf-8")
    assert "降級未驗證" in conclusion
    # Re-delivery without reaffirming downgrade reopens and blocks.
    with pytest.raises(WebMuseError) as exc:
        service.jit_deliver(tid, draft, claims)
    assert exc.value.code == "JIT_DELIVERY_BLOCKED"
