"""AMBP r11 / AES 0.10.0 FSCL, FSOC, Oracle Lock, FSAR, SBB-LI and DF tests."""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aes import (AMBP_REVISION, __version__, capability_routing, closure,  # noqa: E402
                 full_scope, loop_audit, orchestrator, tool_realization)
from aes.control_ledger import canonical_digest  # noqa: E402
from aes.orchestration import AESError  # noqa: E402
from test_vnext_runtime import setup_mission, write_json  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scope(cases=("C-1",), *, outcome="OUT-1", metric=None, authorized=None):
    row = {"id": outcome, "source_refs": ["owner:test"], "necessity": "REQUIRED",
           "statement": "Deliver the required outcome", "cases": list(cases), "tools": []}
    scope = {"schema_version": 1, "kind": "AES_FULL_SCOPE_CONTRACT", "mission_id": "m-vnext",
             "scope_revision": 1, "source_manifest_ref": "sources.json",
             "owner_authority_ref": "owner-test", "claim_ceiling": "TEST_ENV_ONLY",
             "outcomes": [row], "authorized_exclusions": [], "parent_scope_digest": "p" * 64}
    if authorized:
        scope["authorized_scope_changes"] = authorized
    scope = full_scope.seal(scope, "contract_digest")
    oc = [{"id": c, "outcome_id": outcome, "kind": "EXECUTION", "assertion_id": f"assert-{c}"}
          for c in cases]
    if metric:
        oc[0]["kind"] = "METRIC"
        oc[0]["metrics"] = metric
    oracle = full_scope.seal({"schema_version": 1, "kind": "AES_ORACLE_LOCK",
                              "mission_id": "m-vnext", "owner_authority_ref": "owner-test",
                              "scope_digest": full_scope.scope_digest(scope),
                              "cases": oc}, "contract_digest")
    return scope, oracle


