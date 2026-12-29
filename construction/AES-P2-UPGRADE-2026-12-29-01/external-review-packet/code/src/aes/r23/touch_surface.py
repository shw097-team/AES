"""WP-PEV3-01: canonical touch-surface manifest, closure and fail-up routing.

This module is intentionally additive.  It never mutates sealed P0 evidence and
all local receipts stay ``TEST_ENV_ONLY``.  The classifier never trusts a
caller-supplied diff/critical flag: it recomputes the change set from git or
from canonicalised on-disk paths, walks the actual import/config graph, and
fails up to S whenever the closure is unknown or unsafe (symlink/reparse,
hardlink, 8.3 alias, dynamic import, cross-repo path, unknown directory).
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from . import CLAIM_CEILING, trust_anchors
from .signing import public_key_fingerprint, sign_object, verify_object_signature

SCHEMA_VERSION = 1
GRADES = ("L", "M", "S")
GRADE_RANK = {"L": 0, "M": 1, "S": 2}
MAX_MICRO_FILES = 2
MAX_MICRO_LINES = 20

# V3-02 2.2 protected surfaces.  Any match is S and can never be downgraded.
SURFACE_RULES: list[dict[str, Any]] = [
    {"surface_id": "policy", "kind": "policy", "grade": "S",
     "prefixes": ["core/policies/", "AMBP/governance/", "AMBP/"], "globs": ["core/*.lock.json", "core/*.json"]},
    {"surface_id": "sealed_evidence", "kind": "evidence", "grade": "S",
     "prefixes": ["evidence/", "release/", "plugin-dist/", "gpt-upgrade-"]},
    {"surface_id": "bootstrap_and_scripts", "kind": "script", "grade": "S",
     "prefixes": ["bootstrap/", "scripts/"]},
    {"surface_id": "gate_and_runtime", "kind": "gate", "grade": "S",
     "prefixes": ["src/aes/", "v1/"]},
    {"surface_id": "qa_and_tests", "kind": "oracle", "grade": "S",
     "prefixes": ["tests/", "v1/tests/"]},
    {"surface_id": "ci_and_agents", "kind": "schedule", "grade": "S",
     "prefixes": [".github/", ".codex/", ".agents/", "trust-store/"]},
    {"surface_id": "dependency_locks", "kind": "secret", "grade": "S",
     "prefixes": ["requirements"], "files": ["pyproject.toml"]},
    {"surface_id": "instruction_docs", "kind": "policy", "grade": "S",
     "basenames": ["AGENTS.md", "SKILL.md", "PRIVATE-ENOUGH-STANDARD-v3.md",
                   "WORK-TICKET-PACK.md", "work-tickets.tsv"]},
]

GOVERNED_DOC_NAMES = {
    "README.md", "AGENTS.md", "HANDOFF.md", "GOAL.md", "PLAN.md", "TASKS.md",
    "TASKLIST.md", "CLOSEOUT.md", "GLOSSARY.md", "PRIOR-README.md",
    "RELEASE-STATUS.md", "QUALIFICATION-STATUS.md", "TRUST.md",
    "PRIVATE-ENOUGH-STANDARD-v1-superseded.md",
}
L_DOC_PREFIXES = ("docs/prose/",)
RESERVED_OBJECT_TYPES = {
    "policy:": "policy", "gate:": "gate", "ledger:": "ledger",
    "account:": "account", "schedule:": "schedule", "key:": "key",
    "secret:": "secret", "publication:": "publication", "oracle:": "oracle",
    "crossrepo:": "crossrepo", "dir:": "dir", "file:": "file",
}
REPARSE_FLAG = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
SHORT_NAME_RE = re.compile(r"^[^.\s]{1,8}~\d+(\.[^.\s]+)?$")


class TouchSurfaceError(ValueError):
    """Fail-closed error with a stable machine code."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}:{message}" if message else code)
        self.code = code


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj).encode("utf-8"))


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _norm(rel: str) -> str:
    p = str(rel).replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p


def _norm_identity(value: Any) -> str:
    return " ".join(str(value or "").strip().casefold().split())


def format_object_id(rel: str) -> str:
    """Canonical object ID (``file:<posix>``) from a relative path."""
    p = _norm(rel)
    if not p:
        raise TouchSurfaceError("EMPTY_PATH")
    for prefix, kind in RESERVED_OBJECT_TYPES.items():
        if p.startswith(prefix):
            return p
    return "file:" + p


def _is_link_like(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        st = path.lstat()
        if getattr(st, "st_file_attributes", 0) & REPARSE_FLAG:
            return True
        if os.path.islink(str(path)):
            return True
        if getattr(st, "st_nlink", 1) > 1 and path.is_file():
            return True
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def canonicalize_rel_path(root: str | Path, rel: str) -> str:
    """Canonicalise a repo-relative target and reject unsafe aliases.

    Raises TouchSurfaceError for absolute paths, ``..`` escape, 8.3 aliases,
    symlinks/junctions/reparse points and hardlinks.  Any of those is S/FULL
    by fail-up, so callers convert the error to grade S rather than M.
    """
    rootp = Path(root).resolve()
    raw = str(rel).replace("\\", "/").strip()
    if not raw or "\x00" in raw:
        raise TouchSurfaceError("EMPTY_OR_NULL_PATH")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise TouchSurfaceError("ABSOLUTE_PATH")
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise TouchSurfaceError("PATH_ESCAPE")
    if any(SHORT_NAME_RE.match(p) for p in parts):
        raise TouchSurfaceError("DOS_8_3_ALIAS")
    cur = rootp
    for part in parts:
        cur = cur / part
        if _is_link_like(cur):
            raise TouchSurfaceError("SYMLINK_REPARSE_OR_HARDLINK")
        try:
            resolved = cur.resolve(strict=False)
        except OSError as exc:  # pragma: no cover - platform specific
            raise TouchSurfaceError("PATH_RESOLVE_FAILED") from exc
        try:
            resolved.relative_to(rootp)
        except ValueError as exc:
            raise TouchSurfaceError("PATH_OUTSIDE_ROOT") from exc
    p = "/".join(parts)
    if any(p.startswith(x) for x in ("AES-CKRS/", "AES-PA-ASES/", "AES-CKRS\\", "AES-PA-ASES\\")):
        return "crossrepo:" + p
    return p


def _glob_match(path: str, pattern: str) -> bool:
    if not pattern:
        return False
    if pattern.endswith("*"):
        return path.startswith(pattern[:-1])
    return path == pattern


def match_surfaces(path: str) -> list[str]:
    """Return matched canonical surface IDs (before closure)."""
    p = _norm(path)
    matched: list[str] = []
    base = p.rsplit("/", 1)[-1]
    for rule in SURFACE_RULES:
        hit = False
        for pref in rule.get("prefixes", []):
            if p.startswith(pref):
                hit = True
                break
        for pat in rule.get("globs", []):
            if _glob_match(p, pat):
                hit = True
                break
        if not hit and base in set(rule.get("basenames", []) or []):
            hit = True
        if not hit and p in set(rule.get("files", []) or []):
            hit = True
        if hit:
            matched.append(str(rule["surface_id"]))
    return sorted(set(matched))


def _surface_grade(surface_id: str) -> str:
    for rule in SURFACE_RULES:
        if rule["surface_id"] == surface_id:
            return rule["grade"]
    return "S"


def _is_text_candidate(path: Path) -> bool:
    if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".zip", ".gz",
                               ".exe", ".dll", ".pyc", ".bin", ".pdf", ".woff",
                               ".woff2", ".ico", ".sqlite", ".db"):
        return False
    try:
        return path.stat().st_size <= 2_000_000
    except OSError:
        return False


