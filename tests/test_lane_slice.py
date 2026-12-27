"""WP-04D lane task slice and compact return contract."""
import pytest

from aes.r21 import evaluation as ev
from aes.r21.common import R21Error, sha256_file, verify_seal, write_json


def _base_slice(**over):
    kwargs = dict(
        objective="implement WP-04D",
        scope=["AES/src/aes/r21/evaluation.py"],
        known_sources=[{"path": "ARCHITECTURE_CONTRACT.md", "sha256": "a" * 64}],
        acceptance_digest="b" * 64,
        intent="keep fidelity and constraints",
        constraints=["no full context fork", "all locators resolve"],
        output_schema={"verdict": "enum", "evidence_refs": "list", "artifacts": "list",
                       "unresolved": "list", "limitations": "list"},
        required_schemas=["tool", "security"],
        full_context="FULL-CONTEXT-" * 500,
    )
    kwargs.update(over)
    return ev.build_lane_slice(**kwargs)


def _return_fixture(tmp_path):
    art = tmp_path / "artifact.json"
    art.write_text('{"ok": true}', encoding="utf-8")
    evi = tmp_path / "evidence.txt"
    evi.write_text("evidence body", encoding="utf-8")
    payload = {
        "verdict": "PASS",
        "evidence_refs": ["evidence.txt"],
        "artifacts": [{"path": "artifact.json", "digest": sha256_file(art)}],
        "unresolved": [],
        "limitations": ["local TEST_ENV_ONLY"],
    }
    return payload, art, evi


def test_wp_wp_04d(tmp_path):
    # slice carries intent/constraints/acceptance digest and never forks all context
    sl = _base_slice()
    assert sl["acceptance_digest"] == "b" * 64
    assert sl["intent"] and sl["constraints"]
    assert sl["default_full_context_fork"] is False
    assert "FULL-CONTEXT-" not in str(sl)
    assert sl["dropped_full_context_bytes"] == len("FULL-CONTEXT-" * 500)
    assert sl["required_schemas"] == ["tool", "security"]
    assert sl["lane_input_bytes"] < len("FULL-CONTEXT-" * 500)
    # missing intent/constraints/acceptance digest is rejected
    for bad in ({"acceptance_digest": "not-hex"}, {"intent": ""}, {"constraints": []}):
        with pytest.raises(R21Error):
            _base_slice(**bad)

    # compact return schema validates and locators resolve
    payload, art, evi = _return_fixture(tmp_path)
    result = ev.validate_lane_return(payload, root=tmp_path)
    assert result["ok"] is True
    assert len(result["resolved"]) == 2
    # unknown field (e.g. long narrative) rejected
    with pytest.raises(R21Error) as exc:
        ev.validate_lane_return(dict(payload, long_report="x" * 100), root=tmp_path)
    assert exc.value.code == "RETURN_SCHEMA_INVALID"
    # oversized return rejected
    with pytest.raises(R21Error) as exc:
        ev.validate_lane_return(dict(payload, limitations=["x" * 9000]), root=tmp_path)
    assert exc.value.code == "RETURN_TOO_LARGE"
    # missing locator unresolved
    with pytest.raises(R21Error) as exc:
        ev.validate_lane_return(dict(payload, evidence_refs=["missing.txt"]), root=tmp_path)
    assert exc.value.code == "LOCATOR_UNRESOLVED"
    # artifact tamper/mismatch fails
    art.write_text('{"ok": false}', encoding="utf-8")
    with pytest.raises(R21Error) as exc:
        ev.validate_lane_return(payload, root=tmp_path)
    assert exc.value.code == "LOCATOR_HASH_MISMATCH"

    # compaction record explains kept/dropped facts
    record = ev.make_compaction_record(
        kept=[{"fact": "acceptance digest", "why": "fidelity required"}],
        dropped=[{"fact": "full transcript", "reason": "not needed for task slice"}],
        merged=[{"fact": "duplicate source refs", "into": "known_sources"}],
        summary="dropped only non-required transcript",
    )
    assert record["counts"]["kept"] == 1 and record["counts"]["dropped"] == 1
    assert record["dropped"][0]["reason"]
    verify_seal(record)
    with pytest.raises(R21Error):
        ev.make_compaction_record(kept=[], dropped=[{"fact": "x"}])

    # pilot compares total input tokens, wall, calls, quality vs baseline
    base = [
        {"input_tokens": 1000, "cached_read_tokens": 100, "wall_s": 10.0, "calls": 4,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 9000, "return_bytes": 800},
        {"input_tokens": 2000, "cached_read_tokens": 200, "wall_s": 20.0, "calls": 6,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 18000, "return_bytes": 1200},
    ]
    cand = [
        {"input_tokens": 600, "cached_read_tokens": 60, "wall_s": 6.0, "calls": 2,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 3000, "return_bytes": 500},
        {"input_tokens": 900, "cached_read_tokens": 90, "wall_s": 9.0, "calls": 3,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 4500, "return_bytes": 600},
    ]
    pilot = ev.pilot_compare(base, cand)
    assert pilot["compaction_accepted"] is True
    assert pilot["baseline"]["total_input_tokens"] == 3000
    assert pilot["candidate"]["total_input_tokens"] == 1500
    assert pilot["metrics"]["total_input_tokens_delta"] == -1500
    for key in ("per_call_cached_read", "lane_input_bytes", "lane_return_bytes",
                "fidelity_regression_rate"):
        assert key in pilot["metrics"] and pilot["metrics"][key] is not None
    assert pilot["candidate"]["quality_rate"] == 1.0

    # cached-token reduction rejected if fidelity or quality regresses
    fidelity_bad = [dict(cand[0], fidelity_pass=False), cand[1]]
    rejected = ev.pilot_compare(base, fidelity_bad)
    assert rejected["compaction_accepted"] is False
    assert rejected["compaction_reason"] == "FIDELITY_REGRESSION_REJECTED"
    assert rejected["metrics"]["fidelity_regression_rate"] == 0.5
    quality_bad = [dict(cand[0], quality_pass=False), cand[1]]
    q_rejected = ev.pilot_compare(base, quality_bad)
    assert q_rejected["compaction_accepted"] is False
    assert q_rejected["compaction_reason"] == "QUALITY_REGRESSION_REJECTED"
    write_json(tmp_path / "pilot.json", pilot)


