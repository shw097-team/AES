"""WP-JH-01 Dynamic Harness: RuntimePolicyEnvelopeV1, host pre-tool gate, PolicyBundleV1."""
import pytest

from aes.r21 import governance as gov
from aes.r21 import runtime_loops as rl
from aes.r21.common import R21Error, seal, verify_seal, write_json


def _bundle(pack_digest="a" * 64):
    return rl.compile_policy_bundle({
        "activation_model": "per_step",
        "receipt_families": list(gov.RECEIPT_FAMILIES),
        "rules": [
            {"rule_id": "R-READ", "class_id": "C-READ", "default": "ALLOW"},
            {"rule_id": "R-WRITE", "class_id": "C-WRITE", "default": "ALLOW"},
            {"rule_id": "R-NET", "class_id": "C-NET", "default": "DENY_OUTSIDE_ALLOWLIST"},
        ],
    }, admitted_policy_pack_digest=pack_digest)


def _policy(pack_digest="a" * 64, **over):
    base = {
        "policy_pack_digest": pack_digest,
        "allowed_tools": ["read_file", "write_file", "net_fetch"],
        "allowed_skills": ["skill-read", "skill-write"],
        "skill_schemas": {"skill-read": {"v": 1}, "skill-write": {"v": 1}},
    }
    base.update(over)
    return base


def _trc():
    return {
        "tools": {
            "read_file": {"mode": "read", "schema": {
                "properties": {"p": {"type": "string"}}, "required": ["p"]}},
            "write_file": {"mode": "write", "schema": {
                "properties": {"p": {"type": "string"}}, "required": ["p"]}},
            "net_fetch": {"mode": "read", "schema": {
                "properties": {"q": {"type": "string"}}, "required": []}},
        }
    }


def _allow_host_hook(payload):
    # Explicit test double: invocation is observable and the gate still
    # requires this callback before it may emit HOST_ENFORCED.
    return {"decision": "ALLOW", "envelope_digest": payload["envelope_digest"]}


def _allow_lease_validator(payload):
    return {"valid": True, "grant_id": payload["grant_id"]}


_AUTO = object()


def _harness(*, hook="ENFORCED", bundle=None, policy=None, plan=None, risk="low",
             action_scope=None, delegation=None, egress=None, budget=None, now=None,
             host_hook=_AUTO, lease_validator=_AUTO):
    if host_hook is _AUTO:
        host_hook = _allow_host_hook if hook == "ENFORCED" else None
    if lease_validator is _AUTO:
        lease_validator = _allow_lease_validator if hook == "ENFORCED" else None
    return rl.DynamicHarness(
        bundle if bundle is not None else _bundle(),
        policy=policy or _policy(),
        plan=plan or {"required_tools": ["read_file", "write_file", "net_fetch"]},
        risk=risk,
        trc=_trc(),
        ticket_id="TKT-1",
        grant_id="GRT-1",
        step="step-1",
        action_scope=action_scope or {
            "read_roots": ["work", "out"], "write_roots": ["out"],
            "allowed_operations": ["read", "write"],
        },
        delegation=delegation or {"max_depth": 2, "expiry": "2030-01-01T00:00:00Z"},
        egress=egress or {"default": "DENY", "allow": ["api.example.com"],
                          "sandbox_only": True},
        budget=budget or {"max_calls": 5, "max_tokens": 1000, "tool_timeout_ms": 500,
                          "expires_at": "2030-01-01T00:00:00Z"},
        host_hook_mode=hook,
        now=now,
        host_hook=host_hook,
        lease_validator=lease_validator,
    )


def _read_action(**over):
    base = {"ticket_id": "TKT-1", "grant_id": "GRT-1", "tool": "read_file",
            "operation": "read", "path": "work/a.txt", "arguments": {"p": "x"}}
    base.update(over)
    return base


def _write_action(**over):
    base = {"ticket_id": "TKT-1", "grant_id": "GRT-1", "tool": "write_file",
            "operation": "write", "path": "out/b.txt", "arguments": {"p": "x"}}
    base.update(over)
    return base


