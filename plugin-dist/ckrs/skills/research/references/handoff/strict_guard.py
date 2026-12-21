"""Strict handoff guards for CKRS v0.5 AES handoff (R2-P8).

These helpers are deliberately fail-closed and structural.  They are wired
into ``handoff/ckrs_module.py`` (the ``aes-handoff`` CLI and tree-pin
verification) rather than being test-only utilities.

Security ceiling: this module is *not* atomic filesystem security.  The
caller is responsible for materializing a private snapshot and preserving
immutability across verification.  The helpers check reparse/symlink and
hardlink markers before resolving paths, reject duplicate JSON keys and
duplicate/missing/unknown manifest members, and enforce a delivery artifact
extension allowlist.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import unicodedata
from pathlib import Path, PurePosixPath


REPARSE_ATTRIBUTE = 0x400
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

# Delivery artifacts are documents/data/images only.  Executable, script,
# shortcut and unknown/extensionless payloads are rejected.
ALLOWED_EXTENSIONS = frozenset({
    ".json", ".jsonl", ".ndjson",
    ".md", ".markdown", ".txt", ".rst",
    ".csv", ".tsv",
    ".html", ".htm", ".xml",
    ".yaml", ".yml", ".toml",
    ".pdf", ".docx", ".xlsx", ".pptx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
})

REQUIRED_DELIVERY_MEMBERS = (
    "brief.json", "jit-state.json", "query-summary.json", "report-audit.json",
)


class StrictGuardError(ValueError):
    """ValueError carrying a stable guard code for CLI diagnostics."""

    def __init__(self, code: str, detail: str = ""):
        self.code = code
        self.detail = detail
        message = code if not detail else f"{code}: {detail}"
        super().__init__(message)


def fail(reason: str):
    code, _, detail = str(reason).partition(":")
    raise StrictGuardError(code or "STRICT_GUARD_FAIL", detail)


def safe_rel(rel) -> bool:
    if (not isinstance(rel, str) or not rel or "\x00" in rel
            or "\\" in rel or ":" in rel or rel.startswith("/")):
        return False
    p = PurePosixPath(rel)
    return p.as_posix() == rel and ".." not in p.parts and "." not in p.parts


def extension_of(rel: str) -> str:
    return PurePosixPath(rel).suffix.lower()


def extension_allowed(rel: str) -> bool:
    return safe_rel(rel) and extension_of(rel) in ALLOWED_EXTENSIONS


def require_safe_rel(rel) -> str:
    if not safe_rel(rel):
        fail(f"UNSAFE_PATH:{rel!r}")
    return rel


def require_allowed_extension(rel: str) -> str:
    require_safe_rel(rel)
    suffix = extension_of(rel)
    if suffix not in ALLOWED_EXTENSIONS:
        fail(f"EXTENSION_NOT_ALLOWED:{rel}")
    return rel


def require_digest(value) -> str:
    if not isinstance(value, str) or not HEX64_RE.fullmatch(value):
        fail(f"BAD_DIGEST:{value!r}")
    return value


def _lstat(path: Path):
    """Indirection point used by tests to simulate an unavailable symlink."""
    return os.lstat(path)


def _is_reparse_stat(st) -> bool:
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & REPARSE_ATTRIBUTE)


def _absolute_nofollow(root) -> Path:
    # abspath normalizes without following the final symlink/reparse point.
    return Path(os.path.abspath(str(root)))


def assert_safe_root(root) -> Path:
    root_abs = _absolute_nofollow(root)
    try:
        st = _lstat(root_abs)
    except OSError as exc:
        fail(f"ROOT_MISSING:{root_abs}:{exc}")
    if _is_reparse_stat(st):
        fail(f"UNSAFE_ROOT_REPARSE:{root_abs}")
    if not stat.S_ISDIR(st.st_mode):
        fail(f"ROOT_NOT_DIRECTORY:{root_abs}")
    return root_abs


def regular_child(root, rel) -> Path:
    """Resolve ``rel`` under ``root`` while checking links before resolve.

    Every path component is lstat'd before any resolve call.  Absolute paths,
    drive letters, backslashes, traversal components, links/reparse points,
    hardlinks and non-regular files are rejected.  The final resolved path is
    additionally checked to stay inside the resolved root.
    """
    require_safe_rel(rel)
    root_abs = assert_safe_root(root)
    parts = rel.split("/")
    current = root_abs
    for idx, part in enumerate(parts):
        current = current / part
        try:
            st = _lstat(current)
        except OSError as exc:
            fail(f"MISSING_PATH:{rel}:{exc}")
        if _is_reparse_stat(st):
            fail(f"LINK_OR_REPARSE:{rel}")
        if idx < len(parts) - 1:
            if not stat.S_ISDIR(st.st_mode):
                fail(f"NON_DIRECTORY:{rel}")
        else:
            if not stat.S_ISREG(st.st_mode):
                fail(f"NON_REGULAR:{rel}")
            if getattr(st, "st_nlink", 1) != 1:
                fail(f"HARDLINK:{rel}")
    try:
        root_res = root_abs.resolve(strict=True)
        full_res = current.resolve(strict=True)
    except OSError as exc:
        fail(f"RESOLVE_FAILED:{rel}:{exc}")
    try:
        full_res.relative_to(root_res)
    except ValueError:
        fail(f"PATH_ESCAPE:{rel}")
    return full_res


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_bytes_regular(path: Path, rel: str) -> bytes:
    try:
        with path.open("rb") as fh:
            return fh.read()
    except OSError as exc:
        fail(f"READ_FAILED:{rel}:{exc}")


def snapshot(root) -> dict[str, str]:
    """Hash the complete tree without following links; fail on aliases."""
    root_abs = assert_safe_root(root)
    hashes: dict[str, str] = {}
    aliases: set[str] = set()

    def onerror(exc):
        raise exc

    try:
        walker = os.walk(root_abs, topdown=True, followlinks=False,
                         onerror=onerror)
        for parent, dirs, files in walker:
            for name in sorted(list(dirs) + list(files)):
                p = Path(parent) / name
                rel = p.relative_to(root_abs).as_posix()
                alias = unicodedata.normalize("NFC", rel).casefold()
                if alias in aliases:
                    fail(f"PATH_ALIAS:{rel}")
                aliases.add(alias)
                try:
                    st = _lstat(p)
                except OSError as exc:
                    fail(f"LSTAT_FAILED:{rel}:{exc}")
                if _is_reparse_stat(st):
                    fail(f"LINK_OR_REPARSE:{rel}")
                if name in files:
                    if not stat.S_ISREG(st.st_mode):
                        fail(f"NON_REGULAR:{rel}")
                    if getattr(st, "st_nlink", 1) != 1:
                        fail(f"HARDLINK:{rel}")
                    full = regular_child(root_abs, rel)
                    hashes[rel] = sha256_bytes(_read_bytes_regular(full, rel))
                else:
                    if not stat.S_ISDIR(st.st_mode):
                        fail(f"NOT_DIRECTORY:{rel}")
    except StrictGuardError:
        raise
    except OSError as exc:
        fail(f"SNAPSHOT_FAILED:{exc}")
    return dict(sorted(hashes.items()))


def read_json_strict(raw):
    """Parse JSON rejecting duplicate object keys and non-finite constants."""
    if isinstance(raw, (bytes, bytearray)):
        try:
            text = bytes(raw).decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            fail(f"JSON_ENCODING_INVALID:{exc}")
    elif isinstance(raw, str):
        text = raw
    else:
        fail("JSON_INPUT_INVALID")

    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                fail(f"DUPLICATE_JSON_KEY:{key}")
            obj[key] = value
        return obj

    def bad_constant(token):
        fail(f"NONFINITE_JSON:{token}")

    try:
        return json.loads(text, object_pairs_hook=pairs,
                          parse_constant=bad_constant)
    except StrictGuardError:
        raise
    except json.JSONDecodeError as exc:
        fail(f"JSON_INVALID:{exc}")
    except ValueError as exc:
        if isinstance(exc, StrictGuardError):
            raise
        fail(f"JSON_INVALID:{exc}")


def read_json_file(root, rel):
    path = regular_child(root, rel)
    return read_json_strict(_read_bytes_regular(path, rel))


def verify_exact_ledger_rows(manifest_files, ledger_rows):
    """Reject missing/extra/duplicate ledger rows against the manifest."""
    if not isinstance(manifest_files, list) or not isinstance(ledger_rows, list):
        fail("LEDGER_INPUT_NOT_LIST")
    declared = []
    seen_alias: set[str] = set()
    for item in manifest_files:
        if not isinstance(item, dict) or not safe_rel(item.get("path")):
            fail("UNSAFE_MANIFEST_PATH")
        rel = item["path"]
        alias = unicodedata.normalize("NFC", rel).casefold()
        if alias in seen_alias:
            fail(f"DUPLICATE_MANIFEST_PATH:{rel}")
        seen_alias.add(alias)
        declared.append(rel)
    actual = []
    seen_rows: set[str] = set()
    for row in ledger_rows:
        if not isinstance(row, dict) or not safe_rel(row.get("ref")):
            fail("UNSAFE_LEDGER_REF")
        ref = row["ref"]
        if ref in seen_rows:
            fail(f"DUPLICATE_LEDGER_ROW:{ref}")
        seen_rows.add(ref)
        actual.append(ref)
    ledger_declared = [x for x in declared
                       if PurePosixPath(x).name == "query-ledger.json"]
    if sorted(actual) != sorted(ledger_declared):
        missing = sorted(set(ledger_declared) - set(actual))
        extra = sorted(set(actual) - set(ledger_declared))
        fail(f"LEDGER_ROWS_NOT_EXACT:missing={missing[:3]}:extra={extra[:3]}")
    return {"ok": True, "ledger_count": len(actual)}


def exact_rows(ledger_rows, summary_rows, *, id_key, count_key,
               declared_total):
    """Compare two id/count row tables with strict int (no bool) counts."""
    def normalize(rows, label):
        if type(rows) is not list:
            fail(f"{label}_NOT_LIST")
        result: dict[str, int] = {}
        for row in rows:
            if type(row) is not dict:
                fail(f"{label}_ROW_NOT_OBJECT")
            key = row.get(id_key)
            count = row.get(count_key)
            if type(key) is not str or not key.strip() or key in result:
                fail(f"{label}_MISSING_OR_DUPLICATE_ID")
            if type(count) is not int or count < 0:
                fail(f"{label}_INVALID_COUNT")
            result[key] = count
        return result

    left = normalize(ledger_rows, "LEDGER")
    right = normalize(summary_rows, "SUMMARY")
    if left != right:
        fail("LEDGER_ROWS_NOT_EXACT")
    if type(declared_total) is not int or declared_total != sum(left.values()):
        fail("DECLARED_TOTAL_MISMATCH")
    return True


def bind_fields(expected, actual, fields) -> bool:
    if not isinstance(expected, dict) or not isinstance(actual, dict):
        fail("BINDING_INPUT_INVALID")
    if not isinstance(fields, (list, tuple)):
        fail("BINDING_FIELDS_INVALID")
    for key in fields:
        if not isinstance(key, str) or not key:
            fail("BINDING_FIELD_NAME_INVALID")
        if key not in expected or expected[key] is None:
            fail(f"BINDING_MISSING:{key}")
        if key not in actual or actual[key] is None:
            fail(f"BINDING_MISSING_ACTUAL:{key}")
        if type(expected[key]) is not type(actual[key]) \
                or expected[key] != actual[key]:
            fail(f"BINDING_MISMATCH:{key}")
    return True


def verify_manifest_no_duplicate_json(manifest_bytes_pairs):
    """Reject duplicate JSON keys recursively for named JSON byte payloads."""
    if not isinstance(manifest_bytes_pairs, (list, tuple)):
        fail("JSON_PAIRS_INVALID")
    checked = 0
    for pair in manifest_bytes_pairs:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            fail("JSON_PAIR_INVALID")
        name, data = pair
        if not safe_rel(name):
            fail(f"UNSAFE_PATH:{name!r}")
        read_json_strict(data)
        checked += 1
    return {"ok": True, "checked": checked}


def verify_delivery_manifest(root, manifest, *, required=None,
                             manifest_name="delivery-manifest.json",
                             snapshot_files=None) -> dict:
    """Verify one delivery manifest against the actual run directory."""
    root_abs = assert_safe_root(root)
    if not isinstance(manifest, dict):
        fail("MANIFEST_NOT_OBJECT")
    if manifest.get("kind") != "DeliveryManifest":
        fail("MANIFEST_KIND_INVALID")
    if manifest.get("schema_version") != 1:
        fail("MANIFEST_SCHEMA_VERSION_INVALID")
    if manifest.get("ok") is not True:
        fail("MANIFEST_OK_NOT_TRUE")
    issues = manifest.get("issues")
    if issues:
        fail(f"MANIFEST_ISSUES_PRESENT:{issues[:3]}")
    if manifest.get("root_ref") != ".":
        fail("MANIFEST_ROOT_REF_INVALID")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        fail("MANIFEST_FILES_EMPTY")
    declared: dict[str, dict] = {}
    aliases: set[str] = set()
    canonical_roles = []
    total_bytes = 0
    for row in files:
        if not isinstance(row, dict):
            fail("MANIFEST_ROW_NOT_OBJECT")
        rel = row.get("path")
        if not safe_rel(rel):
            fail(f"UNSAFE_PATH:{rel!r}")
        if rel == manifest_name:
            fail("MANIFEST_SELF_LISTED")
        if not extension_allowed(rel):
            fail(f"EXTENSION_NOT_ALLOWED:{rel}")
        alias = unicodedata.normalize("NFC", rel).casefold()
        if alias in aliases:
            fail(f"DUPLICATE_MANIFEST_PATH:{rel}")
        aliases.add(alias)
        digest = row.get("sha256")
        if not isinstance(digest, str) or not HEX64_RE.fullmatch(digest):
            fail(f"MANIFEST_SHA256_INVALID:{rel}")
        size = row.get("bytes")
        if type(size) is not int or size < 0:
            fail(f"MANIFEST_BYTES_INVALID:{rel}")
        if row.get("role") == "canonical_report":
            canonical_roles.append(rel)
        declared[rel] = row
        total_bytes += size

    canonical = manifest.get("canonical_report")
    if not safe_rel(canonical):
        fail("CANONICAL_REPORT_UNSAFE")
    if len(canonical_roles) != 1 or canonical_roles[0] != canonical:
        fail("CANONICAL_REPORT_BINDING_INVALID")
    if canonical not in declared:
        fail("CANONICAL_REPORT_NOT_IN_MANIFEST")
    if manifest.get("file_count") != len(declared):
        fail("MANIFEST_FILE_COUNT_MISMATCH")
    if manifest.get("total_bytes") != total_bytes:
        fail("MANIFEST_TOTAL_BYTES_MISMATCH")

    actual = (snapshot(root_abs) if snapshot_files is None
              else dict(snapshot_files))
    actual.pop(manifest_name, None)
    # Reject unsafe extension even on unlisted files before diff reporting.
    for rel in actual:
        if not extension_allowed(rel):
            fail(f"EXTENSION_NOT_ALLOWED:{rel}")
    missing = sorted(set(declared) - set(actual))
    unlisted = sorted(set(actual) - set(declared))
    if missing:
        fail(f"MISSING_MANIFEST_MEMBER:{missing[:3]}")
    if unlisted:
        fail(f"UNLISTED_MANIFEST_MEMBER:{unlisted[:3]}")

    required_list = tuple(REQUIRED_DELIVERY_MEMBERS if required is None
                          else required)
    for rel in required_list:
        if rel not in declared:
            fail(f"MISSING_REQUIRED_MEMBER:{rel}")

    json_pairs = []
    for rel in sorted(declared):
        row = declared[rel]
        full = regular_child(root_abs, rel)
        data = _read_bytes_regular(full, rel)
        if len(data) != row["bytes"]:
            fail(f"MEMBER_BYTES_MISMATCH:{rel}")
        digest = sha256_bytes(data)
        if digest != row["sha256"]:
            fail(f"MEMBER_SHA256_MISMATCH:{rel}")
        if extension_of(rel) == ".json":
            json_pairs.append((rel, data))
    if json_pairs:
        verify_manifest_no_duplicate_json(json_pairs)
    manifest_full = regular_child(root_abs, manifest_name)
    manifest_sha = sha256_bytes(
        _read_bytes_regular(manifest_full, manifest_name))
    return {
        "ok": True,
        "manifest_sha256": manifest_sha,
        "file_count": len(declared),
        "total_bytes": total_bytes,
        "canonical_report": canonical,
        "files": sorted(declared),
    }