def _resolve_module_to_paths(module: str, level: int, current_rel: str,
                             all_paths: set[str]) -> list[str]:
    """Best-effort deterministic Python import resolution to repo paths."""
    if level and level > 0:
        pkg_dir = current_rel.rsplit("/", 1)[0]
        for _ in range(level - 1):
            pkg_dir = pkg_dir.rsplit("/", 1)[0] if "/" in pkg_dir else ""
        base_parts = [x for x in pkg_dir.split("/") if x]
    else:
        base_parts = []
    mod_parts = [x for x in (module or "").split(".") if x]
    candidates = []
    if base_parts:
        stem = "/".join(base_parts + mod_parts)
        candidates += [stem + ".py", stem + "/__init__.py"]
        if mod_parts and mod_parts[0] in ("aes", "pa_ases", "ckrs"):
            candidates += ["/".join(mod_parts) + ".py",
                           "/".join(mod_parts) + "/__init__.py"]
    else:
        stem = "/".join(mod_parts)
        candidates += [stem + ".py", stem + "/__init__.py"]
        # AES layout: module `aes.r23.x` lives at src/aes/r23/x.py;
        # CKRS modules live under scripts/ckrs_runtime/.
        candidates += ["src/" + stem + ".py", "src/" + stem + "/__init__.py",
                       "plugin-dist/ckrs/scripts/" + stem + ".py",
                       "plugin-dist/ckrs/scripts/" + stem + "/__init__.py"]
        # bare module unique suffix fallback
        if mod_parts:
            tail = mod_parts[-1]
            for p in all_paths:
                if p.endswith("/" + tail + ".py") or p == tail + ".py":
                    candidates.append(p)
    out: list[str] = []
    for c in candidates:
        if c in all_paths and c not in out:
            out.append(c)
    return out


