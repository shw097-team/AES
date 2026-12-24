"""P8 core trust-root/handoff/bridge/host-probe hardening tests (TEST_ENV_ONLY)."""

import hashlib
import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from aes import (
    ckrs_v050_bridge,
    control_ledger,
    host_adapter,
    orchestration,
    paases_bridge,
    paases_evidence,
    plan_registry,
    research_adapter,
)
from aes.orchestration import (
    AESError,
    canonical_digest,
    canonical_json,
    load_profile,
    probe_host,
    route_mode,
    validate_activation,
    validate_goal_card,
)

ROOT = Path(__file__).resolve().parents[1]
CFRS_RUN = ROOT / "evidence" / "external" / "ckrs-v050-run-2026-12-20"


def _write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------------------
# AC-AES-66/74: strict PA-ASES assurance receipts
# ---------------------------------------------------------------------------

def _assure_doc(tmp_path: Path, **over):
    raw = tmp_path / "raw.txt"
    raw.write_text("raw evidence\n", encoding="utf-8")
    doc = {
        "kind": "PAASES_ASSURANCE_RECORD", "verdict": "PASS",
        "failures": [], "problems": [], "subject_tree_digest": "a" * 64,
        "exact_set": ["C1"],
        "cases": [{"case_id": "C1", "exit": 0, "raw_ref": "raw.txt",
                   "raw_sha256": _sha_file(raw)}],
    }
    doc.update(over)
    return doc


def test_strict_assure_requires_trusted_ids_raw_root_and_bytes(tmp_path, monkeypatch):
    monkeypatch.delenv(paases_evidence.TRUSTED_ASSURANCE_RAW_ENV, raising=False)
    doc = _assure_doc(tmp_path)
    ok = paases_evidence.validate_assure_receipt(
        doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
        expected_exact_ids=["C1"], strict=True)
    assert ok["ok"] is True and ok["strict"] is True
    assert ok["expected_exact_ids"] == ["C1"]

    # strict requires explicit trusted expected IDs
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            doc, raw_root=tmp_path, expected_subject_digest="a" * 64, strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"

    # self-reported extra/fabricated case must equal trusted expected IDs
    fabricated = _assure_doc(tmp_path, exact_set=["C1", "FAKE"], cases=[
        _assure_doc(tmp_path)["cases"][0],
        {"case_id": "FAKE", "exit": 0, "raw_ref": "raw.txt",
         "raw_sha256": _sha_file(tmp_path / "raw.txt")},
    ])
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            fabricated, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1", "C2"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"

    # no silent fallback to the receipt's own directory
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            doc, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"

    # explicit approved env source is accepted only when set
    monkeypatch.setenv(paases_evidence.TRUSTED_ASSURANCE_RAW_ENV, str(tmp_path))
    assert paases_evidence.validate_assure_receipt(
        doc, expected_subject_digest="a" * 64,
        expected_exact_ids=["C1"], strict=True)["ok"] is True

    # tampered raw hash and path escape fail closed
    bad = _assure_doc(tmp_path)
    bad["cases"][0]["raw_sha256"] = "b" * 64
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            bad, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"
    escape = _assure_doc(tmp_path)
    escape["cases"][0]["raw_ref"] = "../outside.txt"
    (tmp_path.parent / "outside.txt").write_text("outside\n", encoding="utf-8")
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            escape, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"


@pytest.mark.parametrize("mutation", [
    {"semantic_alignment": "NOT_PERFORMED"},
    {"evidence": {"independence": False}},
    {"semantic_alignment": {"ok": True, "status": "NOT_PERFORMED"}},
])
def test_strict_assure_rejects_failed_evidence_statuses(tmp_path, mutation):
    doc = _assure_doc(tmp_path)
    doc.update(mutation)
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"


