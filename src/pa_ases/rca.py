"""RCA Specialist runtime: R0–R3 triage, eight duties, minimal fix handoff.

This module is a read-only investigator.  It records evidence, tests
hypotheses with single-variable discriminating experiments and emits a
handoff for Main to implement.  It never edits an oracle, never writes
canonical state and never opens a second workflow.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

from .util import (PaAsesError, canonical_json, now_iso, read_json,
                   sha256_bytes, sha256_file, write_json)

TRIAGE_LEVELS = ("R0", "R1", "R2", "R3")

RESPONSIBILITIES = {
    "RCA-01": "記錄 failure_id/digest/observed/expected/command/raw/exit/env/oracle/authority",
    "RCA-02": "分診 R0（已知錯誤／native log）→ R1（fresh triage）→ R2（重現與定位）→ R3（隔離雙向證據）",
    "RCA-03": "分離事實、假設、反證並保留 negative control",
    "RCA-04": "設計單一變因 discriminating experiment",
    "RCA-05": "證據不足一律 UNVERIFIED；不得以相關性推因",
    "RCA-06": "spec/runner/host/permission 問題路由到相應授權域，不硬改產品",
    "RCA-07": "輸出最小 fix handoff（affected cases/rollback/remaining unknown）",
    "RCA-08": "接 CKRS technical-investigation C08 可重放材料；唯讀、不改 oracle、不寫 canonical、不開第二 workflow",
}

REQUIRED_RECORD_FIELDS = (
    "failure_id", "digest", "observed", "expected", "command", "raw",
    "exit", "env", "oracle", "authority",
)

FORBIDDEN_BOUNDARY_FLAGS = {
    "mutate_oracle", "change_oracle", "oracle_mutated",
    "write_canonical", "canonical_write", "canonical_written",
    "new_workflow", "second_workflow", "open_second_workflow",
    "open_workflow",
}

UNVERIFIED = "UNVERIFIED"
VERIFIED = "VERIFIED"


def _is_file_path(value) -> bool:
    if not isinstance(value, (str, Path)):
        return False
    try:
        return Path(value).is_file()
    except OSError:
        return False


def oracle_digest(oracle) -> str:
    """Digest an oracle value or a file without ever modifying it."""
    if _is_file_path(oracle):
        return sha256_file(Path(oracle))
    return sha256_bytes(canonical_json(oracle).encode("utf-8"))


def _oracle_binding(oracle) -> tuple[str, str | None]:
    if _is_file_path(oracle):
        ref = str(Path(oracle).resolve())
        return sha256_file(Path(ref)), ref
    return oracle_digest(oracle), None


def _check_boundary_flags(value, *, context: str = "record") -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).strip().lower() in FORBIDDEN_BOUNDARY_FLAGS and item:
                raise PaAsesError(
                    "RCA_BOUNDARY_VIOLATION",
                    f"{context} 禁止 {key}；RCA 不改 oracle、不寫 canonical、不開第二 workflow",
                )
            _check_boundary_flags(item, context=context)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _check_boundary_flags(item, context=context)


def _require_nonempty(value, code: str, message: str):
    if value is None:
        raise PaAsesError(code, message)
    if isinstance(value, str) and not value.strip():
        raise PaAsesError(code, message)
    if isinstance(value, (list, tuple, dict)) and not value:
        raise PaAsesError(code, message)
    return value


def _as_evidence_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return [deepcopy(v) for v in value]
    return [deepcopy(value)]


def _normalize_hypotheses(value) -> list[dict]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    out = []
    for index, item in enumerate(items, 1):
        if isinstance(item, dict):
            entry = deepcopy(item)
            entry.setdefault("id", f"H{index}")
            entry.setdefault("statement", str(entry.get("text") or ""))
            entry.setdefault("status", "OPEN")
        else:
            entry = {"id": f"H{index}", "statement": str(item), "status": "OPEN"}
        if not str(entry.get("statement") or "").strip():
            raise PaAsesError("RCA_HYPOTHESIS_REQUIRED",
                              "hypothesis 需要非空 statement")
        out.append(entry)
    return out


def _normalize_ckrs(material) -> dict | None:
    if material is None:
        return None
    if isinstance(material, (str, Path)):
        path = Path(material)
        if not path.is_file():
            raise PaAsesError("RCA_CKRS_MATERIAL_MISSING",
                              f"CKRS C08 材料不存在：{path}")
        return {
            "provider": "ckrs.technical-investigation.C08",
            "read_only": True,
            "source_ref": str(path.resolve()),
            "digest": sha256_file(path),
            "mutates_oracle": False,
            "writes_canonical": False,
            "opens_second_workflow": False,
        }
    if not isinstance(material, dict):
        raise PaAsesError("RCA_CKRS_MATERIAL_INVALID",
                          "CKRS C08 材料必須是物件或檔名")
    _check_boundary_flags(material, context="ckrs_c08")
    payload = deepcopy(material)
    return {
        "provider": str(payload.get("provider")
                        or "ckrs.technical-investigation.C08"),
        "read_only": True,
        "digest": sha256_bytes(canonical_json(payload).encode("utf-8")),
        "material": payload,
        "mutates_oracle": False,
        "writes_canonical": False,
        "opens_second_workflow": False,
    }


def _current_oracle_digest(record: dict) -> str:
    ref = record.get("oracle_ref")
    if ref:
        path = Path(ref)
        if not path.is_file():
            raise PaAsesError("RCA_ORACLE_MODIFIED",
                              f"oracle 檔不存在或遭移動：{ref}")
        return sha256_file(path)
    return oracle_digest(record.get("oracle"))


def verify_oracle_unchanged(record: dict, *, raise_on_change: bool = True) -> dict:
    """Compare the recorded oracle digest with the current oracle."""
    before = (record or {}).get("oracle_digest_before")
    if not before:
        raise PaAsesError("RCA_ORACLE_DIGEST_MISSING",
                          "RCA record 缺少 oracle_digest_before")
    try:
        after = _current_oracle_digest(record)
    except PaAsesError as exc:
        if raise_on_change:
            raise
        return {"ok": False, "before": before, "after": None,
                "problem": exc.code, "oracle_ref": record.get("oracle_ref")}
    ok = after == before
    if not ok and raise_on_change:
        raise PaAsesError(
            "RCA_ORACLE_MODIFIED",
            f"oracle digest 改變：before={before} after={after}",
        )
    return {
        "ok": ok,
        "before": before,
        "after": after,
        "oracle_ref": record.get("oracle_ref"),
    }


def _validate_required(data: dict) -> None:
    for field in REQUIRED_RECORD_FIELDS:
        if field not in data:
            raise PaAsesError("RCA_FIELD_MISSING",
                              f"RCA record 缺少必要欄位：{field}")
        value = data.get(field)
        if value is None:
            raise PaAsesError("RCA_FIELD_MISSING",
                              f"RCA record 欄位為空：{field}")
    for field in ("failure_id", "digest"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise PaAsesError("RCA_FIELD_INVALID",
                              f"{field} 必須是非空文字")
    for field in ("observed", "expected"):
        value = data.get(field)
        if isinstance(value, str) and not value.strip():
            raise PaAsesError("RCA_FIELD_INVALID",
                              f"{field} 不可為空")
    command = data.get("command")
    if isinstance(command, str) and not command.strip():
        raise PaAsesError("RCA_FIELD_INVALID", "command 不可為空")
    if isinstance(command, (list, tuple)) and not command:
        raise PaAsesError("RCA_FIELD_INVALID", "command 不可為空")
    raw = data.get("raw")
    if isinstance(raw, str) and not raw.strip():
        raise PaAsesError("RCA_FIELD_INVALID", "raw 不可為空")
    env = data.get("env")
    if isinstance(env, (str, dict)) and not env:
        raise PaAsesError("RCA_FIELD_INVALID", "env 不可為空")
    oracle = data.get("oracle")
    if (isinstance(oracle, (str, dict, list, tuple)) and not oracle):
        raise PaAsesError("RCA_FIELD_INVALID", "oracle 不可為空")
    authority = data.get("authority")
    if isinstance(authority, (str, dict, list)) and not authority:
        raise PaAsesError("RCA_FIELD_INVALID", "authority 不可為空")
    exit_value = data.get("exit")
    if isinstance(exit_value, bool):
        raise PaAsesError("RCA_FIELD_INVALID", "exit 不可為 bool")


def record_failure(data: dict, *, ckrs_c08=None) -> dict:
    """Create an RCA record with all required identity and evidence fields."""
    if not isinstance(data, dict):
        raise PaAsesError("RCA_RECORD_INVALID", "RCA 輸入必須是物件")
    _check_boundary_flags(data, context="record")
    _validate_required(data)
    triage = data.get("triage")
    if triage is None:
        raise PaAsesError("RCA_TRIAGE_REQUIRED",
                          "RCA record 需要 R0/R1/R2/R3 分診")
    if triage not in TRIAGE_LEVELS:
        raise PaAsesError("RCA_TRIAGE_INVALID",
                          f"未知 RCA triage：{triage!r}")
    od, ref = _oracle_binding(data.get("oracle"))
    material = ckrs_c08 if ckrs_c08 is not None else data.get("ckrs_c08")
    ckrs = _normalize_ckrs(material)
    record = {
        "schema_version": 1,
        "kind": "RCA_RECORD",
        "recorded_at": now_iso(),
        "failure_id": data["failure_id"].strip(),
        "digest": data["digest"].strip(),
        "observed": deepcopy(data.get("observed")),
        "expected": deepcopy(data.get("expected")),
        "command": deepcopy(data.get("command")),
        "raw": deepcopy(data.get("raw")),
        "exit": data.get("exit"),
        "env": deepcopy(data.get("env")),
        "oracle": deepcopy(data.get("oracle")),
        "oracle_digest_before": od,
        "oracle_ref": ref,
        "authority": deepcopy(data.get("authority")),
        "triage": triage,
        "responsibilities": dict(RESPONSIBILITIES),
        "facts": _as_evidence_list(data.get("facts")),
        "hypotheses": _normalize_hypotheses(
            data.get("hypotheses") if data.get("hypotheses") is not None
            else data.get("hypothesis")
        ),
        "counter_evidence": _as_evidence_list(data.get("counter_evidence")),
        "negative_control": deepcopy(data.get("negative_control")),
        "experiment": deepcopy(data.get("experiment")),
        "ckrs_c08": ckrs,
        "canonical_written": False,
        "second_workflow": False,
        "oracle_mutated": False,
        "status": UNVERIFIED,
        "problems": [],
    }
    if isinstance(record.get("experiment"), dict):
        # Normalize a caller-supplied experiment through the same gate.
        exp = record["experiment"]
        if exp.get("single_variable") is False:
            raise PaAsesError("RCA_EXPERIMENT_MULTI_VARIABLE",
                              "discriminating experiment 必須是單一變因")
        changed = exp.get("changed_variables")
        if changed is not None and (not isinstance(changed, list)
                                    or len(changed) != 1):
            raise PaAsesError("RCA_EXPERIMENT_MULTI_VARIABLE",
                              "discriminating experiment 只可改變一個變因")
    return refresh_status(record)


def add_hypothesis(record: dict, statement: str, *, hypothesis_id: str | None = None,
                   **fields) -> dict:
    if not isinstance(statement, str) or not statement.strip():
        raise PaAsesError("RCA_HYPOTHESIS_REQUIRED",
                          "hypothesis 需要非空 statement")
    hid = hypothesis_id or f"H{len(record.get('hypotheses') or []) + 1}"
    if any(h.get("id") == hid for h in record.get("hypotheses") or []):
        raise PaAsesError("RCA_HYPOTHESIS_DUPLICATE", f"hypothesis id 重複：{hid}")
    entry = {"id": hid, "statement": statement.strip(), "status": "OPEN"}
    entry.update(fields)
    record.setdefault("hypotheses", []).append(entry)
    return refresh_status(record)


def add_counter_evidence(record: dict, evidence, *,
                         refutes_hypothesis: bool = False) -> dict:
    if evidence is None or (isinstance(evidence, str) and not evidence.strip()):
        raise PaAsesError("RCA_COUNTER_EVIDENCE_REQUIRED",
                          "反證需要非空證據")
    record.setdefault("counter_evidence", []).append({
        "evidence": deepcopy(evidence),
        "refutes_hypothesis": bool(refutes_hypothesis),
        "recorded_at": now_iso(),
    })
    return refresh_status(record)


def set_negative_control(record: dict, control, *, observed=None) -> dict:
    if control is None or (isinstance(control, str) and not control.strip()):
        raise PaAsesError("RCA_NEGATIVE_CONTROL_REQUIRED",
                          "negative control 不可為空")
    if isinstance(control, dict):
        entry = deepcopy(control)
        if observed is not None:
            entry["observed"] = deepcopy(observed)
    else:
        entry = {"description": control, "observed": deepcopy(observed)}
    record["negative_control"] = entry
    return refresh_status(record)


def run_discriminating_experiment(
    record: dict, *, hypothesis_id: str, variable: str,
    control, treatment, observed, expected,
    changed_variables=None, result: str | None = None,
    discriminating: bool = True,
) -> dict:
    """Record a single-variable discriminating experiment."""
    hid = _require_nonempty(hypothesis_id, "RCA_HYPOTHESIS_REQUIRED",
                            "experiment 需要 hypothesis_id")
    if not any(h.get("id") == hid for h in record.get("hypotheses") or []):
        raise PaAsesError("RCA_HYPOTHESIS_UNKNOWN",
                          f"experiment 指向未知 hypothesis：{hid}")
    variable = _require_nonempty(variable, "RCA_EXPERIMENT_VARIABLE_REQUIRED",
                                 "experiment 需要單一變因")
    if discriminating is not True:
        raise PaAsesError("RCA_EXPERIMENT_NOT_DISCRIMINATING",
                          "experiment 必須具 discriminating 設計")
    if changed_variables is None:
        changed_variables = [variable]
    if (not isinstance(changed_variables, (list, tuple))
            or len(changed_variables) != 1):
        raise PaAsesError("RCA_EXPERIMENT_MULTI_VARIABLE",
                          "experiment 只可改變一個變因")
    if str(changed_variables[0]) != variable:
        raise PaAsesError("RCA_EXPERIMENT_MULTI_VARIABLE",
                          "changed_variables 與宣告變因不一致")
    if control is None or treatment is None:
        raise PaAsesError("RCA_EXPERIMENT_CONTROL_REQUIRED",
                          "experiment 需要 control 與 treatment")
    if observed is None or expected is None:
        raise PaAsesError("RCA_EXPERIMENT_EVIDENCE_REQUIRED",
                          "experiment 需要 observed 與 expected")
    outcome = result
    if outcome is None:
        outcome = ("SUPPORTED"
                   if canonical_json(observed) == canonical_json(expected)
                   else "REFUTED")
    record["experiment"] = {
        "hypothesis_id": hid,
        "variable": variable,
        "changed_variables": [variable],
        "single_variable": True,
        "discriminating": True,
        "control": deepcopy(control),
        "treatment": deepcopy(treatment),
        "observed": deepcopy(observed),
        "expected": deepcopy(expected),
        "result": str(outcome).upper(),
        "recorded_at": now_iso(),
    }
    for hyp in record.get("hypotheses") or []:
        if hyp.get("id") == hid:
            hyp["status"] = ("SUPPORTED"
                             if record["experiment"]["result"] == "SUPPORTED"
                             else "REFUTED")
            hyp["experiment_outcome"] = record["experiment"]["result"]
    return refresh_status(record)


def attach_ckrs_c08(record: dict, material) -> dict:
    """Attach read-only CKRS C08 replay material to an existing record."""
    record["ckrs_c08"] = _normalize_ckrs(material)
    return refresh_status(record)


def refresh_status(record: dict) -> dict:
    """Recompute VERIFIED vs UNVERIFIED from the preserved evidence."""
    problems: list[str] = []
    if not isinstance(record, dict) or record.get("kind") != "RCA_RECORD":
        raise PaAsesError("RCA_RECORD_INVALID", "RCA record 格式不符")
    try:
        _validate_required(record)
    except PaAsesError as exc:
        problems.append(exc.code)
    if record.get("triage") not in TRIAGE_LEVELS:
        problems.append("RCA_TRIAGE_INVALID")
    if record.get("canonical_written") or record.get("second_workflow") \
            or record.get("oracle_mutated"):
        problems.append("RCA_BOUNDARY_VIOLATION")
    oracle_check = verify_oracle_unchanged(record, raise_on_change=False)
    if not oracle_check.get("ok"):
        problems.append(oracle_check.get("problem") or "RCA_ORACLE_MODIFIED")
    ckrs = record.get("ckrs_c08")
    if ckrs and (ckrs.get("mutates_oracle") or ckrs.get("writes_canonical")
                 or ckrs.get("opens_second_workflow")):
        problems.append("RCA_BOUNDARY_VIOLATION")

    hypotheses = record.get("hypotheses") or []
    if not hypotheses:
        problems.append("RCA_HYPOTHESIS_MISSING")
    elif not any(h.get("status") != "REFUTED" for h in hypotheses):
        problems.append("RCA_HYPOTHESIS_REFUTED")
    counter = record.get("counter_evidence") or []
    if not counter:
        problems.append("RCA_COUNTER_EVIDENCE_MISSING")
    elif any(item.get("refutes_hypothesis") for item in counter
             if isinstance(item, dict)):
        problems.append("RCA_COUNTER_EVIDENCE_REFUTES_HYPOTHESIS")
    if not record.get("negative_control"):
        problems.append("RCA_NEGATIVE_CONTROL_MISSING")
    exp = record.get("experiment")
    if not isinstance(exp, dict):
        problems.append("RCA_EXPERIMENT_MISSING")
    else:
        if exp.get("single_variable") is not True:
            problems.append("RCA_EXPERIMENT_NOT_SINGLE_VARIABLE")
        changed = exp.get("changed_variables")
        if not isinstance(changed, list) or len(changed) != 1:
            problems.append("RCA_EXPERIMENT_NOT_SINGLE_VARIABLE")
        if exp.get("discriminating") is not True:
            problems.append("RCA_EXPERIMENT_NOT_DISCRIMINATING")
        hid = exp.get("hypothesis_id")
        if hid not in {h.get("id") for h in hypotheses}:
            problems.append("RCA_EXPERIMENT_HYPOTHESIS_UNKNOWN")
        if str(exp.get("result") or "").upper() != "SUPPORTED":
            problems.append("RCA_EXPERIMENT_NOT_SUPPORTED")
    record["problems"] = sorted(set(problems))
    record["status"] = VERIFIED if not record["problems"] else UNVERIFIED
    record["verified"] = record["status"] == VERIFIED
    return record


def minimal_fix_handoff(
    record: dict, *, root_cause, fix_target, minimal_delta,
    affected_cases, rollback, remaining_unknown,
) -> dict:
    """Emit a minimal fix handoff; oracle must remain byte-identical."""
    if not isinstance(record, dict) or record.get("kind") != "RCA_RECORD":
        raise PaAsesError("RCA_RECORD_INVALID", "需要 RCA_RECORD 才能產生 handoff")
    _check_boundary_flags(record, context="record")
    before = record.get("oracle_digest_before")
    if not before:
        raise PaAsesError("RCA_ORACLE_DIGEST_MISSING",
                          "RCA record 缺少 oracle_digest_before")
    oracle_check = verify_oracle_unchanged(record, raise_on_change=True)
    root_cause = _require_nonempty(root_cause, "RCA_ROOT_CAUSE_REQUIRED",
                                   "handoff 需要 root_cause")
    fix_target = _require_nonempty(fix_target, "RCA_FIX_TARGET_REQUIRED",
                                   "handoff 需要 fix_target")
    minimal_delta = _require_nonempty(minimal_delta, "RCA_MINIMAL_DELTA_REQUIRED",
                                      "handoff 需要 minimal_delta")
    if not isinstance(affected_cases, list) or not affected_cases:
        raise PaAsesError("RCA_AFFECTED_CASES_REQUIRED",
                          "handoff 需要非空 affected_cases")
    if any(not isinstance(c, str) or not c.strip() for c in affected_cases):
        raise PaAsesError("RCA_AFFECTED_CASES_REQUIRED",
                          "affected_cases 必須是非空字串清單")
    rollback = _require_nonempty(rollback, "RCA_ROLLBACK_REQUIRED",
                                 "handoff 需要 rollback")
    if remaining_unknown is None:
        raise PaAsesError("RCA_REMAINING_UNKNOWN_REQUIRED",
                          "handoff 需要 remaining_unknown（可為空清單）")
    if isinstance(remaining_unknown, str):
        remaining_unknown = [remaining_unknown]
    if not isinstance(remaining_unknown, list):
        raise PaAsesError("RCA_REMAINING_UNKNOWN_REQUIRED",
                          "remaining_unknown 必須是陣列")
    refresh_status(record)
    handoff = {
        "schema_version": 1,
        "kind": "RCA_HANDOFF",
        "created_at": now_iso(),
        "failure_id": record["failure_id"],
        "failure_digest": record["digest"],
        "triage": record["triage"],
        "status": record["status"],
        "problems": list(record.get("problems") or []),
        "root_cause": root_cause,
        "fix_target": fix_target,
        "minimal_delta": deepcopy(minimal_delta),
        "affected_cases": list(affected_cases),
        "rollback": deepcopy(rollback),
        "remaining_unknown": list(remaining_unknown),
        "oracle_digest_before": before,
        "oracle_digest_after": oracle_check["after"],
        "oracle_unchanged": oracle_check["ok"],
        "oracle_ref": record.get("oracle_ref"),
        "hypotheses": deepcopy(record.get("hypotheses") or []),
        "counter_evidence": deepcopy(record.get("counter_evidence") or []),
        "negative_control": deepcopy(record.get("negative_control")),
        "discriminating_experiment": deepcopy(record.get("experiment")),
        "ckrs_c08": deepcopy(record.get("ckrs_c08")),
        "responsibilities": dict(RESPONSIBILITIES),
        "evidence": {
            "observed": deepcopy(record.get("observed")),
            "expected": deepcopy(record.get("expected")),
            "command": deepcopy(record.get("command")),
            "raw": deepcopy(record.get("raw")),
            "exit": record.get("exit"),
            "env": deepcopy(record.get("env")),
            "authority": deepcopy(record.get("authority")),
        },
        "boundaries": {
            "read_only_candidate": True,
            "oracle_modified": False,
            "canonical_written": False,
            "second_workflow": False,
        },
    }
    handoff["handoff_digest"] = sha256_bytes(
        canonical_json(handoff).encode("utf-8")
    )
    return handoff


def write_record(path: Path, record: dict) -> Path:
    write_json(Path(path), record)
    return Path(path)


def write_handoff(path: Path, handoff: dict) -> Path:
    write_json(Path(path), handoff)
    return Path(path)

