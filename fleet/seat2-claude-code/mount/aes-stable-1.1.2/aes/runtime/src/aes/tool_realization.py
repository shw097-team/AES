"""TRC — Tool Realization Contract projection (AMBP r9, REQ-AES-052/053).

SBB stays side-effect free: it only selects.  TRC turns each Selected /
required tool into a named obligation that the existing DAG must satisfy
before its consumers can be accepted.  This module performs pure structural
projection/validation; installation itself belongs to FDE Execute under an
ExecutionGrant.
"""


from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from .orchestration import AESError

POLICIES = ("REQUIRED_BOOTSTRAP", "BEFORE_USE", "CONDITIONAL_JIT",
            "OPTIONAL", "NATIVE_PROVIDED", "METHOD_ONLY", "EXTERNAL_HOLD")
STATES = ("RESOLVED", "INSTALLED", "WIRED", "QUALIFIED", "INTEGRATED", "ACTIVE", "CONSUMED")
OBLIGATION_FIELDS = (
    "tool_id", "source_requirement", "selected_version", "selection",
    "realization_policy", "target_environment", "install_provider",
    "install_task_id", "required_before", "consumer_tasks",
    "qualification_command", "capability_probe", "authorization_ref",
    "fallback_policy", "rollback_ref",
)
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


def normalize_obligation(spec: dict) -> dict:
    if not isinstance(spec, dict):
        raise AESError("TOOL_OBLIGATION_INVALID", "tool spec 必須是物件")
    out = {k: spec.get(k) for k in OBLIGATION_FIELDS}
    out["selection"] = out.get("selection") or "CANDIDATE"
    out["realization_policy"] = out.get("realization_policy") or "BEFORE_USE"
    out["required_before"] = list(out.get("required_before") or [])
    out["consumer_tasks"] = list(out.get("consumer_tasks") or [])
    out["qualification_command"] = list(out.get("qualification_command") or [])
    out["capability_probe"] = list(out.get("capability_probe") or [])
    return out


def validate_obligation(ob: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(ob, dict):
        return ["TOOL_OBLIGATION_NOT_OBJECT"]
    for key in OBLIGATION_FIELDS:
        if key not in ob:
            errors.append(f"TOOL_FIELD_MISSING:{key}")
    for key in ("tool_id", "source_requirement", "target_environment", "install_provider"):
        if not isinstance(ob.get(key), str) or not str(ob.get(key)).strip():
            errors.append(f"TOOL_FIELD_EMPTY:{key}")
    if ob.get("realization_policy") not in POLICIES:
        errors.append("TOOL_POLICY_INVALID")
    if not ob.get("consumer_tasks") or not isinstance(ob.get("consumer_tasks"), list):
        errors.append("TOOL_ORPHAN_NO_CONSUMER")
    for key in ("required_before", "consumer_tasks"):
        val = ob.get(key)
        if not isinstance(val, list) or any(not isinstance(v, str) or not v.strip() for v in val):
            errors.append(f"TOOL_TASK_LIST_INVALID:{key}")
    ver = ob.get("selected_version")
    required_policy = ob.get("realization_policy") in ("REQUIRED_BOOTSTRAP", "BEFORE_USE",
                                                       "CONDITIONAL_JIT")
    if required_policy:
        if ob.get("selection") not in ("Selected", "SELECTED"):
            errors.append("TOOL_SELECTION_INVALID")
        if not (isinstance(ver, str) and SEMVER_RE.match(ver)):
            errors.append("TOOL_VERSION_INVALID")
        for key in ("install_task_id", "authorization_ref", "fallback_policy", "rollback_ref"):
            if not isinstance(ob.get(key), str) or not str(ob.get(key)).strip():
                errors.append(f"TOOL_REQUIRED_FIELD_EMPTY:{key}")
        for key in ("qualification_command", "capability_probe", "required_before"):
            if not isinstance(ob.get(key), list) or not ob.get(key):
                errors.append(f"TOOL_REQUIRED_FIELD_EMPTY:{key}")
    elif ver is not None and ver != "UNRESOLVED" and not (
            isinstance(ver, str) and SEMVER_RE.match(ver)):
        errors.append("TOOL_VERSION_INVALID")
    return sorted(set(errors))


def project_obligations(specs: list[dict], tasks: dict[str, dict]) -> dict:
    """Project tool obligations and check each consumer task's hard deadline."""
    errors: list[str] = []
    obligations: dict[str, dict] = {}
    if not isinstance(specs, list):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["TOOL_SPECS_NOT_LIST"],
                "obligations": {}}
    for raw in specs:
        try:
            ob = normalize_obligation(raw)
        except AESError as exc:
            errors.append(f"TOOL_SPEC_INVALID:{exc.message}")
            continue
        tid = str(ob.get("tool_id") or "")
        if not tid or tid in obligations:
            errors.append(f"TOOL_ID_INVALID:{tid}")
            continue
        errors.extend(f"{tid}:{e}" for e in validate_obligation(ob))
        for c in ob.get("consumer_tasks", []):
            if c not in tasks:
                errors.append(f"TOOL_CONSUMER_MISSING:{tid}:{c}")
                continue
            deps = list((tasks.get(c) or {}).get("depends_on", []))
            inst = ob.get("install_task_id")
            if not inst or inst not in tasks:
                errors.append(f"TOOL_INSTALL_TASK_MISSING:{tid}")
            elif inst not in deps:
                errors.append(f"TOOL_DEADLINE_NOT_EDGE:{tid}:{c}")
        for rb in ob.get("required_before", []):
            if rb not in tasks:
                errors.append(f"TOOL_REQUIRED_BEFORE_MISSING:{tid}:{rb}")
        obligations[tid] = ob
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "obligations": obligations,
            "claim_ceiling": "TEST_ENV_ONLY"}


