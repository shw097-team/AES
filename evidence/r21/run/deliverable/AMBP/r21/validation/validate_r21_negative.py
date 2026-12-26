#!/usr/bin/env python3
"""Destructive mutation harness for AMBP r21.

Every mutant runs in an isolated temporary copy of the minimal AES skeleton.
The sealed repository is never modified. Output is stdout unless --out is given.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
REPO = HERE.parents[5]
VAL = HERE.parent / "validate_r21.py"
WS = REPO.parent


def _load_validator():
    spec = importlib.util.spec_from_file_location("validate_r21_neg", VAL)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _write_json(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def _edit_json(p: Path, fn) -> None:
    obj = _read(p)
    fn(obj)
    _write_json(p, obj)


def _edit_tsv(p: Path, fn) -> None:
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    fields = list(rows[0].keys())
    rows = fn(rows)
    with p.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def _append(p: Path, text: str) -> None:
    p.write_bytes(p.read_bytes() + text.encode("utf-8"))


def _replace_once(p: Path, old: str, new: str) -> None:
    txt = p.read_text(encoding="utf-8")
    if old not in txt:
        raise AssertionError(f"text not found in {p}: {old}")
    p.write_text(txt.replace(old, new, 1), encoding="utf-8", newline="\n")


# --- Mutators -------------------------------------------------------------
def m_revision(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", lambda o: o.__setitem__("revision", "wrong"))


def m_closure_status(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-CLOSURE-RECEIPT.json",
               lambda o: o.__setitem__("status", "WRONG"))


def m_drop_req(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", lambda o: o["requirements"].pop())


def m_new_ac_status(a: Path):
    def f(o):
        next(x for x in o["acceptance_cases"] if x["id"] == "AC-AES-316")["status"] = "PASS_TESTED"
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_drop_src_dag(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", lambda o: o["dag"].pop())


def m_base_ref(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", lambda o: o.__setitem__("base_ref", "wrong"))


def m_r20_sources(a: Path):
    _append(a / "AMBP/r20/sources.json", " ")


def m_r20_file(a: Path):
    _append(a / "AMBP/r20/README.md", "\nTAMPER\n")


def m_r19_file(a: Path):
    _append(a / "AMBP/r19/README.md", "\nTAMPER\n")


def m_dag_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", lambda rows: rows[:-1])


def m_dag_cycle(a: Path):
    def f(rows):
        next(r for r in rows if r["task_id"] == "T239")["depends_on"] = "T240"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", f)


def m_dag_unknown(a: Path):
    def f(rows):
        next(r for r in rows if r["task_id"] == "T239")["depends_on"] = "T999"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", f)


def m_final_dep(a: Path):
    def f(rows):
        next(r for r in rows if r["task_id"] == "T288")["depends_on"] = "T282;T283;T284;T285;T286"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", f)


def m_gate_dep(a: Path):
    def f(rows):
        r = next(r for r in rows if r["task_id"] == "T282")
        r["depends_on"] = ";".join(d for d in r["depends_on"].split(";") if d != "T239")
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", f)


def m_gate_status(a: Path):
    def f(rows):
        rows[0]["implementation_status"] = "DONE"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/GATE-TASKS.tsv", f)


def m_case_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/acceptance/cases.tsv", lambda rows: rows[:-1])


def m_case_new_status(a: Path):
    def f(rows):
        next(r for r in rows if r["case_id"] == "AC-AES-316")["status"] = "PASS_TESTED"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/acceptance/cases.tsv", f)


def m_case_old_status(a: Path):
    def f(rows):
        next(r for r in rows if r["case_id"] == "AC-AES-01")["status"] = "PLANNED_FOR_CONSTRUCTION"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/acceptance/cases.tsv", f)


def m_trace_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/TRACEABILITY.tsv", lambda rows: rows[:-1])


def m_trace_fake(a: Path):
    def f(rows):
        rows[-1]["requirement"] = "REQ-AES-999"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/TRACEABILITY.tsv", f)


def m_wp_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", lambda rows: rows[:-1])


def m_wp_done(a: Path):
    def f(rows):
        rows[0]["implementation_status"] = "DONE"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", f)


def m_cr_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv", lambda rows: rows[:-1])


def m_cr_owner_decision(a: Path):
    def f(rows):
        rows[0]["owner_decision_required"] = "true"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv", f)


def m_policy_cross_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/policy/POLICY-CROSSWALK.tsv", lambda rows: rows[:-1])


def m_policy_cross_unknown(a: Path):
    def f(rows):
        rows[0]["convergence_wps"] = "WP-99Z"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/policy/POLICY-CROSSWALK.tsv", f)


def m_policy_cross_task(a: Path):
    def f(rows):
        rows[0]["convergence_tasks"] = "T999"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/policy/POLICY-CROSSWALK.tsv", f)


def m_contract_scope_reduce(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o.__setitem__("scope_reduction_allowed", True))


def m_contract_drop_wp(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o["required_wp_ids"].pop())


def m_contract_partial(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o.__setitem__("partial_acceptance_allowed", True))


def m_contract_gate(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o["required_gate_task_ids"].pop())


def m_decision_pending(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o.__setitem__("pending_owner_decisions", ["D-X"]))


def m_decision_drop_conflict(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["conflicts"].pop())


def m_decision_pending_d2(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["d1_d6"]["D2"].__setitem__("status", "PENDING"))


def m_policy_effective(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o.__setitem__("effective", False))


def m_policy_forbid_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["forbid_list"].pop())


def m_policy_hardcap(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["budget_model"]["hard_caps"]["tool_calls"].__setitem__("single_max", 100))


def m_policy_unknown_field(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o.__setitem__("unexpected_r21_field", True))


def m_policy_admission_digest(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-POLICY-ADMISSION.json",
               lambda o: o.__setitem__("policy_pack_digest", "0" * 64))


def m_policy_owner_count(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["owner_model"].__setitem__("owner_count", 2))


def m_policy_calibration(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["budget_model"]["calibration"].__setitem__("values_adopted", True))


def m_tool_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", lambda o: o["tools"].pop(0))


def m_tool_downgrade(a: Path):
    def f(o):
        t = next(x for x in o["tools"] if x.get("disposition") == "ACTIVE_REQUIRED")
        t["disposition"] = "SUPPORT_ONLY"
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_opa_active(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "policy-opa")["disposition"] = "ACTIVE_REQUIRED"
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_tool_rule_blank(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "policy-opa")["anti_degradation_rule"] = ""
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_bundle_pack(a: Path):
    _append(a / "evidence/r21/AMBP/r21/bundle/packs/01-intent-outcomes.md", "\nTAMPER\n")


def m_bundle_extra(a: Path):
    (a / "evidence/r21/AMBP/r21/bundle/extra.txt").write_text("extra\n", encoding="utf-8")


def m_bundle_digest(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/bundle/bundle.json",
               lambda o: o.__setitem__("bundle_digest", "0" * 64))


def m_ledger_quote(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json",
               lambda o: o["atoms"][0].__setitem__("quote", "tampered quote"))


def m_ledger_projection(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json",
               lambda o: o.__setitem__("projections", []))


def m_trusted_pin(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/TRUSTED-PINS.json",
               lambda o: next(iter(o.values())).__setitem__("text_sha256", "0" * 64))


def m_raw_turn(a: Path):
    _append(a / "evidence/r21/AMBP/r21/evidence/RAW-OWNER-TURN-2026-12-27.txt", "\nTAMPER\n")


def m_scope_outcome(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/scope.json",
               lambda o: o["outcomes"].pop())


def m_scope_intent(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/scope.json",
               lambda o: o.__setitem__("intent_ledger_digest", "0" * 64))


def m_oracle_case(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/oracle-lock.json",
               lambda o: o["cases"].pop())


def m_closure_bundle(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-CLOSURE-RECEIPT.json",
               lambda o: o.__setitem__("r21_bundle_digest", "0" * 64))


def m_closure_tools(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-CLOSURE-RECEIPT.json",
               lambda o: o.__setitem__("tool_count", 0))


def m_closure_pending(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-CLOSURE-RECEIPT.json",
               lambda o: o.__setitem__("pending_owner_decisions", ["D-X"]))


def m_mirror(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/MIRROR-SYNC.json",
               lambda o: o.__setitem__("r21_tree_digest", "0" * 64))


def m_source_sha(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json",
               lambda o: o["sources"][0].__setitem__("sha256", "0" * 64))


def m_source_original(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json",
               lambda o: o["sources"][0].__setitem__("original_ref", ""))


def m_source_count(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json",
               lambda o: o.__setitem__("count", 999))


def m_audit_axis(a: Path):
    p = a / "evidence/r21/AMBP/r21/evidence/R21-AUDIT-REPORT.md"
    txt = p.read_text(encoding="utf-8")
    p.write_text(txt.replace("治理過重", "治理較重"), encoding="utf-8", newline="\n")


def m_gap_blocking(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-GAP-REGISTER.json",
               lambda o: o.__setitem__("blocking_for_ambp", ["blocked"]))


def m_runtime_bump(a: Path):
    _replace_once(a / "src/aes/__init__.py", '__version__ = "1.1.2"', '__version__ = "1.2.0"')


def m_authority_token(a: Path):
    _replace_once(a / "evidence/r21/AMBP/r21/OWNER-AUTHORIZATION-2026-12-27.md",
                  "不建立待 Owner 裁決清單", "待 Owner 決定")


def m_phase_mismatch(a: Path):
    def f(rows):
        rows[0]["g_phase"] = "G3"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", f)


def m_errata_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["errata"].pop())


def m_root_cause_detail(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["root_causes"][0].__setitem__("adopted_in_acs", []))


def m_conflict_detail(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["conflicts"][0].__setitem__("reason_zh", ""))


def m_decision_tsv_drop(a: Path):
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.tsv",
              lambda rows: rows[:-1])


def m_policy_forbid_category(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["forbid_list"][0].pop("category"))


def m_policy_facts_field(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["facts_model"]["required_fields"].remove("egress_class"))


def m_policy_activation_threshold(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["activation_model"]["tunable_thresholds"].__setitem__("sample_count", 30))


def m_policy_ttl_nonnull(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["escalation"]["package"].__setitem__("approval_ttl_seconds_max", 900))


def m_policy_schema_id(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.schema.json",
               lambda o: o.__setitem__("$id", "urn:aes:owner-policy-pack:v0.2-draft:schema"))


def m_receipt_family_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o["receipt_families"].pop())


def m_closure_definition_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o["closure_definitions"].pop("ACCEPTANCE_CLOSURE", None))


def m_oracle_unowned(a: Path):
    def f(o):
        o["cases"][0]["test_node"] = "tests/unowned_missing.py::test_x"
        o["cases"][0]["assertion_id"] = "tests/unowned_missing.py::test_x#" + o["cases"][0]["id"]
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/oracle-lock.json", f)


def m_wp_ac_unbound(a: Path):
    def f(rows):
        r = rows[0]
        r["acceptance_cases"] = ";".join(
            x for x in r["acceptance_cases"].split(";") if x != r["dedicated_wp_acceptance_case"]
        )
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", f)


def m_wp_ac_clause(a: Path):
    def f(rows):
        rows[0]["acceptance"] = rows[0]["acceptance"] + " | extra unsupported acceptance clause"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv", f)


def m_case_source_mismatch(a: Path):
    def f(rows):
        rows[-1]["expected"] = "tampered expected versus sources.json"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/acceptance/cases.tsv", f)


def m_source_trace_drop(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json",
               lambda o: o["requirement_traceability"].pop())


def m_source_trace_mismatch(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json",
               lambda o: o["requirement_traceability"][159].__setitem__("tasks", "T999"))


def m_gate_policy_class(a: Path):
    def f(rows):
        rows[0]["policy_class_id"] = "DC-WRONG"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/GATE-TASKS.tsv", f)


def m_completion_131(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json",
               lambda o: o["completion_predicate"].__setitem__(
                   "all_131_r21_dag_tasks_or_wp_gates_done", True))


def m_write_scope_overlap(a: Path):
    p = a / "evidence/r21/AMBP/r21/dag.tsv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    src = next(r for r in rows if r["task_id"] == "T245")["write_scope"]
    def f(rs):
        next(r for r in rs if r["task_id"] == "T250")["write_scope"] = src
        return rs
    _edit_tsv(p, f)


def m_gate_order(a: Path):
    def f(rows):
        r = next(x for x in rows if x["task_id"] == "T283")
        r["depends_on"] = ";".join(x for x in r["depends_on"].split(";") if x != "T282")
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", f)


def m_openfga_candidate(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "policy-openfga")["disposition"] = "CANDIDATE_EVAL"
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_policy_bundle_digest(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/POLICY-BUNDLE-V1.json",
               lambda o: o.__setitem__("policy_pack_digest", "0" * 64))


def m_scope_authority_ref(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/scope.json",
               lambda o: o.__setitem__("owner_authority_ref", "evidence/r21/AMBP/r21/WRONG.md"))


def m_scope_source_ref(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/scope.json",
               lambda o: o.__setitem__("source_manifest_ref", "evidence/r21/AMBP/r21/WRONG.json"))


def m_runbook_negative_root(a: Path):
    _append(a / "evidence/r21/AMBP/r21/IMPLEMENTATION-ENTRY.md",
            "\npython -B validate_r21_negative.py --root .\n")


def m_decision_status_d3_topic(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["d1_d6"]["D3"].__setitem__("status", "ADOPTED_POLICY_PREDICATE"))


def m_decision_resolution_code_missing(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json",
               lambda o: o["d1_d6"]["D1"].__setitem__("resolution_code", ""))


def m_decision_tsv_bad_status(a: Path):
    def f(rows):
        next(x for x in rows if x["record_id"] == "D4")["status"] = "ADOPTED_POLICY_PREDICATE"
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.tsv", f)


def m_tool_owner_blank(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "codex-native")["owner"] = ""
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_tool_acceptance_blank(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "policy-opa")["acceptance"] = ""
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_tool_old_field_mutated(a: Path):
    def f(o):
        next(x for x in o["tools"] if x.get("id") == "codex-native")["rollback"] = "CHANGED"
    _edit_json(a / "evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json", f)


def m_wp_dag_projection_drop(a: Path):
    def f(rows):
        r = next(x for x in rows if x["source_wp"] == "WP-00B")
        r["acceptance_cases"] = ";".join(
            x for x in r["acceptance_cases"].split(";") if x != "AC-AES-370"
        )
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", f)


def m_policy_facts_action_kind(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json",
               lambda o: o["facts_model"]["required_fields"].remove("action_kind"))


def m_policy_forbid_all_action(a: Path):
    def f(o):
        for rule in o["forbid_list"]:
            rule["category"] = "ACTION"
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json", f)


def m_policy_forbid_semantic_fb08(a: Path):
    def f(o):
        next(r for r in o["forbid_list"]
             if r.get("rule_id") == "FB-08-DISABLE-AUDIT-CORE")["category"] = "ACTION"
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json", f)


def m_gate_policy_bundle_ref(a: Path):
    _edit_json(a / "evidence/r21/AMBP/r21/policy/GATE-POLICY-BINDINGS.json",
               lambda o: o["gate_bindings"][0].__setitem__(
                   "policy_bundle_ref",
                   "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"))


def m_outcome_metric_threshold(a: Path):
    def f(o):
        next(m for m in o["metrics"]
             if m.get("id") == "M-CONVERGENCE-ROUNDS-MAX")["threshold"] = 7
    _edit_json(a / "evidence/r21/AMBP/r21/full_scope/CONVERGENCE-OUTCOME-METRICS.json", f)


def m_outcome_ac_coverage(a: Path):
    def f(o):
        for c in o["acceptance_cases"]:
            if c.get("requirement") == "REQ-AES-166" and "≥50%" in str(c.get("expected") or ""):
                c["expected"] = c["expected"].replace("≥50%", "大幅")
                break
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_source_obligation_vm_muse(a: Path):
    def f(o):
        for c in o["acceptance_cases"]:
            if "test_wp_wp_05a" in str(c.get("verification") or ""):
                c["expected"] = c["expected"].replace("VM Muse", "VM")
                break
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_source_metric_drop(a: Path):
    def f(o):
        for c in o["acceptance_cases"]:
            if "test_wp_wp_05a" in str(c.get("verification") or ""):
                c["expected"] = c["expected"].replace("matrix_pass_rate_by_site", "matrix_metric")
                break
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_redteam_token_drop(a: Path):
    def f(o):
        for c in o["acceptance_cases"]:
            if "test_wp_wp_pp_13" in str(c.get("verification") or ""):
                c["expected"] = c["expected"].replace("TOCTOU", "SKIPPED")
                break
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_policy_forbid_swap_semantics(a: Path):
    def f(o):
        r2 = next(r for r in o["forbid_list"]
                  if r.get("rule_id") == "FB-02-ACCEPTANCE-ORACLE-WRITE")
        r3 = next(r for r in o["forbid_list"]
                  if r.get("rule_id") == "FB-03-DELETE-SOLE-COPY")
        r2["category"], r3["category"] = r3["category"], r2["category"]
    _edit_json(a / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json", f)


def m_superseded_clause_reactivated(a: Path):
    def f(o):
        for c in o["acceptance_cases"]:
            if "test_wp_wp_01e2" in str(c.get("verification") or ""):
                c["expected"] = str(c["expected"]) + (
                    " || source summary obligation: 達至少 30 samples 或 2 release cycles 才能提 Owner 啟用。"
                )
                break
    _edit_json(a / "evidence/r21/AMBP/r21/sources.json", f)


def m_superseded_provenance_missing(a: Path):
    def f(o):
        o["work_packages"]["WP-01E2"]["superseded_source_clauses"] = []
    _edit_json(a / "evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json", f)


def m_wp_pp06_title_24h(a: Path):
    bad = "預算帳本（單次/累計/rolling 24h、多單位、防拆單、先預留後結算）"
    for rel, key, wid in (
        ("evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv", "source_wp", "WP-PP-06"),
        ("evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv", "source_wp", "WP-PP-06"),
    ):
        def f(rows, key=key, wid=wid, bad=bad):
            next(r for r in rows if r[key] == wid)["title"] = bad
            return rows
        _edit_tsv(a / rel, f)
    def fcross(rows):
        next(r for r in rows if r["policy_wp"] == "WP-PP-06")["title"] = bad
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/policy/POLICY-CROSSWALK.tsv", fcross)
    def fdag(rows):
        r = next(r for r in rows if r["task_id"] == "T274")
        r["expected"] = r["expected"].replace(
            "預算帳本（單次/累計/rolling window〔未量測值 null，待 G0 校準〕、多單位、防拆單、先預留後結算）",
            bad, 1)
        return rows
    _edit_tsv(a / "evidence/r21/AMBP/r21/dag.tsv", fdag)


MUTATIONS = [
    ("revision_mismatch", m_revision, "R21_REVISION_OR_MISSION_MISMATCH"),
    ("closure_status", m_closure_status, "R21_CLOSURE_MISMATCH:status"),
    ("requirement_drop", m_drop_req, "R21_SOURCE_COUNT_MISMATCH"),
    ("new_ac_pass_claim", m_new_ac_status, "R21_NEW_AC_NOT_ADMITTED_FOR_CONSTRUCTION"),
    ("source_dag_drop", m_drop_src_dag, "R21_SOURCE_COUNT_MISMATCH"),
    ("base_ref", m_base_ref, "R21_BASE_REF_MISMATCH"),
    ("r20_sources_history", m_r20_sources, "R21_R20_SOURCES_MUTATED"),
    ("r20_tree_history", m_r20_file, "R21_R20_TREE_MUTATED"),
    ("r19_tree_history", m_r19_file, "R21_R20_VALIDATOR"),
    ("dag_drop", m_dag_drop, "R21_DAG_TSV_COUNT_OR_IDS_INVALID"),
    ("dag_cycle", m_dag_cycle, "R21_DAG_CYCLE"),
    ("dag_unknown_dep", m_dag_unknown, "R21_DAG_UNKNOWN_DEP"),
    ("final_missing_gate", m_final_dep, "R21_FINAL_TASK_GATE_DEPENDENCY_INVALID"),
    ("gate_missing_wp", m_gate_dep, "R21_NOT_ALL_WPS_GATED"),
    ("gate_done_claim", m_gate_status, "R21_GATE_TASK_STATUS_INVALID"),
    ("case_drop", m_case_drop, "R21_CASES_TSV_INVALID"),
    ("new_case_pass_claim", m_case_new_status, "R21_CASES_NEW_STATUS_INVALID"),
    ("old_case_planned", m_case_old_status, "R21_CASES_INHERITED_STATUS_INVALID"),
    ("trace_drop", m_trace_drop, "R21_TRACEABILITY_INVALID"),
    ("trace_fake", m_trace_fake, "R21_TRACEABILITY_INVALID"),
    ("wp_drop", m_wp_drop, "R21_WP_COVERAGE_INVALID"),
    ("wp_done_claim", m_wp_done, "R21_WP_STATUS_OR_DECISION_INVALID"),
    ("cr_drop", m_cr_drop, "R21_CR_COVERAGE_INVALID"),
    ("cr_owner_decision", m_cr_owner_decision, "R21_CR_STATUS_OR_DECISION_INVALID"),
    ("policy_crosswalk_drop", m_policy_cross_drop, "R21_POLICY_CROSSWALK_INVALID"),
    ("policy_crosswalk_unknown_wp", m_policy_cross_unknown, "R21_POLICY_CROSSWALK_UNKNOWN_CONVERGENCE"),
    ("policy_crosswalk_bad_task", m_policy_cross_task, "R21_POLICY_CROSSWALK_TASK_INVALID"),
    ("scope_reduction_allowed", m_contract_scope_reduce, "R21_FULL_IMPLEMENTATION_FLAGS_INVALID"),
    ("contract_drop_wp", m_contract_drop_wp, "R21_FULL_IMPLEMENTATION_WP_SET_INVALID"),
    ("partial_acceptance_allowed", m_contract_partial, "R21_FULL_IMPLEMENTATION_FLAGS_INVALID"),
    ("contract_drop_gate", m_contract_gate, "R21_FULL_IMPLEMENTATION_GATE_SET_INVALID"),
    ("pending_owner_added", m_decision_pending, "R21_DECISION_PENDING_OWNER_INVALID"),
    ("conflict_c16_drop", m_decision_drop_conflict, "R21_CONFLICT_SET_INVALID"),
    ("d2_pending", m_decision_pending_d2, "R21_D1_D6_NOT_ADOPTED"),
    ("policy_not_effective", m_policy_effective, "R21_POLICY_STATUS_OR_VERSION_INVALID"),
    ("policy_forbid_drop", m_policy_forbid_drop, "R21_POLICY_COUNTS_INVALID"),
    ("policy_invented_hardcap", m_policy_hardcap, "R21_POLICY_HARD_CAPS_NOT_NULL"),
    ("policy_unknown_field", m_policy_unknown_field, "R21_POLICY_SCHEMA_INVALID"),
    ("policy_admission_digest", m_policy_admission_digest, "R21_POLICY_ADMISSION_DIGEST_MISMATCH"),
    ("policy_owner_count_two", m_policy_owner_count, "R21_POLICY_OWNER_COUNT_INVALID"),
    ("policy_calibration_claim", m_policy_calibration, "R21_POLICY_CALIBRATION_OVERCLAIM"),
    ("tool_removed", m_tool_drop, "R21_TOOL_COUNT_INVALID"),
    ("r20_tool_downgraded", m_tool_downgrade, "R21_TOOL_DOWNGRADED_OR_CHANGED"),
    ("opa_made_required", m_opa_active, "R21_POLICY_TOOL_DISPOSITION_INVALID"),
    ("tool_rule_blank", m_tool_rule_blank, "R21_TOOL_FIELD_MISSING"),
    ("bundle_pack_tamper", m_bundle_pack, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("bundle_extra_member", m_bundle_extra, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("bundle_digest_tamper", m_bundle_digest, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("intent_quote_tamper", m_ledger_quote, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("intent_projection_removed", m_ledger_projection, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("trusted_pin_tamper", m_trusted_pin, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("raw_owner_turn_tamper", m_raw_turn, "R21_BUNDLE_OR_INTENT_EXCEPTION"),
    ("scope_outcome_removed", m_scope_outcome, "R21_SCOPE:"),
    ("scope_intent_digest", m_scope_intent, "R21_SCOPE_INTENT_LEDGER_MISMATCH"),
    ("oracle_case_removed", m_oracle_case, "R21_ORACLE:"),
    ("closure_bundle_digest", m_closure_bundle, "R21_CLOSURE_MISMATCH:r21_bundle_digest"),
    ("closure_tool_count", m_closure_tools, "R21_CLOSURE_MISMATCH:tool_count"),
    ("closure_pending_owner", m_closure_pending, "R21_CLOSURE_MISMATCH:pending_owner_decisions"),
    ("mirror_digest", m_mirror, "R21_MIRROR_TREE_MISMATCH"),
    ("source_manifest_sha", m_source_sha, "R21_SOURCE_MANIFEST_ROW_INVALID"),
    ("source_manifest_original_ref", m_source_original, "R21_SOURCE_MANIFEST_ROW_INVALID"),
    ("source_manifest_count", m_source_count, "R21_SOURCE_MANIFEST_COUNT_INVALID"),
    ("audit_axis_removed", m_audit_axis, "R21_AUDIT_AXIS_MISSING:治理過重"),
    ("gap_blocking_added", m_gap_blocking, "R21_GAP_BLOCKING_AMBP"),
    ("runtime_version_bumped", m_runtime_bump, "R21_RUNTIME_VERSION_OR_AMBP_REVISION_BUMPED"),
    ("authority_pending_owner", m_authority_token, "R21_AUTHORITY_TOKEN_MISSING"),
    ("phase_projection_mismatch", m_phase_mismatch, "R21_PHASE_PROJECTION_MISMATCH"),
    ("errata_drop", m_errata_drop, "R21_ERRATA_SET_INVALID"),
    ("root_cause_detail", m_root_cause_detail, "R21_ROOT_CAUSE_DETAIL_INVALID"),
    ("conflict_detail", m_conflict_detail, "R21_CONFLICT_DETAIL_INVALID"),
    ("decision_tsv_drop", m_decision_tsv_drop, "R21_DECISION_RECORDS_TSV_INVALID"),
    ("policy_forbid_category", m_policy_forbid_category, "R21_POLICY_FORBID_CATEGORY_INVALID"),
    ("policy_facts_field", m_policy_facts_field, "R21_POLICY_FACTS_MODEL_INCOMPLETE"),
    ("policy_activation_threshold", m_policy_activation_threshold, "R21_POLICY_ACTIVATION_THRESHOLD_NON_NULL"),
    ("policy_ttl_nonnull", m_policy_ttl_nonnull, "R21_POLICY_UNMEASURED_PARAM_NON_NULL"),
    ("policy_schema_id", m_policy_schema_id, "R21_POLICY_SCHEMA_ID_COLLISION_OR_STALE_TITLE"),
    ("receipt_family_drop", m_receipt_family_drop, "R21_RECEIPT_FAMILY_CONTRACT_INVALID"),
    ("closure_definition_drop", m_closure_definition_drop, "R21_CLOSURE_DEFINITION_INVALID"),
    ("oracle_node_unowned", m_oracle_unowned, "R21_ORACLE_TEST_NODE_UNOWNED"),
    ("wp_ac_unbound", m_wp_ac_unbound, "R21_WP_ACCEPTANCE_CASE_NOT_BOUND"),
    ("wp_ac_clause", m_wp_ac_clause, "R21_WP_ACCEPTANCE_CLAUSE_UNCOVERED"),
    ("case_source_mismatch", m_case_source_mismatch, "R21_CASE_SOURCE_MISMATCH"),
    ("source_trace_drop", m_source_trace_drop, "R21_SOURCE_TRACEABILITY_PARITY_INVALID"),
    ("source_trace_mismatch", m_source_trace_mismatch, "R21_SOURCE_TRACEABILITY_PARITY_INVALID"),
    ("gate_policy_class", m_gate_policy_class, "R21_GATE_POLICY_BINDING_MISMATCH:T282"),
    ("completion_131", m_completion_131, "R21_COMPLETION_PREDICATE_UNDEFINED_TASK_COUNT"),
    ("write_scope_overlap", m_write_scope_overlap, "R21_WRITE_SCOPE_OVERLAP_UNORDERED"),
    ("gate_order", m_gate_order, "R21_GATE_DEPENDENCY_PROJECTION_MISMATCH:T283"),
    ("openfga_candidate", m_openfga_candidate, "R21_POLICY_TOOL_DISPOSITION_INVALID"),
    ("policy_bundle_digest", m_policy_bundle_digest, "R21_POLICY_BUNDLE_V1_INVALID"),
    ("scope_authority_ref", m_scope_authority_ref, "R21_SCOPE_AUTHORITY_REF_INVALID"),
    ("scope_source_ref", m_scope_source_ref, "R21_SCOPE_SOURCE_REF_INVALID"),
    ("runbook_negative_root", m_runbook_negative_root, "R21_RUNBOOK_NEGATIVE_ROOT_FLAG"),
    ("decision_status_d3_topic_code", m_decision_status_d3_topic, "R21_D1_D6_NOT_ADOPTED"),
    ("decision_resolution_code_missing", m_decision_resolution_code_missing, "R21_D1_D6_RESOLUTION_CODE_MISSING"),
    ("decision_tsv_bad_status", m_decision_tsv_bad_status, "R21_DECISION_TSV_STATUS_INVALID"),
    ("tool_owner_blank", m_tool_owner_blank, "R21_TOOL_FIELD_MISSING:codex-native:owner"),
    ("tool_acceptance_blank", m_tool_acceptance_blank, "R21_TOOL_FIELD_MISSING:policy-opa:acceptance"),
    ("tool_old_field_mutated", m_tool_old_field_mutated, "R21_TOOL_OLD_FIELD_MUTATED:codex-native"),
    ("wp_dag_ac_projection_drop", m_wp_dag_projection_drop, "R21_WP_DAG_AC_PROJECTION_MISMATCH:WP-00B"),
    ("policy_facts_action_kind", m_policy_facts_action_kind, "R21_POLICY_FACTS_MODEL_INCOMPLETE"),
    ("policy_forbid_all_action", m_policy_forbid_all_action, "R21_POLICY_FORBID_CATEGORY_SEMANTICS_INVALID"),
    ("policy_forbid_semantic_fb08", m_policy_forbid_semantic_fb08, "R21_POLICY_FORBID_CATEGORY_SEMANTICS_INVALID:FB-08-DISABLE-AUDIT-CORE"),
    ("gate_policy_bundle_ref", m_gate_policy_bundle_ref, "R21_GATE_POLICY_BINDING_MISMATCH:T282"),
    ("outcome_metric_threshold", m_outcome_metric_threshold, "R21_OUTCOME_METRICS_SPEC_INVALID:M-CONVERGENCE-ROUNDS-MAX"),
    ("outcome_ac_coverage_drop", m_outcome_ac_coverage, "R21_OUTCOME_METRICS_AC_COVERAGE_MISSING:REQ-AES-166"),
    ("source_obligation_vm_muse_drop", m_source_obligation_vm_muse, "R21_WP_SOURCE_OBLIGATION_UNCOVERED:WP-05A"),
    ("source_metric_drop", m_source_metric_drop, "R21_WP_SOURCE_OBLIGATION_UNCOVERED:WP-05A"),
    ("redteam_token_drop", m_redteam_token_drop, "R21_WP_SOURCE_OBLIGATION_UNCOVERED:WP-PP-13"),
    ("policy_forbid_swap_semantics", m_policy_forbid_swap_semantics, "R21_POLICY_FORBID_CATEGORY_SEMANTICS_INVALID:FB-02-ACCEPTANCE-ORACLE-WRITE"),
    ("superseded_clause_reactivated", m_superseded_clause_reactivated, "R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:WP-01E2:dedicated_ac"),
    ("superseded_provenance_missing", m_superseded_provenance_missing, "R21_SUPERSEDED_PROVENANCE_INVALID:WP-01E2"),
    ("wp_pp06_title_24h", m_wp_pp06_title_24h, "R21_ACTIVE_SPEC_SUPERSEDED_OR_HARDCODED_CLAUSE:WP-PP-06:title:rolling_24h"),
]


def _make_skeleton(base: Path) -> None:
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", "*.pyo")
    aes = base / "AES"
    for rel in ("evidence/r21/AMBP/r21", "AMBP/r20", "AMBP/r19", "src", "core"):
        shutil.copytree(REPO / rel, aes / rel, ignore=ignore)
    shutil.copytree(REPO.parent / "AES-PA-ASES/src", base / "AES-PA-ASES/src", ignore=ignore)
    shutil.copytree(REPO.parent / "AES-CKRS/plugin-dist/ckrs",
                    base / "AES-CKRS/plugin-dist/ckrs", ignore=ignore)
    releases = base / "AES-CKRS/releases"
    releases.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        REPO.parent / "AES-CKRS/releases/ckrs-0.9.0-skills-plugin.zip",
        releases / "ckrs-0.9.0-skills-plugin.zip",
    )


def run() -> dict:
    # Lock real repo modules before the temp copies are exercised.
    for p in (REPO / "src", REPO.parent / "AES-PA-ASES/src"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import aes  # noqa: F401
    import aes.full_scope  # noqa: F401
    import aes.intent_binding_v1  # noqa: F401
    import aes.paases_bridge  # noqa: F401
    import pa_ases  # noqa: F401
    import pa_ases.compiler_v1  # noqa: F401

    validator = _load_validator()
    temp_parent = WS / "tmp"
    temp_parent.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="r21-neg-", dir=str(temp_parent)) as td:
        td_path = Path(td)
        skel = td_path / "skeleton"
        _make_skeleton(skel)
        base_res = validator.validate(skel / "AES")
        if base_res.get("ok") is not True:
            return {
                "schema_version": 1, "kind": "AES_AMBP_R21_NEGATIVE_TESTS",
                "ok": False, "status": "BASE_SKELETON_FAILED",
                "base_errors": base_res.get("errors"),
                "mutant_count": 0, "rejected_count": 0, "all_rejected": False,
                "claim_ceiling": "TEST_ENV_ONLY", "temp_only": True,
            }
        for idx, (name, fn, expected) in enumerate(MUTATIONS, 1):
            case = td_path / name
            shutil.copytree(skel, case)
            fn(case / "AES")
            try:
                res = validator.validate(case / "AES")
                errors = res.get("errors") or []
                rejected = res.get("ok") is False and any(expected in e for e in errors)
                detail = ";".join(errors)[:600]
            except Exception as exc:  # noqa: BLE001
                rejected = False
                detail = f"VALIDATOR_EXCEPTION:{type(exc).__name__}:{exc}"
            results.append({
                "index": idx, "mutation": name, "expected_error": expected,
                "rejected": rejected, "detail": detail,
            })
    ok = all(r["rejected"] for r in results)
    doc = {
        "schema_version": 1, "kind": "AES_AMBP_R21_NEGATIVE_TESTS",
        "ok": ok, "status": "PASS" if ok else "FAIL_CLOSED",
        "all_rejected": ok, "mutant_count": len(results),
        "rejected_count": sum(1 for r in results if r["rejected"]),
        "results": results, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False, "temp_only": True,
    }
    doc["receipt_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in doc.items() if k != "receipt_digest"},
                   ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    doc = run()
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                     encoding="utf-8", newline="\n")
    print(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if doc.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