def test_ac_aes_408(tmp_path):
    sl = _base_slice()
    assert sl["acceptance_digest"] == "b" * 64
    assert sl["intent"] and sl["constraints"] and sl["output_schema"]
    assert sl["lane_input_bytes"] > 0

    # all lane outputs conform to return schema and locators resolve
    payload, art, evi = _return_fixture(tmp_path)
    result = ev.validate_lane_return(payload, root=tmp_path)
    assert result["ok"] is True
    assert payload["verdict"] == "PASS"
    assert all(isinstance(x, str) for x in payload["evidence_refs"])
    # missing required field or wrong type rejected
    with pytest.raises(R21Error):
        ev.validate_lane_return({k: v for k, v in payload.items() if k != "unresolved"},
                                root=tmp_path)
    with pytest.raises(R21Error):
        ev.validate_lane_return(dict(payload, verdict="MAYBE"), root=tmp_path)
    with pytest.raises(R21Error):
        ev.validate_lane_return(dict(payload, artifacts=[{"path": "artifact.json",
                                                          "digest": "0" * 64}]),
                                root=tmp_path)

    # compaction record explains kept/dropped facts
    record = ev.make_compaction_record(
        kept=[{"fact": "intent", "why": "fidelity"}, {"fact": "acceptance digest", "why": "gate"}],
        dropped=[{"fact": "raw session log", "reason": "digest reference suffices"}],
        summary="compacted with explicit kept/dropped",
    )
    assert record["counts"] == {"kept": 2, "dropped": 1, "merged": 0}
    assert record["dropped"][0]["reason"] == "digest reference suffices"
    assert record["digest"]

    # pilot compares total input tokens, wall, calls, quality against baseline
    baseline = [
        {"input_tokens": 1200, "cached_read_tokens": 120, "wall_s": 12.0, "calls": 4,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 8000, "return_bytes": 900},
    ]
    candidate = [
        {"input_tokens": 500, "cached_read_tokens": 50, "wall_s": 5.0, "calls": 2,
         "quality_pass": True, "fidelity_pass": True, "input_bytes": 2500, "return_bytes": 500},
    ]
    pilot = ev.pilot_compare(baseline, candidate)
    assert pilot["metrics"]["total_input_tokens_delta"] == -700
    assert pilot["metrics"]["wall_s_delta"] == -7.0
    assert pilot["metrics"]["calls_delta"] == -2
    assert pilot["metrics"]["quality_delta"] == 0.0
    assert pilot["compaction_accepted"] is True
    assert pilot["metrics"]["per_call_cached_read"] == 25.0
    assert pilot["metrics"]["lane_input_bytes"] == 2500
    assert pilot["metrics"]["lane_return_bytes"] == 500
    assert pilot["metrics"]["fidelity_regression_rate"] == 0.0
    # missing measurement stays null, never fabricated
    sparse = [{"input_tokens": 10, "calls": 1, "quality_pass": True}]
    sparse_pilot = ev.pilot_compare(sparse, sparse)
    assert sparse_pilot["metrics"]["lane_return_bytes"] == 0
    assert sparse_pilot["metrics"]["fidelity_regression_rate"] is None
    assert sparse_pilot["compaction_accepted"] is False
