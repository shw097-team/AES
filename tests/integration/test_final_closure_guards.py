from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest


PRODUCT = Path(__file__).resolve().parents[2]
VALIDATOR_PATH = PRODUCT / "delivery" / "ckrs_exact_set.py"


def _load_validator():
    spec = importlib.util.spec_from_file_location(
        "ckrs_final_closure_guard_validator", VALIDATOR_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write_rollout(path: Path, *, final_phase: bool, structured_exit: bool) -> None:
    events = [
        {"timestamp": "2026-12-16T00:00:00Z", "type": "session_meta",
         "payload": {"id": "guard-session", "cli_version": "0.164.0",
                     "cwd": str(PRODUCT), "timestamp": "2026-12-16T00:00:00Z"}},
        {"timestamp": "2026-12-16T00:00:01Z", "type": "response_item",
         "payload": {"type": "function_call", "call_id": "call_1",
                     "name": "exec_command",
                     "arguments": "{\"cmd\":\"echo ok\"}"}},
        {"timestamp": "2026-12-16T00:00:02Z", "type": "response_item",
         "payload": {"type": "function_call_output", "call_id": "call_1",
                     "output": "ok" if structured_exit else "Process exited with code 0"}},
        {"timestamp": "2026-12-16T00:00:03Z", "type": "event_msg",
         "payload": {"type": "token_count",
                     "info": {"total_token_usage": {"total_tokens": 10}}}},
    ]
    if structured_exit:
        events.append({
            "timestamp": "2026-12-16T00:00:04Z", "type": "event_msg",
            "payload": {"type": "item_completed", "item": {
                "type": "CommandExecution", "id": "call_1",
                "status": "completed", "exit_code": 7}},
        })
    if final_phase:
        events.append({
            "timestamp": "2026-12-16T00:00:05Z", "type": "response_item",
            "payload": {"type": "message", "role": "assistant",
                        "phase": "final_answer", "status": "completed",
                        "content": [{"type": "output_text", "text": "done"}]},
        })
    events.append({
        "timestamp": "2026-12-16T00:00:06Z", "type": "event_msg",
        "payload": {"type": "task_complete", "last_agent_message": "done"},
    })
    path.write_text("\n".join(json.dumps(e) for e in events) + "\n",
                    encoding="utf-8")


def test_host_rollout_requires_final_answer_and_structured_exit(tmp_path):
    mod = _load_validator()
    no_final = tmp_path / "no-final.jsonl"
    _write_rollout(no_final, final_phase=False, structured_exit=False)
    parsed = mod._parse_host_rollout(no_final, "guard-no-final")
    assert parsed["completed"] is False
    assert not parsed["final_answer"]

    structured = tmp_path / "structured.jsonl"
    _write_rollout(structured, final_phase=True, structured_exit=True)
    parsed = mod._parse_host_rollout(structured, "guard-structured")
    assert parsed["completed"] is True
    assert parsed["final_answer"] == "done"
    assert parsed["tools"][0]["exit_code"] == 7


def test_validate_records_requires_measured_subject_exit(tmp_path):
    mod = _load_validator()
    out = tmp_path / "out"
    (out / "raw").mkdir(parents=True)
    raw = out / "raw" / "case.txt"
    raw.write_text("observed-case\n", encoding="utf-8")
    exit_file = out / "raw" / "case.exit.txt"
    exit_file.write_text("0\n", encoding="utf-8")
    refs = ["raw/case.txt", "raw/case.exit.txt"]
    hashes = {
        ref: hashlib.sha256((out / ref).read_bytes()).hexdigest()
        for ref in refs
    }
    record = {
        "case_id": "CKRS-01-P",
        "requirement_id": "REQ-CKRS-01",
        "kind": "POS",
        "expected": "expected-case",
        "observed": {"different": "structured-observation"},
        "verdict": "PASS",
        "error": None,
        "subject_exit": 0,
        "last_cli_exit": 0,
        "harness_exit": 0,
        "host": "Work/Codex",
        "version": "0.2.1",
        "subject_digest": "subject",
        "raw_refs": refs,
        "raw_hashes": hashes,
        "skipped": False,
        "echo_only": False,
    }
    errors = mod._validate_records(
        [record], ["CKRS-01-P"], "subject", "Work/Codex",
        {"CKRS-01-P": "expected-case"}, str(out), version="0.2.1")
    assert any(e.startswith("SUBJECT_EXIT_MEASUREMENT_MISSING") for e in errors)

    record.update({
        "subject_exit_source": "measured_process_exit",
        "subject_exit_raw_ref": "raw/case.exit.txt",
        "measured_exits": [{"ref": "raw/case.exit.txt", "label": "subject",
                            "exit_code": 0}],
    })
    errors = mod._validate_records(
        [record], ["CKRS-01-P"], "subject", "Work/Codex",
        {"CKRS-01-P": "expected-case"}, str(out), version="0.2.1")
    assert errors == []
