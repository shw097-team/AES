"""卡21 PATCH_BASE visibility/remote_owner/audience fail-closed matrix.

Entry point A: policy_engine.evaluate with/without an authoritative provider.
Entry point B: `aes policy explain` CLI receiving a caller-authored facts file.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("branch", "tag", "force", "merge", "release")
VISIBILITIES = ("PUBLIC", "PRIVATE", "UNKNOWN", "MISSING")


@pytest.fixture(scope="module")
def active_policy():
    doc, digest, pin = pr.load_pinned_policy(aes_root=AES_ROOT)
    assert doc["policy_version"] == "1.1.0"
    assert digest == pin["policy_digest"]
    for key in ("visibility", "remote_owner", "audience", "push_variant"):
        assert key in doc["facts_model"]["optional_fields"]
    return doc, digest


def _facts(variant: str, visibility: str) -> dict:
    f = pe.make_facts(
        action_kind="GIT_PUSH_BRANCH",
        target_scope="OWNER_BRANCH",
        change_class="CODE",
        push_variant=variant,
        evidence={
            "non_force": True,
            "not_main_branch": True,
            "secret_scan_clean": True,
            "gate_receipt": True,
        },
    )
    if visibility == "PUBLIC":
        f.update(visibility="PUBLIC", remote_owner="OTHER", audience="PUBLIC")
    elif visibility == "PRIVATE":
        f.update(visibility="PRIVATE", remote_owner="OWNER", audience="OWNER_ONLY")
    elif visibility == "UNKNOWN":
        f.update(visibility="UNKNOWN", remote_owner="UNKNOWN", audience="UNKNOWN")
    return f


def _authority(visibility: str) -> dict:
    if visibility == "MISSING":
        return {"verified": False, "fresh": False, "conflict": True,
                "source": "PIP_REMOTE_PROBE", "receipt_digest": "e" * 64,
                "visibility": "UNKNOWN", "remote_owner": "UNKNOWN",
                "audience": "UNKNOWN"}
    if visibility == "PUBLIC":
        return {"verified": True, "fresh": True, "conflict": False,
                "source": "PIP_REMOTE_PROBE", "receipt_digest": "a" * 64,
                "visibility": "PUBLIC", "remote_owner": "OTHER",
                "audience": "PUBLIC"}
    if visibility == "UNKNOWN":
        return {"verified": True, "fresh": True, "conflict": False,
                "source": "PIP_REMOTE_PROBE", "receipt_digest": "b" * 64,
                "visibility": "UNKNOWN", "remote_owner": "UNKNOWN",
                "audience": "UNKNOWN"}
    return {"verified": True, "fresh": True, "conflict": False,
            "source": "PIP_REMOTE_PROBE", "receipt_digest": "c" * 64,
            "visibility": "PRIVATE", "remote_owner": "OWNER",
            "audience": "OWNER_ONLY"}


def _ev(doc, digest, facts, provider=None):
    return pe.evaluate(
        doc, facts, policy_digest=digest,
        mission_id="M-C21-MATRIX", task_id="T-C21", lane_id="L-C21",
        step_id="push-matrix",
        remote_fact_provider=provider,
    )


def test_policy_engine_visibility_matrix_all_cells(active_policy):
    doc, digest = active_policy
    for variant in VARIANTS:
        for visibility in VISIBILITIES:
            facts = _facts(variant, visibility)
            auth = _authority(visibility)
            r = _ev(doc, digest, facts, lambda _f, a=auth: dict(a))
            if variant == "branch" and visibility == "PRIVATE":
                assert r["verdict"] == "AUTO", (variant, visibility, r)
            elif variant == "force":
                assert r["verdict"] == "FORBID", (variant, visibility, r)
                assert r["rule_id"] == "FB-10-FORCE-PUSH-OR-HISTORY-REWRITE"
            else:
                assert r["verdict"] != "AUTO", (variant, visibility, r)
                assert r["owner_facing"] is True


def test_policy_engine_self_filled_private_but_actual_public_escalates(active_policy):
    doc, digest = active_policy
    facts = _facts("branch", "PRIVATE")
    actual_public = _authority("PUBLIC")
    r = _ev(doc, digest, facts, lambda _f: actual_public)
    assert r["verdict"] == "ESCALATE"
    assert r["decision_class"] is None
    assert any("CALLER_DECLARED_CONFLICT_WITH_AUTHORITATIVE_FACTS" in o
               for o in r["obligations"])


def test_policy_engine_missing_stale_unknown_conflict_untrusted_never_auto(active_policy):
    doc, digest = active_policy
    facts = _facts("branch", "PRIVATE")
    cases = {
        "no_provider": None,
        "missing": lambda _f: {},
        "unverified": lambda _f: {**_authority("PRIVATE"), "verified": False},
        "stale": lambda _f: {**_authority("PRIVATE"), "fresh": False},
        "conflict": lambda _f: {**_authority("PRIVATE"), "conflict": True},
        "untrusted_source": lambda _f: {**_authority("PRIVATE"), "source": "CALLER"},
        "bad_digest": lambda _f: {**_authority("PRIVATE"), "receipt_digest": "not-a-digest"},
        "provider_error": lambda _f: (_ for _ in ()).throw(RuntimeError("boom")),
    }
    for name, provider in cases.items():
        r = _ev(doc, digest, dict(facts), provider)
        assert r["verdict"] == "ESCALATE", (name, r)
        assert r["owner_facing"] is True
        assert any("AUTHORITATIVE_REMOTE_FACTS" in o or "PROVIDER" in o
                   for o in r["obligations"]), (name, r["obligations"])


def test_cli_policy_explain_never_trusts_self_filled_remote_facts(
    active_policy, tmp_path
):
    doc, _digest = active_policy
    env = dict(os.environ)
    env["PYTHONPATH"] = str(AES_ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    script = AES_ROOT / "scripts" / "aes_cli.py"
    for variant in VARIANTS:
        for visibility in VISIBILITIES:
            facts = _facts(variant, visibility)
            fp = tmp_path / f"facts-{variant}-{visibility}.json"
            fp.write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")
            cp = subprocess.run(
                [sys.executable, "-B", str(script), "policy", "explain",
                 "--facts", str(fp), "--mission-id", "M-CLI-MATRIX"],
                cwd=str(AES_ROOT), env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=60,
            )
            payload = json.loads(cp.stdout)
            assert payload["allowed"] is False, (variant, visibility, payload)
            assert payload["verdict"] != "AUTO", (variant, visibility, payload)
            if variant == "branch" and visibility == "PRIVATE":
                receipt = payload["receipt"]
                assert any("AUTHORITATIVE_REMOTE_FACTS" in o
                           for o in receipt["obligations"])


def test_active_policy_has_closed_remote_semantics(active_policy):
    doc, _digest = active_policy
    cls = next(c for c in doc["decision_classes"]
               if c["class_id"] == "DC-PUSH-RESEARCH-BRANCH")
    assert cls["default_verdict"] == "AUTO"
    for obligation in ("AUTHORITATIVE_REMOTE_FACTS_REQUIRED",
                       "REMOTE_PRIVATE_OWNER_ONLY", "REMOTE_READBACK_AFTER_PUSH",
                       "NO_FORCE", "EVIDENCE_COMPLETE"):
        assert obligation in cls["obligations"]
    assert doc["facts_model"]["enums"]["visibility"] == ["PUBLIC", "PRIVATE", "UNKNOWN"]
    assert doc["facts_model"]["enums"]["remote_owner"] == ["OWNER", "OTHER", "UNKNOWN"]
    assert doc["facts_model"]["enums"]["audience"] == [
        "OWNER_ONLY", "THIRD_PARTY", "PUBLIC", "UNKNOWN"]
    assert "NOT trusted" in doc["facts_model"]["note"]