def _load_json_ref(base_dir: Path, ref) -> tuple[dict | None, str | None]:
    if not isinstance(ref, str) or not ref.strip():
        return None, "missing"
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return None, "unsafe"
    target = (base_dir / p).resolve()
    try:
        target.relative_to(base_dir.resolve())
    except ValueError:
        return None, "unsafe"
    if not target.is_file():
        return None, "missing"
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None, "invalid_json"
    if not isinstance(data, dict):
        return None, "not_object"
    return data, None


def evaluate_realization(obligation: dict, receipt: dict, accepted_tasks: list[str] | None = None,
                         *, base_dir: str | Path | None = None, strict: bool = False) -> dict:
    """Check Resolved != Installed != Wired != Qualified != Active, fail-closed."""
    errors = validate_obligation(obligation)
    if not isinstance(receipt, dict):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": errors + ["RECEIPT_NOT_OBJECT"]}
    policy = obligation.get("realization_policy")
    if policy in ("OPTIONAL", "METHOD_ONLY", "EXTERNAL_HOLD"):
        ok = not errors
        return {"ok": ok, "status": "NOT_REQUIRED_BY_POLICY" if ok else "FAIL_CLOSED",
                "errors": sorted(set(errors))}
    state = receipt.get("state")
    if state not in STATES:
        errors.append("TOOL_STATE_INVALID")
    pin = receipt.get("pin")
    want = obligation.get("selected_version")
    if not isinstance(pin, str) or not pin or pin in ("latest", "UNRESOLVED") or not SEMVER_RE.match(pin):
        errors.append("TOOL_PIN_UNRESOLVED")
    elif isinstance(want, str) and want != "UNRESOLVED" and want != pin:
        errors.append("TOOL_PIN_MISMATCH")
    if not (isinstance(want, str) and SEMVER_RE.match(want)) or want != pin:
        errors.append("TOOL_REQUIRED_PIN_UNRESOLVED")
    if state not in ("QUALIFIED", "INTEGRATED", "ACTIVE", "CONSUMED"):
        errors.append("TOOL_NOT_QUALIFIED")
    for key in ("probe_ref", "authorization_ref", "readback_ref"):
        if not isinstance(receipt.get(key), str) or not str(receipt.get(key)).strip():
            errors.append(f"TOOL_{key.upper()}_MISSING")
    if policy != "NATIVE_PROVIDED":
        if not isinstance(receipt.get("install_ref"), str) or not str(receipt.get("install_ref")).strip():
            errors.append("TOOL_INSTALL_REF_MISSING")
    if state not in ("ACTIVE", "CONSUMED"):
        errors.append("TOOL_NOT_ACTIVE")
    consumed = receipt.get("consumed_by") or []
    if not isinstance(consumed, list):
        consumed = []
    for c in obligation.get("consumer_tasks", []):
        if accepted_tasks is None or c in accepted_tasks:
            if c not in consumed:
                errors.append(f"TOOL_CONSUMER_NOT_CONSUMED:{c}")
    if (accepted_tasks is not None and any(c in accepted_tasks for c in obligation.get("consumer_tasks", []))
            and not (isinstance(receipt.get("consumption_ref"), str)
                     and receipt.get("consumption_ref").strip())):
        errors.append("TOOL_CONSUMPTION_REF_MISSING")
    if receipt.get("authorization_ref") != obligation.get("authorization_ref"):
        errors.append("TOOL_AUTHORIZATION_MISMATCH")
    if strict:
        if not isinstance(consumed, list) or not consumed:
            errors.append("TOOL_CONSUMER_NOT_CONSUMED")
        for digest_key in ("output_sha256", "executable_sha256"):
            if not re.fullmatch(r"[0-9a-f]{64}", str(receipt.get(digest_key) or "")):
                errors.append(f"TOOL_{digest_key.upper()}_MISSING")
        install_task = obligation.get("install_task_id")
        downstream = [c for c in obligation.get("consumer_tasks", []) if c != install_task]
        if not downstream:
            errors.append("TOOL_SELF_CONSUMPTION_NOT_CONSUMER")
        if consumed == [install_task] or (downstream and not set(downstream).intersection(consumed)):
            errors.append("TOOL_SELF_CONSUMPTION_NOT_CONSUMER")
        receipts = receipt.get("consumer_receipts")
        if not isinstance(receipts, list) or not receipts:
            errors.append("TOOL_CONSUMER_RECEIPT_MISSING")
            receipts = []
        root = Path(base_dir).resolve() if base_dir is not None else None
        covered = set()
        for item in receipts:
            if not isinstance(item, dict):
                errors.append("TOOL_CONSUMER_RECEIPT_INVALID")
                continue
            task_id = item.get("task_id")
            if task_id in obligation.get("consumer_tasks", []) and task_id != install_task:
                covered.add(task_id)
            if item.get("tool_id") != obligation.get("tool_id") or item.get("pin") != pin:
                errors.append(f"TOOL_CONSUMER_RECEIPT_MISMATCH:{task_id}")
            if not str(item.get("effect") or "").strip():
                errors.append(f"TOOL_CONSUMER_EFFECT_MISSING:{task_id}")
            for digest_key in ("input_digest", "output_digest"):
                if not re.fullmatch(r"[0-9a-f]{64}", str(item.get(digest_key) or "")):
                    errors.append(f"TOOL_CONSUMER_DIGEST_MISSING:{task_id}:{digest_key}")
            if root is not None:
                raw, err = _load_json_ref(root, item.get("receipt_ref"))
                if err == "missing":
                    errors.append(f"TOOL_CONSUMER_RECEIPT_MISSING:{task_id}")
                elif err:
                    errors.append(f"TOOL_CONSUMER_RECEIPT_INVALID:{task_id}:{err}")
                elif isinstance(raw, dict):
                    if raw.get("kind") != "AES_TOOL_CONSUMPTION_RECEIPT" \
                            or raw.get("tool_id") != obligation.get("tool_id") \
                            or raw.get("pin") != pin or raw.get("task_id") != task_id \
                            or not str(raw.get("effect") or "").strip():
                        errors.append(f"TOOL_CONSUMER_RECEIPT_MISMATCH:{task_id}")
                    elif raw.get("exit") != 0:
                        errors.append(f"TOOL_CONSUMER_EXIT_NONZERO:{task_id}")
                    elif not isinstance(raw.get("command"), list) or not raw.get("command") \
                            or any(not isinstance(x, str) or not x for x in raw.get("command")):
                        errors.append(f"TOOL_CONSUMER_COMMAND_MISSING:{task_id}")
                    elif raw.get("input_digest") != receipt.get("output_sha256"):
                        errors.append(f"TOOL_CONSUMER_INPUT_DIGEST_MISMATCH:{task_id}")
            if item.get("input_digest") != receipt.get("output_sha256"):
                errors.append(f"TOOL_CONSUMER_INPUT_DIGEST_MISMATCH:{task_id}")
        for c in downstream:
            if c not in consumed or c not in covered:
                errors.append(f"TOOL_CONSUMER_NOT_CONSUMED:{c}")
        if root is not None:
            raw, err = _load_json_ref(root, receipt.get("probe_ref"))
            if err:
                errors.append(f"TOOL_PROBE_REF_INVALID:{err}")
            elif isinstance(raw, dict) and raw.get("tool_id") != obligation.get("tool_id"):
                errors.append("TOOL_PROBE_TOOL_MISMATCH")
            elif isinstance(raw, dict):
                q = raw.get("qualification") if isinstance(raw.get("qualification"), dict) else {}
                if q.get("ok") is not True or q.get("returncode") != 0:
                    errors.append("TOOL_PROBE_EXIT_NONZERO")
                if raw.get("observed_version") != pin:
                    errors.append("TOOL_PROBE_VERSION_MISMATCH")
                if q.get("output_sha256") != receipt.get("output_sha256"):
                    errors.append("TOOL_PROBE_OUTPUT_SHA_MISMATCH")
                if q.get("executable_sha256") != receipt.get("executable_sha256"):
                    errors.append("TOOL_PROBE_EXECUTABLE_SHA_MISMATCH")
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "claim_ceiling": "TEST_ENV_ONLY"}


