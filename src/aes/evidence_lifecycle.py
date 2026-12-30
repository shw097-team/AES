"""Ticket 73 — AES evidence three-tier lifecycle (TEST_ENV_ONLY).

This module is the additive, stdlib-only evidence lifecycle:

* whole-file SHA-256 CAS cold store (fanout, temp+fsync+verify+atomic rename,
  read-only objects, read-back verification, no chunking/delta, no GC);
* canonical ASCII JSONL bundle + flat root hash + root chain;
* append-only tombstone ledger and three-state ledger;
* path/role grading with hard-A rules that cannot be downgraded;
* one-command claim -> evidence query;
* one-command fail-closed closeout that performs CAS ingest + bundle build +
  verification before emitting a success receipt;
* A-grade manifest/root compare, local offsite staging and restore drill,
  protection-path digest, retirement guard, and dangling-reference resolver.

The local evidence ceiling is TEST_ENV_ONLY; host_authenticity_verified=false.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 1
CLAIM_CEILING = "TEST_ENV_ONLY"
BUNDLE_HEADER_KIND = "AES_EVIDENCE_BUNDLE_HEADER"
BUNDLE_ROOT_KIND = "AES_EVIDENCE_BUNDLE_ROOT"
TOMBSTONE_KIND = "AES_EVIDENCE_TOMBSTONE"
CLOSEOUT_KIND = "AES_EVIDENCE_CLOSEOUT_RECEIPT"
CLAIM_KIND = "AES_EVIDENCE_CLAIM"
GRADE_ORDER = {"C": 0, "B": 1, "A": 2}
STATES = ("UNMIGRATED", "VERIFIED", "RETIRED")
STATE_ORDER = {s: i for i, s in enumerate(STATES)}
DEFAULT_SOURCE_ROOTS = (
    "evidence",
    "closeout-2026-12-30",
    "plugin-dist",
    "AMBP",
)
SKIP_DIR_NAMES = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SHA_REF_RE = re.compile(r"^sha256:([0-9a-f]{64})$")
CAS_STORE_RE = re.compile(r"^cas://sha256/([0-9a-f]{64})$")
OFFSITE_STORE_RE = re.compile(r"^offsite://[^/]+/sha256/([0-9a-f]{64})$")


class EvidenceLifecycleError(Exception):
    """Fail-closed error with a stable code."""

    def __init__(self, code: str, message: str, *, details: Any = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json_bytes(obj: Any) -> bytes:
    """Canonical ASCII JSON: sorted keys, compact separators, ASCII only."""
    try:
        text = json.dumps(obj, sort_keys=True, ensure_ascii=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise EvidenceLifecycleError("CANONICAL_JSON_INVALID",
                                     f"canonical JSON failed: {exc}") from exc
    return text.encode("ascii")


def canonical_digest(obj: Any) -> str:
    return sha256_bytes(canonical_json_bytes(obj))


def digest_ref(hex_digest: str) -> str:
    _require_hex64(hex_digest)
    return "sha256:" + hex_digest


def parse_digest_ref(value: Any, field: str = "digest") -> str:
    if not isinstance(value, str):
        raise EvidenceLifecycleError("DIGEST_INVALID", f"{field} must be sha256:<64hex>")
    m = SHA_REF_RE.fullmatch(value)
    if not m:
        raise EvidenceLifecycleError("DIGEST_INVALID", f"{field} must be sha256:<64hex>")
    return m.group(1)


def cas_store_id(hex_digest: str) -> str:
    _require_hex64(hex_digest)
    return "cas://sha256/" + hex_digest


def parse_cas_store_id(value: Any) -> str:
    if not isinstance(value, str):
        raise EvidenceLifecycleError("STORE_ID_INVALID", "store_id must be cas://sha256/<64hex>")
    m = CAS_STORE_RE.fullmatch(value)
    if not m:
        raise EvidenceLifecycleError("STORE_ID_INVALID", "store_id must be cas://sha256/<64hex>")
    return m.group(1)


def _require_hex64(value: str) -> None:
    if not isinstance(value, str) or not HEX64_RE.fullmatch(value):
        raise EvidenceLifecycleError("DIGEST_INVALID", "expected 64 lowercase hex chars")


def safe_rel(value: Any, field: str = "path") -> str:
    if not isinstance(value, str) or not value:
        raise EvidenceLifecycleError("PATH_UNSAFE", f"{field} must be a non-empty relative path")
    text = value.replace("\\", "/").strip()
    if (not text or text.startswith("/") or text.startswith("//")
            or ":" in text or "\x00" in text):
        raise EvidenceLifecycleError("PATH_UNSAFE", f"{field} unsafe: {value!r}")
    parts = text.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise EvidenceLifecycleError("PATH_UNSAFE", f"{field} unsafe: {value!r}")
    return "/".join(parts)


def _is_reparse(path: Path) -> bool:
    try:
        if not path.exists() and not path.is_symlink():
            return False
        if path.is_symlink():
            return True
        st = path.lstat()
        return bool(getattr(st, "st_file_attributes", 0) & 0x400)
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _resolve_inside(root: Path, rel_or_path: str | Path, field: str = "path") -> Path:
    root = Path(root).resolve()
    p = Path(rel_or_path)
    if not p.is_absolute():
        p = root / p
    try:
        resolved = p.resolve()
        resolved.relative_to(root)
    except Exception as exc:  # noqa: BLE001
        raise EvidenceLifecycleError("PATH_ESCAPE", f"{field} escapes root") from exc
    if _is_reparse(p) or _is_reparse(resolved):
        raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", f"{field} is symlink/reparse")
    return resolved


def _atomic_write(path: Path, data: bytes, *, readonly: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if _is_reparse(path.parent):
        raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", f"parent reparse: {path.parent}")
    tmp = path.with_name(f".{path.name}.tmp-{uuid.uuid4().hex}")
    try:
        with open(tmp, "xb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        if readonly:
            os.chmod(path, stat.S_IREAD)
        else:
            if path.exists():
                os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def _write_json(path: Path, obj: Any) -> None:
    _atomic_write(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)
                  .encode("utf-8") + b"\n")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise EvidenceLifecycleError("JSON_INVALID", f"{path.name}: {exc}") from exc


# ---------------------------------------------------------------------------
# Grading rules (frozen in AMBP/T73-EVIDENCE-THREE-TIER/AMBP.md)

HARD_A_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("H1_CLOSURE_RECEIPT", re.compile(
        r"(^|/)(closeout|closure)([-_.][^/]*)?\.(json|jsonl|md|txt|tsv)$"
        r"|(^|/)[^/]*(closure[-_]?receipt|closeout[-_]?receipt|p[12][-_]?closure"
        r"|cb01[-_]?closure|final[-_]?gate)[^/]*$|^closeout-[^/]+/", re.I)),
    ("H2_RAW_TEST_OUTPUT", re.compile(
        r"(^|/)(raw|test-output|test_output|pytest|junit)(/|[^/]*\.)"
        r"|\.(stdout|stderr|exit)(\.[^/]*)?$|\.(log|jsonl)$", re.I)),
    ("H3_EXTERNAL_REVIEW", re.compile(
        r"external[-_]?review|independent[-_]?audit|fsar|verdict"
        r"|review[-_]?round|second[-_]?seat|audit", re.I)),
    ("H4_OWNER_ACCEPTANCE", re.compile(
        r"owner[-_ ]?(accept|authoriz|grant|decision)|raw-owner-turn"
        r"|owner_accept|acceptance", re.I)),
    ("H5_RESIDUAL_LEDGER", re.compile(
        r"residual|open[-_]?hold|gap[-_]?register|backlog|doubt", re.I)),
    ("H6_FROZEN_CRITERIA", re.compile(
        r"freeze|frozen|seal|criteria|baseline|sources\.json$|dag\.tsv$"
        r"|cases\.tsv$|scope\.json$|oracle-lock|PRIVATE-ENOUGH-STANDARD"
        r"|WORK-TICKET-PACK|work-tickets\.tsv|delivery-pin|release-pin"
        r"|OWNER_POLICY\.lock|full_scope_spec|/bundle/", re.I)),
)
COPY_ROOT_RE = re.compile(
    r"^(plugin-dist/|closeout-[^/]+/.*/plugin-dist/"
    r"|evidence/[^/]+/installed/|evidence/[^/]+/rolled-back/"
    r"|evidence/[^/]+/archive/|construction/[^/]+/external-review-packet/)", re.I)
REGENERABLE_RE = re.compile(
    r"^plugin-dist/aes/(runtime/|scripts/|plugin\.json$|\.codex-plugin/plugin\.json$"
    r"|README\.md$|GLOSSARY\.md$)", re.I)
SUPPORT_EXT_RE = re.compile(
    r"\.(md|txt|rst|tsv|csv|html|pdf|json|yml|yaml|toml|ini|cfg|sh|ps1|py)$", re.I)


def classify_ref(logical_path: str, *, digest_has_canonical: bool = False,
                 builder_grade: str | None = None) -> dict[str, Any]:
    """Return rule-derived grade. Builder grade metadata can never lower it."""
    path = safe_rel(logical_path, "logical_path")
    rule_id = None
    grade = "A"
    category = "unknown"
    hard_a = False
    for rid, rx in HARD_A_RULES:
        if rx.search(path):
            rule_id, grade, category, hard_a = rid, "A", "hard_a", True
            break
    if rule_id is None:
        if COPY_ROOT_RE.search(path) and digest_has_canonical:
            rule_id, grade, category = "C1_NON_AUTHORITATIVE_COPY", "C", "copy"
        elif REGENERABLE_RE.search(path):
            rule_id, grade, category = "C2_REGENERABLE_ARTIFACT", "C", "regenerable"
        elif SUPPORT_EXT_RE.search(path):
            rule_id, grade, category = "B1_DERIVED_SUPPORT", "B", "support"
        else:
            rule_id, grade, category = "U1_UNKNOWN_DEFAULT_A", "A", "unknown"
    downgrade_rejected = False
    if builder_grade is not None:
        if builder_grade not in GRADE_ORDER:
            raise EvidenceLifecycleError("BUILDER_GRADE_INVALID",
                                         f"invalid builder grade: {builder_grade!r}")
        if GRADE_ORDER[builder_grade] < GRADE_ORDER[grade]:
            downgrade_rejected = True
    return {
        "logical_path": path,
        "rule_id": rule_id,
        "grade": grade,
        "category": category,
        "hard_a": hard_a,
        "builder_downgrade_rejected": downgrade_rejected,
    }


def rule_self_check() -> dict[str, Any]:
    samples = {
        "H1_CLOSURE_RECEIPT": "closeout-2026-12-30/aes-p2-delta/evidence/p2/P2-CLOSURE.json",
        "H2_RAW_TEST_OUTPUT": "evidence/r20/raw/pytest-output.log",
        "H3_EXTERNAL_REVIEW": "evidence/r23/external-review/EXTERNAL-ROUND7-OUTCOME.json",
        "H4_OWNER_ACCEPTANCE": "construction/AES-P2-UPGRADE-2026-12-29-01/OWNER-ACCEPTANCE-2026-12-29.md",
        "H5_RESIDUAL_LEDGER": "AMBP/governance/RESIDUAL-LEDGER.json",
        "H6_FROZEN_CRITERIA": "AMBP/sources.json",
    }
    checks = []
    for rid, path in samples.items():
        got = classify_ref(path)
        checks.append({"rule_id": rid, "sample": path, "grade": got["grade"],
                       "matched": got["rule_id"] == rid})
    default_a = classify_ref("unknown/location/blob.bin")
    copy_c = classify_ref("plugin-dist/aes/runtime/src/aes/cli.py",
                          digest_has_canonical=True)
    regen_c = classify_ref("plugin-dist/aes/plugin.json")
    support_b = classify_ref("AMBP/README.md")
    downgrade = classify_ref("AMBP/sources.json", builder_grade="C")
    failures = []
    for c in checks:
        if c["grade"] != "A" or not c["matched"]:
            failures.append(f"RULE_SELF_CHECK:{c['rule_id']}")
    if default_a["grade"] != "A" or default_a["rule_id"] != "U1_UNKNOWN_DEFAULT_A":
        failures.append("RULE_SELF_CHECK:U1_UNKNOWN_DEFAULT_A")
    if copy_c["grade"] != "C" or regen_c["grade"] != "C" or support_b["grade"] != "B":
        failures.append("RULE_SELF_CHECK:C_B")
    if downgrade["grade"] != "A" or not downgrade["builder_downgrade_rejected"]:
        failures.append("RULE_SELF_CHECK:BUILDER_DOWNGRADE_REJECTED")
    return {"ok": not failures, "errors": failures, "checks": checks,
            "default_unknown": default_a, "copy_example": copy_c,
            "regen_example": regen_c, "support_example": support_b,
            "downgrade_example": downgrade}


# ---------------------------------------------------------------------------
# Source scanning and grading

def _walk_root(root: Path, *, skip_dirs: set[str] = SKIP_DIR_NAMES) -> list[Path]:
    if not root.exists() or not root.is_dir():
        raise EvidenceLifecycleError("SOURCE_ROOT_MISSING", f"source root missing: {root}")
    if _is_reparse(root):
        raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", f"source root reparse: {root}")
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        d = Path(dirpath)
        for dn in list(dirnames):
            if dn in skip_dirs:
                dirnames.remove(dn)
                continue
            dp = d / dn
            if _is_reparse(dp):
                raise EvidenceLifecycleError("REPARSE_UNSUPPORTED",
                                             f"reparse directory: {dp.relative_to(root)}")
        for fn in filenames:
            p = d / fn
            if _is_reparse(p):
                raise EvidenceLifecycleError("REPARSE_UNSUPPORTED",
                                             f"reparse file: {p.relative_to(root)}")
            if p.suffix.lower() in SKIP_SUFFIXES:
                continue
            files.append(p)
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def _scan_inputs(repo_root: Path, source_roots: Iterable[str],
                 extra_roots: Iterable[tuple[str, Path]]) -> list[dict[str, Any]]:
    """Return private records (with _source_path) and no absolute paths in public fields."""
    entries: list[dict[str, Any]] = []
    seen_logical: set[str] = set()
    for rel_root in source_roots:
        rel = safe_rel(rel_root, "source_root")
        root_path = _resolve_inside(repo_root, rel, "source_root")
        for p in _walk_root(root_path):
            logical = rel + "/" + p.relative_to(root_path).as_posix()
            if logical in seen_logical:
                raise EvidenceLifecycleError("LOGICAL_PATH_DUPLICATE", logical)
            seen_logical.add(logical)
            data = p.read_bytes()
            entries.append({
                "logical_path": logical,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "_source_path": str(p),
                "origin": "repo",
            })
    for prefix, root in extra_roots:
        pref = safe_rel(prefix, "extra_prefix")
        root_path = Path(root).resolve()
        if not root_path.exists() or not root_path.is_dir():
            raise EvidenceLifecycleError("EXTRA_ROOT_MISSING", f"extra root missing: {root_path}")
        if _is_reparse(root_path):
            raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", "extra root reparse")
        for p in _walk_root(root_path):
            logical = pref + "/" + p.relative_to(root_path).as_posix()
            if logical in seen_logical:
                raise EvidenceLifecycleError("LOGICAL_PATH_DUPLICATE", logical)
            seen_logical.add(logical)
            data = p.read_bytes()
            entries.append({
                "logical_path": logical,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "_source_path": str(p),
                "origin": "extra",
            })
    entries.sort(key=lambda x: x["logical_path"])
    return entries


def _grade_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    canonical_by_digest: dict[str, bool] = {}
    for e in entries:
        if not COPY_ROOT_RE.search(e["logical_path"]):
            canonical_by_digest[e["sha256"]] = True
    out = []
    for e in entries:
        g = classify_ref(e["logical_path"],
                         digest_has_canonical=canonical_by_digest.get(e["sha256"], False))
        row = dict(e)
        row.update({
            "file_grade": g["grade"],
            "rule_id": g["rule_id"],
            "category": g["category"],
            "hard_a": g["hard_a"],
            "builder_downgrade_rejected": g["builder_downgrade_rejected"],
        })
        out.append(row)
    effective: dict[str, str] = {}
    for row in out:
        d = row["sha256"]
        if d not in effective or GRADE_ORDER[row["file_grade"]] > GRADE_ORDER[effective[d]]:
            effective[d] = row["file_grade"]
    for row in out:
        row["effective_grade"] = effective[row["sha256"]]
    return out


def scan_repo(repo_root: str | Path, source_roots: Iterable[str] = DEFAULT_SOURCE_ROOTS
              ) -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    entries = _scan_inputs(repo, source_roots, [])
    graded = _grade_entries(entries)
    return _grade_summary(graded)


def _grade_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    rule_counts: dict[str, int] = {}
    file_grades: dict[str, int] = {}
    effective_grades: dict[str, int] = {}
    for r in rows:
        rule_counts[r["rule_id"]] = rule_counts.get(r["rule_id"], 0) + 1
        file_grades[r["file_grade"]] = file_grades.get(r["file_grade"], 0) + 1
    for g in {r["effective_grade"] for r in rows}:
        effective_grades[g] = sum(1 for r in rows if r["effective_grade"] == g)
    unique = {r["sha256"]: r for r in rows}
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "T73_EVIDENCE_GRADE_SCAN",
        "claim_ceiling": CLAIM_CEILING,
        "file_count": len(rows),
        "unique_digests": len(unique),
        "total_bytes": sum(r["bytes"] for r in rows),
        "unique_bytes": sum(r["bytes"] for r in unique.values()),
        "rule_counts": dict(sorted(rule_counts.items())),
        "file_grade_counts": dict(sorted(file_grades.items())),
        "effective_grade_counts": dict(sorted(effective_grades.items())),
        "records": [_public_record(r) for r in rows],
        "rule_check": rule_self_check(),
    }


def _public_record(r: dict[str, Any]) -> dict[str, Any]:
    return {
        "logical_path": r["logical_path"],
        "sha256": r["sha256"],
        "bytes": r["bytes"],
        "origin": r["origin"],
        "file_grade": r["file_grade"],
        "effective_grade": r["effective_grade"],
        "rule_id": r["rule_id"],
        "category": r["category"],
        "hard_a": r["hard_a"],
        "builder_downgrade_rejected": r["builder_downgrade_rejected"],
    }


# ---------------------------------------------------------------------------
# CAS cold store

def cas_object_path(cas_root: str | Path, hex_digest: str) -> Path:
    _require_hex64(hex_digest)
    return Path(cas_root).resolve() / "objects" / "sha256" / hex_digest[:2] / hex_digest[2:4] / hex_digest


def _is_readonly(path: Path) -> bool:
    try:
        mode = path.stat().st_mode
        return not bool(mode & stat.S_IWRITE)
    except OSError:
        return False


def write_cas_object(cas_root: str | Path, hex_digest: str, data: bytes) -> str:
    """Write one whole-file object. Returns written|existing. Never deletes CAS."""
    _require_hex64(hex_digest)
    if sha256_bytes(data) != hex_digest:
        raise EvidenceLifecycleError("CAS_HASH_MISMATCH", "data hash does not match digest")
    final = cas_object_path(cas_root, hex_digest)
    if _is_reparse(final.parent) or _is_reparse(final):
        raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", "CAS object path is reparse")
    if final.exists():
        if sha256_file(final) != hex_digest:
            raise EvidenceLifecycleError("CAS_CORRUPT", f"existing CAS object corrupt: {hex_digest}")
        if not _is_readonly(final):
            os.chmod(final, stat.S_IREAD)
        if not _is_readonly(final):
            raise EvidenceLifecycleError("CAS_READONLY_FAILED", hex_digest)
        return "existing"
    final.parent.mkdir(parents=True, exist_ok=True)
    tmp = final.with_name(f".{final.name}.tmp-{uuid.uuid4().hex}")
    try:
        with open(tmp, "xb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if sha256_file(tmp) != hex_digest:
            raise EvidenceLifecycleError("CAS_TEMP_HASH_MISMATCH", hex_digest)
        os.replace(tmp, final)
        os.chmod(final, stat.S_IREAD)
        if sha256_file(final) != hex_digest:
            raise EvidenceLifecycleError("CAS_READBACK_MISMATCH", hex_digest)
        if not _is_readonly(final):
            raise EvidenceLifecycleError("CAS_READONLY_FAILED", hex_digest)
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise
    return "written"


def verify_cas_object(cas_root: str | Path, hex_digest: str) -> dict[str, Any]:
    _require_hex64(hex_digest)
    p = cas_object_path(cas_root, hex_digest)
    if not p.is_file():
        return {"ok": False, "error": "CAS_MISSING", "digest": hex_digest}
    if _is_reparse(p):
        return {"ok": False, "error": "CAS_REPARSE", "digest": hex_digest}
    actual = sha256_file(p)
    if actual != hex_digest:
        return {"ok": False, "error": "CAS_HASH_MISMATCH", "digest": hex_digest,
                "actual": actual}
    if not _is_readonly(p):
        return {"ok": False, "error": "CAS_NOT_READONLY", "digest": hex_digest}
    return {"ok": True, "digest": hex_digest, "bytes": p.stat().st_size,
            "store_id": cas_store_id(hex_digest)}


def _ensure_cas_outside_repo(repo: Path, cas_root: Path) -> None:
    try:
        cas_root.resolve().relative_to(repo.resolve())
    except ValueError:
        return
    raise EvidenceLifecycleError("CAS_INSIDE_REPO",
                                 "CAS cold store must be outside the repo worktree")


def _ingest_entries(cas: Path, graded: list[dict[str, Any]]) -> dict[str, Any]:
    written = existing = 0
    unique_objects: dict[str, int] = {}
    for row in graded:
        p = Path(row["_source_path"])
        data = p.read_bytes()
        if sha256_bytes(data) != row["sha256"]:
            raise EvidenceLifecycleError("SOURCE_CHANGED_DURING_INGEST",
                                         row["logical_path"])
        state = write_cas_object(cas, row["sha256"], data)
        if state == "written":
            written += 1
        else:
            existing += 1
        unique_objects.setdefault(row["sha256"], row["bytes"])
    verified = 0
    for digest in sorted(unique_objects):
        v = verify_cas_object(cas, digest)
        if not v["ok"]:
            raise EvidenceLifecycleError("CAS_VERIFY_FAILED", f"{digest}:{v['error']}")
        verified += 1
    total_bytes = sum(r["bytes"] for r in graded)
    unique_bytes = sum(unique_objects.values())
    return {
        "file_count": len(graded),
        "unique_digests": len(unique_objects),
        "total_bytes": total_bytes,
        "unique_bytes": unique_bytes,
        "duplicate_bytes_saved": total_bytes - unique_bytes,
        "duplicate_byte_ratio_pct": round(
            (total_bytes - unique_bytes) * 100 / total_bytes, 6) if total_bytes else 0.0,
        "objects_written": written,
        "objects_existing": existing,
        "objects_verified": verified,
    }


# ---------------------------------------------------------------------------
# Bundle, state ledger, tombstones

def _build_state_rows(records: list[dict[str, Any]], state: str,
                      existing_retired: dict[str, dict[str, Any]] | None = None
                      ) -> list[dict[str, Any]]:
    if state not in STATES:
        raise EvidenceLifecycleError("STATE_INVALID", state)
    existing_retired = existing_retired or {}
    rows = []
    for r in records:
        if r["origin"] != "repo":
            continue
        logical = r["logical_path"]
        if logical in existing_retired:
            row = dict(existing_retired[logical])
            row.update({
                "bytes": r["bytes"],
                "file_grade": r["file_grade"],
                "effective_grade": r["effective_grade"],
                "rule_id": r["rule_id"],
            })
        else:
            row = {
                "logical_path": logical,
                "digest": digest_ref(r["sha256"]),
                "bytes": r["bytes"],
                "file_grade": r["file_grade"],
                "effective_grade": r["effective_grade"],
                "rule_id": r["rule_id"],
                "state": state,
            }
        rows.append(row)
    rows.sort(key=lambda x: x["logical_path"])
    return rows


def _state_ledger_bytes(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_json_bytes(r) + b"\n" for r in rows)


def _tombstone_hash(entry_without_hash: dict[str, Any]) -> str:
    return canonical_digest(entry_without_hash)


def _parse_jsonl_canonical(raw: bytes, label: str) -> list[dict[str, Any]]:
    if not raw:
        return []
    if not raw.endswith(b"\n"):
        raise EvidenceLifecycleError("JSONL_NOT_NEWLINE_TERMINATED", label)
    rows = []
    for i, line in enumerate(raw.split(b"\n")[:-1], 1):
        if not line:
            raise EvidenceLifecycleError("JSONL_EMPTY_LINE", f"{label}:{i}")
        try:
            obj = json.loads(line.decode("ascii"))
        except Exception as exc:  # noqa: BLE001
            raise EvidenceLifecycleError("JSONL_INVALID", f"{label}:{i}:{exc}") from exc
        if not isinstance(obj, dict):
            raise EvidenceLifecycleError("JSONL_NOT_OBJECT", f"{label}:{i}")
        if canonical_json_bytes(obj) != line:
            raise EvidenceLifecycleError("JSONL_NOT_CANONICAL", f"{label}:{i}")
        rows.append(obj)
    return rows


def _validate_claim_row(row: dict[str, Any], index: int) -> None:
    required = ("claim_id", "claim_text", "verdict", "counts",
                "evidence_digest", "store_id", "grade", "residual_id",
                "producer", "supersedes")
    missing = [k for k in required if k not in row]
    if missing:
        raise EvidenceLifecycleError("CLAIM_FIELD_MISSING",
                                     f"row {index}: {','.join(missing)}")
    if not isinstance(row["claim_id"], str) or not row["claim_id"].strip():
        raise EvidenceLifecycleError("CLAIM_ID_INVALID", f"row {index}")
    for k in ("claim_text", "verdict", "producer"):
        if not isinstance(row[k], str) or not row[k].strip():
            raise EvidenceLifecycleError("CLAIM_FIELD_INVALID", f"{row['claim_id']}:{k}")
    counts = row["counts"]
    if not isinstance(counts, dict):
        raise EvidenceLifecycleError("CLAIM_COUNTS_INVALID", row["claim_id"])
    for k in ("numerator", "denominator"):
        v = counts.get(k)
        if type(v) is not int or v < 0:
            raise EvidenceLifecycleError("CLAIM_COUNTS_INVALID", f"{row['claim_id']}:{k}")
    digest = parse_digest_ref(row["evidence_digest"], "evidence_digest")
    store_digest = parse_cas_store_id(row["store_id"])
    if digest != store_digest:
        raise EvidenceLifecycleError("CLAIM_STORE_DIGEST_MISMATCH", row["claim_id"])
    if row["grade"] not in GRADE_ORDER:
        raise EvidenceLifecycleError("CLAIM_GRADE_INVALID", row["claim_id"])
    if row["residual_id"] is not None and not isinstance(row["residual_id"], str):
        raise EvidenceLifecycleError("CLAIM_RESIDUAL_INVALID", row["claim_id"])
    if row["supersedes"] is not None and not isinstance(row["supersedes"], str):
        raise EvidenceLifecycleError("CLAIM_SUPERSEDES_INVALID", row["claim_id"])
    raw_text = canonical_json_bytes(row).decode("ascii")
    if re.search(r"(?i)(?:[a-z]:\\\\|/users/|/projects/|\\\\\\\\[a-z])", raw_text):
        raise EvidenceLifecycleError("CLAIM_ABSOLUTE_PATH_FORBIDDEN", row["claim_id"])


def _validate_root_record(obj: dict[str, Any], label: str) -> None:
    if obj.get("schema_version") != SCHEMA_VERSION:
        raise EvidenceLifecycleError("ROOT_SCHEMA_INVALID", label)
    if obj.get("kind") != BUNDLE_ROOT_KIND:
        raise EvidenceLifecycleError("ROOT_KIND_INVALID", label)
    for k in ("bundle_id", "root_hash", "header_digest"):
        if not isinstance(obj.get(k), str):
            raise EvidenceLifecycleError("ROOT_FIELD_INVALID", f"{label}:{k}")
    for k in ("root_hash", "header_digest"):
        if not HEX64_RE.fullmatch(obj[k]):
            raise EvidenceLifecycleError("ROOT_HASH_INVALID", f"{label}:{k}")
    if type(obj.get("leaf_count")) is not int or obj["leaf_count"] < 0:
        raise EvidenceLifecycleError("ROOT_LEAF_COUNT_INVALID", label)
    prev = obj.get("prev_root_hash")
    if prev is not None and (not isinstance(prev, str) or not HEX64_RE.fullmatch(prev)):
        raise EvidenceLifecycleError("ROOT_PREV_INVALID", label)


def build_state_ledger_file(path: str | Path, records: list[dict[str, Any]],
                            state: str, existing_retired: dict[str, dict[str, Any]] | None = None
                            ) -> dict[str, Any]:
    rows = _build_state_rows(records, state, existing_retired)
    _atomic_write(Path(path), _state_ledger_bytes(rows))
    counts = {s: sum(1 for r in rows if r["state"] == s) for s in STATES}
    return {"ok": True, "state_ledger": str(path), "file_count": len(rows),
            "state_counts": counts, "sha256": sha256_file(path)}


def build_bundle(bundle_dir: str | Path, claims: Iterable[dict[str, Any]], *,
                 sealed_version: str, ticket: str = "73",
                 bundle_id: str = "AES-T73-EVIDENCE-BUNDLE-2026-12-30",
                 claim_ceiling: str = CLAIM_CEILING,
                 state_rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    bdir = Path(bundle_dir).resolve()
    bdir.mkdir(parents=True, exist_ok=True)
    if _is_reparse(bdir):
        raise EvidenceLifecycleError("REPARSE_UNSUPPORTED", "bundle dir reparse")
    claim_rows = [dict(c) for c in claims]
    claim_rows.sort(key=lambda r: str(r.get("claim_id", "")))
    seen_ids = set()
    for i, row in enumerate(claim_rows, 1):
        _validate_claim_row(row, i)
        cid = row["claim_id"]
        if cid in seen_ids:
            raise EvidenceLifecycleError("CLAIM_ID_DUPLICATE", cid)
        seen_ids.add(cid)
    header = {
        "schema_version": SCHEMA_VERSION,
        "kind": BUNDLE_HEADER_KIND,
        "ticket": str(ticket),
        "sealed_version": sealed_version,
        "claim_ceiling": claim_ceiling,
        "expected_rows": len(claim_rows),
        "bundle_id": bundle_id,
    }
    header_bytes = canonical_json_bytes(header)
    header_digest = sha256_bytes(header_bytes)
    body_bytes = b"".join(canonical_json_bytes(r) + b"\n" for r in claim_rows)
    bundle_bytes = header_bytes + b"\n" + body_bytes
    leaf_hashes = [sha256_bytes(canonical_json_bytes(r)) for r in claim_rows]
    root_hash = sha256_bytes("".join(sorted(leaf_hashes)).encode("ascii"))
    # Preserve/extend root history when rebuilding an existing bundle.
    roots_path = bdir / "roots.jsonl"
    root_path = bdir / "root.json"
    old_roots: list[dict[str, Any]] = []
    prev_root_hash = None
    if roots_path.exists():
        old_roots = _parse_jsonl_canonical(roots_path.read_bytes(), "roots.jsonl")
        if not old_roots:
            raise EvidenceLifecycleError("ROOT_HISTORY_EMPTY", "roots.jsonl exists but empty")
        for i, rec in enumerate(old_roots):
            _validate_root_record(rec, f"roots.jsonl:{i + 1}")
            expected_prev = None if i == 0 else old_roots[i - 1]["root_hash"]
            if rec.get("prev_root_hash") != expected_prev:
                raise EvidenceLifecycleError("ROOT_CHAIN_BROKEN", f"roots.jsonl:{i + 1}")
        if root_path.exists():
            old_current = _read_json(root_path)
            if old_current != old_roots[-1]:
                raise EvidenceLifecycleError("ROOT_CURRENT_MISMATCH", "root.json != last roots.jsonl")
        prev_root_hash = old_roots[-1]["root_hash"]
    if (old_roots and old_roots[-1]["root_hash"] == root_hash
            and old_roots[-1]["header_digest"] == header_digest
            and old_roots[-1]["leaf_count"] == len(claim_rows)):
        # Same canonical bundle content: keep the existing root record rather
        # than appending a self-referential duplicate to the history chain.
        root = old_roots[-1]
        new_roots_bytes = b"".join(
            canonical_json_bytes(r) + b"\n" for r in old_roots)
    else:
        root = {
            "schema_version": SCHEMA_VERSION,
            "kind": BUNDLE_ROOT_KIND,
            "bundle_id": bundle_id,
            "root_hash": root_hash,
            "leaf_count": len(claim_rows),
            "header_digest": header_digest,
            "prev_root_hash": prev_root_hash,
            "created_at": utcnow(),
        }
        new_roots_bytes = b"".join(canonical_json_bytes(r) + b"\n" for r in old_roots)
        new_roots_bytes += canonical_json_bytes(root) + b"\n"
    root_bytes = canonical_json_bytes(root) + b"\n"
    state_bytes = _state_ledger_bytes(state_rows or [])
    tombstones_path = bdir / "tombstones.jsonl"
    if not tombstones_path.exists():
        _atomic_write(tombstones_path, b"")
    # Write in an order that keeps root.json and roots.jsonl either both old or
    # both new on normal failure paths; roots.jsonl is written last.
    _atomic_write(bdir / "bundle.jsonl", bundle_bytes)
    _atomic_write(bdir / "state-ledger.jsonl", state_bytes)
    _atomic_write(root_path, root_bytes)
    _atomic_write(roots_path, new_roots_bytes)
    return {
        "ok": True,
        "bundle_dir": str(bdir),
        "bundle_sha256": sha256_bytes(bundle_bytes),
        "header_digest": header_digest,
        "root": root,
        "leaf_count": len(claim_rows),
        "state_row_count": len(state_rows or []),
    }


def verify_bundle(bundle_dir: str | Path, *, cas_root: str | Path | None = None,
                  deep_cas: bool = False) -> dict[str, Any]:
    bdir = Path(bundle_dir).resolve()
    errors: list[str] = []
    header: dict[str, Any] | None = None
    rows: list[dict[str, Any]] = []
    root: dict[str, Any] | None = None
    roots: list[dict[str, Any]] = []
    state_rows: list[dict[str, Any]] = []
    tombstones: list[dict[str, Any]] = []
    counts = {"claims": 0, "tombstones": 0, "state_rows": 0}
    try:
        bundle_bytes = (bdir / "bundle.jsonl").read_bytes()
        if not bundle_bytes.endswith(b"\n"):
            raise EvidenceLifecycleError("BUNDLE_NOT_NEWLINE_TERMINATED", "bundle.jsonl")
        lines = bundle_bytes.split(b"\n")[:-1]
        if not lines:
            raise EvidenceLifecycleError("BUNDLE_EMPTY", "bundle.jsonl")
        parsed = []
        for i, line in enumerate(lines, 1):
            obj = json.loads(line.decode("ascii"))
            if not isinstance(obj, dict):
                raise EvidenceLifecycleError("BUNDLE_LINE_NOT_OBJECT", str(i))
            if canonical_json_bytes(obj) != line:
                raise EvidenceLifecycleError("BUNDLE_LINE_NOT_CANONICAL", str(i))
            parsed.append((line, obj))
        header, header_line = parsed[0][1], parsed[0][0]
        if header.get("kind") != BUNDLE_HEADER_KIND or header.get("schema_version") != SCHEMA_VERSION:
            raise EvidenceLifecycleError("BUNDLE_HEADER_INVALID", "kind/schema")
        for k in ("ticket", "sealed_version", "claim_ceiling", "bundle_id"):
            if not isinstance(header.get(k), str) or not header[k]:
                raise EvidenceLifecycleError("BUNDLE_HEADER_FIELD_INVALID", k)
        if header.get("claim_ceiling") != CLAIM_CEILING:
            raise EvidenceLifecycleError("BUNDLE_CLAIM_CEILING_INVALID", "claim_ceiling")
        if type(header.get("expected_rows")) is not int or header["expected_rows"] < 0:
            raise EvidenceLifecycleError("BUNDLE_EXPECTED_ROWS_INVALID", "expected_rows")
        rows = [obj for _, obj in parsed[1:]]
        seen = set()
        for i, row in enumerate(rows, 1):
            _validate_claim_row(row, i)
            cid = row["claim_id"]
            if cid in seen:
                raise EvidenceLifecycleError("CLAIM_ID_DUPLICATE", cid)
            seen.add(cid)
        if [r["claim_id"] for r in rows] != sorted(r["claim_id"] for r in rows):
            raise EvidenceLifecycleError("BUNDLE_NOT_SORTED", "claims must be sorted by claim_id")
        leaf_hashes = [sha256_bytes(canonical_json_bytes(r)) for r in rows]
        computed_root = sha256_bytes("".join(sorted(leaf_hashes)).encode("ascii"))
        computed_header_digest = sha256_bytes(header_line)
        root_raw = (bdir / "root.json").read_bytes()
        root = json.loads(root_raw.decode("ascii"))
        if canonical_json_bytes(root) + b"\n" != root_raw:
            raise EvidenceLifecycleError("ROOT_NOT_CANONICAL", "root.json")
        _validate_root_record(root, "root.json")
        if root["bundle_id"] != header["bundle_id"]:
            raise EvidenceLifecycleError("ROOT_BUNDLE_ID_MISMATCH", "bundle_id")
        if root["root_hash"] != computed_root:
            raise EvidenceLifecycleError("ROOT_HASH_MISMATCH",
                                         f"{root['root_hash']} != {computed_root}")
        if root["header_digest"] != computed_header_digest:
            raise EvidenceLifecycleError("HEADER_DIGEST_MISMATCH", "header_digest")
        if header["expected_rows"] != len(rows) or root["leaf_count"] != len(rows):
            raise EvidenceLifecycleError(
                "BUNDLE_ROW_COUNT_MISMATCH",
                f"{header['expected_rows']}/{root['leaf_count']} != {len(rows)}")
        roots = _parse_jsonl_canonical((bdir / "roots.jsonl").read_bytes(), "roots.jsonl")
        if not roots:
            raise EvidenceLifecycleError("ROOT_HISTORY_MISSING", "roots.jsonl")
        for i, rec in enumerate(roots):
            _validate_root_record(rec, f"roots.jsonl:{i + 1}")
            expect = None if i == 0 else roots[i - 1]["root_hash"]
            if rec.get("prev_root_hash") != expect:
                raise EvidenceLifecycleError("ROOT_CHAIN_BROKEN", f"roots.jsonl:{i + 1}")
        if roots[-1] != root:
            raise EvidenceLifecycleError("ROOT_CURRENT_NOT_LAST", "roots.jsonl tail")
        tombstones = _parse_jsonl_canonical((bdir / "tombstones.jsonl").read_bytes(),
                                            "tombstones.jsonl")
        _validate_tombstones(tombstones)
        state_rows = _parse_jsonl_canonical((bdir / "state-ledger.jsonl").read_bytes(),
                                            "state-ledger.jsonl")
        _validate_state_rows(state_rows, tombstone_paths={t["deleted_what"] for t in tombstones})
    except (OSError, json.JSONDecodeError, EvidenceLifecycleError) as exc:
        if isinstance(exc, EvidenceLifecycleError):
            errors.append(f"{exc.code}:{exc.message}")
        else:
            errors.append(f"BUNDLE_READ_ERROR:{type(exc).__name__}:{exc}")
    cas_summary = {"checked": 0, "missing": [], "mismatch": [], "not_readonly": []}
    if not errors and cas_root is not None and deep_cas:
        cas = Path(cas_root).resolve()
        needed = {parse_digest_ref(r["evidence_digest"]) for r in rows}
        for s in state_rows:
            needed.add(parse_digest_ref(s["digest"]))
        for digest in sorted(needed):
            cas_summary["checked"] += 1
            v = verify_cas_object(cas, digest)
            if not v["ok"]:
                if v["error"] == "CAS_MISSING":
                    cas_summary["missing"].append(digest)
                elif v["error"] == "CAS_NOT_READONLY":
                    cas_summary["not_readonly"].append(digest)
                else:
                    cas_summary["mismatch"].append(digest)
        if cas_summary["missing"]:
            errors.append("CAS_MISSING:" + str(len(cas_summary["missing"])))
        if cas_summary["mismatch"]:
            errors.append("CAS_MISMATCH:" + str(len(cas_summary["mismatch"])))
        if cas_summary["not_readonly"]:
            errors.append("CAS_NOT_READONLY:" + str(len(cas_summary["not_readonly"])))
    state_counts = {s: sum(1 for r in state_rows if r.get("state") == s) for s in STATES}
    counts = {"claims": len(rows), "tombstones": len(tombstones),
              "state_rows": len(state_rows)}
    return {
        "ok": not errors,
        "errors": errors,
        "claim_ceiling": CLAIM_CEILING,
        "header": header,
        "claim_rows": rows,
        "root": root,
        "root_hash": root.get("root_hash") if root else None,
        "leaf_count": len(rows),
        "root_history_count": len(roots),
        "tombstones_count": len(tombstones),
        "state_counts": state_counts,
        "counts": counts,
        "cas": cas_summary,
    }


def _validate_tombstones(rows: list[dict[str, Any]]) -> None:
    prev = "GENESIS"
    seen = set()
    for i, row in enumerate(rows, 1):
        if row.get("kind") != TOMBSTONE_KIND or row.get("schema_version") != SCHEMA_VERSION:
            raise EvidenceLifecycleError("TOMBSTONE_KIND_INVALID", str(i))
        for k in ("tombstone_id", "deleted_what", "rule", "when",
                  "original_digest", "approval_gate", "prev_hash", "entry_hash"):
            if k not in row:
                raise EvidenceLifecycleError("TOMBSTONE_FIELD_MISSING", f"{i}:{k}")
        tid = row["tombstone_id"]
        if tid in seen:
            raise EvidenceLifecycleError("TOMBSTONE_ID_DUPLICATE", str(tid))
        seen.add(tid)
        safe_rel(row["deleted_what"], "deleted_what")
        parse_digest_ref(row["original_digest"], "original_digest")
        if row.get("prev_hash") != prev:
            raise EvidenceLifecycleError("TOMBSTONE_CHAIN_BROKEN", str(i))
        body = {k: v for k, v in row.items() if k != "entry_hash"}
        if row.get("entry_hash") != _tombstone_hash(body):
            raise EvidenceLifecycleError("TOMBSTONE_HASH_MISMATCH", str(i))
        prev = row["entry_hash"]


def _validate_state_rows(rows: list[dict[str, Any]],
                         tombstone_paths: set[str] | None = None) -> None:
    tombstone_paths = tombstone_paths or set()
    seen = set()
    for i, row in enumerate(rows, 1):
        for k in ("logical_path", "digest", "bytes", "file_grade",
                  "effective_grade", "rule_id", "state"):
            if k not in row:
                raise EvidenceLifecycleError("STATE_FIELD_MISSING", f"{i}:{k}")
        logical = safe_rel(row["logical_path"], "logical_path")
        if logical in seen:
            raise EvidenceLifecycleError("STATE_LOGICAL_PATH_DUPLICATE", logical)
        seen.add(logical)
        parse_digest_ref(row["digest"], "digest")
        if type(row["bytes"]) is not int or row["bytes"] < 0:
            raise EvidenceLifecycleError("STATE_BYTES_INVALID", logical)
        if row["file_grade"] not in GRADE_ORDER or row["effective_grade"] not in GRADE_ORDER:
            raise EvidenceLifecycleError("STATE_GRADE_INVALID", logical)
        if row["state"] not in STATES:
            raise EvidenceLifecycleError("STATE_INVALID", logical)
        if row["state"] == "RETIRED" and logical not in tombstone_paths:
            raise EvidenceLifecycleError("STATE_RETIRED_WITHOUT_TOMBSTONE", logical)


def append_tombstone(bundle_dir: str | Path, *, deleted_what: str, rule: str,
                     original_digest: str, approval_gate: str) -> dict[str, Any]:
    bdir = Path(bundle_dir).resolve()
    logical = safe_rel(deleted_what, "deleted_what")
    digest = parse_digest_ref(original_digest, "original_digest")
    if not isinstance(rule, str) or not rule.strip():
        raise EvidenceLifecycleError("TOMBSTONE_RULE_MISSING", "rule")
    if not isinstance(approval_gate, str) or not approval_gate.strip():
        raise EvidenceLifecycleError("TOMBSTONE_APPROVAL_MISSING", "approval_gate")
    path = bdir / "tombstones.jsonl"
    existing = []
    if path.exists():
        existing = _parse_jsonl_canonical(path.read_bytes(), "tombstones.jsonl")
        _validate_tombstones(existing)
    prev = existing[-1]["entry_hash"] if existing else "GENESIS"
    entry = {
        "schema_version": SCHEMA_VERSION,
        "kind": TOMBSTONE_KIND,
        "tombstone_id": "TMB-" + uuid.uuid4().hex[:12],
        "deleted_what": logical,
        "rule": rule.strip(),
        "when": utcnow(),
        "original_digest": digest_ref(digest),
        "approval_gate": approval_gate.strip(),
        "prev_hash": prev,
    }
    entry["entry_hash"] = _tombstone_hash(entry)
    line = canonical_json_bytes(entry) + b"\n"
    existing_bytes = path.read_bytes() if path.exists() else b""
    _atomic_write(path, existing_bytes + line)
    return {"ok": True, "tombstone": entry}


def _merge_retired_state(bundle_dir: Path) -> dict[str, dict[str, Any]]:
    path = bundle_dir / "state-ledger.jsonl"
    if not path.exists():
        return {}
    rows = _parse_jsonl_canonical(path.read_bytes(), "state-ledger.jsonl")
    return {r["logical_path"]: r for r in rows if r.get("state") == "RETIRED"}


# ---------------------------------------------------------------------------
# Ingestion orchestration and atomic closeout

def _scan_all(repo_root: Path, source_roots: Iterable[str],
              extra_roots: Iterable[tuple[str, Path]]) -> list[dict[str, Any]]:
    entries = _scan_inputs(repo_root, source_roots, extra_roots)
    return _grade_entries(entries)


def ingest(repo_root: str | Path, cas_root: str | Path,
           source_roots: Iterable[str] = DEFAULT_SOURCE_ROOTS,
           extra_roots: Iterable[tuple[str, Path]] = (),
           state_out: str | Path | None = None,
           state: str = "VERIFIED") -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    cas = Path(cas_root).resolve()
    _ensure_cas_outside_repo(repo, cas)
    graded = _scan_all(repo, source_roots, extra_roots)
    before = _source_root_snapshot(repo, source_roots)
    cas_summary = _ingest_entries(cas, graded)
    after = _source_root_snapshot(repo, source_roots)
    if before != after:
        raise EvidenceLifecycleError("SOURCE_MUTATED_DURING_INGEST",
                                     "source root file/bytes snapshot changed")
    state_info = None
    if state_out:
        existing_retired = {}
        sp = Path(state_out)
        if sp.exists():
            try:
                existing_retired = {
                    r["logical_path"]: r
                    for r in _parse_jsonl_canonical(sp.read_bytes(), "state-ledger.jsonl")
                    if r.get("state") == "RETIRED"
                }
            except EvidenceLifecycleError:
                existing_retired = {}
        state_info = build_state_ledger_file(sp, graded, state, existing_retired)
    return {
        "ok": True,
        "kind": "T73_CAS_INGEST_RECEIPT",
        "claim_ceiling": CLAIM_CEILING,
        "cas": cas_summary,
        "state": state_info,
        "source_root_snapshot": after,
        "batch_reconciliation_diff": 0,
        "grade_summary": _grade_summary(graded),
        "records": [_public_record(r) for r in graded],
    }


def _source_root_snapshot(repo: Path, source_roots: Iterable[str]) -> dict[str, list[Any]]:
    out: dict[str, list[Any]] = {}
    for rel_root in source_roots:
        rel = safe_rel(rel_root, "source_root")
        root = _resolve_inside(repo, rel, "source_root")
        files = _walk_root(root)
        out[rel] = [len(files), sum(p.stat().st_size for p in files)]
    return out


def closeout(repo_root: str | Path, cas_root: str | Path, bundle_dir: str | Path,
             claims: list[dict[str, Any]], *, sealed_version: str,
             ticket: str = "73", bundle_id: str = "AES-T73-EVIDENCE-BUNDLE-2026-12-30",
             source_roots: Iterable[str] = DEFAULT_SOURCE_ROOTS,
             extra_roots: Iterable[tuple[str, Path]] = (),
             receipt_path: str | Path | None = None,
             claim_ceiling: str = CLAIM_CEILING) -> dict[str, Any]:
    """Single fail-closed AES evidence closeout: CAS ingest + bundle + verify."""
    repo = Path(repo_root).resolve()
    cas = Path(cas_root).resolve()
    bdir = Path(bundle_dir).resolve()
    _ensure_cas_outside_repo(repo, cas)
    rpath = Path(receipt_path) if receipt_path else (bdir / "closeout-receipt.json")
    rpath.parent.mkdir(parents=True, exist_ok=True)
    # Remove any prior success receipt from the active slot before we begin.
    if rpath.exists():
        prior = rpath.with_name(rpath.stem + ".prev" + rpath.suffix)
        try:
            os.replace(rpath, prior)
        except OSError as exc:
            raise EvidenceLifecycleError("RECEIPT_CANNOT_RETIRE_PRIOR",
                                         f"{rpath.name}: {exc}") from exc
    try:
        before = _source_root_snapshot(repo, source_roots)
        graded = _scan_all(repo, source_roots, extra_roots)
        cas_summary = _ingest_entries(cas, graded)
        after = _source_root_snapshot(repo, source_roots)
        if before != after:
            raise EvidenceLifecycleError("SOURCE_MUTATED_DURING_CLOSEOUT",
                                         "source root snapshot changed")
        existing_retired = _merge_retired_state(bdir)
        state_rows = _build_state_rows(graded, "VERIFIED", existing_retired)
        built = build_bundle(
            bdir, claims, sealed_version=sealed_version, ticket=ticket,
            bundle_id=bundle_id, claim_ceiling=claim_ceiling,
            state_rows=state_rows,
        )
        verified = verify_bundle(bdir, cas_root=cas, deep_cas=True)
        if not verified["ok"]:
            raise EvidenceLifecycleError("BUNDLE_VERIFY_FAILED",
                                         ";".join(verified["errors"]))
        repo_records = [r for r in graded if r["origin"] == "repo"]
        effective_a = {r["sha256"] for r in repo_records if r["effective_grade"] == "A"}
        a_cas_missing = []
        for d in sorted(effective_a):
            if not verify_cas_object(cas, d)["ok"]:
                a_cas_missing.append(d)
        if a_cas_missing:
            raise EvidenceLifecycleError("A_GRADE_MISSING_IN_CAS", str(len(a_cas_missing)))
        batch_diff = 0
        if before != after:
            batch_diff = sum(abs(before[r][0] - after[r][0]) for r in before)
        full_grade = _grade_summary(graded)
        repo_grade = _grade_summary(repo_records)
        receipt = {
            "schema_version": SCHEMA_VERSION,
            "kind": CLOSEOUT_KIND,
            "ticket": str(ticket),
            "sealed_version": sealed_version,
            "created_at": utcnow(),
            "claim_ceiling": claim_ceiling,
            "ok": True,
            "cas": cas_summary,
            "grade_scope": {
                "repo_source_files": len(repo_records),
                "extra_claim_evidence_files": len(graded) - len(repo_records),
                "repo_only_grade_summary": {
                    "file_grade_counts": repo_grade["file_grade_counts"],
                    "effective_grade_counts": repo_grade["effective_grade_counts"],
                    "rule_counts": repo_grade["rule_counts"],
                },
            },
            "bundle": {
                "bundle_id": bundle_id,
                "bundle_sha256": built["bundle_sha256"],
                "header_digest": built["header_digest"],
                "root_hash": verified["root_hash"],
                "leaf_count": verified["leaf_count"],
                "root_history_count": verified["root_history_count"],
            },
            "state_counts": verified["state_counts"],
            "tombstones_count": verified["tombstones_count"],
            "grade_summary": {
                "scope": "all_ingested_repo_plus_extra_claim_evidence",
                "file_grade_counts": full_grade["file_grade_counts"],
                "effective_grade_counts": full_grade["effective_grade_counts"],
                "rule_counts": full_grade["rule_counts"],
            },
            "acceptance": {
                "a_grade_missing_repo_or_cas": 0,
                "digest_mismatch": 0,
                "protected_path_diff": None,
                "batch_reconciliation_diff": batch_diff,
            },
            "source_root_snapshot_before": before,
            "source_root_snapshot_after": after,
            "fail_closed": True,
        }
        receipt["receipt_digest"] = canonical_digest(receipt)
        _write_json(rpath, receipt)
        return receipt
    except Exception as exc:
        failure = {
            "schema_version": SCHEMA_VERSION,
            "kind": "T73_EVIDENCE_CLOSEOUT_FAILURE",
            "ok": False,
            "created_at": utcnow(),
            "claim_ceiling": claim_ceiling,
            "error": getattr(exc, "code", type(exc).__name__),
            "message": str(exc),
        }
        try:
            _write_json(bdir / "closeout-failure.json", failure)
        except Exception:
            pass
        if isinstance(exc, EvidenceLifecycleError):
            raise
        raise EvidenceLifecycleError("CLOSEOUT_FAILED", str(exc)) from exc


def query_claim(bundle_dir: str | Path, claim_id: str, *,
                cas_root: str | Path | None = None) -> dict[str, Any]:
    v = verify_bundle(bundle_dir, cas_root=cas_root, deep_cas=bool(cas_root))
    if not v["ok"]:
        return {"ok": False, "error": "BUNDLE_VERIFY_FAILED", "errors": v["errors"]}
    row = next((r for r in v["claim_rows"] if r["claim_id"] == claim_id), None)
    if row is None:
        return {"ok": False, "error": "CLAIM_NOT_FOUND", "claim_id": claim_id}
    d = parse_cas_store_id(row["store_id"])
    evidence: dict[str, Any] = {
        "digest": row["evidence_digest"],
        "store_id": row["store_id"],
        "verified": False,
    }
    if cas_root is not None:
        cas = Path(cas_root).resolve()
        vc = verify_cas_object(cas, d)
        evidence["verified"] = vc["ok"]
        evidence["bytes"] = vc.get("bytes")
        if vc["ok"]:
            evidence["cas_object"] = str(cas_object_path(cas, d))
        else:
            evidence["error"] = vc.get("error")
    return {
        "ok": True,
        "kind": "T73_CLAIM_QUERY_RESULT",
        "claim_ceiling": CLAIM_CEILING,
        "claim": row,
        "evidence": evidence,
        "bundle_root_hash": v["root_hash"],
    }


# ---------------------------------------------------------------------------
# A-grade manifest, root compare, secret scan, offsite staging, restore drill

def build_a_manifest(bundle_dir: str | Path, cas_root: str | Path,
                     out: str | Path, *,
                     offsite_root: str | Path | None = None,
                     offsite_store_label: str = "AES-T73-2026-12-30",
                     offsite_label: str = "NOT_OFFSITE_UNVERIFIED") -> dict[str, Any]:
    bdir = Path(bundle_dir).resolve()
    cas = Path(cas_root).resolve()
    v = verify_bundle(bdir, cas_root=cas, deep_cas=False)
    if not v["ok"]:
        raise EvidenceLifecycleError("BUNDLE_VERIFY_FAILED", ";".join(v["errors"]))
    state_rows = _parse_jsonl_canonical((bdir / "state-ledger.jsonl").read_bytes(),
                                        "state-ledger.jsonl")
    grouped: dict[str, dict[str, Any]] = {}
    for row in state_rows:
        if row["effective_grade"] != "A":
            continue
        d = parse_digest_ref(row["digest"])
        item = grouped.setdefault(d, {"digest": digest_ref(d), "bytes": row["bytes"],
                                      "effective_grade": "A", "repo_paths": []})
        item["repo_paths"].append(row["logical_path"])
    items = []
    missing_cas = []
    missing_offsite = []
    for d in sorted(grouped):
        item = grouped[d]
        item["repo_paths"] = sorted(item["repo_paths"])
        vc = verify_cas_object(cas, d)
        item["cas_store_id"] = cas_store_id(d)
        item["cas_verified"] = bool(vc["ok"])
        if not vc["ok"]:
            missing_cas.append(d)
        offsite_rel = f"objects/sha256/{d[:2]}/{d[2:4]}/{d}"
        item["offsite_store_id"] = f"offsite://{offsite_store_label}/sha256/{d}"
        item["offsite_relpath"] = offsite_rel
        item["offsite_verified"] = False
        if offsite_root is not None:
            op = Path(offsite_root).resolve() / offsite_rel
            if op.is_file() and sha256_file(op) == d and _is_readonly(op):
                item["offsite_verified"] = True
            else:
                missing_offsite.append(d)
        items.append(item)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "kind": "T73_A_GRADE_MANIFEST",
        "created_at": utcnow(),
        "claim_ceiling": CLAIM_CEILING,
        "bundle_root_hash": v["root_hash"],
        "bundle_header_digest": v["root"]["header_digest"],
        "bundle_leaf_count": v["leaf_count"],
        "a_digest_count": len(items),
        "a_repo_file_count": sum(len(i["repo_paths"]) for i in items),
        "a_unique_bytes": sum(i["bytes"] for i in items),
        "cas_missing": len(missing_cas),
        "offsite_checked": offsite_root is not None,
        "offsite_location_label": offsite_label,
        "offsite_is_true_offsite": offsite_label not in (
            "NOT_OFFSITE_UNVERIFIED", "UNVERIFIED_OFFSITE",
            "LOCAL_ANALOG_ONLY_NOT_OFFSITE"),
        "offsite_missing": len(missing_offsite) if offsite_root is not None else None,
        "items": items,
    }
    manifest["manifest_digest"] = canonical_digest(manifest)
    _write_json(Path(out), manifest)
    return {"ok": True, "out": str(out), "a_digest_count": len(items),
            "a_repo_file_count": manifest["a_repo_file_count"],
            "a_unique_bytes": manifest["a_unique_bytes"],
            "cas_missing": len(missing_cas),
            "offsite_missing": manifest["offsite_missing"],
            "bundle_root_hash": manifest["bundle_root_hash"],
            "manifest_digest": manifest["manifest_digest"]}


def compare_root(manifest_path: str | Path, bundle_dir: str | Path) -> dict[str, Any]:
    manifest = _read_json(Path(manifest_path))
    bdir = Path(bundle_dir).resolve()
    root_path = bdir / "root.json"
    if not root_path.is_file():
        return {"ok": False, "errors": ["ROOT_MISSING"]}
    root = _read_json(root_path)
    errors = []
    if manifest.get("kind") != "T73_A_GRADE_MANIFEST":
        errors.append("MANIFEST_KIND_INVALID")
    if manifest.get("bundle_root_hash") != root.get("root_hash"):
        errors.append("ROOT_HASH_MISMATCH")
    if manifest.get("bundle_header_digest") != root.get("header_digest"):
        errors.append("HEADER_DIGEST_MISMATCH")
    if manifest.get("bundle_leaf_count") != root.get("leaf_count"):
        errors.append("LEAF_COUNT_MISMATCH")
    expected = dict(manifest)
    got_digest = expected.pop("manifest_digest", None)
    if got_digest != canonical_digest(expected):
        errors.append("MANIFEST_DIGEST_MISMATCH")
    return {"ok": not errors, "errors": errors,
            "manifest_root_hash": manifest.get("bundle_root_hash"),
            "bundle_root_hash": root.get("root_hash"),
            "claim_ceiling": CLAIM_CEILING}


_TEXT_SCAN_SUFFIXES = {
    ".md", ".txt", ".py", ".json", ".tsv", ".yml", ".yaml", ".toml",
    ".sh", ".ps1", ".cfg", ".ini", ".log", ".jsonl", ".xml", ".csv",
    ".diff", ".patch", ".pin", ".sha256", "",
}


def secret_scan_cas(cas_root: str | Path, digests: Iterable[str],
                    logical_hints: dict[str, str] | None = None) -> dict[str, Any]:
    """Scan unique CAS objects for secret patterns; never emits secret values."""
    try:
        from . import security_v1  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        raise EvidenceLifecycleError("SECRET_SCANNER_UNAVAILABLE", str(exc)) from exc
    cas = Path(cas_root).resolve()
    findings: list[dict[str, Any]] = []
    scanned = 0
    skipped = 0
    zip_members = 0
    hints = logical_hints or {}
    for d in sorted(set(digests)):
        vc = verify_cas_object(cas, d)
        if not vc["ok"]:
            raise EvidenceLifecycleError("CAS_VERIFY_FAILED", f"{d}:{vc['error']}")
        p = cas_object_path(cas, d)
        hint = hints.get(d, d)
        suffix = Path(hint).suffix.lower()
        if suffix == ".zip":
            try:
                with zipfile.ZipFile(p) as zf:
                    for info in sorted(zf.infolist(), key=lambda i: i.filename):
                        if info.is_dir() or Path(info.filename).suffix.lower() not in _TEXT_SCAN_SUFFIXES:
                            continue
                        if info.file_size > 4 * 1024 * 1024:
                            skipped += 1
                            continue
                        data = zf.read(info.filename)
                        zip_members += 1
                        for f in security_v1.scan_text(
                                data.decode("utf-8", errors="replace"),
                                source=f"{hint}::{info.filename}"):
                            findings.append({**f, "digest": digest_ref(d)})
            except (zipfile.BadZipFile, OSError):
                findings.append({"kind": "archive_unreadable", "source": hint,
                                 "line": None, "digest": digest_ref(d)})
            continue
        if suffix in (".png", ".jpg", ".jpeg", ".gif", ".pyc", ".pyo"):
            skipped += 1
            continue
        scanned += 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        for f in security_v1.scan_text(text, source=hint):
            findings.append({**f, "digest": digest_ref(d)})
    hit_digests = sorted({parse_digest_ref(f["digest"]) for f in findings
                          if "digest" in f})
    return {
        "ok": not findings,
        "kind": "T73_SECRET_SCAN_RECEIPT",
        "claim_ceiling": CLAIM_CEILING,
        "files_scanned": scanned,
        "zip_members_scanned": zip_members,
        "files_skipped": skipped,
        "findings_count": len(findings),
        "findings": findings,
        "hit_digests": [digest_ref(d) for d in hit_digests],
    }


def stage_offsite(manifest_path: str | Path, cas_root: str | Path,
                  offsite_root: str | Path, *, out: str | Path | None = None,
                  offsite_label: str = "NOT_OFFSITE_UNVERIFIED") -> dict[str, Any]:
    """Copy A-grade unique objects to an offsite-like CAS root, quarantining hits.

    This function never deletes anything and does not claim cloud verification;
    the caller must label the destination (true offsite vs local analog).
    """
    manifest = _read_json(Path(manifest_path))
    if manifest.get("kind") != "T73_A_GRADE_MANIFEST":
        raise EvidenceLifecycleError("MANIFEST_KIND_INVALID", "A-grade manifest")
    cas = Path(cas_root).resolve()
    off = Path(offsite_root).resolve()
    _ensure_cas_outside_repo(cas, off)
    try:
        off.relative_to(cas)
        raise EvidenceLifecycleError("OFFSITE_INSIDE_CAS", "offsite root must differ from CAS")
    except ValueError:
        pass
    items = manifest.get("items") or []
    hints = {}
    for i in items:
        if i.get("repo_paths"):
            hints[parse_digest_ref(i["digest"])] = i["repo_paths"][0]
    digests = [parse_digest_ref(i["digest"]) for i in items]
    scan = secret_scan_cas(cas, digests, hints)
    quarantined = {parse_digest_ref(x) for x in scan["hit_digests"]}
    copied = existing = 0
    quarantined_items = []
    for item in items:
        d = parse_digest_ref(item["digest"])
        if d in quarantined:
            quarantined_items.append({"digest": item["digest"],
                                      "repo_paths": item.get("repo_paths", []),
                                      "reason": "SECRET_SCAN_HIT_QUARANTINED"})
            continue
        vc = verify_cas_object(cas, d)
        if not vc["ok"]:
            raise EvidenceLifecycleError("CAS_VERIFY_FAILED", f"{d}:{vc['error']}")
        data = cas_object_path(cas, d).read_bytes()
        state = write_cas_object(off, d, data)
        if state == "written":
            copied += 1
        else:
            existing += 1
    is_true_offsite = offsite_label not in (
        "NOT_OFFSITE_UNVERIFIED", "UNVERIFIED_OFFSITE",
        "LOCAL_ANALOG_ONLY_NOT_OFFSITE")
    receipt = {
        "ok": True,
        "kind": "T73_OFFSITE_STAGE_RECEIPT",
        "claim_ceiling": CLAIM_CEILING,
        "offsite_location_label": offsite_label,
        "source_is_true_offsite": is_true_offsite,
        "items_expected": len(items),
        "objects_copied": copied,
        "objects_existing": existing,
        "quarantined_count": len(quarantined_items),
        "quarantined": quarantined_items,
        "secret_scan": {
            "findings_count": scan["findings_count"],
            "files_scanned": scan["files_scanned"],
            "hit_digests": scan["hit_digests"],
        },
        "offsite_complete": len(quarantined_items) == 0 and is_true_offsite,
        "local_analog_complete": len(quarantined_items) == 0 and not is_true_offsite,
    }
    if out:
        _write_json(Path(out), receipt)
    return receipt


def restore_drill(manifest_path: str | Path, offsite_root: str | Path,
                  restore_dir: str | Path, *, out: str | Path | None = None,
                  offsite_label: str = "UNVERIFIED_OFFSITE") -> dict[str, Any]:
    manifest = _read_json(Path(manifest_path))
    if manifest.get("kind") != "T73_A_GRADE_MANIFEST":
        raise EvidenceLifecycleError("MANIFEST_KIND_INVALID", "A-grade manifest")
    off = Path(offsite_root).resolve()
    rd = Path(restore_dir).resolve()
    rd.mkdir(parents=True, exist_ok=True)
    errors = []
    verified = 0
    missing = []
    mismatch = []
    for item in manifest.get("items") or []:
        d = parse_digest_ref(item["digest"])
        rel = item.get("offsite_relpath") or f"objects/sha256/{d[:2]}/{d[2:4]}/{d}"
        src = off / rel
        if not src.is_file() or _is_reparse(src):
            missing.append(item["digest"])
            errors.append("OFFSITE_MISSING:" + item["digest"])
            continue
        data = src.read_bytes()
        if sha256_bytes(data) != d:
            mismatch.append(item["digest"])
            errors.append("OFFSITE_DIGEST_MISMATCH:" + item["digest"])
            continue
        dst = rd / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(dst, data)
        if sha256_file(dst) != d:
            mismatch.append(item["digest"])
            errors.append("RESTORE_DIGEST_MISMATCH:" + item["digest"])
            continue
        verified += 1
    receipt = {
        "ok": not errors,
        "kind": "T73_RESTORE_DRILL_RECEIPT",
        "claim_ceiling": CLAIM_CEILING,
        "source_label": offsite_label,
        "source_is_true_offsite": offsite_label not in (
            "LOCAL_ANALOG_ONLY_NOT_OFFSITE", "UNVERIFIED_OFFSITE"),
        "pc_cold_store_assumed_unavailable": True,
        "expected_a_digests": len(manifest.get("items") or []),
        "verified_a_digests": verified,
        "missing": missing,
        "mismatch": mismatch,
        "errors": errors,
        "restore_dir": str(rd),
    }
    if out:
        _write_json(Path(out), receipt)
    return receipt


# ---------------------------------------------------------------------------
# Protection tree digest, retirement guard, dangling-reference resolver

DEFAULT_PROTECTED_PATHS = (
    "release",
    "evidence",
    "closeout-2026-12-30",
    "construction",
    "CARD21-B-LEDGER-2026-12-29",
    "plugin-dist",
    "AMBP/r14", "AMBP/r16", "AMBP/r17", "AMBP/r18", "AMBP/r19", "AMBP/r20",
    "AMBP/acceptance", "AMBP/blueprint", "AMBP/bundle", "AMBP/full_scope",
    "AMBP/sources.json", "AMBP/dag.tsv",
    "core/ledger-pin.json", "core/toolchains/r14-toolchain.json",
    "TICKET63-PUSH-MANIFEST.json", "DELIVERY-MANIFEST.json",
)


def protected_tree_digest(repo_root: str | Path,
                          protected_paths: Iterable[str] = DEFAULT_PROTECTED_PATHS
                          ) -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    per_path: dict[str, dict[str, Any]] = {}
    entries: list[list[str]] = []
    total_bytes = 0
    errors = []
    for rel in protected_paths:
        try:
            rel_n = safe_rel(rel, "protected_path")
            p = _resolve_inside(repo, rel_n, "protected_path")
            if not p.exists():
                errors.append("PROTECTED_PATH_MISSING:" + rel_n)
                continue
            files = [p] if p.is_file() else _walk_root(p)
            path_hashes = []
            for f in files:
                rel_file = f.relative_to(repo).as_posix()
                h = sha256_file(f)
                path_hashes.append([rel_file, h])
                entries.append([rel_file, h])
            digest = sha256_bytes(canonical_json_bytes(path_hashes))
            per_path[rel_n] = {"file_count": len(files), "digest": digest,
                               "bytes": sum(f.stat().st_size for f in files)}
            total_bytes += per_path[rel_n]["bytes"]
        except EvidenceLifecycleError as exc:
            errors.append(f"{exc.code}:{rel}")
    entries.sort(key=lambda x: x[0])
    total_digest = sha256_bytes(canonical_json_bytes(entries))
    return {
        "ok": not errors,
        "kind": "T73_PROTECTED_TREE_DIGEST",
        "claim_ceiling": CLAIM_CEILING,
        "tree_digest": total_digest,
        "file_count": len(entries),
        "bytes": total_bytes,
        "per_path": per_path,
        "targets": [safe_rel(x, "protected_path") for x in protected_paths],
        "errors": errors,
    }


def _load_state_index(bundle_dir: Path) -> dict[str, dict[str, Any]]:
    rows = _parse_jsonl_canonical((bundle_dir / "state-ledger.jsonl").read_bytes(),
                                  "state-ledger.jsonl")
    return {r["logical_path"]: r for r in rows}


def retirement_check(bundle_dir: str | Path, cas_root: str | Path,
                     offsite_root: str | Path | None, logical_path: str,
                     *, repo_root: str | Path | None = None,
                     gate3_owner_approval: bool = False,
                     offsite_is_true_offsite: bool = False) -> dict[str, Any]:
    """Return eligibility; this ticket never deletes files from the repo."""
    bdir = Path(bundle_dir).resolve()
    index = _load_state_index(bdir)
    logical = safe_rel(logical_path, "logical_path")
    if logical not in index:
        return {"ok": False, "eligible": False, "delete_executed": False,
                "error": "LOGICAL_PATH_NOT_IN_STATE_LEDGER"}
    row = index[logical]
    d = parse_digest_ref(row["digest"])
    grade = row["effective_grade"]
    reasons: list[str] = []
    if grade == "A":
        vc = verify_cas_object(Path(cas_root).resolve(), d)
        if not vc["ok"]:
            reasons.append("A_GRADE_MISSING_CAS")
        if repo_root is not None:
            rp = Path(repo_root).resolve() / logical
            if not rp.is_file() or sha256_file(rp) != d:
                reasons.append("A_GRADE_MISSING_REPO_ORIGINAL")
        else:
            reasons.append("A_GRADE_REPO_CHECK_NOT_PERFORMED")
        if offsite_root is None:
            reasons.append("A_GRADE_MISSING_OFFSITE")
        else:
            op = Path(offsite_root).resolve() / "objects" / "sha256" / d[:2] / d[2:4] / d
            if not op.is_file() or sha256_file(op) != d or not _is_readonly(op):
                reasons.append("A_GRADE_MISSING_OFFSITE")
            elif not offsite_is_true_offsite:
                reasons.append("A_GRADE_OFFSITE_NOT_TRUE_OFFSITE")
    elif grade == "B":
        if not row.get("retention_until") and not row.get("retention_policy"):
            reasons.append("B_RETENTION_UNDEFINED")
    elif grade == "C":
        if not row.get("regeneration_verified"):
            reasons.append("C_REGENERATION_UNVERIFIED_RESIDUAL")
    else:
        reasons.append("GRADE_UNKNOWN_DEFAULT_A")
    if not gate3_owner_approval:
        reasons.append("GATE3_OWNER_APPROVAL_REQUIRED")
    return {
        "ok": True,
        "kind": "T73_RETIREMENT_CHECK",
        "logical_path": logical,
        "effective_grade": grade,
        "eligible": not reasons,
        "blocked_reasons": reasons,
        "delete_executed": False,
        "claim_ceiling": CLAIM_CEILING,
    }


def dangling_references(repo_root: str | Path, bundle_dir: str | Path,
                        cas_root: str | Path, *, out: str | Path | None = None
                        ) -> dict[str, Any]:
    repo = Path(repo_root).resolve()
    bdir = Path(bundle_dir).resolve()
    cas = Path(cas_root).resolve()
    v = verify_bundle(bdir, cas_root=cas, deep_cas=True)
    dangling: list[dict[str, Any]] = []
    resolved: list[dict[str, Any]] = []
    tombstones = _parse_jsonl_canonical((bdir / "tombstones.jsonl").read_bytes(),
                                        "tombstones.jsonl")
    tomb_by_path = {t["deleted_what"]: t for t in tombstones}
    for row in v.get("claim_rows", []):
        d = parse_cas_store_id(row["store_id"])
        vc = verify_cas_object(cas, d)
        item = {"kind": "claim", "claim_id": row["claim_id"],
                "store_id": row["store_id"], "resolved": vc["ok"]}
        if vc["ok"]:
            resolved.append(item)
        else:
            dangling.append({**item, "status": "UNVERIFIED",
                             "reason": vc.get("error")})
    state_rows = _parse_jsonl_canonical((bdir / "state-ledger.jsonl").read_bytes(),
                                        "state-ledger.jsonl")
    for s in state_rows:
        logical = s["logical_path"]
        if s["state"] == "RETIRED":
            if logical in tomb_by_path:
                resolved.append({"kind": "state", "logical_path": logical,
                                 "resolved": True, "via": "tombstone"})
            else:
                dangling.append({"kind": "state", "logical_path": logical,
                                 "resolved": False, "status": "UNVERIFIED",
                                 "reason": "RETIRED_WITHOUT_TOMBSTONE"})
        elif s.get("origin", "repo") == "repo" and logical.startswith("ticket73/"):
            resolved.append({"kind": "state", "logical_path": logical,
                             "resolved": True, "via": "logical_store"})
        else:
            p = repo / logical
            if p.is_file():
                resolved.append({"kind": "state", "logical_path": logical,
                                 "resolved": True, "via": "repo_path"})
            else:
                dangling.append({"kind": "state", "logical_path": logical,
                                 "resolved": False, "status": "UNVERIFIED",
                                 "reason": "REPO_FILE_MISSING_NOT_RETIRED"})
    for t in tombstones:
        d = parse_digest_ref(t["original_digest"])
        vc = verify_cas_object(cas, d)
        if not vc["ok"]:
            dangling.append({"kind": "tombstone",
                             "tombstone_id": t["tombstone_id"],
                             "resolved": False, "status": "UNVERIFIED",
                             "reason": "TOMBSTONE_ORIGINAL_NOT_IN_CAS"})
    result = {
        "ok": True,
        "kind": "T73_DANGLING_REFERENCE_RESOLVER",
        "claim_ceiling": CLAIM_CEILING,
        "bundle_ok": v["ok"],
        "resolved_count": len(resolved),
        "dangling_count": len(dangling),
        "dangling": dangling,
        "resolved": resolved,
        "non_gating": True,
    }
    if out:
        _write_json(Path(out), result)
    return result


# ---------------------------------------------------------------------------
# CLI

def _parse_extra_roots(values: list[str] | None) -> list[tuple[str, Path]]:
    out = []
    for v in values or []:
        if "=" not in v:
            raise EvidenceLifecycleError("BAD_EXTRA_ROOT", f"expected prefix=path: {v}")
        prefix, path = v.split("=", 1)
        safe_rel(prefix, "extra_prefix")
        out.append((prefix, Path(path).resolve()))
    return out


def _load_claims(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".jsonl":
        rows = []
        for i, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if obj.get("kind") == BUNDLE_HEADER_KIND:
                continue
            if not isinstance(obj, dict):
                raise EvidenceLifecycleError("CLAIMS_INVALID", str(i))
            rows.append(obj)
        return rows
    obj = json.loads(text)
    if isinstance(obj, list):
        return [dict(x) for x in obj]
    if isinstance(obj, dict) and isinstance(obj.get("claims"), list):
        return [dict(x) for x in obj["claims"]]
    raise EvidenceLifecycleError("CLAIMS_INVALID", "expected JSON list or {claims:[...]}")


def _cli_print(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="aes.evidence_lifecycle",
                                 description="AES evidence three-tier lifecycle")
    sub = ap.add_subparsers(dest="cmd", required=True)

    gs = sub.add_parser("grade-scan")
    gs.add_argument("--repo", required=True)
    gs.add_argument("--source-root", action="append", default=None)
    gs.add_argument("--out", required=True)
    gs.add_argument("--state-out", default=None)
    gs.add_argument("--state", default="UNMIGRATED", choices=STATES)

    ing = sub.add_parser("ingest")
    ing.add_argument("--repo", required=True)
    ing.add_argument("--cas", required=True)
    ing.add_argument("--source-root", action="append", default=None)
    ing.add_argument("--extra-root", action="append", default=[])
    ing.add_argument("--state-out", default=None)
    ing.add_argument("--out", required=True)

    co = sub.add_parser("closeout")
    co.add_argument("--repo", required=True)
    co.add_argument("--cas", required=True)
    co.add_argument("--bundle-dir", required=True)
    co.add_argument("--claims", required=True)
    co.add_argument("--sealed-version", required=True)
    co.add_argument("--ticket", default="73")
    co.add_argument("--bundle-id", default="AES-T73-EVIDENCE-BUNDLE-2026-12-30")
    co.add_argument("--source-root", action="append", default=None)
    co.add_argument("--extra-root", action="append", default=[])
    co.add_argument("--receipt", default=None)

    vf = sub.add_parser("verify")
    vf.add_argument("--bundle-dir", required=True)
    vf.add_argument("--cas", default=None)
    vf.add_argument("--deep-cas", action="store_true")
    vf.add_argument("--out", default=None)

    qu = sub.add_parser("query")
    qu.add_argument("--bundle-dir", required=True)
    qu.add_argument("--claim-id", required=True)
    qu.add_argument("--cas", default=None)

    am = sub.add_parser("manifest-build")
    am.add_argument("--bundle-dir", required=True)
    am.add_argument("--cas", required=True)
    am.add_argument("--offsite-root", default=None)
    am.add_argument("--offsite-label", default="NOT_OFFSITE_UNVERIFIED")
    am.add_argument("--out", required=True)

    cr = sub.add_parser("compare-root")
    cr.add_argument("--manifest", required=True)
    cr.add_argument("--bundle-dir", required=True)
    cr.add_argument("--out", default=None)

    st = sub.add_parser("offsite-stage")
    st.add_argument("--manifest", required=True)
    st.add_argument("--cas", required=True)
    st.add_argument("--offsite-root", required=True)
    st.add_argument("--offsite-label", default="NOT_OFFSITE_UNVERIFIED")
    st.add_argument("--out", required=True)

    rd = sub.add_parser("restore-drill")
    rd.add_argument("--manifest", required=True)
    rd.add_argument("--offsite-root", required=True)
    rd.add_argument("--restore-dir", required=True)
    rd.add_argument("--offsite-label", default="UNVERIFIED_OFFSITE")
    rd.add_argument("--out", required=True)

    tr = sub.add_parser("retire-check")
    tr.add_argument("--bundle-dir", required=True)
    tr.add_argument("--cas", required=True)
    tr.add_argument("--repo", default=None)
    tr.add_argument("--offsite-root", default=None)
    tr.add_argument("--logical-path", required=True)
    tr.add_argument("--gate3-owner-approval", action="store_true")
    tr.add_argument("--offsite-true", action="store_true")

    tb = sub.add_parser("append-tombstone")
    tb.add_argument("--bundle-dir", required=True)
    tb.add_argument("--logical-path", required=True)
    tb.add_argument("--rule", required=True)
    tb.add_argument("--original-digest", required=True)
    tb.add_argument("--approval-gate", required=True)

    td = sub.add_parser("tree-digest")
    td.add_argument("--repo", required=True)
    td.add_argument("--out", required=True)

    dr = sub.add_parser("resolver")
    dr.add_argument("--repo", required=True)
    dr.add_argument("--bundle-dir", required=True)
    dr.add_argument("--cas", required=True)
    dr.add_argument("--out", required=True)

    rc = sub.add_parser("rule-check")
    rc.add_argument("--out", default=None)
    return ap


def _dispatch(args: argparse.Namespace) -> dict[str, Any]:
    cmd = args.cmd
    if cmd == "grade-scan":
        roots = args.source_root or list(DEFAULT_SOURCE_ROOTS)
        repo = Path(args.repo).resolve()
        graded = _scan_all(repo, roots, [])
        summary = _grade_summary(graded)
        _write_json(Path(args.out), summary)
        if args.state_out:
            build_state_ledger_file(args.state_out, graded, args.state)
        return {"ok": summary["rule_check"]["ok"], "out": str(args.out),
                "file_count": summary["file_count"],
                "rule_counts": summary["rule_counts"],
                "file_grade_counts": summary["file_grade_counts"],
                "effective_grade_counts": summary["effective_grade_counts"],
                "rule_check_ok": summary["rule_check"]["ok"]}
    if cmd == "ingest":
        roots = args.source_root or list(DEFAULT_SOURCE_ROOTS)
        res = ingest(args.repo, args.cas, roots,
                     _parse_extra_roots(args.extra_root),
                     state_out=args.state_out)
        _write_json(Path(args.out), res)
        return {"ok": True, "out": str(args.out), "cas": res["cas"],
                "batch_reconciliation_diff": res["batch_reconciliation_diff"],
                "state": res["state"]}
    if cmd == "closeout":
        roots = args.source_root or list(DEFAULT_SOURCE_ROOTS)
        claims = _load_claims(Path(args.claims))
        res = closeout(args.repo, args.cas, args.bundle_dir, claims,
                       sealed_version=args.sealed_version, ticket=args.ticket,
                       bundle_id=args.bundle_id, source_roots=roots,
                       extra_roots=_parse_extra_roots(args.extra_root),
                       receipt_path=args.receipt)
        return res
    if cmd == "verify":
        res = verify_bundle(args.bundle_dir, cas_root=args.cas,
                            deep_cas=bool(args.deep_cas))
        if args.out:
            _write_json(Path(args.out), res)
        return {k: v for k, v in res.items() if k != "claim_rows"}
    if cmd == "query":
        return query_claim(args.bundle_dir, args.claim_id, cas_root=args.cas)
    if cmd == "manifest-build":
        return build_a_manifest(args.bundle_dir, args.cas, args.out,
                                offsite_root=args.offsite_root,
                                offsite_label=args.offsite_label)
    if cmd == "compare-root":
        res = compare_root(args.manifest, args.bundle_dir)
        if args.out:
            _write_json(Path(args.out), res)
        return res
    if cmd == "offsite-stage":
        return stage_offsite(args.manifest, args.cas, args.offsite_root,
                             out=args.out, offsite_label=args.offsite_label)
    if cmd == "restore-drill":
        return restore_drill(args.manifest, args.offsite_root, args.restore_dir,
                             out=args.out, offsite_label=args.offsite_label)
    if cmd == "retire-check":
        return retirement_check(args.bundle_dir, args.cas, args.offsite_root,
                                args.logical_path, repo_root=args.repo,
                                gate3_owner_approval=args.gate3_owner_approval,
                                offsite_is_true_offsite=args.offsite_true)
    if cmd == "append-tombstone":
        return append_tombstone(args.bundle_dir, deleted_what=args.logical_path,
                                rule=args.rule, original_digest=args.original_digest,
                                approval_gate=args.approval_gate)
    if cmd == "tree-digest":
        res = protected_tree_digest(args.repo)
        _write_json(Path(args.out), res)
        return {k: v for k, v in res.items() if k != "per_path"}
    if cmd == "resolver":
        res = dangling_references(args.repo, args.bundle_dir, args.cas, out=args.out)
        return {k: v for k, v in res.items() if k not in ("resolved", "resolved_sample")}
    if cmd == "rule-check":
        res = rule_self_check()
        if args.out:
            _write_json(Path(args.out), res)
        return res
    raise EvidenceLifecycleError("UNKNOWN_COMMAND", str(cmd))


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        res = _dispatch(args)
        _cli_print(res)
        return 0 if res.get("ok", True) else 1
    except EvidenceLifecycleError as exc:
        _cli_print({"ok": False, "error": {"code": exc.code, "message": exc.message}})
        return 2
    except Exception as exc:  # noqa: BLE001
        _cli_print({"ok": False, "error": {"code": type(exc).__name__.upper(),
                                           "message": str(exc)}})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