def _parse_python_imports(rel: str, source: str, all_paths: set[str]) -> tuple[list[str], list[str]]:
    """Return (resolved imports, dynamic markers)."""
    imports: list[str] = []
    dynamic: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return imports, ["SYNTAX_UNPARSED"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.extend(_resolve_module_to_paths(alias.name, 0, rel, all_paths))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            imports.extend(_resolve_module_to_paths(mod, node.level or 0, rel, all_paths))
            for alias in node.names:
                if alias.name and alias.name != "*":
                    imports.extend(_resolve_module_to_paths(
                        (mod + "." if mod else "") + alias.name,
                        node.level or 0, rel, all_paths))
        elif isinstance(node, ast.Call):
            fn = node.func
            name = ""
            if isinstance(fn, ast.Name):
                name = fn.id
            elif isinstance(fn, ast.Attribute):
                name = fn.attr
            if name in ("__import__", "import_module", "exec", "eval",
                        "spec_from_file_location", "run_path"):
                dynamic.append(f"DYNAMIC_EXEC_OR_IMPORT:{rel}:{getattr(node, 'lineno', 0)}:{name}")
    return sorted(set(imports)), sorted(set(dynamic))


def build_repo_manifest(root: str | Path) -> dict[str, Any]:
    """Deterministic worktree manifest (path -> sha256) excluding .git."""
    rootp = Path(root)
    files: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(rootp):
        dirnames[:] = sorted(d for d in dirnames if d not in (".git", "__pycache__", ".pytest_cache"))
        for name in sorted(filenames):
            p = Path(dirpath) / name
            rel = p.relative_to(rootp).as_posix()
            if name.endswith(".pyc"):
                continue
            try:
                files[rel] = sha256_bytes(p.read_bytes())
            except OSError:
                files[rel] = "UNREADABLE"
    digest = canonical_digest(files)
    return {"files": files, "file_count": len(files), "worktree_digest": digest}


def build_repo_graph(root: str | Path, *, manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build import + reference graph and a canonical graph digest."""
    rootp = Path(root)
    man = manifest or build_repo_manifest(rootp)
    all_paths = set(man["files"])
    forward: dict[str, list[str]] = {}
    reverse: dict[str, list[str]] = {}
    dynamic: list[str] = []
    references: dict[str, list[str]] = {}
    text_cache: dict[str, str] = {}

    def add_edge(src: str, dst: str) -> None:
        if src == dst:
            return
        forward.setdefault(src, [])
        if dst not in forward[src]:
            forward[src].append(dst)
        reverse.setdefault(dst, [])
        if src not in reverse[dst]:
            reverse[dst].append(src)

    for rel in sorted(all_paths):
        if rel.endswith(".py"):
            p = rootp / rel
            try:
                src = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            imps, dyn = _parse_python_imports(rel, src, all_paths)
            dynamic.extend(dyn)
            for dst in imps:
                add_edge(rel, dst)

    # Reference scan: config/plugin/manifest/instruction text files naming a
    # repo path pull their targets into reverse closure.
    ref_bearing = [r for r in sorted(all_paths)
                   if (r.endswith((".json", ".toml", ".yaml", ".yml", ".cfg", ".ini", ".md", ".tsv"))
                       or r.rsplit("/", 1)[-1] in ("plugin.json", "pyproject.toml"))
                   and _is_text_candidate(rootp / r)]
    for rel in ref_bearing:
        try:
            txt = (rootp / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        text_cache[rel] = txt
    # Only scan text for references to files that are actually named in docs;
    # O(n*m) is avoided by tokenising quoted/path-like tokens once.
    token_re = re.compile(r"[A-Za-z0-9_./\-]+(?:\.(?:py|md|json|tsv|toml|yml|yaml|zip|ps1|cmd))")
    for rel, txt in text_cache.items():
        seen_tokens: set[str] = set()
        for m in token_re.finditer(txt):
            tok = m.group(0).replace("\\", "/").lstrip("./")
            if tok in seen_tokens:
                continue
            seen_tokens.add(tok)
            if tok in all_paths and tok != rel:
                add_edge(rel, tok)
                references.setdefault(tok, [])
                if rel not in references[tok]:
                    references[tok].append(rel)
    graph = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_REPO_GRAPH",
        "file_count": len(all_paths),
        "edges": {k: sorted(v) for k, v in sorted(forward.items())},
        "dynamic_markers": sorted(set(dynamic)),
    }
    graph["graph_digest"] = canonical_digest(graph)
    return {"graph": graph, "forward": forward, "reverse": reverse,
            "dynamic_markers": sorted(set(dynamic)), "references": references,
            "manifest": man}


def _base_grade(rel: str, *, graph_data: dict[str, Any] | None = None,
                root: str | Path | None = None) -> tuple[str, list[str]]:
    p = _norm(rel)
    if p.startswith("crossrepo:"):
        return "S", ["CROSS_REPO_PATH"]
    surfaces = match_surfaces(p)
    if surfaces:
        return "S", ["SURFACE:" + ",".join(surfaces)]
    base = p.rsplit("/", 1)[-1]
    # resolve bare 8.3 names in any component
    if any(SHORT_NAME_RE.match(part) for part in p.split("/")):
        return "S", ["DOS_8_3_ALIAS"]
    if base in GOVERNED_DOC_NAMES:
        return "M", ["GOVERNED_DOC"]
    if p.endswith((".md", ".txt")) and p.startswith(L_DOC_PREFIXES):
        # L only if deterministic semantic-empty proof: unreferenced and not
        # loaded by any code/manifest/instruction file.
        if graph_data is not None:
            refs = graph_data.get("references", {}).get(p) or []
            if refs:
                return "M", ["L_DOC_REFERENCED"]
            for dep in (graph_data.get("reverse", {}).get(p) or []):
                if _base_grade(dep, graph_data=None)[0] == "S":
                    return "S", ["L_DOC_REACHED_BY_S_CLOSURE"]
        return "L", ["SEMANTIC_IMPACT_EMPTY"]
    if p.startswith(("docs/", "examples/")) and p.endswith((".md", ".txt")):
        return "M", ["DOC_NON_LOADED_BUT_GOVERNED"]
    if p.endswith(".md") or p.endswith(".txt"):
        return "M", ["DOC_UNPROVEN_L"]
    # Anything else that does not match a known S surface is still unknown,
    # and unknown fails up to S per V3-02 2.1/2.3.
    return "S", ["UNKNOWN_SURFACE_FAIL_UP"]


def grade_path(rel: str, *, graph_data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Grade one path with its reverse-dependency closure (fail-up)."""
    p = _norm(rel)
    if p.startswith("crossrepo:"):
        grade, reasons = "S", ["CROSS_REPO_PATH"]
        closure = [p]
        surfaces = ["crossrepo"]
    elif p == "":
        grade, reasons = "S", ["EMPTY_PATH_FAIL_UP"]
        closure = []
        surfaces = []
    else:
        closure = [p]
        surfaces = match_surfaces(p)
        grade, reasons = _base_grade(p, graph_data=graph_data)
        if graph_data is not None:
            reverse = graph_data.get("reverse", {})
            stack = list(reverse.get(p, []))
            seen: set[str] = {p}
            while stack:
                dep = stack.pop()
                if dep in seen:
                    continue
                seen.add(dep)
                closure.append(dep)
                stack.extend(reverse.get(dep, []))
                dgrade, dreasons = _base_grade(dep, graph_data=graph_data)
                if GRADE_RANK[dgrade] > GRADE_RANK[grade]:
                    grade = dgrade
                    reasons.extend(dreasons)
                for s in match_surfaces(dep):
                    if s not in surfaces:
                        surfaces.append(s)
            if graph_data.get("dynamic_markers"):
                if p.endswith(".py") or any(c.endswith(".py") for c in closure):
                    grade = "S"
                    reasons.append("DYNAMIC_IMPORT_OR_EXEC_UNKNOWN_CLOSURE")
        closure = sorted(set(closure))
    return {
        "object_id": format_object_id(p),
        "path": p,
        "grade": grade,
        "reason_codes": sorted(set(reasons)),
        "matched_surfaces": sorted(set(surfaces)),
        "closure_paths": closure,
        "closure_size": len(closure),
    }


def _git(root: str | Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", f"safe.directory={Path(root).resolve()}", "-C", str(root), *args],
                          capture_output=True)
    if proc.returncode != 0:
        raise TouchSurfaceError("GIT_FAILED", proc.stderr.decode("utf-8", "replace")[:300])
    return proc.stdout.decode("utf-8", "replace")


def _parse_git_diff(root: Path, base: str, head: str) -> list[dict[str, Any]]:
    if head == "WORKTREE":
        raw = _git(root, "diff", "--name-status", "-M", base, "--")
    else:
        raw = _git(root, "diff", "--name-status", "-M", base, head)
    out: list[dict[str, Any]] = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0].strip()
        if status.startswith("R") and len(parts) >= 3:
            out.append({"status": "R", "old_path": _norm(parts[1]), "path": _norm(parts[2])})
        elif status.startswith("C") and len(parts) >= 3:
            out.append({"status": "C", "old_path": _norm(parts[1]), "path": _norm(parts[2])})
        elif len(parts) >= 2:
            out.append({"status": status[0], "path": _norm(parts[1])})
    return out


def _numstat(root: Path, base: str, head: str) -> dict[str, tuple[int, int]]:
    raw = (_git(root, "diff", "--numstat", base, "--") if head == "WORKTREE"
           else _git(root, "diff", "--numstat", base, head))
    out: dict[str, tuple[int, int]] = {}
    for line in raw.splitlines():
        cols = line.split("\t")
        if len(cols) >= 3:
            try:
                add = int(cols[0]) if cols[0] != "-" else 0
                dele = int(cols[1]) if cols[1] != "-" else 0
            except ValueError:
                add = dele = 0
            out[_norm(cols[-1])] = (add, dele)
    return out


def _git_mode_symlink(root: Path, ref: str, rel: str) -> bool:
    try:
        ls = _git(root, "ls-tree", ref, "--", rel).strip()
    except TouchSurfaceError:
        return False
    return ls.startswith("120000 ")


def _untracked_paths(root: Path) -> list[dict[str, Any]]:
    try:
        raw = _git(root, "status", "--porcelain=v1", "--untracked-files=all",
                   "--ignored", "-z")
    except TouchSurfaceError:
        return []
    out: list[dict[str, Any]] = []
    for entry in raw.split("\0"):
        if len(entry) < 3:
            continue
        xy, path = entry[:2], _norm(entry[3:])
        if xy == "??":
            out.append({"status": "?", "path": path})
        elif xy == "!!":
            out.append({"status": "I", "path": path})
    return out


def generate_manifest(root: str | Path, *, base_ref: str = "HEAD~1",
                      head_ref: str = "HEAD", now: str | None = None) -> dict[str, Any]:
    """Generate a recomputable touch-surface manifest for base..head."""
    rootp = Path(root).resolve()
    manifest = build_repo_manifest(rootp)
    graph_data = build_repo_graph(rootp, manifest=manifest)
    graph = graph_data["graph"]
    changes: list[dict[str, Any]] = []
    has_base = isinstance(base_ref, str) and bool(base_ref.strip())
    # Always compare base against the actual worktree: uncommitted tracked
    # edits, ignored files and untracked files must not hide S changes.
    effective_head = "WORKTREE"
    if has_base:
        changes = _parse_git_diff(rootp, base_ref, effective_head)
        seen_paths = {c["path"] for c in changes}
        for u in _untracked_paths(rootp):
            if u["path"] not in seen_paths:
                changes.append(u)
        numstat = _numstat(rootp, base_ref, effective_head)
        try:
            base_tree = _git(rootp, "rev-parse", f"{base_ref}^{{tree}}").strip()
        except TouchSurfaceError:
            base_tree = None
        try:
            head_tree = _git(rootp, "rev-parse", f"{head_ref}^{{tree}}").strip()
        except TouchSurfaceError:
            head_tree = None
    else:
        numstat = {}
        base_tree = None
        head_tree = _git(rootp, "rev-parse", f"{head_ref}^{{tree}}").strip()
    if not changes:
        # A clean tree with real base/head refs is still a generated manifest
        # (self-grade S); a missing base_ref is untrusted and fails up to S
        # for classification, never L/LIGHT.
        entries: list[dict[str, Any]] = []
        max_grade = "L" if has_base else "S"
    else:
        entries = []
        for ch in changes:
            rel = ch["path"]
            unsafe_reasons: list[str] = []
            try:
                canon = canonicalize_rel_path(rootp, rel)
            except TouchSurfaceError as exc:
                canon = rel
                unsafe_reasons.append(exc.code)
            if _git_mode_symlink(rootp, base_ref, rel) or (head_ref != "WORKTREE" and _git_mode_symlink(rootp, head_ref, rel)):
                unsafe_reasons.append("GIT_SYMLINK_MODE")
            g = grade_path(canon, graph_data=graph_data)
            old_path = ch.get("old_path")
            if old_path and old_path != rel:
                try:
                    old_canon = canonicalize_rel_path(rootp, old_path)
                except TouchSurfaceError as exc:
                    old_canon = old_path
                    unsafe_reasons.append(exc.code)
                g_old = grade_path(old_canon, graph_data=graph_data)
                if GRADE_RANK[g_old["grade"]] > GRADE_RANK[g["grade"]]:
                    g["grade"] = g_old["grade"]
                g["reason_codes"] = sorted(set(g["reason_codes"] + g_old["reason_codes"]))
                g["matched_surfaces"] = sorted(set(g["matched_surfaces"] + g_old["matched_surfaces"]))
                g["closure_paths"] = sorted(set(g["closure_paths"] + g_old["closure_paths"]))
                g["closure_size"] = len(g["closure_paths"])
            if unsafe_reasons:
                g["grade"] = "S"
                g["reason_codes"] = sorted(set(g["reason_codes"] + unsafe_reasons))
            add, dele = numstat.get(rel, (0, 0))
            entry = dict(g)
            entry.update({
                "status": ch.get("status"),
                "old_path": ch.get("old_path"),
                "added_lines": add,
                "deleted_lines": dele,
                "base_sha256": _file_sha(rootp, ch.get("old_path") or rel) if ch.get("status") not in ("A",) else None,
                "head_sha256": _file_sha(rootp, rel) if ch.get("status") not in ("D",) else None,
            })
            entries.append(entry)
        max_grade = max((e["grade"] for e in entries), key=lambda g: GRADE_RANK[g]) if entries else "L"
    surfaces = []
    for rule in SURFACE_RULES:
        surfaces.append({
            "surface_id": rule["surface_id"], "kind": rule["kind"],
            "grade": rule["grade"],
            "prefixes": list(rule.get("prefixes", [])),
            "globs": list(rule.get("globs", [])),
            "basenames": list(rule.get("basenames", [])),
            "files": list(rule.get("files", [])),
        })
    doc: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_TOUCH_SURFACE_MANIFEST",
        "revision": "2026.12.28-r23-pev3-p1",
        "generated_at": now or utcnow(),
        "claim_ceiling": CLAIM_CEILING,
        "generator_digest": _file_sha(rootp, "src/aes/r23/touch_surface.py"),
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_tree_digest": base_tree,
        "head_tree_digest": head_tree,
        "worktree_file_count": manifest["file_count"],
        "worktree_digest": manifest["worktree_digest"],
        "graph_digest": graph["graph_digest"],
        "dynamic_markers": graph["dynamic_markers"],
        "surfaces": surfaces,
        "entries": entries,
        "max_grade": max_grade,
        "table_self_grade": "S",
        "unmatched_policy": "FAIL_UP_TO_S",
        "caller_facts_trusted": False,
    }
    doc["table_digest"] = canonical_digest(doc)
    return doc