def sha256_path(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def execute_qualification_command(command: list[str], *, env_path_prefix: list[str] | None = None,
                                  timeout: int = 60, cwd: str | None = None) -> dict:
    """Run a real local qualification command and capture observable evidence.

    No host-attestation claim: result is local process evidence (TEST_ENV_ONLY).
    """
    if not isinstance(command, list) or not command or any(
            not isinstance(x, str) or not x.strip() for x in command):
        raise AESError("TOOL_COMMAND_INVALID", "qualification command 必須是非空字串陣列")
    env = dict(os.environ)
    if env_path_prefix:
        env["PATH"] = os.pathsep.join(str(p) for p in env_path_prefix) + os.pathsep + env.get("PATH", "")
    resolved = shutil.which(command[0], path=env.get("PATH"))
    if not resolved:
        return {"ok": False, "error": "EXECUTABLE_NOT_FOUND", "command": list(command),
                "resolved_executable": None, "returncode": None, "stdout": "", "stderr": "",
                "output_sha256": None, "executable_sha256": None}
    executed = [resolved] + [str(x) for x in command[1:]]
    lower = resolved.lower()
    if lower.endswith((".cmd", ".bat")):
        executed = [os.environ.get("COMSPEC", "cmd.exe"), "/c"] + executed
    elif lower.endswith(".ps1"):
        executed = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File"] + executed
    try:
        proc = subprocess.run(executed, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, cwd=cwd, env=env)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}:{exc}", "command": list(command),
                "resolved_executable": resolved, "returncode": None, "stdout": "", "stderr": "",
                "output_sha256": None, "executable_sha256": None}
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    combined = stdout + stderr
    try:
        exe_sha = sha256_path(resolved)
    except OSError:
        exe_sha = None
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "command": list(command),
        "executed_command": executed,
        "resolved_executable": resolved,
        "executable_sha256": exe_sha,
        "stdout": stdout,
        "stderr": stderr,
        "output_sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest(),
        "env_path_prefix": [str(p) for p in (env_path_prefix or [])],
    }


