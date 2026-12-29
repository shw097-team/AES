import json
import shutil
from pathlib import Path

import pytest

from aes.p2 import tuned
from aes.r21.common import R21Error, canonical_digest, sha256_file

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
MODEL_JSON = (WORKSPACE / "fleet/seat2-claude-code/evidence/sources/"
              "observed-go-model-deepseek-v4.1-flash.json")
T02 = (WORKSPACE / "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"
       "/evidence/T02")
T02_REL = T02.relative_to(WORKSPACE)

ROLE_FILES = (
    ("task_receipt", "T02-TASK-RECEIPT.json"),
    ("dual_run_diff", "DUAL-RUN-DIFF.json"),
    ("brief", "dual-run/run/brief.md"),
    ("direct_envelope", "seat2-cli/decision-envelope.json"),
    ("direct_stdout", "seat2-cli/seat2-direct.stdout.txt"),
    ("direct_settings", "seat2-cli/claude-config/settings.json"),
    ("orca_envelope", "seat2-orca/decision-envelope.json"),
    ("orca_stdout", "seat2-orca/stdout.txt"),
    ("orca_exec_receipt", "seat2-orca/exec-receipt.json"),
    ("orca_settings", "seat2-orca/claude-config-155339667718/settings.json"),
)


def _raw_refs(base: Path) -> list[dict]:
    refs = []
    for role, rel in ROLE_FILES:
        p = base / rel
        assert p.is_file(), p
        refs.append({
            "path": (T02_REL / rel).as_posix(),
            "sha256": sha256_file(p),
            "role": role,
        })
    return refs


