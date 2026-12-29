"""WP-PEV3-08 tests: AMBP r23 generator, frozen denominator, Gate A pending/PASS."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
from pathlib import Path

from aes.r23 import ambp_r23, four_gates, trust_anchors
from aes.r23 import signing

REPO = Path(__file__).resolve().parents[1]


def _mini_root(tmp_path: Path) -> Path:
    """Copy minimal real refs so validate_package can resolve bootstrap refs."""
    root = tmp_path / "AES"
    root.mkdir()
    for rel in (
        "AMBP/governance", "bootstrap", "core/policies", "core/AES.lock.json",
        "core/OWNER_POLICY.lock.json", "src/aes/doctor.py",
        "src/aes/r23/ambp_r23.py", "tests",
    ):
        src = REPO / rel
        dst = root / rel
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    ck = tmp_path / "AES-CKRS" / "plugin-dist" / "ckrs" / "tests"
    ck.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        REPO.parent / "AES-CKRS/plugin-dist/ckrs/tests/test_r23_aikd_near_template.py",
        ck / "test_r23_aikd_near_template.py",
    )
    return root


def test_generated_package_structural_ok_and_pending_independent_verifier(tmp_path: Path):
    root = _mini_root(tmp_path)
    man = ambp_r23.write_package(root)
    assert man["kind"] == "AES_AMBP_R23_PACKAGE"
    assert man["claim_ceiling"] == "TEST_ENV_ONLY"
    assert man["host_authenticity_verified"] is False
    res = ambp_r23.validate_package(root)
    assert res["structural_ok"] is True, res["structural_errors"]
    assert res["gate_a_pass"] is False and res["ok"] is False
    assert res["status"] == "PENDING_INDEPENDENT_SPEC_VERIFIER"
    assert res["verifier_errors"] == ["REVIEW_INDEPENDENT_RECEIPT_MISSING"]
    # Deterministic regeneration yields identical manifest digest.
    man2 = ambp_r23.write_package(root)
    assert man2["manifest_digest"] == man["manifest_digest"]
    assert man2["payload_subject_digest"] == man["payload_subject_digest"]


def test_denominator_frozen_bootstrap_mandatory_and_four_transitions(tmp_path: Path):
    root = _mini_root(tmp_path)
    ambp_r23.write_package(root)
    pkg = ambp_r23.load_package(root)
    den = pkg["denominator"]
    assert den["constraints"]["full_quantity_required"] is True
    assert den["constraints"]["scope_reduction_allowed"] is False
    assert den["constraints"]["partial_acceptance_allowed"] is False
    assert den["sets"]["transition_points"]["count"] == 4
    assert den["sets"]["requirements"]["count"] == 14
    # Bootstrap chapter includes every closeout mandatory item.
    joined = " | ".join(i["item"] for i in pkg["bootstrap_mandatory"]["items"]).lower()
    for token in ("bootstrap-reviewers", "aesreviewerr1", "trust-store",
                  "guardian retirement", "schema 2", "single uac", "doctor",
                  "removal", "residual expiry", "four transition", "v3",
                  "star"):
        # star/version-as-quality is in transitions/manifest; verify at least mandatory has main ones
        if token == "star":
            continue
        assert token in joined, token
    tr = pkg["transitions"]
    assert set(p["transition_id"] for p in tr["transition_points"]) == {
        "OPA_ENFORCE", "CEDAR_RUNTIME", "AIKD_DECISION", "HERMES_POLICY_WRITE"}
    assert all(p["enabled"] is False and p["risk_if_enabled"] == "S"
               for p in tr["transition_points"])
    assert tr["external_wheels_policy"] == "shape_only_no_new_runtime_no_quality_from_stars"


def test_hand_edit_and_gate_a_negatives_rejected(tmp_path: Path):
    root = _mini_root(tmp_path)
    ambp_r23.write_package(root)
    pkg_dir = root / "AMBP/r23"
    # Hand-edit a package file -> manifest hash mismatch.
    p = pkg_dir / "bindings/requirements.json"
    orig = p.read_text(encoding="utf-8")
    p.write_text(orig.replace("WP-PEV3-01", "WP-TAMPER", 1), encoding="utf-8")
    res = ambp_r23.validate_package(root)
    assert res["structural_ok"] is False
    assert any("AMBP_R23_FILE_HASH_MISMATCH:bindings/requirements.json" in e
               for e in res["structural_errors"])
    p.write_text(orig, encoding="utf-8")
    # Direct Gate A mutations on compiled doc.
    pkg = ambp_r23.load_package(root)
    base = ambp_r23._to_gate_a_doc(pkg)
    base["verifier"]["fresh_read_only"] = True
    assert four_gates.gate_a_ambp(base, authors=["AES-main"], require_independent_verifier=False)["ok"] is True
    # Paraphrased projection / AI laundered / shared generic AUTO / AC missing steps.
    d1 = copy.deepcopy(base)
    d1["requirements"][0]["projection"]["text"] = "paraphrased"
    assert any("A_PRESERVED_PROJECTION_NOT_VERBATIM" in e
               for e in four_gates.gate_a_ambp(d1, authors=["AES-main"], require_independent_verifier=False)["errors"])
    d2 = copy.deepcopy(base)
    d2["requirements"][0]["projection"] = {"status": "DERIVED", "text": "ai"}
    d2["requirements"][0]["owner_explicit"] = True
    assert any("A_AI_DERIVED_UPGRADED_TO_OWNER_EXPLICIT" in e
               for e in four_gates.gate_a_ambp(d2, authors=["AES-main"], require_independent_verifier=False)["errors"])
    d3 = copy.deepcopy(base)
    d3["hard_gates"][1]["policy_class"] = d3["hard_gates"][0]["policy_class"]
    d3["hard_gates"][1]["default_verdict"] = "AUTO"
    e3 = four_gates.gate_a_ambp(d3, authors=["AES-main"], require_independent_verifier=False)["errors"]
    assert "A_HARD_GATE_GENERIC_AUTO_FORBIDDEN" in e3
    assert any("A_HARD_GATE_SHARED_POLICY_CLASS" in e for e in e3)
    d4 = copy.deepcopy(base)
    d4["acceptance"]["AC-P1-01"]["executable_steps"] = []
    assert any("A_AC_NOT_EXECUTABLE" in e
               for e in four_gates.gate_a_ambp(d4, authors=["AES-main"], require_independent_verifier=False)["errors"])
    # Denomination tamper: remove an AC from frozen set.
    d5 = copy.deepcopy(base)
    d5["denominator"]["acceptance"] = d5["denominator"]["acceptance"][:-1]
    assert "A_DENOMINATOR_AC_SET_MISMATCH" in four_gates.gate_a_ambp(
        d5, authors=["AES-main"], require_independent_verifier=False)["errors"]
    # Self-eval removed.
    d6 = copy.deepcopy(base)
    d6["verifier"]["principal"] = "AES-main"
    assert "A_SELF_EVALUATION_FORBIDDEN" in four_gates.gate_a_ambp(
        d6, authors=["AES-main"], require_independent_verifier=False)["errors"]


def test_independent_verifier_receipt_required_and_author_receipt_rejected(tmp_path: Path, monkeypatch):
    root = _mini_root(tmp_path)
    ambp_r23.write_package(root)
    res0 = ambp_r23.validate_package(root)
    std_sha = ambp_r23.load_package(root)["manifest"]["standard"]["sha256"]
    vpriv, vpub = signing.generate_keypair_pem()
    checks = [
        {"check_id": cid, "ok": True, "errors": []} for cid in (
            "INTENT_VERBATIM", "DENOMINATOR_FROZEN", "PLACEMENT_COMPLETE",
            "AC_EXECUTABLE", "POLICY_RULES_DEDICATED", "NEGATIVE_FIXTURES_KILLED",
            "BOOTSTRAP_MANDATORY_OK", "TRANSITIONS_SAFE")
    ]
    receipt_body = {
        "schema_version": 1, "kind": "AES_AMBP_R23_SPEC_VERIFIER_RECEIPT",
        "verdict": "ACCEPT",
        "label": "未簽章外審/異 harness 複核",
        "standard_sha256": std_sha,
        "subject": {"payload_subject_digest": res0["payload_subject_digest"],
                    "manifest_digest": res0["manifest_digest"],
                    "denominator_digest": res0["denominator_digest"]},
        "verifiers": [{"principal": "fresh-readonly-verifier-1",
                       "role": "INDEPENDENT_SPEC_VERIFIER", "read_only": True,
                       "fresh_for_subject": True, "key_id": "local-vk1", "nonce": "n1"}],
        "authors": ["AES-main"], "self_evaluation_forbidden": True,
        "checks": checks,
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    receipt = signing.sign_object(receipt_body, private_key_pem=vpriv,
                                  key_id="local-vk1")
    receipt["receipt_digest"] = ambp_r23.cdigest(receipt)
    rp = root / "AMBP/r23/review/independent-spec-verifier.json"
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(receipt), encoding="utf-8")
    anchors = tmp_path / "anchors"; anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    # R9-01: no caller-supplied verifier key; key must be pinned in the
    # external trust-anchors store. Missing anchor fails closed.
    assert ambp_r23.validate_package(root)["gate_a_pass"] is False
    try:
        ambp_r23.validate_package(root, verifier_public_key_pem=vpub)
        raise AssertionError("caller-supplied verifier key argument must not exist")
    except TypeError:
        pass
    pub_p = trust_anchors.write_pinned_text("ambp-r23-verifier.pub", vpub)
    trust_anchors.write_pinned_json("ambp-r23-verifier-identity.json", {
        "schema_version": 1, "kind": "AES_PEV3_AMBP_VERIFIER_IDENTITY",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "principal": "fresh-readonly-verifier-1", "key_id": "local-vk1",
        "role": "INDEPENDENT_SPEC_VERIFIER"})
    pin_p = pub_p.with_name(pub_p.name + ".pin")
    ok = ambp_r23.validate_package(root)
    assert ok["gate_a_pass"] is True, ok["errors"]
    pin_p.write_text("0" * 64, encoding="ascii")
    assert ambp_r23.validate_package(root)["gate_a_pass"] is False
    pin_p.unlink()
    assert ambp_r23.validate_package(root)["gate_a_pass"] is False
    trust_anchors.write_pinned_text("ambp-r23-verifier.pub", vpub)
    # Author-signed receipt must be rejected.
    bad_body = copy.deepcopy(receipt_body)
    bad_body["verifiers"][0]["principal"] = "AES-main"
    bad = signing.sign_object(bad_body, private_key_pem=vpriv, key_id="local-vk1")
    bad["receipt_digest"] = ambp_r23.cdigest(bad)
    rp.write_text(json.dumps(bad), encoding="utf-8")
    out = ambp_r23.validate_package(root)
    assert out["gate_a_pass"] is False
    assert "SPEC_VERIFIER_IS_AUTHOR" in out["verifier_errors"]