@pytest.mark.parametrize("case_mutation", [
    {"challenge": "FAILED"},
    {"independence": False},
    {"semantic_alignment": {"status": "VACUOUS"}},
    {"independence_status": "ONE_ORIGIN"},
])
def test_strict_assure_rejects_case_evidence_failures(tmp_path, case_mutation):
    doc = _assure_doc(tmp_path)
    doc["cases"][0].update(case_mutation)
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(
            doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
            expected_exact_ids=["C1"], strict=True)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"


def test_strict_assure_accepts_passing_evidence_axes(tmp_path):
    doc = _assure_doc(
        tmp_path,
        semantic_alignment={"status": "PASS", "aligned": True},
        evidence={"independence": {"status": "PASS", "independent_support_count": 2},
                  "challenge": {"status": "NOT_TRIGGERED", "triggered": False,
                                "ran": False, "vacuous": False}},
    )
    assert paases_evidence.validate_assure_receipt(
        doc, raw_root=tmp_path, expected_subject_digest="a" * 64,
        expected_exact_ids=["C1"], strict=True)["ok"] is True


# ---------------------------------------------------------------------------
# AC-AES-74: versioned exact member profile for AMBP bundles
# ---------------------------------------------------------------------------

def _copy_bundle(tmp_path: Path, name="bundle") -> Path:
    dst = tmp_path / name
    shutil.copytree(ROOT / "AMBP" / "bundle", dst)
    return dst


def test_bundle_profile_version_default_declared_and_variant(tmp_path):
    res = paases_bridge.verify_bundle(ROOT / "AMBP" / "bundle")
    assert res["ok"] is True and res["profile_version"] == 1
    assert res["member_profile"] == paases_bridge.DEFAULT_MEMBER_PROFILE

    # legal variant without optional discovery.json
    dst = _copy_bundle(tmp_path, "no-discovery")
    (dst / "discovery.json").unlink()
    bp = dst / "bundle.json"
    bundle = json.loads(bp.read_text(encoding="utf-8"))
    bundle["files"] = [f for f in bundle["files"] if f["path"] != "discovery.json"]
    cbody = {k: v for k, v in bundle.items()
             if k not in ("bundle_digest", "content_digest", "created_at")}
    bundle["content_digest"] = canonical_digest(cbody)
    bbody = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    bundle["bundle_digest"] = canonical_digest(bbody)
    _write_json(bp, bundle)
    assert paases_bridge.verify_bundle(dst)["ok"] is True

    # declared known profile is accepted once digest-bound
    dst2 = _copy_bundle(tmp_path, "declared")
    bp2 = dst2 / "bundle.json"
    bundle2 = json.loads(bp2.read_text(encoding="utf-8"))
    bundle2["member_profile"] = {"name": "ambp-bundle-v1", "version": 1}
    cbody2 = {k: v for k, v in bundle2.items()
              if k not in ("bundle_digest", "content_digest", "created_at")}
    bundle2["content_digest"] = canonical_digest(cbody2)
    bbody2 = {k: v for k, v in bundle2.items() if k != "bundle_digest"}
    bundle2["bundle_digest"] = canonical_digest(bbody2)
    _write_json(bp2, bundle2)
    assert paases_bridge.verify_bundle(dst2)["profile_version"] == 1

    # unknown declared profile fails closed
    dst3 = _copy_bundle(tmp_path, "unknown-profile")
    bp3 = dst3 / "bundle.json"
    b3 = json.loads(bp3.read_text(encoding="utf-8"))
    b3["member_profile"] = "caller-self-profile"
    _write_json(bp3, b3)
    with pytest.raises(AESError) as e:
        paases_bridge.verify_bundle(dst3)
    assert e.value.code == "BUNDLE_INVALID"


@pytest.mark.parametrize("kind", ["pycache", "ds_store", "unknown_file",
                                  "unknown_dir", "unknown_listed"])