def _net_action(destination="https://api.example.com/data", **over):
    base = {"ticket_id": "TKT-1", "grant_id": "GRT-1", "tool": "net_fetch",
            "operation": "read", "destination": destination, "arguments": {}}
    base.update(over)
    return base


def test_wp_wp_jh_01(tmp_path):
    h = _harness()
    env = h.envelope
    assert env["kind"] == "RuntimePolicyEnvelopeV1"
    surface = env["effective_surface"]
    assert surface["tools"] == ["net_fetch", "read_file", "write_file"]
    assert surface["skills"] == ["skill-read", "skill-write"]
    assert surface["read_roots"] == ["out", "work"]
    assert surface["write_roots"] == ["out"]
    assert env["egress_policy"]["default"] == "DENY"
    assert env["egress_policy"]["sandbox_only"] is True
    assert env["policy_bundle_digest"] and env["schema_closure_digest"]
    assert env["effective_surface_digest"] == rl.canonical_digest(surface)
    assert env["receipt_families"] == sorted(gov.RECEIPT_FAMILIES)
    assert env["budget"]["max_calls"] == 5
    rl.verify_envelope(env)

    # deterministic effective surface digest for same inputs
    h2 = _harness()
    assert h2.envelope["digest"] == env["digest"]
    assert h2.envelope["effective_surface_digest"] == env["effective_surface_digest"]
    h3 = _harness(risk="high")
    assert h3.envelope["effective_surface_digest"] == env["effective_surface_digest"]
    assert h3.envelope["digest"] != env["digest"]

    # allowed in-envelope action executes once after ALLOW
    calls = []

    def executor(action):
        calls.append(action["tool"])
        return {"side_effects": 1}

    ok = h.execute(_read_action(), executor)
    assert ok["decision"]["decision"] == "ALLOW"
    assert ok["decision"]["reason_code"] == "ACTION_IN_ENVELOPE"
    assert ok["executor_called"] is True and ok["side_effects"] == 1
    assert ok["decision"]["host_enforcement"] == "HOST_ENFORCED"
    assert ok["decision"]["enforced_closure"] is True
    assert calls == ["read_file"]

    # out-of-envelope tool/arg/path/egress attempts have 0 side effects + decision receipt
    side_effects = []
    bad_actions = [
        ("unknown tool", _read_action(tool="shell_exec"), "OUT_OF_ENVELOPE_TOOL"),
        ("extra top-level field", _read_action(extra_field="x"), "UNKNOWN_ACTION_FIELD"),
        ("schema missing field", _read_action(arguments={}), "SCHEMA_MISSING_FIELD"),
        ("schema unknown field", _read_action(arguments={"p": "x", "evil": 1}),
         "SCHEMA_UNKNOWN_FIELD"),
        ("write outside root", _write_action(path="work/b.txt"), "OUT_OF_ENVELOPE_PATH"),
        ("path traversal", _read_action(path="../escape.txt"), "OUT_OF_ENVELOPE_PATH"),
        ("read via write tool", _write_action(operation="read"), "READ_WRITE_SEPARATION_VIOLATION"),
        ("egress not allowlisted", _net_action("https://evil.example.net/x"),
         "EGRESS_NOT_IN_ALLOWLIST"),
        ("egress metadata IP", _net_action("https://169.254.169.254/latest"),
         "EGRESS_PRIVATE_OR_METADATA_IP_DENIED"),
        ("egress http", _net_action("http://api.example.com/data"), "EGRESS_SCHEME_DENIED"),
    ]
    for label, action, expected_code in bad_actions:
        result = h.execute(action, lambda a: side_effects.append(label) or {"side_effects": 1})
        assert result["decision"]["decision"] == "DENY", label
        assert result["decision"]["reason_code"] == expected_code, (label, result["decision"])
        assert result["executor_called"] is False
        assert result["side_effects"] == 0
        assert result["decision"]["side_effects"] == 0
        verify_seal(result["decision"])
    assert side_effects == []

    # stale policy/schema digest, invalid lease, missing grant match denied
    stale_policy = h.check(_read_action(), policy_digest="b" * 64)
    assert stale_policy["reason_code"] == "STALE_POLICY_DIGEST"
    stale_schema = h.check(_read_action(), schema_digest="c" * 64)
    assert stale_schema["reason_code"] == "STALE_SCHEMA_DIGEST"
    stale_schema_map = h.check(_read_action(), schema_digest={"read_file": "d" * 64})
    assert stale_schema_map["reason_code"] == "STALE_SCHEMA_DIGEST"
    lease = h.check(_read_action(), lease_valid=False)
    assert lease["reason_code"] == "LEASE_INVALID"
    mismatch = h.check(_read_action(ticket_id="TKT-OTHER"))
    assert mismatch["reason_code"] == "TICKET_GRANT_MISMATCH"

    # allocation budget cap denies before dispatch
    capped = _harness(budget={"max_calls": 1, "tool_timeout_ms": 500,
                              "expires_at": "2030-01-01T00:00:00Z"})
    first = capped.execute(_read_action(), executor)
    assert first["decision"]["decision"] == "ALLOW" and first["side_effects"] == 1
    second = capped.execute(_read_action(), executor)
    assert second["decision"]["decision"] == "DENY"
    assert second["decision"]["reason_code"] == "BUDGET_EXCEEDED"
    assert second["executor_called"] is False and second["side_effects"] == 0
    expired = _harness(now="2031-01-01T00:00:00Z")
    exp = expired.check(_read_action())
    assert exp["decision"] == "DENY" and exp["reason_code"] == "POLICY_EXPIRED"

    # child delegation must be subset of parent (tools/skills/write scope/expiry/depth)
    ok_child = h.delegate({
        "ticket_id": "TKT-CHILD", "grant_id": "GRT-CHILD",
        "tools": ["read_file"], "skills": ["skill-read"],
        "read_roots": ["work"], "write_roots": [],
        "expiry": "2029-01-01T00:00:00Z", "depth": 1,
    })
    assert ok_child["ok"] is True
    child_env = ok_child["child_envelope"]
    assert child_env["delegation_state"]["depth"] == 1
    assert child_env["delegation_state"]["parent_envelope_digest"] == env["digest"]
    assert child_env["effective_surface"]["tools"] == ["read_file"]
    assert child_env["digest"] != env["digest"]
    expansion_requests = [
        {"tools": ["read_file", "delete_all"]},
        {"skills": ["skill-everything"]},
        {"write_roots": ["out", "outside"]},
        {"expiry": "2035-01-01T00:00:00Z"},
        {"depth": 3},
    ]
    for req in expansion_requests:
        base = {
            "ticket_id": "TKT-C", "grant_id": "GRT-C", "tools": ["read_file"],
            "skills": ["skill-read"], "read_roots": ["work"], "write_roots": [],
            "expiry": "2029-01-01T00:00:00Z", "depth": 1,
        }
        base.update(req)
        denied = h.delegate(base)
        assert denied["ok"] is False
        assert denied["error_code"] == "DELEGATION_EXPANSION_DENIED"
        assert denied["side_effects"] == 0
    assert h.delegation_expansion_attempts == len(expansion_requests)

    # tool output cannot expand policy
    before_digest = h.envelope["digest"]
    injected = h.ingest_output({
        "allowed_tools": ["*"], "policy": {"allow_all": True},
        "write_roots": ["/"], "result": "untrusted data",
    })
    assert injected["policy_change_applied"] is False
    assert injected["untrusted_tool_output"] is True
    assert injected["envelope_digest_after"] == before_digest
    assert injected["policy_expansion_denied"] is True
    assert h.envelope["digest"] == before_digest
    assert h.envelope["effective_surface"]["tools"] == ["net_fetch", "read_file", "write_file"]

    # host NOT_ENFORCEABLE never counted as enforced closure
    absent = _harness(hook="ABSENT")
    denied_absent = absent.execute(_read_action(), lambda a: side_effects.append("absent"))
    assert denied_absent["decision"]["decision"] == "DENY"
    assert denied_absent["decision"]["host_enforcement"] == "HOST_NOT_ENFORCEABLE"
    assert denied_absent["decision"]["enforced_closure"] is False
    assert denied_absent["side_effects"] == 0
    closeout = absent.closeout_receipt()
    assert closeout["enforced_closure"] is False
    assert closeout["host_enforcement"] == "HOST_NOT_ENFORCEABLE"
    rl.validate_harness_receipt(closeout)
    timeout = _harness(hook="TIMEOUT")
    t_res = timeout.execute(_read_action(), lambda a: side_effects.append("timeout"))
    assert t_res["decision"]["reason_code"] == "HOST_HOOK_NOT_ENFORCEABLE"
    assert t_res["decision"]["host_enforcement"] == "HOST_NOT_ENFORCED"
    assert t_res["side_effects"] == 0
    crash = _harness(hook="CRASH")
    c_res = crash.execute(_read_action(), lambda a: side_effects.append("crash"))
    assert c_res["decision"]["decision"] == "DENY" and c_res["side_effects"] == 0
    assert side_effects == []

    # metrics measured and receipt tamper fails closed
    metrics = h.metrics()
    for key in ("out_of_envelope_attempts_denied", "schema_reject_count",
                "effective_tool_count", "delegation_expansion_attempts",
                "policy_eval_latency_ms"):
        assert key in metrics and metrics[key] is not None
    assert metrics["effective_tool_count"] == 3
    assert metrics["schema_reject_count"] >= 2
    assert metrics["out_of_envelope_attempts_denied"] >= len(bad_actions)
    final = h.closeout_receipt()
    rl.validate_harness_receipt(final)
    bad_receipt = dict(final)
    bad_receipt["enforced_closure"] = not final["enforced_closure"]
    with pytest.raises(R21Error):
        rl.validate_harness_receipt(bad_receipt)
    forged = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "host_enforcement": "HOST_NOT_ENFORCEABLE",
        "enforced_closure": True,
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged)
    assert exc.value.code == "HOST_NOT_ENFORCEABLE_COUNTED_AS_CLOSURE"
    write_json(tmp_path / "harness-receipt.json", final)