def build_qualification_receipt(obligation: dict, qualification: dict, *,
                                observed_version: str, install_ref: str, rollback_ref: str,
                                consumed_by: list[str], raw_ref: str | None = None,
                                consumption_ref: str | None = None,
                                consumer_receipts: list[dict] | None = None) -> dict:
    """Build an ACTIVE realization receipt only if the real command + version match."""
    if not isinstance(qualification, dict) or qualification.get("ok") is not True:
        raise AESError("TOOL_QUALIFICATION_FAILED", "qualification command 未成功")
    selected = obligation.get("selected_version")
    if observed_version != selected:
        raise AESError("TOOL_VERSION_MISMATCH",
                       f"observed={observed_version!r} selected={selected!r}")
    if not raw_ref:
        raw_ref = f"evidence/r10/toolchain/{obligation.get('tool_id')}-probe.json"
    return {
        "tool_id": obligation.get("tool_id"),
        "state": "ACTIVE",
        "pin": observed_version,
        "probe_ref": raw_ref,
        "authorization_ref": obligation.get("authorization_ref"),
        "readback_ref": "command:" + " ".join(obligation.get("qualification_command", [])),
        "install_ref": install_ref,
        "consumed_by": list(consumed_by),
        "observed_version": observed_version,
        "resolved_executable": qualification.get("resolved_executable"),
        "executable_sha256": qualification.get("executable_sha256"),
        "output_sha256": qualification.get("output_sha256"),
        "returncode": qualification.get("returncode"),
        "rollback_ref": rollback_ref,
        "consumption_ref": consumption_ref or "evidence/r11/loop-audit.json",
        "consumer_receipts": list(consumer_receipts or []),
        "env_path_prefix": qualification.get("env_path_prefix", []),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