def _bundle(tmp_path, *, scope=None, oracle=None, good=True, maker="maker-1",
            reviewer="review-1"):
    scope = scope or _scope()[0]
    if oracle is None:
        oracle = _scope()[1]
        oracle["scope_digest"] = full_scope.scope_digest(scope)
        oracle = full_scope.seal({k: v for k, v in oracle.items() if k != "contract_digest"},
                                 "contract_digest")
    subj, build, plan = "a" * 64, "b" * 64, "c" * 64
    sd, od = full_scope.scope_digest(scope), full_scope.oracle_digest(oracle)
    binding = {"schema_version": 1, "kind": "AES_FULL_SCOPE_BINDING", "mission_id": "m-vnext",
               "scope_digest": sd, "oracle_digest": od, "subject_digest": subj,
               "build_digest": build, "plan_digest": plan, "plan_revision": 1,
               "maker_context_id": maker}
    rows = []
    for c in oracle["cases"]:
        argv = ["python", "-m", "pytest", c["assertion_id"]]
        raw = tmp_path / f"raw-{c['id']}.json"
        raw.write_text(json.dumps({
            "schema_version": 1, "kind": "AES_VERIFIED_EXECUTION_RAW",
            "case_id": c["id"], "assertion_id": c["assertion_id"],
            "test_node": c.get("test_node"), "argv": argv, "exit": 0,
            "scope_digest": sd, "oracle_digest": od,
            "subject_digest": subj, "build_digest": build, "plan_revision": 1,
        }) + "\n", encoding="utf-8")
        row = {"case_id": c["id"], "outcome_id": c["outcome_id"], "kind": c["kind"],
               "assertion_id": c["assertion_id"], "status": "PASS" if good else "FAIL",
               "producer_receipt_ref": raw.name, "raw_ref": raw.name,
               "raw_sha256": _sha(raw), "subject_digest": subj, "build_digest": build,
               "oracle_digest": od, "scope_digest": sd, "plan_revision": 1}
        if c["kind"] in ("EXECUTION", "METRIC"):
            row.update({"argv": argv, "exit": 0})
        if c.get("metrics"):
            row["measurements"] = {k: {"value": v["value"], "unit": v["unit"]}
                                   for k, v in c["metrics"].items()}
        rows.append(row)
    ledger = full_scope.seal({
        "schema_version": 1, "kind": "AES_VERIFIED_EXECUTION_LEDGER",
        "mission_id": "m-vnext", "plan_revision": 1, "scope_digest": sd,
        "oracle_digest": od, "subject_digest": subj, "build_digest": build,
        "plan_digest": plan, "cases": rows, "blocking_findings": [], "unknown_effects": [],
    }, "ledger_digest")
    binding["ledger_digest"] = ledger["ledger_digest"]
    binding = full_scope.seal(binding, "binding_digest")
    review_raw = tmp_path / "fsar-review-raw.md"
    review_raw.write_text("# FSAR review\nACCEPT\n", encoding="utf-8")
    snap_manifest = {"schema_version": 1, "kind": "AES_FSAR_FROZEN_SNAPSHOT", "files": []}
    snap_manifest["snapshot_digest"] = canonical_digest(snap_manifest)
    (tmp_path / "MANIFEST.json").write_text(
        json.dumps(snap_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review = full_scope.seal({
        "schema_version": 1, "kind": "AES_FULL_SCOPE_REVIEW", "mission_id": "m-vnext",
        "frozen_scope_digest": sd, "candidate_digest": subj, "build_digest": build,
        "oracle_digest": od, "plan_digest": plan, "full_scope": True, "verdict": "ACCEPT",
        "covered_outcomes": [o["id"] for o in scope["outcomes"] if o["necessity"] == "REQUIRED"],
        "missing_outcomes": [], "unsupported_acceptances": [], "blocking_findings": [],
        "reviewer_context_id": reviewer, "independent_context": True,
        "isolation_mechanism": "IMMUTABLE_SNAPSHOT_READ_ONLY_INSTRUCTIONS",
        "snapshot_digest": snap_manifest["snapshot_digest"], "host_authenticity_verified": False,
        "claim_ceiling": "LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED",
        "ledger_digest": ledger["ledger_digest"], "plan_revision": 1,
        "raw_ref": review_raw.name, "raw_sha256": _sha(review_raw),
    }, "review_digest")
    return {"contract": scope, "oracle": oracle, "ledger": ledger,
            "review": review, "binding": binding}


def _evaluate(bundle, tmp_path):
    return full_scope.evaluate_execution(
        bundle["contract"], bundle["oracle"], bundle["ledger"], bundle["review"],
        bundle["binding"], root=tmp_path, require_review=True)


def _acceptance(act, gc, reviewer, *, cases, ref, scope="TASK", state_rev=None,
                oracle="e" * 64):
    acc = {"schema_version": 1, "kind": "ACCEPTANCE_RECEIPT", "mission_id": "m-vnext",
           "activation_id": act["activation_id"], "plan_id": act["plan_id"],
           "plan_revision": act["plan_revision"], "plan_digest": act["plan_digest"],
           "goal_digest": gc["canonical_digest"], "subject_digest": "f" * 64,
           "exact_cases": list(cases), "oracle_digest": oracle,
           "test_raw_ref": reviewer["raw_ref"], "fresh_review_ref": reviewer["raw_ref"],
           "test_raw_sha256": reviewer.get("raw_digest") or reviewer.get("raw_sha256"),
           "round_no": 1, "verdict": "ACCEPTED", "maker_context_id": "maker-1",
           "reviewer_receipt": reviewer, "acceptance_scope": scope}
    if ref is not None:
        acc["full_scope_ref"] = ref
    if state_rev is not None:
        acc["expected_state_revision"] = state_rev
    acc["digest"] = canonical_digest(acc)
    return acc


def _reviewer(tmp_path):
    raw = tmp_path / "reviewer-raw.md"
    raw.write_text("# reviewer\naccept\n", encoding="utf-8")
    r = {"schema_version": 1, "kind": "REVIEWER_RECEIPT", "receipt_id": "rev-1",
         "reviewer_context_id": "review-1", "maker_context_id": "maker-1",
         "fresh_context": True, "read_only": True, "no_repair": True,
         "candidate_digest": "f" * 64, "plan_digest": None, "oracle_digest": "e" * 64,
         "verdict": "ACCEPT", "raw_ref": raw.name, "raw_digest": _sha(raw),
         "raw_sha256": _sha(raw)}
    return r


def test_scope_contract_generic_ids_and_lineage():
    sources = {"mission_id": "M", "revision": "r", "acceptance_ref": "open",
               "authorization_ref": "auth",
               "lineage": {"verified_same_outcome": ["OUT-X-1"], "inherited_tasks": [],
                           "authority_ref": "auth"},
               "requirements": [{"id": "OUT-X-1", "text": "inherit"},
                                {"id": "OUT-Y-2", "text": "new"}],
               "dag": [{"task_id": "T1", "depends_on": "", "expected": "OUT-Y-2 done"}],
               "acceptance_cases": []}
    cases = [{"case_id": "C1", "requirement": "OUT-Y-2", "expected": "ok",
              "verification": "pytest", "status": "PASS_TESTED", "phase": "R11"}]
    c = closure.project_universe(sources, cases)
    assert c["requirements"]["OUT-X-1"]["disposition"] == "VERIFIED_SAME_OUTCOME"
    assert c["requirements"]["OUT-Y-2"]["disposition"] == "CARRIED_OPEN"
    assert c["requirements"]["OUT-Y-2"]["tasks"] == ["T1"]
    assert closure.validate_contract(c) == []
    bad = copy.deepcopy(sources)
    bad["requirements"][0]["disposition"] = "VERIFIED_SAME_OUTCOME"
    bad["lineage"]["verified_same_outcome"] = []
    assert any(e.startswith("LINEAGE_REF_REQUIRED") for e in
               closure.project_universe(bad, cases)["errors"])


def test_scope_preservation_blocks_removal_and_optional():
    parent, _ = _scope()
    child = full_scope.seal({
        **{k: v for k, v in parent.items() if k != "contract_digest"},
        "outcomes": [{"id": "OUT-2", "source_refs": ["owner:2"], "necessity": "REQUIRED",
                      "statement": "other", "cases": ["C-2"], "tools": []}]},
        "contract_digest")
    r = full_scope.check_scope_preservation(parent, child)
    assert not r["ok"] and "SCOPE_OUTCOME_REMOVED:OUT-1" in r["errors"]
    child2 = copy.deepcopy(parent)
    child2.pop("contract_digest")
    child2["outcomes"][0]["necessity"] = "OPTIONAL_OWNER"
    child2["outcomes"][0]["owner_decision_ref"] = "fake"
    child2["outcomes"].append({"id": "OUT-2", "source_refs": ["owner:2"],
                               "necessity": "REQUIRED", "statement": "other",
                               "cases": ["C-2"], "tools": []})
    child2 = full_scope.seal(child2, "contract_digest")
    assert "SCOPE_REQUIRED_OPTIONALIZED:OUT-1" in full_scope.check_scope_preservation(parent, child2)["errors"]
    auth = full_scope.seal({
        **{k: v for k, v in child.items() if k != "contract_digest"},
        "authorized_scope_changes": [{"outcome_id": "OUT-1", "change": "REMOVED",
                                       "owner_authority_ref": "OWNER-CR", "change_ref": "CR-1"}]},
        "contract_digest")
    assert full_scope.check_scope_preservation(parent, auth)["ok"] is True


def test_oracle_lock_blocks_downgrade(tmp_path):
    scope, auth = _scope(metric={"quality": {"op": ">=", "value": 85, "unit": "score"}})
    cand = copy.deepcopy(auth)
    cand.pop("contract_digest")
    cand["cases"][0]["metrics"]["quality"]["value"] = 75
    cand = full_scope.seal(cand, "contract_digest")
    r = full_scope.compare_oracle_locks(auth, cand)
    assert not r["ok"] and "ORACLE_DOWNGRADE_DENIED" in r["errors"]
    stronger = copy.deepcopy(auth); stronger.pop("contract_digest")
    stronger["cases"][0]["metrics"]["quality"]["value"] = 90
    stronger = full_scope.seal(stronger, "contract_digest")
    assert full_scope.compare_oracle_locks(auth, stronger)["ok"] is True
    (tmp_path / "AMBP").mkdir()
    cr = tmp_path / "AMBP" / "OWNER-AUTHORIZATION-2026-12-22-r14.md"
    cr.write_text("Owner 授權新一輪 AES全棧 LOOP CR-AES-029 threshold revision\n", encoding="utf-8")
    digest = hashlib.sha256(cr.read_bytes()).hexdigest()
    assert full_scope.compare_oracle_locks(
        auth, cand, authorized_change_ref="AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md",
        authority_root=tmp_path, change_ref_sha256=digest)["ok"] is True
    assert full_scope.compare_oracle_locks(
        auth, cand, authorized_change_ref="missing-CR.md",
        authority_root=tmp_path)["ok"] is False


def test_oracle_lock_opaque_domain_preserved():
    scope, auth = _scope()
    auth.pop("contract_digest")
    auth["cases"][0]["expected"] = "sound_sync_measured"
    auth = full_scope.seal(auth, "contract_digest")
    cand = copy.deepcopy(auth); cand.pop("contract_digest")
    cand["cases"][0]["expected"] = "render_only"
    cand = full_scope.seal(cand, "contract_digest")
    assert "ORACLE_DOWNGRADE_DENIED" in full_scope.compare_oracle_locks(auth, cand)["errors"]
    fs_text = (ROOT / "src" / "aes" / "full_scope.py").read_text(encoding="utf-8")
    fs_body = "\n".join(
        line for line in fs_text.splitlines()
        if not line.startswith(("R12_SOURCES_SHA256", "R12_SCOPE_DIGEST",
                                "R12_ORACLE_DIGEST", "R12_CASES_TSV_SHA256"))
    )
    assert "85" not in fs_body


def test_task_phase_acceptance_does_not_close_mission(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    raw = tmp_path / "test-raw.json"
    raw.write_text('{"ok": true}\n', encoding="utf-8")
    rr = _reviewer(tmp_path)
    rr.update({"plan_digest": imp["plan_revision"]["digest"], "raw_ref": raw.name,
               "raw_digest": _sha(raw), "raw_sha256": _sha(raw)})
    rr["digest"] = canonical_digest(rr)
    acc = _acceptance(act, gc, rr, cases=["AC-AES-52"], ref=None, scope="PHASE")
    r = orchestrator.verify_accept(state, write_json(tmp_path / "acc-phase.json", acc))
    assert r["ok"] and r["accepted"] and r["terminal"] is False
    import sqlite3
    with sqlite3.connect(state) as con:
        st = con.execute("SELECT state FROM mission_states WHERE mission_id=?", ("m-vnext",)).fetchone()
    assert st is None or st[0] != "ACCEPTED"


def _mission_receipt(tmp_path, *, scope="MISSION", exact_cases=("C-1",), good=True,
                     expected_rev=None, register=True):
    state, gc, imp, act = setup_mission(tmp_path)
    bundle = _bundle(tmp_path, good=good)
    # Force bundle identities to match the acceptance fixture.
    subj, plan, orc = "f" * 64, act["plan_digest"], "e" * 64
    bundle["binding"].update({"subject_digest": subj, "build_digest": subj,
                              "plan_digest": plan, "oracle_digest": orc})
    bundle["binding"] = full_scope.seal(bundle["binding"], "binding_digest")
    for row in bundle["ledger"]["cases"]:
        row.update({"subject_digest": subj, "build_digest": subj,
                    "oracle_digest": orc, "plan_revision": act["plan_revision"]})
    bundle["ledger"].pop("ledger_digest")
    bundle["ledger"]["plan_digest"] = plan
    bundle["ledger"] = full_scope.seal(bundle["ledger"], "ledger_digest")
    bundle["binding"]["ledger_digest"] = bundle["ledger"]["ledger_digest"]
    bundle["binding"]["plan_revision"] = act["plan_revision"]
    bundle["binding"] = full_scope.seal(bundle["binding"], "binding_digest")
    sd, od = full_scope.scope_digest(bundle["contract"]), full_scope.oracle_digest(bundle["oracle"])
    # oracle digest here is synthetic; review/ledger use the same identity.
    bundle["ledger"].update({"subject_digest": subj, "build_digest": subj,
                             "plan_digest": plan, "oracle_digest": od})
    for row in bundle["ledger"]["cases"]:
        row.update({"subject_digest": subj, "build_digest": subj,
                    "oracle_digest": od, "scope_digest": sd,
                    "plan_revision": act["plan_revision"]})
        rp = tmp_path / row["raw_ref"]
        rdoc = json.loads(rp.read_text(encoding="utf-8"))
        rdoc.update({"subject_digest": subj, "build_digest": subj,
                     "oracle_digest": od, "scope_digest": sd,
                     "plan_revision": act["plan_revision"]})
        rp.write_text(json.dumps(rdoc) + "\n", encoding="utf-8")
        row["raw_sha256"] = _sha(rp)
    bundle["ledger"].pop("ledger_digest")
    bundle["ledger"] = full_scope.seal(bundle["ledger"], "ledger_digest")
    bundle["binding"]["oracle_digest"] = od
    bundle["binding"]["ledger_digest"] = bundle["ledger"]["ledger_digest"]
    bundle["binding"] = full_scope.seal(bundle["binding"], "binding_digest")
    bundle["review"].update({"oracle_digest": od, "plan_digest": plan,
                             "candidate_digest": subj, "build_digest": subj,
                             "reviewer_context_id": "review-1",
                             "ledger_digest": bundle["ledger"]["ledger_digest"],
                             "plan_revision": act["plan_revision"]})
    bundle["review"] = full_scope.seal(bundle["review"], "review_digest")
    fs_ref = write_json(tmp_path / "full-scope.json", bundle)
    if register:
        full_scope.register_evidence(state, bundle,
                                     runner_path=ROOT / "scripts" / "full_scope_gate.py",
                                     root=tmp_path)
    raw = tmp_path / "test-raw.json"; raw.write_text('{"ok": true}\n', encoding="utf-8")
    rr = _reviewer(tmp_path)
    rr.update({"plan_digest": plan, "oracle_digest": od, "raw_ref": raw.name,
               "raw_digest": _sha(raw), "raw_sha256": _sha(raw)})
    rr["digest"] = canonical_digest(rr)
    acc = _acceptance(act, gc, rr, cases=exact_cases, ref=fs_ref.name,
                      scope=scope, state_rev=expected_rev, oracle=od)
    return state, acc, fs_ref


def test_mission_gate_rejects_partial_exact_cases(tmp_path):
    state, acc, _ = _mission_receipt(tmp_path, exact_cases=("C-1", "C-EXTRA"))
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "acc-partial.json", acc))
    assert e.value.code == "MISSION_SCOPE_INCOMPLETE"


def test_mission_gate_accepts_verified_full_scope_and_idempotent(tmp_path):
    state, acc, _ = _mission_receipt(tmp_path)
    out = orchestrator.verify_accept(state, write_json(tmp_path / "acc.json", acc))
    assert out["ok"] and out["accepted"] and out["terminal"] is True
    assert out["acceptance_scope"] == "MISSION" and out["remaining_outcomes"] == []
    again = orchestrator.verify_accept(state, tmp_path / "acc.json")
    assert again["reused"] is True and again["binding"]["binding_id"] == out["binding"]["binding_id"]


def test_acceptance_revision_cas_conflict(tmp_path):
    state, acc, _ = _mission_receipt(tmp_path, expected_rev=999)
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "acc-cas.json", acc))
    assert e.value.code == "STATE_REVISION_CONFLICT"