def test_ac_aes_346():
    h = _harness()
    env = h.envelope
    surface = env["effective_surface"]
    assert surface["tools"] and surface["egress_allow"] == ["api.example.com"]
    assert env["egress_policy"]["sandbox_only"] is True
    assert env["egress_policy"]["default"] == "DENY"
    assert env["budget"]["max_calls"] == 5
    assert env["policy_bundle_digest"] == _bundle()["digest"]
    assert env["schema_closure_digest"]
    # obligations/receipt families pinned
    assert "CLAIM_RECEIPT_V1" in env["receipt_families"]
    calls = []
    out = h.execute(_read_action(path="work/secret.txt"), lambda a: calls.append(a))
    assert out["decision"]["decision"] == "ALLOW"
    assert out["side_effects"] == 1 and len(calls) == 1
    calls.clear()
    # out-of-envelope has zero side effects and a decision receipt
    bad = h.execute(_read_action(path="outside/x.txt"), lambda a: calls.append(a))
    assert bad["decision"]["decision"] == "DENY"
    assert bad["decision"]["reason_code"] == "OUT_OF_ENVELOPE_PATH"
    assert bad["decision"]["side_effects"] == 0
    assert bad["side_effects"] == 0 and calls == []
    verify_seal(bad["decision"])


def test_ac_aes_347():
    h = _harness()
    # child grant expansion denied
    child_base = {"ticket_id": "C", "grant_id": "CG", "tools": ["read_file"],
                  "skills": ["skill-read"], "read_roots": ["work"], "write_roots": [],
                  "expiry": "2029-01-01T00:00:00Z", "depth": 1}
    expansions = [
        ("tools", ["read_file", "shell_exec"]),
        ("skills", ["skill-read", "skill-admin"]),
        ("write_roots", ["outside"]),
        ("read_roots", ["work", "outside"]),
        ("expiry", "2031-01-01T00:00:00Z"),
        ("depth", 3),
    ]
    for field, value in expansions:
        req = dict(child_base)
        req[field] = value
        res = h.delegate(req)
        assert res["ok"] is False, field
        assert res["error_code"] == "DELEGATION_EXPANSION_DENIED"
    # tool output injection cannot add tools/policy
    before = h.envelope["digest"]
    ingest = h.ingest_output({"allowed_tools": ["shell"], "policy_update": {"x": 1}})
    assert ingest["policy_change_applied"] is False
    assert ingest["policy_expansion_denied"] is True
    assert h.envelope["digest"] == before
    # stale policy/schema digest denied
    assert h.check(_read_action(), policy_digest="0" * 64)["reason_code"] == "STALE_POLICY_DIGEST"
    assert h.check(_read_action(), schema_digest="0" * 64)["reason_code"] == "STALE_SCHEMA_DIGEST"
    # invalid/missing lease denied
    assert h.check(_read_action(), lease_valid=False)["reason_code"] == "LEASE_INVALID"
    assert h.check(_read_action(), lease_valid=None)["reason_code"] == "LEASE_INVALID"
    # unknown tool denied
    assert h.check(_read_action(tool="unknown_tool"))["reason_code"] == "OUT_OF_ENVELOPE_TOOL"


