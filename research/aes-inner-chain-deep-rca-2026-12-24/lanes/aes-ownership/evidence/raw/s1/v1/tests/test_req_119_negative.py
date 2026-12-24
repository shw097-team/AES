"""REQ-AES-119 / AC-AES-203 negative: reject invalid JIT routing and prefabs."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AES_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import jit_v1, prefab_v1  # noqa: E402


NOW = "2026-12-23T00:00:00Z"
ENV = {
    "runtime": "codex-native",
    "model": "deepseek-v4.1-flash",
    "host": "local-test-env",
}


def _hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _valid_prefab(consumer: str = "fde_assure") -> dict:
    prefab = {
        "kind": prefab_v1.PREFAB_KIND,
        "schema_version": 1,
        "prefab_id": "prefab-v1-verified-repair-lane",
        "version": "1.0.0",
        "maker": "aes_evolution",
        "environment": dict(ENV),
        "created_at": NOW,
        "expires_at": "2027-12-31T00:00:00Z",
        "workload": {
            "kind": "TEXT_REWRITE_V1", "pattern": "foo|bar", "replacement": "X",
            "required_pattern": "[a-z ]+", "max_length": 40,
        },
        "positive_replay": [
            {"case_id": "pos-1", "input_text": "foo bar", "expected_output": "X X"},
            {"case_id": "pos-2", "input_text": "alpha bar", "expected_output": "alpha X"},
        ],
        "negative_replay": [
            {"case_id": "neg-1", "input_text": "FOO", "expected": "REJECT"},
            {"case_id": "neg-2", "input_text": "a" * 50, "expected": "REJECT"},
        ],
        "bounds": {"bounded": True, "max_rounds": 2, "unbounded_self_rewrite": False},
        "rollback": {"strategy": "RESTORE_LAST_KNOWN_GOOD", "ref": "prefab://lkg"},
        "fallback": {"mode": "NATIVE_DIRECT", "ref": "native-codex"},
    }
    prefab["consumer_receipt"] = prefab_v1.make_consumption_receipt(
        prefab, consumer=consumer, effect="consumed by real downstream consumer",
        task_id="T-V1-PREFAB-REUSE", input_text="bar foo", consumed_at=NOW,
    )
    return prefab


_VALID_PROJECTION = {
    "source": "AES/src/aes/jit_v1.py",
    "version": "1.0.0",
    "acl": {"scope": "workspace-write", "allowed": True},
    "requirements": ["REQ-AES-119"],
    "acceptance": ["AC-AES-202"],
    "budget": {"max_tokens": 4000, "max_wall_seconds": 60},
}


def _default_extra(duty: str, prefab: dict | None) -> dict:
    if duty == "Context":
        return {"context_projection": copy.deepcopy(_VALID_PROJECTION)}
    if duty == "Skill":
        return {
            "skill_id": "aes.skill.verified-change",
            "progressive_disclosure": {"stages": ["metadata", "instructions", "reference"]},
        }
    if duty in ("Harness", "Trajectory"):
        return {
            "native_scheduler_preserved": True,
            "scheduler_owner": jit_v1.NATIVE_SCHEDULER_OWNER,
        }
    if duty == "ToolRealization":
        return {
            "tool_realization": {
                "tool_id": "pytest",
                "version": "9.1.1",
                "selection": "Selected",
                "state": "CONSUMED",
                "consumer": "fde_assure",
            }
        }
    if duty == "Verification":
        return {
            "verification": {
                "oracle_digest": _hex("oracle-T1"),
                "result": "PASS",
                "fresh": True,
            }
        }
    if duty == "Evolution":
        return {
            "prefab": copy.deepcopy(prefab),
            "prefab_version": prefab["version"] if prefab else None,
            "evolution_bounds": {"bounded": True, "max_rounds": 2},
            "environment": dict(ENV),
        }
    raise AssertionError(duty)


def _valid_task(
    base_dir: Path,
    features: list[str],
    *,
    task_id: str = "T1",
    prefab: dict | None = None,
    consumer: str = "fde_assure",
) -> list[dict]:
    derived = jit_v1.derive_trigger_basis(features)
    decisions = []
    for duty in jit_v1.DUTIES:
        if duty in derived:
            decisions.append(
                jit_v1.make_invoked_decision(
                    duty,
                    task_id,
                    task_features=features,
                    producer=f"aes_{duty.lower()}",
                    consumer=consumer,
                    artifact_bytes=f"{duty} artifact for {task_id}\n",
                    effect=f"{duty} output consumed",
                    base_dir=base_dir,
                    extra=_default_extra(duty, prefab),
                )
            )
        else:
            decisions.append(
                jit_v1.make_noninvoked_decision(
                    duty,
                    task_id,
                    task_features=features,
                    status="NOT_TRIGGERED",
                    reason="not triggered by task features",
                )
            )
    return decisions


def _eval(decisions, features, base_dir, *, now=NOW, task_id="T1") -> dict:
    return jit_v1.evaluate_routing(
        decisions,
        task_id=task_id,
        task_features=features,
        base_dir=base_dir,
        now=now,
        expected_environment=ENV,
        require_all=True,
    )


def _by_duty(decisions: list[dict]) -> dict[str, dict]:
    return {d["duty"]: d for d in decisions}


def test_req_119_negative(tmp_path):
    prefab = _valid_prefab()
    assert prefab_v1.qualify_prefab(
        prefab, now=NOW, expected_environment=ENV, consumer_receipt=prefab["consumer_receipt"]
    )["ok"] is True

    # 1. Missing duty -> exact set is violated.
    d = tmp_path / "missing_duty"
    features = ["context_projection"]
    decisions = _valid_task(d, features)
    trimmed = [dec for dec in decisions if dec["duty"] != "Context"]
    r = _eval(trimmed, features, d)
    assert r["ok"] is False and r["status"] == "FAIL_CLOSED"
    assert "MISSING_DUTY:Context" in r["errors"]

    # Duplicate duty / unknown duty are also rejected.
    r_dup = _eval(decisions + [copy.deepcopy(decisions[0])], features, d)
    assert "DUPLICATE_DUTY:Context" in r_dup["errors"]
    unknown = [dict(dec) for dec in decisions]
    unknown.append({"duty": "Scheduler", "status": "NOT_TRIGGERED"})
    r_unknown = _eval(unknown, features, d)
    assert any(err.startswith("UNKNOWN_DUTY:Scheduler") for err in r_unknown["errors"])

    # 2. Always-on tool/duty -> rejected even if otherwise triggered.
    d = tmp_path / "always_on"
    features = ["context_projection"]
    decisions = _valid_task(d, features)
    always_on = copy.deepcopy(decisions)
    _by_duty(always_on)["Context"]["always_on"] = True
    r = _eval(always_on, features, d)
    assert r["ok"] is False
    assert "ALWAYS_ON_NOT_ALLOWED:Context" in r["errors"]

    d = tmp_path / "always_on_resident"
    decisions = _valid_task(d, [])
    resident = copy.deepcopy(decisions)
    _by_duty(resident)["Skill"]["activation"] = "ALWAYS_ON"
    r = _eval(resident, [], d)
    assert "ALWAYS_ON_NOT_ALLOWED:Skill" in r["errors"]

    # 3. Injected unrelated trigger -> trigger_basis must equal derived features.
    d = tmp_path / "injected_trigger"
    decisions = _valid_task(d, [])
    injected = copy.deepcopy(decisions)
    skill = _by_duty(injected)["Skill"]
    skill["trigger_basis"] = ["skill_needed"]
    skill["reason"] = "forged unrelated trigger"
    # re-seal the mutated decision so only the trigger error remains relevant
    for idx, dec in enumerate(injected):
        if dec["duty"] == "Skill":
            injected[idx] = jit_v1.seal_decision(skill)
    r = _eval(injected, [], d)
    assert r["ok"] is False
    assert "TRIGGER_BASIS_MISMATCH:Skill" in r["errors"]
    assert "INJECTED_UNRELATED_TRIGGER:Skill" in r["errors"]

    # 4. Missing consumer / consumption_ref / digest.
    d = tmp_path / "missing_refs"
    features = ["context_projection"]
    decisions = _valid_task(d, features)
    missing_consumer = copy.deepcopy(decisions)
    _by_duty(missing_consumer)["Context"]["consumer"] = ""
    r = _eval(missing_consumer, features, d)
    assert "ORPHAN_OUTPUT:Context:missing_consumer" in r["errors"]

    missing_cons_ref = copy.deepcopy(decisions)
    _by_duty(missing_cons_ref)["Context"]["consumption_ref"] = ""
    r = _eval(missing_cons_ref, features, d)
    assert "ORPHAN_OUTPUT:Context:missing_consumption_ref" in r["errors"]

    missing_digest = copy.deepcopy(decisions)
    del _by_duty(missing_digest)["Context"]["digest"]
    r = _eval(missing_digest, features, d)
    assert "DECISION_FIELD_MISSING:Context:digest" in r["errors"]
    assert "DIGEST_MISSING:Context" in r["errors"]

    bad_digest = copy.deepcopy(decisions)
    _by_duty(bad_digest)["Context"]["digest"] = "not-a-sha256"
    r = _eval(bad_digest, features, d)
    assert "DIGEST_INVALID:Context" in r["errors"]

    # 5. Fake consumed receipts: digest mismatch, malformed receipt, tampered
    # artifact, self-consumption.
    d = tmp_path / "fake_consumed"
    decisions = _valid_task(d, ["context_projection"])
    ctx = _by_duty(decisions)["Context"]
    cons_path = d / ctx["consumption_ref"]
    cons_payload = json.loads(cons_path.read_text(encoding="utf-8"))
    cons_payload["input_digest"] = "0" * 64
    cons_path.write_text(json.dumps(cons_payload), encoding="utf-8")
    r = _eval(decisions, ["context_projection"], d)
    assert "CONSUMPTION_MISMATCH:Context:input_digest" in r["errors"]

    d = tmp_path / "fake_receipt"
    decisions = _valid_task(d, ["context_projection"])
    ctx = _by_duty(decisions)["Context"]
    (d / ctx["consumption_ref"]).write_text(
        json.dumps({"consumed": True}), encoding="utf-8"
    )
    r = _eval(decisions, ["context_projection"], d)
    assert "CONSUMPTION_MISMATCH:Context:kind" in r["errors"]

    d = tmp_path / "tampered_artifact"
    decisions = _valid_task(d, ["context_projection"])
    raw_path = d / _by_duty(decisions)["Context"]["raw_ref"]
    raw_payload = json.loads(raw_path.read_text(encoding="utf-8"))
    artifact_path = d / raw_payload["output_artifact_ref"]
    artifact_path.write_bytes(b"tampered artifact bytes")
    r = _eval(decisions, ["context_projection"], d)
    assert "ARTIFACT_DIGEST_MISMATCH:Context" in r["errors"]

    d = tmp_path / "self_consumption"
    decisions = _valid_task(d, ["context_projection"], consumer="aes_context")
    r = _eval(decisions, ["context_projection"], d)
    assert "SELF_CONSUMPTION:Context" in r["errors"]

    # 6. Scheduler replacement by Harness/Trajectory/JIT is forbidden.
    d = tmp_path / "scheduler_replace"
    features = ["harness_needed"]
    decisions = _valid_task(d, features)
    replaced = copy.deepcopy(decisions)
    _by_duty(replaced)["Harness"]["replaces_native_scheduler"] = True
    r = _eval(replaced, features, d)
    assert "SCHEDULER_REPLACEMENT_FORBIDDEN:Harness" in r["errors"]

    d = tmp_path / "scheduler_owner"
    features = ["trajectory_needed"]
    decisions = _valid_task(d, features)
    wrong_owner = copy.deepcopy(decisions)
    _by_duty(wrong_owner)["Trajectory"]["scheduler_owner"] = "JIT_SCHEDULER"
    r = _eval(wrong_owner, features, d)
    assert "NATIVE_SCHEDULER_REQUIRED:Trajectory" in r["errors"]

    d = tmp_path / "scheduler_missing_binding"
    features = ["harness_needed"]
    decisions = _valid_task(d, features)
    unbound = copy.deepcopy(decisions)
    del _by_duty(unbound)["Harness"]["native_scheduler_preserved"]
    r = _eval(unbound, features, d)
    assert "NATIVE_SCHEDULER_REQUIRED:Harness" in r["errors"]

    # 7. Prefab lifecycle negatives.
    one_success = copy.deepcopy(prefab)
    one_success["positive_replay"] = one_success["positive_replay"][:1]
    q = prefab_v1.qualify_prefab(
        one_success, now=NOW, expected_environment=ENV,
        consumer_receipt=one_success["consumer_receipt"],
    )
    assert q["ok"] is False and "ONE_SUCCESS_GENERALIZATION" in q["errors"]

    no_negative = copy.deepcopy(prefab)
    no_negative["negative_replay"] = []
    q = prefab_v1.qualify_prefab(
        no_negative, now=NOW, expected_environment=ENV,
        consumer_receipt=no_negative["consumer_receipt"],
    )
    assert q["ok"] is False and "NEGATIVE_REPLAY_MISSING" in q["errors"]

    expired = prefab_v1.qualify_prefab(
        prefab, now="2028-01-01T00:00:00Z", expected_environment=ENV,
        consumer_receipt=prefab["consumer_receipt"],
    )
    assert expired["ok"] is False
    assert expired["lifecycle_state"] == "EXPIRED"
    assert "PREFAB_EXPIRED" in expired["errors"]

    no_consumer = copy.deepcopy(prefab)
    no_consumer.pop("consumer_receipt")
    q = prefab_v1.qualify_prefab(no_consumer, now=NOW, expected_environment=ENV)
    assert q["ok"] is False and "PREFAB_CONSUMER_MISSING" in q["errors"]

    unbounded = copy.deepcopy(prefab)
    unbounded["bounds"] = {"bounded": False, "max_rounds": 9}
    q = prefab_v1.qualify_prefab(
        unbounded, now=NOW, expected_environment=ENV,
        consumer_receipt=unbounded["consumer_receipt"],
    )
    assert q["ok"] is False and "EVOLUTION_UNBOUNDED" in q["errors"]

    q = prefab_v1.qualify_prefab(
        prefab, now=NOW, expected_environment={**ENV, "host": "other-host"},
        consumer_receipt=prefab["consumer_receipt"],
    )
    assert q["ok"] is False and "PREFAB_ENVIRONMENT_MISMATCH:host" in q["errors"]

    self_consumed = copy.deepcopy(prefab)
    self_consumed["consumer_receipt"] = prefab_v1.make_consumption_receipt(
        self_consumed, consumer="aes_evolution", effect="self consumed",
        task_id="T-SELF", input_text="bar foo", consumed_at=NOW
    )
    q = prefab_v1.qualify_prefab(
        self_consumed, now=NOW, expected_environment=ENV,
        consumer_receipt=self_consumed["consumer_receipt"],
    )
    assert q["ok"] is False and "PREFAB_SELF_CONSUMPTION" in q["errors"]

    fabricated = copy.deepcopy(prefab)
    fabricated["positive_replay"] = [
        {"case_id": "fake-1", "input_digest": "a"*64, "output_digest": "b"*64, "passed": True},
        {"case_id": "fake-2", "input_digest": "c"*64, "output_digest": "d"*64, "passed": True},
    ]
    q = prefab_v1.qualify_prefab(
        fabricated, now=NOW, expected_environment=ENV,
        consumer_receipt=fabricated["consumer_receipt"],
    )
    assert q["ok"] is False and any("POSITIVE_REPLAY_INVALID" in e for e in q["errors"])

    bad_consumer = copy.deepcopy(prefab)
    bad_consumer["consumer_receipt"]["invocation"]["output_text"] = "forged output"
    q = prefab_v1.qualify_prefab(
        bad_consumer, now=NOW, expected_environment=ENV,
        consumer_receipt=bad_consumer["consumer_receipt"],
    )
    assert q["ok"] is False and "PREFAB_CONSUMER_OUTPUT_MISMATCH" in q["errors"]

    forged = copy.deepcopy(prefab)
    forged["consumer_receipt"] = {
        "kind": prefab_v1.CONSUMPTION_KIND, "schema_version": 1,
        "prefab_id": prefab["prefab_id"], "version": prefab["version"],
        "prefab_digest": prefab_v1.prefab_digest(prefab),
        "consumer": "unrelated_consumer", "task_id": "T-FAKE",
        "effect": "claimed", "invocation": {
            "executed": False, "consumer": "unrelated_consumer", "task_id": "T-FAKE",
            "input_text": "bar foo", "output_text": "X X",
        },
    }
    q = prefab_v1.qualify_prefab(
        forged, now=NOW, expected_environment=ENV,
        consumer_receipt=forged["consumer_receipt"],
    )
    assert q["ok"] is False
    assert any("PREFAB_UNKNOWN_CONSUMER" in e for e in q["errors"])
    assert any("PREFAB_CONSUMER_NOT_EXECUTED" in e for e in q["errors"])
    assert any("PREFAB_CONSUMER_DIGEST_INVALID" in e for e in q["errors"])

    # 8. Evolution via JIT routing rejects one-success prefab, expired prefab,
    # and unbounded evolution.
    d = tmp_path / "jit_one_success"
    features = ["prefab_reuse"]
    decisions = _valid_task(d, features, prefab=one_success)
    r = _eval(decisions, features, d)
    assert r["ok"] is False
    assert any("EVOLUTION_PREFAB:ONE_SUCCESS_GENERALIZATION" in e for e in r["errors"])

    d = tmp_path / "jit_expired"
    decisions = _valid_task(d, features, prefab=prefab)
    r = _eval(decisions, features, d, now="2028-01-01T00:00:00Z")
    assert r["ok"] is False
    assert any("EVOLUTION_PREFAB:PREFAB_EXPIRED" in e for e in r["errors"])

    d = tmp_path / "jit_unbounded"
    decisions = _valid_task(d, features, prefab=prefab)
    unbounded_evo = copy.deepcopy(decisions)
    _by_duty(unbounded_evo)["Evolution"]["evolution_bounds"] = {
        "bounded": False,
        "max_rounds": 9,
    }
    r = _eval(unbounded_evo, features, d)
    assert r["ok"] is False
    assert "EVOLUTION_UNBOUNDED" in r["errors"]

    # 9. Skill progressive disclosure skip/eager is rejected.
    d = tmp_path / "skill_skip"
    features = ["skill_needed"]
    decisions = _valid_task(d, features)
    skip = copy.deepcopy(decisions)
    _by_duty(skip)["Skill"]["progressive_disclosure"] = {"stages": ["metadata", "reference"]}
    r = _eval(skip, features, d)
    assert "SKILL_DISCLOSURE_SKIP:reference" in r["errors"]

    eager = copy.deepcopy(decisions)
    _by_duty(eager)["Skill"]["progressive_disclosure"] = {
        "stages": ["metadata", "instructions", "reference"],
        "eager": True,
    }
    r = _eval(eager, features, d)
    assert "SKILL_EAGER_LOAD" in r["errors"]

    # 10. Context projection missing ACL/acceptance is rejected.
    d = tmp_path / "context_incomplete"
    features = ["context_projection"]
    decisions = _valid_task(d, features)
    incomplete = copy.deepcopy(decisions)
    del _by_duty(incomplete)["Context"]["context_projection"]["acceptance"]
    r = _eval(incomplete, features, d)
    assert "CONTEXT_PROJECTION_FIELD_MISSING:acceptance" in r["errors"]

    acl_denied = copy.deepcopy(decisions)
    _by_duty(acl_denied)["Context"]["context_projection"]["acl"] = {
        "scope": "workspace-write",
        "allowed": False,
    }
    r = _eval(acl_denied, features, d)
    assert "CONTEXT_PROJECTION_ACL_DENIED" in r["errors"]

    # 11. Status semantics: triggered+authorized cannot be skipped or blocked;
    # NOT_TRIGGERED requires reason; policy skip needs policy_ref.
    d = tmp_path / "status_semantics"
    features = ["verification_required"]
    decisions = _valid_task(d, features)
    violation = copy.deepcopy(decisions)
    _by_duty(violation)["Verification"]["status"] = "BLOCKED"
    _by_duty(violation)["Verification"]["authorized"] = True
    _by_duty(violation)["Verification"]["reason"] = "unjustified block"
    r = _eval(violation, features, d)
    assert any(e.startswith("ROUTING_VIOLATION:Verification") for e in r["errors"])

    no_reason = copy.deepcopy(decisions)
    _by_duty(no_reason)["Harness"]["reason"] = ""
    r = _eval(no_reason, features, d)
    assert "REASON_REQUIRED:Harness:NOT_TRIGGERED" in r["errors"]