def _file_sha(root: Path, rel: str) -> str | None:
    try:
        return sha256_bytes((root / rel).read_bytes())
    except (OSError, ValueError):
        return None


def verify_manifest(manifest: dict[str, Any], *, root: str | Path | None = None,
                    check_worktree: bool = False) -> dict[str, Any]:
    """Recompute the table digest AND the full classification from the repo.

    F-08: a manifest that records the correct worktree digest but relabels S
    changes as L (with a self-consistent recomputed table_digest) must be
    rejected.  Verification therefore requires the repository root and
    recomputes diff/entries/grades/tree bindings from git + the worktree.
    """
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return {"ok": False, "errors": ["MANIFEST_NOT_OBJECT"]}
    if manifest.get("kind") != "AES_TOUCH_SURFACE_MANIFEST":
        errors.append("MANIFEST_KIND_INVALID")
    body = {k: v for k, v in manifest.items() if k != "table_digest"}
    if manifest.get("table_digest") != canonical_digest(body):
        errors.append("MANIFEST_TABLE_DIGEST_MISMATCH_OR_HAND_EDIT")
    if manifest.get("table_self_grade") != "S":
        errors.append("TABLE_SELF_GRADE_NOT_S")
    if manifest.get("caller_facts_trusted") is not False:
        errors.append("CALLER_FACTS_MUST_NOT_BE_TRUSTED")
    if root is None:
        errors.append("MANIFEST_RECOMPUTE_ROOT_REQUIRED")
        return {"ok": False, "errors": sorted(set(errors))}
    rootp = Path(root).resolve()
    if _file_sha(rootp, "src/aes/r23/touch_surface.py") != manifest.get("generator_digest"):
        errors.append("GENERATOR_DIGEST_MISMATCH")
    # R7-05: the baseline is taken from the external trust-anchors store, never
    # from the manifest's own base_ref.  A manifest whose base_ref resolves to
    # anything other than the anchored baseline is rejected.
    try:
        anchor = trust_anchors.load_pinned_json("touch-surface-baseline.json")
        baseline_commit = str(anchor.get("baseline_commit") or "")
        if not baseline_commit:
            raise ValueError("BASELINE_EMPTY")
    except Exception as exc:  # noqa: BLE001
        errors.append("TOUCH_SURFACE_BASELINE_ANCHOR_INVALID:" + type(exc).__name__)
        baseline_commit = ""
    manifest_base = manifest.get("base_ref")
    if baseline_commit:
        try:
            resolved_base = _git(rootp, "rev-parse", f"{manifest_base}^{{commit}}").strip()
        except Exception:  # noqa: BLE001
            resolved_base = ""
        if not resolved_base or resolved_base != baseline_commit:
            errors.append("MANIFEST_BASE_REF_NOT_TRUSTED_BASELINE")
            baseline_commit = ""
    if check_worktree:
        man = build_repo_manifest(rootp)
        if man["worktree_digest"] != manifest.get("worktree_digest"):
            errors.append("WORKTREE_DIGEST_MISMATCH")
    recomputed = None
    if baseline_commit:
        try:
            recomputed = generate_manifest(
                rootp, base_ref=baseline_commit,
                head_ref=manifest.get("head_ref") or "HEAD",
                now=manifest.get("generated_at") or "2026-12-28T00:00:00Z")
        except Exception as exc:  # noqa: BLE001 - fail closed on any recompute error
            errors.append("MANIFEST_RECOMPUTE_FAILED:" + type(exc).__name__)
            return {"ok": False, "errors": sorted(set(errors))}
    if recomputed is None:
        return {"ok": False, "errors": sorted(set(errors))}
    for key in ("head_ref", "base_tree_digest", "head_tree_digest",
                "worktree_digest", "worktree_file_count", "graph_digest",
                "dynamic_markers", "entries", "max_grade"):
        if manifest.get(key) != recomputed.get(key):
            errors.append("MANIFEST_RECOMPUTE_MISMATCH:" + key)
    return {"ok": not errors, "errors": sorted(set(errors))}