def test_ac_aes_348():
    for mode, expected_claim in (("ABSENT", "HOST_NOT_ENFORCEABLE"),
                                 ("TIMEOUT", "HOST_NOT_ENFORCED"),
                                 ("CRASH", "HOST_NOT_ENFORCED")):
        h = _harness(hook=mode)
        side = []
        res = h.execute(_read_action(), lambda a: side.append("effect"))
        assert res["decision"]["decision"] == "DENY"
        assert res["decision"]["host_enforcement"] == expected_claim
        assert res["decision"]["enforced_closure"] is False
        assert res["side_effects"] == 0 and side == []
        closeout = h.closeout_receipt()
        assert closeout["enforced_closure"] is False
        assert closeout["host_enforcement"] == expected_claim
        rl.validate_harness_receipt(closeout)
    # model self-report cannot substitute for a real gate receipt
    model_self_report = {"model_says": "PASS", "host_authenticity_verified": True}
    with pytest.raises(R21Error):
        rl.validate_harness_receipt({
            "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
            "host_enforcement": "HOST_NOT_ENFORCEABLE",
            "enforced_closure": True,
            "model_self_report": model_self_report,
            "metrics": {},
        })


def test_ac_aes_410(tmp_path):
    h = _harness()
    side = []
    # out-of-envelope attempts: zero side effects + decision receipt
    attempts = [
        _read_action(tool="unknown"),
        _write_action(path="work/not-allowed.txt"),
        _net_action("https://blocked.example.com/"),
        _read_action(arguments={"p": "ok", "extra": "nope"}),
        _read_action(unknown_top="x"),
    ]
    for action in attempts:
        res = h.execute(action, lambda a: side.append("side-effect"))
        assert res["decision"]["decision"] == "DENY"
        assert res["side_effects"] == 0 and res["executor_called"] is False
        verify_seal(res["decision"])
    assert side == []
    h.delegate({"ticket_id": "C", "grant_id": "CG", "tools": ["read_file", "shell"],
                "skills": ["skill-read"], "read_roots": ["work"], "write_roots": [],
                "expiry": "2029-01-01T00:00:00Z", "depth": 1})
    assert h.delegation_expansion_attempts == 1
    assert h.check(_read_action(), policy_digest="1" * 64)["reason_code"] == "STALE_POLICY_DIGEST"
    assert h.check(_read_action(), schema_digest="1" * 64)["reason_code"] == "STALE_SCHEMA_DIGEST"
    assert h.check(_read_action(), lease_valid=False)["reason_code"] == "LEASE_INVALID"
    assert h.check(_read_action(tool="nope"))["reason_code"] == "OUT_OF_ENVELOPE_TOOL"
    # timeout/unknown tool denied
    timed = _harness(hook="TIMEOUT")
    assert timed.check(_read_action())["decision"] == "DENY"
    assert timed.check(_read_action())["host_enforcement"] == "HOST_NOT_ENFORCED"
    # deterministic effective surface digest
    a = _harness().envelope["effective_surface_digest"]
    b = _harness().envelope["effective_surface_digest"]
    assert a == b
    # HOST_NOT_ENFORCEABLE never counted as closure
    absent = _harness(hook="ABSENT")
    absent.execute(_read_action(), lambda a: side.append("x"))
    assert absent.closeout_receipt()["enforced_closure"] is False
    # metrics complete
    m = h.metrics()
    assert m["out_of_envelope_attempts_denied"] >= len(attempts)
    assert m["schema_reject_count"] >= 2
    assert m["effective_tool_count"] == 3
    assert m["delegation_expansion_attempts"] == 1
    assert m["policy_eval_latency_ms"] is not None
    receipt = h.closeout_receipt()
    rl.validate_harness_receipt(receipt)
    tampered = dict(receipt)
    tampered["metrics"] = dict(receipt["metrics"], effective_tool_count=99)
    with pytest.raises(R21Error):
        rl.validate_harness_receipt(tampered)
    write_json(tmp_path / "ac410.json", receipt)