def test_bundle_scan_rejects_unlisted_cache_dotfile_and_unknown(tmp_path, kind):
    dst = _copy_bundle(tmp_path, f"bad-{kind}")
    if kind == "pycache":
        cache = dst / "__pycache__"
        cache.mkdir()
        (cache / "x.pyc").write_bytes(b"pyc")
    elif kind == "ds_store":
        (dst / ".DS_Store").write_bytes(b"ds")
    elif kind == "unknown_file":
        (dst / "extra.bin").write_bytes(b"x")
    elif kind == "unknown_dir":
        (dst / "cache").mkdir()
    else:
        (dst / "notes.txt").write_text("not in profile\n", encoding="utf-8")
        bp = dst / "bundle.json"
        b = json.loads(bp.read_text(encoding="utf-8"))
        b["files"].append({
            "path": "notes.txt", "role": "notes",
            "sha256": hashlib.sha256(b"not in profile\n").hexdigest(),
        })
        _write_json(bp, b)
    with pytest.raises(AESError) as e:
        paases_bridge.verify_bundle(dst)
    assert e.value.code in ("BUNDLE_UNEXPECTED_MEMBER", "BUNDLE_INVALID")


# ---------------------------------------------------------------------------
# AC-AES-67/75: strict research request/plan/scope/task binding + CKRS bridge
# ---------------------------------------------------------------------------

def _setup_research_state(tmp_path: Path, *, mission="m-p8",
                          request_mission=None, request_scope=None,
                          request_brief_digest=None, include_request=True,
                          plan_id="plan-p8", task_id="t1",
                          task_input_digest="1" * 64, expected="ok"):
    state = tmp_path / "state.db"
    goal = {
        "goal_id": "g-p8", "mission_id": mission, "objective": "P8 research binding",
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:p8", "source": "PORTABLE_GOAL",
    }
    gc = validate_goal_card(goal)
    plan_doc = {
        "plan_id": plan_id, "goal_id": "g-p8", "change_reason": "init",
        "tasks": [{
            "task_id": task_id, "depends_on": [], "lane_id": "lane-p8",
            "write_scope": ["evidence/p8"], "expected": expected,
            "input_digest": task_input_digest, "acceptance_ref": "AC-AES-67",
            "rollback_ref": "git-revert",
        }],
    }
    imp = plan_registry.import_native_plan(state, mission, goal, plan_doc)
    brief_path = CFRS_RUN / "brief.json"
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    actual_scope = brief["scope"]["scope_id"]
    body = {
        "schema_version": 1, "kind": "CKRSResearchRequest",
        "request_id": "req-p8",
        "mission_id": request_mission if request_mission is not None else mission,
        "question": brief.get("question", ""),
        "scope_id": request_scope if request_scope is not None else actual_scope,
        "brief_digest": (request_brief_digest if request_brief_digest is not None
                         else _sha_file(brief_path)),
        "policy_binding": {},
    }
    body["request_digest"] = canonical_digest(body)
    body["created_at"] = control_ledger.utcnow()
    if include_request:
        with control_ledger.tx(state) as con:
            con.execute(
                "INSERT INTO research_requests(request_id,mission_id,scope_id,question,"
                "request_digest,request_json,created_at) VALUES(?,?,?,?,?,?,?)",
                ("req-p8", body["mission_id"], body["scope_id"], body["question"],
                 body["request_digest"], json.dumps(body, ensure_ascii=False, sort_keys=True),
                 body["created_at"]),
            )
            control_ledger.bump_revision(con)
    return state, gc, imp


def _collect_args(gc, imp, **over):
    args = {
        "request_id": "req-p8", "mission_id": "m-p8",
        "goal_digest": gc["canonical_digest"], "plan_id": "plan-p8",
        "plan_revision": imp["plan_revision"]["revision"],
        "plan_digest": imp["plan_revision"]["digest"],
        "lane_id": "research-lane", "task_id": "t1",
        "task_input_digest": "1" * 64,
        "task_expected_digest": canonical_digest("ok"),
    }
    args.update(over)
    return args


