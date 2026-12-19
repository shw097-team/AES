from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from blind_audit import audit_tree, sanitize_tree  # noqa: E402
from ceiling_gate import check_scores  # noqa: E402
from treatment_gate import check_case  # noqa: E402


def _ev(name: str, command: str = "", agent_id: str | None = None) -> dict:
    out = {"type": "tool", "name": name, "command": command}
    if agent_id:
        out["agent_id"] = agent_id
    return out


def _valid_ckrs_events() -> list[dict]:
    return [
        _ev("exec_command", "python ckrs.py research-bootstrap --out run"),
        _ev("goals__create_goal"),
        _ev("functions__update_plan"),
        _ev("multi_agent_v1__spawn_agent", agent_id="a1"),
        _ev("multi_agent_v1__spawn_agent", agent_id="a2"),
        _ev("exec_command",
            "python ckrs.py host-receipt-verify --phase activation --run-dir run"),
        _ev("exec_command", "python ckrs.py search-batch --run-dir run"),
        _ev("multi_agent_v1__wait_agent", agent_id="a1"),
        _ev("multi_agent_v1__close_agent", agent_id="a1"),
        _ev("multi_agent_v1__wait_agent", agent_id="a2"),
        _ev("multi_agent_v1__close_agent", agent_id="a2"),
        _ev("exec_command",
            "python ckrs.py host-receipt-verify --phase completion --run-dir run"),
        _ev("exec_command", "python ckrs.py research-closeout --run-dir run"),
    ]


def test_blind_audit_clean_and_forbidden(tmp_path):
    clean = tmp_path / "clean"
    (clean / "j1" / "CASE-01").mkdir(parents=True)
    (clean / "j1" / "CASE-01" / "answer.md").write_text(
        "Neutral answer with a locator.\n", encoding="utf-8")
    report = audit_tree(clean)
    assert report["ok"] is True
    assert report["file_count"] == 1
    assert len(report["tree_sha256"]) == 64

    dirty = tmp_path / "dirty"
    (dirty / ".ckrs-ledger").mkdir(parents=True)
    (dirty / ".ckrs-ledger" / "query.json").write_text("{}\n", encoding="utf-8")
    report = audit_tree(dirty)
    assert report["ok"] is False
    assert any(".ckrs-ledger" in f["path"] for f in report["findings"])

    marked = tmp_path / "marked"
    marked.mkdir()
    (marked / "answer.md").write_text("CKRS ran here.\n", encoding="utf-8")
    report = audit_tree(marked)
    assert report["ok"] is False
    assert any("marker" in f["reason"] for f in report["findings"])


def test_blind_sanitize_removes_artifacts_and_is_clean(tmp_path):
    src = tmp_path / "src"
    (src / "CASE-01" / ".ckrs-tmp").mkdir(parents=True)
    (src / "CASE-01" / "answer.md").write_text("neutral\n", encoding="utf-8")
    (src / "CASE-01" / ".ckrs-tmp" / "ledger.json").write_text(
        "{}\n", encoding="utf-8")
    (src / "CASE-01" / "query-ledger.json").write_text("{}\n", encoding="utf-8")
    dst = tmp_path / "judge_input"
    result = sanitize_tree(src, dst)
    assert result["ok"] is True
    assert dst.is_dir()
    assert (dst / "CASE-01" / "answer.md").is_file()
    assert not (dst / "CASE-01" / ".ckrs-tmp").exists()
    assert not (dst / "CASE-01" / "query-ledger.json").exists()
    assert audit_tree(dst)["ok"] is True


def test_treatment_gate_valid_and_invalid_order(tmp_path):
    valid = {"arm": "ckrs", "events": _valid_ckrs_events()}
    result = check_case(valid)
    assert result["ok"] is True
    assert result["status"] == "VALID_TREATMENT"
    assert result["checks"]["first_retrieval_index"] == 6

    bad = {"arm": "ckrs", "events": [
        e for e in _valid_ckrs_events()
        if "--phase activation" not in e.get("command", "")
    ]}
    result = check_case(bad)
    assert result["ok"] is False
    assert result["error_code"] == "INVALID_TREATMENT"
    assert "MISSING_ACTIVATION_VERIFY" in result["reasons"]

    swapped = {"arm": "ckrs", "events": list(_valid_ckrs_events())}
    ev = swapped["events"]
    ev[5], ev[6] = ev[6], ev[5]
    result = check_case(swapped)
    assert result["ok"] is False
    assert "ACTIVATION_AFTER_FIRST_RETRIEVAL" in result["reasons"]

    one_lane = {"arm": "ckrs", "events": [
        e for e in _valid_ckrs_events()
        if not (e.get("agent_id") == "a2")
    ]}
    result = check_case(one_lane)
    assert result["ok"] is False
    assert "LESS_THAN_TWO_SPAWNED_LANES" in result["reasons"]

    no_plan = {"arm": "ckrs", "events": [
        e for e in _valid_ckrs_events()
        if not (e.get("name") == "functions__update_plan")
    ]}
    result = check_case(no_plan)
    assert result["ok"] is True
    assert "PORTABLE_EXECPLAN_FALLBACK" in result["warnings"]