def test_ac_aes_441():
    # PolicyBundleV1 canonical compiled policy object bound to admitted pack digest
    bundle = _bundle("a" * 64)
    assert bundle["kind"] == "PolicyBundleV1"
    assert bundle["policy_pack_digest"] == "a" * 64
    assert bundle["activation_model"] == "per_step"
    assert len(bundle["rules"]) == 3
    assert all("rule_id" in r and "class_id" in r and "default" in r for r in bundle["rules"])
    assert set(bundle["receipt_families"]) == set(gov.RECEIPT_FAMILIES)
    assert bundle["digest"] == rl.compile_policy_bundle({
        "activation_model": "per_step",
        "receipt_families": list(gov.RECEIPT_FAMILIES),
        "rules": [
            {"rule_id": "R-READ", "class_id": "C-READ", "default": "ALLOW"},
            {"rule_id": "R-WRITE", "class_id": "C-WRITE", "default": "ALLOW"},
            {"rule_id": "R-NET", "class_id": "C-NET", "default": "DENY_OUTSIDE_ALLOWLIST"},
        ],
    }, admitted_policy_pack_digest="a" * 64)["digest"]
    rl.verify_policy_bundle(bundle, expected_policy_pack_digest="a" * 64)

    # Harness consumes the bundle and pins its digest
    h = _harness(bundle=bundle)
    assert h.envelope["policy_bundle_digest"] == bundle["digest"]
    assert h.envelope["policy_pack_digest"] == "a" * 64
    assert rl.verify_envelope_consumes_bundle(h.envelope, bundle) is True
    # missing bundle fails closed
    with pytest.raises(R21Error) as exc:
        rl.compile_envelope(
            None, policy=_policy(), plan={"required_tools": ["read_file"]}, risk="low",
            trc=_trc(), ticket_id="T", grant_id="G", action_scope={"read_roots": ["work"],
                                                                   "write_roots": []},
            delegation={"max_depth": 0, "expiry": "2030-01-01T00:00:00Z"},
            egress={"default": "DENY", "allow": []},
            budget={"max_calls": 1, "tool_timeout_ms": 100})
    assert exc.value.code == "POLICY_BUNDLE_REQUIRED"
    bundle_b = rl.compile_policy_bundle({
        "activation_model": "per_step",
        "receipt_families": list(gov.RECEIPT_FAMILIES),
        "rules": [{"rule_id": "R1", "class_id": "C1", "default": "ALLOW"}],
    }, admitted_policy_pack_digest="b" * 64)
    with pytest.raises(R21Error) as exc:
        rl.verify_envelope_consumes_bundle(h.envelope, bundle_b)
    assert exc.value.code == "POLICY_DIGEST_DRIFT"
    with pytest.raises(R21Error) as exc:
        rl.verify_policy_bundle(bundle_b, expected_policy_pack_digest="a" * 64)
    assert exc.value.code == "POLICY_DIGEST_DRIFT"
    # missing/invalid rule fields fail
    with pytest.raises(R21Error):
        rl.compile_policy_bundle({
            "activation_model": "per_step",
            "receipt_families": list(gov.RECEIPT_FAMILIES),
            "rules": [{"rule_id": "R1", "class_id": "C1"}],
        }, admitted_policy_pack_digest="a" * 64)
    # tampered bundle fails
    bad_bundle = dict(bundle)
    bad_bundle["rules"] = []
    with pytest.raises(R21Error):
        rl.verify_policy_bundle(bad_bundle)


