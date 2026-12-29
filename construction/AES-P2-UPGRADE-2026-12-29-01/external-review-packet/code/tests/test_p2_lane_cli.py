import hashlib
import json
from pathlib import Path

import pytest

from aes.p2 import cli_catalog as cc
from aes.p2 import lane as L
from aes.r21.common import R21Error, canonical_digest, verify_seal

WORKSPACE = Path(__file__).resolve().parents[2]
AES_ROOT = Path(__file__).resolve().parents[1]
AUDIT_SRC = WORKSPACE / "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md"


def test_context_sensitivity_derived_from_actual_scan(tmp_path):
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "src/aes/r23").mkdir(parents=True)
    (root / "docs/plain.md").write_text("# plain doc\n", encoding="utf-8")
    (root / "docs/runtime-loaded.md").write_text("# runtime doc\n", encoding="utf-8")
    (root / "docs/gate-loaded.md").write_text("# gate doc\n", encoding="utf-8")
    (root / "docs/secret.md").write_text(
        "-----BEGIN " + "PRIVATE" + " KEY-----\nnot-real\n", encoding="utf-8")
    (root / "src/aes/runtime_mod.py").write_text(
        'DOC = "docs/runtime-loaded.md"\n', encoding="utf-8")
    (root / "src/aes/r23/four_gates.py").write_text(
        'DOC = "docs/gate-loaded.md"\n', encoding="utf-8")
    plain = L.context_sensitivity("docs/plain.md", root=root)
    assert plain["grade"] == "L" and plain["non_loaded_doc"] is True
    assert plain["loaded_by_gate"] is False and plain["loaded_by_runtime"] is False
    rt = L.context_sensitivity("docs/runtime-loaded.md", root=root)
    assert rt["loaded_by_runtime"] is True and rt["grade"] == "M"
    gt = L.context_sensitivity("docs/gate-loaded.md", root=root)
    assert gt["loaded_by_gate"] is True and gt["grade"] == "S"
    secret = L.context_sensitivity("docs/secret.md", root=root)
    assert secret["grade"] == "S" and secret["non_loaded_doc"] is False
    assert L.context_sensitivity("unknown/dir/blob.bin", root=root)["grade"] == "S"
    with pytest.raises(TypeError):
        L.context_sensitivity("docs/plain.md", loaded_by_gate=True)  # type: ignore[call-arg]
    assert L.context_sensitivity("src/aes/cli.py", root=AES_ROOT)["grade"] == "S"
    assert L.context_sensitivity("README.md", root=AES_ROOT)["grade"] == "M"
    real_doc = L.context_sensitivity(
        "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md", root=AES_ROOT)
    assert real_doc["grade"] == "S"


