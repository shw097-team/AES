"""Read-only AES research handoff exporter for CKRS v0.5 candidate branch.

Additive extension only; research core, brief/JIT/search/audit algorithms are
unchanged.  Never writes to the run directory and never depends on PA-ASES.

R2-P8: all run-directory reads are routed through the strict guard
(pre-resolve reparse/link checks, exact ledger rows, duplicate JSON rejection,
manifest membership/hash/extension allowlist and snapshot equality).  Binding
fields are accepted optionally for backward compatibility; strict mode
refuses missing values.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path

from ckrs_runtime.core import CliError, write_json_atomic
from ckrs_runtime.builtin import (
    _dependency_metadata, _plugin_meta, _plugin_tree_sha256,
)


LEGACY_NAMES = {
    "research-gate.json", "goal-card.json", "execplan.json",
    "host-activation.json", "host-activation-probe.json", "host-completion.json",
    "closeout-receipt.json", "tool-budget.json",
}
REQUIRED = ("brief.json", "jit-state.json", "query-summary.json",
            "report-audit.json")
HEX = set("0123456789abcdef")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

BINDING_FIELDS = (
    "request_id", "mission_id", "goal_digest",
    "plan_id", "plan_revision", "plan_digest",
    "scope_id", "scope_digest",
    "task_id", "lane_id", "task_input_digest", "task_expected_digest",
)
REQUIRED_BINDING_FIELDS = (
    "request_id", "plan_id", "plan_revision", "plan_digest",
    "scope_id", "task_id", "task_input_digest", "task_expected_digest",
)
DIGEST_BINDING_FIELDS = {
    "goal_digest", "plan_digest", "scope_digest",
    "task_input_digest", "task_expected_digest",
}


def _load_sibling(module_name: str, filename: str):
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load sibling {filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_GUARD = _load_sibling("ckrs_handoff_strict_guard", "strict_guard.py")
_TREE_PIN = _load_sibling("ckrs_handoff_tree_pin", "tree_pin.py")

_UNSAFE_GUARD_CODES = {
    "UNSAFE_PATH", "LINK_OR_REPARSE", "PATH_ESCAPE", "UNSAFE_ROOT",
    "UNSAFE_ROOT_REPARSE", "ROOT_MISSING", "ROOT_NOT_DIRECTORY",
    "TREE_ROOT_MISSING", "TREE_ROOT_REPARSE", "TREE_ROOT_NOT_DIRECTORY",
    "TREE_MEMBER_REPARSE", "HARDLINK", "NON_REGULAR", "NON_DIRECTORY",
    "NOT_DIRECTORY", "PATH_ALIAS", "MISSING_PATH", "RESOLVE_FAILED",
    "READ_FAILED", "UNSAFE_LEDGER_REF", "UNSAFE_MANIFEST_PATH",
    "CANONICAL_REPORT_UNSAFE",
}


def _guard_error(exc: ValueError) -> CliError:
    code = str(getattr(exc, "code", "STRICT_GUARD") or "STRICT_GUARD")
    detail = str(getattr(exc, "detail", "") or "")
    payload = {"guard_code": code, "guard_detail": detail}
    if code in _UNSAFE_GUARD_CODES or code.startswith(
            ("UNSAFE_", "LINK_", "PATH_ESCAPE", "HARDLINK", "NON_")):
        return CliError("CKRS_UNSAFE_PATH", str(exc), 2, payload)
    return CliError("CKRS_STRICT_GUARD", str(exc), 2, payload)


def _guard_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        if isinstance(exc, CliError):
            raise
        raise _guard_error(exc) from exc


def _is_hex64(v):
    return isinstance(v, str) and len(v) == 64 and all(c in HEX for c in v)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe_root(run_dir) -> Path:
    try:
        return _GUARD.assert_safe_root(Path(run_dir))
    except ValueError as exc:
        raise _guard_error(exc) from exc


def _regular_child(root: Path, rel: str) -> Path:
    return _guard_call(_GUARD.regular_child, root, rel)


def _read_run_json(root: Path, rel: str) -> dict:
    """Strict JSON read: lstat-only path traversal + duplicate-key rejection."""
    path = _regular_child(root, rel)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       f"{rel} 讀取失敗：{exc}", 2) from exc
    try:
        data = _GUARD.read_json_strict(raw)
    except ValueError as exc:
        raise _guard_error(exc) from exc
    if not isinstance(data, dict):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       f"{rel} 必須是物件", 2)
    return data


def _safe_evidence_ref(root: Path, rel: str) -> Path:
    if not _GUARD.safe_rel(rel):
        raise CliError("CKRS_UNSAFE_PATH",
                       f"evidence_ref 必須是安全相對路徑：{rel!r}", 2,
                       {"guard_code": "UNSAFE_PATH"})
    return _regular_child(root, rel)


def _legacy_present(snapshot_files: dict[str, str]) -> list[str]:
    found = []
    for rel in snapshot_files:
        name = Path(rel).name
        if (name in LEGACY_NAMES or name.startswith("host-receipt-")
                or name.startswith("host-activation")):
            found.append(rel)
    return sorted(found)


def _normalize_binding_value(field: str, value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise CliError("BAD_ARGUMENTS", f"{field} 必須是字串", 2)
    text = value.strip()
    if not text:
        return None
    if field in DIGEST_BINDING_FIELDS:
        low = text.lower()
        if not HEX64_RE.fullmatch(low):
            raise CliError("CKRS_BINDING_INVALID",
                           f"{field} 必須是 64-hex digest", 2)
        return low
    return text


def _collect_binding(ns) -> dict:
    raw = {field: getattr(ns, field, None) for field in BINDING_FIELDS}
    binding = {field: _normalize_binding_value(field, raw[field])
               for field in BINDING_FIELDS}
    missing = [field for field in REQUIRED_BINDING_FIELDS
               if binding.get(field) is None]
    if ns.strict_binding and missing:
        raise CliError(
            "CKRS_BINDING_MISSING",
            f"strict binding 缺少必要欄位：{','.join(missing)}", 2,
            {"binding_missing": missing})
    if all(v is None for v in binding.values()):
        status = "NOT_PROVIDED"
    elif missing:
        status = "PARTIAL"
    else:
        status = "COMPLETE"
    return {
        "fields": binding,
        "strict_mode": bool(ns.strict_binding),
        "complete": not missing,
        "status": status,
        "missing_fields": missing,
        "required_fields": list(REQUIRED_BINDING_FIELDS),
    }


def cmd_aes_handoff(argv, context):
    parser = argparse.ArgumentParser(prog="ckrs aes-handoff")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--evidence-ref", default=None)
    for field in BINDING_FIELDS:
        parser.add_argument("--" + field.replace("_", "-"), default=None)
    parser.add_argument("--strict-binding", "--strict", dest="strict_binding",
                        action="store_true")
    try:
        a = parser.parse_args(argv)
    except SystemExit as exc:
        raise CliError("BAD_ARGUMENTS", "aes-handoff 參數錯誤", 2) from exc
    binding_info = _collect_binding(a)
    root = _safe_root(a.run_dir)
    before = _guard_call(_GUARD.snapshot, root)
    legacy = _legacy_present(before)
    if legacy:
        raise CliError("CKRS_LEGACY_0_6_REJECTED",
                       f"偵測到 legacy 0.6.x artifacts：{legacy[:5]}", 2)

    plugin_root = Path(context["plugin_root"])
    meta = _plugin_meta(plugin_root)
    deps, _ = _dependency_metadata(plugin_root)
    supported_versions = ("0.5.2", "0.6.0", "0.7.0", "0.8.0", "0.8.1", "0.9.0")
    if (meta.get("name") != "ckrs" or meta.get("version") not in supported_versions
            or deps.get("runtime_dependency_on_pa_ases") is not False):
        raise CliError(
            "CKRS_VERSION_UNSUPPORTED",
            "只支援獨立 ckrs@0.5.2/0.6.0/0.7.0/0.8.0/0.8.1/0.9.0", 2)
    tree = _plugin_tree_sha256(plugin_root)

    manifest = _read_run_json(root, "delivery-manifest.json")
    manifest_check = _guard_call(
        _GUARD.verify_delivery_manifest, root, manifest,
        required=REQUIRED, manifest_name="delivery-manifest.json",
        snapshot_files=before)
    declared = {row["path"]: row for row in manifest.get("files") or []}
    if manifest_check.get("canonical_report") != manifest.get("canonical_report"):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "manifest canonical_report 不一致", 2)

    brief_path = _regular_child(root, "brief.json")
    jit_path = _regular_child(root, "jit-state.json")
    qs_path = _regular_child(root, "query-summary.json")
    audit_path = _regular_child(root, "report-audit.json")
    brief = _read_run_json(root, "brief.json")
    jit = _read_run_json(root, "jit-state.json")
    qs = _read_run_json(root, "query-summary.json")
    audit = _read_run_json(root, "report-audit.json")
    if brief.get("kind") != "ResearchBrief" or brief.get("status") != "READY_FOR_RESEARCH":
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "brief 不是 v0.5 READY ResearchBrief", 2)
    if jit.get("kind") != "OutcomeJitDag" or jit.get("status") != "COMPLETE":
        raise CliError("CKRS_V050_HANDOFF_INVALID", "jit-state 非 COMPLETE", 2)
    if jit.get("brief_sha256") != _sha(brief_path):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "jit.brief_sha256 與 brief 不符", 2)
    nodes = jit.get("nodes") or {}
    if not isinstance(nodes, dict):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "jit nodes 非物件", 2)
    for nid in ("O0", "O1", "O2", "O3", "O4", "O5", "O7", "O8"):
        if (not isinstance(nodes.get(nid), dict)
                or nodes[nid].get("status") != "DONE"):
            raise CliError("CKRS_V050_HANDOFF_INVALID",
                           f"JIT node {nid} 未完成", 2)
    trig = jit.get("triggered")
    if not isinstance(trig, bool):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "triggered 非布林", 2)
    o6 = nodes.get("O6") or {}
    if not isinstance(o6, dict):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "O6 非物件", 2)
    if trig and o6.get("status") != "DONE":
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "triggered=true 但 O6 未 DONE", 2)
    if not trig and o6.get("status") != "NOT_TRIGGERED":
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "triggered=false 但 O6 非 NOT_TRIGGERED", 2)
    if jit.get("required_missing"):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "required_missing 非空", 2)
    if qs.get("kind") != "QuerySummary" or qs.get("ok") is not True \
            or qs.get("errors"):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "query-summary 無效", 2)

    ledger_rels = sorted(
        rel for rel in before
        if Path(rel).name == "query-ledger.json")
    for rel in ledger_rels:
        if rel not in declared:
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           f"ledger 未列 manifest：{rel}", 2)
    _guard_call(_GUARD.verify_exact_ledger_rows, manifest.get("files"),
                [{"ref": rel} for rel in ledger_rels])
    ledgers = []
    for rel in ledger_rels:
        p = _regular_child(root, rel)
        led = _read_run_json(root, rel)
        if led.get("kind") != "QueryLedger" or led.get("schema_version") != 1:
            raise CliError("CKRS_V050_HANDOFF_INVALID",
                           f"ledger 形狀不符：{rel}", 2)
        roots = led.get("roots")
        if roots is not None and not isinstance(roots, list):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           f"ledger roots 非 list：{rel}", 2)
        total = 0
        for r in roots or []:
            if not isinstance(r, dict):
                raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                               f"ledger root row 非物件：{rel}", 2)
            rc = r.get("result_count") or 0
            if type(rc) is not int or rc < 0:
                raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                               f"ledger result_count 無效：{rel}", 2)
            total += rc
        ledgers.append({
            "ref": rel, "sha256": _sha(p), "total_hits": total,
            "query": led.get("query"), "scope_id": led.get("scope_id"),
        })
    if type(qs.get("ledger_count")) is not int \
            or qs.get("ledger_count") != len(ledgers):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                       "query-summary ledger_count 不符", 2)
    if type(qs.get("total_hits")) is not int \
            or qs.get("total_hits") != sum(x["total_hits"] for x in ledgers):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                       "query-summary total_hits 不符", 2)
    q_rows = qs.get("queries")
    if not isinstance(q_rows, list):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                       "query-summary queries 非 list", 2)
    ledger_by_ref = {x["ref"]: x for x in ledgers}
    seen_q: set[str] = set()
    for q in q_rows:
        if not isinstance(q, dict):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           "queries row 非物件", 2)
        ref = q.get("ledger_ref")
        if not _GUARD.safe_rel(ref):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           "query row ledger_ref 不安全", 2)
        if ref in seen_q:
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           f"query row 重複：{ref}", 2)
        seen_q.add(ref)
        match = ledger_by_ref.get(ref)
        findings_total = q.get("findings_total")
        if (match is None or type(findings_total) is not int
                or findings_total < 0
                or match["total_hits"] != findings_total):
            raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                           "query row 與 ledger 不符", 2)
    if seen_q != set(ledger_by_ref):
        raise CliError("CKRS_LEDGER_SUMMARY_MISMATCH",
                       "query row 未精確對應所有 ledger", 2)

    if (audit.get("kind") != "ReportAudit" or audit.get("ok") is not True
            or audit.get("errors") or audit.get("missing_dimensions")):
        raise CliError("CKRS_V050_HANDOFF_INVALID", "report-audit 非 ok", 2)
    canon_rel = manifest["canonical_report"]
    if audit.get("report_ref") != canon_rel:
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "audit report_ref 不符", 2)
    canon_path = _regular_child(root, canon_rel)
    canon_sha = _sha(canon_path)
    if (audit.get("report_sha256") != canon_sha
            or audit.get("report_sha256") != declared[canon_rel]["sha256"]):
        raise CliError("CKRS_V050_HANDOFF_INVALID",
                       "canonical report digest 不符", 2)
    ev_ref = a.evidence_ref
    ev_digest = None
    if ev_ref is not None:
        if not _GUARD.safe_rel(ev_ref) or ev_ref not in declared:
            raise CliError("CKRS_UNSAFE_PATH",
                           "evidence_ref 必須是 manifest 收錄的安全相對路徑", 2,
                           {"guard_code": "UNSAFE_PATH"})
        ev_path = _regular_child(root, ev_ref)
        ev_digest = _sha(ev_path)

    after = _guard_call(_GUARD.snapshot, root)
    if after != before:
        raise CliError("CKRS_RUN_MUTATED",
                       "run directory 在 handoff 驗證期間變動；拒絕 TOCTOU 結果", 2)

    binding = binding_info["fields"]
    out = {
        "schema_version": 1,
        "kind": "AES_CKRS_V050_HANDOFF",
        "contract_family": "ckrs-v0.5.0",
        "ok": True,
        "run_id": root.name,
        "plugin_binding": {
            "id": "ckrs", "version": meta.get("version"), "plugin_tree_sha256": tree,
            "runtime_dependency_on_pa_ases": False,
            "identity_basis": "VERSION_AND_CONTENT_TREE_NOT_CACHE_PATH",
        },
        "canonical_report": canon_rel,
        "jit_status": "COMPLETE",
        # Backward-compatible binding fields: present (null when omitted).
        **{field: binding.get(field) for field in BINDING_FIELDS},
        "binding": {
            **{field: binding.get(field) for field in BINDING_FIELDS},
            "strict_mode": binding_info["strict_mode"],
            "complete": binding_info["complete"],
            "status": binding_info["status"],
            "missing_fields": binding_info["missing_fields"],
            "required_fields": binding_info["required_fields"],
        },
        "digests": {
            "brief": _sha(brief_path), "jit_state": _sha(jit_path),
            "query_summary": _sha(qs_path), "report_audit": _sha(audit_path),
            "delivery_manifest": manifest_check["manifest_sha256"],
            "canonical_report": canon_sha,
            "query_ledgers": [
                {"ref": x["ref"], "sha256": x["sha256"]} for x in ledgers],
        },
        "evidence_ref": ev_ref, "evidence_digest": ev_digest,
        "checks": {
            "v050_contract_shape": True, "no_legacy_0_6_artifacts": True,
            "brief_jit_bound": True, "jit_complete": True,
            "required_nodes_done": True, "triggered_o6_consistent": True,
            "query_summary_matches_ledgers": True,
            "report_audit_consistent": True, "manifest_verified": True,
            "canonical_report_bound": True,
            "strict_guard_verified": True,
            "binding_complete": binding_info["complete"],
            "binding_strict": binding_info["strict_mode"],
        },
        "warnings": list(audit.get("warnings") or []),
        "limitations": [
            "Structural file/hash consistency only; semantic truth and research quality are NOT_ASSESSED.",
            "LOCAL_TEST_ENV_ONLY_STRUCTURAL; host_authenticity_verified=false.",
        ],
    }
    if a.strict_binding:
        out["binding"]["status"] = "COMPLETE"
    return out


def cmd_tree_pin_verify(argv, context):
    parser = argparse.ArgumentParser(prog="ckrs tree-pin-verify")
    parser.add_argument("--root", type=Path, default=None)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--out", type=Path, default=None)
    try:
        a = parser.parse_args(argv)
    except SystemExit as exc:
        raise CliError("BAD_ARGUMENTS", "tree-pin-verify 參數錯誤", 2) from exc
    root = a.root if a.root is not None else Path(context["plugin_root"])
    try:
        result = _TREE_PIN.verify_tree_pin(root, a.expected)
    except ValueError as exc:
        code = str(getattr(exc, "code", "TREE_PIN_ERROR"))
        raise CliError(code, str(exc), 2, {"pin_code": code}) from exc
    if a.out is not None:
        write_json_atomic(a.out / "tree-pin-result.json", result)
    body = {
        "ok": result["ok"],
        "kind": "TreePinVerificationReceipt",
        "result": result,
    }
    return (body, 0 if result["ok"] else 1)


def register(api) -> None:
    api.command("aes-handoff", cmd_aes_handoff,
                "唯讀匯出 CKRS v0.5 run 的 AES research handoff（候選 add-on）")
    api.command("tree-pin-verify", cmd_tree_pin_verify,
                "驗證 plugin tree SHA-256 與已登錄/提供 pin（前綴或完整）")
