"""AE-P2-04: lane task slices, compact returns, cached re-read measurement."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from ..r21 import evaluation as ev
from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    is_hex64,
    resolve_under,
    seal,
    sha256_file,
)
from ..r23 import touch_surface as ts

AUDIT_CACHED_READ_BASELINE_PER_CALL = 440_000.0
PROVIDER_MODEL = "deepseek-v4.1-flash"
PROVIDER_HARNESS = "Claude Code 2.1.314 read-only direct CLI via OpenCode Go"
PROVIDER_PROOF_KIND = "AES_P2_LANE_PROVIDER_EXECUTION_PROOF"

_GENERIC_DOC_BASENAMES = {
    "README.md", "AGENTS.md", "HANDOFF.md", "CLOSEOUT.md", "GLOSSARY.md",
}
_DOC_EXTS = {".md", ".txt", ".rst"}
_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"OPENCODE_API_KEY\s*="),
    re.compile(r"ANTHROPIC_API_KEY\s*="),
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
)


def _canon_text(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def estimate_tokens_utf8(text: str) -> int:
    """Deterministic token estimate: ceil(UTF-8 bytes / 4)."""
    return max(1, math.ceil(len(str(text).encode("utf-8")) / 4.0))


def _derive_loading(root: Path, rel_posix: str) -> dict[str, Any]:
    """Scan actual source/gate/manifest files for references to the document."""
    base = rel_posix.rsplit("/", 1)[-1]
    refs: list[str] = []
    loaded_runtime = False
    loaded_gate = False
    scanned = 0
    scan_roots = [root / "src", root / "scripts", root / "AMBP" / "governance"]
    if "/" not in rel_posix and base in _GENERIC_DOC_BASENAMES:
        needles = []
    else:
        needles = [rel_posix]
        if base not in _GENERIC_DOC_BASENAMES and len(base) > 5:
            needles.append(base)
    for scan_root in scan_roots:
        if not scan_root.is_dir():
            continue
        for p in sorted(scan_root.rglob("*")):
            if not p.is_file() or p.suffix not in (".py", ".json", ".toml", ".yaml", ".yml"):
                continue
            scanned += 1
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:  # noqa: BLE001
                continue
            if not any(n in text for n in needles):
                continue
            try:
                rel = p.relative_to(root).as_posix()
            except Exception:  # noqa: BLE001
                rel = p.as_posix()
            refs.append(rel)
            parts = set(p.parts)
            name = p.name.lower()
            if ("r23" in parts or "amBP".lower() in {x.lower() for x in p.parts}
                    or "gate" in name or name in {
                        "wave3.py", "tuned.py", "p1_wiring.py", "item_subject.py",
                        "entry_truth.py", "baseline.py", "readonly_validator.py",
                    }):
                loaded_gate = True
            else:
                loaded_runtime = True
    return {
        "loaded_by_gate": loaded_gate,
        "loaded_by_runtime": loaded_runtime,
        "referenced_in": sorted(set(refs)),
        "scanned_files": scanned,
        "scan_roots": [str(x.relative_to(root).as_posix()) for x in scan_roots if x.is_dir()],
        "derivation": "ACTUAL_SOURCE_GATE_MANIFEST_REFERENCE_SCAN",
    }


def context_sensitivity(
    path: str,
    *,
    root: str | Path | None = None,
    contains_secret: bool = False,
) -> dict[str, Any]:
    """Derive context loading from the actual tree, fail-up unknown -> S.

    Callers cannot assert the loading flags: whether a document is loaded by
    the gate or runtime is scanned from real source/gate/manifest references.
    A loaded document can therefore never be graded L.
    """
    rootp = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[3]
    errors: list[str] = []
    if not isinstance(path, str) or not path.strip():
        return {
            "schema_version": 1, "kind": "AES_P2_CONTEXT_SENSITIVITY",
            "path": path, "grade": "S", "reason": "PATH_REQUIRED_FAIL_UP_S",
            "errors": ["PATH_REQUIRED"], "claim_ceiling": CLAIM_CEILING,
            "loaded_by_gate": True, "loaded_by_runtime": True,
            "non_loaded_doc": False,
        }
    rel = path.replace("\\", "/").lstrip("./")
    base = ts.grade_path(rel)
    base_grade = base.get("grade") or "S"
    base_reasons = list(base.get("reason_codes") or [])
    derived = _derive_loading(rootp, rel)
    loaded_gate = bool(derived["loaded_by_gate"])
    loaded_runtime = bool(derived["loaded_by_runtime"])
    target = rootp / rel
    exists = target.is_file()
    content_secret = False
    if exists and target.suffix.lower() in _DOC_EXTS and target.stat().st_size <= 2_000_000:
        try:
            text = target.read_text(encoding="utf-8", errors="ignore")
            content_secret = any(p.search(text) for p in _SECRET_PATTERNS)
        except Exception:  # noqa: BLE001
            content_secret = True
    secret_flag = bool(contains_secret or content_secret)
    in_doc_area = rel.startswith(("docs/", "examples/"))
    is_doc_file = exists and target.suffix.lower() in _DOC_EXTS
    governed_doc = "GOVERNED_DOC" in base_reasons
    non_loaded_doc = bool(
        is_doc_file and in_doc_area and not loaded_gate and not loaded_runtime
        and not governed_doc and base_grade != "S" and not secret_flag
    )
    if secret_flag:
        grade, reason = "S", "CONTAINS_CREDENTIAL_OR_SECRET"
    elif loaded_gate:
        grade, reason = "S", "LOADED_BY_GATE_OR_ACCEPTANCE_DECISION"
    elif loaded_runtime:
        grade, reason = "M", "LOADED_BY_AGENT_RUNTIME_GOVERNED"
    elif base_grade == "S":
        grade, reason = "S", "TOUCH_SURFACE_S:" + ",".join(base_reasons)
    elif non_loaded_doc:
        grade, reason = "L", "DERIVED_NON_LOADED_DOCUMENT_LINT_ONLY"
    elif base_grade == "M" or governed_doc:
        grade, reason = "M", "GOVERNED_M:" + ",".join(base_reasons)
    else:
        grade, reason = "M", "DOC_NOT_PROVEN_NON_LOADED_TREATED_M"
    if contains_secret and not content_secret:
        errors.append("CALLER_SECRET_FLAG_ONLY_FAIL_UP")
    return {
        "schema_version": 1,
        "kind": "AES_P2_CONTEXT_SENSITIVITY",
        "path": rel,
        "grade": grade,
        "reason": reason,
        "errors": sorted(set(errors)),
        "base_grade": base_grade,
        "base_reasons": base_reasons,
        "loaded_by_gate": loaded_gate,
        "loaded_by_runtime": loaded_runtime,
        "non_loaded_doc": non_loaded_doc,
        "referenced_in": derived["referenced_in"],
        "derivation": {
            "method": derived["derivation"],
            "scanned_files": derived["scanned_files"],
            "scan_roots": derived["scan_roots"],
            "exists": exists,
            "contains_secret_detected": bool(content_secret or contains_secret),
        },
        "claim_ceiling": CLAIM_CEILING,
    }


def build_lane_slice_p2(
    *,
    objective: str,
    scope: list[str],
    known_sources: list[dict],
    acceptance_digest: str,
    intent: str,
    constraints: list[str],
    output_schema: dict | list,
    allowed_tools: list[str],
    full_context: str | None = None,
    required_schemas: list[str] | None = None,
    role: str = "read_only",
    root: str | Path | None = None,
) -> dict[str, Any]:
    base = ev.build_lane_slice(
        objective=objective, scope=scope, known_sources=known_sources,
        acceptance_digest=acceptance_digest, intent=intent,
        constraints=constraints, output_schema=output_schema,
        required_schemas=required_schemas, full_context=full_context)
    if not isinstance(allowed_tools, list) or not allowed_tools:
        raise R21Error("ALLOWED_TOOLS_REQUIRED", "lane must declare least-privilege tools")
    role_l = str(role or "read_only").lower()
    tools_norm = sorted({str(t).strip().lower() for t in allowed_tools})
    if role_l == "read_only":
        if not set(tools_norm).issubset({"read", "glob", "grep", "list"}):
            raise R21Error("LEAST_PRIVILEGE_VIOLATION",
                           "read_only lane tools must be subset of read/glob/grep/list")
    elif role_l == "write":
        if not set(tools_norm).issubset({"read", "glob", "grep", "list", "edit", "write", "test"}):
            raise R21Error("LEAST_PRIVILEGE_VIOLATION",
                           "write lane tools include unavailable/forbidden tool")
    else:
        raise R21Error("LANE_ROLE_INVALID", "role must be read_only or write")
    rootp = Path(root).resolve() if root else None
    for src in known_sources:
        if not isinstance(src, dict) or not src.get("path") or not is_hex64(src.get("sha256")):
            raise R21Error("KNOWN_SOURCE_UNBOUND", "each known source needs path + sha256")
        if rootp is not None:
            target = resolve_under(rootp, str(src["path"]), name="known_source")
            if not target.is_file() or sha256_file(target) != src["sha256"]:
                raise R21Error("KNOWN_SOURCE_HASH_MISMATCH", str(src["path"]))
    base = dict(base)
    base["allowed_tools"] = tools_norm
    base["lane_role"] = role_l
    base["fork_mode"] = "TASK_SLICE_ONLY"
    base["default_full_context_fork"] = False
    base["main_agent_full_text_readback_allowed"] = False
    base["context_hash"] = canonical_digest({
        "objective": objective, "scope": scope, "known_sources": known_sources,
        "acceptance_digest": acceptance_digest, "intent": intent,
        "constraints": constraints, "output_schema": output_schema,
        "required_schemas": list(required_schemas or ["tool", "security"]),
        "allowed_tools": tools_norm, "lane_role": role_l,
    })
    body = {k: v for k, v in base.items()
            if k not in ("digest", "lane_input_bytes")}
    body["lane_input_bytes"] = len(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8"))
    return seal(body)


def validate_lane_return_p2(payload: dict[str, Any], *,
                            root: str | Path | None = None,
                            max_return_bytes: int = 8192) -> dict[str, Any]:
    validated = ev.validate_lane_return(
        payload, root=root, max_return_bytes=max_return_bytes)
    out = dict(validated)
    out["main_agent_full_text_readback_allowed"] = False
    out["compact_summary_only"] = True
    return out


def _execute_lane_harness(
    slice_input: dict[str, Any],
    *,
    root: str | Path,
    calls: int = 3,
    max_return_bytes: int = 8192,
) -> dict[str, Any]:
    """Execute the deterministic read-only lane harness core (no proof)."""
    if isinstance(calls, bool) or not isinstance(calls, int) or not (1 <= calls <= 20):
        raise R21Error("HARNESS_CALLS_INVALID", "calls must be 1..20")
    rootp = Path(root).resolve()
    slice_obj = build_lane_slice_p2(**slice_input, root=rootp)
    known_sources = slice_obj.get("known_sources") or []
    expected_ctx = canonical_digest({
        "objective": slice_input["objective"], "scope": slice_input["scope"],
        "known_sources": slice_input["known_sources"],
        "acceptance_digest": slice_input["acceptance_digest"],
        "intent": slice_input["intent"], "constraints": slice_input["constraints"],
        "output_schema": slice_input["output_schema"],
        "required_schemas": list(slice_input.get("required_schemas") or ["tool", "security"]),
        "allowed_tools": sorted(str(t).strip().lower() for t in slice_input["allowed_tools"]),
        "lane_role": str(slice_input.get("role") or "read_only").lower(),
    })
    ctx_ok = slice_obj.get("context_hash") == expected_ctx
    full_parts = [str(slice_input.get("full_context") or "")]
    source_records: list[dict[str, Any]] = []
    for src in known_sources:
        target = resolve_under(rootp, str(src["path"]), name="known_source")
        data = target.read_bytes()
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            text = ""
        full_parts.append(text)
        source_records.append({
            "path": src["path"], "expected_sha256": src["sha256"],
            "actual_sha256": sha256_file(target),
            "verified": sha256_file(target) == src["sha256"],
            "bytes": len(data),
        })
    full_tokens = estimate_tokens_utf8("\n".join(full_parts))
    slice_text = _canon_text(slice_obj)
    slice_tokens = estimate_tokens_utf8(slice_text)
    output_schema = slice_obj.get("output_schema")
    required_schema_keys = (sorted(output_schema.keys())
                            if isinstance(output_schema, dict) else [])
    quality_checks_all: list[dict[str, bool]] = []
    fidelity_checks_all: list[dict[str, bool]] = []
    cached_total = 0
    input_total = 0
    return_tokens = 0
    for _ in range(calls):
        refs: list[dict[str, str]] = []
        all_verified = True
        for src in known_sources:
            target = resolve_under(rootp, str(src["path"]), name="known_source")
            actual = sha256_file(target)
            ok = actual == src["sha256"]
            all_verified = all_verified and ok
            refs.append({"ref": str(src["path"]), "sha256": actual})
        payload = {
            "verdict": "PASS" if all_verified else "FAIL",
            "evidence_refs": refs,
            "artifacts": [],
            "unresolved": [] if all_verified else [r["ref"] for r in refs if
                                                   r["sha256"] != next(
                                                       (str(s["sha256"]) for s in known_sources
                                                        if str(s["path"]) == r["ref"]), "")],
            "limitations": ["TEST_ENV_ONLY", "DECLARED_LOCAL_LANE_HARNESS_NO_LLM"],
        }
        return_ok = False
        validation_error = None
        try:
            validated = validate_lane_return_p2(
                payload, root=rootp, max_return_bytes=max_return_bytes)
            return_ok = validated.get("ok") is True
        except R21Error as exc:
            validation_error = exc.code
        payload_text = _canon_text(payload)
        full_context_sentinel = str(slice_input.get("full_context") or "")[:40]
        leak = bool(full_context_sentinel and full_context_sentinel in payload_text)
        q_checks = {
            "slice_context_hash_recomputed": bool(ctx_ok),
            "return_schema_valid": bool(return_ok),
            "return_verdict_pass": payload["verdict"] == "PASS",
            "source_hashes_verified": bool(all_verified),
            "no_full_context_leak": not leak,
            "main_agent_full_text_readback_disabled":
                slice_obj.get("main_agent_full_text_readback_allowed") is False,
            "return_within_size_cap":
                len(payload_text.encode("utf-8")) <= max_return_bytes,
        }
        f_checks = {
            "source_hash_matches_slice": bool(all_verified),
            "evidence_refs_resolve_same_hash": bool(return_ok and all(
                r["sha256"] == next((str(s["sha256"]) for s in known_sources
                                     if str(s["path"]) == r["ref"]), "")
                for r in refs)),
            "output_schema_fields_present": all(k in payload for k in required_schema_keys),
            "verdict_matches_recomputation": (payload["verdict"] == "PASS") == all_verified,
            "no_unknown_return_fields": set(payload) <= {
                "verdict", "evidence_refs", "artifacts", "unresolved",
                "limitations", "confidence"},
        }
        quality_checks_all.append({k: bool(v) for k, v in q_checks.items()})
        fidelity_checks_all.append({k: bool(v) for k, v in f_checks.items()})
        cached_total += slice_tokens + estimate_tokens_utf8(payload_text)
        input_total += slice_tokens
        return_tokens = estimate_tokens_utf8(payload_text)
        if validation_error:
            fidelity_checks_all[-1]["return_validation_error"] = False
    quality_checks = {
        k: all(qc.get(k) is True for qc in quality_checks_all)
        for k in quality_checks_all[0]
    }
    fidelity_checks = {
        k: all(fc.get(k) is True for fc in fidelity_checks_all)
        for k in fidelity_checks_all[0]
    }
    quality_pass = all(quality_checks.values())
    fidelity_pass = all(fidelity_checks.values())
    observation = {
        "calls": calls,
        "cached_read_tokens": cached_total,
        "input_tokens": input_total,
        "quality_pass": quality_pass,
        "fidelity_pass": fidelity_pass,
        "quality_checks": quality_checks,
        "fidelity_checks": fidelity_checks,
        "token_measurement_method": "UTF8_BYTES_DIV_4_CEIL",
        "candidate_cached_read_per_call_estimate": round(cached_total / calls, 6),
        "full_context_tokens_estimate_per_call": full_tokens,
        "slice_tokens_estimate": slice_tokens,
        "return_tokens_estimate": return_tokens,
        "source_records": source_records,
        "harness": "DECLARED_LOCAL_LANE_HARNESS_V1",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "note": (
            "Deterministic declared lane harness executed read-only on the real "
            "slice; cached_read_tokens is the measured slice+compact-return "
            "token estimate re-read per call, not provider billing usage."),
    }
    return {
        "ok": bool(ctx_ok and quality_pass and fidelity_pass),
        "slice": slice_obj,
        "observation": observation,
        "full_context_tokens_estimate_per_call": full_tokens,
        "slice_tokens_estimate": slice_tokens,
        "calls": calls,
        "quality_checks": quality_checks,
        "fidelity_checks": fidelity_checks,
    }


def run_declared_lane_harness(
    slice_input: dict[str, Any],
    *,
    root: str | Path,
    calls: int = 3,
    max_return_bytes: int = 8192,
) -> dict[str, Any]:
    """Diagnostic deterministic harness (NEVER accepted as cached-read measurement)."""
    core = _execute_lane_harness(
        slice_input, root=root, calls=calls, max_return_bytes=max_return_bytes)
    proof_body = {
        "schema_version": 1,
        "kind": "AES_P2_LANE_HARNESS_EXECUTION_PROOF",
        "harness": "DECLARED_LOCAL_LANE_HARNESS_V1",
        "harness_version": "1",
        "slice_input": json.loads(_canon_text(slice_input)),
        "calls": calls,
        "max_return_bytes": max_return_bytes,
        "slice": core["slice"],
        "observation": core["observation"],
        "quality_checks": core["quality_checks"],
        "fidelity_checks": core["fidelity_checks"],
        "source_records": core["observation"]["source_records"],
        "full_context_tokens_estimate_per_call": core["full_context_tokens_estimate_per_call"],
        "slice_tokens_estimate": core["slice_tokens_estimate"],
        "token_measurement_method": "UTF8_BYTES_DIV_4_CEIL",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    proof_body["proof_digest"] = canonical_digest(proof_body)
    out = dict(core)
    out["proof"] = proof_body
    return out


def _provider_usage_from_raw(raw_obj: dict[str, Any]) -> dict[str, Any]:
    usage = raw_obj.get("usage") or {}
    return {
        "calls": int(raw_obj.get("num_turns") or 0),
        "input_tokens": int(usage.get("input_tokens") or 0),
        "cached_read_tokens": int(usage.get("cache_read_input_tokens") or 0),
        "output_tokens": int(usage.get("output_tokens") or 0),
    }


def _provider_checks(
    *,
    root: Path,
    slice_obj: dict[str, Any],
    payload: Any,
    raw_obj: dict[str, Any],
    raw_sha_ok: bool,
) -> tuple[dict[str, bool], dict[str, bool], dict[str, Any]]:
    known_sources = slice_obj.get("known_sources") or []
    src_ok = bool(known_sources)
    actual_hashes: list[str] = []
    for src in known_sources:
        try:
            target = resolve_under(root, str(src.get("path")), name="lane_source")
            actual = sha256_file(target) if target.is_file() else ""
        except Exception:  # noqa: BLE001
            actual = ""
        actual_hashes.append(actual)
        src_ok = src_ok and actual == src.get("sha256")
    validation_ok = False
    resolved_refs: list[dict[str, Any]] = []
    validation_error = None
    if isinstance(payload, dict):
        try:
            val = validate_lane_return_p2(payload, root=root, max_return_bytes=8192)
            validation_ok = val.get("ok") is True
            resolved_refs = val.get("resolved") or []
        except R21Error as exc:
            validation_error = exc.code
    payload_text = _canon_text(payload) if isinstance(payload, dict) else ""
    output_schema = slice_obj.get("output_schema")
    schema_keys = sorted(output_schema.keys()) if isinstance(output_schema, dict) else []
    full_context_sentinel = ""
    leak = False
    if known_sources and validation_ok:
        ev_refs = payload.get("evidence_refs") or []
        ref_names = []
        for ref in ev_refs:
            if isinstance(ref, str):
                ref_names.append(ref)
            elif isinstance(ref, dict):
                ref_names.append(str(ref.get("ref") or ref.get("path") or ""))
        leak = not any(str(s.get("path")) in ref_names for s in known_sources)
    model_usage = raw_obj.get("modelUsage")
    model_ok = (isinstance(model_usage, dict)
                and sorted(str(k) for k in model_usage.keys()) == [PROVIDER_MODEL])
    usage = _provider_usage_from_raw(raw_obj) if isinstance(raw_obj, dict) else {}
    quality = {
        "raw_provider_output_present": bool(raw_sha_ok),
        "provider_model_pinned": bool(model_ok),
        "provider_usage_measured": bool(
            usage.get("calls", 0) >= 1 and isinstance(raw_obj.get("usage"), dict)),
        "provider_not_error": raw_obj.get("is_error") is not True,
        "real_lane_return_schema_valid": bool(validation_ok),
        "real_lane_verdict_pass": bool(
            isinstance(payload, dict) and payload.get("verdict") == "PASS"),
        "real_lane_source_hash_verified": bool(src_ok),
        "real_lane_evidence_refs_known_source": bool(validation_ok and not leak),
        "return_within_size_cap": bool(len(payload_text.encode("utf-8")) <= 8192),
    }
    fidelity = {
        "output_schema_fields_present": bool(
            isinstance(payload, dict) and all(k in payload for k in schema_keys)),
        "verdict_matches_source_recomputation": bool(
            isinstance(payload, dict)
            and (payload.get("verdict") == "PASS") == src_ok),
        "evidence_refs_resolve_same_hash": bool(
            validation_ok and resolved_refs and all(
                any(r.get("ref") == str(s.get("path"))
                    and r.get("sha256") == s.get("sha256")
                    for r in resolved_refs)
                for s in known_sources)),
        "no_unknown_return_fields": bool(
            isinstance(payload, dict)
            and set(payload) <= {"verdict", "evidence_refs", "artifacts",
                                 "unresolved", "limitations", "confidence"}),
        "source_file_hash_matches_expected": bool(src_ok),
    }
    if validation_error:
        fidelity["validation_error_is_none"] = False
    return quality, fidelity, {
        "actual_source_hashes": actual_hashes,
        "resolved_refs": resolved_refs,
        "validation_error": validation_error,
    }


def build_lane_provider_proof(
    raw_stdout_path: str | Path,
    *,
    root: str | Path,
    slice_input: dict[str, Any],
    raw_stdout_ref: str | None = None,
) -> dict[str, Any]:
    """Build a provider-execution proof from a real Claude CLI JSON stdout."""
    rootp = Path(root).resolve()
    raw_path = Path(raw_stdout_path).resolve()
    raw_sha = sha256_file(raw_path)
    raw_obj = json.loads(raw_path.read_text(encoding="utf-8-sig"))
    result = raw_obj.get("result")
    if isinstance(result, str):
        payload = json.loads(result)
    else:
        payload = result
    slice_obj = build_lane_slice_p2(**slice_input, root=rootp)
    quality, fidelity, meta = _provider_checks(
        root=rootp, slice_obj=slice_obj, payload=payload,
        raw_obj=raw_obj, raw_sha_ok=True)
    usage = _provider_usage_from_raw(raw_obj)
    ref = raw_stdout_ref or _rel_path(rootp, raw_path)
    observation = {
        "calls": usage["calls"],
        "cached_read_tokens": usage["cached_read_tokens"],
        "input_tokens": usage["input_tokens"],
        "output_tokens": usage["output_tokens"],
        "quality_pass": all(quality.values()),
        "fidelity_pass": all(fidelity.values()),
        "quality_checks": quality,
        "fidelity_checks": fidelity,
        "provider_usage": usage,
        "model": PROVIDER_MODEL,
        "harness": PROVIDER_HARNESS,
        "measurement_method": "PROVIDER_REPORTED_TOKEN_USAGE",
        "raw_stdout_ref": ref,
        "raw_stdout_sha256": raw_sha,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    proof_body = {
        "schema_version": 1,
        "kind": PROVIDER_PROOF_KIND,
        "harness": PROVIDER_HARNESS,
        "model": PROVIDER_MODEL,
        "raw_stdout_ref": ref,
        "raw_stdout_sha256": raw_sha,
        "slice_input": json.loads(_canon_text(slice_input)),
        "slice": slice_obj,
        "parsed_lane_return": payload,
        "provider_usage": usage,
        "quality_checks": quality,
        "fidelity_checks": fidelity,
        "observation": observation,
        "check_meta": meta,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    proof_body["proof_digest"] = canonical_digest(proof_body)
    return proof_body


def _rel_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except Exception:  # noqa: BLE001
        return path.resolve().as_posix()


def verify_lane_provider_proof(
    proof: Any,
    *,
    root: str | Path | None,
) -> dict[str, Any]:
    """Verify a real provider lane execution proof from raw stdout + usage."""
    errors: list[str] = []
    if not isinstance(proof, dict) or proof.get("kind") != PROVIDER_PROOF_KIND:
        return {"ok": False, "errors": ["LANE_PROVIDER_PROOF_KIND_INVALID"],
                "observation": None}
    body = {k: v for k, v in proof.items() if k != "proof_digest"}
    if proof.get("proof_digest") != canonical_digest(body):
        errors.append("LANE_PROVIDER_PROOF_DIGEST_MISMATCH")
    if root is None:
        return {"ok": False, "errors": ["LANE_PROVIDER_PROOF_ROOT_REQUIRED"],
                "observation": None}
    rootp = Path(root).resolve()
    raw_path = None
    try:
        raw_path = resolve_under(rootp, str(proof.get("raw_stdout_ref")), name="lane_raw")
    except Exception:  # noqa: BLE001
        errors.append("LANE_PROVIDER_RAW_PATH_INVALID")
    raw_obj: dict[str, Any] = {}
    raw_sha_ok = False
    if raw_path is not None:
        if not raw_path.is_file():
            errors.append("LANE_PROVIDER_RAW_MISSING")
        elif sha256_file(raw_path) != proof.get("raw_stdout_sha256"):
            errors.append("LANE_PROVIDER_RAW_SHA_MISMATCH")
        else:
            raw_sha_ok = True
            try:
                raw_obj = json.loads(raw_path.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                errors.append("LANE_PROVIDER_RAW_UNREADABLE")
    if not isinstance(raw_obj, dict):
        raw_obj = {}
    parsed = raw_obj.get("result") if isinstance(raw_obj, dict) else None
    if isinstance(parsed, str):
        try:
            parsed = json.loads(parsed)
        except Exception:  # noqa: BLE001
            parsed = None
    slice_input = proof.get("slice_input")
    if not isinstance(slice_input, dict):
        errors.append("LANE_PROVIDER_SLICE_INPUT_MISSING")
        return {"ok": False, "errors": sorted(set(errors)), "observation": None}
    try:
        slice_obj = build_lane_slice_p2(**slice_input, root=rootp)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"LANE_PROVIDER_SLICE_INVALID:{type(exc).__name__}")
        return {"ok": False, "errors": sorted(set(errors)), "observation": None}
    if _canon_text(slice_obj) != _canon_text(proof.get("slice")):
        errors.append("LANE_PROVIDER_SLICE_RECOMPUTE_MISMATCH")
    quality, fidelity, meta = _provider_checks(
        root=rootp, slice_obj=slice_obj, payload=parsed,
        raw_obj=raw_obj, raw_sha_ok=raw_sha_ok)
    if _canon_text(quality) != _canon_text(proof.get("quality_checks")):
        errors.append("LANE_PROVIDER_QUALITY_CHECKS_RECOMPUTE_MISMATCH")
    if _canon_text(fidelity) != _canon_text(proof.get("fidelity_checks")):
        errors.append("LANE_PROVIDER_FIDELITY_CHECKS_RECOMPUTE_MISMATCH")
    if _canon_text(parsed) != _canon_text(proof.get("parsed_lane_return")):
        errors.append("LANE_PROVIDER_RETURN_RECOMPUTE_MISMATCH")
    usage = _provider_usage_from_raw(raw_obj)
    if _canon_text(usage) != _canon_text(proof.get("provider_usage")):
        errors.append("LANE_PROVIDER_USAGE_RECOMPUTE_MISMATCH")
    obs = {
        "calls": usage["calls"],
        "cached_read_tokens": usage["cached_read_tokens"],
        "input_tokens": usage["input_tokens"],
        "output_tokens": usage["output_tokens"],
        "quality_pass": all(quality.values()),
        "fidelity_pass": all(fidelity.values()),
        "quality_checks": quality,
        "fidelity_checks": fidelity,
        "provider_usage": usage,
        "model": PROVIDER_MODEL,
        "harness": PROVIDER_HARNESS,
        "measurement_method": "PROVIDER_REPORTED_TOKEN_USAGE",
        "raw_stdout_ref": proof.get("raw_stdout_ref"),
        "raw_stdout_sha256": proof.get("raw_stdout_sha256"),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if _canon_text(obs) != _canon_text(proof.get("observation")):
        errors.append("LANE_PROVIDER_OBSERVATION_RECOMPUTE_MISMATCH")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "observation": obs if not errors else None,
            "proof_digest": proof.get("proof_digest")}


def verify_lane_harness_proof(
    proof: Any,
    *,
    root: str | Path | None,
) -> dict[str, Any]:
    """Re-execute the declared harness from the proof inputs and compare."""
    errors: list[str] = []
    if not isinstance(proof, dict) or \
            proof.get("kind") != "AES_P2_LANE_HARNESS_EXECUTION_PROOF":
        return {"ok": False, "errors": ["LANE_HARNESS_PROOF_KIND_INVALID"],
                "observation": None, "recomputed": None}
    if proof.get("harness") != "DECLARED_LOCAL_LANE_HARNESS_V1":
        errors.append("LANE_HARNESS_PROOF_HARNESS_INVALID")
    body = {k: v for k, v in proof.items() if k != "proof_digest"}
    if proof.get("proof_digest") != canonical_digest(body):
        errors.append("LANE_HARNESS_PROOF_DIGEST_MISMATCH")
    if root is None:
        errors.append("LANE_HARNESS_ROOT_REQUIRED")
        return {"ok": False, "errors": sorted(set(errors)),
                "observation": None, "recomputed": None}
    slice_input = proof.get("slice_input")
    calls = proof.get("calls")
    max_return_bytes = proof.get("max_return_bytes", 8192)
    if not isinstance(slice_input, dict):
        errors.append("LANE_HARNESS_SLICE_INPUT_MISSING")
        return {"ok": False, "errors": sorted(set(errors)),
                "observation": None, "recomputed": None}
    if isinstance(calls, bool) or not isinstance(calls, int) or not (1 <= calls <= 20):
        errors.append("LANE_HARNESS_PROOF_CALLS_INVALID")
        return {"ok": False, "errors": sorted(set(errors)),
                "observation": None, "recomputed": None}
    try:
        recomputed = _execute_lane_harness(
            slice_input, root=root, calls=calls,
            max_return_bytes=int(max_return_bytes))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"LANE_HARNESS_RECOMPUTE_FAILED:{type(exc).__name__}:{exc}")
        return {"ok": False, "errors": sorted(set(errors)),
                "observation": None, "recomputed": None}
    for field in ("slice", "observation", "quality_checks", "fidelity_checks"):
        if _canon_text(proof.get(field)) != _canon_text(recomputed.get(field)):
            errors.append("LANE_HARNESS_RECOMPUTE_MISMATCH:" + field)
    if proof.get("source_records") != recomputed["observation"].get("source_records"):
        errors.append("LANE_HARNESS_RECOMPUTE_MISMATCH:source_records")
    if proof.get("full_context_tokens_estimate_per_call") != \
            recomputed["full_context_tokens_estimate_per_call"]:
        errors.append("LANE_HARNESS_RECOMPUTE_MISMATCH:full_context_tokens")
    if proof.get("slice_tokens_estimate") != recomputed["slice_tokens_estimate"]:
        errors.append("LANE_HARNESS_RECOMPUTE_MISMATCH:slice_tokens")
    if not all(recomputed["quality_checks"].values()):
        errors.append("LANE_HARNESS_QUALITY_CHECKS_NOT_ALL_TRUE")
    if not all(recomputed["fidelity_checks"].values()):
        errors.append("LANE_HARNESS_FIDELITY_CHECKS_NOT_ALL_TRUE")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "observation": recomputed["observation"] if not errors else None,
        "recomputed": recomputed,
        "proof_digest": proof.get("proof_digest"),
    }


def _load_baseline_measurement(baseline_measurement: Any, root: str | Path | None) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    if baseline_measurement is None:
        return None, ["BASELINE_RECEIPT_MISSING"]
    if isinstance(baseline_measurement, (str, Path)):
        p = Path(baseline_measurement)
        if not p.is_file():
            return None, ["BASELINE_RECEIPT_FILE_MISSING"]
        try:
            baseline_measurement = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            return None, ["BASELINE_RECEIPT_UNREADABLE"]
    if not isinstance(baseline_measurement, dict):
        return None, ["BASELINE_RECEIPT_INVALID"]
    val = baseline_measurement.get("baseline_cached_read_per_call")
    if isinstance(val, bool) or not isinstance(val, (int, float)) or val <= 0:
        errors.append("BASELINE_VALUE_INVALID")
    elif float(val) != float(AUDIT_CACHED_READ_BASELINE_PER_CALL):
        errors.append("BASELINE_VALUE_NOT_PINNED_TO_440000")
    loc = baseline_measurement.get("source_locator")
    if not isinstance(loc, str) or "440k" not in loc.lower() \
            or "per-call" not in loc.lower():
        errors.append("BASELINE_SOURCE_LOCATOR_INVALID")
    src_ref = baseline_measurement.get("source_ref")
    src_sha = baseline_measurement.get("source_sha256")
    if not src_ref or not is_hex64(src_sha):
        errors.append("BASELINE_SOURCE_UNBOUND")
    elif root is not None:
        rootp = Path(root).resolve()
        sp = Path(str(src_ref))
        if not sp.is_absolute():
            sp = rootp / sp
        if not sp.is_file() or sha256_file(sp) != src_sha:
            errors.append("BASELINE_SOURCE_HASH_MISMATCH")
        if "AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md" not in sp.name:
            errors.append("BASELINE_SOURCE_FILE_NOT_CITED_AUDIT")
    return baseline_measurement, errors


def measure_cached_reread(
    candidate_obs: list[dict[str, Any]],
    *,
    baseline_measurement: Any = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Measure candidate cached-token re-read per call against the 440k baseline."""
    if not isinstance(candidate_obs, list) or not candidate_obs:
        raise R21Error("PILOT_OBSERVATIONS_INVALID", "candidate observations required")
    baseline, errors = _load_baseline_measurement(baseline_measurement, root)
    baseline_per_call = float((baseline or {}).get("baseline_cached_read_per_call") or 0.0)
    if not baseline_per_call:
        baseline_per_call = 0.0
    calls = 0.0
    cached = 0.0
    input_tokens = 0.0
    quality = []
    fidelity = []
    verified_observations: list[dict[str, Any]] = []
    for row in candidate_obs:
        if not isinstance(row, dict):
            continue
        if any(k in row for k in ("quality_checks", "fidelity_checks",
                                  "quality_pass", "fidelity_pass")):
            errors.append("CALLER_ASSERTED_CHECKS_FORBIDDEN")
            continue
        proof = row.get("lane_proof")
        if not isinstance(proof, dict):
            errors.append("LANE_PROVIDER_EXECUTION_PROOF_REQUIRED")
            continue
        if root is None:
            errors.append("HARNESS_ROOT_REQUIRED")
            continue
        if row.get("source_ref") and row.get("source_sha256"):
            sp = Path(str(row["source_ref"]))
            if not sp.is_absolute():
                sp = Path(root).resolve() / sp
            if not sp.is_file() or sha256_file(sp) != row.get("source_sha256"):
                errors.append("OBSERVATION_SOURCE_SHA_MISMATCH")
                continue
        if proof.get("kind") == "AES_P2_LANE_HARNESS_EXECUTION_PROOF":
            errors.append("SYNTHETIC_HARNESS_PROOF_NOT_ACCEPTED_AS_LANE_MEASUREMENT")
            continue
        verified = verify_lane_provider_proof(proof, root=root)
        if not verified.get("ok"):
            errors.append("LANE_PROVIDER_EXECUTION_PROOF_INVALID")
            errors.extend("LANE_PROOF:" + e for e in (verified.get("errors") or []))
            continue
        rec_obs = verified["observation"]
        verified_observations.append(rec_obs)
        c = rec_obs.get("calls", 0) or 0
        cr = rec_obs.get("cached_read_tokens", 0) or 0
        it = rec_obs.get("input_tokens", 0) or 0
        calls += float(c)
        cached += float(cr)
        input_tokens += float(it)
        qc = rec_obs.get("quality_checks") or {}
        fc = rec_obs.get("fidelity_checks") or {}
        quality.append(bool(qc) and all(bool(v) for v in qc.values()))
        fidelity.append(bool(fc) and all(bool(v) for v in fc.values()))
    if calls <= 0:
        errors.append("CALL_COUNT_UNMEASURED")
        per_call = None
        reduction = None
    else:
        per_call = cached / calls
        reduction = ((baseline_per_call - per_call) / baseline_per_call
                     if baseline_per_call else None)
    all_quality = bool(quality) and all(quality)
    all_fidelity = bool(fidelity) and all(fidelity)
    if not all_quality:
        errors.append("QUALITY_REGRESSION_OR_UNMEASURED")
    if not all_fidelity:
        errors.append("FIDELITY_REGRESSION_OR_UNMEASURED")
    if per_call is not None and baseline_per_call and per_call >= baseline_per_call:
        errors.append("CACHED_REREAD_NOT_REDUCED")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_CACHED_REREAD_MEASUREMENT",
        "baseline_cached_read_per_call": baseline_per_call,
        "baseline_receipt": baseline,
        "candidate_cached_read_total": cached,
        "candidate_calls_total": calls,
        "candidate_cached_read_per_call": round(per_call, 6) if per_call is not None else None,
        "candidate_input_tokens_total": input_tokens,
        "reduction_ratio_vs_440k_baseline": round(reduction, 6) if reduction is not None else None,
        "reduction_pct_vs_440k_baseline": round(reduction * 100, 4) if reduction is not None else None,
        "all_quality_pass": all_quality,
        "all_fidelity_pass": all_fidelity,
        "meets_reduction_target": bool(
            baseline_per_call and per_call is not None and per_call < baseline_per_call
            and all_quality and all_fidelity),
        "ok": not errors,
        "errors": sorted(set(errors)),
        "measurement_source": "PROVIDER_REPORTED_USAGE_FROM_ACTUAL_LANE_OUTPUT",
        "verified_provider_observations": len(verified_observations),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["measurement_digest"] = canonical_digest(out)
    return out


__all__ = [
    "AUDIT_CACHED_READ_BASELINE_PER_CALL", "build_lane_slice_p2",
    "build_lane_provider_proof", "context_sensitivity", "estimate_tokens_utf8",
    "measure_cached_reread", "run_declared_lane_harness",
    "validate_lane_return_p2", "verify_lane_harness_proof",
    "verify_lane_provider_proof",
]