def test_research_handoff_full_binding_positive_and_verify_db(tmp_path):
    state, gc, imp = _setup_research_state(tmp_path)
    h = research_adapter.collect_handoff(state, CFRS_RUN, **_collect_args(gc, imp))
    handoff = h["handoff"]
    assert h["ok"] is True and handoff["task_id"] == "t1"
    for key in ("request_binding_digest", "scope_binding_digest",
                "plan_binding_digest", "task_binding_digest", "binding_digest",
                "request_digest", "task_spec_digest"):
        assert isinstance(handoff[key], str) and len(handoff[key]) == 64, key
    assert research_adapter.verify_handoff(
        handoff, state_path=state, run_dir=CFRS_RUN)["ok"] is True

    # verify_handoff re-queries DB and detects tampered persisted handoff row
    with control_ledger.tx(state) as con:
        con.execute("UPDATE research_handoffs SET handoff_digest=? WHERE handoff_id=?",
                    ("f" * 64, handoff["handoff_id"]))
    with pytest.raises(AESError) as e:
        research_adapter.verify_handoff(handoff, state_path=state)
    assert e.value.code == "HANDOFF_INVALID"


def test_research_handoff_named_rejections(tmp_path):
    state, gc, imp = _setup_research_state(tmp_path, include_request=False)
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(state, CFRS_RUN, **_collect_args(gc, imp))
    assert e.value.code == "RESEARCH_REQUEST_NOT_FOUND"

    state2, gc2, imp2 = _setup_research_state(
        tmp_path / "mission-mismatch", request_mission="other-mission")
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(state2, CFRS_RUN, **_collect_args(gc2, imp2))
    assert e.value.code == "RESEARCH_REQUEST_MISMATCH"

    state3, gc3, imp3 = _setup_research_state(tmp_path / "plan-missing")
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state3, CFRS_RUN, **_collect_args(gc3, imp3, plan_id="plan-missing"))
    assert e.value.code == "PLAN_NOT_FOUND"

    state4, gc4, imp4 = _setup_research_state(tmp_path / "task-none")
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state4, CFRS_RUN, **_collect_args(gc4, imp4, task_id=None))
    assert e.value.code == "HANDOFF_INVALID"
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state4, CFRS_RUN, **_collect_args(gc4, imp4, task_id="missing-task"))
    assert e.value.code == "TASK_BINDING_NOT_FOUND"
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state4, CFRS_RUN, **_collect_args(gc4, imp4, task_input_digest="9" * 64))
    assert e.value.code == "TASK_BINDING_MISMATCH"
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state4, CFRS_RUN, **_collect_args(gc4, imp4, plan_digest="f" * 64))
    assert e.value.code == "PLAN_REVISION_MISMATCH"

    state5, gc5, imp5 = _setup_research_state(
        tmp_path / "scope-mismatch", request_scope="other-scope")
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(state5, CFRS_RUN, **_collect_args(gc5, imp5))
    assert e.value.code == "RESEARCH_REQUEST_MISMATCH"

    state6, gc6, imp6 = _setup_research_state(
        tmp_path / "brief-mismatch", request_brief_digest="e" * 64)
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(state6, CFRS_RUN, **_collect_args(gc6, imp6))
    assert e.value.code == "RESEARCH_REQUEST_MISMATCH"

    # tampered binding digest (even with recomputed outer handoff_digest) fails
    state7, gc7, imp7 = _setup_research_state(tmp_path / "tamper")
    handoff = research_adapter.collect_handoff(
        state7, CFRS_RUN, **_collect_args(gc7, imp7))["handoff"]
    tampered = dict(handoff, binding_digest="0" * 64)
    tampered["handoff_digest"] = canonical_digest(
        {k: v for k, v in tampered.items()
         if k not in ("handoff_digest", "created_at")})
    with pytest.raises(AESError) as e:
        research_adapter.verify_handoff(tampered)
    assert e.value.code == "HANDOFF_INVALID"
    minimal = {k: v for k, v in handoff.items()
               if k not in ("task_id", "task_input_digest", "task_expected_digest")}
    minimal["handoff_digest"] = canonical_digest(
        {k: v for k, v in minimal.items()
         if k not in ("handoff_digest", "created_at")})
    with pytest.raises(AESError) as e:
        research_adapter.verify_handoff(minimal)
    assert e.value.code == "HANDOFF_INVALID"


