"""C02 authorized source discovery, local exact search and session attachments."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from ckrs_runtime.core import (
    CliError, SCHEMA_VERSION, has_reparse_in_existing_path, is_reparse_point,
    read_file_checked, read_json, sha256_bytes, utc_now, write_json_atomic,
)
from ckrs_runtime.orchestration import (
    charge_tool_budget, enforce_research_gate,
)


FAMILIES = ("knowledge", "memory", "web")
VALUE_RE = re.compile(
    r"(?:value|值|答案|代號)\s*[:=：]\s*([A-Za-z0-9._-]+)", re.IGNORECASE)


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _same_path(a: Path, b: Path) -> bool:
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(
        str(Path(b).resolve()))


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _load_registry(path: Path):
    raw_bytes, resolved, truncated = read_file_checked(path)
    if truncated:
        raise CliError("REGISTRY_TOO_LARGE", "root registry 超過大小限制", 2)
    try:
        data = json.loads(raw_bytes.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("REGISTRY_INVALID", f"registry JSON 無效：{exc}", 2) from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise CliError("REGISTRY_INVALID", "registry schema_version 必須為 1", 2)
    scope_id = data.get("scope_id")
    if not isinstance(scope_id, str) or not scope_id.strip():
        raise CliError("REGISTRY_INVALID", "registry 缺 scope_id", 2)
    base_raw = data.get("allowed_base", ".")
    base = Path(base_raw)
    if not base.is_absolute():
        base = resolved.parent / base
    if not base.exists() or has_reparse_in_existing_path(base):
        raise CliError("REGISTRY_BASE", f"allowed_base 不安全或不存在：{base}", 3)
    base = base.resolve()
    if not base.is_dir():
        raise CliError("REGISTRY_BASE", "allowed_base 必須是目錄", 2)
    roots = data.get("roots")
    if not isinstance(roots, list):
        raise CliError("REGISTRY_INVALID", "registry roots 必須是 list", 2)
    seen = set()
    normalized = []
    for idx, root in enumerate(roots):
        if not isinstance(root, dict):
            raise CliError("REGISTRY_INVALID", f"roots[{idx}] 不是 object", 2)
        missing = [
            k for k in (
                "root_id", "family", "owner", "scope", "enabled",
                "authorized", "evidence_ref", "path", "kind")
            if k not in root
        ]
        if missing:
            raise CliError(
                "REGISTRY_INVALID",
                f"roots[{idx}] 缺欄位 {','.join(missing)}", 2)
        rid = str(root["root_id"])
        if rid in seen:
            raise CliError("REGISTRY_INVALID", f"root_id 重複：{rid}", 2)
        seen.add(rid)
        if root["family"] not in FAMILIES:
            raise CliError("REGISTRY_INVALID",
                           f"{rid} family 不合法：{root['family']}", 2)
        normalized.append({**root, "root_id": rid})
    return {
        "registry_path": str(resolved),
        "scope_id": scope_id,
        "allowed_base": base,
        "roots": normalized,
        "truncated": False,
    }


def _has_reparse_between(path: Path, base: Path) -> bool:
    cur = Path(path)
    base_str = os.path.normcase(str(base.resolve()))
    while True:
        if cur.exists() or cur.is_symlink():
            if is_reparse_point(cur):
                return True
        if os.path.normcase(str(cur)) == base_str:
            return False
        if cur.parent == cur:
            return False
        cur = cur.parent


def _walk_safe(root: Path):
    files: list[Path] = []
    blocked: list[dict] = []

    def walk(directory: Path):
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name.lower())
        except OSError as exc:
            blocked.append({"path": str(directory), "reason": f"SCAN_ERROR:{exc}"})
            return
        for entry in entries:
            p = Path(entry.path)
            if is_reparse_point(p):
                blocked.append({
                    "path": p.relative_to(root).as_posix(),
                    "reason": "REPARSE_POINT",
                })
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    walk(p)
                elif entry.is_file(follow_symlinks=False):
                    resolved = p.resolve(strict=True)
                    if _inside(resolved, root):
                        files.append(resolved)
                    else:
                        blocked.append({
                            "path": p.relative_to(root).as_posix(),
                            "reason": "PATH_ESCAPE",
                        })
            except OSError as exc:
                blocked.append({
                    "path": p.relative_to(root).as_posix(),
                    "reason": f"ENTRY_ERROR:{exc}",
                })

    walk(root)
    return sorted(files), blocked


def _search_files_raw(query: str, files: list[Path]):
    """Return (matches[(path,line,col,text)], engine, errors)."""
    if not files:
        return [], "none", []
    errors: list[dict] = []
    rg = shutil.which("rg")
    if rg:
        matches = []
        prefix = [rg, "--json", "--ignore-case", "--fixed-strings",
                  "--no-config", "--color", "never", "--", query]

        def argv_units(args: list[str]) -> int:
            # list2cmdline models Windows quoting; UTF-16 code units model
            # the CreateProcess command-line limit (including non-BMP chars).
            return len(subprocess.list2cmdline(args).encode(
                "utf-16-le", "surrogatepass")) // 2

        # Windows CreateProcess limits command lines to ~32K UTF-16 chars.
        # Chunk by full serialized command length instead of a fixed file count.
        batches: list[list[Path]] = []
        current: list[Path] = []
        current_units = argv_units(prefix)
        hard_safe_units = 24000
        for path in files:
            candidate = current + [path]
            units = argv_units(prefix + [str(p) for p in candidate])
            if current and units > hard_safe_units:
                batches.append(current)
                current = [path]
                current_units = argv_units(prefix + [str(path)])
            else:
                current = candidate
                current_units = units
            if current_units > hard_safe_units:
                errors.append({
                    "engine": "ripgrep", "exit": None,
                    "stderr": "SINGLE_PATH_ARGV_TOO_LONG",
                })
                current = []
                current_units = argv_units(prefix)
        if current:
            batches.append(current)

        for chunk in batches:
            command = prefix + [str(p) for p in chunk]
            try:
                proc = subprocess.run(
                    command, capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=30, check=False)
            except OSError as exc:
                errors.append({
                    "engine": "ripgrep", "exit": None,
                    "stderr": f"SPAWN_OSERROR: {exc}",
                })
                continue
            if proc.returncode not in (0, 1):
                errors.append({"engine": "ripgrep", "exit": proc.returncode,
                               "stderr": (proc.stderr or "")[-400:]})
                continue
            for line in (proc.stdout or "").splitlines():
                try:
                    event = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                if event.get("type") != "match":
                    continue
                data = event.get("data") or {}
                pth = (data.get("path") or {}).get("text")
                line_no = data.get("line_number")
                subs = data.get("submatches") or []
                text = (data.get("lines") or {}).get("text", "").rstrip("\r\n")
                if not pth or not isinstance(line_no, int) or not subs:
                    continue
                col = int(subs[0].get("start", 0)) + 1
                matches.append((Path(pth), line_no, col, text))
        if matches or not errors:
            return matches, "ripgrep", errors
        # Fall through to literal fallback only if ripgrep errored; the
        # fallback is explicitly labeled, never reported as ripgrep.
    matches = []
    for p in files:
        try:
            raw = p.read_bytes()[:4 * 1024 * 1024]
        except OSError:
            continue
        text = raw.decode("utf-8-sig", errors="replace")
        low_q = query.casefold()
        for line_no, line in enumerate(text.splitlines(), start=1):
            pos = line.casefold().find(low_q)
            if pos >= 0:
                matches.append((p, line_no, pos + 1, line.strip()))
    return matches, "python_fallback", errors


def _locator_for(path: Path, root: Path, line: int, col: int,
                 root_id: str, family: str, kind: str) -> dict:
    resolved = path.resolve()
    if root.is_file():
        rel = root.name
    else:
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            rel = resolved.name
    return {
        "kind": kind,
        "root_id": root_id,
        "family": family,
        "path": rel,
        "line": line,
        "column": col,
    }


def _evaluate_root(root: dict, base: Path, query: str):
    summary = {
        "root_id": root["root_id"],
        "family": root["family"],
        "owner": root["owner"],
        "scope": root["scope"],
        "evidence_ref": root["evidence_ref"],
        "kind": root["kind"],
        "enabled": bool(root["enabled"]),
        "authorized": bool(root["authorized"]),
        "query": query,
        "attempted": False,
        "outcome": "SKIPPED",
        "result_count": 0,
        "locators": [],
        "reason": None,
        "blocked_reparse": [],
    }
    findings = []
    engine = "none"
    if not root["enabled"]:
        summary["reason"] = "DISABLED"
        return summary, findings, engine
    if not root["authorized"]:
        summary["reason"] = "NOT_AUTHORIZED"
        return summary, findings, engine
    summary["attempted"] = True
    rel_str = str(root["path"])
    rel = Path(rel_str)
    if rel.is_absolute() or ".." in rel.parts or not rel_str.strip():
        summary["outcome"] = "ACCESS_DENIED"
        summary["reason"] = "PATH_OUTSIDE_ALLOWED_BASE"
        return summary, findings, engine
    raw = base / rel
    if _has_reparse_between(raw, base):
        summary["outcome"] = "ACCESS_DENIED"
        summary["reason"] = "REPARSE_OR_SYMLINK"
        return summary, findings, engine
    if not raw.exists() and not raw.is_symlink():
        summary["outcome"] = "UNAVAILABLE"
        summary["reason"] = "PATH_MISSING"
        return summary, findings, engine
    if is_reparse_point(raw):
        summary["outcome"] = "ACCESS_DENIED"
        summary["reason"] = "REPARSE_OR_SYMLINK"
        return summary, findings, engine
    try:
        resolved = raw.resolve(strict=True)
    except OSError:
        summary["outcome"] = "UNAVAILABLE"
        summary["reason"] = "PATH_UNREADABLE"
        return summary, findings, engine
    if not _inside(resolved, base):
        summary["outcome"] = "ACCESS_DENIED"
        summary["reason"] = "PATH_OUTSIDE_ALLOWED_BASE"
        return summary, findings, engine
    if resolved.is_file():
        files, blocked = [resolved], []
        root_for_rel = resolved
    elif resolved.is_dir():
        files, blocked = _walk_safe(resolved)
        root_for_rel = resolved
    else:
        summary["outcome"] = "UNAVAILABLE"
        summary["reason"] = "NOT_FILE_OR_DIRECTORY"
        return summary, findings, engine
    summary["blocked_reparse"] = blocked[:20]
    summary["blocked_reparse_total"] = len(blocked)
    matches, engine, errors = _search_files_raw(query, files)
    summary["engine_errors"] = errors[:10]
    if errors and not matches:
        summary["outcome"] = "ERROR"
        summary["reason"] = "SEARCH_ENGINE_ERROR"
        return summary, findings, engine
    for p, line, col, text in matches:
        locator = _locator_for(
            p, root_for_rel, line, col, root["root_id"], root["family"],
            str(root["kind"]))
        findings.append({
            "excerpt": text[:800],
            "locator": locator,
            "origin_key": f"{root['family']}:{root['root_id']}",
        })
    summary["locators"] = [f["locator"] for f in findings]
    summary["result_count"] = len(findings)
    if findings and errors:
        summary["outcome"] = "PARTIAL"
        summary["reason"] = "SEARCH_ENGINE_PARTIAL"
    elif findings:
        summary["outcome"] = "HIT"
    elif blocked:
        summary["outcome"] = "PARTIAL"
        summary["reason"] = "SOME_PATHS_BLOCKED"
    else:
        summary["outcome"] = "NO_MATCH"
    return summary, findings, engine


def _family_coverage(raw_families: dict[str, list[dict]]) -> list[dict]:
    coverage = []
    for family in FAMILIES:
        roots = raw_families.get(family, [])
        if not roots:
            coverage.append({
                "family": family, "attempted": False,
                "outcome": "NOT_CONFIGURED", "result_count": 0,
                "locators": [], "sources": [],
            })
            continue
        outcomes = [r["outcome"] for r in roots]
        attempted = any(r["attempted"] for r in roots)
        if "HIT" in outcomes:
            outcome = "HIT"
        elif "ERROR" in outcomes:
            outcome = "ERROR"
        elif "ACCESS_DENIED" in outcomes:
            outcome = "ACCESS_DENIED"
        elif "PARTIAL" in outcomes:
            outcome = "PARTIAL"
        elif "NO_MATCH" in outcomes:
            outcome = "NO_MATCH"
        elif all(x == "SKIPPED" for x in outcomes):
            outcome = "SKIPPED"
        elif "UNAVAILABLE" in outcomes:
            outcome = "UNAVAILABLE"
        else:
            outcome = "PARTIAL"
        locators = [loc for r in roots for loc in r["locators"]]
        coverage.append({
            "family": family, "attempted": attempted, "outcome": outcome,
            "result_count": sum(r["result_count"] for r in roots),
            "locators": locators, "sources": roots,
        })
    return coverage


def _conflicts(query: str, findings: list[dict]) -> list[dict]:
    values: dict[str, list[dict]] = {}
    for finding in findings:
        match = VALUE_RE.search(finding["excerpt"])
        if match:
            values.setdefault(match.group(1), []).append(finding["locator"])
    if len(values) <= 1:
        return []
    ordered = sorted(values.items())
    return [{
        "query": query,
        "status": "CONFLICT",
        "values": [
            {"value": value, "count": len(locs), "locators": locs}
            for value, locs in ordered
        ],
        "evidence_refs": [loc for _, locs in ordered for loc in locs],
        "comparison": {
            "rule": "explicit_value_conflict",
            "resolution": "UNRESOLVED_NO_VOTE",
        },
    }]


def _attachment_specs(ns, registry_path: Path):
    specs = []
    for raw in ns.attachment or []:
        p = Path(raw)
        specs.append({
            "id": p.stem, "name": p.name, "path": str(p), "mounted": True,
            "base": None,
        })
    if ns.attachments_json:
        manifest_path = Path(ns.attachments_json)
        raw_bytes, resolved, _ = read_file_checked(manifest_path)
        try:
            manifest = json.loads(raw_bytes.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise CliError("ATTACHMENT_MANIFEST",
                           f"附件 manifest 無效：{exc}", 2) from exc
        items = manifest.get("attachments") if isinstance(manifest, dict) else None
        if not isinstance(items, list):
            raise CliError("ATTACHMENT_MANIFEST", "attachments 必須是 list", 2)
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or Path(str(item.get("path", ""))).name)
            specs.append({
                "id": str(item.get("id") or f"attachment-{idx + 1}"),
                "name": name,
                "path": item.get("path"),
                "mounted": item.get("mounted", True) is not False,
                "has_bytes": item.get("has_bytes", True) is not False,
                "base": resolved.parent,
            })
    return specs


def _run_attachments(specs: list[dict], query: str):
    summaries = []
    findings = []
    engines = []
    for spec in specs:
        summary = {
            "id": spec["id"], "name": spec["name"], "query": query,
            "attempted": False, "outcome": "MISSING", "result_count": 0,
            "locators": [], "reason": None,
        }
        items = []
        if not spec["mounted"]:
            summary["reason"] = "NOT_MOUNTED"
            summaries.append(summary)
            continue
        raw_path = spec.get("path")
        if not raw_path:
            summary["reason"] = "NO_PATH"
            summaries.append(summary)
            continue
        p = Path(str(raw_path))
        if not p.is_absolute() and spec.get("base"):
            p = Path(spec["base"]) / p
        if has_reparse_in_existing_path(p):
            summary["outcome"] = "ACCESS_DENIED"
            summary["reason"] = "REPARSE_OR_SYMLINK"
            summaries.append(summary)
            continue
        if not p.exists() or not p.is_file():
            summary["reason"] = "FILE_MISSING"
            summaries.append(summary)
            continue
        if spec.get("has_bytes") is False or p.stat().st_size == 0:
            summary["outcome"] = "UNAVAILABLE"
            summary["reason"] = "NO_BYTES"
            summaries.append(summary)
            continue
        resolved = p.resolve(strict=True)
        summary["attempted"] = True
        matches, engine, errors = _search_files_raw(query, [resolved])
        engines.append(engine)
        for _, line, col, text in matches:
            locator = {
                "kind": "session_attachment",
                "attachment_id": spec["id"],
                "name": spec["name"],
                "line": line,
                "column": col,
                "uri": (
                    f"session-attachment:{spec['id']}:{spec['name']}:"
                    f"{line}:{col}"),
            }
            findings.append({
                "excerpt": text[:800],
                "locator": locator,
                "origin_key": f"session-attachment:{spec['id']}",
            })
            summary["locators"].append(locator)
        summary["result_count"] = len(matches)
        summary["engine_errors"] = errors[:10]
        if errors and not matches:
            summary["outcome"] = "ERROR"
            summary["reason"] = "SEARCH_ENGINE_ERROR"
        elif errors and matches:
            summary["outcome"] = "PARTIAL"
            summary["reason"] = "SEARCH_ENGINE_PARTIAL"
        else:
            summary["outcome"] = "HIT" if matches else "NO_MATCH"
        summaries.append(summary)
    return summaries, findings, engines


def cmd_search(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs search", add_help=False)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--query", required=True)
    parser.add_argument("--scope-id")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--attachment", action="append")
    parser.add_argument("--attachments-json")
    parser.add_argument("--max-findings", type=int, default=None,
                        help="限制 ledger 內 findings 數量")
    parser.add_argument("--summary-only", action="store_true",
                        help="只落 query-ledger/roots-snapshot，不落 findings-full")
    parser.add_argument("--drilldown", action="store_true",
                        help="明確 drilldown 時才落 findings-full.json")
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--actor")
    ns = parser.parse_args(args)
    if ns.max_findings is not None and ns.max_findings < 0:
        raise CliError("BAD_ARGUMENTS", "--max-findings 必須 >= 0", 2)
    if ns.summary_only and ns.drilldown:
        raise CliError("BAD_ARGUMENTS",
                       "--summary-only 與 --drilldown 不可同時使用", 2)
    query = ns.query.strip()
    if not query:
        raise CliError("QUERY_EMPTY", "query 不得為空", 2)
    registry = _load_registry(ns.registry)
    if ns.scope_id and ns.scope_id != registry["scope_id"]:
        raise CliError(
            "SCOPE_MISMATCH",
            f"要求 scope {ns.scope_id!r}，但 registry 為 {registry['scope_id']!r}",
            3)
    specs = _attachment_specs(ns, Path(registry["registry_path"]))
    if ns.out is not None:
        out_candidate = Path(ns.out)
        if out_candidate.exists() and out_candidate.is_symlink():
            raise CliError(
                "OUTPUT_UNSAFE", f"拒絕 symlink 輸出：{out_candidate}", 3)
    budget = None
    if ns.run_dir is not None:
        enforce_research_gate(ns.run_dir, "search", ns.actor)
        budget = charge_tool_budget(
            ns.run_dir, "search", queries=1, drilldown=bool(ns.drilldown))
    root_summaries = []
    all_findings = []
    engines = []
    raw_families = {f: [] for f in FAMILIES}
    for root in registry["roots"]:
        summary, findings, engine = _evaluate_root(
            root, registry["allowed_base"], query)
        root_summaries.append(summary)
        raw_families[summary["family"]].append(summary)
        all_findings.extend(findings)
        if engine != "none":
            engines.append(engine)
    att_summaries, att_findings, att_engines = _run_attachments(specs, query)
    all_findings.extend(att_findings)
    engines.extend(att_engines)
    coverage = _family_coverage(raw_families)
    conflicts = _conflicts(query, all_findings)
    engine = ("ripgrep" if "ripgrep" in engines else
              "python_fallback" if engines else "none")
    if ns.summary_only:
        limit = 0
    elif ns.drilldown:
        limit = 0 if ns.max_findings is None else ns.max_findings
    else:
        limit = ns.max_findings
    truncated = limit is not None and len(all_findings) > limit
    persist_full = (
        ns.drilldown
        or (not ns.summary_only and ns.max_findings is not None and truncated)
    )
    findings_ref = "findings-full.json" if persist_full else None
    # Bound every match-derived summary array; full hits live in
    # findings-full.json only on explicit drilldown or bounded legacy export.
    summary_locator_cap = (
        20 if ns.summary_only or ns.drilldown
        else 10**9 if limit is None
        else max(20, min(limit, 100)))

    def _cap_locs(obj: dict, cap: int) -> None:
        locs = obj.get("locators", [])
        obj["locators_total"] = len(locs)
        obj["locators_truncated"] = len(locs) > cap
        obj["locators"] = locs[:cap]

    for item in root_summaries + att_summaries:
        _cap_locs(item, summary_locator_cap)
    for item in coverage:
        _cap_locs(item, summary_locator_cap)
    for conflict in conflicts:
        refs = conflict.get("evidence_refs", [])
        conflict["evidence_refs_total"] = len(refs)
        conflict["evidence_refs_truncated"] = len(refs) > summary_locator_cap
        conflict["evidence_refs"] = refs[:summary_locator_cap]
        for value in conflict.get("values", []):
            locs = value.get("locators", [])
            value["locators_total"] = len(locs)
            value["locators_truncated"] = len(locs) > summary_locator_cap
            value["locators"] = locs[:summary_locator_cap]
    if (any(r.get("outcome") == "ERROR" for r in root_summaries + att_summaries)
            and not all_findings):
        operation_status = "ERROR"
    elif any(r.get("blocked_reparse") or r.get("outcome") in {"PARTIAL", "ERROR"}
             for r in root_summaries + att_summaries):
        operation_status = "PARTIAL"
    else:
        operation_status = "SUCCESS"
    retrieval_mode = ("none" if engine == "none" else
                      "exact_lexical_ripgrep" if engine == "ripgrep" else
                      "exact_lexical_python_fallback")
    scope_limitations = [
        "C02 source discovery/exact lexical query only; evidence verification and synthesis are C07",
    ]
    if any(r.get("family") == "web" and r.get("attempted") for r in root_summaries):
        scope_limitations.append(
            "Local web snapshots are fixture sources, not public U1 network fetches")
    blocked_roots = sum(1 for r in root_summaries if r.get("blocked_reparse"))
    if blocked_roots:
        scope_limitations.append(
            f"{blocked_roots} root(s) contained blocked reparse/path entries; outcome is PARTIAL")
    denied = [r for r in root_summaries if r.get("outcome") in {"ACCESS_DENIED", "SKIPPED"}]
    unavailable = [r for r in root_summaries if r.get("outcome") == "UNAVAILABLE"]
    if denied:
        scope_limitations.append(f"{len(denied)} root(s) unauthorized/disabled")
    if unavailable:
        scope_limitations.append(f"{len(unavailable)} root(s) unavailable")
    incomplete_atts = [a for a in att_summaries if a.get("outcome") in {"MISSING", "UNAVAILABLE"}]
    if incomplete_atts:
        scope_limitations.append(f"{len(incomplete_atts)} attachment(s) missing/empty")
    errored_atts = [a for a in att_summaries if a.get("outcome") in {"ERROR", "PARTIAL"}]
    if errored_atts:
        scope_limitations.append(f"{len(errored_atts)} attachment(s) had search-engine errors")
    if ns.summary_only and all_findings:
        scope_limitations.append(
            f"summary-only: returned 0 of {len(all_findings)} findings; full findings deferred until explicit --drilldown")
    elif ns.drilldown:
        scope_limitations.append(
            f"drilldown: materialized {len(all_findings)} findings at findings-full.json; returned {limit if limit is not None else len(all_findings)} in ledger")
    elif truncated:
        if ns.out:
            scope_limitations.append(
                f"returned {limit} of {len(all_findings)} findings; full findings at findings-full.json")
        else:
            scope_limitations.append(
                f"returned {limit} of {len(all_findings)} findings; rerun with --out --drilldown to persist full findings")
    ledger = {
        "schema_version": SCHEMA_VERSION,
        "kind": "QueryLedger",
        "created_at": utc_now(),
        "scope_id": registry["scope_id"],
        "registry_ref": Path(str(registry["registry_path"])).name,
        "registry_basis": "caller_authorized_external_basename_only",
        "query": query,
        "engine": engine,
        "roots": root_summaries,
        "coverage": coverage,
        "session_attachments": att_summaries,
        "findings": all_findings if limit is None else all_findings[:limit],
        "findings_total": len(all_findings),
        "findings_returned": (len(all_findings) if limit is None
                              else min(len(all_findings), limit)),
        "findings_truncated": truncated,
        "findings_ref": findings_ref if (persist_full and ns.out) else None,
        "drilldown": {
            "required": bool(all_findings) and (ns.summary_only or truncated),
            "materialized": bool(persist_full and ns.out),
            "mode": "rerun_search_with_--drilldown",
            "artifact_ref": findings_ref if persist_full and ns.out else None,
        },
        "conflicts": conflicts,
        "operation_status": operation_status,
        "retrieval_mode": retrieval_mode,
        "scope_limitations": scope_limitations,
        # Compatibility alias for 0.3.x readers; new code should use the
        # separate operation_status / retrieval_mode / scope_limitations.
        "status": "LIMITED",
        "limitations": scope_limitations,
    }
    if ns.out:
        out = Path(ns.out)
        if out.exists() and out.is_symlink():
            raise CliError("OUTPUT_UNSAFE", f"拒絕 symlink 輸出：{out}", 3)
        out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(out / "query-ledger.json", ledger)
        full_path = out / "findings-full.json"
        if persist_full:
            write_json_atomic(full_path, {
                "schema_version": SCHEMA_VERSION,
                "kind": "QueryFindingsFull",
                "query": query,
                "findings_total": len(all_findings),
                "findings": all_findings,
            })
        else:
            if full_path.is_file() and not full_path.is_symlink():
                full_path.unlink()
        write_json_atomic(out / "roots-snapshot.json", {
            "schema_version": SCHEMA_VERSION,
            "kind": "RootDiscoverySnapshot",
            "at": ledger["created_at"],
            "scope_id": registry["scope_id"],
            "query": query,
            "roots": root_summaries,
        })
        artifacts = [
            {
                "path": name,
                "sha256": sha256_bytes((out / name).read_bytes()),
                "bytes": (out / name).stat().st_size,
            }
            for name in ("query-ledger.json", "roots-snapshot.json",
                         "findings-full.json")
            if (out / name).is_file()
        ]
        receipt = {
            "ok": True,
            "kind": "SearchReceipt",
            "scope_id": ledger["scope_id"],
            "query": query,
            "operation_status": operation_status,
            "retrieval_mode": retrieval_mode,
            "findings_total": ledger["findings_total"],
            "findings_returned": ledger["findings_returned"],
            "findings_truncated": ledger["findings_truncated"],
            "findings_ref": ledger["findings_ref"],
            "drilldown": ledger["drilldown"],
            "artifacts": artifacts,
            "scope_limitations": scope_limitations,
        }
        if budget is not None:
            receipt["budget"] = budget
        else:
            receipt["treatment_class"] = "NON_RESEARCH_ATOMIC"
        return receipt
    receipt = {"ok": True, "ledger": ledger}
    if budget is not None:
        receipt["budget"] = budget
    else:
        receipt["treatment_class"] = "NON_RESEARCH_ATOMIC"
    return receipt


def cmd_search_batch(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs search-batch", add_help=False)
    parser.add_argument("--registry", type=Path, required=True)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--queries-json")
    src.add_argument("--queries-file", type=Path)
    parser.add_argument("--scope-id")
    parser.add_argument("--summary-only", action="store_true",
                        help="相容旗標：search-batch 一律只回 summary receipt")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--actor")
    parser.add_argument("--non-research-atomic", action="store_true")
    ns = parser.parse_args(args)
    if ns.run_dir is not None and ns.non_research_atomic:
        raise CliError(
            "BAD_ARGUMENTS",
            "--run-dir 與 --non-research-atomic 不可同時使用", 2)
    if ns.run_dir is None and not ns.non_research_atomic:
        raise CliError(
            "ORCHESTRATION_REQUIRED",
            "search-batch 需要 --run-dir；相容舊 raw batch 必須顯式 "
            "--non-research-atomic（不是研究 treatment）", 3)
    raw = (ns.queries_file.read_text(encoding="utf-8-sig")
           if ns.queries_file is not None else ns.queries_json)
    try:
        decoded = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise CliError("BAD_ARGUMENTS", f"queries JSON 無效：{exc}", 2) from exc
    if isinstance(decoded, dict):
        decoded = decoded.get("queries")
    if not isinstance(decoded, list) or not (2 <= len(decoded) <= 8):
        raise CliError("BAD_ARGUMENTS", "queries 必須是 2..8 個字串的陣列", 2)
    queries = []
    for item in decoded:
        if not isinstance(item, str) or not item.strip():
            raise CliError("BAD_ARGUMENTS", "每個 query 必須是非空字串", 2)
        queries.append(item.strip())
    submitted_query_count = len(queries)
    unique_queries = []
    seen_query_keys = set()
    for query in queries:
        key = query.casefold()
        if key not in seen_query_keys:
            seen_query_keys.add(key)
            unique_queries.append(query)
    queries = unique_queries
    registry = _load_registry(ns.registry)
    if ns.scope_id and ns.scope_id != registry["scope_id"]:
        raise CliError(
            "SCOPE_MISMATCH",
            f"要求 scope {ns.scope_id!r}，但 registry 為 {registry['scope_id']!r}", 3)
    out = ns.out
    if out.exists():
        raise CliError("OUT_EXISTS", f"batch out 已存在：{out}", 2)
    budget = None
    if ns.run_dir is not None:
        enforce_research_gate(ns.run_dir, "search-batch", ns.actor)
        unique_count = len({q.casefold() for q in queries})
        budget = charge_tool_budget(
            ns.run_dir, "search-batch", queries=unique_count,
            drilldown=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = Path(tempfile.mkdtemp(prefix=".search-batch-", dir=str(out.parent)))
    try:
        rows = []
        deduped: dict[str, dict] = {}
        hit_queries = 0
        no_match_queries = 0
        source_truncated = False
        for index, query in enumerate(queries, start=1):
            slug = f"q{index:02d}"
            qout = tmp_out / slug
            search_args = [
                "--registry", str(ns.registry),
                "--query", query,
                "--summary-only",
                "--out", str(qout),
            ]
            if ns.scope_id:
                search_args.extend(["--scope-id", ns.scope_id])
            receipt = cmd_search(search_args, {})
            ledger_path = qout / "query-ledger.json"
            ledger = read_json(ledger_path)
            status = ledger.get("operation_status") or "UNKNOWN"
            total = ledger.get("findings_total")
            if not isinstance(total, int):
                total = len(ledger.get("findings") or [])
            if status in ("SUCCESS", "PARTIAL") and total > 0:
                hit_queries += 1
                outcome = "HIT"
            elif status == "SUCCESS" and total == 0:
                no_match_queries += 1
                outcome = "NO_MATCH"
            else:
                outcome = "LIMITED"
            for root in ledger.get("roots") or []:
                if root.get("locators_truncated"):
                    source_truncated = True
                for loc in root.get("locators") or []:
                    if not isinstance(loc, dict):
                        continue
                    key = "|".join(str(loc.get(k, "")) for k in (
                        "root_id", "path", "line", "column"))
                    if key not in deduped:
                        deduped[key] = dict(loc)
            rows.append({
                "slug": slug,
                "query": query,
                "ledger_ref": f"{slug}/query-ledger.json",
                "operation_status": status,
                "query_outcome": outcome,
                "retrieval_mode": ledger.get("retrieval_mode") or "unknown",
                "findings_total": total,
                "findings_truncated": bool(ledger.get("findings_truncated")),
                "receipt_ok": bool(receipt.get("ok")),
            })
        locators = [deduped[k] for k in sorted(deduped)]
        batch = {
            "schema_version": SCHEMA_VERSION,
            "kind": "SearchBatchLedger",
            "created_at": utc_now(),
            "scope_id": ns.scope_id or "",
            "query_count": submitted_query_count,
            "submitted_query_count": submitted_query_count,
            "executed_query_count": len(rows),
            "duplicate_queries_collapsed": submitted_query_count - len(rows),
            "hit_queries": hit_queries,
            "no_match_queries": no_match_queries,
            "queries": rows,
            "locators_total_raw": sum(r["findings_total"] for r in rows),
            "deduped_locator_count": (
                None if source_truncated else len(locators)),
            "deduped_locator_count_observed": len(locators),
            "dedupe_source_truncated": source_truncated,
            "dedupe_complete": not source_truncated,
            "deduped_locators": locators[:200],
            "locators_truncated": len(locators) > 200,
            "limitations": [
                "search-batch is exact lexical retrieval only; not semantic/verified truth",
                "per-query ledgers remain canonical; batch ledger is a compact summary",
            ],
        }
        if source_truncated:
            batch["limitations"].append(
                "root locator cap truncated at least one per-query ledger; deduped count is not complete")
        batch_path = tmp_out / "batch-ledger.json"
        write_json_atomic(batch_path, batch)
        tmp_out.rename(out)
    except BaseException:
        shutil.rmtree(tmp_out, ignore_errors=True)
        raise
    receipt = {
        "ok": True,
        "kind": "SearchBatchReceipt",
        "scope_id": ns.scope_id,
        "query_count": submitted_query_count,
        "submitted_query_count": submitted_query_count,
        "executed_query_count": len(rows),
        "duplicate_queries_collapsed": submitted_query_count - len(rows),
        "hit_queries": hit_queries,
        "no_match_queries": batch["no_match_queries"],
        "deduped_locator_count": batch["deduped_locator_count"],
        "deduped_locator_count_observed": batch["deduped_locator_count_observed"],
        "dedupe_source_truncated": source_truncated,
        "dedupe_complete": batch["dedupe_complete"],
        "queries": rows,
        "batch_ledger_ref": "batch-ledger.json",
        "batch_ledger_sha256": sha256_bytes((out / "batch-ledger.json").read_bytes()),
        "findings_full_materialized": False,
    }
    if budget is not None:
        receipt["budget"] = budget
    else:
        receipt["treatment_class"] = "NON_RESEARCH_ATOMIC"
    return receipt


def register(api) -> None:
    api.command("search", cmd_search,
                "主動盤點授權 roots 與 Session 附件並執行精確查詢",
                aliases=("knowledge-search",))
    api.command("search-batch", cmd_search_batch,
                "單次執行多個授權 search queries；回 compact dedupe receipt")