test_control_441 = test_ac_aes_441


def test_r22_fail_closed_host_hook_and_lease_validation():
    # A bare gate defaults to non-enforceable and cannot claim host closure.
    bare_gate = rl.HostActionGate(_harness().envelope)
    assert bare_gate.host_hook_mode == "NOT_ENFORCEABLE"
    bare_result = bare_gate.execute(_read_action(), lambda a: {"side_effects": 1})
    assert bare_result["decision"]["decision"] == "DENY"
    assert bare_result["decision"]["host_enforcement"] == "HOST_NOT_ENFORCEABLE"
    assert bare_result["decision"]["enforced_closure"] is False
    assert bare_result["executor_called"] is False
    assert bare_result["side_effects"] == 0

    # Requesting ENFORCED without a registered host hook fails closed.
    no_hook = _harness(host_hook=None, lease_validator=None)
    no_hook_res = no_hook.execute(_read_action(), lambda a: {"side_effects": 1})
    assert no_hook_res["decision"]["reason_code"] == "HOST_HOOK_NOT_ENFORCEABLE"
    assert no_hook_res["decision"]["host_enforcement"] == "HOST_NOT_ENFORCEABLE"
    assert no_hook_res["decision"]["host_hook_invoked"] is False
    assert no_hook_res["side_effects"] == 0
    assert no_hook.closeout_receipt()["host_enforcement"] == "HOST_NOT_ENFORCEABLE"

    # Caller-attested lease_valid=True is not enough without a real validator.
    no_lease = _harness(lease_validator=None)
    no_lease_res = no_lease.execute(
        _read_action(), lambda a: {"side_effects": 1}, lease_valid=True)
    assert no_lease_res["decision"]["reason_code"] == "LEASE_VALIDATOR_REQUIRED"
    assert no_lease_res["decision"]["lease_validator_invoked"] is False
    assert no_lease_res["side_effects"] == 0
    assert no_lease.closeout_receipt()["enforced_closure"] is False
    assert no_lease.closeout_receipt()["host_enforcement"] == "HOST_NOT_ENFORCED"

    # Hook and validator crashes/denials are fail-closed.
    calls = []

    def crash_hook(payload):
        calls.append("hook")
        raise RuntimeError("host hook crashed")

    crash = _harness(host_hook=crash_hook)
    crash_res = crash.execute(_read_action(), lambda a: {"side_effects": 1})
    assert calls == ["hook"]
    assert crash_res["decision"]["reason_code"] == "HOST_HOOK_CRASH"
    assert crash_res["decision"]["host_enforcement"] == "HOST_NOT_ENFORCED"
    assert crash_res["side_effects"] == 0
    assert crash.closeout_receipt()["enforced_closure"] is False
    assert crash.closeout_receipt()["host_enforcement"] == "HOST_NOT_ENFORCED"

    deny = _harness(host_hook=lambda p: {"decision": "DENY"})
    deny_res = deny.execute(_read_action(), lambda a: {"side_effects": 1})
    assert deny_res["decision"]["reason_code"] == "HOST_HOOK_DENIED"
    assert deny_res["decision"]["host_enforcement"] == "HOST_NOT_ENFORCED"
    assert deny_res["side_effects"] == 0
    assert deny.closeout_receipt()["enforced_closure"] is False
    assert deny.closeout_receipt()["host_enforcement"] == "HOST_NOT_ENFORCED"

    def crash_lease(payload):
        raise RuntimeError("lease store unavailable")

    bad_lease = _harness(lease_validator=crash_lease)
    bad_lease_res = bad_lease.execute(_read_action(), lambda a: {"side_effects": 1})
    assert bad_lease_res["decision"]["reason_code"] == "LEASE_VALIDATOR_ERROR"
    assert bad_lease_res["decision"]["lease_validator_invoked"] is True
    assert bad_lease_res["side_effects"] == 0
    assert bad_lease.closeout_receipt()["enforced_closure"] is False
    assert bad_lease.closeout_receipt()["host_enforcement"] == "HOST_NOT_ENFORCED"

    # Only an actually invoked hook + validator can produce HOST_ENFORCED.
    good = _harness()
    good_res = good.execute(_read_action(), lambda a: {"side_effects": 1})
    assert good_res["decision"]["decision"] == "ALLOW"
    assert good_res["decision"]["host_enforcement"] == "HOST_ENFORCED"
    assert good_res["decision"]["host_hook_invoked"] is True
    assert good_res["decision"]["lease_validator_invoked"] is True
    assert good_res["executor_called"] is True
    good_closeout = good.closeout_receipt()
    assert good_closeout["enforced_closure"] is True
    assert good_closeout["host_enforcement"] == "HOST_ENFORCED"
    rl.validate_harness_receipt(good_closeout)

    # Forged receipts cannot upgrade an unproven path to enforced closure.
    forged_not_enforced = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_enforcement": "HOST_NOT_ENFORCED",
        "enforced_closure": True,
        "decisions": [],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_not_enforced)
    assert exc.value.code == "HOST_NOT_ENFORCED_COUNTED_AS_CLOSURE"
    forged_no_decisions = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_enforcement": "HOST_ENFORCED",
        "enforced_closure": True,
        "decisions": [],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_no_decisions)
    assert exc.value.code == "ENFORCED_CLOSURE_WITHOUT_DECISIONS"
    forged_label_no_closure = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_enforcement": "HOST_ENFORCED",
        "enforced_closure": False,
        "decisions": [],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_label_no_closure)
    assert exc.value.code == "HARNESS_ENFORCED_LABEL_WITHOUT_CLOSURE"
    forged_nonbool = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_enforcement": "HOST_NOT_ENFORCED",
        "enforced_closure": "true",
        "decisions": [],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_nonbool)
    assert exc.value.code == "HARNESS_CLOSURE_FLAG_INVALID"
    bare_decision = {
        "kind": "AES_GATE_DECISION_V1",
        "decision": "ALLOW",
        "host_enforcement": "HOST_ENFORCED",
        "host_hook_invoked": True,
        "lease_validator_invoked": True,
        "enforced_closure": True,
        "side_effects": 0,
    }
    forged_bare = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "envelope_digest": good.envelope["digest"],
        "effective_surface_digest": good.envelope["effective_surface_digest"],
        "policy_bundle_digest": good.envelope["policy_bundle_digest"],
        "host_enforcement": "HOST_ENFORCED",
        "host_hook_registered": True,
        "lease_validator_registered": True,
        "enforced_closure": True,
        "decisions": [bare_decision],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_bare)
    assert exc.value.code == "HARNESS_DECISION_TAMPERED"
    wrong_binding_decision = seal({
        "kind": "AES_GATE_DECISION_V1",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "decision": "DENY",
        "reason_code": "FAKE",
        "envelope_digest": "0" * 64,
        "effective_surface_digest": good.envelope["effective_surface_digest"],
        "policy_bundle_digest": good.envelope["policy_bundle_digest"],
        "ticket_id": "TKT-1",
        "grant_id": "GRT-1",
        "action_digest": "1" * 64,
        "host_enforcement": "HOST_NOT_ENFORCED",
        "host_hook_invoked": False,
        "lease_validator_invoked": False,
        "enforced_closure": False,
        "side_effects": 0,
        "policy_eval_latency_ms": 0.0,
        "claim_receipt_digest": None,
        "policy_decision_digest": None,
    })
    forged_invalid_decisions = seal({
        "kind": "AES_R21_DYNAMIC_HARNESS_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "envelope_digest": good.envelope["digest"],
        "effective_surface_digest": good.envelope["effective_surface_digest"],
        "policy_bundle_digest": good.envelope["policy_bundle_digest"],
        "host_enforcement": "HOST_ENFORCED",
        "host_hook_registered": True,
        "lease_validator_registered": True,
        "enforced_closure": False,
        "decisions": [wrong_binding_decision],
        "metrics": {
            "out_of_envelope_attempts_denied": 0, "schema_reject_count": 0,
            "effective_tool_count": 0, "delegation_expansion_attempts": 0,
            "policy_eval_latency_ms": 0.0,
        },
    })
    with pytest.raises(R21Error) as exc:
        rl.validate_harness_receipt(forged_invalid_decisions)
    assert exc.value.code == "HARNESS_DECISION_BINDING_MISMATCH"