def _make_ckrs_run(tmp_path: Path, *, brief_extra=None, claims=None,
                   name="run") -> Path:
    run = tmp_path / name
    run.mkdir(parents=True)
    brief = {
        "schema_version": 1, "kind": "ResearchBrief",
        "status": "READY_FOR_RESEARCH",
        "scope": {"scope_id": "scope-p8", "authorized_sources": [{"id": "s1"}]},
        "outcome_contract": {"kind": "OutcomeContract"},
    }
    brief.update(brief_extra or {})
    _write_json(run / "brief.json", brief)
    (run / "research-report.md").write_text("# CKRS v0.5 research report\n",
                                            encoding="utf-8")
    nodes = {n: {"id": n, "status": "DONE"} for n in
             ("O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7", "O8")}
    _write_json(run / "jit-state.json", {
        "schema_version": 1, "kind": "OutcomeJitDag", "status": "COMPLETE",
        "brief_sha256": _sha_file(run / "brief.json"), "triggered": True,
        "required_missing": [], "nodes": nodes,
    })
    _write_json(run / "query-summary.json", {
        "schema_version": 1, "kind": "QuerySummary", "ok": True,
        "computed_from_ledgers": True, "errors": [],
    })
    _write_json(run / "report-audit.json", {
        "schema_version": 1, "kind": "ReportAudit", "ok": True,
        "report_ref": "research-report.md",
        "report_sha256": _sha_file(run / "research-report.md"),
        "errors": [], "missing_dimensions": [],
    })
    paths = ["brief.json", "jit-state.json", "query-summary.json",
             "report-audit.json", "research-report.md"]
    if claims is not None:
        _write_json(run / "evidence-result.json", {
            "schema_version": 1, "kind": "EvidenceVerificationResult",
            "claims": claims,
        })
        paths.append("evidence-result.json")
    entries = [{"path": p, "bytes": (run / p).stat().st_size,
                "sha256": _sha_file(run / p)} for p in paths]
    _write_json(run / "delivery-manifest.json", {
        "schema_version": 1, "kind": "DeliveryManifest", "ok": True,
        "root_ref": ".", "issues": [], "canonical_report": "research-report.md",
        "files": entries, "file_count": len(entries),
        "total_bytes": sum(e["bytes"] for e in entries),
    })
    return run


def _material_claim_pass():
    return {
        "claim_id": "c1", "material": True, "status": "VERIFIED",
        "axes": {
            "semantic_alignment": {"status": "DECLARED_QUOTE_BOUND", "aligned": True},
            "independence": {"status": "TWO_OR_MORE_ORIGINS",
                             "independent_support_count": 2},
            "challenge": {"status": "NOT_TRIGGERED", "triggered": False,
                          "ran": False, "vacuous": False},
        },
    }