def _closure_from_refs(refs: list[dict], *, root: Path, declared: dict | None = None) -> dict:
    derived = tuned.derive_bline_premises(refs, root=root)
    prem = derived["premises"]
    decl = {f: True for f in tuned.BLINE_PREMISE_FIELDS} if declared is None else declared
    doc = {
        "schema_version": 1,
        "kind": "AES_BLINE_VALIDATION_CLOSURE",
        "status": "CLOSED_TEST_ENV_ONLY",
        "direct_official": decl["direct_official"],
        "same_brief": decl["same_brief"],
        "same_subject": decl["same_subject"],
        "same_model_gate": decl["same_model_gate"],
        "read_only_enforced": decl["read_only_enforced"],
        "paired_raw_present": decl["paired_raw_present"],
        "raw_refs": refs,
        "supplemental_validation": {
            "ok": bool(derived.get("ok")),
            "claim_ceiling": "TEST_ENV_ONLY",
            "paired_eval_claim_scope": "DESCRIPTIVE_ONLY",
            "independent_review_required": True,
            **{f: decl[f] for f in tuned.BLINE_PREMISE_FIELDS},
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    doc["closure_digest"] = canonical_digest(doc)
    return doc


def _bline(root: Path = WORKSPACE) -> dict:
    base = T02 if root == WORKSPACE else root / T02_REL
    refs = _raw_refs(base)
    return _closure_from_refs(refs, root=root)


def _model() -> dict:
    return json.loads(MODEL_JSON.read_text(encoding="utf-8"))


def _provider() -> dict:
    caps = ["structured_output", "reasoning", "tool_calls", "text"]
    model_entry_pin = WORKSPACE / "AES/evidence/p2/MODEL-ENTRY.json"
    return {
        "provider_id": "OpenCode Go",
        "endpoint": "https://opencode.ai/inference/go/anthropic",
        "model_id": "deepseek-v4.1-flash",
        "canonical_model_id": "deepseek/deepseek-v4.1-flash-1214",
        "capabilities": caps,
        "receipt_sha256": sha256_file(model_entry_pin),
    }


def _harness() -> dict:
    hr = json.loads(
        (WORKSPACE / "AES/evidence/p2/HARNESS-READONLY.json").read_text(
            encoding="utf-8-sig"))
    return {
        "harness": hr["harness"],
        "capabilities": hr["capabilities"],
        "registration_digest": hr["registration_digest"],
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def _paired():
    tasks = [{"task_id": "T1"}, {"task_id": "T2"}]
    direct = [
        {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 10.0,
         "turns": 4, "tool_error": False, "prompt_tokens": 1000,
         "cached_tokens": 100, "completion_tokens": 200},
        {"task_id": "T2", "correct": True, "false_completion": False, "wall_s": 20.0,
         "turns": 6, "tool_error": False, "prompt_tokens": 2000,
         "cached_tokens": 200, "completion_tokens": 300},
    ]
    router = [
        {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 11.0,
         "turns": 5, "tool_error": False, "prompt_tokens": 900,
         "cached_tokens": 150, "completion_tokens": 210},
        {"task_id": "T2", "correct": True, "false_completion": False, "wall_s": 19.0,
         "turns": 5, "tool_error": False, "prompt_tokens": 1900,
         "cached_tokens": 250, "completion_tokens": 280},
    ]
    return tuned.make_paired_eval(
        tasks, {"direct": direct, "router": router},
        seed=20261229, repo_snapshot_digest="a" * 64)


def _make_pkg(root: Path = WORKSPACE, *, subject_digest: str = "a" * 64) -> dict:
    bl = _bline(root)
    need = ["structured_output", "reasoning", "tool_calls", "text"]
    paired = tuned.build_paired_eval_from_raw_refs(bl["raw_refs"], root=root)
    return tuned.build_tuned_package(
        bline_closure=bl, model_entry=_model(), provider=_provider(),
        harness=_harness(), policy_caps=need, task_need=need,
        health_caps=need, paired_eval=paired,
        rollback={"reversible": True, "router_preserved": True,
                  "credential_migration": False},
        reasoning_policy={"default": "medium", "permanent_high": False,
                          "tiers": ["low", "medium", "high", "max"]},
        root=root, subject_digest=subject_digest)


def _make_review_fixture(root: Path, *, pkg: dict, decision: str = "PASS",
                         subject_digest: str | None = None,
                         tuned_package_digest: str | None = None) -> Path:
    ev = root / "AES/evidence/p2"
    ev.mkdir(parents=True, exist_ok=True)
    raw_p = ev / "REVIEW-ROUND1.stdout.json"
    subject_out = subject_digest if subject_digest is not None else pkg["subject_digest"]
    pkg_out = tuned_package_digest if tuned_package_digest is not None else pkg["package_digest"]
    result_obj = {
        "decision": decision, "summary": "fixture",
        "subject_digest": subject_out, "tuned_package_digest": pkg_out,
        "findings": [], "required_actions": [],
    }
    raw_doc = {
        "modelUsage": {"deepseek-v4.1-flash": {"inputTokens": 100}},
        "num_turns": 3,
        "result": json.dumps(result_obj),
    }
    raw_p.write_text(json.dumps(raw_doc), encoding="utf-8")
    rec = {
        "schema_version": 1,
        "kind": "AES_P2_EXTERNAL_REVIEW_DELTA",
        "latest_verdict_round": 1,
        "subject_digest": subject_out,
        "verdict": result_obj,
        "rounds": [{
            "round": 1,
            "raw_stdout_ref": "evidence/p2/REVIEW-ROUND1.stdout.json",
            "raw_stdout_sha256": sha256_file(raw_p),
            "exit_code": 0,
        }],
        "signed": False,
    }
    rec_p = ev / "EXTERNAL-REVIEW-DELTA.json"
    rec_p.write_text(json.dumps(rec), encoding="utf-8")
    return rec_p


def test_bline_premises_are_derived_from_raw_t02_evidence(tmp_path):
    refs = _raw_refs(T02)
    derived = tuned.derive_bline_premises(refs, root=WORKSPACE)
    assert derived["ok"] is True, derived["errors"]
    assert all(derived["premises"].values())
    bl = _bline()
    res = tuned.verify_bline_closure(bl, root=WORKSPACE)
    assert res["ok"] is True, res["errors"]
    # Wrong raw hash still fails hash verification.
    bad_refs = [dict(r) for r in refs]
    bad_refs[0]["sha256"] = "0" * 64
    bad = dict(bl, raw_refs=bad_refs)
    bad.pop("closure_digest")
    bad["closure_digest"] = canonical_digest(bad)
    bad_res = tuned.verify_bline_closure(bad, root=WORKSPACE)
    assert bad_res["ok"] is False
    assert any("SHA_MISMATCH" in e for e in bad_res["errors"])
    # Absolute / parent-traversing paths and caller-supplied role spoofing fail.
    abs_refs = json.loads(json.dumps(refs))
    abs_refs[0]["path"] = str((T02 / "T02-TASK-RECEIPT.json").resolve())
    abs_res = tuned.derive_bline_premises(abs_refs, root=WORKSPACE)
    assert abs_res["ok"] is False
    assert any("PATH_UNCONFINED" in e for e in abs_res["errors"])
    parent_refs = json.loads(json.dumps(refs))
    parent_refs[1]["path"] = (T02_REL / ".." / "OUTSIDE.json").as_posix()
    parent_res = tuned.derive_bline_premises(parent_refs, root=WORKSPACE)
    assert parent_res["ok"] is False
    assert any("PATH_UNCONFINED" in e for e in parent_res["errors"])
    role_refs = json.loads(json.dumps(refs))
    role_refs[0]["role"] = "brief"
    role_res = tuned.derive_bline_premises(role_refs, root=WORKSPACE)
    assert role_res["ok"] is False
    assert any("ROLE_MISMATCH" in e for e in role_res["errors"])
    # Raw evidence contradicting a premise fails even when closure booleans
    # claim True and the raw_refs hashes are internally consistent.
    copy_root = tmp_path / "fixture"
    for _role, rel in ROLE_FILES:
        src = T02 / rel
        dst = copy_root / T02_REL / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    dst_t02 = copy_root / T02_REL
    orca_env_p = dst_t02 / "seat2-orca/decision-envelope.json"
    orca_env = json.loads(orca_env_p.read_text(encoding="utf-8-sig"))
    orca_env["binding"]["subject_sha256"] = "9" * 64
    orca_env_p.write_text(json.dumps(orca_env, ensure_ascii=False), encoding="utf-8")
    mutated_refs = _raw_refs(dst_t02)
    mutated = _closure_from_refs(mutated_refs, root=copy_root,
                                 declared={f: True for f in tuned.BLINE_PREMISE_FIELDS})
    # Override supplemental ok to stay True so only the raw derivation catches it.
    mutated["supplemental_validation"]["ok"] = True
    mutated.pop("closure_digest")
    mutated["closure_digest"] = canonical_digest(mutated)
    mut_res = tuned.verify_bline_closure(mutated, root=copy_root)
    assert mut_res["ok"] is False
    assert mut_res["derived_premises"]["same_subject"] is False
    assert any("BLINE_PREMISE_NOT_MET:same_subject" in e for e in mut_res["errors"])


def test_capability_intersection_and_reasoning_tiers():
    model = _model()
    provider = _provider()
    harness = _harness()
    need = ["structured_output", "reasoning", "tool_calls", "text"]
    cap = tuned.capability_matrix(
        model, provider_caps=provider["capabilities"],
        harness_caps=harness["capabilities"], policy_caps=need,
        health_caps=need, task_need=need)
    assert cap["admitted"] is True
    assert cap["unverified_not_claimed"] == ["parallel", "code_mode"]
    denied = tuned.capability_matrix(
        model, provider_caps=need + ["edit"], harness_caps=harness["capabilities"],
        policy_caps=need + ["edit"], health_caps=need + ["edit"],
        task_need=["edit"])
    assert denied["admitted"] is False and denied["missing_by_layer"]["harness"] == ["edit"]
    parallel = tuned.capability_matrix(
        model, provider_caps=need, harness_caps=need, policy_caps=need,
        health_caps=need, task_need=["parallel"])
    assert parallel["admitted"] is False
    high = tuned.reasoning_decision(
        {"need": need, "requested_effort": "high"}, matrix=cap)
    assert high["chosen_effort"] == "medium" and high["permanent_high"] is False
    allowed_high = tuned.reasoning_decision(
        {"need": need, "requested_effort": "high", "policy_requires_high": True}, matrix=cap)
    assert allowed_high["chosen_effort"] == "high"
    max_clamped = tuned.reasoning_decision(
        {"need": need, "requested_effort": "max"}, matrix=cap)
    assert max_clamped["chosen_effort"] == "medium"
    paired = _paired()
    assert paired["score"]["route_chosen"] == "NOT_A_ROUTING_DECISION_DESCRIPTIVE_ONLY"
    assert paired["score"]["fallback_retained_until_parity"] is None
    assert paired["score"]["routing_authority"] == "NONE_ACTIVE_ROUTING_UNCHANGED"


def test_tuned_package_requires_sealed_receipt_bound_to_raw_review(tmp_path):
    pkg = _make_pkg(WORKSPACE)
    assert pkg["ok"] is True, pkg["errors"]
    assert pkg["official_route"] == tuned.OFFICIAL_ROUTE
    assert pkg["router_role"] == "FALLBACK_ONLY"
    assert pkg["active_routing_changed"] is False
    assert pkg["authority_changed"] is False
    assert pkg["owner_acceptance"] == "PENDING"
    assert pkg["independent_review"] is None
    assert pkg["independent_review_status"] == "PENDING_INDEPENDENT_REVIEW"
    common = dict(root=tmp_path, bline_root=WORKSPACE,
                  expected_subject_digest=pkg["subject_digest"])
    no_review = tuned.validate_tuned_package(pkg, **common)
    assert no_review["ok"] is False and "INDEPENDENT_REVIEW_REQUIRED" in no_review["errors"]
    # Plain caller dict is rejected (no sealing, no raw hash, no identity).
    plain = {"verdict": "PASS", "signed": False, "package_digest": pkg["package_digest"]}
    plain_res = tuned.validate_tuned_package(pkg, independent_review=plain, **common)
    assert plain_res["ok"] is False
    assert "INDEPENDENT_REVIEW_INVALID" in plain_res["errors"]
    # A receipt built from raw review artifacts + external review record passes.
    review_root = tmp_path / "reviewroot"
    rec_p = _make_review_fixture(review_root, pkg=pkg)
    receipt = tuned.build_independent_review_receipt(
        pkg, review_record_path=rec_p, root=review_root)
    ok = tuned.validate_tuned_package(
        pkg, independent_review=receipt, root=review_root,
        bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])
    assert ok["ok"] is True, ok["errors"]
    # Tampering with the receipt digest or reviewer identity fails.
    tampered = dict(receipt, reviewer={**receipt["reviewer"], "model": "other-model"})
    assert tuned.validate_tuned_package(
        pkg, independent_review=tampered, root=review_root,
        bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])["ok"] is False
    # Tampering with the raw review stdout after receipt issuance fails.
    raw_p = review_root / receipt["raw_stdout_ref"]
    raw_p.write_text(raw_p.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert tuned.validate_tuned_package(
        pkg, independent_review=receipt, root=review_root,
        bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])["ok"] is False
    # A REJECT external review record cannot produce a receipt.
    rej_root = tmp_path / "rejroot"
    rej_rec = _make_review_fixture(rej_root, pkg=pkg, decision="REJECT")
    with pytest.raises(R21Error) as exc:
        tuned.build_independent_review_receipt(pkg, review_record_path=rej_rec, root=rej_root)
    assert exc.value.code in ("EXTERNAL_REVIEW_RECORD_NOT_PASS", "EXTERNAL_REVIEW_RAW_NOT_PASS")
    # A generic PASS review (no package/subject binding) cannot issue a receipt.
    generic_root = tmp_path / "genericroot"
    generic_rec = _make_review_fixture(
        generic_root, pkg=pkg, subject_digest="", tuned_package_digest="")
    with pytest.raises(R21Error) as g_exc:
        tuned.build_independent_review_receipt(
            pkg, review_record_path=generic_rec, root=generic_root)
    assert g_exc.value.code in ("EXTERNAL_REVIEW_SUBJECT_BINDING_MISMATCH",
                                "EXTERNAL_REVIEW_RECORD_SUBJECT_MISMATCH")
    # A valid review receipt for a different package/subject is rejected.
    other_pkg = _make_pkg(WORKSPACE, subject_digest="b" * 64)
    other_root = tmp_path / "otherroot"
    other_rec = _make_review_fixture(other_root, pkg=other_pkg)
    other_receipt = tuned.build_independent_review_receipt(
        other_pkg, review_record_path=other_rec, root=other_root)
    replay = tuned.validate_tuned_package(
        pkg, independent_review=other_receipt, root=other_root,
        bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])
    assert replay["ok"] is False
    assert "INDEPENDENT_REVIEW_INVALID" in replay["errors"]
    # Package cannot embed a caller-provided independent review.
    embedded = dict(pkg, independent_review=receipt, independent_review_status="PROVIDED")
    embedded.pop("package_digest")
    embedded["package_digest"] = canonical_digest(embedded)
    emb_res = tuned.validate_tuned_package(
        embedded, independent_review=receipt, root=review_root,
        bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])
    assert emb_res["ok"] is False
    # Missing premise yields PREMISE_MISSING.
    missing = tuned.build_tuned_package(
        bline_closure={}, model_entry=_model(), provider=_provider(),
        harness=_harness(), policy_caps=["structured_output", "reasoning", "tool_calls", "text"],
        task_need=["structured_output", "reasoning", "tool_calls", "text"],
        health_caps=["structured_output", "reasoning", "tool_calls", "text"],
        paired_eval=_paired(),
        rollback={"reversible": True, "router_preserved": True,
                  "credential_migration": False},
        reasoning_policy={"default": "medium", "permanent_high": False},
        root=WORKSPACE, subject_digest="a" * 64)
    assert missing["ok"] is False and missing["status"] == "PREMISE_MISSING"
    forged = dict(pkg)
    forged["active_routing_changed"] = True
    forged.pop("package_digest")
    forged["package_digest"] = canonical_digest(forged)
    assert "ACTIVE_ROUTING_CHANGE_FORBIDDEN_WITHOUT_OWNER" in \
        tuned.validate_tuned_package(forged, independent_review=receipt,
                                     root=review_root, bline_root=WORKSPACE,
                                     expected_subject_digest=pkg["subject_digest"])["errors"]