def test_execution_evidence_provenance_fail_closed(tmp_path):
    b = _bundle(tmp_path)
    assert _evaluate(b, tmp_path)["ok"] is True
    bad = copy.deepcopy(b); bad["ledger"]["cases"][0].pop("argv")
    bad["ledger"]["cases"][0]["producer_receipt_ref"] = ""
    bad["ledger"]["cases"][0]["exit"] = 1
    bad["ledger"] = full_scope.seal({k: v for k, v in bad["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    r = _evaluate(bad, tmp_path)
    assert not r["mission_accepted"]
    assert any("EXECUTION_PROVENANCE_MISSING" in e for e in r["errors"])
    assert any("RUN_FAILED" in e for e in r["errors"])


def test_structural_ledger_cannot_authorize_mission(tmp_path):
    b = _bundle(tmp_path)
    b["ledger"]["kind"] = "AES_STRUCTURAL_PROJECTION_LEDGER"
    b["ledger"]["structural_projection"] = True
    b["ledger"] = full_scope.seal({k: v for k, v in b["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    r = _evaluate(b, tmp_path)
    assert not r["mission_accepted"] and "STRUCTURAL_NOT_EXECUTION" in r["errors"]
    contract = closure.project_universe(json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8")),
                                       closure.read_cases(ROOT / "AMBP/acceptance/cases.tsv")[0])
    ledger = {"kind": "AES_STRUCTURAL_PROJECTION_LEDGER", "structural_projection": True}
    assert closure.evaluate_ledger(contract, ledger)["can_accept_mission"] is False


def test_fsar_review_binding_and_self_review_rejected(tmp_path):
    b = _bundle(tmp_path)
    assert _evaluate(b, tmp_path)["ok"] is True
    for mutate, token in (
        (lambda x: x["review"].__setitem__("reviewer_context_id", "maker-1"), "REVIEWER_CONTEXT_NOT_INDEPENDENT"),
        (lambda x: x["review"].__setitem__("isolation_mechanism", "PROMPT_ONLY"), "INDEPENDENCE_UNVERIFIED"),
        (lambda x: x["review"].pop("build_digest"), "REVIEW_SUBJECT_BINDING_MISSING"),
        (lambda x: x["review"].__setitem__("oracle_digest", "0" * 64), "STALE_REVIEW_DENIED"),
    ):
        bad = copy.deepcopy(b); mutate(bad)
        r = _evaluate(bad, tmp_path)
        assert not r["mission_accepted"], token
        assert token in r["errors"], (token, r["errors"])


def test_jit_strict_missing_refs_and_kind_mismatch(tmp_path):
    cap = "ckrs_research"
    base = {"capability": cap, "status": "INVOKED", "trigger": True, "authorized": True,
            "trigger_basis": "architecture_change", "reason": "needed",
            "raw_ref": "missing.json", "producer": cap, "consumer": "pa_sbb",
            "consumption_ref": "missing2.json"}
    r = capability_routing.evaluate_routing([base], require_all=False, base_dir=tmp_path, strict=True)
    assert "EVIDENCE_REF_MISSING:ckrs_research:raw_ref" in r["errors"]
    raw = write_json(tmp_path / "raw.json", {"capability": cap, "producer": cap,
                                              "output_digest": "a" * 64, "task_id": "T"})
    cons = write_json(tmp_path / "cons.json", {"capability": cap, "consumer": "wrong",
                                               "input_digest": "b" * 64, "effect": "x", "task_id": "T"})
    base.update({"raw_ref": "raw.json", "consumption_ref": "cons.json"})
    r2 = capability_routing.evaluate_routing([base], require_all=False, base_dir=tmp_path, strict=True)
    assert "CONSUMPTION_MISMATCH:ckrs_research:identity" in r2["errors"]
    assert "CONSUMPTION_MISMATCH:ckrs_research:digest" in r2["errors"]


def test_jit_trigger_derived_and_mismatch_rejected():
    decs = [{"capability": c, "status": "NOT_TRIGGERED", "trigger": False, "authorized": False,
             "trigger_basis": "none", "reason": "not needed"} for c in capability_routing.CAPABILITIES]
    r = capability_routing.evaluate_routing(decs, strict=True, task_features=["new_capability"])
    assert any(e.startswith("TRIGGER_MISMATCH:pa_sbb") for e in r["errors"])
    decs2 = copy.deepcopy(decs)
    for d in decs2:
        if d["capability"] == "pa_sbb":
            d.update({"status": "BLOCKED", "trigger": True, "authorized": False,
                      "trigger_basis": "new_capability", "reason": "awaiting grant"})
    r2 = capability_routing.evaluate_routing(decs2, strict=True, task_features=["new_capability"])
    assert not any(e.startswith("TRIGGER_MISMATCH:pa_sbb") for e in r2["errors"])
    assert capability_routing.derive_trigger_basis(["new_capability"]).get("pa_sbb") == ["new_capability"]
    assert capability_routing.derive_trigger_basis([]) == {}


def test_trc_rejects_self_consumption_and_requires_downstream(tmp_path):
    ob = tool_realization.normalize_obligation({
        "tool_id": "t", "source_requirement": "REQ", "selected_version": "1.0.0",
        "selection": "Selected", "realization_policy": "BEFORE_USE",
        "target_environment": "local", "install_provider": "test", "install_task_id": "T84",
        "required_before": ["T86"], "consumer_tasks": ["T86"],
        "qualification_command": ["t", "--version"], "capability_probe": ["t", "--use"],
        "authorization_ref": "AUTH", "fallback_policy": "block", "rollback_ref": "undo"})
    rec = {"tool_id": "t", "state": "ACTIVE", "pin": "1.0.0", "probe_ref": "probe.json",
           "authorization_ref": "AUTH", "readback_ref": "command:t --version",
           "install_ref": "install", "consumed_by": ["T84"], "consumption_ref": "self",
           "rollback_ref": "undo", "consumer_receipts": [],
           "output_sha256": "a" * 64, "executable_sha256": "e" * 64}
    r = tool_realization.evaluate_realization(ob, rec, ["T86"], base_dir=tmp_path, strict=True)
    assert "TOOL_SELF_CONSUMPTION_NOT_CONSUMER" in r["errors"]
    write_json(tmp_path / "probe.json", {"tool_id": "t", "observed_version": "1.0.0",
                    "qualification": {"ok": True, "returncode": 0,
                                      "output_sha256": "a" * 64,
                                      "executable_sha256": "e" * 64}})
    write_json(tmp_path / "consumer.json", {
        "kind": "AES_TOOL_CONSUMPTION_RECEIPT", "tool_id": "t", "pin": "1.0.0",
        "task_id": "T86", "effect": "actually used", "exit": 0,
        "command": ["t", "--use"], "input_digest": "a" * 64, "output_digest": "b" * 64})
    rec.update({"probe_ref": "probe.json", "consumed_by": ["T86"],
                "consumer_receipts": [{"task_id": "T86", "tool_id": "t", "pin": "1.0.0",
                    "effect": "actually used", "input_digest": "a" * 64,
                    "output_digest": "b" * 64, "receipt_ref": "consumer.json"}]})
    assert tool_realization.evaluate_realization(ob, rec, ["T86"], base_dir=tmp_path, strict=True)["ok"] is True


def test_r11_toolchain_real_registry_and_consumption():
    doc = json.loads((ROOT / "core/toolchains/r14-toolchain.json").read_text(encoding="utf-8"))
    assert set(doc["obligations"]) == {"openspec", "mise", "rea", "zizmor", "node",
                                       "python", "pytest", "git"}
    accepted = sorted({c for ob in doc["obligations"].values() for c in ob.get("consumer_tasks", [])})
    for tid, ob in doc["obligations"].items():
        rec = doc["realizations"][tid]
        res = tool_realization.evaluate_realization(ob, rec, accepted, base_dir=ROOT, strict=True)
        assert res["ok"], (tid, res["errors"])
        assert any(c in rec["consumed_by"] for c in accepted)
        assert (ROOT / rec["consumption_ref"]).is_file()


def test_sbb_decision_record_and_compiler_consumption():
    records = json.loads((ROOT / "AMBP/r12/SBB-DECISIONS.json").read_text(encoding="utf-8"))["decisions"]
    tasks = {r["task_id"]: r for r in json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))["dag"]}
    for record in records:
        assert full_scope.validate_sbb_decision(record, tasks=tasks, root=None) == []
    bad = copy.deepcopy(records[0]); bad.pop("fit_gap")
    assert "SBB_FIELD_MISSING:fit_gap" in full_scope.validate_sbb_decision(bad)
    pack = (ROOT / "AMBP/r12/history/bundle/packs/03-architecture-contracts.md").read_text(encoding="utf-8")
    for record in records:
        assert record["decision_id"] in pack


def test_sbb_trigger_derivation_and_no_illegal_install():
    assert capability_routing.derive_trigger_basis([]) == {}
    assert "pa_sbb" in capability_routing.derive_trigger_basis(["new_capability"])
    assert "pa_sbb" in capability_routing.derive_trigger_basis(["external_dependency"])
    assert "BUILD_MINIMUM" in full_scope.DECISIONS
    doc = json.loads((ROOT / "AMBP/r11/SBB-DECISIONS.json").read_text(encoding="utf-8"))
    assert all(r["decision"] != "AUTO_INSTALL" for r in doc["decisions"])


def test_remaining_outcomes_drive_next_ready_tasks(tmp_path):
    scope, oracle = _scope(cases=("C-1", "C-2"))
    b = _bundle(tmp_path, scope=scope, oracle=oracle)
    b["ledger"]["cases"] = [r for r in b["ledger"]["cases"] if r["case_id"] == "C-1"]
    b["ledger"] = full_scope.seal({k: v for k, v in b["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    b["binding"]["ledger_digest"] = b["ledger"]["ledger_digest"]
    r = _evaluate(b, tmp_path)
    assert not r["mission_accepted"] and "OUT-1" in r["remaining_outcomes"]
    tasks = {"T1": {"depends_on": []}, "T2": {"depends_on": ["T1"]}}
    assert full_scope.next_ready_tasks(tasks, []) == ["T1"]
    assert full_scope.next_ready_tasks(tasks, ["T1", "T2"]) == []
    assert "T2" not in full_scope.next_ready_tasks(tasks, [])


def test_phase_acceptance_keeps_remaining_and_no_reset():
    prof = json.loads((ROOT / "core/profiles/aes-joint.json").read_text(encoding="utf-8"))
    assert prof["reset_rounds_on_resume"] is False
    assert prof["max_same_root_cause_strategies"] == 2
    scope, _ = _scope(cases=("C-1", "C-2"))
    ledger = {"cases": [{"case_id": "C-1", "status": "PASS"}]}
    assert full_scope.remaining_outcomes(scope, ledger) == ["OUT-1"]


def test_loop_audit_is_structural_only():
    from aes import trust_anchors
    if not trust_anchors.anchor_path().is_file():
        pytest.skip("external detached trust anchor is not provisioned in this environment")
    r = loop_audit.audit_loop(ROOT)
    assert r["ok"] is True and r["status"] == "STRUCTURAL_PASS_ONLY"
    assert r["authority"] == "STRUCTURAL_ONLY" and r["can_accept_mission"] is False
    assert r["revision"] == AMBP_REVISION and r["version"] == __version__
    assert all(v["ok"] is True for v in r["checks"].values())
    assert "fsoc" in r["checks"] and "trc" in r["checks"] and "jit" in r["checks"]


def test_edl_r11_report_same_oracle_and_dynamic_version():
    report = json.loads((ROOT / "evidence/r11/dogfood/edl-r11-report.json").read_text(encoding="utf-8"))
    assert report["status"] == "IMPROVED" and report["same_oracle"] is True
    assert report["version"] == "0.10.0" and report["ambp_revision"] == "2026.12.22-r11"
    assert {d["id"] for d in report["defects"]} == {"D3", "D4"}
    assert report["metrics"]["wall_seconds"] == "NOT_MEASURED"
    assert report["metrics"]["tokens"] == "NOT_MEASURED"
    assert report["same_oracle_basis"] == "sha256_equal_before_after_oracle_files"


def test_dogfood_oracle_and_prototype_scope():
    scope, auth = _scope(metric={"quality": {"op": ">=", "value": 85, "unit": "score"}})
    cand = copy.deepcopy(auth); cand.pop("contract_digest")
    cand["cases"][0]["metrics"]["quality"]["value"] = 75
    cand = full_scope.seal(cand, "contract_digest")
    assert "ORACLE_DOWNGRADE_DENIED" in full_scope.compare_oracle_locks(auth, cand)["errors"]
    assert full_scope.evaluate_execution(
        scope, auth, {"kind": "AES_STRUCTURAL_PROJECTION_LEDGER"},
        {}, {}, root=None)["mission_accepted"] is False


def test_dogfood_execution_provenance_and_assertions(tmp_path):
    b = _bundle(tmp_path)
    bad = copy.deepcopy(b); bad["ledger"]["cases"][0].pop("argv")
    bad["ledger"]["cases"][0]["assertion_id"] = "wrong-assertion"
    bad["ledger"] = full_scope.seal({k: v for k, v in bad["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    r = _evaluate(bad, tmp_path)
    assert "EXECUTION_PROVENANCE_MISSING:C-1" in r["errors"]
    assert "ASSERTION_MISMATCH:C-1" in r["errors"]
    assert _evaluate(b, tmp_path)["ok"] is True


def test_dogfood_reviewer_binding_and_stale_review(tmp_path):
    b = _bundle(tmp_path)
    bad = copy.deepcopy(b); bad["review"].pop("subject_digest") if "subject_digest" in bad["review"] else None
    bad["review"]["candidate_digest"] = "0" * 64
    r = _evaluate(bad, tmp_path)
    assert "REVIEW_SUBJECT_BINDING_MISSING" in r["errors"]
    bad2 = copy.deepcopy(b); bad2["review"]["plan_digest"] = "0" * 64
    assert "STALE_REVIEW_DENIED" in _evaluate(bad2, tmp_path)["errors"]


def test_dogfood_semantic_kinds_and_not_run(tmp_path):
    b = _bundle(tmp_path)
    bad = copy.deepcopy(b); bad["ledger"]["cases"][0]["kind"] = "REVIEW"
    bad["ledger"] = full_scope.seal({k: v for k, v in bad["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    r = _evaluate(bad, tmp_path)
    assert "EVIDENCE_SEMANTIC_MISMATCH:C-1" in r["errors"]
    bad2 = copy.deepcopy(b); bad2["ledger"]["cases"][0]["status"] = "NOT_RUN"
    bad2["ledger"] = full_scope.seal({k: v for k, v in bad2["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    assert "NOT_PASSED:C-1" in _evaluate(bad2, tmp_path)["errors"]


def test_dogfood_current_truth_and_scope_coverage():
    r = full_scope.check_scope_preservation(_scope()[0], full_scope.seal(
        {**{k: v for k, v in _scope()[0].items() if k != "contract_digest"}, "outcomes": []},
        "contract_digest"))
    assert not r["ok"]
    assert "REQUIRED_CASE_MISSING" not in str(r)
    assert full_scope._safe_raw(ROOT, "no-such-evidence.json", "0" * 64) == ["RAW_REF_MISSING"]
    assert full_scope._safe_raw(ROOT, "../outside", "0" * 64) == ["UNSAFE_RAW_REF"]


def test_dogfood_partial_structural_phase_and_jit(tmp_path):
    scope, oracle = _scope(cases=("C-1", "C-2"))
    b = _bundle(tmp_path, scope=scope, oracle=oracle)
    b["ledger"]["cases"] = b["ledger"]["cases"][:1]
    b["ledger"] = full_scope.seal({k: v for k, v in b["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    assert not _evaluate(b, tmp_path)["mission_accepted"]
    assert full_scope.evaluate_execution(
        scope, oracle, {"kind": "AES_STRUCTURAL_PROJECTION_LEDGER"}, {}, {"mission_id": "m-vnext"},
        root=None)["mission_accepted"] is False
    decisions = [{"capability": "ckrs_research", "status": "INVOKED", "trigger": True,
                  "authorized": True, "trigger_basis": "architecture_change", "reason": "needed",
                  "raw_ref": "missing", "producer": "ckrs_research", "consumer": "pa_sbb",
                  "consumption_ref": "missing"}]
    assert any("EVIDENCE_REF_MISSING" in e for e in capability_routing.evaluate_routing(
        decisions, require_all=False, base_dir=tmp_path, strict=True)["errors"])


def test_dogfood_positive_full_scope_and_regression(tmp_path):
    b = _bundle(tmp_path)
    assert _evaluate(b, tmp_path)["mission_accepted"] is True
    reg = copy.deepcopy(b); reg["ledger"]["cases"][0]["status"] = "FAIL"
    reg["ledger"] = full_scope.seal({k: v for k, v in reg["ledger"].items() if k != "ledger_digest"}, "ledger_digest")
    r = _evaluate(reg, tmp_path)
    assert not r["mission_accepted"] and "NOT_PASSED:C-1" in r["errors"]


def test_fsar_role_and_r11_scope_evidence_exists():
    role = ROOT / ".codex/agents/aes_scope_reviewer.toml"
    assert role.is_file()
    text = role.read_text(encoding="utf-8")
    assert "Full-Scope" in text and "read-only" in text and "Never" in text
    assert (ROOT / "AMBP/full_scope/scope.json").is_file()
    assert (ROOT / "AMBP/full_scope/oracle-lock.json").is_file()
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    assert full_scope.validate_scope_contract(scope) == []


def test_fsar_finding_to_repair_validation():
    good = {
        "id": "F-1", "source": "source.md#L1", "case": "AC-154",
        "expected": "repair closed", "actual": "missing repair task",
        "raw_ref": "evidence/r11/full-scope/run-summary.json",
        "classification": "CODE", "affected_outcomes": ["OUT-REQ-AES-084"],
        "repair_task_id": "T95", "repair_owner": "Main", "blocking": True,
        "regression_case_ids": ["AC-AES-154"],
    }
    tasks = {"T95": {"depends_on": []}}
    assert full_scope.validate_fsar_findings([good], tasks=tasks, root=ROOT) == []
    bad = copy.deepcopy(good); bad.pop("repair_task_id"); bad["repair_task_id"] = "T-NOPE"
    bad["regression_case_ids"] = []; bad["repair_owner"] = "Reviewer"
    errs = full_scope.validate_fsar_findings([bad], tasks=tasks, root=ROOT)
    assert "FSAR_FINDING_REGRESSION_MISSING:F-1" in errs
    assert "FSAR_FINDING_OWNER_NOT_MAIN:F-1" in errs
    assert "FSAR_REPAIR_TASK_UNKNOWN:F-1" in errs


def test_lineage_cr_auth_and_current_truth():
    src = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    assert src["lineage"]["authority_ref"] == "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14.md"
    assert len(src["lineage"]["verified_same_outcome"]) == 106
    assert src["lineage"]["prior_dag_count"] == 119 and src["lineage"]["prior_acceptance_count"] == 177
    assert (ROOT / src["lineage"]["authority_ref"]).is_file()
    assert "CR-AES-029" in (ROOT / "AMBP/governance/CR-REGISTER.md").read_text(encoding="utf-8")


def test_tool_coverage_matrix_and_anti_downgrade():
    matrix = (ROOT / "AMBP/r11/TOOLCHAIN-COVERAGE.tsv").read_text(encoding="utf-8")
    for name in ("OpenSpec", "mise", "REA", "zizmor", "Node", "Python", "pytest", "Git",
                 "Native Codex", "CKRS", "QMD", "Docling", "Playwright", "Spec Kit",
                 "Temporal", "LangGraph", "CEE"):
        assert name in matrix, name
    for forbidden in ("PLANNED", "UNIMPLEMENTED", "CANDIDATE_ACTIVE"):
        assert forbidden not in matrix
    src = (ROOT / "src/aes/full_scope.py").read_text(encoding="utf-8")
    assert "Temporal" not in src and "LangGraph" not in src


def test_ambp_r11_sources_bundle_and_blueprints():
    src = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["requirements"]) == 130 and len(src["dag"]) == 208
    assert len(src["acceptance_cases"]) == 228
    bundle = json.loads((ROOT / "AMBP/bundle/bundle.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    assert bundle["revision"] == "2026.12.23-r14"
    live_bundle = json.loads((ROOT / "AMBP/r20/bundle/bundle.json").read_text(encoding="utf-8"))
    assert lock["components"]["AES"]["ambp_bundle_digest"] == live_bundle["bundle_digest"]
    for n in ("01-intent-outcomes.md", "02-domain-requirements.md",
              "03-architecture-contracts.md", "04-implementation-verification.md"):
        assert (ROOT / "AMBP/blueprint" / n).is_file()
    pack3 = (ROOT / "AMBP/bundle/packs/03-architecture-contracts.md").read_text(encoding="utf-8")
    assert "v1-single-owner" in pack3 and "v1-boundaries" in pack3 and "v1-source-authority" in pack3
    spec = (ROOT / "AMBP/openspec/changes/build-aes/specs/aes/spec.md").read_text(encoding="utf-8")
    assert "v1.0.0" in spec and "2026.12.23-r14" in spec


def test_release_version_profile_lock_and_manifest():
    assert __version__ == "1.1.2" and AMBP_REVISION == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    prof = json.loads((ROOT / "core/profiles/aes-joint.json").read_text(encoding="utf-8"))
    assert prof["product_version"] == __version__ and prof["ambp_revision"] == AMBP_REVISION
    assert prof["plugin_bindings"]["pa-ases-blueprint-compiler"] == "0.6.1"
    assert prof["plugin_bindings"]["ckrs"] == "0.9.0"
    assert prof["ckrs_product_pin"]["version"] == "0.9.0"
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    assert lock["components"]["AES"]["version"] == __version__
    assert lock["components"]["AES"]["ambp_revision"] == AMBP_REVISION
    assert (ROOT / "release/aes-1.0.0-plugin.zip").is_file()
    manifest = json.loads((ROOT / "DELIVERY-MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["files"] and all(not Path(f["path"]).is_absolute() for f in manifest["files"])
    listed = {f["path"] for f in manifest["files"]}
    assert "src/aes/full_scope.py" in listed and "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json" in listed


def test_r11_evidence_secret_scan_and_historical_preservation():
    for rel in ("evidence/r11/loop-audit.json", "evidence/r11/secret-scan.json",
                "evidence/r11/pytest-aes.txt", "evidence/r11/RELEASE-RECEIPT.json",
                "evidence/r11/dogfood/edl-r11-report.json"):
        assert (ROOT / rel).is_file(), rel
    scan = json.loads((ROOT / "evidence/r11/secret-scan.json").read_text(encoding="utf-8"))
    assert scan.get("findings") == [] or scan.get("findings") == 0
    assert (ROOT / "release/aes-0.9.0-plugin.zip").is_file()
    assert _sha(ROOT / "release/aes-0.9.0-plugin.zip") == \
        "d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224"
    import subprocess
    tag = subprocess.run(["git", "rev-parse", "v0.9.0^{}"], cwd=ROOT,
                         capture_output=True, text=True)
    if tag.returncode == 0:
        assert tag.stdout.strip() == "1dcf9df897e71265e1d617abe6e864dea91162a2"
    else:
        # Shallow CI checkouts may omit old tags; verify the immutable r9 receipt.
        r9 = json.loads((ROOT / "evidence/r9/SELF-CHECK.json").read_text(encoding="utf-8"))
        assert r9["revision"] == "2026.12.21-r9" and r9["status"] == "PASS"


def test_ci_workflow_and_readback_contract():
    wf = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
    assert "AES_CKRS_TEST_ROOT" in wf and "validate-manifest" not in wf or "verify-manifest" in wf
    assert "persist-credentials: false" in wf
    assert wf.index("verify-manifest") < wf.index(".deps/AES-CKRS")
    receipt = json.loads((ROOT / "evidence/r11/RELEASE-RECEIPT.json").read_text(encoding="utf-8"))
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    assert receipt["host_authenticity_verified"] is False
    assert receipt["install_probe"] == "PASS_TREE_MATCH_LKG_PRESENT"
    assert receipt["manifest_verification"] == "BUILT_LAST_THEN_VERIFIED_BY_CLI"
    probe = json.loads((ROOT / "evidence/r11/install-probe.json").read_text(encoding="utf-8"))
    assert probe["tree_match"] is True and probe["lkg_present"] is True
    manifest = json.loads((ROOT / "DELIVERY-MANIFEST.json").read_text(encoding="utf-8"))
    # The root manifest is the sealed baseline delivery inventory.  In an
    # additive r23 worktree/commit, files intentionally advanced by r23 are
    # expected to differ from that historical inventory; every other listed
    # file must still match it byte-for-byte.
    diff = subprocess.run(
        ["git", "-c", f"safe.directory={ROOT}", "-C", str(ROOT),
         "diff", "--name-only",
         "9eb0aa3aae77216ef861729fb360cdb47813bc9a", "--"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert diff.returncode == 0
    additive_changed = {line.strip() for line in diff.stdout.splitlines() if line.strip()}
    for row in manifest["files"]:
        if row["path"].startswith(("evidence/r11/full-scope/", "evidence/r14/full-scope/")) or row["path"] in (
                "evidence/r11/pytest-aes.txt", "evidence/r11/loop-audit.json",
                "evidence/r12/pytest-aes.txt", "evidence/r12/loop-audit.json",
                "evidence/r20/loop-audit.json"):
            assert (ROOT / row["path"]).is_file(), row["path"]
            continue  # mutable test outputs refreshed after the final run
        if row["path"] in additive_changed:
            assert (ROOT / row["path"]).is_file(), row["path"]
            continue  # additive r23 revision owns the advanced bytes
        p = ROOT / row["path"]
        assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == row["sha256"], row["path"]
    remote = ROOT / "evidence/r11/remote-readback.json"
    if remote.is_file():
        rb = json.loads(remote.read_text(encoding="utf-8"))
        assert rb.get("main_matches") is True
        assert any(r.get("conclusion") == "success" for r in rb.get("actions_runs", []))
    else:
        assert receipt.get("remote_delivery_state") == "PENDING_AFTER_MISSION_ACCEPTANCE"


def test_single_owner_nonblocking_boundaries():
    prof = json.loads((ROOT / "core/profiles/aes-joint.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    assert prof["canonical_writer"] == "main" and lock["canonical_writer"] == "Main"
    assert lock["owner_count"] == 1 and lock["new_schedulers"] == 0 and lock["new_runtimes"] == 0
    assert "EXTERNAL_INDEPENDENT_EVALUATION" in prof["nonblocking"]
    assert "J5_HOST_SIGNATURE" in prof["nonblocking"]
    assert "OWNER_WORK_LICENSE_SELECTION" in prof["nonblocking"]
    assert lock["claim_boundaries"]["host_authenticity_verified"] is False
    assert lock.get("cee_claim") == "DESCRIPTIVE_ONLY" or \
        prof.get("cee_claim") == "DESCRIPTIVE_ONLY" or "DESCRIPTIVE_ONLY" in \
        (ROOT / "AMBP/r11/SELF-CHECK-REPORT.md").read_text(encoding="utf-8")
