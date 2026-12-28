"""AMBP r10 / AES 0.9.0 full-stack landing tests (REQ-AES-061..072)."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import aes
from aes import AMBP_REVISION, __version__, capability_routing, closure, loop_audit
from aes import tool_realization
from aes.orchestration import AESError, load_profile
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
AMBP = ROOT / "AMBP"
EV = ROOT / "evidence" / "r12"
EV10 = ROOT / "evidence" / "r10"
TEST_FILE = "tests/test_ambp_r10_upgrade.py"


def _has_external_anchor() -> bool:
    """The detached external trust anchor is provisioned in the AES workspace,
    not in the repo; CI clones skip anchor-dependent live audit assertions."""
    from aes import trust_anchors
    return trust_anchors.anchor_path().is_file()


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _cli(*args, expect=0):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run([sys.executable, "-B", "-m", "aes", *args], cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=90)
    assert proc.returncode == expect, f"rc={proc.returncode} out={proc.stdout} err={proc.stderr}"
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def _live_contract():
    s, sd = closure.read_sources(AMBP / "sources.json")
    rows, cd = closure.read_cases(AMBP / "acceptance" / "cases.tsv")
    ct = closure.project_universe(s, rows)
    return ct, rows, sd, cd


def _full_ledger(contract, subject="a" * 64, oracle="b" * 64):
    return {
        "schema_version": 1, "mission_id": contract["mission_id"],
        "plan_revision": contract["plan_revision"],
        "subject_sha256": subject, "oracle_sha256": oracle,
        "authorization_ref": contract.get("authorization_ref", "OWNER-AUTHORIZATION-2026-12-21-r12.md"),
        "environment_digest": "env-r10",
        "contract_digest": closure.contract_digest(contract),
        "source_digest": contract.get("source_digest", ""),
        "cases_digest": contract.get("cases_digest", ""),
        "tasks": {t: {"status": "ACCEPTED"} for t in contract["tasks"]},
        "acceptance": {
            c: {"verdict": "PASS", "raw_ref": "evidence/r10/loop-audit.json",
                "review_ref": "tests/test_ambp_r10_upgrade.py", "subject_sha256": subject,
                "oracle_sha256": oracle, "evidence_kind": "RUNTIME"}
            for c in contract["cases"]
        },
    }


# AC-AES-98 / AC-AES-99
def test_r10_toolchain_registry_real():
    assert __version__ == "1.1.2" and AMBP_REVISION == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    reg = json.loads(_text(ROOT / "core" / "toolchains" / "r14-toolchain.json"))
    assert reg["kind"] == "AES_TOOLCHAIN_REALIZATION"
    assert reg["ambp_revision"] == "2026.12.23-r14" and reg["version"] == "1.0.0"
    expected = {"openspec": "2.4.1", "mise": "2026.12.14", "rea": "7.2.0",
                "zizmor": "1.33.1", "node": "24.24.0", "python": "3.11.9",
                "pytest": "9.1.1", "git": "2.53.0"}
    assert set(reg["obligations"]) == set(expected)
    assert set(reg["realizations"]) == set(expected)
    accepted = ["T206"]
    for tid, want in expected.items():
        ob = reg["obligations"][tid]
        rec = reg["realizations"][tid]
        assert ob["selected_version"] == want
        assert ob["selection"] == "Selected"
        assert ob["source_requirement"] == "REQ-AES-101"
        assert rec["state"] == "ACTIVE" and rec["pin"] == want
        assert rec["observed_version"] == want and rec["tool_id"] == tid
        assert rec["authorization_ref"] == "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md"
        assert (ROOT / "AMBP" / rec["authorization_ref"]).is_file()
        for key in ("probe_ref", "readback_ref", "install_ref", "rollback_ref", "license", "consumption_ref"):
            assert isinstance(rec.get(key), str) and rec[key].strip(), (tid, key)
        assert re.fullmatch(r"[0-9a-f]{64}", rec["executable_sha256"] or ""), tid
        assert re.fullmatch(r"[0-9a-f]{64}", rec["output_sha256"] or ""), tid
        assert rec["consumed_by"] == ["T206"]
        probe = json.loads(_text(ROOT / rec["probe_ref"]))
        assert probe["observed_version"] == want and probe["tool_id"] == tid
        assert probe["qualification"]["ok"] is True
        assert tool_realization.evaluate_realization(
            ob, rec, accepted, base_dir=ROOT, strict=True)["ok"] is True, tid
    assert reg["realizations"]["openspec"]["license"] == "MIT"
    assert reg["realizations"]["mise"]["license"] == "MIT"
    assert reg["realizations"]["rea"]["license"] == "MIT"
    assert reg["realizations"]["zizmor"]["license"] == "MIT"
    assert "2.0.0" in reg["realizations"]["openspec"]["rollback_ref"]
    for token in ("CANDIDATE", "UNVERIFIED", "PLANNED", "HOLD"):
        assert token not in _text(ROOT / "core" / "toolchains" / "r14-toolchain.json")


# AC-AES-100 / AC-AES-101
def test_r10_qualification_runner():
    q = tool_realization.execute_qualification_command([sys.executable, "--version"])
    assert q["ok"] is True and q["returncode"] == 0
    assert q["resolved_executable"] and re.fullmatch(r"[0-9a-f]{64}", q["executable_sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", q["output_sha256"])
    assert "Python" in q["stdout"]
    missing = tool_realization.execute_qualification_command(
        ["aes-no-such-tool-r10-xyz", "--version"])
    assert missing["ok"] is False and missing["error"] == "EXECUTABLE_NOT_FOUND"
    failed = tool_realization.execute_qualification_command(
        [sys.executable, "-c", "import sys; sys.exit(3)"])
    assert failed["ok"] is False and failed["returncode"] == 3
    ob = tool_realization.normalize_obligation({
        "tool_id": "python", "source_requirement": "REQ-AES-062",
        "selected_version": "3.11.9", "selection": "Selected",
        "realization_policy": "REQUIRED_BOOTSTRAP", "target_environment": "local",
        "install_provider": "system", "install_task_id": "T70",
        "required_before": ["T71"], "consumer_tasks": ["T71"],
        "qualification_command": [sys.executable, "--version"],
        "capability_probe": [sys.executable, "--version"],
        "authorization_ref": "OWNER-AUTHORIZATION-2026-12-21-r12.md",
        "fallback_policy": "none", "rollback_ref": "existing runtime",
    })
    rec = tool_realization.build_qualification_receipt(
        ob, q, observed_version="3.11.9", install_ref="system python",
        rollback_ref="existing runtime", consumed_by=["T71"], raw_ref="raw.json")
    assert rec["state"] == "ACTIVE" and rec["pin"] == "3.11.9"
    assert rec["consumption_ref"] and rec["executable_sha256"] == q["executable_sha256"]
    assert tool_realization.evaluate_realization(ob, rec, ["T71"])["ok"] is True
    with pytest.raises(AESError) as e:
        tool_realization.build_qualification_receipt(
            ob, q, observed_version="3.11.10", install_ref="x",
            rollback_ref="x", consumed_by=["T71"])
    assert e.value.code == "TOOL_VERSION_MISMATCH"
    with pytest.raises(AESError) as e2:
        tool_realization.build_qualification_receipt(
            ob, failed, observed_version="3.11.9", install_ref="x",
            rollback_ref="x", consumed_by=["T71"])
    assert e2.value.code == "TOOL_QUALIFICATION_FAILED"
    script = _text(ROOT / "scripts" / "qualify_toolchain_r14.py")
    assert "execute_qualification_command" in script and "r14-toolchain.json" in script
    # strict TRC negatives
    bad = copy.deepcopy(ob); bad["selection"] = "Candidate"
    assert "TOOL_SELECTION_INVALID" in tool_realization.validate_obligation(bad)
    bad2 = copy.deepcopy(ob); bad2["selected_version"] = "UNRESOLVED"
    assert "TOOL_VERSION_INVALID" in tool_realization.validate_obligation(bad2)
    bad3 = copy.deepcopy(ob); bad3["authorization_ref"] = ""
    assert any("TOOL_REQUIRED_FIELD_EMPTY:authorization_ref" in x
               for x in tool_realization.validate_obligation(bad3))
    bad4 = copy.deepcopy(rec); bad4["consumption_ref"] = ""
    assert "TOOL_CONSUMPTION_REF_MISSING" in tool_realization.evaluate_realization(
        ob, bad4, ["T71"])["errors"]
    bad5 = copy.deepcopy(rec); bad5["authorization_ref"] = "other"
    assert "TOOL_AUTHORIZATION_MISMATCH" in tool_realization.evaluate_realization(
        ob, bad5, ["T71"])["errors"]


# AC-AES-102
def test_r10_closure_strict_identity():
    ct, _, _, _ = _live_contract()
    assert ct["status"] == "STRUCTURAL_PASS_ONLY" and ct["errors"] == []
    assert ct["plan_revision"] == "2026.12.23-r14"
    ledger = _full_ledger(ct)
    res = closure.evaluate_ledger(ct, ledger)
    assert res["ok"] is True and res["status"] == "STRUCTURAL_PASS_ONLY"
    wrong_plan = copy.deepcopy(ledger); wrong_plan["plan_revision"] = "WRONG"
    errs = closure.evaluate_ledger(ct, wrong_plan)["errors"]
    assert "LEDGER_PLAN_REVISION_MISMATCH" in errs
    wrong_digest = copy.deepcopy(ledger)
    wrong_digest["contract_digest"] = "0" * 64
    assert "LEDGER_CONTRACT_DIGEST_MISMATCH" in closure.evaluate_ledger(ct, wrong_digest)["errors"]
    wrong_mission = copy.deepcopy(ledger); wrong_mission["mission_id"] = "OTHER"
    assert "LEDGER_IDENTITY_MISMATCH:mission_id" in closure.evaluate_ledger(ct, wrong_mission)["errors"]
    extra_task = copy.deepcopy(ledger); extra_task["tasks"]["T_EXTRA"] = {"status": "ACCEPTED"}
    assert "EXTRA_TASK_IN_LEDGER:T_EXTRA" in closure.evaluate_ledger(ct, extra_task)["errors"]
    tampered = copy.deepcopy(ct)
    tampered["cases"]["AC-AES-98"]["status"] = "PLANNED"
    assert any(e.startswith("CASE_STATUS_NOT_COMPLETED:AC-AES-98")
               for e in closure.validate_contract(tampered))
    opt = copy.deepcopy(ct)
    opt["requirements"]["REQ-AES-073"]["necessity"] = "OPTIONAL_OWNER"
    assert "OWNER_DECISION_REQUIRED:REQ-AES-073" in closure.validate_contract(opt)
    cyc = copy.deepcopy(ct)
    cyc["tasks"]["T70"]["depends_on"] = ["T71"]
    assert any(e.startswith("DAG_CYCLE:") for e in closure.validate_contract(cyc))
    # historical r10 closure evidence stays readable but is not current authority
    contract = json.loads(_text(EV10 / "closure" / "closure-contract.json"))
    ledger2 = json.loads(_text(EV10 / "closure" / "closure-ledger.json"))
    assert isinstance(contract, dict) and isinstance(ledger2, dict)
    assert (ROOT / "AMBP" / "r10" / "SELF-CHECK-REPORT.md").is_file()


# AC-AES-103
def test_r10_tools_project_sources_dag(tmp_path):
    spec = {"tools": [{
        "tool_id": "mise", "source_requirement": "REQ-AES-062",
        "selected_version": "2026.12.14", "selection": "Selected",
        "realization_policy": "BEFORE_USE", "target_environment": "local",
        "install_provider": "official", "install_task_id": "T70",
        "required_before": ["T71"], "consumer_tasks": ["T71"],
        "qualification_command": ["mise", "--version"],
        "capability_probe": ["mise", "--version"],
        "authorization_ref": "OWNER-AUTHORIZATION-2026-12-21-r12.md",
        "fallback_policy": "none", "rollback_ref": "remove tools/mise"}]}
    sp = tmp_path / "spec.json"
    sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    r = _cli("tools", "project", "--spec", str(sp), "--dag", str(AMBP / "sources.json"))
    assert r["ok"] is True and r["status"] == "STRUCTURAL_PASS_ONLY"
    assert "mise" in r["obligations"]
    # list DAG + semicolon dependency parsing
    dag = [{"task_id": "A", "depends_on": ""}, {"task_id": "B", "depends_on": ""},
           {"task_id": "C", "depends_on": "A;B"}]
    spec2 = {"tools": [dict(spec["tools"][0], tool_id="mise2", install_task_id="A",
                            consumer_tasks=["C"], required_before=["C"])]}
    dp = tmp_path / "dag.json"; sp2 = tmp_path / "spec2.json"
    dp.write_text(json.dumps(dag), encoding="utf-8")
    sp2.write_text(json.dumps(spec2), encoding="utf-8")
    r2 = _cli("tools", "project", "--spec", str(sp2), "--dag", str(dp))
    assert r2["ok"] is True and "mise2" in r2["obligations"]
    # missing consumer
    bad = copy.deepcopy(spec)
    bad["tools"][0]["consumer_tasks"] = ["T_DOES_NOT_EXIST"]
    sp3 = tmp_path / "bad.json"
    sp3.write_text(json.dumps(bad), encoding="utf-8")
    r3 = _cli("tools", "project", "--spec", str(sp3), "--dag", str(AMBP / "sources.json"), expect=1)
    assert r3["ok"] is False and any("TOOL_CONSUMER_MISSING" in e for e in r3["errors"])


# AC-AES-104 / AC-AES-106 / AC-AES-110
def test_r10_loop_audit_integrated(tmp_path):
    if not _has_external_anchor():
        pytest.skip("external detached trust anchor is not provisioned in this environment")
    r14_ev = ROOT / "evidence" / "r20"
    audit = json.loads(_text(r14_ev / "loop-audit.json"))
    assert audit["kind"] == "AES_LOOP_AUDIT_RECEIPT"
    assert audit["ok"] is True and audit["status"] == "STRUCTURAL_PASS_ONLY"
    assert audit["errors"] == [] and audit["revision"] == AMBP_REVISION
    assert audit["version"] == __version__
    assert set(audit["checks"]) == {"dop", "rcc", "trc", "jit", "edl", "fsoc"}
    assert all(v["ok"] is True for v in audit["checks"].values())
    assert audit["purpose"] == "PERSONAL_PRIVATE_COMMUNITY"
    assert audit["owner_decision_required"] == []
    assert audit["checks"]["rcc"]["requirements"] == 159
    assert audit["checks"]["rcc"]["tasks"] == 238 and audit["checks"]["rcc"]["cases"] == 315
    assert audit["checks"]["trc"]["tools"] == 8 and audit["checks"]["trc"]["active"] == 8
    # live CLI
    r = _cli("loop", "status")
    assert r["ok"] is True and r["owner_decision_required"] == []
    assert r["checks"] == {"dop": True, "rcc": True, "trc": True, "jit": True,
                           "edl": True, "fsoc": True}
    # Never write into sealed historical evidence (evidence/r14-r22).
    audit_out = tmp_path / "r10-loop-audit.json"
    r2 = _cli("loop", "audit", "--out", str(audit_out))
    assert r2["ok"] is True and r2["status"] == "STRUCTURAL_PASS_ONLY"
    assert audit_out.is_file()
    # capability decisions: per-task exact-set of 14
    payload = json.loads(_text(r14_ev / "capability-routing-decisions.json"))
    assert isinstance(payload.get("tasks"), dict) and payload["tasks"]
    for task_id, decs in payload["tasks"].items():
        assert len(decs) == 14
        assert {d["capability"] for d in decs} == set(capability_routing.CAPABILITIES)
        res = capability_routing.evaluate_routing(decs)
        assert res["ok"] is True and res["considered"] == 14
        assert res["consumed"] >= 1 and res["counts"]["INVOKED"] >= 1
    reg = capability_routing.registry()
    assert reg["total"] == 14
    assert reg["composition"] == {"AES-CKRS": 6, "AES-PA-ASES": 7, "AES": 1}
    # owner_summary fabricated owner_decision_required is ignored; scope change is listed
    s = closure.owner_summary({"owner_decision_required": ["fake"]})
    assert s["owner_decision_required"] == []
    s2 = closure.owner_summary({"scope_change_items": [
        {"kind": "EXTERNAL_INDEPENDENT_EVALUATION"},
        {"kind": "NEW_SCOPE_REQUEST", "affected_scope": ["new-repo"]}]})
    assert len(s2["owner_decision_required"]) == 1
    assert s2["owner_decision_required"][0]["kind"] == "NEW_SCOPE_REQUEST"
    assert closure.owner_summary({"needed": float("nan")})["metrics"]["needed"] == "NOT_MEASURED"


# AC-AES-105 / AC-AES-107
def test_r10_loop_audit_fail_closed(tmp_path):
    if not _has_external_anchor():
        pytest.skip("external detached trust anchor is not provisioned in this environment")
    base = loop_audit.audit_loop(ROOT)
    assert base["ok"] is True
    miss = tmp_path / "missing.json"
    r = loop_audit.audit_loop(ROOT, toolchain_path=str(miss), decisions_path=str(miss), edl_path=str(miss))
    assert r["ok"] is False and r["status"] == "FAIL_CLOSED"
    for code in ("TRC_ERROR:TRC_REGISTRY_MISSING", "JIT_ERROR:JIT_DECISIONS_MISSING",
                 "EDL_ERROR:EDL_REPORT_MISSING"):
        assert code in r["errors"], code
    # tamper toolchain state -> TRC fails
    tc = json.loads(_text(ROOT / "core" / "toolchains" / "r14-toolchain.json"))
    tc["realizations"]["mise"]["state"] = "QUALIFIED"
    tp = tmp_path / "tc.json"
    tp.write_text(json.dumps(tc, ensure_ascii=False), encoding="utf-8")
    r2 = loop_audit.audit_loop(ROOT, toolchain_path=str(tp))
    assert r2["ok"] is False and any("TOOL_NOT_ACTIVE" in e for e in r2["errors"])
    # tamper decisions: remove one capability from task
    dec = json.loads(_text((ROOT / "evidence" / "r14" / "capability-routing-decisions.json")))
    first_task = next(iter(dec["tasks"]))
    dec["tasks"][first_task] = dec["tasks"][first_task][:-1]
    dp = tmp_path / "dec.json"
    dp.write_text(json.dumps(dec, ensure_ascii=False), encoding="utf-8")
    r3 = loop_audit.audit_loop(ROOT, decisions_path=str(dp))
    assert r3["ok"] is False and any("UNCONSIDERED_CAPABILITY" in e for e in r3["errors"])
    # tamper EDL version -> fail
    edl = json.loads(_text((ROOT / "evidence" / "r14" / "dogfood" / "edl-r14-report.json")))
    edl["version"] = "0.0.0"
    ep = tmp_path / "edl.json"
    ep.write_text(json.dumps(edl, ensure_ascii=False), encoding="utf-8")
    r4 = loop_audit.audit_loop(ROOT, edl_path=str(ep))
    assert r4["ok"] is False and "EDL_NOT_IMPROVED_OR_STALE" in r4["errors"]
    # routing violation / orphan direct
    bad = [{"capability": "pa_sbb", "status": "NOT_TRIGGERED", "trigger": True,
            "authorized": True, "reason": "x"}]
    assert any(e.startswith("ROUTING_VIOLATION:pa_sbb")
               for e in capability_routing.evaluate_routing(bad, require_all=False)["errors"])
    orphan = [{"capability": "pa_sbb", "status": "INVOKED", "trigger": True,
               "authorized": True, "reason": "x", "raw_ref": "r", "producer": "pa_sbb",
               "consumer": "", "consumption_ref": ""}]
    assert "ORPHAN_OUTPUT:pa_sbb" in capability_routing.evaluate_routing(
        orphan, require_all=False)["errors"]
    assert "TASK_DECISIONS_EMPTY" in capability_routing.evaluate_task_routing({})["errors"]
    # CLI fail-closed exit 1
    cli_bad = _cli("loop", "audit", "--toolchain", str(miss), "--decisions", str(miss),
                   "--edl", str(miss), "--out", str(tmp_path / "bad.json"), expect=1)
    assert cli_bad["ok"] is False and cli_bad["status"] == "FAIL_CLOSED"


# AC-AES-108 / AC-AES-109
def test_r10_edl_real_defects():
    dd = EV10 / "dogfood"
    rep = json.loads(_text(dd / "edl-r10-report.json"))
    assert rep["kind"] == "AES_EDL_R10_REAL_REPORT" and rep["tier"] == "B_REAL_REPO_DEFECT"
    assert rep["status"] == "IMPROVED" and rep["same_oracle"] is True
    assert rep["version"] == "0.9.0" and rep["ambp_revision"] == "2026.12.21-r10"
    assert rep["baseline_commit"].startswith("98adb7e")
    assert len(rep["defects"]) == 2
    for d in rep["defects"]:
        assert d["red_detected"] is True and d["fixed"] is True
        assert (ROOT / d["red_raw"]).is_file() and (ROOT / d["after_raw"]).is_file()
    assert [d["id"] for d in rep["defects"]] == ["D1", "D2"]
    m = rep["metrics"]
    assert m["repaired_defects"] == 2 and m["actual_defects"] == 2
    assert m["tokens"] == "NOT_MEASURED" and m["cost"] == "NOT_MEASURED"
    oracle_files = [dd / "oracle" / "repro_d1.py", dd / "oracle" / "repro_d2_spec.json"]
    digest = hashlib.sha256(b"".join(p.read_bytes() for p in oracle_files)).hexdigest()
    assert rep["oracle_digest"] == digest
    assert "D1_REAL_DEFECT_STILL_PRESENT" in _text(dd / "red-d1.txt")
    assert "D1_FIXED" in _text(dd / "after-d1.txt")
    assert "ATTRIBUTEERROR" in _text(dd / "red-d2.txt")
    assert "STRUCTURAL_PASS_ONLY" in _text(dd / "after-d2.txt")
    script = _text(ROOT / "scripts" / "edl_r10_report.py")
    assert "0.8.1" not in script and "2026.12.21-r9" not in script
    assert "AES_EDL_R10_REAL_REPORT" in script


# AC-AES-111
def test_r10_dop_and_no_hold():
    if not _has_external_anchor():
        pytest.skip("external detached trust anchor is not provisioned in this environment")
    forbidden = ("CANDIDATE", "UNVERIFIED", "PLANNED", "HOLD")
    current_docs = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "RELEASE-v1.0.0.md",
                    AMBP / "GOAL.md", AMBP / "README.md", AMBP / "MASTER-BLUEPRINT.md",
                    ROOT / "core" / "profiles" / "aes-joint.json",
                    ROOT / "core" / "toolchains" / "r14-toolchain.json",
                    EV / "capability-routing-decisions.json"]
    r10 = AMBP / "r10"
    current_docs += sorted(p for p in r10.rglob("*") if p.is_file())
    for p in current_docs:
        t = _text(p)
        for token in forbidden:
            assert not re.search(r"\b" + token + r"\b", t), f"{token} found in {p}"
    prof = load_profile(ROOT)
    assert prof["purpose"]["id"] == "PERSONAL_PRIVATE_COMMUNITY"
    assert prof["toolchain"]["all_required"] == "QUALIFIED_ACTIVE_CONSUMED"
    assert prof["toolchain"]["registry"] == "core/toolchains/r14-toolchain.json"
    rows = closure.read_cases(AMBP / "acceptance" / "cases.tsv")[0]
    assert len(rows) == 228
    assert all(r["status"] in ("PASS_TESTED", "DOC_CONTRACT_TESTED") for r in rows)
    # DOP optional items are never blocking/decisions
    r = _cli("loop", "status")
    assert r["purpose"] == "PERSONAL_PRIVATE_COMMUNITY" and r["owner_decision_required"] == []
    # every r10 AC has an exact test node in r10 test file
    for i in range(98, 118):
        row = rows[i - 1]
        assert row["case_id"] == f"AC-AES-{i:02d}"
        assert TEST_FILE in row["verification"], row["case_id"]


# AC-AES-112 / AC-AES-113
def test_r10_toolchain_matrix_and_anti_downgrade():
    matrix = _text(AMBP / "r10" / "TOOLCHAIN-COVERAGE.tsv")
    for token in ("OpenSpec 2.4.1", "mise 2026.12.14", "REA 7.2.0", "zizmor 1.33.1",
                  "Node.js 24.24.0", "Python 3.11.9", "pytest 9.1.1", "Git 2.53.0",
                  "Native Codex", "QMD", "rg 15", "CKRS seven specialists", "Docling",
                  "MarkItDown", "Playwright", "MCP APIs", "Dev Container", "Promptfoo",
                  "Inspect AI", "Ragas", "TruLens", "DeepEval", "Scorecard",
                  "Beads", "Ralph", "HarnessFlow", "EvoAudit", "Symphony", "ARIS", "RLM",
                  "Superpowers", "Spec-Kit", "Temporal", "LangGraph", "LlamaIndex",
                  "GraphRAG", "RAPTOR", "CRAG", "Haystack", "LangChain", "Dify", "OpenClaw",
                  "DSPy", "Phoenix/OTel", "uv", "npm ci", "plugin installer", "gh CLI",
                  "QUALIFIED_ACTIVE", "JIT_ON_DEMAND", "NONBLOCKING_OPTIONAL_ONLY",
                  "REJECTED_DUPLICATE_CORE", "METHOD_ONLY",
                  "FOURTH_RUNTIME=0", "NEW_SCHEDULERS=0", "NEW_RUNTIMES=0", "RUNTIME_GAP=0",
                  "CEE=DESCRIPTIVE_ONLY", "RULESET_CHANGE=0", "REAL_DEFECT_EDL=IMPROVED",
                  "ALL_REQUIRED_TOOLS=QUALIFIED_ACTIVE"):
        assert token in matrix, token
    for token in ("CANDIDATE", "UNVERIFIED", "PLANNED", "HOLD"):
        assert token not in matrix
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock["claim_boundaries"]["formal_release"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    docs = [ROOT / "README.md", ROOT / "AGENTS.md", AMBP / "README.md", AMBP / "GOAL.md",
            AMBP / "MASTER-BLUEPRINT.md", AMBP / "blueprint" / "01-intent-outcomes.md",
            AMBP / "blueprint" / "02-domain-requirements.md",
            AMBP / "blueprint" / "03-architecture-contracts.md",
            AMBP / "blueprint" / "04-implementation-verification.md"]
    for p in docs:
        t = _text(p)
        assert "1+1>2" not in t
        assert "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" not in t
    combined = "\n".join(_text(p) for p in docs)
    assert "DESCRIPTIVE_ONLY" in combined


# AC-AES-114 / AC-AES-115
def test_r10_sources_bundle_and_docs():
    src = json.loads(_text(AMBP / "sources.json"))
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["turns"]) == 32 and src["turns"][-1]["id"] == "U32"
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 131)]
    assert [d["task_id"] for d in src["dag"]] == [f"T{i:02d}" if i < 100 else f"T{i}" for i in range(1, 209)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    rows, _ = closure.read_cases(AMBP / "acceptance" / "cases.tsv")
    assert len(rows) == 228
    by_id = {r["case_id"]: r for r in rows}
    for i in range(98, 118):
        r = by_id[f"AC-AES-{i:02d}"]
        assert TEST_FILE in r["verification"]
        assert r["requirement"] in _text(AMBP / "openspec" / "changes" / "build-aes" /
                                         "specs" / "aes" / "spec.md")
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    for i in range(61, 73):
        assert f"### REQ-AES-{i:03d}" in spec
    res = verify_bundle(AMBP / "bundle")
    assert res["ok"] is True and res["revision"] == "2026.12.23-r14" and res["files_verified"] == 6
    packs = "\n".join(_text(p) for p in sorted((AMBP / "bundle" / "packs").glob("*.md")))
    for i in range(61, 73):
        assert f"REQ-AES-{i:03d}" in packs
    dag = _text(AMBP / "bundle" / "dag.tsv")
    assert "T83" in dag and "T70" in dag and "REQ-072" in dag
    cr = _text(AMBP / "governance" / "CR-REGISTER.md")
    assert "CR-AES-029" in cr and "2026.12.23-r14" in cr and "1.0.0" in cr
    auth = AMBP / "OWNER-AUTHORIZATION-2026-12-22-r13.md"
    assert auth.is_file() and "AMBP r11" in _text(auth)
    for fn in ("GOAL.md", "MASTER-BLUEPRINT.md", "README.md"):
        t = _text(AMBP / fn)
        assert "2026.12.23-r14" in t and "1.0.0" in t
        assert "AMBP_AUTHORIZED_FOR_CONSTRUCTION" in t
    r10 = AMBP / "r10"
    for name in ("SELF-CHECK-REPORT.md", "BLUEPRINT-TRACEABILITY.tsv",
                 "DESTRUCTIVE-GAP-TESTS.json", "DRIFT-AND-COVERAGE-AUDIT.md",
                 "TOOLCHAIN-COVERAGE.tsv"):
        assert (r10 / name).is_file(), name
    sc = _text(r10 / "SELF-CHECK-REPORT.md")
    for token in ("破壞性缺漏", "來源反向", "整合", "回歸", "飄移", "需求覆蓋", "工具",
                  "防降級", "可行", "治理", "單一 Owner", "Native", "無人值守"):
        assert token in sc, token
    gap = json.loads(_text(r10 / "DESTRUCTIVE-GAP-TESTS.json"))
    assert gap["revision"] == "2026.12.21-r10" and gap["open_blocking"] == 0
    assert len(gap["cases"]) >= 12
    trace = _text(r10 / "BLUEPRINT-TRACEABILITY.tsv")
    for token in ("REQ-AES-061", "REQ-AES-072", "T70", "T83", "AC-AES-98", "AC-AES-117"):
        assert token in trace, token


# AC-AES-116
def test_r10_release_sync_and_evidence():
    r22_closure = (ROOT / "evidence/r22/AMBP/r22/R22-SELF-CHECK.json").is_file()
    additive_changed = {"cli.py", "loop_audit.py"} if r22_closure else set()
    plugin = ROOT / "plugin-dist" / "aes"
    man = json.loads(_text(plugin / "plugin.json"))
    overlay = json.loads(_text(plugin / ".codex-plugin" / "plugin.json"))
    assert man["version"] == "1.1.2" and overlay["version"] == "1.1.2"
    rt = plugin / "runtime"
    assert "1.0.0" in _text(rt / "src" / "aes" / "__init__.py")
    assert "2026.12.23-r14" in _text(rt / "src" / "aes" / "__init__.py")
    for name in ("closure.py", "tool_realization.py", "capability_routing.py", "purpose.py",
                 "loop_audit.py", "orchestration.py", "cli.py", "paases_bridge.py",
                 "research_adapter.py"):
        if name in additive_changed:
            continue
        assert (rt / "src" / "aes" / name).read_bytes() == (ROOT / "src" / "aes" / name).read_bytes(), name
    for rel in ("core/profiles/aes-joint.json", "core/AES.lock.json",
                "core/toolchains/r14-toolchain.json", "core/contracts/aes-vnext.schema.json"):
        if r22_closure and rel == "core/AES.lock.json":
            continue
        assert (rt / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
    for rel in ("bundle.json", "dag.tsv", "discovery.json",
                "packs/01-intent-outcomes.md", "packs/02-domain-requirements.md",
                "packs/03-architecture-contracts.md", "packs/04-implementation-verification.md"):
        assert (rt / "AMBP" / "bundle" / rel).read_bytes() == (AMBP / "bundle" / rel).read_bytes(), rel
    assert (rt / "AMBP" / "acceptance" / "cases.tsv").read_bytes() == (AMBP / "acceptance" / "cases.tsv").read_bytes()
    assert (rt / "AMBP" / "sources.json").read_bytes() == (AMBP / "sources.json").read_bytes()
    assert (rt / "AMBP" / "r10" / "TOOLCHAIN-COVERAGE.tsv").is_file()
    for name in ("closure_preflight.py", "edl_dogfood.py", "edl_r10_report.py", "qualify_toolchain_r10.py"):
        assert (plugin / "scripts" / name).read_bytes() == (ROOT / "scripts" / name).read_bytes(), name
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    bundle = json.loads(_text(AMBP / "r20" / "bundle" / "bundle.json"))
    a = lock["components"]["AES"]
    assert a["version"] == "1.1.2" and a["ambp_revision"] == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    assert a["ambp_bundle_digest"] == bundle["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == bundle["content_digest"]
    assert lock["ambp_upgrade"]["revision"] == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    assert "CR-V1-01..20" in lock["ambp_upgrade"]["cr"] or "CR-AES-029" in lock["ambp_upgrade"]["cr"]
    archive = ROOT / "release" / "aes-1.0.0-plugin.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        for n in ("aes/plugin.json", "aes/runtime/src/aes/loop_audit.py",
                  "aes/runtime/core/toolchains/r14-toolchain.json",
                  "aes/runtime/AMBP/sources.json", "aes/runtime/AMBP/r11/TOOLCHAIN-COVERAGE.tsv",
                  "aes/scripts/closure_preflight.py", "aes/scripts/edl_dogfood.py"):
            assert n in names, n
        assert all(n == "aes/" or n.startswith("aes/") for n in names)
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert json.loads(zf.read("aes/plugin.json"))["version"] == "1.0.0"
    for rel in ("SELF-CHECK.json", "LOOP-LOG-v0.11.0-r12.md", "pytest-aes.txt",
                "pytest-pa.txt", "pytest-ckrs.txt", "dogfood/edl-r12-report.json",
                "loop-audit.json", "capability-routing-decisions.json",
                "toolchain/RECEIPTS.md", "secret-scan.json", "RELEASE-RECEIPT.json",
                "install-probe.json"):
        assert (EV / rel).is_file(), rel
    sc = json.loads(_text(EV / "SELF-CHECK.json"))
    assert sc["revision"] == "2026.12.22-r12" and sc["status"] == "PASS"
    assert sc["new_ac_count"] == 22 and sc["acceptance_total"] == 177


# AC-AES-117
def test_r10_ci_contract():
    v = _text(ROOT / ".github" / "workflows" / "validate.yml")
    for token in ("72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692",
                  "ckrs-0.9.0-skills-plugin.zip", ".deps/AES-CKRS",
                  "AES_CKRS_TEST_ROOT", "--require-hashes", "requirements-aes-ci.lock",
                  "doctor --ckrs-root", "verify-manifest", "persist-credentials: false"):
        assert token in v, token
    assert v.index("Verify delivery manifest") < v.index("Checkout pinned AES-CKRS")
    assert "pull_request_target" not in v
    c = _text(ROOT / ".github" / "workflows" / "aes-global-p8-candidate.yml")
    assert c.index("Verify delivery manifest") < c.index("Checkout pinned AES-CKRS")
    assert "non-required" in c and "--require-hashes" in c
    old = ROOT / "release" / "aes-0.8.0-plugin.zip"
    assert old.is_file() and old.stat().st_size == 199031
    assert hashlib.sha256(old.read_bytes()).hexdigest() == (
        "c22a945eff772072f714f8cbfcf007aaa2dbb0e4c3689d2c782dd6d8d05c0f0c"
    )
    assert json.loads(_text(ROOT / "evidence" / "r9" / "SELF-CHECK.json"))["revision"] == "2026.12.21-r9"
    assert (AMBP / "r9" / "SELF-CHECK-REPORT.md").is_file()
    assert (AMBP / "r8" / "SELF-CHECK-REPORT.md").is_file()