def test_ckrs_bridge_expected_values_and_material_claim_failures(tmp_path):
    brief_extra = {
        "request_id": "req-p8", "plan_id": "plan-p8", "plan_revision": 1,
        "plan_digest": "b" * 64, "task_id": "T1",
        "task_input_digest": "1" * 64, "task_expected_digest": "2" * 64,
        "task_binding_digest": "c" * 64,
    }
    run = _make_ckrs_run(tmp_path, brief_extra=brief_extra,
                         claims=[_material_claim_pass()], name="good")
    brief = json.loads((run / "brief.json").read_text(encoding="utf-8"))
    expected = {
        "expected_request_id": "req-p8",
        "expected_brief_digest": _sha_file(run / "brief.json"),
        "expected_scope_id": "scope-p8",
        "expected_scope_digest": canonical_digest(brief["scope"]),
        "expected_plan_id": "plan-p8",
        "expected_plan_revision": 1,
        "expected_plan_digest": "b" * 64,
        "expected_task_id": "T1",
        "expected_task_input_digest": "1" * 64,
        "expected_task_expected_digest": "2" * 64,
        "expected_task_binding_digest": "c" * 64,
    }
    receipt = ckrs_v050_bridge.verify_and_bind(
        run, "m-p8", "a" * 64, "b" * 64, **expected)
    assert receipt["ok"] is True
    assert receipt["plugin_binding"]["version"] == "0.7.0"
    assert receipt["plugin_binding"]["plugin_tree_sha256"] == ckrs_v050_bridge.CKRS_PLUGIN_TREE

    for key, bad in (
        ("expected_request_id", "req-other"),
        ("expected_brief_digest", "d" * 64),
        ("expected_scope_id", "scope-other"),
        ("expected_scope_digest", "d" * 64),
        ("expected_plan_id", "plan-other"),
        ("expected_plan_revision", 2),
        ("expected_task_id", "T2"),
        ("expected_task_input_digest", "d" * 64),
        ("expected_task_expected_digest", "d" * 64),
        ("expected_task_binding_digest", "d" * 64),
    ):
        wrong = dict(expected)
        wrong[key] = bad
        with pytest.raises(AESError) as e:
            ckrs_v050_bridge.verify_and_bind(run, "m-p8", "a" * 64, "b" * 64, **wrong)
        assert e.value.code == "CKRS_V050_BINDING_INVALID", key

    # material-claim semantic/independence/challenge failure evidence rejected
    for axis, bad_value in (
        ("semantic_alignment", {"status": "NOT_PERFORMED"}),
        ("independence", {"status": "ONE_ORIGIN", "independent_support_count": 1}),
        ("challenge", {"status": "VACUOUS_CHALLENGE", "vacuous": True,
                       "vacuous_reason": "SENTINEL_QUERY"}),
        ("challenge", {"status": "NOT_RUN", "required": True, "ran": False}),
    ):
        claim = _material_claim_pass()
        claim["axes"][axis] = bad_value
        bad_run = _make_ckrs_run(tmp_path, claims=[claim],
                                 name="bad-" + axis + "-" + bad_value["status"])
        with pytest.raises(AESError) as e:
            ckrs_v050_bridge.verify_and_bind(
                bad_run, "m-p8", "a" * 64, "b" * 64)
        assert e.value.code == "CKRS_V050_BINDING_INVALID"


# ---------------------------------------------------------------------------
# AC-AES-68: probe_host observes real local processes; host receipts stay gated
# ---------------------------------------------------------------------------

def _complete_tools(include_plan=True):
    tools = [
        "goals__get_goal", "multi_agent_v1__spawn_agent",
        "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
        "multi_agent_v1__close_agent",
    ]
    if include_plan:
        tools.append("update_plan")
    return tools