_DUMMY = object()


def classify_changes(root: str | Path, *, base_ref: str | None = None,
                     head_ref: str = "HEAD", changed_paths: Iterable[str] | None = None,
                     caller_facts: dict[str, Any] | None = None) -> dict[str, Any]:
    """Fail-up classification with recomputed diff.

    ``caller_facts`` is accepted only to record that it was ignored.  If a
    base ref is supplied the changed set is recomputed from git and any
    caller-provided path list is discarded.
    """
    rootp = Path(root).resolve()
    manifest = build_repo_manifest(rootp)
    graph_data = build_repo_graph(rootp, manifest=manifest)
    ignored = sorted((caller_facts or {}).keys())
    entries: list[dict[str, Any]] = []
    has_base = isinstance(base_ref, str) and bool(base_ref.strip())
    effective_head = "WORKTREE"
    if has_base:
        real_changes = _parse_git_diff(rootp, base_ref, effective_head)
        seen_paths = {c["path"] for c in real_changes}
        for u in _untracked_paths(rootp):
            if u["path"] not in seen_paths:
                real_changes.append(u)
        numstat = _numstat(rootp, base_ref, effective_head)
        for ch in real_changes:
            rel = ch["path"]
            reasons: list[str] = []
            try:
                canon = canonicalize_rel_path(rootp, rel)
            except TouchSurfaceError as exc:
                canon = rel
                reasons.append(exc.code)
            if _git_mode_symlink(rootp, base_ref, rel):
                reasons.append("GIT_SYMLINK_MODE")
            g = grade_path(canon, graph_data=graph_data)
            old_path = ch.get("old_path")
            if old_path and old_path != rel:
                try:
                    old_canon = canonicalize_rel_path(rootp, old_path)
                except TouchSurfaceError as exc:
                    old_canon = old_path
                    reasons.append(exc.code)
                g_old = grade_path(old_canon, graph_data=graph_data)
                if GRADE_RANK[g_old["grade"]] > GRADE_RANK[g["grade"]]:
                    g["grade"] = g_old["grade"]
                g["reason_codes"] = sorted(set(g["reason_codes"] + g_old["reason_codes"]))
                g["matched_surfaces"] = sorted(set(g["matched_surfaces"] + g_old["matched_surfaces"]))
                g["closure_paths"] = sorted(set(g["closure_paths"] + g_old["closure_paths"]))
                g["closure_size"] = len(g["closure_paths"])
            if reasons:
                g["grade"] = "S"
                g["reason_codes"] = sorted(set(g["reason_codes"] + reasons))
            add, dele = numstat.get(rel, (0, 0))
            g.update({"status": ch.get("status"), "added_lines": add, "deleted_lines": dele})
            entries.append(g)
    else:
        for rel0 in sorted(set(changed_paths or [])):
            rel = _norm(rel0)
            # Caller-provided changed_paths without a git base ref is not a
            # trustworthy diff: fail up to S/FULL rather than granting a lower
            # grade on self-reported scope.
            reasons = ["CALLER_SUPPLIED_CHANGED_PATHS_UNTRUSTED_NO_BASE_REF"]
            try:
                canon = canonicalize_rel_path(rootp, rel)
            except TouchSurfaceError as exc:
                canon = rel
                reasons.append(exc.code)
            g = grade_path(canon, graph_data=graph_data)
            g["grade"] = "S"
            g["reason_codes"] = sorted(set(g["reason_codes"] + reasons))
            g.update({"status": "M", "added_lines": None, "deleted_lines": None})
            entries.append(g)
    if not has_base:
        max_grade = "S"
    else:
        max_grade = max((e["grade"] for e in entries), key=lambda g: GRADE_RANK[g]) if entries else "L"
    if not has_base and not entries:
        entries.append({
            "object_id": "file:<unknown-diff>", "path": "<unknown-diff>",
            "grade": "S", "matched_surfaces": [],
            "reason_codes": ["NO_BASE_REF_EMPTY_DIFF_UNTRUSTED_FAIL_UP"],
            "closure_paths": [], "closure_size": 0, "status": "M",
            "added_lines": None, "deleted_lines": None,
        })
    tier = "FULL" if max_grade == "S" else ("AFFECTED" if max_grade == "M" else "LIGHT")
    base_tree_digest = None
    head_tree_digest = None
    if has_base:
        try:
            base_tree_digest = _git(rootp, "rev-parse", f"{base_ref}^{{tree}}").strip()
        except TouchSurfaceError:
            base_tree_digest = None
    try:
        head_tree_digest = _git(rootp, "rev-parse", "HEAD^{tree}").strip()
    except TouchSurfaceError:
        head_tree_digest = None
    doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_TOUCH_SURFACE_CLASSIFICATION",
        "graded_at": utcnow(),
        "claim_ceiling": CLAIM_CEILING,
        "graph_digest": graph_data["graph"]["graph_digest"],
        "worktree_digest": manifest["worktree_digest"],
        "base_tree_digest": base_tree_digest,
        "head_tree_digest": head_tree_digest,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "entries": sorted(entries, key=lambda e: e["path"]),
        "max_grade": max_grade,
        "routing_tier": tier,
        "ignored_caller_facts": ignored,
        "caller_facts_trusted": False,
    }
    doc["classification_digest"] = canonical_digest(doc)
    return doc