def _reseal_pkg(pkg: dict) -> dict:
    out = json.loads(json.dumps(pkg))
    out.pop("package_digest", None)
    out["package_digest"] = canonical_digest(out)
    return out


def test_validate_tuned_package_recomputes_bline_capability_and_paired():
    pkg = _make_pkg(WORKSPACE)
    common = dict(require_independent_review=False, root=WORKSPACE,
                  bline_root=WORKSPACE, expected_subject_digest=pkg["subject_digest"])
    assert tuned.validate_tuned_package(pkg, **common)["ok"] is True
    # Omitting derived B-line premises or the closure is rejected.
    no_derived = _reseal_pkg(pkg)
    no_derived.pop("bline_derived_premises", None)
    assert "TUNED_PACKAGE_BLINE_DERIVED_PREMISES_REQUIRED" in \
        tuned.validate_tuned_package(no_derived, **common)["errors"]
    no_closure = _reseal_pkg(pkg)
    no_closure.pop("bline_closure", None)
    assert "TUNED_PACKAGE_BLINE_CLOSURE_REQUIRED" in \
        tuned.validate_tuned_package(no_closure, **common)["errors"]
    bad_derived = _reseal_pkg(pkg)
    bad_derived["bline_derived_premises"]["read_only_enforced"] = False
    assert "TUNED_PACKAGE_BLINE_DERIVED_PREMISES_MISMATCH" in \
        tuned.validate_tuned_package(bad_derived, **common)["errors"]
    # Self-declared capability admission that disagrees with its inputs fails.
    bad_cap = _reseal_pkg(pkg)
    bad_cap["capability_inputs"]["health_caps"] = []
    assert "CAPABILITY_ADMISSION_RECOMPUTE_MISMATCH" in \
        tuned.validate_tuned_package(bad_cap, **common)["errors"]
    # Self-declared paired-analysis count that disagrees with raw observations fails.
    bad_paired = _reseal_pkg(pkg)
    bad_paired["paired_eval"]["score"]["paired_analysis"]["n_pairs"] = 99
    assert "PAIRED_EVAL_RECOMPUTE_MISMATCH" in \
        tuned.validate_tuned_package(bad_paired, **common)["errors"]
    # A resealed package with fabricated observations (and recomputed score)
    # still fails because observations are bound to raw T02 stdout.
    fab = json.loads(json.dumps(pkg))
    fab["paired_eval"]["inputs"]["observations"]["direct"][0]["prompt_tokens"] += 12345
    re_paired = tuned.make_paired_eval(
        fab["paired_eval"]["inputs"]["tasks"],
        fab["paired_eval"]["inputs"]["observations"],
        seed=fab["paired_eval"]["inputs"]["seed"],
        repo_snapshot_digest=fab["paired_eval"]["inputs"]["repo_snapshot_digest"])
    fab["paired_eval"]["protocol"] = re_paired["protocol"]
    fab["paired_eval"]["score"] = re_paired["score"]
    fab = _reseal_pkg(fab)
    fab_res = tuned.validate_tuned_package(fab, **common)
    assert "PAIRED_EVAL_RAW_T02_BINDING_MISMATCH" in fab_res["errors"]
    # Expected subject digest must match the package's bound subject.
    wrong_subject = dict(common, expected_subject_digest="c" * 64)
    assert "TUNED_PACKAGE_SUBJECT_MISMATCH" in \
        tuned.validate_tuned_package(pkg, **wrong_subject)["errors"]
    # A candidate package cannot self-declare Owner acceptance.
    accepted = _reseal_pkg(pkg)
    accepted["owner_acceptance"] = "ACCEPTED"
    assert "OWNER_ACCEPTANCE_MUST_BE_PENDING_FOR_CANDIDATE" in \
        tuned.validate_tuned_package(accepted, **common)["errors"]