def test_probe_host_requires_observed_processes_not_caller_strings(tmp_path, monkeypatch):
    calls = []

    def fake_which(name):
        calls.append(("which", name))
        return {"git": "C:/fake/bin/git.exe",
                "codex": "C:/fake/bin/codex.cmd"}.get(name)

    def fake_run(cmd, **kwargs):
        calls.append(("run", list(cmd), kwargs.get("cwd")))
        exe = str(cmd[0]).lower()
        if "git" in exe and "--version" in cmd:
            return SimpleNamespace(returncode=0, stdout="git version 2.99.0\n", stderr="")
        if "git" in exe and "worktree" in cmd:
            return SimpleNamespace(returncode=0,
                                   stdout="worktree C:/repo\nHEAD abcdef\n", stderr="")
        if "codex" in exe:
            return SimpleNamespace(returncode=0, stdout="codex-cli 9.9.9\n", stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="")

    monkeypatch.setattr(orchestration, "shutil", SimpleNamespace(which=fake_which))
    monkeypatch.setattr(orchestration, "subprocess", SimpleNamespace(run=fake_run))
    good = probe_host(_complete_tools(include_plan=True))
    assert good["ok"] is True and good["status"] == "AVAILABLE"
    assert good["observed_available"] is True
    assert good["evidence_class"] == "LOCAL_PROCESS_PROBE"
    assert good["observed_commands"]["git"] == "C:/fake/bin/git.exe"
    assert good["observed_commands"]["codex"] == "C:/fake/bin/codex.cmd"
    assert good["observed"]["checks"]["git"]["version"] == "git version 2.99.0"
    assert good["observed"]["checks"]["codex"]["version"] == "codex-cli 9.9.9"
    assert good["observed"]["checks"]["git_worktree"]["worktree_count"] == 1
    assert good["plan_available"] is True
    assert good["host_authenticity_verified"] is False
    assert any(c[0] == "which" and c[1] == "git" for c in calls)
    assert any(c[0] == "run" and "--version" in c[1] for c in calls)
    assert any(c[0] == "run" and "worktree" in c[1] for c in calls)

    # Caller tool list alone cannot produce AVAILABLE when local facts are missing.
    monkeypatch.setattr(
        orchestration, "shutil",
        SimpleNamespace(which=lambda name: None if name == "codex"
                        else {"git": "C:/fake/bin/git.exe"}.get(name)))
    fake = probe_host(_complete_tools(include_plan=True))
    assert fake["ok"] is False and fake["status"] == "BLOCKED_HOST_CAPABILITY"
    assert fake["observed_available"] is False
    assert "process:codex" in fake["missing"]
    assert fake["evidence_class"] == "LOCAL_PROCESS_PROBE"
    assert fake["observed_commands"]["codex"] is None
    assert fake["host_authenticity_verified"] is False
    assert fake["plan_available"] is True  # caller claim retained but not trusted for ok

    # Forged receipts without LOCAL_PROCESS_PROBE evidence fail closed.
    prof = load_profile(ROOT)
    forged = {k: v for k, v in good.items()
              if k not in ("observed", "observed_available", "evidence_class",
                           "observed_commands", "command_paths")}
    with pytest.raises(AESError) as e:
        route_mode(prof, risk="high", host_receipt=forged)
    assert e.value.code == "HOST_RECEIPT_INVALID"

    # Observed host without native plan still cannot route/activate to M3.
    monkeypatch.setattr(orchestration, "shutil", SimpleNamespace(which=fake_which))
    no_plan = probe_host(_complete_tools(include_plan=False))
    assert no_plan["ok"] is True and no_plan["plan_available"] is False
    routed = route_mode(prof, risk="high", host_receipt=no_plan)
    assert routed["mode"] == "M1" and routed["strict_blocked"] is True


def test_host_raw_root_remains_fail_closed_for_symlink(tmp_path, monkeypatch):
    gc = validate_goal_card({
        "goal_id": "g-raw", "mission_id": "m-raw", "objective": "raw root test",
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:raw", "source": "PORTABLE_GOAL",
    })
    plan_digest = "b" * 64
    raw = host_adapter.build_raw_export(gc["goal_id"], gc["canonical_digest"],
                                        "plan-raw", plan_digest)
    raw_path = _write_json(tmp_path / "raw.json", raw)
    monkeypatch.setenv("AES_HOST_RAW_ROOT", str(tmp_path))
    assert host_adapter.build_native_binding(
        raw, raw_path, goal_card=gc)["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
    link = tmp_path / "raw-link.json"
    try:
        os.symlink(raw_path, link)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation not permitted on this host")
    with pytest.raises(AESError) as e:
        host_adapter.build_native_binding(raw, link, goal_card=gc)
    assert e.value.code == "NATIVE_BINDING_UNAVAILABLE"