def microticket_grade(root: str | Path, entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Micro-ticket exemption is L only; missing any condition fails up."""
    errors: list[str] = []
    if len(entries) > MAX_MICRO_FILES:
        errors.append("MICROTICKET_FILE_LIMIT_EXCEEDED")
    total_lines = sum(int(e.get("added_lines") or 0) + int(e.get("deleted_lines") or 0)
                      for e in entries)
    if total_lines > MAX_MICRO_LINES:
        errors.append("MICROTICKET_LINE_LIMIT_EXCEEDED")
    grades = [str(e.get("grade")) for e in entries]
    if not grades or any(g != "L" for g in grades):
        errors.append("NON_L_SURFACE_IN_MICROTICKET")
    return {
        "ok": not errors,
        "grade": "L" if not errors else ("S" if "S" in grades else "M"),
        "errors": errors,
        "total_changed_lines": total_lines,
    }


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _protected_surface_hit(decision: dict[str, Any]) -> bool:
    for e in decision.get("entries", []) or []:
        if e.get("grade") == "S":
            for r in e.get("reason_codes", []) or []:
                if r.startswith("SURFACE:") or r in ("CROSS_REPO_PATH", "SYMLINK_REPARSE_OR_HARDLINK",
                                                     "GIT_SYMLINK_MODE", "DYNAMIC_IMPORT_OR_EXEC_UNKNOWN_CLOSURE"):
                    return True
    return False


def load_countersign_trust_store() -> dict[str, dict[str, Any]]:
    """Load pinned countersign signer keys from the external anchor store."""
    doc = trust_anchors.load_pinned_json("countersign-trust-store.json")
    if not isinstance(doc, dict) or doc.get("kind") != "AES_PEV3_COUNTERSIGN_TRUST_STORE":
        raise ValueError("COUNTERSIGN_TRUST_STORE_KIND_INVALID")
    out: dict[str, dict[str, Any]] = {}
    for row in doc.get("keys") or []:
        if not isinstance(row, dict):
            continue
        kid = str(row.get("key_id") or "")
        pem = row.get("public_key_pem")
        principal = str(row.get("principal") or "")
        if kid in out:
            raise ValueError("COUNTERSIGN_TRUST_STORE_DUPLICATE_KEY_ID:" + kid)
        if kid and isinstance(pem, str) and "BEGIN PUBLIC KEY" in pem and principal:
            out[kid] = {"principal": principal, "public_key_pem": pem,
                        "fingerprint": public_key_fingerprint(pem)}
    return out


def _normalize_semantic_text(text: str) -> str:
    """Normalize whitespace and HTML comments for a deterministic empty check.

    Only non-code documentation is eligible.  This does not "prove" arbitrary
    prose semantics; it deterministically proves that the diff contains only
    whitespace/comment/line-ending noise, which is the narrow case an L
    downgrade is allowed to rely on.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"<!--.*?-->", "", normalized, flags=re.S)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
    return "\n".join(line for line in lines if line)


def build_semantic_empty_evidence(
    decision: dict[str, Any],
    *,
    root: str | Path,
    base_commit: str,
    base_tree_digest: str,
    head_tree_digest: str,
) -> dict[str, Any]:
    """Recompute deterministic semantic-empty evidence from real git content.

    R11-M1: never trust a caller-supplied ``semantic_impact=EMPTY`` flag or a
    free-form evidence digest.  Every changed path is re-read from the pinned
    baseline commit and the current worktree; the normalized-content hashes
    must match and the resulting evidence digest is bound into the countersign
    payload.
    """
    rootp = Path(root)
    entries: list[dict[str, Any]] = []
    all_empty = True
    for e in decision.get("entries") or []:
        if not isinstance(e, dict):
            all_empty = False
            continue
        rel = str(e.get("path") or "")
        eligible = rel.endswith((".md", ".txt")) and not rel.startswith((
            "src/", "scripts/", "core/", "AMBP/", "tests/", "v1/", "bootstrap/",
            "plugin-dist/", "release/", "evidence/",
        ))
        base_text = ""
        head_text = ""
        if eligible:
            try:
                base_text = _git(rootp, "show", f"{base_commit}:{rel}")
            except TouchSurfaceError:
                base_text = ""
            target = rootp / rel
            if target.is_file():
                head_text = target.read_text(encoding="utf-8", errors="replace")
        base_norm = sha256_bytes(_normalize_semantic_text(base_text).encode("utf-8"))
        head_norm = sha256_bytes(_normalize_semantic_text(head_text).encode("utf-8"))
        entry_empty = bool(eligible and base_norm == head_norm)
        all_empty = all_empty and entry_empty
        entries.append({
            "path": rel,
            "eligible_document_path": bool(eligible),
            "base_normalized_sha256": base_norm,
            "head_normalized_sha256": head_norm,
            "semantic_impact": "EMPTY" if entry_empty else "NON_EMPTY",
        })
    body = {
        "schema_version": 1,
        "kind": "AES_SEMANTIC_EMPTY_EVIDENCE",
        "semantic_impact": "EMPTY" if (entries and all_empty) else "NON_EMPTY",
        "base_tree_digest": base_tree_digest,
        "head_tree_digest": head_tree_digest,
        "entries": entries,
        "claim_ceiling": CLAIM_CEILING,
    }
    body["evidence_digest"] = canonical_digest(body)
    return body


