"""R2-P8 RCA Specialist runtime, oracle invariant, CKRS C08 boundary."""

import hashlib
import json
import tomllib
from pathlib import Path

import pytest

from pa_ases import rca
from pa_ases.cli import main as cli_main
from pa_ases.util import PaAsesError, canonical_json, sha256_file

ROOT = Path(__file__).resolve().parents[1]


def failure(tmp_path, *, oracle=None, **extra):
    data = {
        "failure_id": "FAIL-001",
        "digest": "a" * 64,
        "observed": {"exit": 1, "stdout": "fail"},
        "expected": {"exit": 1, "stdout": "ok"},
        "command": ["python", "-m", "demo", "--case", "X"],
        "raw": "logs/raw-FAIL-001.json",
        "exit": 1,
        "env": {"PYTHONUTF8": "1", "OS": "windows"},
        "oracle": oracle if oracle is not None else {"X": "ok"},
        "authority": "Owner approval TEST / candidate domain",
        "triage": "R2",
    }
    data.update(extra)
    return data


def verified_record(tmp_path, *, oracle=None):
    rec = rca.record_failure(failure(tmp_path, oracle=oracle))
    rca.add_hypothesis(rec, "配置旗標關閉造成 stdout 不符")
    rca.add_counter_evidence(rec, "同一配置在另一案例仍成功", refutes_hypothesis=False)
    rca.set_negative_control(rec, "未套用變更的基準執行", observed={"exit": 1, "stdout": "fail"})
    rca.run_discriminating_experiment(
        rec,
        hypothesis_id="H1",
        variable="config.enabled",
        control={"config.enabled": False},
        treatment={"config.enabled": True},
        observed={"exit": 1, "stdout": "ok"},
        expected={"exit": 1, "stdout": "ok"},
    )
    return rec


def test_record_requires_all_identity_evidence_fields():
    for field in rca.REQUIRED_RECORD_FIELDS:
        data = failure(Path("."))
        data.pop(field)
        with pytest.raises(PaAsesError) as exc:
            rca.record_failure(data)
        assert exc.value.code == "RCA_FIELD_MISSING", field


def test_record_requires_valid_triage_and_boundary():
    data = failure(Path("."))
    data.pop("triage")
    with pytest.raises(PaAsesError) as exc:
        rca.record_failure(data)
    assert exc.value.code == "RCA_TRIAGE_REQUIRED"
    bad = failure(Path("."), triage="R9")
    with pytest.raises(PaAsesError) as exc2:
        rca.record_failure(bad)
    assert exc2.value.code == "RCA_TRIAGE_INVALID"
    for flag in ("mutate_oracle", "write_canonical", "new_workflow", "second_workflow"):
        with pytest.raises(PaAsesError) as exc3:
            rca.record_failure(failure(Path("."), **{flag: True}))
        assert exc3.value.code == "RCA_BOUNDARY_VIOLATION"


def test_record_fields_and_eight_responsibilities():
    rec = rca.record_failure(failure(Path("."), triage="R0"))
    for field in rca.REQUIRED_RECORD_FIELDS:
        assert field in rec
    assert rec["triage"] == "R0"
    assert set(rec["responsibilities"]) == {f"RCA-0{i}" for i in range(1, 9)}
    assert rec["status"] == rca.UNVERIFIED
    assert rec["oracle_digest_before"] == hashlib.sha256(
        canonical_json(rec["oracle"]).encode("utf-8")
    ).hexdigest()
    assert rec["canonical_written"] is False
    assert rec["second_workflow"] is False
    assert rec["oracle_mutated"] is False


def test_insufficient_evidence_stays_unverified():
    rec = rca.record_failure(failure(Path(".")))
    assert rec["status"] == rca.UNVERIFIED
    assert "RCA_HYPOTHESIS_MISSING" in rec["problems"]
    rca.add_hypothesis(rec, "某個假設")
    assert rec["status"] == rca.UNVERIFIED
    assert "RCA_NEGATIVE_CONTROL_MISSING" in rec["problems"]
    rca.add_counter_evidence(rec, "反證待查")
    rca.set_negative_control(rec, "基準")
    assert rec["status"] == rca.UNVERIFIED
    assert "RCA_EXPERIMENT_MISSING" in rec["problems"]


def test_full_evidence_verifies_and_handoff_is_minimal():
    rec = verified_record(Path("."))
    assert rec["status"] == rca.VERIFIED
    assert rec["problems"] == []
    handoff = rca.minimal_fix_handoff(
        rec,
        root_cause="config.enabled 未套用",
        fix_target="src/demo/config.py",
        minimal_delta={"file": "src/demo/config.py", "change": "套用 enabled 預設"},
        affected_cases=["CASE-X", "CASE-Y"],
        rollback="還原 config.py 至前版 commit",
        remaining_unknown=["host cache 失效時間未量測"],
    )
    assert handoff["kind"] == "RCA_HANDOFF"
    assert handoff["status"] == rca.VERIFIED
    assert handoff["affected_cases"] == ["CASE-X", "CASE-Y"]
    assert handoff["rollback"] == "還原 config.py 至前版 commit"
    assert handoff["remaining_unknown"]
    assert handoff["oracle_unchanged"] is True
    assert handoff["oracle_digest_before"] == handoff["oracle_digest_after"]
    assert handoff["boundaries"] == {
        "read_only_candidate": True, "oracle_modified": False,
        "canonical_written": False, "second_workflow": False,
    }
    assert len(handoff["handoff_digest"]) == 64


