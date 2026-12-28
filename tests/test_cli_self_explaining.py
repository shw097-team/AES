"""WP-04B self-explaining CLI contract plus AC-358/359/360 controls."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from aes.r21 import cli_contract as cc
from aes.r21 import evaluation as ev
from aes.r21 import governance as gov
from aes.r21 import host_adapters as ha
from aes.r21 import runtime_loops as rl
from aes.r21.common import R21Error, seal, write_json

ROOT = Path(__file__).resolve().parents[1]
SRC_R21 = ROOT / "src" / "aes" / "r21"


def test_wp_wp_04b(tmp_path, monkeypatch):
    reg = cc.registry()
    assert len(reg) >= 5
    # every command has help, example, stable exit codes and mapped error catalog
    for name, spec in reg.items():
        help_obj = cc.help_for(name)
        assert help_obj["ok"] is True
        assert help_obj["help"] and help_obj["example"] and help_obj["usage"]
        assert help_obj["example_argv"][0:2] == ["aes", "r21"]
        assert help_obj["exit_codes"] == cc.EXIT_CATEGORIES
        assert len({cc.EXIT_ARGUMENT, cc.EXIT_DENIED, cc.EXIT_BLOCKED, cc.EXIT_FAILED}) == 4
        for error_code in spec["errors"]:
            entry = cc.ERROR_CATALOG[error_code]
            assert entry["reason"] and entry["repair"] and entry["exit_code"] in (
                cc.EXIT_ARGUMENT, cc.EXIT_DENIED, cc.EXIT_BLOCKED, cc.EXIT_FAILED)

    # generated docs cannot drift from registry
    docs_path = tmp_path / "CLI-R21.md"
    cc.write_docs(docs_path)
    assert cc.check_docs_current(docs_path)["ok"] is True
    text = docs_path.read_text(encoding="utf-8")
    for spec in reg.values():
        assert " ".join(spec["example"]) in text
    docs_path.write_text(text + "\nstale drift\n", encoding="utf-8")
    assert cc.check_docs_current(docs_path)["ok"] is False

    # examples smoke-run and pass exit codes
    smoke = cc.smoke_run_examples(base_dir=tmp_path / "smoke")
    assert smoke["ok"] is True
    assert smoke["metrics"]["example_smoke_pass_rate"] == 1.0
    assert smoke["metrics"]["example_smoke_total"] == len(reg)
    assert smoke["metrics"]["cli_archaeology_turns"] == 1
    for result in smoke["results"]:
        assert result["ok"] is True and result["exit_code"] == result["expected_exit"]
    # bare `aes r21 help` is also a valid self-explaining entry point
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    help_proc = subprocess.run(
        [sys.executable, "-B", "-m", "aes", "r21", "help"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        env=env, timeout=90,
    )
    assert help_proc.returncode == 0, help_proc.stderr
    help_payload = json.loads(help_proc.stdout)
    assert help_payload["ok"] is True
    assert set(reg) <= set(help_payload["commands"])
    assert help_payload["commands"]["claim-verify"]["usage"].startswith("aes r21 claim-verify")

    # new session reaches a valid invocation using only registry metadata
    discovered = cc.discover_invocation("claim")
    assert discovered["ok"] is True
    assert discovered["turns"] == 1
    assert discovered["command"] == "claim-verify"

    # stable exit codes: argument / denial / blocked / failed
    code, payload = cc.run_command("claim-verify", [], workspace=tmp_path)
    assert code == cc.EXIT_ARGUMENT and payload["error"]["category"] == "ARGUMENT"
    ws = tmp_path / "case"
    (ws / "docs").mkdir(parents=True)
    (ws / "receipts").mkdir(parents=True)
    (ws / "docs" / "CLAIM.md").write_text(
        "<!-- AES:CLAIM id=CLM-MISSING digest=" + "0" * 64 + " -->\n", encoding="utf-8")
    code, payload = cc.run_command(
        "claim-verify", ["--doc", "docs/CLAIM.md", "--receipts", "receipts"], workspace=ws)
    assert code == cc.EXIT_DENIED and payload["error"]["category"] == "DENIED"
    write_json(ws / "state.json", {"nodes": [{"id": "T1", "depends_on": [],
                                               "status": "DONE"}]})
    code, payload = cc.run_command("loop-step", ["--state", "state.json"], workspace=ws)
    assert code == cc.EXIT_BLOCKED and payload["error"]["category"] == "BLOCKED"
    # unexpected failure maps to FAILED (5)
    monkeypatch.setattr(gov, "verify_claim_document",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    code, payload = cc.run_command(
        "claim-verify", ["--doc", "docs/CLAIM.md", "--receipts", "receipts"], workspace=ws)
    assert code == cc.EXIT_FAILED and payload["error"]["category"] == "FAILED"
    monkeypatch.undo()

    # no secrets in help/errors or registry
    assert cc.registry_secret_findings() == []
    # Assemble the synthetic key at runtime so the repository never contains
    # a literal credential pattern (r23 secret-scan gate).
    prefix = "api_" + "key="
    secret = prefix + "sk-" + "abcdefghijklmnopqrstuvwxyz123456"
    redacted = cc.redact_secrets(secret)
    assert "sk-abcdef" not in redacted
    err = cc.error_payload("BAD_ARGUMENTS", f"bad token {secret}")
    assert "sk-abcdef" not in str(err)
    assert "REDACTED_SECRET" in str(err)
    write_json(tmp_path / "smoke.json", smoke)


def _seed_claim_workspace(ws: Path):
    subject = "a" * 64
    claim = _make_claim(subject)
    (ws / "docs").mkdir(parents=True, exist_ok=True)
    (ws / "receipts").mkdir(parents=True, exist_ok=True)
    write_json(ws / "receipts" / "CLM-AC359.json", claim)
    (ws / "docs" / "CLAIM.md").write_text(
        "neutral prose mentions release\n" + gov.render_claim_marker(claim) + "\n",
        encoding="utf-8",
    )


def _make_claim(subject):
    return gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": subject, "receipt_digest": "b" * 64,
         "acceptance_digest": "c" * 64, "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-AC359", subject_digest=subject, scope_digest="d" * 64,
        oracle_digest="e" * 64, plan_digest="f" * 64)


def test_ac_aes_358():
    catalog = {
        "models": {
            "model-fast": {"capabilities": ["read", "edit", "test"],
                           "provider": "prov-a", "harness": ["read", "edit", "test"],
                           "health": ["read", "edit", "test"]},
        },
        "policy": {"allowed_capabilities": ["read", "edit", "test"],
                   "default_effort": "medium"},
    }
    adm = ev.capability_admission(
        ["read", "edit"],
        model=catalog["models"]["model-fast"]["capabilities"],
        provider=["read", "edit", "test"],
        harness=catalog["models"]["model-fast"]["harness"],
        policy=catalog["policy"]["allowed_capabilities"],
        health=catalog["models"]["model-fast"]["health"],
    )
    assert adm["admitted"] is True
    decision = ev.choose_model_route(
        {"need": ["read", "edit"], "effort_policy": "medium"},
        [{"route": "router", "model": "model-fast", "effort": "high",
          "model_capabilities": catalog["models"]["model-fast"]["capabilities"],
          "provider_capabilities": ["read", "edit", "test"],
          "harness_capabilities": catalog["models"]["model-fast"]["harness"],
          "health": catalog["models"]["model-fast"]["health"],
          "promised_benefit": "claims 2x faster"}],
        catalog["policy"],
    )
    assert decision["chosen_route"] == "router"
    assert decision["chosen_effort"] == "medium"
    assert decision["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert decision["effect_claim"] is None
    assert "faster" not in decision["reason"].lower()

    tasks = [{"task_id": "T1", "need": ["read"]}, {"task_id": "T2", "need": ["edit"]}]
    protocol = ev.freeze_ab_protocol(tasks, seed=11, repo_snapshot_digest="1" * 64)
    direct = [
        {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 1.0,
         "turns": 2, "tool_error": False, "prompt_tokens": 100, "cached_tokens": 10,
         "completion_tokens": 20},
        {"task_id": "T2", "correct": True, "false_completion": False, "wall_s": 2.0,
         "turns": 3, "tool_error": False, "prompt_tokens": 100, "cached_tokens": 10,
         "completion_tokens": 20},
    ]
    router = [
        {"task_id": "T1", "correct": True, "false_completion": False, "wall_s": 1.1,
         "turns": 3, "tool_error": False, "prompt_tokens": 90, "cached_tokens": 30,
         "completion_tokens": 20},
        {"task_id": "T2", "correct": False, "false_completion": True, "wall_s": 2.5,
         "turns": 4, "tool_error": True, "prompt_tokens": 90, "cached_tokens": 30,
         "completion_tokens": 20},
    ]
    receipt = ev.score_ab(protocol, {"direct": direct, "router": router})
    assert receipt["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert receipt["fallback_retained_until_parity"] is True
    assert receipt["route_chosen"] == "direct"
    assert receipt["route_choice_reason"] == "DESCRIPTIVE_PARITY_NOT_CAUSAL_PROOF"
    # no superiority/slowness causal claim fields
    flat = str(receipt).lower()
    assert "superior" not in flat and "proven faster" not in flat


def test_ac_aes_359(tmp_path):
    reg = cc.registry()
    for name in reg:
        help_obj = cc.help_for(name)
        assert help_obj["ok"] is True
        assert "--" in help_obj["example"] or help_obj["usage"]
        assert help_obj["example_argv"]
        assert help_obj["error_catalog"]
        # --help path never requires arguments and exits 0
        code, payload = cc.run_command(name, ["--help"], workspace=tmp_path)
        assert code == 0 and payload["ok"] is True
    docs = cc.render_docs()
    example_line = next(
        line for line in docs.splitlines()
        if "claim-verify --doc docs/CLAIM.md --receipts receipts" in line)
    argv = example_line.split()[example_line.split().index("claim-verify") + 1:]
    ws = tmp_path / "ac359"
    _seed_claim_workspace(ws)
    code, payload = cc.run_command("claim-verify", argv, workspace=ws)
    assert code == 0 and payload["ok"] is True
    # guessing parameter format count target = 0 / archaeology turns <= 1
    found = cc.discover_invocation("validate structured document claim markers")
    assert found["ok"] is True and found["turns"] == 1
    assert cc.smoke_run_examples(base_dir=tmp_path / "smoke")["ok"] is True


def test_ac_aes_360(tmp_path, monkeypatch):
    # CKRS evidence channel single owner + actual consumer receipt
    ckrs_root = ROOT.parent / "AES-CKRS"
    channel = ev.decide_u1_channel(ckrs_root)
    assert channel["owner"] == "CKRS_U1"
    assert channel["channel"] == "CKRS_U1"
    assert channel["status"] == "CONFIGURED"
    # unconfigured channel is NOT_CONFIGURED, never fabricated NO_MATCH
    unconfigured = ev.decide_u1_channel(ckrs_root=tmp_path / "no-ckrs")
    monkeypatch.delenv(ev.CKRS_ROOT_ENV, raising=False)
    unconfigured = ev.decide_u1_channel(ckrs_root=tmp_path / "no-ckrs")
    assert unconfigured["status"] == "NOT_CONFIGURED"
    assert unconfigured["partial"] is True
    assert unconfigured["fabricated_no_match"] is False

    # lane return only carries digest/slice and passes fidelity
    obs = {
        "execution_digest": "1" * 64, "stdout_digest": "2" * 64,
        "stderr_digest": "3" * 64, "artifact_manifest_digest": "4" * 64,
    }
    envelope = rl.build_feedback_envelope(
        obs, [{"id": "digestcheck", "kind": "digest",
               "data": obs["execution_digest"], "sha256": obs["execution_digest"]}])
    # digest check compares sha256 of data string with expected; build a valid one
    import hashlib
    data = b"artifact-bytes"
    envelope = rl.build_feedback_envelope(
        obs, [{"id": "digestcheck", "kind": "digest", "data": data,
               "sha256": hashlib.sha256(data).hexdigest()}])
    assert envelope["verdict"] == "PASS"
    slice_obj = ev.build_lane_slice(
        objective="compact return", scope=["tests"],
        known_sources=[{"path": "a.py", "sha256": "a" * 64}],
        acceptance_digest="b" * 64, intent="keep fidelity",
        constraints=["no full log"], output_schema={"verdict": "PASS/FAIL"},
        full_context="x" * 5000,
    )
    assert slice_obj["lane_input_bytes"] < 5000
    assert slice_obj["default_full_context_fork"] is False
    art = tmp_path / "artifact.txt"
    art.write_text("artifact-bytes", encoding="utf-8")
    evi = tmp_path / "evidence.json"
    evi.write_text('{"ok": true}', encoding="utf-8")
    from aes.r21.common import sha256_file
    payload = {
        "verdict": "PASS",
        "evidence_refs": ["evidence.json"],
        "artifacts": [{"path": "artifact.txt", "digest": sha256_file(art)}],
        "unresolved": [],
        "limitations": ["local only"],
    }
    validated = ev.validate_lane_return(payload, root=tmp_path)
    assert validated["ok"] is True

    # host-neutral adapter in a no-executable-PATH environment reports explicitly
    monkeypatch.setenv("PATH", "")
    adapter = ha.FakeSecondHostAdapter(tmp_path / "host")
    (tmp_path / "host" / "profile.json").write_text('{"profile": "aes-joint"}', encoding="utf-8")
    loop = ha.readonly_plan_doctor_sample_loop(adapter)
    assert loop["ok"] is True
    assert loop["host_authenticity_verified"] is False
    receipt = ha.host_receipt(adapter, operation="probe")
    assert receipt["adapter"] == "fake-second-host"
    assert ".:\\" not in str(receipt) and ".exe" not in str(receipt)
    # absent host hook reports HOST_NOT_ENFORCEABLE, not enforced closure
    bundle = rl.compile_policy_bundle({
        "activation_model": "per_step",
        "receipt_families": list(gov.RECEIPT_FAMILIES),
        "rules": [{"rule_id": "R1", "class_id": "C1", "default": "DENY"}],
    }, admitted_policy_pack_digest="a" * 64)
    harness = rl.DynamicHarness(
        bundle, policy={"policy_pack_digest": "a" * 64, "allowed_tools": ["read_file"]},
        plan={"required_tools": ["read_file"]}, risk="low",
        trc={"tools": {"read_file": {"mode": "read",
                                     "schema": {"properties": {"p": {}}, "required": ["p"]}}}},
        ticket_id="t", grant_id="g", action_scope={"read_roots": ["work"],
                                                   "write_roots": ["out"]},
        delegation={"max_depth": 0, "expiry": "2030-01-01T00:00:00Z"},
        egress={"default": "DENY", "allow": []},
        budget={"max_calls": 2, "tool_timeout_ms": 1000,
                "expires_at": "2030-01-01T00:00:00Z"},
        host_hook_mode="ABSENT",
    )
    decision = harness.check({"ticket_id": "t", "grant_id": "g", "tool": "read_file",
                              "operation": "read", "path": "work/x", "arguments": {"p": "x"}})
    assert decision["decision"] == "DENY"
    assert decision["host_enforcement"] == "HOST_NOT_ENFORCEABLE"
    assert decision["enforced_closure"] is False
    closeout = harness.closeout_receipt()
    assert closeout["enforced_closure"] is False
    rl.validate_harness_receipt(closeout)


def test_ac_aes_406(tmp_path):
    reg = cc.registry()
    # each command has help + example + error mapping
    for name in reg:
        h = cc.help_for(name)
        assert h["help"] and h["example_argv"] and h["error_catalog"]
        assert "reason" in next(iter(h["error_catalog"].values()))
        assert "repair" in next(iter(h["error_catalog"].values()))
    # smoke runs examples and checks exit code
    smoke = cc.smoke_run_examples(base_dir=tmp_path / "smoke")
    assert smoke["ok"] is True
    assert smoke["metrics"]["example_smoke_pass_rate"] == 1.0
    assert all(r["exit_code"] == r["expected_exit"] for r in smoke["results"])
    # new session reaches valid invocation without reading runtime source
    found = cc.discover_invocation("finding")
    assert found["ok"] is True
    assert found["command"] == "finding-reconcile"
    assert found["turns"] == 1
    ws = tmp_path / "new-session"
    (ws / "lanes").mkdir(parents=True)
    write_json(ws / "lanes" / "findings.json", {"lanes": {"lane-a": ["F1"]}})
    write_json(ws / "register.json", {"findings": [
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64}]})
    argv = found["example_argv"][found["example_argv"].index("finding-reconcile") + 1:]
    code, payload = cc.run_command("finding-reconcile", argv, workspace=ws)
    assert code == 0 and payload["ok"] is True