def validate_downgrade(decision: dict[str, Any], *, target_grade: str,
                       base_tree_digest: str, head_tree_digest: str,
                       graph_digest: str, reason: str,
                       countersigns: list[dict[str, Any]],
                       root: str | Path | None = None,
                       proposer_principal: str = "main",
                       main_principals: Iterable[str] = ("main", "aes-main", "aes_main"),
                       now: str | None = None,
                       semantic_empty_evidence: dict[str, Any] | None = None,
                       ) -> dict[str, Any]:
    """Validate a classification downgrade per V3-02 2.4 (no auto-downgrade).

    R7: countersign public keys are loaded ONLY from the external pinned
    trust-anchors countersign store; the payload is bound to the decision's
    actual base/head tree digests and classification digest.
    """
    errors: list[str] = []
    try:
        trust_keys = load_countersign_trust_store()
    except Exception:
        trust_keys = {}
    if not trust_keys:
        errors.append("COUNTERSIGN_TRUST_ROOT_REQUIRED_FAIL_CLOSED")
    if target_grade not in ("L", "M"):
        errors.append("TARGET_GRADE_INVALID")
        target_grade = "S"
    current = str(decision.get("max_grade") or "S")
    eff_base = base_tree_digest
    eff_head = head_tree_digest
    eff_graph = graph_digest
    recomputed_semantic_empty: dict[str, Any] | None = None
    if root is None:
        errors.append("DOWNGRADE_ROOT_REQUIRED")
    else:
        rootp = Path(root).resolve()
        try:
            base_anchor = trust_anchors.load_pinned_json("touch-surface-baseline.json")
            baseline_commit = str(base_anchor.get("baseline_commit") or "")
            anchored_base_tree = str(base_anchor.get("baseline_tree_digest") or "")
            if not baseline_commit or not anchored_base_tree:
                raise ValueError("BASELINE_ANCHOR_FIELDS_MISSING")
        except Exception:
            errors.append("COUNTERSIGN_BASELINE_ANCHOR_INVALID")
            baseline_commit = anchored_base_tree = ""
        fresh = None
        if baseline_commit:
            try:
                fresh = classify_changes(rootp, base_ref=baseline_commit)
            except Exception:
                errors.append("DOWNGRADE_REPO_RECOMPUTE_FAILED")
        if fresh is not None:
            eff_base = fresh.get("base_tree_digest")
            eff_head = fresh.get("head_tree_digest")
            eff_graph = fresh.get("graph_digest")
            for k in ("entries", "max_grade", "worktree_digest", "graph_digest",
                      "base_tree_digest", "head_tree_digest", "routing_tier"):
                if decision.get(k) != fresh.get(k):
                    errors.append("DOWNGRADE_DECISION_NOT_REPO_RECOMPUTED:" + k)
            derived = max((str(e.get("grade") or "S")
                           for e in (decision.get("entries") or [])),
                          key=lambda g: GRADE_RANK.get(g, 2), default="L")
            if decision.get("max_grade") != derived:
                errors.append("DOWNGRADE_MAX_GRADE_NOT_DERIVED")
            if decision.get("classification_digest") != canonical_digest(
                    {k: v for k, v in decision.items() if k != "classification_digest"}):
                errors.append("DOWNGRADE_CLASSIFICATION_DIGEST_MISMATCH")
            if eff_base != anchored_base_tree:
                errors.append("COUNTERSIGN_BASE_TREE_NOT_TRUSTED_BASELINE")
            if base_tree_digest != eff_base:
                errors.append("COUNTERSIGN_BASE_TREE_ARG_MISMATCH")
            if head_tree_digest != eff_head:
                errors.append("COUNTERSIGN_HEAD_TREE_ARG_MISMATCH")
            if graph_digest != eff_graph:
                errors.append("COUNTERSIGN_GRAPH_ARG_MISMATCH")
            if target_grade == "L":
                recomputed_semantic_empty = build_semantic_empty_evidence(
                    decision, root=rootp, base_commit=baseline_commit,
                    base_tree_digest=eff_base, head_tree_digest=eff_head)
    if target_grade not in GRADE_RANK:
        errors.append("TARGET_GRADE_UNKNOWN")
    elif GRADE_RANK[target_grade] >= GRADE_RANK.get(current, 2):
        errors.append("DOWNGRADE_NOT_LOWER")
    if current == "S" and _protected_surface_hit(decision):
        errors.append("PROTECTED_S_SURFACE_CANNOT_DOWNGRADE")
    if decision.get("graph_digest") != graph_digest or decision.get("worktree_digest") is None:
        errors.append("GRAPH_OR_TREE_BINDING_MISMATCH")
    if (decision.get("base_tree_digest") != base_tree_digest
            or decision.get("head_tree_digest") != head_tree_digest):
        errors.append("COUNTERSIGN_TREE_DIGEST_MISMATCH")
    if not reason or not isinstance(reason, str):
        errors.append("REASON_REQUIRED")
    expiry = (countersigns[0].get("expires_at") if countersigns else None)
    exp_dt = _parse_ts(expiry)
    now_dt = _parse_ts(now or utcnow())
    if exp_dt is None or now_dt is None or exp_dt <= now_dt:
        errors.append("DOWNGRADE_EXPIRED_OR_NO_EXPIRY")
    if current == "S" and target_grade in ("M", "L") and len(countersigns) < 2:
        errors.append("S_DOWNGRADE_REQUIRES_TWO_INDEPENDENT_COUNTERSIGNS")
    if current == "M" and target_grade == "L" and len(countersigns) < 1:
        errors.append("M_TO_L_REQUIRES_INDEPENDENT_COUNTERSIGN")
    semantic_empty_digest: str | None = None
    if target_grade == "L":
        ev = semantic_empty_evidence or {}
        recomputed = recomputed_semantic_empty or {}
        if (recomputed.get("semantic_impact") != "EMPTY"
                or not recomputed.get("evidence_digest")):
            errors.append("L_SEMANTIC_EMPTY_RECOMPUTE_NOT_EMPTY")
        if ev.get("semantic_impact") != "EMPTY" or not ev.get("evidence_digest"):
            errors.append("L_REQUIRES_DETERMINISTIC_SEMANTIC_EMPTY_EVIDENCE")
        elif recomputed:
            for field in ("semantic_impact", "base_tree_digest", "head_tree_digest",
                          "entries", "evidence_digest"):
                if ev.get(field) != recomputed.get(field):
                    errors.append("L_SEMANTIC_EMPTY_EVIDENCE_NOT_RECOMPUTED:" + field)
            semantic_empty_digest = recomputed.get("evidence_digest")
    payload = countersign_payload(
        decision, target_grade=target_grade, base_tree_digest=eff_base,
        head_tree_digest=eff_head, graph_digest=eff_graph, reason=reason,
        expires_at=expiry, semantic_empty_evidence_digest=semantic_empty_digest)
    seen_principals: set[str] = set()
    seen_keys: set[str] = set()
    seen_key_fingerprints: set[str] = set()
    proposer_norm = _norm_identity(proposer_principal)
    mains = {_norm_identity(x) for x in main_principals}
    for cs in countersigns or []:
        principal = str(cs.get("principal") or "")
        key_id = str(cs.get("key_id") or "")
        nonce = str(cs.get("nonce") or "")
        if not principal or not key_id or not nonce:
            errors.append("COUNTERSIGN_FIELD_MISSING")
            continue
        principal_norm = _norm_identity(principal)
        if principal_norm == proposer_norm or principal_norm in mains:
            errors.append("PROPOSER_OR_MAIN_CANNOT_COUNTERSIGN")
        if principal_norm in seen_principals:
            errors.append("COUNTERSIGN_PRINCIPAL_DUPLICATE")
        if _norm_identity(key_id) in seen_keys:
            errors.append("COUNTERSIGN_KEY_DUPLICATE")
        seen_principals.add(principal_norm)
        seen_keys.add(_norm_identity(key_id))
        if cs.get("payload") != payload or cs.get("kind") != "AES_PEV3_COUNTERSIGN":
            errors.append("COUNTERSIGN_PAYLOAD_BINDING_MISMATCH")
        row = trust_keys.get(key_id)
        if row is None:
            errors.append("COUNTERSIGN_PINNED_KEY_MISSING")
        else:
            if _norm_identity(principal) != _norm_identity(row["principal"]):
                errors.append("COUNTERSIGN_PRINCIPAL_KEY_MISMATCH")
            if not verify_object_signature(cs, public_key_pem=row["public_key_pem"]):
                errors.append("COUNTERSIGN_SIGNATURE_INVALID")
            fp = row["fingerprint"]
            if fp in seen_key_fingerprints:
                errors.append("COUNTERSIGN_KEY_FINGERPRINT_DUPLICATE")
            seen_key_fingerprints.add(fp)
        if cs.get("expires_at") != expiry:
            errors.append("COUNTERSIGN_EXPIRY_MISMATCH")
    if errors:
        return {"ok": False, "effective_grade": current, "target_grade": target_grade,
                "errors": sorted(set(errors)), "claim_ceiling": CLAIM_CEILING}
    return {"ok": True, "effective_grade": target_grade, "target_grade": target_grade,
            "errors": [], "claim_ceiling": CLAIM_CEILING,
            "binding": {"base_tree_digest": base_tree_digest,
                        "head_tree_digest": head_tree_digest,
                        "graph_digest": graph_digest},
            "expires_at": expiry}


