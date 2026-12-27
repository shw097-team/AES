"""AMBP r9 / AES 0.9.0 FSC-2026.12.21-r1 upgrade tests (AMBP REQ-AES-049..060)."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import aes
from aes import AMBP_REVISION, __version__, capability_routing, closure, purpose
from aes import tool_realization
from aes.orchestration import AESError, load_profile, probe_host
from aes.paases_bridge import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
AMBP = ROOT / "AMBP"
TEST_FILE = "tests/test_ambp_r9_upgrade.py"


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _sources():
    return closure.read_sources(AMBP / "sources.json")


def _cases():
    return closure.read_cases(AMBP / "acceptance" / "cases.tsv")


def _cli(*args, expect=0):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, "-B", "-m", "aes", *args], cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=90)
    assert proc.returncode == expect, f"rc={proc.returncode} out={proc.stdout} err={proc.stderr}"
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def _full_ledger(contract):
    return {
        "schema_version": 1, "mission_id": "AES", "plan_revision": contract.get("plan_revision", "2026.12.23-r14"),
        "subject_sha256": "a" * 64, "oracle_sha256": "b" * 64,
        "authorization_ref": contract.get("authorization_ref", ""),
        "environment_digest": "env-r10",
        "contract_digest": closure.contract_digest(contract),
        "source_digest": contract.get("source_digest", ""),
        "cases_digest": contract.get("cases_digest", ""),
        "tasks": {t: {"status": "ACCEPTED"} for t in contract["tasks"]},
        "acceptance": {
            c: {"verdict": "PASS", "raw_ref": f"evidence/r10/{c}.json",
                "review_ref": f"review/{c}.json", "subject_sha256": "a" * 64,
                "oracle_sha256": "b" * 64, "evidence_kind": "RUNTIME"}
            for c in contract["cases"]
        },
    }


# AC-AES-78
def test_r9_identity_profile_and_purpose(tmp_path):
    assert __version__ == "1.1.2" and AMBP_REVISION == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    prof = load_profile(ROOT)
    assert prof["product_version"] == "1.1.2"
    assert prof["ambp_revision"] == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    assert prof["runtime"] == "V112_FULLSTACK_R20_CKRS_0_9_0_PROMOTION_LOCAL_TESTED"
    assert prof["purpose"]["id"] == "PERSONAL_PRIVATE_COMMUNITY"
    assert prof["nonblocking"] == ["OWNER_WORK_LICENSE_SELECTION",
                                   "EXTERNAL_INDEPENDENT_EVALUATION", "J5_HOST_SIGNATURE"]
    assert prof["capability_routing"]["registry_size"] == 14
    assert prof["capability_routing"]["statuses"] == list(capability_routing.STATUSES)
    assert len(prof["tool_realization"]["policies"]) == 7
    assert prof["closure"]["contract"] == "AES_RCC_CLOSURE_CONTRACT"
    assert prof["claim_status"]["formal_release"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    base = json.loads(_text(ROOT / "core" / "profiles" / "aes-joint.json"))
    for name, mutate in (
        ("bad-purpose", lambda d: d["purpose"].__setitem__("id", "ENTERPRISE")),
        ("bad-nonblocking", lambda d: d["nonblocking"].append("EXTRA")),
        ("bad-routing", lambda d: d["capability_routing"].__setitem__("registry_size", 3)),
        ("bad-tool", lambda d: d["tool_realization"].__setitem__("sbb_side_effect_free", False)),
        ("bad-closure", lambda d: d["closure"].__setitem__("claim_ceiling", "FORMAL")),
    ):
        d = copy.deepcopy(base)
        mutate(d)
        root = tmp_path / name
        (root / "core" / "profiles").mkdir(parents=True)
        (root / "core" / "profiles" / "aes-joint.json").write_text(
            json.dumps(d, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(AESError) as e:
            load_profile(root)
        assert e.value.code == "PROFILE_INVALID", name


# AC-AES-79
def test_r9_governance_routes_nonblocking_and_safety():
    for kind in purpose.NONBLOCKING_DEFAULT:
        r = purpose.governance_route({"kind": kind, "purpose": purpose.PURPOSE_PERSONAL})
        assert r["disposition"] == "ADVISORY_NONBLOCKING" and r["blocks"] == []
    for kind in ("SAFETY", "SECRET", "UNAPPROVED_PUBLIC_RELEASE",
                 "IRREVERSIBLE_EFFECT", "UNAUTHORIZED_SCOPE", "THIRD_PARTY_LICENSE_RISK"):
        r = purpose.governance_route({"kind": kind, "affected_scope": ["op-1"]})
        assert r["disposition"] == "BLOCK_AFFECTED_SCOPE" and r["blocks"] == ["op-1"]
    assert purpose.governance_route({"kind": "MISSING_REQUIRED_TOOL"})["disposition"] == "REPAIR_INTERNAL"
    assert purpose.governance_route({"kind": "HOST_CAPABILITY_ABSENT"})["disposition"] == "DEGRADE_SCOPED_LIMITED"
    assert purpose.governance_route({"kind": "QUALIFICATION_PENDING"})["disposition"] == "NONBLOCKING_WITH_FACT_RETAINED"
    assert purpose.governance_route({"kind": "SOMETHING_NEW"})["disposition"] == "OWNER_DECISION_IF_SCOPE_CHANGES"
    assert purpose.governance_route("bad")["ok"] is False
    # nonblocking only applies to the owner's personal purpose
    r = purpose.governance_route({"kind": "J5_HOST_SIGNATURE", "purpose": "PUBLIC_ENTERPRISE"})
    assert r["disposition"] == "OWNER_DECISION_IF_SCOPE_CHANGES"


# AC-AES-80
def test_r9_closure_projection_and_lineage():
    sources, sdig = _sources()
    cases, cdig = _cases()
    ct = closure.project_universe(sources, cases)
    assert ct["status"] == "STRUCTURAL_PASS_ONLY" and ct["errors"] == []
    assert len(ct["requirements"]) == 130 and len(ct["tasks"]) == 208 and len(ct["cases"]) == 228
    assert ct["requirements"]["REQ-AES-001"]["cohort"] == "inherited_baseline"
    assert ct["requirements"]["REQ-AES-001"]["disposition"] == "VERIFIED_SAME_OUTCOME"
    for num in range(1, 107):
        r = ct["requirements"][f"REQ-AES-{num:03d}"]
        assert r["cohort"] == "inherited_baseline" and r["disposition"] == "VERIFIED_SAME_OUTCOME"
    for num in range(107, 131):
        r = ct["requirements"][f"REQ-AES-{num:03d}"]
        assert r["cohort"] == "active" and r["disposition"] == "CARRIED_OPEN"
        assert r["tasks"] and r["cases"], num
    assert "T52" in ct["requirements"]["REQ-AES-049"]["tasks"]
    assert "AC-AES-94" in ct["requirements"]["REQ-AES-060"]["cases"]
    # negative: missing case -> orphan case; missing dependency; deferred without decision
    bad = copy.deepcopy(ct)
    bad["requirements"]["REQ-AES-107"]["cases"] = []
    errs = closure.validate_contract(bad)
    assert any(e.startswith("REQ_ORPHAN_CASE:REQ-AES-107") for e in errs)
    bad2 = copy.deepcopy(ct)
    bad2["tasks"]["T52"]["depends_on"].append("T_DOES_NOT_EXIST")
    assert any(e.startswith("DAG_DEP_MISSING:T52") for e in closure.validate_contract(bad2))
    bad3 = copy.deepcopy(ct)
    bad3["requirements"]["REQ-AES-094"]["disposition"] = "DEFERRED_OWNER"
    err3 = closure.validate_contract(bad3)
    assert any("REMAINING_REQUIRED_OUTCOME" in e for e in err3)
    # cycle detection in projection
    cyc = copy.deepcopy(sources)
    for row in cyc["dag"]:
        if row["task_id"] == "T52":
            row["depends_on"] = "T69"
    cyc_ct = closure.project_universe(cyc, cases)
    assert any(e.startswith("DAG_CYCLE:") for e in cyc_ct["errors"])
    assert cyc_ct["status"] == "FAIL_CLOSED"
    # orphan case requirement
    orphan = copy.deepcopy(cases)
    orphan.append({"case_id": "AC-AES-999", "phase": "X", "requirement": "REQ-AES-999",
                   "expected": "x", "verification": "x", "status": "PASS_TESTED"})
    oct_ = closure.project_universe(sources, orphan)
    assert "CASE_ORPHAN_REQ:REQ-AES-999" in oct_["errors"]


# AC-AES-81
def test_r9_closure_cli_and_fail_closed(tmp_path):
    sources, _ = _sources()
    cases, _ = _cases()
    ct = closure.project_universe(sources, cases)
    ledger = _full_ledger(ct)
    res = closure.evaluate_ledger(ct, ledger)
    assert res["ok"] is True and res["status"] == "STRUCTURAL_PASS_ONLY"
    stale = copy.deepcopy(ledger)
    first = next(iter(stale["acceptance"]))
    stale["acceptance"][first]["subject_sha256"] = "c" * 64
    assert any(e.startswith("CASE_STALE_SUBJECT") for e in closure.evaluate_ledger(ct, stale)["errors"])
    bad_dep = copy.deepcopy(ledger)
    bad_dep["tasks"]["T52"]["status"] = "IN_PROGRESS"
    errs = closure.evaluate_ledger(ct, bad_dep)["errors"]
    assert any(e == "UNMET_DEPENDENCY:T54:T52" for e in errs)
    no_raw = copy.deepcopy(ledger)
    no_raw["acceptance"][first]["raw_ref"] = ""
    assert any(e.startswith("CASE_EVIDENCE_MISSING") for e in closure.evaluate_ledger(ct, no_raw)["errors"])
    extra = copy.deepcopy(ledger)
    extra["acceptance"]["AC-AES-999"] = dict(extra["acceptance"][first])
    assert "UNEXPECTED_CASE:AC-AES-999" in closure.evaluate_ledger(ct, extra)["errors"]
    missing_identity = copy.deepcopy(ledger)
    missing_identity["subject_sha256"] = ""
    assert any(e.startswith("LEDGER_IDENTITY_MISSING:subject_sha256")
               for e in closure.evaluate_ledger(ct, missing_identity)["errors"])
    # CLI roundtrip
    out = tmp_path / "contract.json"
    r = _cli("closure", "project", "--sources", str(AMBP / "sources.json"),
             "--cases", str(AMBP / "acceptance" / "cases.tsv"), "--out", str(out))
    assert r["ok"] is True and r["status"] == "STRUCTURAL_PASS_ONLY"
    assert r["source_digest"] and r["cases_digest"]
    cli_contract = json.loads(out.read_text(encoding="utf-8"))
    cli_ledger = _full_ledger(cli_contract)
    lpath = tmp_path / "ledger.json"
    lpath.write_text(json.dumps(cli_ledger, ensure_ascii=False), encoding="utf-8")
    v = _cli("closure", "verify", "--contract", str(out), "--ledger", str(lpath))
    assert v["ok"] is True and v["status"] == "STRUCTURAL_PASS_ONLY"
    badl = tmp_path / "ledger-bad.json"
    cli_bad = copy.deepcopy(cli_ledger)
    cli_first = next(iter(cli_bad["acceptance"]))
    cli_bad["acceptance"][cli_first]["subject_sha256"] = "c" * 64
    badl.write_text(json.dumps(cli_bad, ensure_ascii=False), encoding="utf-8")
    v2 = _cli("closure", "verify", "--contract", str(out), "--ledger", str(badl), expect=1)
    assert v2["ok"] is False and v2["status"] == "FAIL_CLOSED"


# AC-AES-82
def test_r9_tool_realization_contract():
    spec = {
        "tool_id": "mise", "source_requirement": "REQ-AES-052", "selected_version": "2026.12.1",
        "selection": "Selected", "realization_policy": "BEFORE_USE",
        "target_environment": "authorized-project", "install_provider": "official distribution",
        "install_task_id": "T52", "required_before": ["T54"], "consumer_tasks": ["T54"],
        "qualification_command": ["mise", "--version"],
        "capability_probe": ["mise", "install", "--locked"],
        "authorization_ref": "OWNER-AUTHORIZATION-2026-12-21-r11.md",
        "fallback_policy": "equivalent pinned native provider",
        "rollback_ref": "archive/LKG-mise",
    }
    ob = tool_realization.normalize_obligation(spec)
    assert len(tool_realization.OBLIGATION_FIELDS) == 15
    assert tool_realization.validate_obligation(ob) == []
    tasks = {"T52": {"depends_on": []}, "T54": {"depends_on": ["T52"]}}
    proj = tool_realization.project_obligations([spec], tasks)
    assert proj["ok"] is True and proj["status"] == "STRUCTURAL_PASS_ONLY"
    not_edge = tool_realization.project_obligations([spec], {"T52": {"depends_on": []}, "T54": {"depends_on": []}})
    assert any(e.startswith("TOOL_DEADLINE_NOT_EDGE:mise:T54") for e in not_edge["errors"])
    missing_consumer = tool_realization.project_obligations([spec], {"T52": {"depends_on": []}})
    assert any(e.startswith("TOOL_CONSUMER_MISSING:mise:T54") for e in missing_consumer["errors"])
    bad = copy.deepcopy(spec)
    bad["realization_policy"] = "AUTO_INSTALL"
    assert "TOOL_POLICY_INVALID" in tool_realization.validate_obligation(
        tool_realization.normalize_obligation(bad))
    orphan = copy.deepcopy(spec)
    orphan["consumer_tasks"] = []
    assert "TOOL_ORPHAN_NO_CONSUMER" in tool_realization.validate_obligation(orphan)
    badver = copy.deepcopy(spec)
    badver["selected_version"] = "latest"
    assert "TOOL_VERSION_INVALID" in tool_realization.validate_obligation(badver)


# AC-AES-83
def test_r9_tool_realization_negative_matrix(tmp_path):
    ob = tool_realization.normalize_obligation({
        "tool_id": "mise", "source_requirement": "REQ-AES-053", "selected_version": "2026.12.1",
        "selection": "Selected", "realization_policy": "BEFORE_USE",
        "target_environment": "authorized-project", "install_provider": "official",
        "install_task_id": "T52", "required_before": ["T54"], "consumer_tasks": ["T54"],
        "qualification_command": ["mise", "--version"], "capability_probe": ["mise", "install", "--locked"],
        "authorization_ref": "OWNER-r11", "fallback_policy": "native", "rollback_ref": "LKG",
    })
    good_receipt = {
        "state": "ACTIVE", "pin": "2026.12.1", "probe_ref": "probe.json",
        "authorization_ref": "OWNER-r11", "readback_ref": "readback.json",
        "install_ref": "install.json", "consumed_by": ["T54"],
        "consumption_ref": "evidence/r9/acceptance.json",
    }
    ok = tool_realization.evaluate_realization(ob, good_receipt, ["T54"])
    assert ok["ok"] is True and ok["status"] == "STRUCTURAL_PASS_ONLY"
    assert tool_realization.evaluate_realization(ob, good_receipt, [])["ok"] is True
    bad_state = dict(good_receipt, state="QUALIFIED")
    assert "TOOL_NOT_ACTIVE" in tool_realization.evaluate_realization(ob, bad_state)["errors"]
    installed = dict(good_receipt, state="INSTALLED")
    errs = tool_realization.evaluate_realization(ob, installed)["errors"]
    assert "TOOL_NOT_QUALIFIED" in errs and "TOOL_NOT_ACTIVE" in errs
    latest = dict(good_receipt, pin="latest")
    assert "TOOL_PIN_UNRESOLVED" in tool_realization.evaluate_realization(ob, latest)["errors"]
    mismatch = dict(good_receipt, pin="2026.12.2")
    assert "TOOL_PIN_MISMATCH" in tool_realization.evaluate_realization(ob, mismatch)["errors"]
    no_probe = dict(good_receipt, probe_ref="")
    assert "TOOL_PROBE_REF_MISSING" in tool_realization.evaluate_realization(ob, no_probe)["errors"]
    no_auth = dict(good_receipt, authorization_ref="")
    assert "TOOL_AUTHORIZATION_REF_MISSING" in tool_realization.evaluate_realization(ob, no_auth)["errors"]
    no_readback = dict(good_receipt, readback_ref="")
    assert "TOOL_READBACK_REF_MISSING" in tool_realization.evaluate_realization(ob, no_readback)["errors"]
    no_install = dict(good_receipt, install_ref="")
    assert "TOOL_INSTALL_REF_MISSING" in tool_realization.evaluate_realization(ob, no_install)["errors"]
    no_consume = dict(good_receipt, consumed_by=[])
    assert "TOOL_CONSUMER_NOT_CONSUMED:T54" in tool_realization.evaluate_realization(
        ob, no_consume, ["T54"])["errors"]
    # NATIVE_PROVIDED does not require a duplicate install_ref and stays ok
    native = tool_realization.normalize_obligation(dict({
        "tool_id": "native-plan", "source_requirement": "REQ-AES-053", "selected_version": "1.0.0",
        "selection": "Selected", "realization_policy": "NATIVE_PROVIDED",
        "target_environment": "host", "install_provider": "native",
        "install_task_id": "T52", "required_before": ["T54"], "consumer_tasks": ["T54"],
        "qualification_command": ["probe"], "capability_probe": ["probe"],
        "authorization_ref": "OWNER-r11", "fallback_policy": "none", "rollback_ref": "host",
    }))
    native_ok = tool_realization.evaluate_realization(
        native, dict(good_receipt, pin="1.0.0", install_ref=""), ["T54"])
    assert native_ok["ok"] is True
    # METHOD_ONLY / EXTERNAL_HOLD -> no realization required
    method = tool_realization.normalize_obligation(dict({
        "tool_id": "method-x", "source_requirement": "REQ-AES-053", "selected_version": "UNRESOLVED",
        "selection": "Candidate", "realization_policy": "METHOD_ONLY",
        "target_environment": "n/a", "install_provider": "n/a",
        "install_task_id": None, "required_before": [], "consumer_tasks": ["T54"],
        "qualification_command": [], "capability_probe": [],
        "authorization_ref": "n/a", "fallback_policy": "n/a", "rollback_ref": "n/a",
    }))
    assert tool_realization.evaluate_realization(method, {}, [])["status"] == "NOT_REQUIRED_BY_POLICY"
    # CLI project + verify
    spec = {"tools": [{
        "tool_id": "mise", "source_requirement": "REQ-AES-053", "selected_version": "2026.12.1",
        "selection": "Selected", "realization_policy": "BEFORE_USE",
        "target_environment": "authorized-project", "install_provider": "official",
        "install_task_id": "T52", "required_before": ["T54"], "consumer_tasks": ["T54"],
        "qualification_command": ["mise", "--version"], "capability_probe": ["mise", "install", "--locked"],
        "authorization_ref": "OWNER-r11", "fallback_policy": "native", "rollback_ref": "LKG"}]}
    dag = {"tasks": {"T52": {"depends_on": []}, "T54": {"depends_on": ["T52"]}}}
    sp = tmp_path / "spec.json"
    dp = tmp_path / "dag.json"
    sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    dp.write_text(json.dumps(dag, ensure_ascii=False), encoding="utf-8")
    pr = _cli("tools", "project", "--spec", str(sp), "--dag", str(dp))
    assert pr["ok"] is True
    op = tmp_path / "ob.json"
    rp = tmp_path / "receipt.json"
    op.write_text(json.dumps(pr["obligations"]["mise"], ensure_ascii=False), encoding="utf-8")
    rp.write_text(json.dumps(bad_state, ensure_ascii=False), encoding="utf-8")
    vr = _cli("tools", "verify", "--obligation", str(op), "--receipt", str(rp),
              "--accepted-tasks", "T54", expect=1)
    assert vr["ok"] is False and "TOOL_NOT_ACTIVE" in vr["errors"]
    rp.write_text(json.dumps(good_receipt, ensure_ascii=False), encoding="utf-8")
    vr2 = _cli("tools", "verify", "--obligation", str(op), "--receipt", str(rp),
               "--accepted-tasks", "T54")
    assert vr2["ok"] is True


# AC-AES-84
def test_r9_capability_routing_registry_and_decisions():
    reg = capability_routing.registry()
    assert len(reg["capabilities"]) == 14
    for name in ("ckrs_knowledge_search", "ckrs_research", "ckrs_aikd",
                 "ckrs_technical_investigation", "ckrs_evidence_verification",
                 "ckrs_rca_research", "pa_oirp", "pa_sbb", "aes_cee", "pa_compiler",
                 "pa_rca_specialist", "fde_execute", "fde_assure", "fde_deliver"):
        assert name in reg["capabilities"]
    decisions = []
    for cap in capability_routing.CAPABILITIES:
        if cap in ("ckrs_knowledge_search", "pa_oirp"):
            decisions.append({"capability": cap, "status": "INVOKED", "trigger": True,
                              "authorized": True, "reason": "triggered by task",
                              "raw_ref": f"raw/{cap}.json", "producer": cap,
                              "consumer": "pa_compiler", "consumption_ref": "plan-rev-2"})
        else:
            decisions.append({"capability": cap, "status": "NOT_TRIGGERED",
                              "trigger": False, "authorized": False,
                              "reason": "task does not need this capability"})
    res = capability_routing.evaluate_routing(decisions)
    assert res["ok"] is True and res["status"] == "STRUCTURAL_PASS_ONLY"
    assert res["counts"]["INVOKED"] == 2 and res["counts"]["NOT_TRIGGERED"] == 12
    assert res["considered"] == 14 and res["consumed"] == 2
    missing = decisions[:-1]
    assert "UNCONSIDERED_CAPABILITY:fde_deliver" in capability_routing.evaluate_routing(missing)["errors"]
    # CLI
    reg_cli = _cli("capability", "registry")
    assert len(reg_cli["capabilities"]) == 14


# AC-AES-85
def test_r9_capability_routing_violations(tmp_path):
    base = {"capability": "pa_oirp", "status": "NOT_TRIGGERED", "trigger": False,
            "authorized": False, "reason": "not needed"}
    def one(**kw):
        d = dict(base); d.update(kw); return d
    assert any(e.startswith("ROUTING_VIOLATION:pa_oirp")
               for e in capability_routing.evaluate_routing(
                   [one(trigger=True, authorized=True)], require_all=False)["errors"])
    inv = one(status="INVOKED", trigger=True, authorized=True, raw_ref="r", producer="pa_oirp",
              consumer="", consumption_ref="")
    assert "ORPHAN_OUTPUT:pa_oirp" in capability_routing.evaluate_routing(
        [inv], require_all=False)["errors"]
    assert "INVOKED_WITHOUT_TRIGGER:pa_oirp" in capability_routing.evaluate_routing(
        [one(status="INVOKED", trigger=False, raw_ref="r", producer="pa_oirp",
             consumer="pa_compiler", consumption_ref="x")], require_all=False)["errors"]
    assert "SKIP_NOT_TRIGGERED:pa_oirp" in capability_routing.evaluate_routing(
        [one(status="SKIPPED_BY_POLICY", trigger=False)], require_all=False)["errors"]
    assert "REASON_REQUIRED:pa_oirp:NOT_TRIGGERED" in capability_routing.evaluate_routing(
        [one(reason="")], require_all=False)["errors"]
    assert "DUPLICATE_DECISION:pa_oirp" in capability_routing.evaluate_routing(
        [base, base], require_all=False)["errors"]
    assert "UNKNOWN_CAPABILITY:x" in capability_routing.evaluate_routing(
        [{"capability": "x", "status": "NOT_TRIGGERED", "trigger": False,
          "authorized": False, "reason": "r"}], require_all=False)["errors"]
    # triggered but BLOCKED with reason is allowed (not a violation)
    ok_blocked = capability_routing.evaluate_routing(
        [one(status="BLOCKED", trigger=True, authorized=True, reason="host capability absent")],
        require_all=False)
    # triggered + authorized but BLOCKED is still a routing violation: needs real fallback
    assert "ROUTING_VIOLATION:pa_oirp:BLOCKED" in ok_blocked["errors"]
    # skipped by policy with trigger True is a routing violation
    assert "ROUTING_VIOLATION:pa_oirp:SKIPPED_BY_POLICY" in capability_routing.evaluate_routing(
        [one(status="SKIPPED_BY_POLICY", trigger=True, authorized=True)],
        require_all=False)["errors"]
    p = tmp_path / "decisions.json"
    p.write_text(json.dumps({"decisions": [one(status="NOT_TRIGGERED")]}, ensure_ascii=False),
                 encoding="utf-8")
    r = _cli("capability", "verify", "--decisions", str(p), expect=1)
    assert r["ok"] is False and r["status"] == "FAIL_CLOSED"


# AC-AES-86 / AC-AES-87
def test_r9_edl_dogfood_improves_and_rejects(tmp_path):
    script = ROOT / "scripts" / "edl_dogfood.py"
    assert script.is_file()
    env = dict(os.environ); env["PYTHONPATH"] = str(ROOT / "src")
    out = tmp_path / "dogfood" / "edl-report.json"
    p = subprocess.run([sys.executable, "-B", str(script), "--out", str(out)],
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=180)
    assert p.returncode == 0, p.stdout + p.stderr
    rep = json.loads(out.read_text(encoding="utf-8"))
    assert rep["status"] == "IMPROVED" and rep["tier"] == "B_REAL_TASK_FIXTURE"
    assert rep["version"] == __version__ and rep["ambp_revision"] == AMBP_REVISION
    assert rep["before"]["returncode"] != 0 and rep["after"]["returncode"] == 0
    assert rep["same_oracle"] is True and rep["oracle_digest"] == rep["oracle_digest_after"]
    assert rep["metrics"]["repaired_defects"] == 1 and rep["metrics"]["tokens"] == "NOT_MEASURED"
    assert rep["host_authenticity_verified"] is False and rep["claim_ceiling"] == "TEST_ENV_ONLY"
    assert (out.parent / "before-raw.txt").is_file() and (out.parent / "after-raw.txt").is_file()
    # dynamic metadata: not hardcoded r8/0.7.0
    src = _text(script)
    assert "0.7.0" not in src and "2026.12.21-r8" not in src
    bad_out = tmp_path / "nofix" / "edl-report.json"
    p2 = subprocess.run([sys.executable, "-B", str(script), "--no-fix", "--out", str(bad_out)],
                        capture_output=True, text=True, encoding="utf-8", env=env, timeout=180)
    assert p2.returncode == 1
    rep2 = json.loads(bad_out.read_text(encoding="utf-8"))
    assert rep2["status"] == "REJECTED"
    assert rep2["after"]["returncode"] != 0 and rep2["metrics"]["repaired_defects"] == 0


# AC-AES-88 / AC-AES-89
def test_r9_ci_workflows_and_test_root_harness(ckrs_series_root):
    v = _text(ROOT / ".github" / "workflows" / "validate.yml")
    for token in ("72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692",
                  "ckrs-0.9.0-skills-plugin.zip", ".deps/AES-CKRS",
                  "AES_CKRS_TEST_ROOT", "--require-hashes", "requirements-aes-ci.lock",
                  "doctor --ckrs-root", "verify-manifest", "persist-credentials: false",
                  "python -B -m pytest", "python -B -m aes version"):
        assert token in v, token
    assert "pull_request_target" not in v
    c = _text(ROOT / ".github" / "workflows" / "aes-global-p8-candidate.yml")
    for token in ("72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692",
                  "ckrs-0.9.0-skills-plugin.zip", ".deps/AES-CKRS",
                  "AES_CKRS_TEST_ROOT", "--require-hashes", "p8-candidate",
                  "non-required"):
        assert token in c, token
    conf = _text(ROOT / "tests" / "conftest.py")
    for token in ("AES_CKRS_TEST_ROOT", "ckrs_series_root", "fake_which", "codex-cli"):
        assert token in conf, token
    notes = ckrs_series_root / "plugin-dist" / "ckrs" / "skills" / "research" / \
        "references" / "handoff" / "TREE-PIN-NOTES.md"
    assert notes.is_file(), f"pinned CKRS root not resolvable: {ckrs_series_root}"
    # env override resolution
    import importlib.util
    spec = importlib.util.spec_from_file_location("aes_conftest_probe", ROOT / "tests" / "conftest.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    old = os.environ.get("AES_CKRS_TEST_ROOT")
    try:
        os.environ["AES_CKRS_TEST_ROOT"] = str(ckrs_series_root)
        assert mod.resolve_ckrs_root() == ckrs_series_root.resolve()
    finally:
        if old is None:
            os.environ.pop("AES_CKRS_TEST_ROOT", None)
        else:
            os.environ["AES_CKRS_TEST_ROOT"] = old
    # missing-codex negative still fails closed (overrides the autouse fixture)
    from types import SimpleNamespace
    import aes.orchestration as orch
    tools = ["goals__get_goal", "multi_agent_v1__spawn_agent",
             "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
             "multi_agent_v1__close_agent"]
    mp = pytest.MonkeyPatch()
    try:
        mp.setattr(orch, "shutil", SimpleNamespace(
            which=lambda name: None if name == "codex" else {"git": "C:/git.exe"}.get(name)))
        mp.setattr(orch, "subprocess", SimpleNamespace(run=lambda *a, **k: SimpleNamespace(
            returncode=0, stdout="git version 2.40.0\nworktree C:/x\nHEAD abcdef\n", stderr="")))
        neg = probe_host(tools)
        assert neg["ok"] is False and neg["status"] == "BLOCKED_HOST_CAPABILITY"
        assert neg["observed_available"] is False
        assert "process:codex" in neg["missing"]
        assert neg["host_authenticity_verified"] is False
    finally:
        mp.undo()


def _preflight_fixture():
    def digest(x):
        return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False,
                                        separators=(",", ":")).encode()).hexdigest()
    contract = {
        "schema_version": 1, "mission_id": "AES", "plan_revision": "r9-plan",
        "subject_sha256": "s" * 64, "oracle_sha256": "o" * 64,
        "authorization_ref": "OWNER-AUTHORIZATION-2026-12-21-r11.md",
        "environment_digest": "env-r9",
        "requirements": [{
            "id": "REQ-AES-049", "necessity": "REQUIRED", "source_ref": "U27",
            "capability_id": "DOP", "tasks": ["T1"], "cases": ["AC-1"], "kind": "RUNTIME",
        }],
        "tasks": [{"id": "T1", "depends_on": []}, {"id": "T2", "depends_on": ["T1"]}],
        "tools": [{"id": "mise", "policy": "BEFORE_USE", "pin": "2026.12.1",
                   "consumers": ["T2"], "qualify_task": "T1"}],
    }
    ledger = {
        "schema_version": 1, "mission_id": "AES", "plan_revision": "r9-plan",
        "subject_sha256": "s" * 64, "oracle_sha256": "o" * 64,
        "authorization_ref": "OWNER-AUTHORIZATION-2026-12-21-r11.md",
        "environment_digest": "env-r9", "frozen_contract_digest": digest(contract),
        "acceptance": [{"id": "AC-1", "verdict": "PASS", "raw_ref": "raw.json",
                        "review_ref": "review.json", "subject_sha256": "s" * 64,
                        "oracle_sha256": "o" * 64, "evidence_kind": "RUNTIME"}],
        "tasks": [{"id": "T1", "status": "ACCEPTED"}, {"id": "T2", "status": "ACCEPTED"}],
        "tools": [{"id": "mise", "pin": "2026.12.1", "state": "ACTIVE",
                   "probe_ref": "p.json", "authorization_ref": "OWNER-r11",
                   "readback_ref": "r.json", "install_ref": "i.json",
                   "consumed_by": ["T2"]}],
    }
    return contract, ledger


# AC-AES-90 / AC-AES-91
def test_r9_closure_preflight_positive_and_negatives(tmp_path):
    script = ROOT / "scripts" / "closure_preflight.py"
    assert script.is_file()

    def run(contract, ledger):
        cp = tmp_path / "contract.json"; lp = tmp_path / "ledger.json"
        cp.write_text(json.dumps(contract, ensure_ascii=False), encoding="utf-8")
        lp.write_text(json.dumps(ledger, ensure_ascii=False), encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", str(script), str(cp), str(lp)],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        return p.returncode, json.loads(p.stdout)

    c, l = _preflight_fixture()
    rc, out = run(c, l)
    assert rc == 0 and out["status"] == "STRUCTURAL_PASS_ONLY" and out["errors"] == []
    # 1. missing install
    l1 = copy.deepcopy(l); l1["tools"][0]["install_ref"] = ""
    rc, out = run(c, l1); assert rc == 1 and "tool install:mise" in out["errors"]
    # 2. stale subject
    l2 = copy.deepcopy(l); l2["acceptance"][0]["subject_sha256"] = "x" * 64
    rc, out = run(c, l2); assert rc == 1 and "case:AC-1" in out["errors"]
    # 3. unmet dependency
    l3 = copy.deepcopy(l); l3["tasks"][0]["status"] = "PENDING"
    rc, out = run(c, l3); assert rc == 1 and "dependency:T2:T1" in out["errors"]
    # 4. wrong case
    l4 = copy.deepcopy(l); l4["acceptance"].append(dict(l4["acceptance"][0], id="AC-EXTRA"))
    rc, out = run(c, l4); assert rc == 1 and "exact cases" in out["errors"]


# AC-AES-92
def test_r9_owner_summary_missing_metrics(tmp_path):
    s = closure.owner_summary({})
    assert len(s["metrics"]) == 17
    assert all(v == "NOT_MEASURED" for v in s["metrics"].values())
    assert len(s["missing"]) == 17
    assert all(v is None for v in s["derived"].values())
    full = {"valid_accepted": 9, "needed": 10, "active_tools": 2, "required_tools": 4,
            "eligible_invocations": 5, "unjustified_misses": 1, "consumed_outputs": 4,
            "repaired_defects": 2, "actual_defects": 2, "regression_failures": 0,
            "reopened_defects": 0, "inappropriate_holds": 0, "duplicate_owner_asks": 0,
            "owner_interventions": 1, "wall_seconds": 42.5, "tokens": 1200, "cost": 0.25}
    s2 = closure.owner_summary(full)
    assert s2["missing"] == []
    assert s2["derived"]["verified_capability_rate"] == 0.9
    assert s2["derived"]["tool_realization_rate"] == 0.5
    assert s2["derived"]["repair_rate"] == 1.0
    assert closure.owner_summary({"needed": 0, "valid_accepted": 0})["derived"]["verified_capability_rate"] is None
    mp = tmp_path / "metrics.json"
    mp.write_text(json.dumps(full), encoding="utf-8")
    r = _cli("closure", "summary", "--metrics", str(mp))
    assert r["kind"] == "AES_OWNER_SUMMARY" and r["metrics"]["tokens"] == 1200
    mp.write_text("{}", encoding="utf-8")
    r2 = _cli("closure", "summary", "--metrics", str(mp))
    assert r2["metrics"]["valid_accepted"] == "NOT_MEASURED"


# AC-AES-93
def test_r9_toolchain_matrix_anti_downgrade():
    tool = _text(AMBP / "r9" / "TOOLCHAIN-COVERAGE.tsv")
    for token in ("Native Codex", "OpenSpec", "mise", "REA", "zizmor", "Promptfoo",
                  "Inspect", "Ragas", "TruLens", "DeepEval", "Temporal", "LangGraph",
                  "Beads", "Ralph", "HarnessFlow", "zizmor", "SKIPPED_BY_OWNER",
                  "CONDITIONAL_JIT", "BEFORE_USE", "REUSE", "METHOD_ONLY",
                  "FOURTH_RUNTIME=0", "CEE=DESCRIPTIVE_ONLY",
                  "QUALIFICATION=OPTIONAL_NONBLOCKING", "RULE_AND_DEPLOY=UNVERIFIED"):
        assert token in tool, token
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    assert lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock["claim_boundaries"]["native_plan_e2e"] == "LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION"
    assert lock["claim_boundaries"]["formal_release"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    docs = [ROOT / "README.md", ROOT / "AGENTS.md", AMBP / "README.md", AMBP / "GOAL.md",
            AMBP / "MASTER-BLUEPRINT.md", AMBP / "blueprint" / "01-intent-outcomes.md",
            AMBP / "blueprint" / "02-domain-requirements.md",
            AMBP / "blueprint" / "03-architecture-contracts.md",
            AMBP / "blueprint" / "04-implementation-verification.md"]
    for p in docs:
        t = _text(p)
        assert "1+1>2" not in t and "AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED" not in t, p
    combined = "\n".join(_text(p) for p in docs)
    assert "DESCRIPTIVE_ONLY" in combined and "1.0.0" in combined and "2026.12.23-r14" in combined


# AC-AES-94
def test_r9_sources_acceptance_and_bundle_compile():
    src = json.loads(_text(AMBP / "sources.json"))
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["turns"]) == 32 and src["turns"][-1]["id"] == "U32"
    assert [r["id"] for r in src["requirements"]] == [f"REQ-AES-{i:03d}" for i in range(1, 131)]
    assert [d["task_id"] for d in src["dag"]] == [f"T{i:02d}" if i < 100 else f"T{i}" for i in range(1, 209)]
    assert [a["id"] for a in src["acceptance_cases"]] == [f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)]
    rows = _cases()[0]
    assert len(rows) == 228
    by_id = {r["case_id"]: r for r in rows}
    assert set(by_id) == {f"AC-AES-{i:02d}" if i < 100 else f"AC-AES-{i}" for i in range(1, 229)}
    for r in rows:
        assert r["status"] in ("PASS_TESTED", "DOC_CONTRACT_TESTED")
        assert "PLANNED" not in r["status"]
    for i in range(78, 118):
        r = by_id[f"AC-AES-{i:02d}"]
        expected_test = TEST_FILE if i < 98 else "tests/test_ambp_r10_upgrade.py"
        assert expected_test in r["verification"], r["case_id"]
        assert r["requirement"] in (AMBP / "openspec" / "changes" / "build-aes" /
                                    "specs" / "aes" / "spec.md").read_text(encoding="utf-8")
    spec = _text(AMBP / "openspec" / "changes" / "build-aes" / "specs" / "aes" / "spec.md")
    for i in range(49, 61):
        assert f"### REQ-AES-{i:03d}" in spec
    res = verify_bundle(AMBP / "bundle")
    assert res["ok"] is True and res["revision"] == "2026.12.23-r14" and res["files_verified"] == 6
    packs = "\n".join(_text(p) for p in sorted((AMBP / "bundle" / "packs").glob("*.md")))
    for i in range(49, 61):
        assert f"REQ-AES-{i:03d}" in packs
    dag = _text(AMBP / "bundle" / "dag.tsv")
    assert "T69" in dag and "T52" in dag
    assert "REQ-060" in dag


# AC-AES-95
def test_r9_docs_cr_authorization_and_selfcheck():
    cr = _text(AMBP / "governance" / "CR-REGISTER.md")
    assert "CR-AES-029" in cr and "2026.12.23-r14" in cr and "1.0.0" in cr
    auth = AMBP / "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md"
    assert auth.is_file() and ("r14" in _text(auth) and "1.0.0" in _text(auth))
    for fn in ("GOAL.md", "MASTER-BLUEPRINT.md", "README.md"):
        t = _text(AMBP / fn)
        assert "2026.12.23-r14" in t and "1.0.0" in t
        assert "AMBP_AUTHORIZED_FOR_CONSTRUCTION" in t
        assert "PLANNED" not in t
    r9 = AMBP / "r9"
    for name in ("SELF-CHECK-REPORT.md", "BLUEPRINT-TRACEABILITY.tsv",
                 "DESTRUCTIVE-GAP-TESTS.json", "DRIFT-AND-COVERAGE-AUDIT.md",
                 "TOOLCHAIN-COVERAGE.tsv"):
        assert (r9 / name).is_file(), name
    sc = _text(r9 / "SELF-CHECK-REPORT.md")
    for token in ("破壞性缺漏", "來源反向", "整合", "回歸", "飄移", "需求覆蓋", "工具",
                  "防降級", "可行", "治理", "單一 Owner", "Native", "無人值守"):
        assert token in sc, token
    gap = json.loads(_text(r9 / "DESTRUCTIVE-GAP-TESTS.json"))
    assert gap["revision"] == "2026.12.21-r9" and gap["open_blocking"] == 0
    assert len(gap["cases"]) >= 12
    trace = _text(r9 / "BLUEPRINT-TRACEABILITY.tsv")
    for token in ("REQ-AES-049", "REQ-AES-060", "T52", "T69", "AC-AES-78", "AC-AES-97"):
        assert token in trace, token


# AC-AES-96
def test_r9_plugin_dist_lock_release_sync():
    r22_closure = (ROOT / "evidence/r22/AMBP/r22/R22-SELF-CHECK.json").is_file()
    additive_changed = {"cli.py"} if r22_closure else set()
    plugin = ROOT / "plugin-dist" / "aes"
    man = json.loads(_text(plugin / "plugin.json"))
    overlay = json.loads(_text(plugin / ".codex-plugin" / "plugin.json"))
    assert man["version"] == "1.1.2" and overlay["version"] == "1.1.2"
    rt = plugin / "runtime"
    assert "1.0.0" in _text(rt / "src" / "aes" / "__init__.py")
    assert "2026.12.23-r14" in _text(rt / "src" / "aes" / "__init__.py")
    for name in ("closure.py", "tool_realization.py", "capability_routing.py", "purpose.py",
                 "orchestration.py", "cli.py", "paases_bridge.py", "research_adapter.py"):
        if name in additive_changed:
            # Additive AMBP r22 closes r21 CLI/governance surfaces; the
            # historical r20 plugin-dist stays byte-identical to release ZIP.
            continue
        assert (rt / "src" / "aes" / name).read_bytes() == (ROOT / "src" / "aes" / name).read_bytes(), name
    for rel in ("core/profiles/aes-joint.json", "core/AES.lock.json",
                "core/contracts/aes-vnext.schema.json"):
        if r22_closure and rel == "core/AES.lock.json":
            # r22 updates the PA runtime digest for policy_gate.py and keeps
            # the r20 digest in runtime_payload_sha256_r20.
            continue
        assert (rt / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
    for rel in ("bundle.json", "dag.tsv", "discovery.json",
                "packs/01-intent-outcomes.md", "packs/02-domain-requirements.md",
                "packs/03-architecture-contracts.md", "packs/04-implementation-verification.md"):
        assert (rt / "AMBP" / "bundle" / rel).read_bytes() == (AMBP / "bundle" / rel).read_bytes(), rel
    assert (rt / "AMBP" / "acceptance" / "cases.tsv").read_bytes() == (AMBP / "acceptance" / "cases.tsv").read_bytes()
    lock = json.loads(_text(ROOT / "core" / "AES.lock.json"))
    bundle = json.loads(_text(AMBP / "r20" / "bundle" / "bundle.json"))
    a = lock["components"]["AES"]
    assert a["version"] == "1.1.2" and a["ambp_revision"] == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    assert a["ambp_bundle_digest"] == bundle["bundle_digest"]
    assert a["ambp_bundle_content_digest"] == bundle["content_digest"]
    assert lock["ambp_upgrade"]["revision"] == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    assert "CR-V1-01..20" in lock["ambp_upgrade"]["cr"] or "CR-AES-029" in lock["ambp_upgrade"]["cr"]
    archive = ROOT / "release" / "aes-1.1.2-plugin.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        assert "aes/plugin.json" in names and "aes/runtime/src/aes/closure.py" in names
        assert "aes/runtime/src/aes/tool_realization.py" in names
        assert "aes/runtime/src/aes/capability_routing.py" in names
        assert "aes/runtime/src/aes/purpose.py" in names
        assert "aes/runtime/AMBP/bundle/bundle.json" in names
        assert all(n == "aes/" or n.startswith("aes/") for n in names)
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert json.loads(zf.read("aes/plugin.json"))["version"] == "1.1.2"
    # historical release ZIP bytes preserved
    old = ROOT / "release" / "aes-0.7.0-plugin.zip"
    assert old.is_file() and old.stat().st_size == 168787
    assert hashlib.sha256(old.read_bytes()).hexdigest() == (
        "2e24ed370d6d51e54905a1ed1c6f23ddbc61d55628e3454c8f84d2d125bc772e"
    )


# AC-AES-97
def test_r9_evidence_artifacts_exist():
    ev = ROOT / "evidence" / "r9"
    for rel in ("SELF-CHECK.json", "LOOP-LOG-v0.8.0-r9.md", "pytest-aes.txt",
                "pytest-pa.txt", "pytest-ckrs.txt", "dogfood/edl-report.json",
                "closure/closure-contract.json", "secret-scan.json",
                "RELEASE-RECEIPT.json", "install-probe.json"):
        assert (ev / rel).is_file(), rel
    sc = json.loads(_text(ev / "SELF-CHECK.json"))
    assert sc["revision"] == "2026.12.21-r9" and sc["status"] == "PASS"
    assert sc["planned_count"] == 0 and sc["new_ac_count"] == 20
    # historical r8 evidence untouched and still present
    assert json.loads(_text(ROOT / "evidence" / "r8" / "SELF-CHECK.json"))["revision"] == "2026.12.21-r8"
    assert (AMBP / "r8" / "SELF-CHECK-REPORT.md").is_file()