@pytest.mark.parametrize(
    "kwargs,code",
    [
        ({"changed_variables": ["a", "b"]}, "RCA_EXPERIMENT_MULTI_VARIABLE"),
        ({"discriminating": False}, "RCA_EXPERIMENT_NOT_DISCRIMINATING"),
    ],
)
def test_experiment_must_be_single_variable_and_discriminating(kwargs, code):
    rec = verified_record_minus_experiment()
    base = dict(
        hypothesis_id="H1", variable="a", control={"a": 0},
        treatment={"a": 1}, observed={"ok": 1}, expected={"ok": 1},
    )
    base.update(kwargs)
    with pytest.raises(PaAsesError) as exc:
        rca.run_discriminating_experiment(rec, **base)
    assert exc.value.code == code


def verified_record_minus_experiment():
    rec = rca.record_failure(failure(Path(".")))
    rca.add_hypothesis(rec, "H1 statement")
    rca.add_counter_evidence(rec, "counter")
    rca.set_negative_control(rec, "control")
    return rec


def test_refuting_experiment_or_counter_evidence_stays_unverified():
    rec = verified_record_minus_experiment()
    rca.run_discriminating_experiment(
        rec, hypothesis_id="H1", variable="a",
        control={"a": 0}, treatment={"a": 1},
        observed={"ok": 0}, expected={"ok": 1},
    )
    assert rec["status"] == rca.UNVERIFIED
    assert "RCA_EXPERIMENT_NOT_SUPPORTED" in rec["problems"]

    rec2 = verified_record_minus_experiment()
    rca.run_discriminating_experiment(
        rec2, hypothesis_id="H1", variable="a",
        control={"a": 0}, treatment={"a": 1},
        observed={"ok": 1}, expected={"ok": 1},
    )
    assert rec2["status"] == rca.VERIFIED
    rca.add_counter_evidence(rec2, "反證成立", refutes_hypothesis=True)
    assert rec2["status"] == rca.UNVERIFIED
    assert "RCA_COUNTER_EVIDENCE_REFUTES_HYPOTHESIS" in rec2["problems"]


def test_handoff_requires_affected_cases_rollback_and_remaining_unknown():
    rec = verified_record(Path("."))
    base = dict(root_cause="r", fix_target="f", minimal_delta="d",
                affected_cases=["C"], rollback="rb", remaining_unknown=[])
    for key, bad, code in [
        ("affected_cases", [], "RCA_AFFECTED_CASES_REQUIRED"),
        ("rollback", "", "RCA_ROLLBACK_REQUIRED"),
        ("remaining_unknown", None, "RCA_REMAINING_UNKNOWN_REQUIRED"),
    ]:
        kwargs = dict(base)
        kwargs[key] = bad
        with pytest.raises(PaAsesError) as exc:
            rca.minimal_fix_handoff(rec, **kwargs)
        assert exc.value.code == code


def test_oracle_file_digest_is_immutable_before_and_after(tmp_path):
    oracle_file = tmp_path / "oracle.json"
    oracle_bytes = json.dumps({"CASE-X": "ok"}, ensure_ascii=False).encode("utf-8")
    oracle_file.write_bytes(oracle_bytes)
    rec = rca.record_failure(failure(tmp_path, oracle=str(oracle_file)))
    assert rec["oracle_digest_before"] == hashlib.sha256(oracle_bytes).hexdigest()
    assert rec["oracle_ref"] == str(oracle_file.resolve())
    handoff = rca.minimal_fix_handoff(
        verified_record(tmp_path, oracle=str(oracle_file)),
        root_cause="r", fix_target="f", minimal_delta="d",
        affected_cases=["C"], rollback="rb", remaining_unknown=[],
    )
    assert handoff["oracle_unchanged"] is True
    assert oracle_file.read_bytes() == oracle_bytes

    # Recording is read-only, and a changed oracle is rejected at handoff.
    rec2 = rca.record_failure(failure(tmp_path, oracle=str(oracle_file)))
    oracle_file.write_bytes(oracle_bytes + b" ")
    with pytest.raises(PaAsesError) as exc:
        rca.minimal_fix_handoff(
            rec2, root_cause="r", fix_target="f", minimal_delta="d",
            affected_cases=["C"], rollback="rb", remaining_unknown=[],
        )
    assert exc.value.code == "RCA_ORACLE_MODIFIED"
    assert oracle_file.read_bytes() == oracle_bytes + b" "