def test_treatment_gate_native_clean_and_contaminated():
    clean = {"arm": "native", "events": [
        _ev("exec_command", "python -c 'print(1)'"),
        _ev("functions__update_plan"),
    ]}
    assert check_case(clean)["ok"] is True
    dirty = {"arm": "native", "events": [
        _ev("exec_command", "python ckrs.py search --query x"),
    ]}
    result = check_case(dirty)
    assert result["ok"] is False
    assert "NATIVE_ARM_CKRS_ACTIVITY" in result["reasons"]

    bare = {"arm": "native", "events": [
        _ev("exec_command", "python tool.py host-receipt-verify --phase activation"),
    ]}
    assert check_case(bare)["ok"] is False


def test_treatment_gate_unknown_agent_and_exact_phase():
    events = _valid_ckrs_events()
    for ev in events:
        if (ev.get("agent_id") in ("a1", "a2")
                and ("wait" in ev.get("name", "")
                     or "close" in ev.get("name", ""))):
            ev["agent_id"] = "x" + ev["agent_id"]
    # spawn still uses a1/a2, wait/close use x-prefixed unknown ids
    result = check_case({"arm": "ckrs", "events": events})
    assert result["ok"] is False
    assert "WAIT_OR_CLOSE_FOR_UNSPAWNED_AGENT" in result["reasons"]

    events2 = _valid_ckrs_events()
    for ev in events2:
        if "host-receipt-verify --phase activation" in ev.get("command", ""):
            ev["command"] = (
                "python ckrs.py host-receipt-verify --phase completion "
                "--run-dir activation-old")
    result = check_case({"arm": "ckrs", "events": events2})
    assert result["ok"] is False
    assert "MISSING_ACTIVATION_VERIFY" in result["reasons"]


def test_ceiling_gate_pass_and_invalid(tmp_path):
    healthy = {"cases": [
        {"case_id": f"c{i}", "arm": "ckrs", "total": 24 + i}
        for i in range(4)
    ] + [
        {"case_id": f"c{i}", "arm": "native", "total": 23 + i}
        for i in range(4)
    ]}
    assert check_scores(healthy)["ok"] is True

    saturated = [{"case_id": f"c{i}", "arm": "ckrs", "total": 32}
                 for i in range(4)] + [
        {"case_id": f"c{i}", "arm": "native", "total": 31}
        for i in range(4)
    ]
    result = check_scores({"cases": saturated})
    assert result["ok"] is False
    assert result["error_code"] == "EVAL_INVALID_CEILING"
    assert any("CEILING_RATE" in r for r in result["reasons"])

    high_mean = {"cases": [
        {"case_id": f"c{i}", "arm": "ckrs", "total": 32 if i else 0}
        for i in range(4)
    ] + [
        {"case_id": f"c{i}", "arm": "native", "total": 20}
        for i in range(4)
    ]}
    # one perfect score is 25% ceiling and fails even before the mean check.
    result = check_scores(high_mean)
    assert result["ok"] is False

    malformed = {"cases": [
        {"case_id": "c1", "arm": "ckrs", "total": 32},
        {"case_id": "c2", "arm": "ckrs", "total": -100},
        {"case_id": "c1", "arm": "native", "total": 24},
        {"case_id": "c2", "arm": "native", "total": 25},
    ]}
    result = check_scores(malformed)
    assert result["ok"] is False
    assert any("TOTAL_OUT_OF_RANGE" in r for r in result["reasons"])

    mismatched = {"cases": [
        {"case_id": "c1", "arm": "ckrs", "total": 24},
        {"case_id": "c2", "arm": "ckrs", "total": 25},
        {"case_id": "c1", "arm": "native", "total": 24},
    ]}
    result = check_scores(mismatched)
    assert result["ok"] is False
    assert "CASE_COVERAGE_MISMATCH_BETWEEN_ARMS" in result["reasons"]

    nonfinite = {"cases": [
        {"case_id": "c1", "arm": "ckrs", "total": 32},
        {"case_id": "c2", "arm": "ckrs", "total": float("nan")},
        {"case_id": "c1", "arm": "native", "total": 24},
        {"case_id": "c2", "arm": "native", "total": 25},
    ]}
    result = check_scores(nonfinite)
    assert result["ok"] is False
    assert any("TOTAL_NON_FINITE" in r for r in result["reasons"])
