"""卡21 R1-A1: forged provider pin / capability inputs must be rejected."""
from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

import pytest

from aes.p2 import tuned
from aes.r21.common import canonical_digest, sha256_file

AES_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = AES_ROOT.parent
PKG_PATH = AES_ROOT / "evidence/p2/TUNED-PACKAGE.json"
REVIEW_PATH = AES_ROOT / "evidence/p2/TUNED-INDEPENDENT-REVIEW.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _reseal(pkg: dict) -> dict:
    out = copy.deepcopy(pkg)
    out.pop("package_digest", None)
    out["package_digest"] = canonical_digest(out)
    return out


def _forge_review(root: Path, pkg: dict) -> dict:
    ev = root / "AES/evidence/p2"
    ev.mkdir(parents=True, exist_ok=True)
    result = {
        "decision": "PASS", "summary": "forged review",
        "subject_digest": pkg["subject_digest"],
        "tuned_package_digest": pkg["package_digest"],
        "findings": [], "required_actions": [],
    }
    raw = {
        "modelUsage": {"deepseek-v4.1-flash": {"inputTokens": 1}},
        "num_turns": 1,
        "result": json.dumps(result),
    }
    raw_p = ev / "FORGED.stdout.json"
    raw_p.write_text(json.dumps(raw), encoding="utf-8")
    rec = {
        "schema_version": 1,
        "kind": "AES_P2_EXTERNAL_REVIEW_DELTA",
        "latest_verdict_round": 1,
        "subject_digest": pkg["subject_digest"],
        "verdict": result,
        "rounds": [{
            "round": 1,
            "raw_stdout_ref": "evidence/p2/FORGED.stdout.json",
            "raw_stdout_sha256": sha256_file(raw_p),
            "exit_code": 0,
        }],
        "signed": False,
    }
    rec_p = ev / "EXTERNAL-REVIEW-DELTA.json"
    rec_p.write_text(json.dumps(rec), encoding="utf-8")
    return tuned.build_independent_review_receipt(pkg, review_record_path=rec_p, root=root)


def test_existing_frozen_tuned_package_still_validates():
    pkg = _load(PKG_PATH)
    review = _load(REVIEW_PATH)
    res = tuned.validate_tuned_package(
        pkg, independent_review=review, root=WORKSPACE,
        bline_root=WORKSPACE,
        expected_subject_digest=pkg["subject_digest"],
    )
    assert res["ok"] is True, res["errors"]


def test_forged_provider_pin_and_capability_inputs_rejected(tmp_path):
    pkg = _load(PKG_PATH)
    forged = copy.deepcopy(pkg)
    forged["provider_pin"].update({
        "provider_id": "FORGED_PROVIDER",
        "endpoint": "https://evil.invalid",
        "model_id": "forged-model",
        "canonical_model_id": "forged/canonical",
        "observed_receipt_sha256": "f" * 64,
        "provider_observed": True,
        "source_ref": "forged/provider-source.json",
        "source_sha256": "e" * 64,
    })
    forged["capability_inputs"]["model_entry"]["id"] = "forged-model"
    forged["capability_inputs"]["model_entry"]["canonical_id"] = "forged/canonical"
    forged["capability_inputs"]["provider_caps"] = ["text", "forged-capability"]
    forged["capability_inputs"]["harness_caps"] = ["read"]
    forged = _reseal(forged)
    common = dict(
        root=WORKSPACE, bline_root=WORKSPACE,
        expected_subject_digest=forged["subject_digest"],
    )
    no_review = tuned.validate_tuned_package(
        forged, require_independent_review=False, **common)
    assert no_review["ok"] is False
    for code in (
        "PROVIDER_PIN_MISMATCH:provider_id",
        "PROVIDER_PIN_MISMATCH:endpoint",
        "PROVIDER_PIN_MISMATCH:model_id",
        "PROVIDER_PIN_OBSERVED_SHA_MISMATCH",
        "PROVIDER_PIN_MODEL_ENTRY_SHA_MISMATCH",
        "PROVIDER_PIN_SOURCE_REF_MISMATCH",
        "PROVIDER_PIN_SOURCE_SHA_FIELD_MISMATCH",
        "CAPABILITY_MODEL_ENTRY_NOT_EVIDENCE_BOUND",
        "CAPABILITY_PROVIDER_CAPS_NOT_EVIDENCE_BOUND",
        "CAPABILITY_HARNESS_CAPS_NOT_EVIDENCE_BOUND",
    ):
        assert code in no_review["errors"], (code, no_review["errors"])
    # Even with a self-consistent forged unsigned review receipt, the
    # mechanical evidence binding rejects it.
    review_root = tmp_path / "forged-review"
    forged_review = _forge_review(review_root, forged)
    with_review = tuned.validate_tuned_package(
        forged, independent_review=forged_review, root=review_root,
        bline_root=WORKSPACE, expected_subject_digest=forged["subject_digest"])
    assert with_review["ok"] is False
    assert "PROVIDER_PIN_OBSERVED_SHA_MISMATCH" in with_review["errors"]


def test_build_rejects_forged_provider_receipt_sha(tmp_path):
    from test_p2_tuned import _bline, _harness, _model, _provider
    from aes.p2 import tuned as tu

    bl = _bline(WORKSPACE)
    provider = _provider()
    provider["receipt_sha256"] = "f" * 64
    need = ["structured_output", "reasoning", "tool_calls", "text"]
    pkg = tu.build_tuned_package(
        bline_closure=bl, model_entry=_model(), provider=provider,
        harness=_harness(), policy_caps=need, task_need=need,
        health_caps=need, paired_eval=_paired_for_build(),
        rollback={"reversible": True, "router_preserved": True,
                  "credential_migration": False},
        reasoning_policy={"default": "medium", "permanent_high": False,
                          "tiers": ["low", "medium", "high", "max"]},
        root=WORKSPACE, subject_digest="a" * 64,
    )
    assert pkg["ok"] is False
    assert any("PROVIDER_PIN" in e for e in pkg["errors"])


def _paired_for_build():
    from test_p2_tuned import _bline
    from aes.p2 import tuned as tu
    bl = _bline(WORKSPACE)
    return tu.build_paired_eval_from_raw_refs(bl["raw_refs"], root=WORKSPACE)