def _resign_receipt(receipt: dict, *, raw_p: Path, rec_p: Path) -> dict:
    out = dict(receipt)
    out["raw_stdout_sha256"] = sha256_file(raw_p)
    out["external_review_record_sha256"] = sha256_file(rec_p)
    out.pop("receipt_digest", None)
    out["receipt_digest"] = canonical_digest(out)
    return out


def test_verify_independent_review_receipt_recounts_raw_blocking_and_turns(tmp_path):
    pkg = _make_pkg(WORKSPACE)
    # Blocking finding in a PASS raw decision is rejected by the verifier.
    root = tmp_path / "blocking"
    rec_p = _make_review_fixture(root, pkg=pkg)
    valid = tuned.build_independent_review_receipt(pkg, review_record_path=rec_p, root=root)
    assert tuned.validate_tuned_package(
        pkg, independent_review=valid, root=root, bline_root=WORKSPACE,
        expected_subject_digest=pkg["subject_digest"])["ok"] is True
    ev = root / "AES/evidence/p2"
    raw_p = ev / "REVIEW-ROUND1.stdout.json"
    raw_doc = json.loads(raw_p.read_text(encoding="utf-8"))
    result = json.loads(raw_doc["result"])
    result["findings"] = [{"id": "B1", "severity": "blocking", "detail": "x"}]
    raw_doc["result"] = json.dumps(result)
    raw_p.write_text(json.dumps(raw_doc), encoding="utf-8")
    rec = json.loads(rec_p.read_text(encoding="utf-8"))
    rec["verdict"] = result
    rec["rounds"][0]["raw_stdout_sha256"] = sha256_file(raw_p)
    rec_p.write_text(json.dumps(rec), encoding="utf-8")
    bad = _resign_receipt(valid, raw_p=raw_p, rec_p=rec_p)
    ver = tuned.verify_independent_review_receipt(bad, pkg=pkg, root=root)
    assert ver["ok"] is False
    assert "INDEPENDENT_REVIEW_RAW_BLOCKING_FINDINGS" in ver["errors"]
    # num_turns=0 in the raw review artifact is rejected by the verifier too.
    root2 = tmp_path / "turns"
    rec_p2 = _make_review_fixture(root2, pkg=pkg)
    valid2 = tuned.build_independent_review_receipt(pkg, review_record_path=rec_p2, root=root2)
    raw_p2 = root2 / "AES/evidence/p2/REVIEW-ROUND1.stdout.json"
    raw_doc2 = json.loads(raw_p2.read_text(encoding="utf-8"))
    raw_doc2["num_turns"] = 0
    raw_p2.write_text(json.dumps(raw_doc2), encoding="utf-8")
    rec2 = json.loads(rec_p2.read_text(encoding="utf-8"))
    rec2["rounds"][0]["raw_stdout_sha256"] = sha256_file(raw_p2)
    rec_p2.write_text(json.dumps(rec2), encoding="utf-8")
    bad2 = _resign_receipt(valid2, raw_p=raw_p2, rec_p=rec_p2)
    ver2 = tuned.verify_independent_review_receipt(bad2, pkg=pkg, root=root2)
    assert ver2["ok"] is False
    assert "INDEPENDENT_REVIEW_TURNS_MISSING" in ver2["errors"]
