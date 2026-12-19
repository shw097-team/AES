"""Portable delivery manifests, manifest verification and ledger summaries."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .core import (
    CliError, is_reparse_point, read_file_checked, sha256_bytes,
    utc_now, write_json_atomic,
)


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


MANIFEST_CONTROL_NAMES = frozenset({
    "closeout-receipt.json", "research-gate.json",
    "host-capabilities.json", "host-activation.json",
    "host-completion.json", "tool-budget.json",
})


def _safe_rel(value: str) -> str | None:
    text = str(value or "").replace("\\", "/").strip()
    if not text or text.startswith("/") or ":" in text:
        return None
    p = Path(text)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return None
    return p.as_posix()


def _read_json_checked(path: Path, label: str) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=16 * 1024 * 1024)
    try:
        obj = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("JSON_INVALID", f"{label} JSON 無效：{exc}", 2) from exc
    if not isinstance(obj, dict):
        raise CliError("JSON_INVALID", f"{label} 必須是 object", 2)
    return obj


def _scan_run(root: Path, exclude: set[Path] | None = None,
              ignore_names: frozenset[str] = frozenset()):
    """Return (relative_posix_path -> Path, errors) without following links."""
    exclude = {p.resolve() for p in (exclude or set())}
    root = root.resolve()
    if not root.is_dir():
        raise CliError("RUN_DIR_MISSING", f"run dir 不存在：{root}", 2)
    if is_reparse_point(root):
        raise CliError("RUN_DIR_UNSAFE", "run dir 不可為 symlink/reparse", 3)
    result: dict[str, Path] = {}
    errors: list[str] = []

    def walk(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name.lower())
        except OSError as exc:
            errors.append(f"SCAN_ERROR:{directory.name}:{exc}")
            return
        for entry in entries:
            p = Path(entry.path)
            if is_reparse_point(p):
                errors.append("REPARSE_UNSUPPORTED:" + p.relative_to(root).as_posix())
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    walk(p)
                elif entry.is_file(follow_symlinks=False):
                    if p.resolve() in exclude:
                        continue
                    if p.name in ignore_names:
                        continue
                    rel = p.relative_to(root).as_posix()
                    result[rel] = p
            except OSError as exc:
                errors.append(
                    "ENTRY_ERROR:" + p.relative_to(root).as_posix() + ":" + str(exc))

    walk(root)
    return dict(sorted(result.items())), errors


def _file_row(path: Path, rel: str, role: str) -> dict:
    data = path.read_bytes()
    return {
        "path": rel,
        "role": role,
        "bytes": len(data),
        "sha256": sha256_bytes(data),
    }


def cmd_manifest_build(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs manifest-build", add_help=False)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--canonical-report")
    ns = p.parse_args(args)
    root = ns.run_dir.resolve()
    out_path = ns.out.resolve()
    files, scan_errors = _scan_run(
        root, {out_path}, MANIFEST_CONTROL_NAMES)
    issues = list(scan_errors)
    if ns.canonical_report:
        canonical = _safe_rel(ns.canonical_report)
        if canonical is None:
            raise CliError("UNSAFE_PATH", "canonical report 必須是安全相對路徑", 3)
    elif "research-report.md" in files:
        canonical = "research-report.md"
    elif "answer.md" in files:
        canonical = "answer.md"
    else:
        canonical = None
        issues.append("CANONICAL_REPORT_MISSING")
    if canonical and canonical not in files:
        issues.append("CANONICAL_REPORT_NOT_FOUND:" + canonical)
    rows = []
    for rel, path in files.items():
        if rel == canonical:
            role = "canonical_report"
        elif rel == "source-manifest.json":
            role = "source_manifest"
        elif rel.startswith("evidence/") or rel.endswith("-ledger.json"):
            role = "evidence"
        else:
            role = "artifact"
        rows.append(_file_row(path, rel, role))
    if canonical and canonical in files:
        canonical_sha = next(r["sha256"] for r in rows if r["path"] == canonical)
        for row in rows:
            if row["path"] != canonical and row["sha256"] == canonical_sha:
                issues.append("DUPLICATE_CANONICAL_REPORT:" + row["path"])
        extra_reports = [
            r["path"] for r in rows
            if r["path"] != canonical
            and Path(r["path"]).name in ("research-report.md", "answer.md")
        ]
        for rel in extra_reports:
            issue = "MULTIPLE_CANONICAL_REPORTS:" + rel
            if issue not in issues:
                issues.append(issue)
    manifest = {
        "schema_version": 1,
        "kind": "DeliveryManifest",
        "created_at": utc_now(),
        "root_ref": ".",
        "canonical_report": canonical,
        "file_count": len(rows),
        "total_bytes": sum(r["bytes"] for r in rows),
        "files": rows,
        "control_files_excluded": sorted(MANIFEST_CONTROL_NAMES),
        "issues": sorted(set(issues)),
        "ok": not issues,
    }
    write_json_atomic(out_path, manifest)
    ok = bool(manifest["ok"])
    receipt = {
        "ok": ok,
        "kind": "DeliveryManifestReceipt",
        "manifest_ref": out_path.name,
        "manifest_sha256": sha256_bytes(out_path.read_bytes()),
        "file_count": manifest["file_count"],
        "total_bytes": manifest["total_bytes"],
        "canonical_report": canonical,
        "issues": manifest["issues"],
    }
    return receipt, 0 if ok else 1


def cmd_manifest_verify(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs manifest-verify", add_help=False)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--run-dir", type=Path, required=True)
    ns = p.parse_args(args)
    manifest = _read_json_checked(ns.manifest, "manifest")
    errors: list[str] = []
    if manifest.get("kind") != "DeliveryManifest":
        errors.append("KIND_INVALID")
    root = ns.run_dir.resolve()
    manifest_path = ns.manifest.resolve()
    actual, scan_errors = _scan_run(
        root, {manifest_path}, MANIFEST_CONTROL_NAMES)
    errors.extend(scan_errors)
    listed: dict[str, dict] = {}
    unsafe_paths: list[str] = []
    duplicate_paths: list[str] = []
    for row in manifest.get("files") or []:
        if not isinstance(row, dict):
            errors.append("FILE_ROW_INVALID")
            continue
        raw_path = row.get("path")
        rel = _safe_rel(raw_path) if isinstance(raw_path, str) else None
        if rel is None:
            unsafe_paths.append(str(raw_path))
            continue
        if rel in listed:
            duplicate_paths.append(rel)
            continue
        listed[rel] = row
    errors.extend("UNSAFE_PATH:" + p for p in unsafe_paths)
    errors.extend("DUPLICATE_MANIFEST_PATH:" + p for p in duplicate_paths)
    if manifest.get("root_ref") != ".":
        errors.append("ROOT_REF_INVALID")
    if manifest.get("ok") is not True:
        errors.append("MANIFEST_OK_NOT_TRUE")
    if manifest.get("file_count") != len(listed):
        errors.append("FILE_COUNT_MISMATCH")
    listed_bytes_total = 0
    for rel, row in listed.items():
        value = row.get("bytes")
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append("FILE_ROW_BYTES_MISSING:" + rel)
        else:
            listed_bytes_total += value
    if manifest.get("total_bytes") != listed_bytes_total:
        errors.append("TOTAL_BYTES_MISMATCH")
    missing = sorted(set(listed) - set(actual))
    unlisted = sorted(set(actual) - set(listed))
    hash_mismatch: list[str] = []
    bytes_mismatch: list[str] = []
    for rel in sorted(set(listed) & set(actual)):
        row = listed[rel]
        data = actual[rel].read_bytes()
        if row.get("sha256") != sha256_bytes(data):
            hash_mismatch.append(rel)
        if row.get("bytes") is not None and row.get("bytes") != len(data):
            bytes_mismatch.append(rel)
    errors.extend("MISSING:" + p for p in missing)
    errors.extend("UNLISTED:" + p for p in unlisted)
    errors.extend("HASH_MISMATCH:" + p for p in hash_mismatch)
    errors.extend("BYTES_MISMATCH:" + p for p in bytes_mismatch)
    canonical = manifest.get("canonical_report")
    duplicate_canonical: list[str] = []
    if canonical:
        canonical_rel = _safe_rel(canonical)
        if canonical_rel is None:
            errors.append("CANONICAL_PATH_UNSAFE")
        elif canonical_rel not in listed or canonical_rel not in actual:
            errors.append("CANONICAL_REPORT_MISSING:" + str(canonical_rel))
        else:
            csha = sha256_bytes(actual[canonical_rel].read_bytes())
            for rel, p in actual.items():
                if rel != canonical_rel and sha256_bytes(p.read_bytes()) == csha:
                    duplicate_canonical.append(rel)
            for rel in duplicate_canonical:
                errors.append("DUPLICATE_CANONICAL_REPORT:" + rel)
            for rel in actual:
                if (rel != canonical_rel
                        and Path(rel).name in ("research-report.md", "answer.md")):
                    errors.append("MULTIPLE_CANONICAL_REPORTS:" + rel)
    else:
        errors.append("CANONICAL_REPORT_NOT_DECLARED")
    if manifest.get("issues"):
        errors.extend("MANIFEST_ISSUE:" + str(x) for x in manifest["issues"])
    errors = sorted(set(errors))
    ok = not errors
    result = {
        "ok": ok,
        "kind": "ManifestVerification",
        "manifest_sha256": sha256_bytes(ns.manifest.read_bytes()),
        "file_count_manifest": len(listed),
        "file_count_actual": len(actual),
        "canonical_report": canonical,
        "missing": missing,
        "unlisted": unlisted,
        "hash_mismatch": hash_mismatch,
        "bytes_mismatch": bytes_mismatch,
        "unsafe_paths": unsafe_paths,
        "duplicate_canonical": sorted(set(duplicate_canonical)),
        "errors": errors,
    }
    return result, 0 if ok else 1


def cmd_ledger_summary(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs ledger-summary", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    ns = p.parse_args(args)
    root = ns.state_dir.resolve()
    files, scan_errors = _scan_run(root, set())
    if scan_errors:
        raise CliError("SCAN_UNSAFE", "; ".join(scan_errors[:5]), 3)
    ledger_paths = [
        (rel, path) for rel, path in files.items()
        if Path(rel).name == "query-ledger.json"
    ]
    rows = []
    errors = []
    by_outcome: dict[str, int] = {}
    by_mode: dict[str, int] = {}
    for rel, path in ledger_paths:
        obj = _read_json_checked(path, f"ledger {rel}")
        if obj.get("kind") != "QueryLedger":
            errors.append(f"NOT_QUERY_LEDGER:{rel}")
            continue
        total = obj.get("findings_total")
        if not isinstance(total, int):
            total = len(obj.get("findings") or [])
        outcome = str(obj.get("operation_status") or "UNKNOWN")
        mode = str(obj.get("retrieval_mode") or "unknown")
        by_outcome[outcome] = by_outcome.get(outcome, 0) + 1
        by_mode[mode] = by_mode.get(mode, 0) + 1
        rows.append({
            "ledger_ref": rel,
            "query": obj.get("query"),
            "scope_id": obj.get("scope_id"),
            "created_at": obj.get("created_at"),
            "operation_status": outcome,
            "retrieval_mode": mode,
            "findings_total": total,
            "findings_truncated": bool(obj.get("findings_truncated")),
            "findings_ref": obj.get("findings_ref"),
        })
    rows.sort(key=lambda x: (str(x.get("created_at") or ""), x["ledger_ref"]))
    summary = {
        "schema_version": 1,
        "kind": "QuerySummary",
        "computed_from_ledgers": True,
        "generated_at": utc_now(),
        "state_dir_ref": ".",
        "ledger_count": len(rows),
        "total_hits": sum(int(r["findings_total"]) for r in rows),
        "by_operation_status": dict(sorted(by_outcome.items())),
        "by_retrieval_mode": dict(sorted(by_mode.items())),
        "queries": rows,
        "errors": errors,
        "ok": not errors,
    }
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(ns.out, summary)
    return {
        "ok": summary["ok"],
        "kind": "QuerySummaryReceipt",
        "out_ref": ns.out.name,
        "summary_sha256": sha256_bytes(ns.out.read_bytes()),
        "ledger_count": summary["ledger_count"],
        "total_hits": summary["total_hits"],
        "errors": errors,
    }, 0 if summary["ok"] else 1


def register(api) -> None:
    api.command("manifest-build", cmd_manifest_build,
                "由 run 目錄產生相對路徑 DeliveryManifest")
    api.command("manifest-verify", cmd_manifest_verify,
                "驗證 manifest 的缺檔、未列、hash/bytes drift、重複主報告與路徑安全")
    api.command("ledger-summary", cmd_ledger_summary,
                "從全部 query-ledger.json 重算 query summary")