def test_lane_slice_context_hash_least_privilege_and_compact_return(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    src = root / "known.txt"
    src.write_text("known source\n", encoding="utf-8")
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    kwargs = dict(
        objective="slice only", scope=["known.txt"],
        known_sources=[{"path": "known.txt", "sha256": sha}],
        acceptance_digest="b" * 64, intent="preserve exact intent",
        constraints=["no full context"], output_schema={"verdict": "PASS/FAIL"},
        required_schemas=["tool", "security"],
        allowed_tools=["read", "grep"], full_context="FULL-" * 1000,
        role="read_only", root=root,
    )
    sl = L.build_lane_slice_p2(**kwargs)
    verify_seal(sl, digest_key="digest")
    assert sl["default_full_context_fork"] is False
    assert sl["main_agent_full_text_readback_allowed"] is False
    assert "FULL-FULL-" not in json.dumps(sl)
    assert sl["context_hash"]
    sl2 = L.build_lane_slice_p2(**dict(kwargs, allowed_tools=["read"]))
    assert sl2["context_hash"] != sl["context_hash"]
    with pytest.raises(R21Error) as exc:
        L.build_lane_slice_p2(**dict(kwargs, allowed_tools=["read", "edit"]))
    assert exc.value.code == "LEAST_PRIVILEGE_VIOLATION"
    with pytest.raises(R21Error) as exc2:
        L.build_lane_slice_p2(**dict(kwargs, role="write", allowed_tools=["edit", "webfetch"]))
    assert exc2.value.code == "LEAST_PRIVILEGE_VIOLATION"
    with pytest.raises(R21Error):
        L.build_lane_slice_p2(**dict(
            kwargs, known_sources=[{"path": "known.txt", "sha256": "0" * 64}]))
    ev = root / "evidence.json"
    ev.write_text('{"ok": true}', encoding="utf-8")
    payload = {
        "verdict": "PASS", "evidence_refs": ["evidence.json"],
        "artifacts": [], "unresolved": [], "limitations": ["TEST_ENV_ONLY"],
    }
    out = L.validate_lane_return_p2(payload, root=root)
    assert out["ok"] is True and out["main_agent_full_text_readback_allowed"] is False
    with pytest.raises(R21Error):
        L.validate_lane_return_p2(dict(payload, full_text="x" * 10), root=root)


def _provider_fixture(tmp_path: Path, *, verdict: str = "PASS",
                      cache_read: int = 4864, turns: int = 2):
    root = tmp_path / "lane-root"
    root.mkdir(parents=True)
    src = root / "known.json"
    src.write_text('{"transition_points": []}\n', encoding="utf-8")
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    slice_input = {
        "objective": "real read-only lane fixture",
        "scope": ["known.json"],
        "known_sources": [{"path": "known.json", "sha256": sha}],
        "acceptance_digest": "b" * 64,
        "intent": "return compact lane json",
        "constraints": ["compact return only"],
        "output_schema": {"verdict": "PASS|FAIL", "evidence_refs": "list"},
        "required_schemas": ["tool", "security"],
        "allowed_tools": ["read", "glob", "grep"],
        "role": "read_only",
        "full_context": "FULL-CONTEXT-SHOULD-NOT-BE-SENT-" * 100,
    }
    result_payload = {
        "verdict": verdict,
        "evidence_refs": ["known.json"],
        "artifacts": [],
        "unresolved": [],
        "limitations": ["TEST_ENV_ONLY"],
    }
    raw_obj = {
        "is_error": False,
        "num_turns": turns,
        "modelUsage": {"deepseek-v4.1-flash": {"inputTokens": 100}},
        "usage": {
            "input_tokens": 7578,
            "cache_read_input_tokens": cache_read,
            "output_tokens": 365,
        },
        "result": json.dumps(result_payload),
    }
    raw_p = root / "raw.stdout.json"
    raw_p.write_text(json.dumps(raw_obj), encoding="utf-8")
    proof = L.build_lane_provider_proof(
        raw_p, root=root, slice_input=slice_input, raw_stdout_ref="raw.stdout.json")
    return root, slice_input, raw_p, proof


def _baseline() -> dict:
    return {
        "baseline_cached_read_per_call": L.AUDIT_CACHED_READ_BASELINE_PER_CALL,
        "source_ref": str(AUDIT_SRC.resolve()),
        "source_sha256": hashlib.sha256(AUDIT_SRC.read_bytes()).hexdigest(),
        "source_locator": "line 31: per-call cached re-read ~440k tokens",
    }


def test_provider_lane_measurement_requires_real_usage_and_pinned_baseline(tmp_path):
    root, slice_input, raw_p, proof = _provider_fixture(tmp_path)
    assert L.verify_lane_provider_proof(proof, root=root)["ok"] is True
    assert proof["observation"]["quality_pass"] is True
    assert proof["observation"]["fidelity_pass"] is True
    assert proof["observation"]["measurement_method"] == "PROVIDER_REPORTED_TOKEN_USAGE"
    assert proof["observation"]["cached_read_tokens"] == 4864
    obs = [{"lane_proof": proof}]
    baseline = _baseline()
    res = L.measure_cached_reread(obs, baseline_measurement=baseline, root=root)
    assert res["ok"] is True and res["meets_reduction_target"] is True
    assert res["measurement_source"] == "PROVIDER_REPORTED_USAGE_FROM_ACTUAL_LANE_OUTPUT"
    assert res["verified_provider_observations"] == 1
    assert res["candidate_cached_read_per_call"] == 4864 / 2
    # Baseline must be pinned to the cited 440k audit value, file and locator.
    for bad in (
        dict(baseline, baseline_cached_read_per_call=999999),
        dict(baseline, source_sha256="0" * 64),
        dict(baseline, source_locator="somewhere"),
        dict(baseline, source_ref=str((tmp_path / "other.md").resolve())),
    ):
        assert L.measure_cached_reread(
            obs, baseline_measurement=bad, root=root)["ok"] is False
    # Synthetic deterministic harness proof is never accepted as a measurement.
    synth = L.run_declared_lane_harness(slice_input, root=root, calls=2)["proof"]
    synth_res = L.measure_cached_reread(
        [{"lane_proof": synth}], baseline_measurement=baseline, root=root)
    assert synth_res["ok"] is False
    assert "SYNTHETIC_HARNESS_PROOF_NOT_ACCEPTED_AS_LANE_MEASUREMENT" in synth_res["errors"]
    # Caller-asserted check maps are forbidden.
    fake = [{"calls": 2, "cached_read_tokens": 1, "quality_pass": True,
             "fidelity_pass": True, "quality_checks": {"x": True},
             "fidelity_checks": {"x": True}}]
    fake_res = L.measure_cached_reread(fake, baseline_measurement=baseline, root=root)
    assert fake_res["ok"] is False and "CALLER_ASSERTED_CHECKS_FORBIDDEN" in fake_res["errors"]
    # Missing or tampered provider proof fails.
    assert "LANE_PROVIDER_EXECUTION_PROOF_REQUIRED" in L.measure_cached_reread(
        [{"calls": 2}], baseline_measurement=baseline, root=root)["errors"]
    tampered = json.loads(json.dumps(proof))
    tampered["observation"]["cached_read_tokens"] = 1
    tampered.pop("proof_digest")
    tampered["proof_digest"] = canonical_digest(tampered)
    tamper_res = L.measure_cached_reread(
        [{"lane_proof": tampered}], baseline_measurement=baseline, root=root)
    assert tamper_res["ok"] is False
    assert any("RECOMPUTE_MISMATCH" in e for e in tamper_res["errors"])
    # Actual lane output with a FAIL verdict fails quality/fidelity checks.
    root2, _si2, _raw2, proof2 = _provider_fixture(tmp_path / "failcase", verdict="FAIL")
    assert proof2["observation"]["quality_pass"] is False
    q_res = L.measure_cached_reread(
        [{"lane_proof": proof2}], baseline_measurement=baseline, root=root2)
    assert q_res["ok"] is False
    assert "QUALITY_REGRESSION_OR_UNMEASURED" in q_res["errors"]


def test_cli_catalog_covers_every_p2_command_with_real_examples_and_errors():
    for name, spec in cc.P2_COMMANDS.items():
        assert spec["summary"] and spec["usage"] and spec["example_argv"]
        assert "--help" not in spec["example_argv"]
        assert spec["errors"]
        for code in spec["errors"]:
            assert code in cc.ERROR_CATALOG
            entry = cc.ERROR_CATALOG[code]
            assert entry["reason"] and entry["repair"] and isinstance(entry["exit_code"], int)
    found = cc.find_example("tuned package")
    assert found["ok"] is True and found["command"] == "tuned-build"
    assert found["archaeology_turns"] == 0
    md = cc.render_markdown(["version", "r23", "p2"])
    for name in cc.P2_COMMANDS:
        assert f"### `{name}`" in md
    assert "aes version --help" in md and "ERROR_CATALOG" not in md
