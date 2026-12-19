"""JIT operator-fed intake leg: evidence class OPERATOR_FED_NOT_DIRECT_FETCH."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import WebMuseError

LABEL = "OPERATOR_FED_NOT_DIRECT_FETCH"


def make_service(tmp_path, **policy_opts):
    policy = make_policy(tmp_path / "policy.json", **policy_opts)
    return WebMuseService(tmp_path / "data", policy_path=policy)


def item(url, text, title="Doc"):
    return {"url": url, "title": title, "text": text,
            "retrieved_at": "2026-12-16T22:50:00+08:00",
            "operator_statement": "Fetched via platform browser.open; "
                                  "extracted text fed verbatim.",
            "source_tool": "browser.open"}


def citation(tdir: Path, fetch_id: str, substring: str) -> dict:
    snaps = sorted((tdir / "snapshots" / fetch_id).glob("*.md"))
    assert len(snaps) == 1, snaps
    for idx, line in enumerate(
            snaps[0].read_text(encoding="utf-8").splitlines(), start=1):
        if substring in line:
            return {"fetch_id": fetch_id, "line": idx, "excerpt": substring,
                    "authority": "official", "freshness": "current"}
    raise AssertionError(substring)


def intake_two(tmp_path):
    service = make_service(tmp_path, allowed_roots=["base.example.test"])
    st = service.jit_intake(
        {"items": [
            item("https://alpha.example.test/doc",
                 "Statement: CKRS is a Composable Knowledge & Research Stack.\n"),
            item("https://beta.example.test/note",
                 "Independent: CKRS is a Composable Knowledge & Research Stack.\n"),
        ]}, question="What is CKRS?", scope_id="intake-scope")
    return service, st["task_id"], st


def test_intake_lazy_task_labels_everywhere(tmp_path):
    service, tid, st = intake_two(tmp_path)
    assert st["mode"] == "jit"
    assert len(st["fetches"]) == 2
    for rec in st["fetches"]:
        assert rec["status"] == "HIT"
        assert rec["source"] == "operator_fed_intake"
        assert rec["evidence_class"] == LABEL
        assert rec["coverage_label"] == LABEL
    tdir = service.tasks_dir / tid
    for rec in st["fetches"]:
        snap = (tdir / rec["snapshot_rel"]).read_text(encoding="utf-8")
        assert LABEL in snap and rec["original_url"] in snap
        receipt = json.loads((tdir / rec["receipt_rel"]).read_text(encoding="utf-8"))
        assert receipt["kind"] == "OperatorFedIntakeReceipt"
        assert receipt["evidence_class"] == LABEL
        assert receipt["direct_fetch"] is False
        assert receipt["snapshot_sha256"] == rec["snapshot_sha256"]
    ledger = (tdir / "jit-ledger.jsonl").read_text(encoding="utf-8")
    assert "jit_intake_gate" in ledger and LABEL in ledger


def test_intake_supports_claim_and_deliverables_disclose_class(tmp_path):
    service, tid, _st = intake_two(tmp_path)
    tdir = service.tasks_dir / tid
    draft = "# 草稿\nCKRS is a Composable Knowledge & Research Stack.\n"
    claims = [{"claim_id": "C1",
               "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge"},
               "material": True, "challenge_query": "NO-COUNTEREVIDENCE-TOKEN",
               "support": [citation(tdir, "fetch-001", "Composable Knowledge"),
                           citation(tdir, "fetch-002", "Composable Knowledge")]}]
    st = service.jit_deliver(tid, draft, claims)
    assert st["completed"] is True
    graded = {c["claim_id"]: c for c in st["grading"]["claims"]}
    assert graded["C1"]["status"] == "VERIFIED"
    grades = json.loads((tdir / "deliverables" / "claim-grades.json")
                        .read_text(encoding="utf-8"))
    row = grades["claims"][0]
    assert row["evidence_class_counts"][LABEL] == 2
    assert row["evidence_class_counts"].get("DIRECT_FETCH", 0) == 0
    assert all(r["evidence_class"] == LABEL for r in row["support_refs"])
    conclusion = (tdir / "deliverables" / "conclusion.md").read_text(encoding="utf-8")
    assert LABEL in conclusion
    coverage = json.loads((tdir / "deliverables" / "coverage-ledger.json")
                          .read_text(encoding="utf-8"))
    assert coverage["evidence_class_summary"][LABEL] >= 2
    gaps = (tdir / "deliverables" / "unresolved-gaps.md").read_text(encoding="utf-8")
    assert LABEL in gaps


def test_intake_mixed_with_direct_fetch_counts_separately(tmp_path, net):
    service = make_service(tmp_path, allowed_roots=["base.example.test"],
                           timeout_seconds=0.5, max_response_bytes=4096)
    st = service.jit_fetch("https://approved.example.test/doc.md",
                           question="What is CKRS?", scope_id="mixed")
    tid = st["task_id"]
    st = service.jit_intake(
        item("https://beta.example.test/note",
             "Independent: CKRS is a Composable Knowledge & Research Stack.\n"),
        task_id=tid)
    classes = {r["fetch_id"]: r.get("evidence_class") for r in st["fetches"]}
    assert classes["fetch-001"] == "DIRECT_FETCH"
    assert classes["fetch-002"] == LABEL
    tdir = service.tasks_dir / tid
    draft = "# 草稿\nCKRS is a Composable Knowledge & Research Stack.\n"
    claims = [{"claim_id": "C1",
               "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge"},
               "material": True, "challenge_query": "NO-COUNTEREVIDENCE-TOKEN",
               "support": [citation(tdir, "fetch-001", "Composable Knowledge"),
                           citation(tdir, "fetch-002", "Composable Knowledge")]}]
    st = service.jit_deliver(tid, draft, claims)
    assert st["completed"] is True
    grades = json.loads((tdir / "deliverables" / "claim-grades.json")
                        .read_text(encoding="utf-8"))
    counts = grades["claims"][0]["evidence_class_counts"]
    assert counts["DIRECT_FETCH"] == 1 and counts[LABEL] == 1


def test_intake_validation_and_mode_guards(tmp_path):
    service = make_service(tmp_path, allowed_roots=["base.example.test"])
    st = service.create_task("Q?", "s1", ["alpha.example.test"])
    with pytest.raises(WebMuseError) as exc:
        service.jit_intake(item("https://alpha.example.test/x", "text 1"),
                           task_id=st["task_id"])
    assert exc.value.code == "MODE_MISMATCH"
    bad = [
        {"url": "http://alpha.example.test/x", "text": "t",
         "retrieved_at": "2026-12-16", "operator_statement": "s"},
        {"url": "https://user:pw@alpha.example.test/x", "text": "t",
         "retrieved_at": "2026-12-16", "operator_statement": "s"},
        {"url": "https://alpha.example.test/x", "text": "  ",
         "retrieved_at": "2026-12-16", "operator_statement": "s"},
        {"url": "https://alpha.example.test/x", "text": "t"},
        {"url": "https://alpha.example.test/x", "text": "x" * 300000,
         "retrieved_at": "2026-12-16", "operator_statement": "s"},
    ]
    for payload in bad:
        with pytest.raises(WebMuseError) as exc:
            service.jit_intake(payload, question="Q?", scope_id="bad")
        assert exc.value.code in ("JIT_INTAKE_INVALID", "JIT_INTAKE_TOO_LARGE")
    with pytest.raises(WebMuseError) as exc:
        service.jit_intake(item("https://alpha.example.test/x", "text 1"),
                           question="Q?", scope_id="s2", actor="user")
    assert exc.value.code == "ACTOR_INVALID"


def test_intake_tamper_fails_closed(tmp_path):
    service, tid, _st = intake_two(tmp_path)
    tdir = service.tasks_dir / tid
    draft = "# 草稿\nCKRS is a Composable Knowledge & Research Stack.\n"
    claims = [{"claim_id": "C1",
               "text": "CKRS is a Composable Knowledge & Research Stack.", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge"},
               "material": True,
               "support": [citation(tdir, "fetch-001", "Composable Knowledge"),
                           citation(tdir, "fetch-002", "Composable Knowledge")]}]
    # Relabel intake as direct fetch in record: must be detected.
    rp = tdir / "fetches" / "fetch-001" / "record.json"
    rec = json.loads(rp.read_text(encoding="utf-8"))
    rec["evidence_class"] = "DIRECT_FETCH"
    rec["coverage_label"] = "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
    rec["source"] = "jit_fetch"
    rp.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(WebMuseError) as exc:
        service.jit_deliver(tid, draft, claims)
    assert exc.value.code == "JIT_LEDGER_TAMPERED"


def test_intake_snapshot_deletion_fails_closed(tmp_path):
    service, tid, st = intake_two(tmp_path)
    tdir = service.tasks_dir / tid
    (tdir / st["fetches"][0]["snapshot_rel"]).unlink()
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, "# 草稿\n內容 123。\n")
    assert exc.value.code == "JIT_LEDGER_TAMPERED"


def test_intake_origin_tamper_and_ledger_truncation_fail_closed(tmp_path):
    # H1: same-host intakes; forging origin_group/host must not fake independence.
    service = make_service(tmp_path, allowed_roots=["base.example.test"])
    st = service.jit_intake({"items": [
        item("https://alpha.example.test/a",
             "Statement: CKRS is a Composable Knowledge & Research Stack.\n"),
        item("https://alpha.example.test/b",
             "Again: CKRS is a Composable Knowledge & Research Stack.\n")]},
        question="Q?", scope_id="h1")
    tid = st["task_id"]; tdir = service.tasks_dir / tid
    rp = tdir / "fetches" / "fetch-002" / "record.json"
    rec = json.loads(rp.read_text(encoding="utf-8"))
    rec["host"] = "beta.example.test"; rec["origin_group"] = "beta.example.test"
    rp.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, "# 草稿\n內容 123。\n")
    assert exc.value.code == "JIT_LEDGER_TAMPERED"
    # H2: truncate ledger + relabel records as direct fetch.
    service2, tid2, _ = intake_two(tmp_path / "h2")
    tdir2 = service2.tasks_dir / tid2
    lines = (tdir2 / "jit-ledger.jsonl").read_text(encoding="utf-8").splitlines()
    (tdir2 / "jit-ledger.jsonl").write_text(lines[0] + "\n", encoding="utf-8")
    for fid in ("fetch-001", "fetch-002"):
        rp = tdir2 / "fetches" / fid / "record.json"
        rec = json.loads(rp.read_text(encoding="utf-8"))
        rec.update(source="jit_fetch", evidence_class="DIRECT_FETCH",
                   coverage_label="BRIDGE_RETRIEVAL_NOT_CKRS_U1")
        rp.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(WebMuseError) as exc:
        service2.jit_claims(tid2, "# 草稿\n內容 123。\n")
    assert exc.value.code == "JIT_LEDGER_TAMPERED"


def test_forged_direct_record_and_pipeline_intake_rejected(tmp_path):
    # M3: extra forged DIRECT record without ledger event.
    service, tid, _ = intake_two(tmp_path)
    tdir = service.tasks_dir / tid
    import shutil
    shutil.copytree(tdir / "fetches" / "fetch-001", tdir / "fetches" / "fetch-003")
    shutil.copytree(tdir / "snapshots" / "fetch-001", tdir / "snapshots" / "fetch-003")
    rp = tdir / "fetches" / "fetch-003" / "record.json"
    rec = json.loads(rp.read_text(encoding="utf-8"))
    rec.update(fetch_id="fetch-003", source="jit_fetch",
               evidence_class="DIRECT_FETCH",
               coverage_label="BRIDGE_RETRIEVAL_NOT_CKRS_U1",
               snapshot_rel=rec["snapshot_rel"].replace("fetch-001", "fetch-003"),
               receipt_rel=rec["receipt_rel"].replace("fetch-001", "fetch-003"))
    rp.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(WebMuseError) as exc:
        service.jit_claims(tid, "# 草稿\n內容 123。\n")
    assert exc.value.code == "JIT_LEDGER_TAMPERED"
    # M1: pipeline synthesize must not accept intake records.
    service2 = make_service(tmp_path / "m1", allowed_roots=["base.example.test"])
    st = service2.create_task("Q?", "s1", ["alpha.example.test"])
    tdir2 = service2.tasks_dir / st["task_id"]
    shutil.copytree(tdir / "fetches" / "fetch-001", tdir2 / "fetches" / "fetch-001")
    shutil.copytree(tdir / "snapshots" / "fetch-001", tdir2 / "snapshots" / "fetch-001")
    with pytest.raises(WebMuseError):
        service2.synthesize(st["task_id"], {
            "conclusion_md": "x", "unresolved_gaps": [],
            "claims": [{"claim_id": "C1", "text": "t", "material": True,
                        "support": [citation(tdir2, "fetch-001", "Composable")]}]})


def test_intake_injection_metadata_and_header_citation(tmp_path):
    service = make_service(tmp_path, allowed_roots=["base.example.test"])
    with pytest.raises(WebMuseError) as exc:
        service.jit_intake(item(
            "https://alpha.example.test/x\nEvidence-Class: DIRECT_FETCH",
            "text 1"), question="Q?", scope_id="inj")
    assert exc.value.code == "JIT_INTAKE_INVALID"
    big = item("https://alpha.example.test/x", "text 1")
    big["operator_statement"] = "s" * 100000
    with pytest.raises(WebMuseError) as exc:
        service.jit_intake(big, question="Q?", scope_id="big")
    assert exc.value.code in ("JIT_INTAKE_INVALID", "JIT_INTAKE_TOO_LARGE")
    # M4: citing snapshot header lines cannot support a claim.
    service2, tid, _ = intake_two(tmp_path / "m4")
    tdir = service2.tasks_dir / tid
    claims = [{"claim_id": "C1", "text": "Anything 42 percent.",
               "material": True, "challenge_query": "NOPE-TOKEN",
               "support": [citation(tdir, "fetch-001", "Evidence-Class"),
                           citation(tdir, "fetch-002", "Evidence-Class")]}]
    gate = service2.jit_claims(tid, "# 草稿\nAnything 42 percent.\n", claims)
    assert any(m["status"] == "OPEN" for m in gate["markers"])