def countersign_payload(decision: dict[str, Any], *, target_grade: str,
                        base_tree_digest: str, head_tree_digest: str,
                        graph_digest: str, reason: str, expires_at: str,
                        semantic_empty_evidence_digest: str | None = None) -> dict[str, Any]:
    return {
        "decision_digest": decision.get("classification_digest"),
        "target_grade": target_grade,
        "base_tree_digest": base_tree_digest,
        "head_tree_digest": head_tree_digest,
        "graph_digest": graph_digest,
        "reason": reason,
        "expires_at": expires_at,
        "semantic_empty_evidence_digest": semantic_empty_evidence_digest,
    }


def sign_countersign(payload: dict[str, Any], *, principal: str, key_id: str,
                     nonce: str, expires_at: str,
                     private_key_pem: str) -> dict[str, Any]:
    """Sign a countersign with a pinned Ed25519 private key (test/Owner tool)."""
    body = {
        "schema_version": 1,
        "kind": "AES_PEV3_COUNTERSIGN",
        "payload": payload,
        "principal": principal, "key_id": key_id, "nonce": nonce,
        "expires_at": expires_at,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return sign_object(body, private_key_pem=private_key_pem, key_id=key_id)


def commit_sample_seed(commit_digest: str, batch_id: str) -> str:
    if not commit_digest or not batch_id:
        raise TouchSurfaceError("SEED_COMMIT_INPUT_MISSING")
    return sha256_bytes(("SEED_COMMIT|" + commit_digest + "|" + batch_id).encode("utf-8"))


def select_sample(batch_ids: Iterable[str], *, commitment: str,
                  host_entropy: str, commit_digest: str, batch_id: str,
                  rate: float = 0.2) -> dict[str, Any]:
    """Deterministic, proposer-uncontrollable 1/5 sampling selection."""
    ids = [str(x) for x in batch_ids]
    if not ids:
        return {"ok": False, "errors": ["EMPTY_BATCH"], "selected": []}
    if commitment != commit_sample_seed(commit_digest, batch_id):
        return {"ok": False, "errors": ["SEED_COMMITMENT_MISMATCH"], "selected": []}
    if not host_entropy:
        return {"ok": False, "errors": ["HOST_ENTROPY_MISSING"], "selected": []}
    if not (0 < float(rate) <= 1):
        return {"ok": False, "errors": ["RATE_INVALID"], "selected": []}
    seed = sha256_bytes((commitment + "|" + host_entropy).encode("utf-8"))
    n = max(1, math.ceil(len(ids) * float(rate)))
    rank = {i: sha256_bytes((seed + "|" + i).encode("utf-8")) for i in ids}
    selected = sorted(sorted(ids, key=lambda i: rank[i])[:n])
    return {"ok": True, "errors": [], "selected": selected,
            "seed": seed, "commitment": commitment,
            "required_min": n, "rate": float(rate),
            "seed_commitment_revealed": True}


def reconcile_sample_failures(batch_ids: Iterable[str], *, selected: Iterable[str],
                              failed: Iterable[str]) -> dict[str, Any]:
    """A sampled failure escalates the whole batch (no selective redo)."""
    ids = [str(x) for x in batch_ids]
    sel = set(str(x) for x in selected)
    fail = set(str(x) for x in failed)
    if fail - sel:
        return {"ok": False, "errors": ["FAILURE_OUTSIDE_SAMPLE"], "escalate_batch": False,
                "regraded": {}}
    if fail:
        return {
            "ok": False,
            "errors": ["SAMPLED_FAILURE_ESCALATE_WHOLE_BATCH"],
            "escalate_batch": True,
            "regraded": {i: "S" for i in ids},
            "retest_required": ids,
        }
    return {"ok": True, "errors": [], "escalate_batch": False, "regraded": {},
            "retest_required": []}


def route_tier(grade: str) -> str:
    if grade == "S":
        return "FULL"
    if grade == "M":
        return "AFFECTED"
    return "LIGHT"


def write_manifest(path: str | Path, manifest: dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8")


__all__ = [
    "GRADES", "GRADE_RANK", "SURFACE_RULES", "TouchSurfaceError",
    "canonical_digest", "canonical_json", "canonicalize_rel_path",
    "classify_changes", "commit_sample_seed", "countersign_payload",
    "format_object_id", "generate_manifest", "grade_path",
    "match_surfaces", "microticket_grade", "reconcile_sample_failures",
    "route_tier", "select_sample", "validate_downgrade", "verify_manifest",
    "write_manifest", "sign_countersign",
]