def test_mutated_in_memory_oracle_is_detected():
    rec = verified_record(Path("."))
    rec["oracle"]["X"] = "tampered"
    with pytest.raises(PaAsesError) as exc:
        rca.minimal_fix_handoff(
            rec, root_cause="r", fix_target="f", minimal_delta="d",
            affected_cases=["C"], rollback="rb", remaining_unknown=[],
        )
    assert exc.value.code == "RCA_ORACLE_MODIFIED"


def test_ckrs_c08_material_is_read_only_and_never_changes_oracle(tmp_path):
    material = tmp_path / "c08-material.json"
    material.write_text(json.dumps({"run": "replay-1", "steps": ["a", "b"]}),
                        encoding="utf-8")
    before = sha256_file(material)
    rec = verified_record(tmp_path)
    rec = rca.attach_ckrs_c08(rec, str(material))
    assert rec["ckrs_c08"]["read_only"] is True
    assert rec["ckrs_c08"]["digest"] == before
    assert rec["ckrs_c08"]["mutates_oracle"] is False
    assert rec["ckrs_c08"]["writes_canonical"] is False
    assert rec["ckrs_c08"]["opens_second_workflow"] is False
    handoff = rca.minimal_fix_handoff(
        rec, root_cause="r", fix_target="f", minimal_delta="d",
        affected_cases=["C"], rollback="rb", remaining_unknown=[],
    )
    assert handoff["ckrs_c08"]["digest"] == before
    assert sha256_file(material) == before
    with pytest.raises(PaAsesError) as exc:
        rca.attach_ckrs_c08(rec, {"run": "x", "write_canonical": True})
    assert exc.value.code == "RCA_BOUNDARY_VIOLATION"


def test_rca_agent_toml_loads_and_declares_boundaries():
    path = ROOT / ".codex" / "agents" / "rca_investigator.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    assert data["name"] == "rca_investigator"
    assert data["description"].strip()
    text = data["developer_instructions"]
    for token in ("R0", "R1", "R2", "R3", "RCA-01", "RCA-08",
                  "唯讀", "oracle", "canonical", "workflow", "UNVERIFIED"):
        assert token in text


def test_rca_cli_record_and_handoff(tmp_path, capsys):
    oracle_file = tmp_path / "oracle.json"
    oracle_file.write_text('{"CASE-X": "ok"}', encoding="utf-8")
    data = failure(tmp_path, oracle=str(oracle_file), triage="R2")
    data.update({
        "hypothesis": "config.enabled 未套用",
        "counter_evidence": [{"evidence": "other case passes",
                              "refutes_hypothesis": False}],
        "negative_control": {"description": "baseline"},
        "experiment": {
            "hypothesis_id": "H1", "variable": "config.enabled",
            "changed_variables": ["config.enabled"], "single_variable": True,
            "discriminating": True, "control": {"config.enabled": False},
            "treatment": {"config.enabled": True},
            "observed": {"ok": 1}, "expected": {"ok": 1},
            "result": "SUPPORTED",
        },
    })
    inp = tmp_path / "failure.json"
    inp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    rec_path = tmp_path / "record.json"
    assert cli_main(["rca-record", "--input", str(inp),
                     "--out", str(rec_path)]) == 0
    record = json.loads(rec_path.read_text(encoding="utf-8"))
    assert record["status"] == "VERIFIED"
    fix = tmp_path / "fix.json"
    fix.write_text(json.dumps({
        "root_cause": "config.enabled 未套用",
        "fix_target": "src/demo/config.py",
        "minimal_delta": {"change": "enable"},
        "affected_cases": ["CASE-X"],
        "rollback": "restore commit",
        "remaining_unknown": [],
    }, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "handoff.json"
    assert cli_main(["rca-handoff", "--record", str(rec_path),
                     "--fix", str(fix), "--out", str(out)]) == 0
    handoff = json.loads(out.read_text(encoding="utf-8"))
    assert handoff["status"] == "VERIFIED"
    assert handoff["oracle_unchanged"] is True


def test_rca_cli_unverified_handoff_exits_nonzero_and_bad_input_exits_two(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"failure_id": "x"}), encoding="utf-8")
    assert cli_main(["rca-record", "--input", str(bad)]) == 2
    inp = tmp_path / "unverified.json"
    inp.write_text(json.dumps(failure(tmp_path), ensure_ascii=False), encoding="utf-8")
    rec_path = tmp_path / "rec.json"
    assert cli_main(["rca-record", "--input", str(inp),
                     "--out", str(rec_path)]) == 0
    fix = tmp_path / "fix.json"
    fix.write_text(json.dumps({
        "root_cause": "hypothesis", "fix_target": "unknown",
        "minimal_delta": "none", "affected_cases": ["CASE-X"],
        "rollback": "none", "remaining_unknown": ["root cause"],
    }), encoding="utf-8")
    out = tmp_path / "handoff.json"
    assert cli_main(["rca-handoff", "--record", str(rec_path),
                     "--fix", str(fix), "--out", str(out)]) == 1
    handoff = json.loads(out.read_text(encoding="utf-8"))
    assert handoff["status"] == "UNVERIFIED"
