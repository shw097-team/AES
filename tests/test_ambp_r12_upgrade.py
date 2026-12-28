"""AMBP r12 / AES 1.0.0 audit repair tests: trust, scope, SBB, TRC/JIT, DAG, EDL."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aes import (AMBP_REVISION, __version__, capability_routing, full_scope,  # noqa: E402
                 loop_audit, orchestrator, plan_registry, tool_realization)
from aes.orchestration import AESError, canonical_digest  # noqa: E402
from aes.round_guard import GuardError, RoundGuard  # noqa: E402
from test_ambp_r11_upgrade import _bundle, _evaluate, _mission_receipt  # noqa: E402
from test_round_guard import act_receipt  # noqa: E402
from test_vnext_runtime import plan_doc, setup_mission, task, write_json  # noqa: E402


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_r12_full_committed_scope():
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    assert scope["schema_version"] == 2
    assert scope["committed_outcome_count"] == 130
    assert len(scope["outcomes"]) == 24
    assert len(scope["inherited_outcomes"]) == 106
    assert full_scope.validate_scope_contract(scope, root=ROOT) == []
    # typed fields are required for every active outcome
    for row in scope["outcomes"]:
        assert row["task_ids"] and isinstance(row["capability_ids"], list)
        assert row["priority"] and row["acceptance_kind"]
    bad = copy.deepcopy(scope); bad["outcomes"][0].pop("task_ids"); bad.pop("contract_digest")
    bad = full_scope.seal(bad, "contract_digest")
    assert any(e.startswith("OUTCOME_TASK_IDS_MISSING") for e in
               full_scope.validate_scope_contract(bad, root=ROOT))


def test_r12_scope_authority_parent_and_oracle_mapping(tmp_path):
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    oracle = json.loads((ROOT / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    assert full_scope.validate_oracle_lock(oracle, scope) == []
    # schema v2 must carry real sha256 fields for authority/source refs
    nosha = copy.deepcopy(scope); nosha.pop("owner_authority_sha256")
    nosha.pop("source_manifest_sha256"); nosha.pop("contract_digest")
    nosha = full_scope.seal(nosha, "contract_digest")
    errs = full_scope.validate_scope_contract(nosha, root=ROOT)
    assert any("SCOPE_SHA_MISSING" in e for e in errs)
    # fake REVISED change authority refs are rejected for v2
    rev = copy.deepcopy(scope); rev.pop("contract_digest")
    rev["scope_revision"] = scope["scope_revision"] + 1
    rev["parent_scope_digest"] = full_scope.scope_digest(scope)
    rev["outcomes"][0]["statement"] = rev["outcomes"][0]["statement"] + " revised"
    rev["authorized_scope_changes"] = [{
        "outcome_id": rev["outcomes"][0]["id"], "change": "REVISED",
        "owner_authority_ref": "fake-authority", "change_ref": "fake-cr"}]
    rev = full_scope.seal(rev, "contract_digest")
    rrev = full_scope.check_scope_preservation(scope, rev, root=ROOT)
    assert not rrev["ok"] and any("SCOPE_CHANGE_AUTH" in e or "SCOPE_CHANGE_CR" in e
                                  for e in rrev["errors"])
    # removing a required outcome and re-sealing oracle cannot reach acceptance
    mut = copy.deepcopy(scope); mut.pop("contract_digest")
    mut["outcomes"] = [o for o in mut["outcomes"] if o["id"] != "OUT-REQ-AES-107"]
    mut["committed_outcome_count"] = mut["committed_outcome_count"] - 1
    mut = full_scope.seal(mut, "contract_digest")
    oc = copy.deepcopy(oracle); oc.pop("contract_digest")
    oc["scope_digest"] = full_scope.scope_digest(mut)
    oc["cases"] = [c for c in oc["cases"] if c["outcome_id"] != "OUT-REQ-AES-107"]
    oc = full_scope.seal(oc, "contract_digest")
    rr = full_scope.evaluate_execution(mut, oc, {}, None, {}, root=ROOT, require_review=False)
    assert rr["status"] == "FAIL_CLOSED"
    assert any("SOURCE_REQUIREMENT_NOT_ACTIVE_REQUIRED:REQ-AES-107" in e for e in rr["errors"])
    # downgrading a required outcome to OPTIONAL_OWNER (fake ref) cannot pass
    opt = copy.deepcopy(scope); opt.pop("contract_digest")
    for o in opt["outcomes"]:
        if o["id"] == "OUT-REQ-AES-107":
            o["necessity"] = "OPTIONAL_OWNER"; o["owner_decision_ref"] = "fake-ref"
    opt["committed_outcome_count"] = opt["committed_outcome_count"] - 1
    opt = full_scope.seal(opt, "contract_digest")
    rmat = full_scope.evaluate_execution(opt, oc, {}, None, {}, root=ROOT, require_review=False)
    assert rmat["status"] == "FAIL_CLOSED"
    assert any("SOURCE_REQUIREMENT_NOT_ACTIVE_REQUIRED:REQ-AES-107" in e for e in rmat["errors"])
    # shrinking an active outcome's cases cannot pass either
    shr = copy.deepcopy(scope); shr.pop("contract_digest")
    for o in shr["outcomes"]:
        if o["id"] == "OUT-REQ-AES-107":
            o["cases"] = ["AC-AES-174"]
    shr = full_scope.seal(shr, "contract_digest")
    ocs = copy.deepcopy(oracle); ocs.pop("contract_digest")
    ocs["scope_digest"] = full_scope.scope_digest(shr)
    ocs["cases"] = [c for c in ocs["cases"] if c["id"] != "AC-AES-175"]
    ocs = full_scope.seal(ocs, "contract_digest")
    rshr = full_scope.evaluate_execution(shr, ocs, {}, None, {}, root=ROOT, require_review=False)
    assert rshr["status"] == "FAIL_CLOSED"
    assert any("SOURCE_CASE_SET_MISMATCH:REQ-AES-107" in e for e in rshr["errors"])
    # laundering a current REQUIRED outcome into inherited_outcomes is rejected
    lau = copy.deepcopy(scope); lau.pop("contract_digest")
    lau["outcomes"] = [o for o in lau["outcomes"] if o["id"] != "OUT-REQ-AES-107"]
    lau["inherited_outcomes"].append({
        "id": "OUT-REQ-AES-107", "source_refs": ["AMBP/sources.json#REQ-AES-107"],
        "cases": ["AC-AES-174", "AC-AES-175"], "parent_revision": "2026.12.22-r11",
        "parent_bundle_digest": "0" * 64,
        "parent_evidence_ref": "AMBP/r11/FULL-SCOPE-ACCEPTANCE.json",
        "preservation_status": "VERIFIED_SAME_OUTCOME"})
    lau = full_scope.seal(lau, "contract_digest")
    ocl = copy.deepcopy(oracle); ocl.pop("contract_digest")
    ocl["scope_digest"] = full_scope.scope_digest(lau)
    ocl["cases"] = [c for c in ocl["cases"] if c["outcome_id"] != "OUT-REQ-AES-107"]
    ocl = full_scope.seal(ocl, "contract_digest")
    rlau = full_scope.evaluate_execution(lau, ocl, {}, None, {}, root=ROOT, require_review=False)
    assert rlau["status"] == "FAIL_CLOSED"
    assert any("INHERITED_OUTCOME_NOT_IN_BASELINE:OUT-REQ-AES-107" in e for e in rlau["errors"])
    assert any("SOURCE_REQUIREMENT_NOT_ACTIVE_REQUIRED:REQ-AES-107" in e for e in rlau["errors"])
    # tampering inherited parent digest/evidence rejected
    inh = copy.deepcopy(scope); inh.pop("contract_digest")
    for rrow in inh["inherited_outcomes"]:
        rrow["parent_bundle_digest"] = "1" * 64
        rrow["parent_evidence_ref"] = "fake.md"
    inh = full_scope.seal(inh, "contract_digest")
    oci = copy.deepcopy(oracle); oci.pop("contract_digest")
    oci["scope_digest"] = full_scope.scope_digest(inh)
    oci = full_scope.seal(oci, "contract_digest")
    rinh = full_scope.evaluate_execution(inh, oci, {}, None, {}, root=ROOT, require_review=False)
    assert rinh["status"] == "FAIL_CLOSED"
    assert any("INHERITED_PARENT_BUNDLE_MISMATCH" in e for e in rinh["errors"])
    assert any("INHERITED_PARENT_EVIDENCE_MISMATCH" in e for e in rinh["errors"])
    # cross-parent relabel (r11 -> r10) and evidence reuse are rejected
    r10_bundle = "8679e17e9f2d5b06cef5793648b2e4d083fde3905b82a45eff11cbdbbff1a730"
    mix = copy.deepcopy(scope); mix.pop("contract_digest")
    for rrow in mix["inherited_outcomes"]:
        if rrow["id"] == "OUT-REQ-AES-073":
            rrow["parent_revision"] = "2026.12.21-r10"
            rrow["parent_bundle_digest"] = r10_bundle
            rrow["parent_evidence_ref"] = "evidence/r10/SELF-CHECK.json"
    mix = full_scope.seal(mix, "contract_digest")
    ocm = copy.deepcopy(oracle); ocm.pop("contract_digest")
    ocm["scope_digest"] = full_scope.scope_digest(mix)
    ocm = full_scope.seal(ocm, "contract_digest")
    rmix = full_scope.evaluate_execution(mix, ocm, {}, None, {}, root=ROOT, require_review=False)
    assert rmix["status"] == "FAIL_CLOSED"
    assert any("INHERITED_PARENT_MISMATCH:OUT-REQ-AES-073" in e for e in rmix["errors"])
    evmix = copy.deepcopy(scope); evmix.pop("contract_digest")
    for rrow in evmix["inherited_outcomes"]:
        if rrow["id"] == "OUT-REQ-AES-073":
            rrow["parent_evidence_ref"] = "evidence/r10/SELF-CHECK.json"
    evmix = full_scope.seal(evmix, "contract_digest")
    oce = copy.deepcopy(oracle); oce.pop("contract_digest")
    oce["scope_digest"] = full_scope.scope_digest(evmix)
    oce = full_scope.seal(oce, "contract_digest")
    revmix = full_scope.evaluate_execution(evmix, oce, {}, None, {}, root=ROOT, require_review=False)
    assert revmix["status"] == "FAIL_CLOSED"
    assert any("INHERITED_PARENT_EVIDENCE_MISMATCH:OUT-REQ-AES-073" in e for e in revmix["errors"])
    # same-revision statement mutation with fake REVISED refs or no record fails closed
    for with_change in (True, False):
        st = copy.deepcopy(scope); st.pop("contract_digest")
        st["outcomes"][0]["statement"] = "weakened statement"
        if with_change:
            st["authorized_scope_changes"] = [{
                "outcome_id": st["outcomes"][0]["id"], "change": "REVISED",
                "owner_authority_ref": "fake-authority.md",
                "owner_authority_sha256": "0" * 64,
                "change_ref": "fake-cr.md", "change_ref_sha256": "0" * 64}]
        st = full_scope.seal(st, "contract_digest")
        ocst = copy.deepcopy(oracle); ocst.pop("contract_digest")
        ocst["scope_digest"] = full_scope.scope_digest(st)
        ocst = full_scope.seal(ocst, "contract_digest")
        rst = full_scope.evaluate_execution(st, ocst, {}, None, {}, root=ROOT, require_review=False)
        assert rst["status"] == "FAIL_CLOSED"
        assert any("SOURCE_OUTCOME_STATEMENT_MISMATCH" in e for e in rst["errors"])
        if with_change:
            assert any(("SCOPE_CHANGE_AUTH_INVALID" in e or "SCOPE_CHANGE_CR_INVALID" in e)
                       for e in rst["errors"])
    # parent digest / revision tampering rejected against the lineage anchor
    prt = copy.deepcopy(scope); prt.pop("contract_digest")
    prt["parent_scope_digest"] = "0" * 64; prt["scope_revision"] = 99
    prt = full_scope.seal(prt, "contract_digest")
    ocp = copy.deepcopy(oracle); ocp.pop("contract_digest")
    ocp["scope_digest"] = full_scope.scope_digest(prt)
    ocp = full_scope.seal(ocp, "contract_digest")
    rpr = full_scope.evaluate_execution(prt, ocp, {}, None, {}, root=ROOT, require_review=False)
    assert rpr["status"] == "FAIL_CLOSED"
    assert "SCOPE_REVISION_NOT_INCREMENTAL" in rpr["errors"]
    assert any("PARENT_SCOPE_DIGEST_MISMATCH" in e for e in rpr["errors"])
    # oracle downgrade requires a real authority/CR file WITH sha256
    base = full_scope.seal({
        "schema_version": 1, "kind": "AES_ORACLE_LOCK", "mission_id": "M",
        "owner_authority_ref": "o", "scope_digest": "s" * 64,
        "cases": [{"id": "C1", "outcome_id": "O1", "kind": "EXECUTION",
                   "assertion_id": "a", "metrics": {"quality": {"op": ">=", "value": 85,
                                                                 "unit": "score"}}}]},
        "contract_digest")
    low = copy.deepcopy(base); low.pop("contract_digest")
    low["cases"][0]["metrics"]["quality"]["value"] = 10
    low = full_scope.seal(low, "contract_digest")
    assert not full_scope.compare_oracle_locks(base, low)["ok"]
    assert not full_scope.compare_oracle_locks(
        base, low, authorized_change_ref="README.md", authority_root=ROOT)["ok"]
    assert not full_scope.compare_oracle_locks(
        base, low, authorized_change_ref="README.md", authority_root=ROOT,
        change_ref_sha256=_sha(ROOT / "README.md"))["ok"]
    gov_rel = "AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md"
    assert full_scope.compare_oracle_locks(
        base, low, authorized_change_ref=gov_rel, authority_root=ROOT,
        change_ref_sha256=_sha(ROOT / gov_rel))["ok"] is True
    # historical unrelated authorization file is rejected even with a valid sha
    hist = "AMBP/OWNER-AUTHORIZATION-2026-12-19.md"
    assert not full_scope.compare_oracle_locks(
        base, low, authorized_change_ref=hist, authority_root=ROOT,
        change_ref_sha256=_sha(ROOT / hist))["ok"]
    bad = copy.deepcopy(oracle); bad["cases"][0]["outcome_id"] = "OUT-WRONG"; bad.pop("contract_digest")
    bad = full_scope.seal(bad, "contract_digest")
    assert any(e.startswith("ORACLE_CASE_OUTCOME_MISMATCH") for e in
               full_scope.validate_oracle_lock(bad, scope))
    # oracle test_node is anchored to sources.json acceptance mapping
    redir = copy.deepcopy(oracle); redir.pop("contract_digest")
    other_node = "tests/test_ambp_r12_upgrade.py::test_r12_release_lkg_history_and_evidence"
    redir["cases"][0]["test_node"] = other_node
    redir["cases"][0]["assertion_id"] = other_node + "#" + redir["cases"][0]["id"]
    redir = full_scope.seal(redir, "contract_digest")
    rnode = full_scope.evaluate_execution(scope, redir, {}, None, {}, root=ROOT, require_review=False)
    assert rnode["status"] == "FAIL_CLOSED"
    assert any("ORACLE_TEST_NODE_MISMATCH:AC-AES-178" in e for e in rnode["errors"])
    nonode = copy.deepcopy(oracle); nonode.pop("contract_digest")
    nonode["cases"][0].pop("test_node")
    nonode = full_scope.seal(nonode, "contract_digest")
    rnonode = full_scope.evaluate_execution(scope, nonode, {}, None, {}, root=ROOT, require_review=False)
    assert rnonode["status"] == "FAIL_CLOSED"
    assert any("ORACLE_TEST_NODE_MISMATCH:AC-AES-178" in e for e in rnonode["errors"])
    badasrt = copy.deepcopy(oracle); badasrt.pop("contract_digest")
    badasrt["cases"][0]["assertion_id"] = "wrong-prefix#AC-AES-178"
    badasrt = full_scope.seal(badasrt, "contract_digest")
    rbadasrt = full_scope.evaluate_execution(scope, badasrt, {}, None, {}, root=ROOT, require_review=False)
    assert rbadasrt["status"] == "FAIL_CLOSED"
    assert any("ORACLE_ASSERTION_ID_MISMATCH:AC-AES-178" in e for e in rbadasrt["errors"])
    # empty lineage.verified_same_outcome cannot disable the 92 inherited checks
    import shutil
    tmp = tmp_path
    (tmp / "AMBP").mkdir()
    shutil.copyfile(ROOT / "AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md",
                    tmp / "AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md")
    src_bad = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    src_bad["lineage"]["verified_same_outcome"] = []
    (tmp / "AMBP/sources.json").write_text(
        json.dumps(src_bad, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sc_bad = copy.deepcopy(scope); sc_bad.pop("contract_digest")
    sc_bad["source_manifest_sha256"] = _sha(tmp / "AMBP/sources.json")
    sc_bad["inherited_outcomes"] = []
    sc_bad["committed_outcome_count"] = len(sc_bad["outcomes"])
    sc_bad = full_scope.seal(sc_bad, "contract_digest")
    oc_bad = copy.deepcopy(oracle); oc_bad.pop("contract_digest")
    oc_bad["scope_digest"] = full_scope.scope_digest(sc_bad)
    oc_bad = full_scope.seal(oc_bad, "contract_digest")
    rlin = full_scope.evaluate_execution(sc_bad, oc_bad, {}, None, {}, root=tmp, require_review=False)
    assert rlin["status"] == "FAIL_CLOSED"
    assert "INHERITED_LINEAGE_EMPTY" in rlin["errors"]
    # wrong-shaped source manifest (e.g. {}) is rejected instead of skipping checks
    (tmp / "AMBP/sources.json").write_text("{}\n", encoding="utf-8")
    sc_empty = copy.deepcopy(sc_bad); sc_empty.pop("contract_digest")
    sc_empty["source_manifest_sha256"] = _sha(tmp / "AMBP/sources.json")
    sc_empty = full_scope.seal(sc_empty, "contract_digest")
    oc_empty = copy.deepcopy(oc_bad); oc_empty.pop("contract_digest")
    oc_empty["scope_digest"] = full_scope.scope_digest(sc_empty)
    oc_empty = full_scope.seal(oc_empty, "contract_digest")
    rempty = full_scope.evaluate_execution(sc_empty, oc_empty, {}, None, {}, root=tmp,
                                           require_review=False)
    assert rempty["status"] == "FAIL_CLOSED"
    assert "SOURCE_MANIFEST_SCHEMA_INVALID" in rempty["errors"]
    # swapping REQ-AES-072 -> REQ-AES-107 inside verified_same_outcome is rejected
    src_swap = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    vs = list(src_swap["lineage"]["verified_same_outcome"])
    vs[vs.index("REQ-AES-072")] = "REQ-AES-107"
    src_swap["lineage"]["verified_same_outcome"] = vs
    (tmp / "AMBP/sources.json").write_text(
        json.dumps(src_swap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sc_swap = copy.deepcopy(scope); sc_swap.pop("contract_digest")
    sc_swap["source_manifest_sha256"] = _sha(tmp / "AMBP/sources.json")
    sc_swap = full_scope.seal(sc_swap, "contract_digest")
    oc_swap = copy.deepcopy(oracle); oc_swap.pop("contract_digest")
    oc_swap["scope_digest"] = full_scope.scope_digest(sc_swap)
    oc_swap = full_scope.seal(oc_swap, "contract_digest")
    rswap = full_scope.evaluate_execution(sc_swap, oc_swap, {}, None, {}, root=tmp,
                                          require_review=False)
    assert rswap["status"] == "FAIL_CLOSED"
    assert "INHERITED_BASELINE_IDS_INVALID" in rswap["errors"]
    # unparseable lineage.baseline_revision cannot disable the revision check
    src_norev = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    src_norev["lineage"]["baseline_revision"] = "tampered-no-rev"
    (tmp / "AMBP/sources.json").write_text(
        json.dumps(src_norev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sc_nr = copy.deepcopy(scope); sc_nr.pop("contract_digest")
    sc_nr["source_manifest_sha256"] = _sha(tmp / "AMBP/sources.json")
    sc_nr = full_scope.seal(sc_nr, "contract_digest")
    oc_nr = copy.deepcopy(oracle); oc_nr.pop("contract_digest")
    oc_nr["scope_digest"] = full_scope.scope_digest(sc_nr)
    oc_nr = full_scope.seal(oc_nr, "contract_digest")
    rnr = full_scope.evaluate_execution(sc_nr, oc_nr, {}, None, {}, root=tmp,
                                        require_review=False)
    assert rnr["status"] == "FAIL_CLOSED"
    assert "SOURCE_LINEAGE_BASELINE_INVALID" in rnr["errors"]
    # source_manifest_ref must be the canonical AMBP/sources.json
    sc_ref = copy.deepcopy(scope); sc_ref.pop("contract_digest")
    sc_ref["source_manifest_ref"] = "core/AES.lock.json"
    sc_ref["source_manifest_sha256"] = _sha(ROOT / "core/AES.lock.json")
    sc_ref = full_scope.seal(sc_ref, "contract_digest")
    oc_ref = copy.deepcopy(oracle); oc_ref.pop("contract_digest")
    oc_ref["scope_digest"] = full_scope.scope_digest(sc_ref)
    oc_ref = full_scope.seal(oc_ref, "contract_digest")
    rref = full_scope.evaluate_execution(sc_ref, oc_ref, {}, None, {}, root=ROOT,
                                         require_review=False)
    assert rref["status"] == "FAIL_CLOSED"
    assert "SOURCE_MANIFEST_REF_INVALID" in rref["errors"]
    # schema downgrade or mission_id rewrite cannot disable the r12 pinned anchors
    sch1 = copy.deepcopy(scope); sch1.pop("contract_digest"); sch1["schema_version"] = 1
    sch1 = full_scope.seal(sch1, "contract_digest")
    oc1 = copy.deepcopy(oracle); oc1.pop("contract_digest")
    oc1["scope_digest"] = full_scope.scope_digest(sch1)
    oc1 = full_scope.seal(oc1, "contract_digest")
    r1 = full_scope.evaluate_execution(sch1, oc1, {}, None, {}, root=ROOT, require_review=False)
    assert r1["status"] == "FAIL_CLOSED" and "SCOPE_SCHEMA_DOWNGRADE" in r1["errors"]
    mid = copy.deepcopy(scope); mid.pop("contract_digest"); mid["mission_id"] = "NOT-AES"
    mid = full_scope.seal(mid, "contract_digest")
    ocid = copy.deepcopy(oracle); ocid.pop("contract_digest")
    ocid["mission_id"] = "NOT-AES"; ocid["scope_digest"] = full_scope.scope_digest(mid)
    ocid = full_scope.seal(ocid, "contract_digest")
    rmid = full_scope.evaluate_execution(mid, ocid, {}, None, {}, root=ROOT, require_review=False)
    assert rmid["status"] == "FAIL_CLOSED" and "MISSION_ID_MISMATCH" in rmid["errors"]
    badm = copy.deepcopy(oracle); badm["cases"][0]["metrics"] = {"q": {"op": "??", "value": 1, "unit": ""}}
    badm.pop("contract_digest"); badm = full_scope.seal(badm, "contract_digest")
    assert any("METRIC_OP_UNSUPPORTED" in e for e in full_scope.validate_oracle_lock(badm, scope))
    child = copy.deepcopy(scope); child.pop("contract_digest")
    child["scope_revision"] = scope["scope_revision"] + 1
    child["parent_scope_digest"] = "0" * 64
    child = full_scope.seal(child, "contract_digest")
    assert "PARENT_SCOPE_DIGEST_MISMATCH" in full_scope.check_scope_preservation(
        scope, child, root=ROOT)["errors"]


def test_r12_scope_change_requires_real_cr_file(tmp_path):
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    child = copy.deepcopy(scope); child.pop("contract_digest")
    child["scope_revision"] = scope["scope_revision"] + 1
    child["parent_scope_digest"] = full_scope.scope_digest(scope)
    child["outcomes"] = child["outcomes"][1:]
    child["committed_outcome_count"] = child["committed_outcome_count"] - 1
    child["authorized_scope_changes"] = [{
        "outcome_id": scope["outcomes"][0]["id"], "change": "REMOVED",
        "owner_authority_ref": scope["owner_authority_ref"],
        "owner_authority_sha256": scope["owner_authority_sha256"],
        "change_ref": "CR-NOT-EXIST.md", "change_ref_sha256": "0" * 64}]
    child = full_scope.seal(child, "contract_digest")
    r = full_scope.check_scope_preservation(scope, child, root=ROOT)
    assert not r["ok"] and any("AUTHORITY_FILE_MISSING" in e for e in r["errors"])
    # an existing file (README.md) without a pinned sha is still rejected
    child2 = copy.deepcopy(scope); child2.pop("contract_digest")
    child2["scope_revision"] = scope["scope_revision"] + 1
    child2["parent_scope_digest"] = full_scope.scope_digest(scope)
    child2["outcomes"] = child2["outcomes"][1:]
    child2["committed_outcome_count"] = child2["committed_outcome_count"] - 1
    child2["authorized_scope_changes"] = [{
        "outcome_id": scope["outcomes"][0]["id"], "change": "REMOVED",
        "owner_authority_ref": scope["owner_authority_ref"],
        "owner_authority_sha256": scope["owner_authority_sha256"],
        "change_ref": "README.md"}]
    child2 = full_scope.seal(child2, "contract_digest")
    r2 = full_scope.check_scope_preservation(scope, child2, root=ROOT)
    assert not r2["ok"] and any("SCOPE_CHANGE_CR_INVALID" in e for e in r2["errors"])
    # an approved-looking path is still rejected when it is README (governance path allow-list)
    child3 = copy.deepcopy(child2); child3.pop("contract_digest")
    child3["authorized_scope_changes"][0]["change_ref_sha256"] = _sha(ROOT / "README.md")
    child3 = full_scope.seal(child3, "contract_digest")
    r3 = full_scope.check_scope_preservation(scope, child3, root=ROOT)
    assert not r3["ok"] and any("AUTHORITY_PATH_NOT_APPROVED" in e for e in r3["errors"])


def test_r12_unregistered_mission_bundle_rejected(tmp_path):
    state, acc, _ = _mission_receipt(tmp_path, register=False)
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "unregistered.json", acc))
    assert e.value.code == "MISSION_SCOPE_UNTRUSTED"


def test_r12_registered_full_scope_acceptance_e2e(tmp_path):
    state, acc, fs_ref = _mission_receipt(tmp_path, register=True)
    bundle = json.loads(Path(fs_ref).read_text(encoding="utf-8"))
    ev = full_scope.evaluate_execution(
        bundle["contract"], bundle["oracle"], bundle["ledger"], bundle["review"],
        bundle["binding"], root=tmp_path, require_review=True)
    assert ev["ok"] is True and ev["status"] == "FULL_SCOPE_ACCEPTED"
    assert ev["mission_accepted"] is True and ev["remaining_outcomes"] == []
    out = orchestrator.verify_accept(state, write_json(tmp_path / "registered.json", acc))
    assert out["ok"] is True and out["terminal"] is True
    assert out["remaining_outcomes"] == [] and out["acceptance_scope"] == "MISSION"
    again = orchestrator.verify_accept(state, tmp_path / "registered.json")
    assert again["reused"] is True and again["binding"]["binding_id"] == out["binding"]["binding_id"]


def test_r12_mission_e2e_tampered_bundle_replay_rejected(tmp_path):
    state, acc, fs_ref = _mission_receipt(tmp_path, register=True)
    ok_acc = write_json(tmp_path / "accepted.json", acc)
    out = orchestrator.verify_accept(state, ok_acc)
    assert out["ok"] is True and out["terminal"] is True
    assert out["acceptance_scope"] == "MISSION"
    bundle = json.loads(Path(fs_ref).read_text(encoding="utf-8"))
    tampered = copy.deepcopy(bundle)
    tampered["ledger"]["cases"][0]["status"] = "FAIL"
    tampered["ledger"]["cases"][0]["exit"] = 1
    tampered["ledger"].pop("ledger_digest")
    tampered["ledger"] = full_scope.seal(tampered["ledger"], "ledger_digest")
    tampered["binding"]["ledger_digest"] = tampered["ledger"]["ledger_digest"]
    tampered["binding"].pop("binding_digest")
    tampered["binding"] = full_scope.seal(tampered["binding"], "binding_digest")
    tpath = write_json(tmp_path / "tampered-bundle.json", tampered)
    bad_acc = copy.deepcopy(acc)
    bad_acc["full_scope_ref"] = tpath.name
    bad_acc.pop("digest")
    bad_acc["digest"] = canonical_digest(bad_acc)
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "tampered-acc.json", bad_acc))
    assert e.value.code == "MISSION_SCOPE_INCOMPLETE"
    again = orchestrator.verify_accept(state, ok_acc)
    assert again["reused"] is True and again["terminal"] is True
    assert again["binding"]["binding_id"] == out["binding"]["binding_id"]


def test_r12_release_package_manifest_binding():
    import zipfile
    plugin = ROOT / "plugin-dist/aes"
    pin_path = (ROOT / "core/r23-delivery-pin.json"
                if (ROOT / "core/r23-delivery-pin.json").is_file()
                else ROOT / "core/release-pin.json")
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    archive = ROOT / pin["release_zip"]
    assert archive.is_file()
    manifest = json.loads((ROOT / "DELIVERY-MANIFEST.json").read_text(encoding="utf-8"))
    listed = {r["path"] for r in manifest["files"]}
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        plugin_files = sorted(p for p in plugin.rglob("*") if p.is_file()
                              and "__pycache__" not in p.parts and p.suffix != ".pyc")
        assert len(names) == len(plugin_files)
        for p in plugin_files:
            rel = "aes/" + p.relative_to(plugin).as_posix()
            assert rel in names
            assert zf.read(rel) == p.read_bytes(), rel
    assert "plugin-dist/aes/plugin.json" in listed
    assert "evidence/r12/install-probe.json" in listed
    probe = json.loads((ROOT / "evidence/r12/install-probe.json").read_text(encoding="utf-8"))
    assert probe["tree_match"] is True and probe["lkg_present"] is True


def test_r12_release_lkg_history_and_evidence():
    assert (ROOT / "release/aes-0.10.0-plugin.zip").is_file()
    assert _sha(ROOT / "release/aes-0.10.0-plugin.zip") == \
        "41f2f69676bbafac6bbe9c8b51043feffa11aae1a02ae37f74cb029acd602714"
    assert (ROOT / "RELEASE-v1.0.0.md").is_file()
    for rel in ("AMBP/r14/FULL-SCOPE-ACCEPTANCE.json", "evidence/r12/install-probe.json",
                "evidence/r12/RELEASE-RECEIPT.json", "evidence/r12/loop-audit.json"):
        assert (ROOT / rel).is_file(), rel


def test_r12_round_guard_requires_binding_in_integrated_db(tmp_path):
    state, _, _, _ = setup_mission(tmp_path)
    g = RoundGuard(state)
    binding = "b" * 24
    g.init("m-vnext", binding, time.time() + 600, goal_key="1" * 64)
    g.register_activation("m-vnext", act_receipt("m-vnext", plan="a" * 64, mode="M1"))
    g.begin("m-vnext", binding)
    with pytest.raises(GuardError) as e:
        g.finish("m-vnext", binding, 1, "cand", "ACCEPTED",
                 acceptance_digest="e" * 64, evidence_ref="evidence://none")
    assert e.value.code == "ACCEPTANCE_BINDING_REQUIRED"


def test_r12_revise_plan_revokes_stale_execution(tmp_path):
    state, _, imp, act = setup_mission(tmp_path)
    t1 = orchestrator.issue_ticket(state, "m-vnext", act)
    g1 = orchestrator.issue_grant(state, t1["ticket"])
    old = imp["plan_revision"]
    tid = t1["ticket"]["ticket_id"] if isinstance(t1["ticket"], dict) else t1["ticket"]
    import sqlite3
    con = sqlite3.connect(state)
    con.execute(
        "INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,ticket_id,grant_id,"
        "status,result_digest,raw_json,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (old["plan_id"], old["revision"], "t1", "m-vnext", tid,
         g1["grant"]["grant_id"], "DONE", "0" * 64, "{}", "2026-12-22T00:00:00Z"))
    con.execute(
        "INSERT INTO effect_attempts(effect_id,attempt_id,mission_id,state,grant_id,lease_id,"
        "retry_count,evidence_ref,reason,updated_at,attempt_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        ("eff-r12-1", "att-1", "m-vnext", "APPLIED", g1["grant"]["grant_id"], None, 0,
         "evidence://r12", "applied", "2026-12-22T00:00:00Z", "{}"))
    con.commit()
    con.close()
    new_doc = plan_doc([
        task("t1", "lane-1", ["src/a/file.py"], input_digest="9" * 64),
        task("t2", "lane-2", ["src/b/file.py"]),
        task("repair-1", "lane-1", ["src/a/file.py"], deps=["t1"]),
    ])
    new_doc["change_reason"] = "add repair task after finding"
    res = plan_registry.revise_plan(state, old["plan_id"], old["revision"],
                                    old["digest"], new_doc)
    assert res["ok"] is True
    assert res["revoked_tickets"] >= 1 and res["revoked_grants"] >= 1
    assert res["released_leases"] >= 1 and "repair-1" in res["invalidated_tasks"]
    assert res["invalidated_results"] >= 1
    assert res["applied_effects_preserved"] >= 1 and res["unknown_effects"] == 0
    con = sqlite3.connect(state)
    assert con.execute("SELECT state FROM execution_grants WHERE grant_id=?",
                       (g1["grant"]["grant_id"],)).fetchone()[0] == "REVOKED"
    assert con.execute("SELECT state FROM dispatch_tickets WHERE ticket_id=?",
                       (tid,)).fetchone()[0] == "REVOKED"
    assert con.execute("SELECT COUNT(*) FROM lane_leases WHERE mission_id='m-vnext' "
                       "AND state != 'RELEASED'").fetchone()[0] == 0
    assert con.execute("SELECT status FROM task_results WHERE mission_id='m-vnext' "
                       "AND plan_revision=?", (old["revision"],)).fetchone()[0] == "REVISION_INVALIDATED"
    assert con.execute("SELECT state FROM effect_attempts WHERE effect_id='eff-r12-1'"
                       ).fetchone()[0] == "APPLIED"
    con.close()


def test_r12_sbb_decision_digest_and_candidate_fitgap():
    data = json.loads((ROOT / "AMBP/r12/SBB-DECISIONS.json").read_text(encoding="utf-8"))
    tasks = {r["task_id"]: r for r in json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))["dag"]}
    pack3 = (ROOT / "AMBP/r12/history/bundle/packs/03-architecture-contracts.md").read_text(encoding="utf-8")
    pack4 = (ROOT / "AMBP/r12/history/bundle/packs/04-implementation-verification.md").read_text(encoding="utf-8")
    for rec in data["decisions"]:
        assert full_scope.validate_sbb_decision(rec, tasks=tasks, root=None) == []
        for pack in (pack3, pack4):
            assert rec["decision_id"] in pack, rec["decision_id"]
            assert rec["output_digest"] in pack, rec["decision_id"]
    bad = copy.deepcopy(data["decisions"][0]); bad["output_digest"] = "0" * 64
    assert "SBB_OUTPUT_DIGEST_MISMATCH" in full_scope.validate_sbb_decision(bad)
    bad2 = copy.deepcopy(data["decisions"][0]); bad2["candidates"][0].pop("why_or_reject")
    assert "SBB_CANDIDATE_FIT_GAP_MISSING" in full_scope.validate_sbb_decision(bad2)


def test_r12_jit_trigger_basis_and_artifact_digest_strict(tmp_path):
    payload = json.loads((ROOT / "evidence/r14/capability-routing-decisions.json").read_text(encoding="utf-8"))
    ok = capability_routing.evaluate_task_routing(
        payload["tasks"], base_dir=ROOT, strict=True,
        task_features_by_task=payload.get("task_features"))
    assert ok["ok"] is True
    bad = copy.deepcopy(payload)
    first = next(d for d in bad["tasks"]["T118"] if d["status"] == "INVOKED")
    first["trigger_basis"] = "caller-claimed"
    r = capability_routing.evaluate_task_routing(
        bad["tasks"], base_dir=ROOT, strict=True,
        task_features_by_task=bad.get("task_features"))
    assert any("TRIGGER_BASIS_MISMATCH" in e for e in r["errors"])
    # artifact digest must match actual file bytes
    raw = tmp_path / "raw.json"
    art = tmp_path / "artifact.txt"
    art.write_text("real artifact\n", encoding="utf-8")
    write_json(raw, {"kind": "AES_CAPABILITY_INVOCATION_RECEIPT", "capability": "ckrs_research",
                     "producer": "ckrs_research", "task_id": "T86",
                     "output_artifact_ref": "artifact.txt", "output_digest": "0" * 64})
    cons = tmp_path / "cons.json"
    write_json(cons, {"kind": "AES_CAPABILITY_CONSUMPTION_RECEIPT", "capability": "ckrs_research",
                      "consumer": "pa_sbb", "task_id": "T86", "input_digest": "0" * 64,
                      "effect": "x"})
    d = [{"capability": "ckrs_research", "status": "INVOKED", "trigger": True,
          "authorized": True, "trigger_basis": "architecture_change,new_capability",
          "reason": "x", "raw_ref": "raw.json", "producer": "ckrs_research",
          "consumer": "pa_sbb", "consumption_ref": "cons.json"}]
    r2 = capability_routing.evaluate_routing(d, require_all=False, base_dir=tmp_path,
                                             strict=True, task_id="T86",
                                             task_features=["new_capability", "architecture_change"])
    assert "EVIDENCE_REF_MISMATCH:ckrs_research:output_digest" in r2["errors"]
    # omitted task_id / artifact ref must fail closed
    rec = json.loads(raw.read_text(encoding="utf-8"))
    rec.pop("task_id"); write_json(raw, rec)
    r3 = capability_routing.evaluate_routing(d, require_all=False, base_dir=tmp_path,
                                             strict=True, task_id="T86",
                                             task_features=["new_capability", "architecture_change"])
    assert any("EVIDENCE_TASK_MISSING" in e for e in r3["errors"])
    rec["task_id"] = "T86"; rec.pop("output_artifact_ref"); write_json(raw, rec)
    r4 = capability_routing.evaluate_routing(d, require_all=False, base_dir=tmp_path,
                                             strict=True, task_id="T86",
                                             task_features=["new_capability", "architecture_change"])
    assert any("EVIDENCE_ARTIFACT_REF_MISSING" in e for e in r4["errors"])
    # JSON null receipts must fail closed
    (tmp_path / "null.json").write_text("null\n", encoding="utf-8")
    dnull = copy.deepcopy(d)
    dnull[0]["raw_ref"] = "null.json"; dnull[0]["consumption_ref"] = "null.json"
    r5 = capability_routing.evaluate_routing(dnull, require_all=False, base_dir=tmp_path,
                                             strict=True, task_id="T86",
                                             task_features=["new_capability", "architecture_change"])
    assert r5["ok"] is False
    assert any("EVIDENCE_KIND_MISMATCH:ckrs_research:raw_ref:not_object" in e for e in r5["errors"])
    assert any("EVIDENCE_KIND_MISMATCH:ckrs_research:consumption_ref:not_object" in e for e in r5["errors"])


def test_r12_trc_strict_receipt_fields(tmp_path):
    doc = json.loads((ROOT / "core/toolchains/r14-toolchain.json").read_text(encoding="utf-8"))
    for tid, ob in doc["obligations"].items():
        assert tool_realization.evaluate_realization(
            ob, doc["realizations"][tid], ["T120"], base_dir=ROOT, strict=True)["ok"], tid
    tid = next(iter(doc["obligations"]))
    rec = copy.deepcopy(doc["realizations"][tid])
    badref = tmp_path / "consumer-bad.json"
    raw = json.loads((ROOT / rec["consumer_receipts"][0]["receipt_ref"]).read_text(encoding="utf-8"))
    raw["exit"] = 1
    write_json(badref, raw)
    rec["consumer_receipts"][0]["receipt_ref"] = "consumer-bad.json"
    r = tool_realization.evaluate_realization(doc["obligations"][tid], rec, ["T120"],
                                              base_dir=tmp_path, strict=True)
    assert any("TOOL_CONSUMER_EXIT_NONZERO" in e for e in r["errors"])
    # missing output_sha256, renamed probe file, mismatched probe output digest
    no_out = copy.deepcopy(doc["realizations"][tid]); no_out.pop("output_sha256")
    assert tool_realization.evaluate_realization(
        doc["obligations"][tid], no_out, ["T118"], base_dir=ROOT, strict=True)["ok"] is False
    renamed = copy.deepcopy(doc["realizations"][tid]); renamed["probe_ref"] = "not-json"
    assert tool_realization.evaluate_realization(
        doc["obligations"][tid], renamed, ["T118"], base_dir=ROOT, strict=True)["ok"] is False
    badin = copy.deepcopy(doc["realizations"][tid])
    badin["consumer_receipts"][0]["input_digest"] = "0" * 64
    rin = tool_realization.evaluate_realization(
        doc["obligations"][tid], badin, ["T118"], base_dir=ROOT, strict=True)
    assert any("TOOL_CONSUMER_INPUT_DIGEST_MISMATCH" in e for e in rin["errors"])
    badprobe = copy.deepcopy(doc["realizations"][tid]); badprobe["output_sha256"] = "0" * 64
    rbp = tool_realization.evaluate_realization(
        doc["obligations"][tid], badprobe, ["T118"], base_dir=ROOT, strict=True)
    assert any("TOOL_PROBE_OUTPUT_SHA_MISMATCH" in e for e in rbp["errors"])
    # non-object JSON receipts (array/null/string) must fail closed
    arr_ref = "evidence/e2e/lanes-demo.json"
    assert isinstance(json.loads((ROOT / arr_ref).read_text(encoding="utf-8")), list)
    for field in ("probe_ref", "consumer"):
        recx = copy.deepcopy(doc["realizations"][tid])
        recx["output_sha256"] = "f" * 64
        recx["executable_sha256"] = "e" * 64
        if field == "probe_ref":
            recx["probe_ref"] = arr_ref
        else:
            recx["consumer_receipts"][0]["receipt_ref"] = arr_ref
            recx["consumer_receipts"][0]["input_digest"] = "f" * 64
        rx = tool_realization.evaluate_realization(
            doc["obligations"][tid], recx, ["T118"], base_dir=ROOT, strict=True)
        assert rx["ok"] is False, (field, rx)


def test_r12_loop09_exclusions_exact_and_fake_pass_rejected(tmp_path):
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    auth_sha = _sha(ROOT / "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md")
    # a required case can never be excluded
    bad = copy.deepcopy(scope); bad.pop("contract_digest")
    bad["authorized_exclusions"] = [{
        "case_id": "AC-AES-178",
        "owner_authority_ref": "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
        "owner_authority_sha256": auth_sha}]
    bad = full_scope.seal(bad, "contract_digest")
    assert "REQUIRED_CASE_CANNOT_BE_EXCLUDED:AC-AES-178" in \
        full_scope.validate_scope_contract(bad, root=ROOT)
    # exclusion with fake authority sha rejected
    bad2 = copy.deepcopy(scope); bad2.pop("contract_digest")
    bad2["authorized_exclusions"] = [{
        "case_id": "AC-EXTRA-1", "owner_authority_ref": "README.md",
        "owner_authority_sha256": "0" * 64}]
    bad2 = full_scope.seal(bad2, "contract_digest")
    assert any("AUTHORIZED_EXCLUSION_AUTH_INVALID" in e for e in
               full_scope.validate_scope_contract(bad2, root=ROOT))
    # exact disjoint exclusion with real authority sha is allowed
    good = copy.deepcopy(scope); good.pop("contract_digest")
    good["authorized_exclusions"] = [{
        "case_id": "AC-EXTRA-1",
        "owner_authority_ref": "AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
        "owner_authority_sha256": auth_sha}]
    good = full_scope.seal(good, "contract_digest")
    assert full_scope.validate_scope_contract(good, root=ROOT) == []
    # fake PASS: status stays PASS while the real exit code is non-zero
    b = _bundle(tmp_path)
    assert _evaluate(b, tmp_path)["ok"] is True
    b["ledger"]["cases"][0]["exit"] = 1
    b["ledger"].pop("ledger_digest"); b["ledger"] = full_scope.seal(b["ledger"], "ledger_digest")
    b["binding"]["ledger_digest"] = b["ledger"]["ledger_digest"]
    b["binding"].pop("binding_digest"); b["binding"] = full_scope.seal(b["binding"], "binding_digest")
    rf = _evaluate(b, tmp_path)
    assert not rf["ok"] and any("RUN_FAILED" in e for e in rf["errors"])


def test_r12_loop10_ci_readback_requires_current_commit():
    from aes.evidence import verify_remote_readback
    commit, tag = "a" * 40, "v1.0.0"
    good = {
        "kind": "AES_REMOTE_READBACK", "main_matches": True,
        "local_main": commit, "remote_main": commit, "tag": tag,
        "local_tag_commit": commit, "remote_tag_commit": commit,
        "actions_runs": [{"head_sha": commit, "status": "completed", "conclusion": "success"}],
        "check_runs": [{"status": "completed", "conclusion": "success"}],
        "release": {"tag_name": tag, "assets": [
            {"name": "aes-1.0.0-plugin.zip", "state": "uploaded", "bytes": 1}]},
    }
    assert verify_remote_readback(good, expected_commit=commit, expected_tag=tag)["ok"] is True
    wrong = copy.deepcopy(good); wrong["actions_runs"][0]["head_sha"] = "b" * 40
    ew = verify_remote_readback(wrong, expected_commit=commit, expected_tag=tag)
    assert not ew["ok"] and "CI_RUN_MISSING_FOR_CURRENT_HEAD" in ew["errors"]
    skipped = copy.deepcopy(good); skipped["actions_runs"][0]["conclusion"] = "skipped"
    es = verify_remote_readback(skipped, expected_commit=commit, expected_tag=tag)
    assert not es["ok"] and any("CI_NOT_GREEN" in e for e in es["errors"])
    failed = copy.deepcopy(good); failed["check_runs"][0]["conclusion"] = "failure"
    ef = verify_remote_readback(failed, expected_commit=commit, expected_tag=tag)
    assert not ef["ok"] and "CHECK_NOT_GREEN" in ef["errors"]
    tbad = copy.deepcopy(good); tbad["remote_tag_commit"] = "c" * 40
    et = verify_remote_readback(tbad, expected_commit=commit, expected_tag=tag)
    assert not et["ok"] and "TAG_COMMIT_MISMATCH" in et["errors"]


def test_r12_loop_audit_registry_errors_fail(tmp_path):
    tc = json.loads((ROOT / "core/toolchains/r14-toolchain.json").read_text(encoding="utf-8"))
    tc["errors"] = ["injected registry failure"]
    p = tmp_path / "tc.json"; write_json(p, tc)
    r = loop_audit.audit_loop(ROOT, toolchain_path=str(p))
    assert not r["ok"] and any("TRC_REGISTRY:injected" in e for e in r["errors"])


def test_r12_edl_report_paired_manifest():
    from aes.control_ledger import canonical_digest
    dd = ROOT / "evidence/r12/dogfood"
    rep = json.loads((dd / "edl-r12-report.json").read_text(encoding="utf-8"))
    before = json.loads((dd / "before-manifest.json").read_text(encoding="utf-8"))
    after = json.loads((dd / "after-manifest.json").read_text(encoding="utf-8"))
    oracle = json.loads((dd / "oracle/task-manifest.json").read_text(encoding="utf-8"))
    assert before["kind"] == after["kind"] == "AES_EDL_RUN_MANIFEST"
    assert before["phase"] == "before" and after["phase"] == "after"
    assert before["oracle_digest"] == canonical_digest(oracle)
    assert after["oracle_digest"] == before["oracle_digest"]
    assert rep["same_oracle"] == (before["oracle_digest"] == after["oracle_digest"]) is True
    assert before["status"] == "RED" and after["status"] == "GREEN"
    assert before["red_detected"] == {"D5": True, "D6": True}
    assert after["results"]["D5"]["ok"] is False and after["results"]["D6"]["errors"]
    assert after["results"]["D5"]["existing_file_without_sha_rejected"] is True
    assert hashlib.sha256((dd / "red-r12.json").read_bytes()).hexdigest() == before["raw_sha256"]
    assert (dd / "after-r12.json").read_bytes() == (dd / "after-manifest.json").read_bytes()
    assert rep["before_manifest_ref"] == "evidence/r12/dogfood/before-manifest.json"
    assert rep["after_manifest_ref"] == "evidence/r12/dogfood/after-manifest.json"
    assert rep["status"] == "IMPROVED" and rep["same_oracle"] is True
    assert rep["same_oracle_basis"] == "before_after_run_manifest_oracle_digest_equal"
    assert {d["id"] for d in rep["defects"]} == {"D5", "D6"}
    assert all(d["red_detected"] and d["fixed"] for d in rep["defects"])
    assert isinstance(rep["metrics"]["wall_seconds"], (int, float)) and rep["metrics"]["wall_seconds"] >= 0
    assert rep["metrics"]["tokens"] == "NOT_MEASURED" and rep["metrics"]["cost"] == "NOT_MEASURED"
    assert isinstance(rep["metrics"]["regression_failures"], int)
    assert rep["metrics"]["regression_failures"] == 0


def test_r12_sources_bundle_and_docs_sync():
    src = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    assert src["revision"] == "2026.12.23-r14"
    assert len(src["requirements"]) == 130 and len(src["dag"]) == 208
    assert len(src["acceptance_cases"]) == 228
    bundle = json.loads((ROOT / "AMBP/bundle/bundle.json").read_text(encoding="utf-8"))
    assert bundle["revision"] == "2026.12.23-r14"
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "v1.0.0" in agents and "2026.12.23-r14" in agents
    assert "0.5.0" in agents and "0.7.0" in agents and "r14-toolchain.json" in agents
    assert 'Blueprint Compiler `0.4.0`' not in agents
    assert "213 passed" not in agents
    assert (ROOT / "AMBP/r12/SELF-CHECK-REPORT.md").is_file()
    for p in (ROOT / "AGENTS.md", ROOT / "README.md", ROOT / "AMBP/GOAL.md",
              ROOT / "AMBP/MASTER-BLUEPRINT.md", ROOT / "AMBP/r12/SELF-CHECK-REPORT.md"):
        t = p.read_text(encoding="utf-8")
        for forbidden in ("PLANNED", "UNIMPLEMENTED", "CANDIDATE_ACTIVE", "runtime 缺口"):
            assert forbidden not in t, (p.name, forbidden)


def test_r12_review_and_binding_integrity(tmp_path):
    from aes.control_ledger import canonical_digest
    b = _bundle(tmp_path)
    assert _evaluate(b, tmp_path)["ok"] is True
    # stale review.ledger_digest after ledger changes is rejected
    c1 = copy.deepcopy(b)
    c1["ledger"]["created_at"] = "2026-12-22T00:00:00Z"
    c1["ledger"].pop("ledger_digest")
    c1["ledger"] = full_scope.seal(c1["ledger"], "ledger_digest")
    c1["binding"]["ledger_digest"] = c1["ledger"]["ledger_digest"]
    c1["binding"].pop("binding_digest")
    c1["binding"] = full_scope.seal(c1["binding"], "binding_digest")
    r1 = _evaluate(c1, tmp_path)
    assert not r1["ok"] and "REVIEW_LEDGER_MISMATCH" in r1["errors"]
    # review plan_revision mismatch
    c2 = copy.deepcopy(b)
    c2["review"]["plan_revision"] = 999
    c2["review"].pop("review_digest")
    c2["review"] = full_scope.seal(c2["review"], "review_digest")
    r2 = _evaluate(c2, tmp_path)
    assert not r2["ok"] and "REVIEW_PLAN_REVISION_MISMATCH" in r2["errors"]
    # missing review_digest
    c3 = copy.deepcopy(b); c3["review"].pop("review_digest")
    r3 = _evaluate(c3, tmp_path)
    assert not r3["ok"] and "FSAR_REVIEW_DIGEST_MISMATCH" in r3["errors"]
    # binding kind / binding_digest tamper
    c4 = copy.deepcopy(b); c4["binding"]["kind"] = "WRONG"
    c4["binding"].pop("binding_digest")
    c4["binding"] = full_scope.seal(c4["binding"], "binding_digest")
    r4 = _evaluate(c4, tmp_path)
    assert not r4["ok"] and "BINDING_SCHEMA_INVALID" in r4["errors"]
    c5 = copy.deepcopy(b); c5["binding"]["plan_digest"] = "f" * 64
    r5 = _evaluate(c5, tmp_path)
    assert not r5["ok"] and "BINDING_DIGEST_MISMATCH" in r5["errors"]
    # raw file replaced by a non-raw blob (even with matching sha) rejected
    c6 = copy.deepcopy(b)
    fake = tmp_path / "fake-raw.md"
    fake.write_text("# not execution raw\n", encoding="utf-8")
    row = c6["ledger"]["cases"][0]
    row["raw_ref"] = fake.name
    row["raw_sha256"] = hashlib.sha256(fake.read_bytes()).hexdigest()
    c6["ledger"].pop("ledger_digest")
    c6["ledger"] = full_scope.seal(c6["ledger"], "ledger_digest")
    c6["binding"]["ledger_digest"] = c6["ledger"]["ledger_digest"]
    c6["binding"].pop("binding_digest")
    c6["binding"] = full_scope.seal(c6["binding"], "binding_digest")
    c6["review"]["ledger_digest"] = c6["ledger"]["ledger_digest"]
    c6["review"].pop("review_digest")
    c6["review"] = full_scope.seal(c6["review"], "review_digest")
    r6 = _evaluate(c6, tmp_path)
    assert not r6["ok"] and any("EXECUTION_RAW_INVALID" in e for e in r6["errors"])
    # snapshot_digest must match an actual frozen snapshot manifest when present
    c7 = copy.deepcopy(b)
    manifest = {"schema_version": 1, "kind": "AES_FSAR_FROZEN_SNAPSHOT",
                "files": [{"path": "x", "bytes": 1, "sha256": "0" * 64}]}
    manifest["snapshot_digest"] = canonical_digest(manifest)
    (tmp_path / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")
    r7 = _evaluate(c7, tmp_path)
    assert not r7["ok"] and "REVIEW_SNAPSHOT_MISMATCH" in r7["errors"]
    # raw without argv is rejected
    c8 = copy.deepcopy(b)
    rr0 = c8["ledger"]["cases"][0]
    rp0 = tmp_path / rr0["raw_ref"]
    rd0 = json.loads(rp0.read_text(encoding="utf-8"))
    rd0.pop("argv")
    rp0.write_text(json.dumps(rd0) + "\n", encoding="utf-8")
    rr0["raw_sha256"] = hashlib.sha256(rp0.read_bytes()).hexdigest()
    c8["ledger"].pop("ledger_digest"); c8["ledger"] = full_scope.seal(c8["ledger"], "ledger_digest")
    c8["binding"]["ledger_digest"] = c8["ledger"]["ledger_digest"]
    c8["binding"].pop("binding_digest"); c8["binding"] = full_scope.seal(c8["binding"], "binding_digest")
    c8["review"]["ledger_digest"] = c8["ledger"]["ledger_digest"]
    c8["review"].pop("review_digest"); c8["review"] = full_scope.seal(c8["review"], "review_digest")
    r8 = _evaluate(c8, tmp_path)
    assert not r8["ok"] and any("EXECUTION_RAW_ARGV_MISSING" in e for e in r8["errors"])
    # producer_receipt_ref must resolve to the same verified raw, not an arbitrary token
    c9 = copy.deepcopy(b)
    c9["ledger"]["cases"][0]["producer_receipt_ref"] = "nonexistent://not-a-receipt"
    c9["ledger"].pop("ledger_digest"); c9["ledger"] = full_scope.seal(c9["ledger"], "ledger_digest")
    c9["binding"]["ledger_digest"] = c9["ledger"]["ledger_digest"]
    c9["binding"].pop("binding_digest"); c9["binding"] = full_scope.seal(c9["binding"], "binding_digest")
    c9["review"]["ledger_digest"] = c9["ledger"]["ledger_digest"]
    c9["review"].pop("review_digest"); c9["review"] = full_scope.seal(c9["review"], "review_digest")
    r9 = _evaluate(c9, tmp_path)
    assert not r9["ok"] and any("EXECUTION_PRODUCER_MISMATCH" in e for e in r9["errors"])


def test_r12_plan_revision_binding_required(tmp_path):
    state, acc, _ = _mission_receipt(tmp_path, register=True)
    bad = copy.deepcopy(acc)
    bad["plan_revision"] = bad["plan_revision"] + 1
    bad.pop("digest"); bad["digest"] = canonical_digest(bad)
    with pytest.raises(AESError) as e:
        orchestrator.verify_accept(state, write_json(tmp_path / "badpr.json", bad))
    assert e.value.code in ("ACCEPTANCE_PLAN_MISMATCH", "MISSION_BINDING_MISMATCH")
    bad2 = copy.deepcopy(acc)
    bad2.pop("plan_revision")
    bad2.pop("digest"); bad2["digest"] = canonical_digest(bad2)
    with pytest.raises(AESError) as e2:
        orchestrator.verify_accept(state, write_json(tmp_path / "nopr.json", bad2))
    assert e2.value.code == "ACCEPTANCE_RECEIPT_INVALID"


def test_r12_full_scope_acceptance_and_mission_e2e():
    if AMBP_REVISION != "2026.12.23-r14":
        pytest.skip("historical r14 full-scope acceptance evidence; current r19 evidence is covered separately")
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    res = json.loads((ROOT / "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json").read_text(encoding="utf-8"))
    if res.get("status") == "PENDING_FSAR_FINALIZATION":
        # Ordering contract: this assertion set validates the post-FSAR
        # acceptance artifacts; it runs in the final regression after Main
        # finalizes the trusted acceptance result.
        pytest.skip("full-scope acceptance awaits independent FSAR finalization")
    assert res["status"] == "FULL_SCOPE_ACCEPTED" and res["mission_accepted"] is True
    assert res["scope_digest"] == full_scope.scope_digest(scope)
    review = json.loads((ROOT / "evidence/r14/full-scope/fsar-review.json").read_text(encoding="utf-8"))
    assert review["verdict"] == "ACCEPT" and review["full_scope"] is True
    e2e = json.loads((ROOT / "evidence/r14/full-scope/mission-acceptance-e2e.json").read_text(encoding="utf-8"))
    assert e2e["ok"] is True and e2e["mission_state"] == "ACCEPTED"
    assert e2e["idempotent_reuse"] is True
    from aes import trust_anchors
    if not trust_anchors.anchor_path().is_file():
        pytest.skip("external detached trust anchor is not provisioned in this environment")
    # the real delivered ledger/binding must pass the full evaluator itself
    oracle = json.loads((ROOT / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    ledger = json.loads((ROOT / "evidence/r14/full-scope/ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((ROOT / "evidence/r14/full-scope/binding.json").read_text(encoding="utf-8"))
    ev = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                       root=ROOT, require_review=False)
    assert ev["ok"] is True and ev["status"] == "FULL_SCOPE_ACCEPTED" and ev["errors"] == []


def test_r12_external_trust_anchor_rejects_reseal_tamper():
    from aes import trust_anchors
    ap = trust_anchors.anchor_path()
    if not ap.is_file():
        pytest.skip("external trust anchor is provisioned after the oracle run")
    if (ROOT / "evidence/r22/AMBP/r22/R22-SELF-CHECK.json").is_file():
        pytest.skip("r20 external anchor is immutable history; current additive r22 closure is validated by R22-SELF-CHECK and loop_audit r22 branch")
    anchor = json.loads(ap.read_text(encoding="utf-8"))
    if anchor.get("revision") != AMBP_REVISION or anchor.get("product_version") != __version__:
        pytest.skip("historical sealed anchor is preserved; current r19 anchor is covered by r19 evidence")
    anchor_rev = str(anchor.get("revision") or "")
    additive_round = ("r20" if "-r20-" in anchor_rev else
                      "r19" if "-r19-" in anchor_rev else None)
    scope = json.loads((ROOT / (f"AMBP/{additive_round}/full_scope/scope.json"
                                if additive_round else "AMBP/full_scope/scope.json")).read_text(encoding="utf-8"))
    oracle = json.loads((ROOT / (f"AMBP/{additive_round}/full_scope/oracle-lock.json"
                                 if additive_round else "AMBP/full_scope/oracle-lock.json")).read_text(encoding="utf-8"))
    ev_round = additive_round or "r14"
    ledger = json.loads((ROOT / f"evidence/{ev_round}/full-scope/ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((ROOT / f"evidence/{ev_round}/full-scope/binding.json").read_text(encoding="utf-8"))
    kw = dict(scope_digest=full_scope.scope_digest(scope),
              oracle_digest=full_scope.oracle_digest(oracle), ledger=ledger,
              ledger_digest_val=full_scope.ledger_digest(ledger), binding=binding,
              review=None, require_review=False,
              subject_digest=binding["subject_digest"],
              cases_sha256=_sha(ROOT / (f"AMBP/{additive_round}/acceptance/cases.tsv"
                                        if additive_round else "AMBP/acceptance/cases.tsv")),
              sources_sha256=scope["source_manifest_sha256"])
    assert trust_anchors.verify(anchor, ROOT, **kw) == []
    bad = copy.deepcopy(anchor); bad["release"]["sha256"] = "0" * 64
    assert any("ANCHOR_RELEASE_MISMATCH" in e for e in trust_anchors.verify(bad, ROOT, **kw))
    raw_key = next(iter(anchor["ledger"]["raw"]))
    bad2 = copy.deepcopy(anchor); bad2["ledger"]["raw"][raw_key] = "0" * 64
    assert any("ANCHOR_RAW_SET_MISMATCH" in e for e in trust_anchors.verify(bad2, ROOT, **kw))
    bad3 = copy.deepcopy(anchor)
    bad3["evidence"]["evidence/r12/pytest-aes.txt"] = "0" * 64
    assert any("ANCHOR_EVIDENCE_MISMATCH" in e for e in trust_anchors.verify(bad3, ROOT, **kw))
    bad4 = copy.deepcopy(anchor); bad4["tcb_sha256"]["src/aes/full_scope.py"] = "1" * 64
    assert any("ANCHOR_TCB_MISMATCH" in e for e in trust_anchors.verify(bad4, ROOT, **kw))
    # forged non-pytest argv is rejected even when raw/ledger agree with each other
    lg_bad = copy.deepcopy(ledger)
    lg_bad["cases"][0]["argv"] = ["python", "-c", "print(1)"]
    lg_bad.pop("ledger_digest"); lg_bad = full_scope.seal(lg_bad, "ledger_digest")
    il = (json.loads((ROOT / f"AMBP/{additive_round}/evidence/INTENT-LEDGER.json").read_text(encoding="utf-8"))
          if additive_round else None)
    rarg = full_scope.evaluate_execution(scope, oracle, lg_bad, None, binding,
                                         root=ROOT, require_review=False,
                                         intent_ledger=il)
    assert rarg["ok"] is False
    cid0 = ledger["cases"][0]["case_id"]
    assert any(f"EXECUTION_RAW_ARGV_MISMATCH:{cid0}" in e for e in rarg["errors"])
    # plan_revision must equal scope_revision
    b_bad = copy.deepcopy(binding)
    b_bad["plan_revision"] = 11
    b_bad.pop("binding_digest"); b_bad = full_scope.seal(b_bad, "binding_digest")
    rpr = full_scope.evaluate_execution(scope, oracle, ledger, None, b_bad,
                                        root=ROOT, require_review=False,
                                        intent_ledger=il)
    assert rpr["ok"] is False and "PLAN_REVISION_SCOPE_MISMATCH" in rpr["errors"]


def test_r12_release_version_manifest_evidence_and_history():
    assert __version__ == "1.1.2" and AMBP_REVISION == "2026.12.26-r20-ckrs-0.9.0-fullstack-promotion"
    prof = json.loads((ROOT / "core/profiles/aes-joint.json").read_text(encoding="utf-8"))
    assert prof["product_version"] == __version__ and prof["ambp_revision"] == AMBP_REVISION
    lock = json.loads((ROOT / "core/AES.lock.json").read_text(encoding="utf-8"))
    assert lock["components"]["AES"]["version"] == __version__
    assert (ROOT / "release/aes-1.0.0-plugin.zip").is_file()
    scan = json.loads((ROOT / "evidence/r12/secret-scan.json").read_text(encoding="utf-8"))
    assert scan["findings"] == [] and scan["ok"] is True
    for rel in ("evidence/r12/loop-audit.json", "evidence/r12/pytest-aes.txt",
                "evidence/r12/pytest-pa.txt", "evidence/r12/pytest-ckrs.txt",
                "evidence/r12/RELEASE-RECEIPT.json", "evidence/r12/install-probe.json"):
        assert (ROOT / rel).is_file(), rel
    assert (ROOT / "release/aes-0.10.0-plugin.zip").is_file()
    assert _sha(ROOT / "release/aes-0.10.0-plugin.zip") == \
        "41f2f69676bbafac6bbe9c8b51043feffa11aae1a02ae37f74cb029acd602714"
    rb = ROOT / "evidence/r12/remote-readback.json"
    if rb.is_file():
        rec = json.loads(rb.read_text(encoding="utf-8"))
        assert rec.get("main_matches") is True
        assert any(r.get("conclusion") == "success" for r in rec.get("actions_runs", []))
    else:
        rr = json.loads((ROOT / "evidence/r12/RELEASE-RECEIPT.json").read_text(encoding="utf-8"))
        assert rr.get("remote_delivery_state") == "PENDING_AFTER_MISSION_ACCEPTANCE"


@pytest.fixture
def tamper_copy():
    """Short-path temp copy of ROOT (Windows MAX_PATH-safe), cleaned up always."""
    base = Path(tempfile.mkdtemp(prefix="r12cand_", dir=str(ROOT.parent)))
    dst = base / "c"
    try:
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    except Exception:
        shutil.rmtree(base, ignore_errors=True)
        raise
    try:
        yield dst
    finally:
        shutil.rmtree(base, ignore_errors=True)


def test_r12_anchor_root_mode_explicit_and_no_marker_fallback(tamper_copy):
    """FSAR-R12-50: snapshot/repo layout is declared in the anchor, never
    inferred from deletable markers or .git; deleting harness files cannot
    switch to a weaker fallback."""
    from aes import trust_anchors
    ap = trust_anchors.anchor_path()
    if not ap.is_file():
        pytest.skip("external trust anchor is provisioned after the oracle run")
    if (ROOT / "evidence/r22/AMBP/r22/R22-SELF-CHECK.json").is_file():
        pytest.skip("r20 external anchor is immutable history; current additive r22 closure is validated by R22-SELF-CHECK and loop_audit r22 branch")
    anchor = json.loads(ap.read_text(encoding="utf-8"))
    if anchor.get("revision") != AMBP_REVISION or anchor.get("product_version") != __version__:
        pytest.skip("historical sealed anchor is preserved; current r19 anchor is covered by r19 evidence")
    anchor_rev = str(anchor.get("revision") or "")
    additive_round = ("r20" if "-r20-" in anchor_rev else
                      "r19" if "-r19-" in anchor_rev else None)
    mode = anchor.get("root_mode")
    assert mode in ("snapshot", "repo")
    dst = tamper_copy
    scope = json.loads((ROOT / (f"AMBP/{additive_round}/full_scope/scope.json"
                                if additive_round else "AMBP/full_scope/scope.json")).read_text(encoding="utf-8"))
    oracle = json.loads((ROOT / (f"AMBP/{additive_round}/full_scope/oracle-lock.json"
                                 if additive_round else "AMBP/full_scope/oracle-lock.json")).read_text(encoding="utf-8"))
    ev_round = additive_round or "r14"
    ledger = json.loads((ROOT / f"evidence/{ev_round}/full-scope/ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((ROOT / f"evidence/{ev_round}/full-scope/binding.json").read_text(encoding="utf-8"))
    scope_d = full_scope.scope_digest(scope)
    oracle_d = full_scope.oracle_digest(oracle)
    if mode == "snapshot":
        # FSAR-R12-50 composite: delete all three root harness files, create
        # .git, copy MANIFEST bytes to the evidence fallback path.
        man_bytes = (dst / "MANIFEST.json").read_bytes()
        for name in ("MANIFEST.json", "snapshot-MANIFEST.json", "REVIEW-BRIEF.json"):
            p = dst / name
            if p.exists():
                p.unlink()
        (dst / ".git").mkdir()
        fb = dst / "evidence/r14/full-scope/snapshot-MANIFEST.json"
        fb.parent.mkdir(parents=True, exist_ok=True)
        fb.write_bytes(man_bytes)
        ev = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                           root=dst, require_review=False)
        assert ev["ok"] is False and ev["status"] == "FAIL_CLOSED"
        for code in ("SNAPSHOT_MANIFEST_MISSING",
                     "ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json",
                     "ANCHOR_SNAPSHOT_HARNESS_MISSING:snapshot-MANIFEST.json",
                     "ANCHOR_SNAPSHOT_HARNESS_MISSING:REVIEW-BRIEF.json"):
            assert code in ev["errors"], (code, ev["errors"])
        # Even with require_review=True AND a test-only anchor review pin that
        # matches a supplied review, the deleted harness still fails closed.
        pinned = copy.deepcopy(anchor)
        pinned["review"] = {"review_digest": "a" * 64, "raw_sha256": "b" * 64,
                            "reviewer_context_id": "fsar-test-only"}
        fake_review = {"review_digest": "a" * 64, "raw_sha256": "b" * 64,
                       "reviewer_context_id": "fsar-test-only",
                       "snapshot_digest": anchor["snapshot"]["snapshot_digest"]}
        a_errs = trust_anchors.verify(
            pinned, dst, scope_digest=scope_d, oracle_digest=oracle_d,
            ledger=ledger, ledger_digest_val=full_scope.ledger_digest(ledger),
            binding=binding, review=fake_review, require_review=True,
            subject_digest=binding["subject_digest"],
            cases_sha256=_sha(ROOT / "AMBP/acceptance/cases.tsv"),
            sources_sha256=scope["source_manifest_sha256"])
        for code in ("ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json",
                     "ANCHOR_SNAPSHOT_HARNESS_MISSING:snapshot-MANIFEST.json",
                     "ANCHOR_SNAPSHOT_HARNESS_MISSING:REVIEW-BRIEF.json"):
            assert code in a_errs, (code, a_errs)
        ev2 = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                            root=dst, require_review=True)
        assert ev2["ok"] is False
        la = loop_audit.audit_loop(dst)
        assert la["ok"] is False and la["status"] == "FAIL_CLOSED"
        assert "FSOC:SNAPSHOT_MANIFEST_MISSING" in la["errors"], la["errors"]
        assert any("ANCHOR_SNAPSHOT_HARNESS_MISSING" in e for e in la["errors"])
    else:
        # repo layout: requires real .git and forbids root-level snapshot
        # harness files so the repo cannot impersonate a frozen snapshot.
        (dst / ".git").mkdir()
        intent_ledger = None
        if additive_round:
            intent_ledger = json.loads((ROOT / f"AMBP/{additive_round}/evidence/INTENT-LEDGER.json").read_text(encoding="utf-8"))
        base = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                             root=dst, require_review=False,
                                             intent_ledger=intent_ledger)
        assert base["ok"] is True and base["status"] == "FULL_SCOPE_ACCEPTED", base.get("errors")
        (dst / "MANIFEST.json").write_text("{}\n", encoding="utf-8")
        (dst / "REVIEW-BRIEF.json").write_text("{}\n", encoding="utf-8")
        ev = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                           root=dst, require_review=False,
                                           intent_ledger=intent_ledger)
        assert ev["ok"] is False and ev["status"] == "FAIL_CLOSED"
        for name in ("MANIFEST.json", "REVIEW-BRIEF.json"):
            assert f"ANCHOR_ROOT_MODE_VIOLATION:repo_has_root_harness:{name}" in ev["errors"], \
                (name, ev["errors"])


def test_r12_loop_audit_recomputes_subject_and_snapshot_rows(tamper_copy):
    """FSAR-R12-51: loop_audit must recompute the candidate subject tree and
    validate snapshot MANIFEST rows/coverage, not trust binding self-reports."""
    from aes import trust_anchors
    ap = trust_anchors.anchor_path()
    if not ap.is_file():
        pytest.skip("external trust anchor is provisioned after the oracle run")
    anchor = json.loads(ap.read_text(encoding="utf-8"))
    if anchor.get("revision") != AMBP_REVISION or anchor.get("product_version") != __version__:
        pytest.skip("historical sealed anchor is preserved; current r19 anchor is covered by r19 evidence")
    mode = anchor.get("root_mode")
    assert mode in ("snapshot", "repo")
    dst = tamper_copy
    if mode == "repo":
        (dst / ".git").mkdir()
    base = loop_audit.audit_loop(dst)
    assert base["ok"] is True and base["status"] == "STRUCTURAL_PASS_ONLY"
    assert base["errors"] == [], base["errors"]
    assert base["authority"] == "STRUCTURAL_ONLY" and base["can_accept_mission"] is False
    for rel in ("src/aes/purpose.py", "tests/test_ambp_r12_upgrade.py", "README.md"):
        p = dst / rel
        orig = p.read_bytes()
        p.write_bytes(orig + b"\n# r12-51 subagent tamper\n")
        r = loop_audit.audit_loop(dst)
        assert r["ok"] is False and r["status"] == "FAIL_CLOSED", rel
        assert "FSOC:SUBJECT_TREE_DIGEST_MISMATCH" in r["errors"], (rel, r["errors"])
        assert r["authority"] == "STRUCTURAL_ONLY" and r["can_accept_mission"] is False
        if mode == "snapshot":
            assert "FSOC:SNAPSHOT_MANIFEST_ROWS_INVALID" in r["errors"], (rel, r["errors"])
        p.write_bytes(orig)
        back = loop_audit.audit_loop(dst)
        assert back["ok"] is True and back["errors"] == [], (rel, back["errors"])
    if mode == "snapshot":
        # tamper + full manifest reseal: rows are fixed and snapshot_digest is
        # recomputed, but the anchor pins the original harness bytes -> still
        # fail-closed.
        from aes.control_ledger import canonical_digest
        p = dst / "src/aes/purpose.py"
        orig = p.read_bytes()
        p.write_bytes(orig + b"\n# r12-51 resealed tamper\n")
        man = json.loads((dst / "MANIFEST.json").read_text(encoding="utf-8"))
        for rw in man["files"]:
            if rw.get("path") == "src/aes/purpose.py":
                rw["bytes"] = p.stat().st_size
                rw["sha256"] = _sha(p)
        man.pop("snapshot_digest", None)
        man["snapshot_digest"] = canonical_digest(man)
        blob = json.dumps(man, ensure_ascii=False, indent=2) + "\n"
        (dst / "MANIFEST.json").write_text(blob, encoding="utf-8")
        (dst / "snapshot-MANIFEST.json").write_text(blob, encoding="utf-8")
        r = loop_audit.audit_loop(dst)
        assert r["ok"] is False and r["status"] == "FAIL_CLOSED"
        assert "FSOC:SUBJECT_TREE_DIGEST_MISMATCH" in r["errors"], r["errors"]
        assert any("ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json" in e for e in r["errors"]), \
            r["errors"]
        p.write_bytes(orig)

def test_r12_pytest_summary_pin_rejects_forged_failure_summary(tamper_copy):
    """FSAR round18 BF-01: a failing/error pytest summary anywhere must be rejected."""
    from aes import trust_anchors
    allowed = ["275 passed, 2 skipped", "274 passed, 3 skipped", "276 passed, 3 skipped"]
    assert trust_anchors.pytest_summary_allowed(
        "274 passed, 3 skipped in 1.20s (0:00:01)\n", allowed) is True
    assert not trust_anchors.pytest_summary_allowed(
        "275 passed, 2 skipped in 0.50s\n1 failed, 274 passed, 2 skipped in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "1 failed, 274 passed, 2 skipped in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "275 passed, 2 skipped, 1 error in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed("1 error in 0.01s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "275 passed, 2 skipped in 0.5s\n275 passed, 2 skipped in 0.6s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "276 passed, 3 skipped in 0.50s\n"
        "1 failed, 275 passed, 3 skipped, 2 deselected in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "1 error, 275 passed, 3 skipped, 1 deselected in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "1 rerun, 276 passed, 3 skipped in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "\x1b[31m1 failed\x1b[0m, 275 passed, 3 skipped in 0.60s\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "276 passed, 3 skipped in 0.60s\nFAILED tests/test_x.py::test_y\n", allowed)
    assert not trust_anchors.pytest_summary_allowed(
        "276 passed, 3 skipped in 0.60s\n==== short test summary info ====\n", allowed)
    assert trust_anchors.pytest_summary_allowed(
        "\x1b[32m276 passed, 3 skipped in 0.60s\x1b[0m\n", allowed) is True
    ap = trust_anchors.anchor_path()
    if not ap.is_file():
        pytest.skip("external trust anchor is not provisioned in this environment")
    anchor_doc = json.loads(ap.read_text(encoding="utf-8"))
    if anchor_doc.get("root_mode") == "repo":
        (tamper_copy / ".git").mkdir(exist_ok=True)
    ev = tamper_copy / "evidence/r12/pytest-aes.txt"
    orig = ev.read_bytes()
    ev.write_text("275 passed, 2 skipped in 0.50s\n"
                  "1 failed, 274 passed, 2 skipped in 0.60s\n", encoding="utf-8")
    try:
        scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
        oracle = json.loads((ROOT / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
        ledger = json.loads((ROOT / "evidence/r14/full-scope/ledger.json").read_text(encoding="utf-8"))
        binding = json.loads((ROOT / "evidence/r14/full-scope/binding.json").read_text(encoding="utf-8"))
        res = full_scope.evaluate_execution(scope, oracle, ledger, None, binding,
                                            root=tamper_copy, require_review=False)
        assert res["ok"] is False
        assert any("ANCHOR_EVIDENCE_MISMATCH:evidence/r12/pytest-aes.txt" in e
                   for e in res["errors"]), res["errors"]
        la = loop_audit.audit_loop(tamper_copy)
        assert la["ok"] is False
        assert any("ANCHOR_EVIDENCE_MISMATCH:evidence/r12/pytest-aes.txt" in e
                   for e in la["errors"]), la["errors"]
    finally:
        ev.write_bytes(orig)


def test_r22_loop_audit_keeps_historical_fsoc_errors(tamper_copy, tmp_path, monkeypatch):
    """Regression for R1-B2: an additive r22 closure must not mask oracle,
    scope, trust-anchor or other historical FSOC failures."""
    if not (tamper_copy / "evidence/r22/AMBP/r22/R22-SELF-CHECK.json").is_file():
        pytest.skip("r22 closure is not present in this baseline")
    oracle_path = tamper_copy / "AMBP/r20/full_scope/oracle-lock.json"
    original = oracle_path.read_bytes()
    try:
        oracle = json.loads(original.decode("utf-8-sig"))
        oracle["mission_id"] = "TAMPERED-ORACLE-MISSION"
        oracle_path.write_text(
            json.dumps(oracle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result = loop_audit.audit_loop(tamper_copy)
    finally:
        oracle_path.write_bytes(original)
    assert result["ok"] is False and result["status"] == "FAIL_CLOSED"
    assert any("FSOC:ORACLE_MISSION_MISMATCH" in e for e in result["errors"]), result["errors"]
    # A tampered/re-sealed external anchor candidate cannot use the expected
    # historical drift suppression: the literal r20 binding match is required.
    from aes import trust_anchors
    original_anchor = json.loads(
        trust_anchors.anchor_path("r20").read_text(encoding="utf-8-sig"))
    tampered_anchor = json.loads(json.dumps(original_anchor))
    tampered_anchor["candidate"]["subject_digest"] = "f" * 64
    tampered_anchor["candidate"]["build_digest"] = "f" * 64
    anchor_file = tmp_path / "r20-anchor-tampered.json"
    anchor_file.write_text(
        json.dumps(tampered_anchor, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    monkeypatch.setattr(
        trust_anchors, "anchor_path",
        lambda revision=None: anchor_file if revision in (None, "r20", "r22") else anchor_file,
    )
    anchor_result = loop_audit.audit_loop(tamper_copy)
    assert anchor_result["ok"] is False
    assert any("ANCHOR_CANDIDATE_MISMATCH" in e for e in anchor_result["errors"]), \
        anchor_result["errors"]
    assert anchor_result["checks"]["fsoc"].get("historical_r20_anchor_literal_match") is False


def test_r12_shipped_docs_sanity_and_acceptance_state_consistency():
    """FSAR round18 BF-02/BF-04: shipped docs must be clean text and any
    accepted marker must be backed by matching review/ledger artifacts."""
    docs = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "CLOSEOUT.md",
            ROOT / "HANDOFF.md", ROOT / "RELEASE-v1.0.0.md"]
    docs += sorted((ROOT / "gpt-upgrade-2026-12-22-v0110").glob("*.md"))
    assert docs
    for p in docs:
        assert p.is_file(), p
        raw = p.read_bytes().decode("utf-8")
        bad = [hex(ord(c)) for c in raw
               if (ord(c) < 32 and c not in "\n\r\t") or ord(c) == 127]
        assert not bad, (p.name, bad[:5])
        assert "fsar-r12-round18" not in raw, p.name
    gpt_readme = (ROOT / "gpt-upgrade-2026-12-22-v0110" / "README.md").read_text(encoding="utf-8")
    assert ".\\aes\\scripts\\aes_cli.py version" in gpt_readme
    # AMBP/r14/FULL-SCOPE-ACCEPTANCE.json is the immutable historical r14
    # baseline receipt (its ledger digest refers to the historical r14 ledger).
    # The current re-sealed acceptance lives in evidence/r14/full-scope.
    hist_acc = json.loads((ROOT / "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json").read_text(encoding="utf-8"))
    assert hist_acc.get("status") in ("FULL_SCOPE_ACCEPTED", "PENDING_FSAR_FINALIZATION")
    acc = json.loads((ROOT / "evidence/r14/full-scope/acceptance-result.json").read_text(encoding="utf-8"))
    ledger = json.loads((ROOT / "evidence/r14/full-scope/ledger.json").read_text(encoding="utf-8"))
    fsar_p = ROOT / "evidence/r14/full-scope/fsar-review.json"
    assert acc.get("status") == "FULL_SCOPE_ACCEPTED"
    assert fsar_p.is_file()
    rv = json.loads(fsar_p.read_text(encoding="utf-8"))
    assert rv.get("verdict") in ("ACCEPT", "ACCEPTED", "PASS")
    assert rv.get("ledger_digest") == ledger["ledger_digest"]
    assert acc.get("ledger_digest") == ledger["ledger_digest"]
