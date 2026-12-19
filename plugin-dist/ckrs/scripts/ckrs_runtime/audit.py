"""Deterministic report audit: dimensions, locators and source coverage."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
from pathlib import Path

from .brief import DIMENSION_HINTS
from .core import (
    CliError, has_reparse_in_existing_path, is_reparse_point,
    read_file_checked, sha256_bytes, utc_now, write_json_atomic,
)


EXTRA_DIMENSION_LABELS = {
    "evidence": ("證據", "引用", "來源", "evidence"),
    "limitations": ("限制", "局限", "未證", "limitations"),
    "answer": ("答案", "結論", "answer"),
    "source_locator": ("定位", "來源", "locator"),
    "findings": ("發現", "整理", "結果", "findings"),
}

LOCATOR_PATTERNS = (
    ("file_ref", re.compile(
        r"(?<![A-Za-z0-9_])file:[^\s`'\"<>]+:\d+(?:\s*[-–]\s*\d+)?")),
    ("bracket_ref", re.compile(r"《[^》\n]{1,100}》\s*[:：]\s*\d+(?:\s*[-–]\s*\d+)?")),
    ("L_ref", re.compile(r"(?<![A-Za-z0-9_])L\d+(?:\s*[-–]\s*L?\d+)?")),
    ("line_cn", re.compile(r"第\s*\d+\s*行")),
    ("filename_line", re.compile(
        r"(?<![A-Za-z0-9_.\-/\\:])"
        r"(?:(?:\.{1,2}|[A-Za-z0-9_.\-\u4e00-\u9fff]+)[\\/])*"
        r"[A-Za-z0-9_.\-\u4e00-\u9fff]+"
        r"\.(?:md|txt|json|html|htm|pdf|docx|xlsx|pptx)\s*[:：]\s*\d+"
        r"(?:\s*[-–]\s*\d+)?")),
)


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _read_json(path: Path, label: str) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=8 * 1024 * 1024)
    try:
        obj = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("JSON_INVALID", f"{label} JSON 無效：{exc}", 2) from exc
    if not isinstance(obj, dict):
        raise CliError("JSON_INVALID", f"{label} 必須是 object", 2)
    return obj


def _read_text(path: Path, label: str) -> str:
    raw, _, _ = read_file_checked(path, max_bytes=16 * 1024 * 1024)
    return raw.decode("utf-8-sig", errors="replace")


def _safe_rel(value: str) -> str | None:
    text = str(value or "").replace("\\", "/").strip()
    if (not text or text.startswith("/") or ":" in text):
        return None
    p = Path(text)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return None
    return p.as_posix()


def _scan_inventory(root: Path):
    raw_root = Path(root)
    if not raw_root.exists():
        raise CliError("SOURCE_ROOT_MISSING", f"source root 不存在：{raw_root}", 2)
    if has_reparse_in_existing_path(raw_root) or is_reparse_point(raw_root):
        raise CliError("SOURCE_ROOT_UNSAFE", "source root 不可為 reparse", 3)
    root = raw_root.resolve(strict=True)
    if not root.is_dir():
        raise CliError("SOURCE_ROOT_MISSING", "source root 必須是目錄", 2)
    files: list[Path] = []
    errors: list[str] = []
    skip_parts = {".git", "__pycache__", ".pytest_cache"}

    def walk(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name.lower())
        except OSError as exc:
            errors.append(f"SCAN_ERROR:{directory.name}:{exc}")
            return
        for entry in entries:
            p = Path(entry.path)
            if any(part in skip_parts for part in p.relative_to(root).parts):
                continue
            if is_reparse_point(p):
                errors.append("REPARSE_SKIPPED:" + p.relative_to(root).as_posix())
                continue
            try:
                if entry.is_dir(follow_symlinks=False):
                    walk(p)
                elif entry.is_file(follow_symlinks=False):
                    files.append(p)
            except OSError as exc:
                errors.append(
                    "ENTRY_ERROR:" + p.relative_to(root).as_posix() + ":" + str(exc))

    walk(root)
    rels = sorted(p.relative_to(root).as_posix() for p in files)
    return root, rels, errors


def _label_map() -> dict[str, tuple[str, ...]]:
    labels = {k: tuple(v) for k, v in DIMENSION_HINTS}
    for k, v in EXTRA_DIMENSION_LABELS.items():
        labels[k] = tuple(dict.fromkeys((*labels.get(k, ()), *v)))
    return labels


def _extract_locators(text: str):
    counts: dict[str, int] = {}
    matches: list[str] = []
    file_spans: list[tuple[int, int]] = []
    for name, regex in LOCATOR_PATTERNS:
        found = []
        for m in regex.finditer(text):
            start, end = m.span()
            if name == "filename_line" and any(
                    a <= start and end <= b for a, b in file_spans):
                continue
            found.append(m.group(0))
        counts[name] = len(found)
        matches.extend(found)
        if name == "file_ref":
            file_spans = [m.span() for m in regex.finditer(text)]
    distinct = sorted(set(matches))
    return matches, distinct, counts


def _validate_explicit_locators(refs: list[str], inventory: set[str],
                                root: Path | None) -> dict:
    if root is None:
        return {"checked": 0, "valid": 0, "invalid": [], "unresolved": [],
                "resolved": [],
                "skipped": "SOURCE_ROOT_NOT_PROVIDED"}
    line_cache: dict[str, int] = {}
    checked = valid = 0
    invalid: list[dict] = []
    unresolved: list[dict] = []
    resolved: list[dict] = []
    unique_rel = {Path(rel).name: rel for rel in inventory}
    name_counts: dict[str, int] = {}
    for rel in inventory:
        name_counts[Path(rel).name] = name_counts.get(Path(rel).name, 0) + 1

    def line_count(rel: str) -> int:
        if rel not in line_cache:
            text = _read_text(root / rel, "source")
            line_cache[rel] = len(text.splitlines())
        return line_cache[rel]

    for ref in refs:
        rel = None
        line = None
        line_end = None
        if ref.startswith("file:"):
            body = ref[5:]
            parts = body.rsplit(":", 1)
            if len(parts) == 2:
                candidate, line_s = parts
                rel = _safe_rel(candidate)
                mline = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", line_s)
                if mline:
                    line = int(mline.group(1))
                    line_end = int(mline.group(2)) if mline.group(2) else line
            if rel is None or line is None:
                checked += 1
                invalid.append({
                    "ref": ref,
                    "reason": ("UNSAFE_OR_INVALID_PATH" if rel is None
                               else "INVALID_LINE"),
                })
                continue
        else:
            m = re.fullmatch(
                r"(.+?\.(?:md|txt|json|html|htm|pdf|docx|xlsx|pptx))"
                r"\s*[:：]\s*(\d+)(?:\s*[-–]\s*(\d+))?",
                ref, re.I,
            )
            if m:
                raw_name = m.group(1).replace("\\", "/")
                if "/" in raw_name or raw_name.startswith("."):
                    rel = _safe_rel(raw_name)
                    if rel is None:
                        invalid.append({
                            "ref": ref,
                            "reason": "UNSAFE_OR_INVALID_PATH",
                        })
                        checked += 1
                        continue
                    if rel not in inventory or not (root / rel).is_file():
                        invalid.append({
                            "ref": ref,
                            "reason": "FILE_NOT_FOUND",
                        })
                        checked += 1
                        continue
                    line = int(m.group(2))
                    line_end = int(m.group(3)) if m.group(3) else line
                else:
                    name = raw_name
                    if name_counts.get(name) == 1:
                        rel = unique_rel[name]
                        line = int(m.group(2))
                        line_end = int(m.group(3)) if m.group(3) else line
                    else:
                        unresolved.append({
                            "ref": ref,
                            "reason": "UNKNOWN_OR_AMBIGUOUS_SOURCE",
                        })
                        continue
        if not rel or line is None:
            continue
        checked += 1
        if rel not in inventory or not (root / rel).is_file():
            invalid.append({"ref": ref, "reason": "FILE_NOT_FOUND"})
            continue
        try:
            maximum = line_count(rel)
        except Exception:  # noqa: BLE001
            invalid.append({"ref": ref, "reason": "FILE_UNREADABLE"})
            continue
        if line_end is None:
            line_end = line
        if line < 1 or line_end < line or line_end > maximum:
            invalid.append({"ref": ref, "reason": "LINE_OUT_OF_RANGE",
                            "line": line, "line_end": line_end,
                            "max_line": maximum})
            continue
        valid += 1
        resolved.append({"ref": ref, "path": rel, "line": line,
                         "line_end": line_end})
    return {
        "checked": checked,
        "valid": valid,
        "invalid": invalid,
        "unresolved": unresolved,
        "resolved": resolved,
    }


NORMATIVE_CANONICAL = {
    "MUST NOT": "MUST NOT",
    "SHALL NOT": "MUST NOT",
    "SHOULD NOT": "SHOULD NOT",
    "NOT RECOMMENDED": "NOT RECOMMENDED",
    "MUST": "MUST",
    "SHALL": "MUST",
    "REQUIRED": "MUST",
    "SHOULD": "SHOULD",
    "RECOMMENDED": "RECOMMENDED",
    "MAY": "MAY",
    "OPTIONAL": "MAY",
}
NORMATIVE_MODAL_ALT = (
    r"MUST NOT|SHALL NOT|SHOULD NOT|NOT RECOMMENDED|REQUIRED|"
    r"RECOMMENDED|MUST|SHALL|SHOULD|MAY|OPTIONAL"
)
NORMATIVE_MODAL_RE = re.compile(
    r"(?<![A-Za-z0-9_])(" + NORMATIVE_MODAL_ALT + r")(?![A-Za-z0-9_])")
CONTRASTIVE_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?P<primary>" + NORMATIVE_MODAL_ALT + r")"
    r"(?![A-Za-z0-9_])"
    r"(?:\s+(?:be|a|an))?"
    r"(?:\s*[,;，；]\s*(?i:not|而非|而不是|非)\s+"
    r"|\s+(?i:rather\s+than|instead\s+of|而非|而不是)\s+)"
    r"(?i:(?:(?:a|an|be)\s+)?[`\"']?)"
    r"(?:" + NORMATIVE_MODAL_ALT + r")(?![A-Za-z0-9_])[`\"']?"
    r"(?:\s*[,;，；])?")
POST_NEG_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?P<modal>" + NORMATIVE_MODAL_ALT + r")"
    r"(?![A-Za-z0-9_])(?!\s+NOT(?![A-Za-z0-9_]))"
    r"(?:"
    r"\s*,?\s*(?:(?:definitely|absolutely|certainly|really|strictly|ever)"
    r"\s+)?(?i:never|no\s+longer|no\s+more|cannot|can't|"
    r"not(?!\s+(?:surprisingly|unexpectedly|only|merely|simply|just)"
    r"(?![A-Za-z0-9_])))"
    r"(?![A-Za-z0-9_])"
    r"(?:\s+(?:be|treated|considered|interpreted))?"
    r"(?:\s+(?:" + NORMATIVE_MODAL_ALT + r")(?![A-Za-z0-9_]))?"
    r"|\s*,?\s*(?i:(?:under|at|by|in|on)\s+no\s+(?:circumstances?|"
    r"conditions?|time|point|means|way|case|account))(?![A-Za-z0-9_])"
    r"|\s*,?\s*(?i:not)(?![A-Za-z0-9_])"
    r"(?!\s+(?:surprisingly|unexpectedly|only|merely|simply|just)"
    r"(?![A-Za-z0-9_]))"
    r"(?:\s+(?:be|treated|considered|interpreted))?"
    r"(?:\s+(?:" + NORMATIVE_MODAL_ALT + r")(?![A-Za-z0-9_]))?"
    r"|\s*,?\s*(?:絕不|决不|決不|绝不|並不|從不|從來不|毋須|毋需|不再|不是|"
    r"並非|不能|不可|不會|無法|無需|無須|不|未|非|沒))")
PRE_NEG_RE = re.compile(
    r"(?:"
    r"(?i:(?<![A-Za-z0-9_])(?:not|no|never|cannot|can't|isn't|aren't|"
    r"doesn't|don't|didn't|won't|wouldn't|shouldn't|couldn't|"
    r"is\s+not|are\s+not|can\s+not|does\s+not|do\s+not|did\s+not))"
    r"(?i:(?:[\s,]+(?:necessarily|longer|really|always|absolutely|"
    r"strictly|in|any|sense|a|an|be|the|absolute|one|single|mandatory|"
    r"formal|legal|general|have|has|had|to|considered|viewed|regarded|"
    r"deemed|seen|really|necessarily|kind|sort|form|type|way|means|"
    r"at|all|by|no|under|circumstances?|conditions?|case|any|in|on))*)"
    r"(?i:[\s,]+[`\"']?)"
    r"|(?:不一定|不必然|未必|未必然|無需|無須|毋須|不必|不需要|"
    r"不是|並非|不再|非|不能|不可|不會|無法)(?:是)?"
    r"(?:一項|一個|一種|項|個|絕對的|必然的)?\s*[`「\"]?"
    r")(" + NORMATIVE_MODAL_ALT + r")(?![A-Za-z0-9_])[`」\"]?"
)


CLAUSE_SPLIT_RE = re.compile(
    r"[.!?;,:，；：\n]|。|？|！|且|但|但是|然而|(?i:\band\b|\bbut\b)")
REPORT_NEG_CUE_RE = re.compile(
    r"(?i)(?<![A-Za-z])(?:not|no|never|cannot|can't|isn't|aren't|"
    r"doesn't|don't|didn't|won't|wouldn't|shouldn't|couldn't|"
    r"neither|nor)(?![A-Za-z])|"
    r"無(?!例外|條件|疑|論)|[不未非沒別]|無需|不需|不必|並非|不是|"
    r"不再|無法|不能|不可|不會|毋須|毋需"
)
AFFIRMATIVE_IDIOM_RE = re.compile(
    r"(?i)\b(?:no\s+doubt|no\s+wonder|no\s+question|without\s+limitation|"
    r"not\s+only|does\s+not\s+change\s+the\s+fact\s+that|"
    r"doesn't\s+change\s+the\s+fact\s+that|there\s+is\s+no\s+denying"
    r"(?:\s+that)?|cannot\s+be\s+denied(?:\s+that)?|"
    r"can't\s+be\s+denied(?:\s+that)?)\b"
)


def _modal_tokens(text: str, *, aggressive_negation: bool = False) -> list[str]:
    normalised = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    protected = re.sub(
        r"(?<![A-Za-z0-9_])NOT\s+RECOMMENDED(?![A-Za-z0-9_])",
        "\x00", normalised)
    cleaned = CONTRASTIVE_RE.sub(
        lambda m: m.group("primary"), protected)
    tokens: list[str] = []
    if aggressive_negation:
        def _post_negated(match) -> str:
            canon = NORMATIVE_CANONICAL[match.group("modal").upper()]
            tokens.append("NOT " + canon)
            return " "

        cleaned = POST_NEG_RE.sub(_post_negated, cleaned)

        def _pre_negated(match) -> str:
            canon = NORMATIVE_CANONICAL[match.group(1).upper()]
            tokens.append("NOT " + canon)
            return " "

        cleaned = PRE_NEG_RE.sub(_pre_negated, cleaned)
    tokens.extend(["NOT RECOMMENDED"] * cleaned.count("\x00"))
    cleaned = cleaned.replace("\x00", " ")
    for match in NORMATIVE_MODAL_RE.finditer(cleaned):
        canon = NORMATIVE_CANONICAL[match.group(1).upper()]
        negated = False
        if aggressive_negation:
            prefix = cleaned[:match.start()]
            clause = CLAUSE_SPLIT_RE.split(prefix)[-1]
            clause = AFFIRMATIVE_IDIOM_RE.sub(" ", clause)
            negated = bool(REPORT_NEG_CUE_RE.search(clause))
        tokens.append(("NOT " + canon) if negated else canon)
    return tokens


def _check_normative_strength(report_text: str, explicit_validation: dict,
                              root: Path | None) -> dict:
    """Deterministic local check: a report line that states formal modal
    strength and cites explicit locators must keep those modals within the
    union of the cited source excerpts. It is lexical, not semantic truth."""
    lines = report_text.splitlines()
    modal_rows = [
        (lineno, sorted(set(_modal_tokens(line, aggressive_negation=True))))
        for lineno, line in enumerate(lines, start=1)
        if _modal_tokens(line, aggressive_negation=True)
    ]
    if root is None:
        return {
            "checked_lines": 0,
            "modal_line_count": len(modal_rows),
            "resolved_locators": 0,
            "mismatches": [],
            "mismatch_count": 0,
            "skipped": "SOURCE_ROOT_NOT_PROVIDED",
        }
    by_ref = {
        item["ref"]: item
        for item in (explicit_validation.get("resolved") or [])
        if isinstance(item, dict) and isinstance(item.get("ref"), str)
    }
    unresolved_refs = {
        item["ref"] for item in (explicit_validation.get("unresolved") or [])
        if isinstance(item, dict) and isinstance(item.get("ref"), str)
    }
    cache: dict[str, list[str]] = {}
    mismatches = []
    for lineno, report_modals in modal_rows:
        context = "\n".join(lines[lineno - 1:min(len(lines), lineno + 2)])
        line_matches, _, _ = _extract_locators(context)
        resolved_refs = []
        seen_refs = set()
        unresolved_in_context = set()
        for ref in line_matches:
            item = by_ref.get(ref)
            if item and ref not in seen_refs:
                seen_refs.add(ref)
                resolved_refs.append(item)
            if ref in unresolved_refs:
                unresolved_in_context.add(ref)
        if not resolved_refs:
            mismatches.append({
                "line": lineno,
                "refs": sorted(seen_refs | unresolved_in_context),
                "reported_modals": report_modals,
                "supported_modals": [],
                "unsupported_modals": report_modals,
                "reason": (
                    "UNRESOLVED_LOCATOR_FOR_MODAL_CLAIM"
                    if unresolved_in_context
                    else "NO_VALIDATED_LOCATOR_FOR_MODAL_CLAIM"),
            })
            continue
        source_modals: set[str] = set()
        for item in resolved_refs:
            rel = item["path"]
            if rel not in cache:
                cache[rel] = _read_text(root / rel, "source").splitlines()
            source_lines = cache[rel]
            excerpt = "\n".join(
                source_lines[item["line"] - 1:item["line_end"]])
            source_modals.update(
                _modal_tokens(excerpt, aggressive_negation=True))
        unsupported = sorted(set(report_modals) - source_modals)
        if unresolved_in_context:
            mismatches.append({
                "line": lineno,
                "refs": sorted(unresolved_in_context),
                "reported_modals": report_modals,
                "supported_modals": sorted(source_modals),
                "unsupported_modals": unsupported,
                "reason": "UNRESOLVED_LOCATOR_FOR_MODAL_CLAIM",
            })
        if unsupported or not source_modals:
            mismatches.append({
                "line": lineno,
                "refs": [item["ref"] for item in resolved_refs],
                "reported_modals": report_modals,
                "supported_modals": sorted(source_modals),
                "unsupported_modals": unsupported,
                "reason": ("SOURCE_MODALS_ABSENT" if not source_modals
                           else "REPORTED_MODAL_NOT_SUPPORTED"),
            })
    return {
        "checked_lines": len(modal_rows),
        "modal_line_count": len(modal_rows),
        "resolved_locators": len(by_ref),
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }


def _dimension_covered(report_text: str, hints: tuple[str, ...]) -> bool:
    low_hints = [str(h).casefold() for h in hints]
    for raw in report_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        low = line.casefold()
        first = low[:120]
        plain = re.sub(r"^[\s#>*_`+\-]+", "", low)
        if any(plain.startswith(h) for h in low_hints):
            return True
        is_heading = bool(re.match(r"^#{1,6}\s+", line))
        is_list_or_bold = bool(
            re.match(r"^(?:[-*+]\s+|\d+[.)、]\s*)", line)
            or line.startswith("**") or line.startswith("__"))
        is_table = line.startswith("|")
        if not (is_heading or is_list_or_bold or is_table):
            continue
        window = low if is_heading else first
        if any(h in window for h in low_hints):
            return True
    return False


def _threshold_value(value, name: str) -> float | int:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0):
        raise CliError(
            "BAD_THRESHOLD", f"{name} 必須是有限非負數：{value!r}", 2)
    return value


def cmd_report_audit(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs report-audit", add_help=False)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--brief-file", type=Path)
    p.add_argument("--dimension", action="append", default=[])
    p.add_argument("--source-root", type=Path)
    p.add_argument("--min-locators", type=int)
    p.add_argument("--min-source-files", type=int)
    p.add_argument("--min-source-coverage", type=float)
    p.add_argument("--strict-coverage", action="store_true")
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    if not ns.report.is_file():
        raise CliError("REPORT_MISSING", f"report 不存在：{ns.report}", 2)
    report_raw, _, _ = read_file_checked(ns.report, max_bytes=16 * 1024 * 1024)
    report_text = report_raw.decode("utf-8-sig", errors="replace")
    report_sha = sha256_bytes(report_raw)
    report_bytes = len(report_raw)

    dimensions: list[str] = []
    threshold = {
        "min_locators": 12,
        "min_distinct_source_files": 3,
        "min_source_coverage_ratio": 0.25,
    }
    brief_contract = None
    if ns.brief_file:
        brief = _read_json(ns.brief_file, "brief")
        if brief.get("kind") != "ResearchBrief":
            raise CliError("BRIEF_INVALID", "report-audit 需要 ResearchBrief", 2)
        brief_contract = brief.get("outcome_contract") or {}
        dimensions.extend(brief_contract.get("requested_dimensions") or [])
        obligations = brief_contract.get("coverage_obligations") or {}
        configured = obligations.get("audit_thresholds") or {}
        for key in threshold:
            if key in configured:
                threshold[key] = _threshold_value(
                    configured[key], f"brief.audit_thresholds.{key}")
    for dim in ns.dimension:
        if dim not in dimensions:
            dimensions.append(dim)
    if not dimensions:
        raise CliError(
            "DIMENSIONS_REQUIRED",
            "需要 --brief-file 或至少一個 --dimension", 2)
    if ns.min_locators is not None:
        threshold["min_locators"] = ns.min_locators
    if ns.min_source_files is not None:
        threshold["min_distinct_source_files"] = ns.min_source_files
    if ns.min_source_coverage is not None:
        threshold["min_source_coverage_ratio"] = ns.min_source_coverage
    for key in list(threshold):
        threshold[key] = _threshold_value(threshold[key], key)

    report_norm = report_text.casefold()
    labels = _label_map()
    covered = []
    missing = []
    for dim in dimensions:
        hints = labels.get(dim, (dim.replace("_", " "), dim))
        if _dimension_covered(report_text, hints):
            covered.append(dim)
        else:
            missing.append(dim)
    matches, distinct, pattern_counts = _extract_locators(report_text)

    source_info = None
    errors: list[str] = []
    warnings: list[str] = []
    inventory_rels: list[str] = []
    root = None
    scan_errors: list[str] = []
    if ns.strict_coverage and not ns.source_root:
        errors.append("SOURCE_ROOT_REQUIRED_FOR_STRICT_COVERAGE")
    if ns.source_root:
        root, inventory_rels, scan_errors = _scan_inventory(ns.source_root)
        inv_set = set(inventory_rels)
        name_counts: dict[str, int] = {}
        stem_counts: dict[str, int] = {}
        for rel in inventory_rels:
            pth = Path(rel)
            name_counts[pth.name.casefold()] = name_counts.get(
                pth.name.casefold(), 0) + 1
            stem_counts[pth.stem.casefold()] = stem_counts.get(
                pth.stem.casefold(), 0) + 1
        referenced = []
        for rel in inventory_rels:
            pth = Path(rel)
            names = {rel.casefold()}
            if name_counts.get(pth.name.casefold()) == 1:
                names.add(pth.name.casefold())
            if stem_counts.get(pth.stem.casefold()) == 1:
                names.add(pth.stem.casefold())
            if any(len(n) >= 4 and n in report_norm for n in names):
                referenced.append(rel)
        coverage_ratio = (
            round(len(referenced) / len(inventory_rels), 4)
            if inventory_rels else 0.0)
        source_info = {
            "source_root_basename": Path(ns.source_root).name,
            "inventory_file_count": len(inventory_rels),
            "referenced_source_files": len(referenced),
            "source_coverage_ratio": coverage_ratio,
            "referenced_sample": referenced[:30],
            "unreferenced_sample": [
                rel for rel in inventory_rels if rel not in set(referenced)
            ][:30],
            "scan_errors": scan_errors[:20],
        }
        explicit_validation = _validate_explicit_locators(
            matches, inv_set, root)
        if scan_errors:
            msg = f"SOURCE_SCAN_INCOMPLETE:{len(scan_errors)}"
            (errors if ns.strict_coverage else warnings).append(msg)
    else:
        explicit_validation = _validate_explicit_locators(
            matches, set(), None)

    for dim in missing:
        errors.append("MISSING_DIMENSION:" + dim)
    for bad in explicit_validation["invalid"]:
        errors.append("INVALID_FILE_LOCATOR:" + str(bad.get("ref")))
    for bad in explicit_validation["unresolved"]:
        errors.append("UNRESOLVED_FILE_LOCATOR:" + str(bad.get("ref")))
    normative_strength = _check_normative_strength(
        report_text, explicit_validation, root)
    if (normative_strength.get("skipped") == "SOURCE_ROOT_NOT_PROVIDED"
            and int(normative_strength.get("modal_line_count") or 0) > 0):
        errors.append("NORMATIVE_SOURCE_ROOT_REQUIRED")
    for mismatch in normative_strength.get("mismatches") or []:
        reported = "+".join(mismatch.get("reported_modals") or []) or "NONE"
        supported = "+".join(mismatch.get("supported_modals") or []) or "NONE"
        ref = (mismatch.get("refs") or ["UNLOCATED"])[0]
        errors.append(
            f"NORMATIVE_STRENGTH_MISMATCH:L{mismatch.get('line')}:"
            f"{reported}!={supported}@{ref}:{mismatch.get('reason')}")
    locator_count = len(matches)
    distinct_locator_count = len(distinct)
    min_locators = int(threshold["min_locators"])
    if distinct_locator_count < min_locators:
        msg = (f"LOCATOR_COUNT_BELOW_MIN:{distinct_locator_count}:"
               f"{min_locators}")
        (errors if ns.strict_coverage else warnings).append(msg)
    if (ns.strict_coverage and ns.source_root
            and explicit_validation["valid"] < 1):
        errors.append("NO_VALIDATED_FILE_LOCATOR")
    if source_info is not None:
        min_sources = int(threshold["min_distinct_source_files"])
        min_ratio = float(threshold["min_source_coverage_ratio"])
        if source_info["referenced_source_files"] < min_sources and min_sources > 0:
            msg = (
                f"SOURCE_FILE_COUNT_BELOW_MIN:"
                f"{source_info['referenced_source_files']}:{min_sources}")
            (errors if ns.strict_coverage else warnings).append(msg)
        if source_info["source_coverage_ratio"] < min_ratio:
            msg = (
                f"SOURCE_COVERAGE_BELOW_MIN:"
                f"{source_info['source_coverage_ratio']}:{min_ratio}")
            (errors if ns.strict_coverage else warnings).append(msg)
    errors = sorted(set(errors))
    warnings = sorted(set(warnings))
    result = {
        "schema_version": 1,
        "kind": "ReportAudit",
        "at": utc_now(),
        "report_ref": ns.report.name,
        "report_sha256": report_sha,
        "report_bytes": report_bytes,
        "report_lines": len(report_text.splitlines()),
        "non_whitespace_chars": len(re.sub(r"\s+", "", report_text)),
        "requested_dimensions": dimensions,
        "covered_dimensions": covered,
        "missing_dimensions": missing,
        "locator_count": locator_count,
        "distinct_locator_count": distinct_locator_count,
        "locator_pattern_counts": pattern_counts,
        "distinct_locator_sample": distinct[:30],
        "explicit_file_locators": explicit_validation,
        "normative_strength": normative_strength,
        "source_inventory": source_info,
        "thresholds": {
            "min_locators": min_locators,
            "min_distinct_source_files": int(
                threshold["min_distinct_source_files"]),
            "min_source_coverage_ratio": float(
                threshold["min_source_coverage_ratio"]),
            "strict_coverage": bool(ns.strict_coverage),
        },
        "errors": errors,
        "warnings": warnings,
        "ok": not errors,
        "limitations": [
            "Deterministic coverage audit only; it does not prove semantic truth or completeness of every cited passage.",
            "Source coverage detects filename mentions, not necessarily substantive reading.",
        ],
    }
    status = 0 if result["ok"] else 1
    if ns.out:
        ns.out.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out, result)
        return {
            "ok": result["ok"],
            "kind": "ReportAuditReceipt",
            "result_ref": ns.out.name,
            "result_sha256": sha256_bytes(ns.out.read_bytes()),
            "missing_dimensions": missing,
            "locator_count": locator_count,
            "source_coverage_ratio": (
                source_info["source_coverage_ratio"] if source_info else None),
            "errors": errors,
            "warnings": warnings,
        }, status
    return result, status


def register(api) -> None:
    api.command(
        "report-audit", cmd_report_audit,
        "檢查 canonical report 的 requested dimensions、定位計數與來源文件覆蓋")
