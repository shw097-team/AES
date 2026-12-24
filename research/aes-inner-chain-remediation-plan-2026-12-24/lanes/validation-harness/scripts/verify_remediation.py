#!/usr/bin/env python3
"""AES inner-chain remediation validation harness (stdlib only).

Baseline mode materialises the pinned committed trees with `git archive` and
checks those objects, so active dirty WIP can never satisfy a case.  Post mode
checks the supplied worktree plus the installed cache and reads sealed receipts.

Exit codes:
  0  VERDICT PASS (post) or requested single case PASS
  1  VERDICT FAIL / case FAIL
  2  fail-closed configuration or exact-set error
  3  post precondition failure (dirty worktree / missing workspace)
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable


SCHEMA_VERSION = 1
CLAIM_CEILING = "TEST_ENV_ONLY"
PA_PLUGINS = (
    ("pa-ases-blueprint-compiler", "0.6.0"),
    ("pa-ases-fde-stack", "0.5.0"),
)
PA_V1_MODULES = (
    "v1_common.py",
    "oirp_v1.py",
    "compiler_v1.py",
    "sbb_v1.py",
    "fde_v1.py",
    "delivery_v1.py",
    "assure_v1.py",
)
CHILD_CAPABILITIES = {
    "knowledge_v1": ("AES-CKRS", "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"),
    "oirp_v1": ("AES-PA-ASES", "src/pa_ases/oirp_v1.py"),
    "compiler_v1": ("AES-PA-ASES", "src/pa_ases/compiler_v1.py"),
    "sbb_v1": ("AES-PA-ASES", "src/pa_ases/sbb_v1.py"),
    "fde_v1": ("AES-PA-ASES", "src/pa_ases/fde_v1.py"),
    "delivery_v1": ("AES-PA-ASES", "src/pa_ases/delivery_v1.py"),
}
SECRET_PATTERNS = (
    re.compile(rb"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"sk-[A-Za-z0-9_-]{24,}"),
)
REMEDIATION_RECEIPT_REL = "AES/evidence/remediation/receipt.json"
REMEDIATION_RAW_REL = "AES/evidence/remediation/raw"
RELEASE_GRANT_REL = "AES/evidence/r15/release-grant.json"
REMOTE_READBACK_REL = "AES/evidence/v1/delivery/remote-readback.json"


def fixture_mode() -> bool:
    return os.environ.get("AES_REMEDIATION_FIXTURE") == "1"


class ConfigError(RuntimeError):
    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_json(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj).encode("utf-8"))


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def tree_digest(root: Path, *, skip_parts: set[str] | None = None) -> str:
    """Path NUL sha newline digest matching CKRS/child_runtime conventions."""
    base = Path(root)
    skip = {"tests", "__pycache__", ".pytest_cache", ".git"} if skip_parts is None else skip_parts
    rows: list[str] = []
    if not base.is_dir():
        return sha256_bytes(b"")
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(part in skip for part in rel.parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        rows.append(rel.as_posix() + "\0" + sha256_file(path) + "\n")
    return sha256_bytes("".join(rows).encode("utf-8"))


def runtime_digest(pkg_dir: Path) -> str:
    rows: list[str] = []
    if not Path(pkg_dir).is_dir():
        return sha256_bytes(b"")
    for path in sorted(Path(pkg_dir).rglob("*.py")):
        rel = path.relative_to(pkg_dir)
        if any(part in {"__pycache__", ".pytest_cache"} for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha256_file(path) + "\n")
    return sha256_bytes("".join(rows).encode("utf-8"))


def all_tree_digest(root: Path) -> str:
    """Deterministic digest over every regular file, excluding only caches."""
    return tree_digest(root, skip_parts={"__pycache__", ".pytest_cache", ".git"})


def pa_subject_tree_digest(root: Path) -> str:
    """Exact tree_digest() algorithm from PA pa_ases.assure (unmodified producer)."""
    entries = []
    if Path(root).is_dir():
        for path in sorted(Path(root).rglob("*")):
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                entries.append(f"{rel}\0{sha256_file(path)}")
    return sha256_bytes("\n".join(entries).encode("utf-8"))


def compute_subject_manifest(workspace: Path, oracle_path: Path, exact_path: Path) -> dict:
    """Canonical manifest placed in AES/evidence/remediation/subject/."""
    ws = Path(workspace).resolve()
    parts = {
        "schema_version": 1,
        "kind": "AES_REMEDIATION_SUBJECT",
        "oracle_sha256": sha256_file(oracle_path) if Path(oracle_path).is_file() else "",
        "exact_set_sha256": sha256_file(exact_path) if Path(exact_path).is_file() else "",
        "lock_sha256": sha256_file(ws / "AES/core/AES.lock.json") if (ws / "AES/core/AES.lock.json").is_file() else "",
        "profile_sha256": sha256_file(ws / "AES/core/profiles/aes-joint.json") if (ws / "AES/core/profiles/aes-joint.json").is_file() else "",
        "aes_src": all_tree_digest(ws / "AES/src"),
        "aes_v1_tests": all_tree_digest(ws / "AES/v1/tests"),
        "aes_plugin_dist": all_tree_digest(ws / "AES/plugin-dist"),
        "ambp_r15_bundle": all_tree_digest(ws / "AES/AMBP/r15/bundle"),
        "child_repos": {},
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    for name in ("AES-CKRS", "AES-PA-ASES"):
        repo = ws / name
        parts["child_repos"][name] = {
            "head": git_text(repo, "rev-parse", "HEAD") if (repo / ".git").exists() else "",
            "tree": git_text(repo, "rev-parse", "HEAD^{tree}") if (repo / ".git").exists() else "",
        }
    return parts


def current_subject_binding(ctx: "Ctx") -> tuple[str, dict, list[str]]:
    """Return PA-compatible subject digest, expected manifest, and binding errors."""
    ws = ctx.workspace
    subject_dir = ws / "AES/evidence/remediation/subject"
    manifest_path = subject_dir / "subject.json"
    expected = compute_subject_manifest(ws, ctx.oracle_path, ctx.exact_set_path)
    errors: list[str] = []
    if not manifest_path.is_file():
        errors.append("SUBJECT_MANIFEST_MISSING")
    else:
        actual = read_json(manifest_path)
        if actual != expected:
            errors.append("SUBJECT_MANIFEST_MISMATCH")
    digest = pa_subject_tree_digest(subject_dir) if subject_dir.is_dir() else ""
    if not digest:
        errors.append("SUBJECT_DIR_MISSING")
    return digest, expected, errors


def release_grant_state(ctx: "Ctx") -> tuple[str, dict, list[str]]:
    path = ctx.aes / "evidence" / "r15" / "release-grant.json"
    if not path.is_file():
        return "HOLD", {}, []
    data = read_json(path)
    if not isinstance(data, dict):
        return "INVALID", {}, ["RELEASE_GRANT_INVALID_JSON"]
    if data.get("kind") != "AES_RELEASE_GRANT_R15":
        return "INVALID", data, ["RELEASE_GRANT_KIND_INVALID"]
    if data.get("granted") is not True:
        return "HOLD", data, []
    errs = []
    for field in ("grant_id", "owner_decision_ref", "scope"):
        if not data.get(field):
            errs.append(f"RELEASE_GRANT_FIELD_MISSING:{field}")
    if errs:
        return "INVALID", data, errs
    return "GRANTED", data, []


def add_tree_digest_helpers() -> None:
    """Placeholder kept so older imports never fail during script reload."""
    return None


def run_cmd(argv: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None,
            timeout: int = 60) -> dict[str, Any]:
    try:
        cp = subprocess.run(
            [str(x) for x in argv],
            cwd=str(cwd) if cwd else None,
            env=env,
            capture_output=True,
            timeout=timeout,
        )
        return {
            "argv": [str(x) for x in argv],
            "returncode": cp.returncode,
            "stdout": cp.stdout.decode("utf-8", "replace"),
            "stderr": cp.stderr.decode("utf-8", "replace"),
        }
    except subprocess.TimeoutExpired as exc:
        return {"argv": [str(x) for x in argv], "returncode": 124,
                "stdout": (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else str(exc.stdout or ""),
                "stderr": "TIMEOUT"}
    except Exception as exc:  # noqa: BLE001
        return {"argv": [str(x) for x in argv], "returncode": 127,
                "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


def git(repo: Path, *args: str) -> dict[str, Any]:
    return run_cmd(["git", "-C", str(repo), *args], timeout=30)


def git_text(repo: Path, *args: str) -> str:
    r = git(repo, *args)
    return r["stdout"].strip() if r["returncode"] == 0 else ""


def safe_extract_archive(commit: str, repo: Path, dest: Path) -> None:
    cp = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", commit],
        capture_output=True, timeout=120,
    )
    if cp.returncode != 0:
        raise ConfigError("GIT_ARCHIVE_FAILED", f"{repo}: {cp.stderr.decode('utf-8', 'replace')[:500]}")
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(cp.stdout), mode="r:") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            rel = PurePosixPath(member.name)
            if rel.is_absolute() or ".." in rel.parts:
                raise ConfigError("ARCHIVE_PATH_UNSAFE", member.name)
            target = dest.joinpath(*rel.parts)
            target_s = str(target)
            if os.name == "nt" and len(target_s) >= 240 and not target_s.startswith("\\\\?\\"):
                target_s = "\\\\?\\" + os.path.abspath(target_s)
            os.makedirs(os.path.dirname(target_s), exist_ok=True)
            fh = tf.extractfile(member)
            if fh is not None:
                with open(target_s, "wb") as out_fh:
                    out_fh.write(fh.read())


def subprocess_env(ctx: "Ctx", *, home: Path | None = None,
                   pythonpaths: list[Path] | None = None,
                   extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    for key in (
        "AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME",
        "AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME",
        "AES_TRUST_ANCHOR", "PYTHONPATH", "PYTHONHOME",
    ):
        env.pop(key, None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    if home is not None:
        env["HOME"] = str(home)
        env["USERPROFILE"] = str(home)
        env["HOMEDRIVE"] = str(home.drive or "")
        env["HOMEPATH"] = str(home)[len(str(home.drive or "")):]
    if pythonpaths is not None:
        env["PYTHONPATH"] = os.pathsep.join(str(p) for p in pythonpaths)
    if extra:
        env.update(extra)
    return env


def write_probe(ctx: "Ctx", name: str, code: str) -> Path:
    pdir = ctx.scratch / "probes"
    pdir.mkdir(parents=True, exist_ok=True)
    path = pdir / f"{name}_{time.time_ns()}.py"
    path.write_text(code, encoding="utf-8")
    return path


class Ctx:
    def __init__(self, workspace: Path, *, mode: str, oracle_path: Path,
                 exact_set_path: Path, install_root: Path, scratch: Path,
                 source_workspace: Path | None = None, base_lock: dict | None = None):
        self.source_workspace = (source_workspace or workspace).resolve()
        self.workspace = workspace.resolve()
        self.mode = mode
        self.oracle_path = oracle_path.resolve()
        self.exact_set_path = exact_set_path.resolve()
        self.lane_dir = oracle_path.resolve().parent
        self.install_root = install_root.resolve()
        self.scratch = scratch.resolve()
        self.base_lock = base_lock or {}
        self.aes = self.workspace / "AES"
        self.ckrs = self.workspace / "AES-CKRS"
        self.pa = self.workspace / "AES-PA-ASES"
        self.home_dir = self.install_root.parents[2] if len(self.install_root.parents) >= 3 else Path.home()
        self.oracle: dict = {}

    def load_oracle(self) -> dict:
        self.oracle = read_json(self.oracle_path) or {}
        return self.oracle

    def lock(self) -> dict:
        return read_json(self.aes / "core" / "AES.lock.json", {}) or {}

    def profile(self) -> dict:
        return read_json(self.aes / "core" / "profiles" / "aes-joint.json", {}) or {}

    def version_pins(self) -> dict[str, str]:
        lock = self.lock()
        profile = self.profile()
        comps = lock.get("components") or {}
        ckrs = comps.get("AES-CKRS") or {}
        pa = comps.get("AES-PA-ASES") or {}
        plugins = pa.get("plugins") or {}
        return {
            "aes": str(profile.get("product_version") or (comps.get("AES") or {}).get("version") or "1.1.0"),
            "ckrs": str(ckrs.get("product_version") or "0.8.0"),
            "pa-ases-blueprint-compiler": str(plugins.get("pa-ases-blueprint-compiler") or "0.6.0"),
            "pa-ases-fde-stack": str(plugins.get("pa-ases-fde-stack") or "0.5.0"),
        }


def validate_exact_set(oracle_path: Path, exact_path: Path, registry_ids: set[str]) -> tuple[dict, dict[str, str]]:
    oracle = read_json(oracle_path)
    if not isinstance(oracle, dict):
        raise ConfigError("ORACLE_INVALID", str(oracle_path))
    if oracle.get("kind") != "AES_INNER_CHAIN_REMEDIATION_ORACLE":
        raise ConfigError("ORACLE_KIND_INVALID", str(oracle.get("kind")))
    cases = oracle.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ConfigError("ORACLE_CASES_MISSING")
    ids = [str(c.get("id") or "") for c in cases if isinstance(c, dict)]
    if any(not x for x in ids):
        raise ConfigError("ORACLE_CASE_ID_EMPTY")
    if len(ids) != len(set(ids)):
        raise ConfigError("ORACLE_DUPLICATE_CASE")
    required = [str(x) for x in (oracle.get("required_case_ids") or [])]
    if not required:
        raise ConfigError("REQUIRED_CASE_IDS_EMPTY")
    if len(required) != len(set(required)):
        raise ConfigError("REQUIRED_CASE_IDS_DUPLICATE")
    try:
        exact_lines = [
            line.strip() for line in exact_path.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
    except Exception as exc:  # noqa: BLE001
        raise ConfigError("EXACT_SET_UNREADABLE", str(exc)) from exc
    if len(exact_lines) != len(set(exact_lines)):
        raise ConfigError("EXACT_SET_DUPLICATE")
    if set(ids) != set(required):
        missing = sorted(set(required) - set(ids))
        extra = sorted(set(ids) - set(required))
        raise ConfigError("ORACLE_REQUIRED_MISMATCH", f"missing={missing} extra={extra}")
    if set(exact_lines) != set(required):
        missing = sorted(set(required) - set(exact_lines))
        extra = sorted(set(exact_lines) - set(required))
        raise ConfigError("EXACT_SET_MISMATCH", f"missing={missing} extra={extra}")
    if set(registry_ids) != set(required):
        missing = sorted(set(required) - set(registry_ids))
        extra = sorted(set(registry_ids) - set(required))
        raise ConfigError("RUNNER_REGISTRY_MISMATCH", f"missing_runner={missing} extra_runner={extra}")
    if required != ids:
        raise ConfigError("EXACT_SET_ORDER_MISMATCH")
    for case in cases:
        cid = case.get("id")
        for field in ("priority", "owner", "title", "expected", "command", "check"):
            if not str(case.get(field) or "").strip():
                raise ConfigError("ORACLE_FIELD_MISSING", f"{cid}.{field}")
        if case.get("required") is not True:
            raise ConfigError("ORACLE_REQUIRED_FLAG_FALSE", str(cid))
        if not isinstance(case.get("negative_controls"), list) or not case["negative_controls"]:
            raise ConfigError("ORACLE_NEGATIVE_CONTROLS_MISSING", str(cid))
    pa_oracle = {c["id"]: str(c["expected"]) for c in cases}
    return oracle, pa_oracle


def norm_archive(path: Path) -> tuple[str, dict[str, bytes]]:
    with zipfile.ZipFile(path) as zf:
        raw = {name: zf.read(name) for name in zf.namelist() if not name.endswith("/")}
    manifest_name = None
    for name in raw:
        if name == "plugin.json" or name.endswith("/plugin.json"):
            manifest_name = name
            break
    if manifest_name is None:
        raise ValueError("plugin.json absent from archive")
    prefix = manifest_name[:-len("plugin.json")]
    out: dict[str, bytes] = {}
    for name, data in raw.items():
        if prefix and name.startswith(prefix):
            rel = name[len(prefix):]
        else:
            rel = name
        out[rel] = data
    return prefix, out


def pa_runtime_dir(plugin_root: Path) -> tuple[Path | None, Path | None]:
    for candidate in (plugin_root / "src", plugin_root / "runtime", plugin_root):
        pkg = candidate / "pa_ases"
        if (pkg / "__init__.py").is_file():
            return candidate.resolve(), pkg.resolve()
    return None, None


def all_cache_plugin_dirs(ctx: Ctx, plugin_id: str, version: str) -> list[Path]:
    root = ctx.install_root
    if not root.is_dir():
        return []
    found: list[Path] = []
    for manifest in root.rglob("plugin.json"):
        obj = read_json(manifest, {}) or {}
        if str(obj.get("name") or "") == plugin_id and str(obj.get("version") or "") == version:
            found.append(manifest.parent.resolve())
    return sorted(set(found), key=lambda p: str(p).casefold())


def cache_plugin_version(ctx: Ctx, plugin_id: str, version: str) -> Path | None:
    found = all_cache_plugin_dirs(ctx, plugin_id, version)
    return found[0] if found else None


def aes_package_dir(plugin_root: Path) -> Path | None:
    for candidate in (plugin_root / "src", plugin_root / "runtime", plugin_root):
        if (candidate / "aes" / "__init__.py").is_file():
            return candidate.resolve()
    return None


def valid_aes_cache(ctx: Ctx) -> tuple[Path | None, Path | None, list[str]]:
    pins = ctx.version_pins()
    dirs = all_cache_plugin_dirs(ctx, "aes", pins["aes"])
    if not dirs:
        return None, None, [f"PINNED_AES_CACHE_ABSENT:{pins['aes']}"]
    expected_digest = runtime_digest(ctx.aes / "src" / "aes")
    errors: list[str] = []
    for d in dirs:
        manifest = read_json(d / "plugin.json", {}) or {}
        src = aes_package_dir(d)
        if str(manifest.get("name") or "") != "aes" or str(manifest.get("version") or "") != pins["aes"]:
            errors.append(f"AES_CACHE_MANIFEST_MISMATCH:{d}")
            continue
        if src is None:
            errors.append(f"AES_CACHE_RUNTIME_MISSING:{d}")
            continue
        if runtime_digest(src / "aes") != expected_digest:
            errors.append(f"AES_CACHE_DIGEST_MISMATCH:{d}")
            continue
        return d, src, []
    return None, None, errors or ["NO_VALID_AES_CACHE"]


def stage_installed_cache(ctx: Ctx, dest_home: Path) -> tuple[dict[str, Path], list[str]]:
    """Copy only pinned installed plugin dirs into a clean temp HOME cache.

    Returns a mapping of logical ids to the staged installed plugin dirs.  No
    workspace source directory is ever added to the staged PYTHONPATH.
    """
    pins = ctx.version_pins()
    dest_cache = dest_home / ".codex" / "plugins" / "cache"
    dest_cache.mkdir(parents=True, exist_ok=True)
    staged: dict[str, Path] = {}
    errors: list[str] = []
    selected: list[tuple[str, str, str]] = [
        ("aes", "aes", pins["aes"]),
        ("ckrs", "ckrs", pins["ckrs"]),
        ("pa-ases-blueprint-compiler", "pa-ases-blueprint-compiler", pins["pa-ases-blueprint-compiler"]),
        ("pa-ases-fde-stack", "pa-ases-fde-stack", pins["pa-ases-fde-stack"]),
    ]
    for key, plugin_id, version in selected:
        dirs = all_cache_plugin_dirs(ctx, plugin_id, version)
        if not dirs:
            errors.append(f"CACHE_DIR_MISSING:{plugin_id}@{version}")
            continue
        chosen = dirs[0]
        if key == "aes":
            if aes_package_dir(chosen) is None:
                errors.append("CACHE_AES_RUNTIME_MISSING")
                continue
            ws_digest = runtime_digest(ctx.aes / "src" / "aes")
            if runtime_digest(aes_package_dir(chosen) / "aes") != ws_digest:
                errors.append("CACHE_AES_RUNTIME_DIGEST_MISMATCH")
                continue
        elif key == "ckrs":
            if not (chosen / "scripts" / "ckrs_runtime" / "knowledge_v1.py").is_file():
                errors.append("CACHE_CKRS_RUNTIME_MISSING")
                continue
        else:
            _rt, pkg = pa_runtime_dir(chosen)
            if not pkg or any(not (pkg / m).is_file() for m in PA_V1_MODULES):
                errors.append(f"CACHE_PA_RUNTIME_MISSING:{plugin_id}")
                continue
        try:
            rel = chosen.resolve().relative_to(ctx.install_root.resolve())
        except Exception:
            errors.append(f"CACHE_OUTSIDE_INSTALL_ROOT:{chosen}")
            continue
        target = dest_cache / rel
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(chosen, target)
        staged[key] = target.resolve()
    return staged, errors


def staged_aes_src(staged: dict[str, Path]) -> Path | None:
    d = staged.get("aes")
    if not d:
        return None
    return aes_package_dir(d)


def ast_version(path: Path) -> str:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except Exception:
        return ""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__version__":
                    try:
                        value = ast.literal_eval(node.value)
                        return str(value)
                    except Exception:
                        return ""
    return ""


def parse_python_imports(path: Path) -> set[str]:
    out: set[str] = set()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    except Exception:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out.add(a.name.split(".")[-1])
                out.update(a.name.split("."))
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                out.add(node.module.split(".")[-1])
                out.update(node.module.split("."))
            for a in node.names:
                if a.name != "*":
                    out.add(a.name.split(".")[-1])
    return out


def import_graph_from_dir(directory: Path) -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    for path in directory.glob("*.py"):
        graph[path.stem] = {x for x in parse_python_imports(path) if x != path.stem}
    return graph


def reachable(graph: dict[str, set[str]], starts: list[str], targets: set[str]) -> set[str]:
    seen: set[str] = set()
    stack = [s for s in starts if s in graph]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        for nxt in graph.get(cur, ()):
            if nxt in graph and nxt not in seen:
                stack.append(nxt)
    return seen & targets


def pa_package_for_check(ctx: Ctx) -> tuple[Path | None, str]:
    """Return the packaged PA Python import root for production-consumer checks."""
    for plugin_id, version in PA_PLUGINS:
        dist = ctx.pa / "plugin-dist" / plugin_id
        cand = dist / "src"
        if (cand / "pa_ases" / "__init__.py").is_file():
            return cand.resolve(), f"{plugin_id}/plugin-dist/src"
        cand = dist
        if (cand / "pa_ases" / "__init__.py").is_file():
            return cand.resolve(), f"{plugin_id}/plugin-dist"
    if ctx.mode == "baseline":
        cand = ctx.pa / "src"
        if (cand / "pa_ases" / "__init__.py").is_file():
            return cand.resolve(), "AES-PA-ASES/src (baseline fallback)"
    return None, "packaged PA runtime missing"


# ---------------------------------------------------------------------------
# Cases
# ---------------------------------------------------------------------------

def r01_pa_dist_runtime(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    details = {}
    ok = True
    for plugin_id, _default in PA_PLUGINS:
        version = pins[plugin_id]
        dist = ctx.pa / "plugin-dist" / plugin_id
        manifest = read_json(dist / "plugin.json", {}) or {}
        rt_file = read_json(dist / "runtime.json", {}) or {}
        rt_dir, pkg = pa_runtime_dir(dist)
        modules = sorted(p.name for p in (pkg.glob("*.py") if pkg else []))
        missing = [m for m in PA_V1_MODULES if not pkg or not (pkg / m).is_file()]
        digest = runtime_digest(pkg) if pkg else ""
        errors = []
        if str(manifest.get("name") or "") != plugin_id:
            errors.append("MANIFEST_NAME")
        if str(manifest.get("version") or "") != version:
            errors.append(f"MANIFEST_VERSION:{manifest.get('version')}!={version}")
        if not rt_dir or not pkg:
            errors.append("RUNTIME_DIR_MISSING")
        if missing:
            errors.append("REQUIRED_MODULES_MISSING:" + ",".join(missing))
        if rt_file.get("kind") != "PA_ASES_PLUGIN_RUNTIME":
            errors.append("RUNTIME_JSON_KIND")
        if str(rt_file.get("plugin_version") or "") != version:
            errors.append("RUNTIME_JSON_VERSION")
        if str(rt_file.get("runtime_digest") or "") != digest or not digest:
            errors.append("RUNTIME_JSON_DIGEST")
        details[plugin_id] = {
            "version": version,
            "runtime_dir": str(rt_dir) if rt_dir else None,
            "modules": modules,
            "digest": digest,
            "errors": errors,
        }
        if errors:
            ok = False
    return ok, details


def r02_pa_zip_runtime(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    lock = ctx.lock()
    pa_lock = ((lock.get("components") or {}).get("AES-PA-ASES") or {})
    locked_zips = pa_lock.get("plugin_zip_sha256") or {}
    details = {}
    ok = True
    for plugin_id, _default in PA_PLUGINS:
        version = pins[plugin_id]
        archive = ctx.pa / "plugin-dist" / f"{plugin_id}.zip"
        dist = ctx.pa / "plugin-dist" / plugin_id
        errs = []
        observed: dict[str, Any] = {"archive": str(archive)}
        if not archive.is_file():
            errs.append("ARCHIVE_MISSING")
        else:
            observed["sha256"] = sha256_file(archive)
            locked = str(locked_zips.get(f"{plugin_id}.zip") or "")
            if locked and observed["sha256"] != locked:
                errs.append("LOCK_ZIP_SHA_MISMATCH")
            try:
                prefix, files = norm_archive(archive)
                observed["prefix"] = prefix
                manifest = json.loads(files.get("plugin.json", b"{}").decode("utf-8-sig"))
                observed["version"] = manifest.get("version")
                if str(manifest.get("name") or "") != plugin_id:
                    errs.append("ZIP_MANIFEST_NAME")
                if str(manifest.get("version") or "") != version:
                    errs.append(f"ZIP_VERSION:{manifest.get('version')}!={version}")
                py_files = sorted(n for n in files if n.endswith(".py"))
                observed["py_files"] = py_files
                if not py_files:
                    errs.append("METADATA_ONLY_ZIP")
                pkg = None
                for base in ("src/pa_ases", "runtime/pa_ases", "pa_ases"):
                    if f"{base}/__init__.py" in files:
                        pkg = base
                        break
                if pkg is None:
                    errs.append("ZIP_RUNTIME_DIR_MISSING")
                else:
                    missing = [m for m in PA_V1_MODULES if f"{pkg}/{m}" not in files]
                    if missing:
                        errs.append("ZIP_MODULES_MISSING:" + ",".join(missing))
                    rt = json.loads(files.get("runtime.json", b"{}").decode("utf-8-sig"))
                    zip_py_rels = sorted(
                        n[len(pkg) + 1:] for n in files
                        if n.startswith(pkg + "/") and n.endswith(".py")
                    )
                    zip_digest = sha256_bytes("".join(
                        f"{rel}\0{sha256_bytes(files[f'{pkg}/{rel}'])}\n"
                        for rel in zip_py_rels
                    ).encode("utf-8"))
                    observed["zip_runtime_digest"] = zip_digest
                    if rt.get("kind") != "PA_ASES_PLUGIN_RUNTIME" or str(rt.get("plugin_version") or "") != version:
                        errs.append("ZIP_RUNTIME_JSON_INVALID")
                    dist_rt, dist_pkg = pa_runtime_dir(dist)
                    if not dist_pkg:
                        errs.append("DIST_RUNTIME_MISSING_FOR_COMPARE")
                    else:
                        for m in PA_V1_MODULES:
                            zp = f"{pkg}/{m}"
                            dp = dist_pkg / m
                            if zp not in files or not dp.is_file() or files[zp] != dp.read_bytes():
                                errs.append(f"ZIP_DIST_MISMATCH:{m}")
                                break
                        if runtime_digest(dist_pkg) != zip_digest:
                            errs.append("ZIP_DIST_DIGEST_MISMATCH")
            except Exception as exc:  # noqa: BLE001
                errs.append(f"ZIP_UNREADABLE:{type(exc).__name__}:{exc}")
        observed["errors"] = sorted(set(errs))
        details[plugin_id] = observed
        if errs:
            ok = False
    return ok, details


def r03_installed_cache_probe(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    details: dict[str, Any] = {
        "install_root": str(ctx.install_root),
        "plugins": {},
        "fixture_mode": fixture_mode(),
    }
    errors: list[str] = []
    aes_dir, aes_src, aes_errors = valid_aes_cache(ctx)
    details["aes"] = {"dir": str(aes_dir) if aes_dir else None,
                      "src": str(aes_src) if aes_src else None,
                      "errors": aes_errors}
    errors.extend(aes_errors)
    for plugin_id, _default in PA_PLUGINS:
        version = pins[plugin_id]
        dirs = all_cache_plugin_dirs(ctx, plugin_id, version)
        valid = []
        plugin_errors = []
        for d in dirs:
            rt_dir, pkg = pa_runtime_dir(d)
            rt_file = read_json(d / "runtime.json", {}) or {}
            missing = [m for m in PA_V1_MODULES if not pkg or not (pkg / m).is_file()]
            digest = runtime_digest(pkg) if pkg else ""
            if not rt_dir or missing or rt_file.get("kind") != "PA_ASES_PLUGIN_RUNTIME" or \
                    str(rt_file.get("plugin_version") or "") != version or \
                    str(rt_file.get("runtime_digest") or "") != digest or \
                    runtime_digest(rt_dir / "pa_ases") != digest:
                plugin_errors.append(f"INVALID_CACHE:{d}:missing={missing}")
            else:
                valid.append(d)
        if not dirs:
            plugin_errors.append("PINNED_CACHE_ABSENT")
        if not valid:
            plugin_errors.append("NO_RUNTIME_CAPABLE_CACHE")
        details["plugins"][plugin_id] = {
            "version": version,
            "dirs": [str(x) for x in dirs],
            "valid": [str(x) for x in valid],
            "errors": plugin_errors,
        }
        errors.extend(f"{plugin_id}:{e}" for e in plugin_errors)
    ckrs_dir = cache_plugin_version(ctx, "ckrs", pins["ckrs"])
    ckrs_errors = []
    if not ckrs_dir:
        ckrs_errors.append("PINNED_CKRS_CACHE_ABSENT")
    else:
        manifest = read_json(ckrs_dir / "plugin.json", {}) or {}
        if str(manifest.get("name") or "") != "ckrs" or str(manifest.get("version") or "") != pins["ckrs"]:
            ckrs_errors.append("CKRS_CACHE_MANIFEST_MISMATCH")
        if not (ckrs_dir / "scripts" / "ckrs_runtime" / "knowledge_v1.py").is_file():
            ckrs_errors.append("CKRS_CACHE_RUNTIME_MISSING")
    details["plugins"]["ckrs"] = {
        "version": pins["ckrs"],
        "dir": str(ckrs_dir) if ckrs_dir else None,
        "errors": ckrs_errors,
    }
    errors.extend(f"ckrs:{e}" for e in ckrs_errors)
    if errors:
        details["errors"] = sorted(set(errors))
        return False, details

    clean_home = ctx.scratch / "r03_clean_home"
    clean_cwd = ctx.scratch / "r03_clean_cwd"
    if clean_home.exists():
        shutil.rmtree(clean_home)
    if clean_cwd.exists():
        shutil.rmtree(clean_cwd)
    clean_home.mkdir(parents=True, exist_ok=True)
    clean_cwd.mkdir(parents=True, exist_ok=True)
    staged, stage_errors = stage_installed_cache(ctx, clean_home)
    details["staged"] = {k: str(v) for k, v in staged.items()}
    if stage_errors:
        details["errors"] = sorted(set(stage_errors))
        return False, details
    installed_aes_src = staged_aes_src(staged)
    if installed_aes_src is None:
        details["errors"] = ["STAGED_AES_SRC_MISSING"]
        return False, details
    staged_cache_root = clean_home / ".codex" / "plugins" / "cache"
    details["clean_home"] = str(clean_home)
    details["clean_cwd"] = str(clean_cwd)
    code = r"""
import json, sys
from pathlib import Path
installed_src = Path(sys.argv[1]).resolve()
cache_root = Path(sys.argv[2]).resolve()
forbidden_workspace = Path(sys.argv[3]).resolve()
sys.path.insert(0, str(installed_src))
import aes
from aes import child_runtime, trust_anchors
assert Path(aes.__file__).resolve().is_relative_to(installed_src), f"aes outside installed source: {aes.__file__}"
assert Path(child_runtime.__file__).resolve().is_relative_to(installed_src), f"child_runtime outside installed source: {child_runtime.__file__}"
assert Path(trust_anchors.__file__).resolve().is_relative_to(installed_src), f"trust_anchors outside installed source: {trust_anchors.__file__}"
for entry in list(sys.path):
    try:
        pp = Path(entry).resolve()
    except Exception:
        continue
    assert not pp.is_relative_to(forbidden_workspace), f"workspace path leaked into sys.path: {pp}"
ck_root = Path(child_runtime.resolve_ckrs_root()).resolve()
assert ck_root.is_relative_to(cache_root), f"CKRS root outside clean installed cache: {ck_root}"
ck_mod = child_runtime.load_ckrs_module("knowledge_v1")
assert Path(ck_mod.__file__).resolve().is_relative_to(cache_root), f"knowledge_v1 outside cache: {ck_mod.__file__}"
pa_root = Path(child_runtime.resolve_pa_root()).resolve()
assert pa_root.is_relative_to(cache_root), f"PA root outside clean installed cache: {pa_root}"
pa_mod = child_runtime.load_pa_module("assure_v1")
assert Path(pa_mod.__file__).resolve().is_relative_to(cache_root), f"assure_v1 outside cache: {pa_mod.__file__}"
assert pa_mod.pytest_summary_allowed("==== 1 passed in 0.01s ====", ["1 passed"]) is True
assert trust_anchors.pytest_summary_allowed("1 passed in 0.02s", ["1 passed"]) is True
print(json.dumps({"ok": True, "aes": str(Path(aes.__file__).resolve()),
                  "ckrs_root": str(ck_root), "pa_root": str(pa_root),
                  "assure": str(Path(pa_mod.__file__).resolve())}))
"""
    probe = write_probe(ctx, "r03_cache_probe", code)
    env = subprocess_env(ctx, home=clean_home)
    res = run_cmd([sys.executable, "-B", str(probe), str(installed_aes_src),
                   str(staged_cache_root), str(ctx.workspace.resolve())],
                  cwd=clean_cwd, env=env, timeout=60)
    details["probe"] = res
    ok = res["returncode"] == 0
    if ok:
        try:
            parsed = json.loads(res["stdout"].strip().splitlines()[-1])
            details["parsed"] = parsed
            ok = parsed.get("ok") is True
        except Exception:
            ok = False
    return ok, details


def r04_child_runtime_pin(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    new_ver = pins["ckrs"]
    old_ver = "0.6.0"
    src = ctx.aes / "src" / "aes" / "child_runtime.py"
    if not src.is_file():
        return False, {"error": "child_runtime.py missing"}
    probe_root = ctx.scratch / "r04_probe"
    (probe_root / "AES" / "src" / "aes").mkdir(parents=True, exist_ok=True)
    (probe_root / "AES" / "core").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, probe_root / "AES" / "src" / "aes" / "child_runtime.py")
    (probe_root / "AES" / "src" / "aes" / "__init__.py").write_text("", encoding="utf-8")
    home = probe_root / "home"
    cache = home / ".codex" / "plugins" / "cache"
    old = cache / "ckrs-local" / "ckrs" / old_ver
    new = cache / "aes-current-v100" / "ckrs" / new_ver
    for root, version, with_v1 in ((old, old_ver, False), (new, new_ver, True)):
        rt = root / "scripts" / "ckrs_runtime"
        rt.mkdir(parents=True, exist_ok=True)
        (root / "plugin.json").write_text(json.dumps({"name": "ckrs", "version": version}), encoding="utf-8")
        (rt / "__init__.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
        if with_v1:
            (rt / "knowledge_v1.py").write_text("MARKER = 'canonical-v1'\ndef capabilities():\n    return ['knowledge_v1']\n", encoding="utf-8")
    tree = tree_digest(new)
    lock = {
        "schema_version": 1,
        "components": {
            "AES-CKRS": {
                "product_version": new_ver,
                "plugin_tree_sha256": tree,
                "source_commit": "0" * 40,
                "source_tree": "0" * 40,
            },
            "AES-PA-ASES": {"plugins": {
                "pa-ases-blueprint-compiler": pins["pa-ases-blueprint-compiler"],
                "pa-ases-fde-stack": pins["pa-ases-fde-stack"],
            }},
        },
    }
    (probe_root / "AES" / "core" / "AES.lock.json").write_text(json.dumps(lock, indent=2), encoding="utf-8")
    code = r"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import child_runtime
old = Path(sys.argv[2]).resolve()
new = Path(sys.argv[3]).resolve()
root = child_runtime.resolve_ckrs_root()
assert root is not None, "no root resolved"
root = Path(root).resolve()
assert root == new, f"stale root selected: {root} != {new}"
mod = child_runtime.load_ckrs_module("knowledge_v1")
assert Path(mod.__file__).resolve().is_relative_to(new), f"module outside pinned root: {mod.__file__}"
os.environ["AES_CKRS_ROOT"] = str(old)
try:
    got = child_runtime.resolve_ckrs_root()
    assert got is None, f"invalid env fell back to {got}"
except Exception as exc:
    code = getattr(exc, "code", "")
    assert str(code).startswith("CHILD_RUNTIME_INVALID_ENV"), f"wrong error: {code or exc}"
print(json.dumps({"root": str(root), "module": str(mod.__file__), "invalid_env_rejected": True}))
"""
    probe = write_probe(ctx, "r04_pin_probe", code)
    env = subprocess_env(ctx, home=home)
    res = run_cmd([sys.executable, "-B", str(probe), str(probe_root / "AES" / "src" / "aes"),
                   str(old), str(new)], cwd=probe_root, env=env, timeout=60)
    ok = res["returncode"] == 0
    observed = {"old": str(old), "new": str(new), "probe": res}
    if ok:
        try:
            observed["parsed"] = json.loads(res["stdout"].strip().splitlines()[-1])
        except Exception:
            ok = False
    return ok, observed


def r05_ckrs_version_metadata(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    want = pins["ckrs"]
    dist = ctx.ckrs / "plugin-dist" / "ckrs"
    manifest = read_json(dist / "plugin.json", {}) or {}
    init_ver = ast_version(dist / "scripts" / "ckrs_runtime" / "__init__.py")
    lock = ctx.lock()
    ckrs_lock = ((lock.get("components") or {}).get("AES-CKRS") or {})
    lock_ver = str(ckrs_lock.get("product_version") or "")
    archive = ctx.ckrs / "releases" / f"ckrs-{want}-skills-plugin.zip"
    zip_ver = ""
    zip_init_ver = ""
    if archive.is_file():
        try:
            _prefix, files = norm_archive(archive)
            zm = json.loads(files.get("plugin.json", b"{}").decode("utf-8-sig"))
            zip_ver = str(zm.get("version") or "")
            zinit = files.get("scripts/ckrs_runtime/__init__.py")
            if zinit:
                tree = ast.parse(zinit.decode("utf-8-sig"))
                for node in tree.body:
                    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets):
                        zip_init_ver = str(ast.literal_eval(node.value))
        except Exception:
            pass
    observed = {
        "want": want, "manifest": manifest.get("version"), "init___version__": init_ver,
        "lock": lock_ver, "zip_manifest": zip_ver, "zip_init": zip_init_ver,
    }
    ok = (str(manifest.get("version") or "") == want == init_ver == lock_ver == zip_ver == zip_init_ver and bool(want))
    return ok, observed


def r06_ckrs_production_consumer(ctx: Ctx) -> tuple[bool, dict]:
    runtime = ctx.ckrs / "plugin-dist" / "ckrs" / "scripts" / "ckrs_runtime"
    if not (runtime / "knowledge_v1.py").is_file():
        return False, {"error": "knowledge_v1.py missing"}
    graph = import_graph_from_dir(runtime)
    entry_points = [x for x in ("builtin", "cli") if x in graph]
    consumers = [x for x in graph if x != "knowledge_v1" and "knowledge_v1" in graph[x]]
    reach = reachable(graph, entry_points, {"knowledge_v1"})
    observed = {"entry_points": entry_points, "direct_consumers": consumers,
                "reachable_from_entry": sorted(reach), "graph": {k: sorted(v) for k, v in graph.items()}}
    if not reach or not consumers:
        return False, observed
    probe = ctx.scratch / "probes" / "r06_ckrs_probe.py"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text(r'''
import importlib, json, sys
from pathlib import Path
scripts = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(scripts))
consumer = importlib.import_module("ckrs_runtime." + sys.argv[2])
kv = sys.modules.get("ckrs_runtime.knowledge_v1")
if kv is None:
    for mod in list(sys.modules.values()):
        f = getattr(mod, "__file__", None)
        if f and Path(f).resolve() == scripts / "ckrs_runtime" / "knowledge_v1.py":
            kv = mod
            break
assert kv is not None, "knowledge_v1 was not loaded by production consumer"
kf = Path(kv.__file__).resolve()
assert kf == scripts / "ckrs_runtime" / "knowledge_v1.py", f"unexpected knowledge_v1 path: {kf}"
print(json.dumps({"ok": True, "consumer": consumer.__name__, "knowledge_v1": str(kf)}))
''', encoding="utf-8")
    env = subprocess_env(ctx, pythonpaths=[runtime])
    res = run_cmd([sys.executable, "-B", str(probe), str(runtime.parent), consumers[0]],
                  cwd=ctx.scratch, env=env, timeout=60)
    observed["probe"] = res
    return res["returncode"] == 0, observed


def r07_pa_production_consumer(ctx: Ctx) -> tuple[bool, dict]:
    src, label = pa_package_for_check(ctx)
    if not src or not (src / "pa_ases").is_dir():
        return False, {"error": label}
    pkg = src / "pa_ases"
    required_v1 = {"oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1", "assure_v1"}
    graph = import_graph_from_dir(pkg)
    cli_imports = parse_python_imports(pkg / "cli.py") if (pkg / "cli.py").is_file() else set()
    chain_imports = parse_python_imports(pkg / "chain.py") if (pkg / "chain.py").is_file() else set()
    graph_cli = reachable(graph, ["cli"], required_v1)
    graph_chain = reachable(graph, ["chain"], required_v1)
    missing_cli = sorted(required_v1 - graph_cli)
    missing_chain = sorted(required_v1 - graph_chain)
    observed = {
        "source": str(src), "label": label,
        "cli_direct": sorted(cli_imports & required_v1),
        "chain_direct": sorted(chain_imports & required_v1),
        "cli_reachable": sorted(graph_cli), "chain_reachable": sorted(graph_chain),
        "missing_cli": missing_cli, "missing_chain": missing_chain,
    }
    if missing_cli or len(graph_chain) < 2:
        return False, observed
    code = r'''
import json, sys
from pathlib import Path
from pa_ases import cli, chain, assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1, sbb_v1
root = Path(sys.argv[1]).resolve()
for mod in (assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1, sbb_v1):
    assert Path(mod.__file__).resolve().is_relative_to(root), f"module outside runtime: {mod.__file__}"
assert assure_v1.pytest_summary_allowed("1 passed in 0.01s", ["1 passed"]) is True
print(json.dumps({"ok": True, "modules": sorted(Path(m.__file__).name for m in (assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1, sbb_v1))}))
'''
    probe = write_probe(ctx, "r07_pa_probe", code)
    env = subprocess_env(ctx, pythonpaths=[src])
    res = run_cmd([sys.executable, "-B", str(probe), str(pkg)], cwd=ctx.scratch, env=env, timeout=60)
    help_res = run_cmd([sys.executable, "-B", "-m", "pa_ases.cli", "--help"],
                       cwd=ctx.scratch, env=env, timeout=60)
    observed["probe"] = res
    observed["cli_help"] = help_res
    return res["returncode"] == 0 and help_res["returncode"] == 0, observed


def r08_binding_live_cache(ctx: Ctx) -> tuple[bool, dict]:
    code = r'''
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from aes import binding_v1
repo = Path(sys.argv[2])
ws = Path(sys.argv[3])
cache_root = Path(sys.argv[4]).resolve()
receipt = binding_v1.check_live_bindings(repo, ws, require_release_zip=True)
errors = list(receipt.get("errors") or [])
plugins = (receipt.get("matrix") or {}).get("plugins") or {}
required_v1 = {"v1_common.py", "oirp_v1.py", "compiler_v1.py", "sbb_v1.py", "fde_v1.py", "delivery_v1.py", "assure_v1.py"}
for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
    e = plugins.get(pid) or {}
    errs = list(e.get("errors") or [])
    if errs:
        errors.extend(f"{pid}:{x}" for x in errs)
    if e.get("artifact_kind") == "METADATA_ONLY_CACHE_NOT_RUNTIME":
        errors.append(f"{pid}:METADATA_ONLY_CACHE")
    if not e.get("runtime_source_sha256"):
        errors.append(f"{pid}:NO_RUNTIME_SOURCE_SHA")
    rt = str(e.get("runtime_source") or "")
    if Path(rt).name not in required_v1:
        errors.append(f"{pid}:RUNTIME_SOURCE_NOT_V1:{Path(rt).name}")
    cd = e.get("cache_dir")
    if not cd or not Path(cd).is_dir():
        errors.append(f"{pid}:CACHE_DIR_MISSING:{cd}")
    else:
        try:
            Path(cd).resolve().relative_to(cache_root)
        except Exception:
            errors.append(f"{pid}:CACHE_DIR_OUTSIDE_INSTALL_ROOT:{cd}")
    if not e.get("cache_tree_sha256"):
        errors.append(f"{pid}:NO_CACHE_TREE_SHA")
print(json.dumps({"ok": bool(receipt.get("ok")) and not errors, "errors": sorted(set(errors)),
                  "plugins": plugins}, ensure_ascii=False, default=str))
'''
    probe = write_probe(ctx, "r08_binding_probe", code)
    env = subprocess_env(ctx, home=ctx.home_dir, pythonpaths=[ctx.aes / "src"])
    res = run_cmd([sys.executable, "-B", str(probe), str(ctx.aes / "src"),
                   str(ctx.aes), str(ctx.workspace), str(ctx.install_root)],
                  cwd=ctx.scratch, env=env, timeout=60)
    observed = {"probe": res}
    ok = False
    if res["returncode"] == 0 and res["stdout"].strip():
        try:
            parsed = json.loads(res["stdout"].strip().splitlines()[-1])
            observed["parsed"] = parsed
            ok = parsed.get("ok") is True
        except Exception:
            pass
    return ok, observed


def r09_identity_chain(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    lock = ctx.lock()
    profile = ctx.profile()
    comps = lock.get("components") or {}
    pa_lock = comps.get("AES-PA-ASES") or {}
    ckrs_lock = comps.get("AES-CKRS") or {}
    errors: list[str] = []
    observed: dict[str, Any] = {}
    for plugin_id, _default in PA_PLUGINS:
        want = pins[plugin_id]
        dist = ctx.pa / "plugin-dist" / plugin_id
        rt_dir, pkg = pa_runtime_dir(dist)
        digest = runtime_digest(pkg) if pkg else ""
        locked_runtime = str(pa_lock.get("runtime_payload_sha256") or "")
        if not locked_runtime:
            errors.append("LOCK_RUNTIME_PAYLOAD_SHA_MISSING")
        elif locked_runtime != digest:
            errors.append(f"LOCK_RUNTIME_SHA_MISMATCH:{plugin_id}")
        lock_zip = str((pa_lock.get("plugin_zip_sha256") or {}).get(f"{plugin_id}.zip") or "")
        archive = ctx.pa / "plugin-dist" / f"{plugin_id}.zip"
        if not archive.is_file() or sha256_file(archive) != lock_zip:
            errors.append(f"LOCK_ZIP_MISMATCH:{plugin_id}")
        cache = cache_plugin_version(ctx, plugin_id, want)
        if not cache:
            errors.append(f"CACHE_PINNED_MISSING:{plugin_id}")
        else:
            _crt, cpkg = pa_runtime_dir(cache)
            if not cpkg or runtime_digest(cpkg) != digest:
                errors.append(f"CACHE_RUNTIME_MISMATCH:{plugin_id}")
        pb = (profile.get("plugin_bindings") or {}).get(plugin_id)
        if str(pb or "") != want:
            errors.append(f"PROFILE_VERSION_MISMATCH:{plugin_id}")
        observed[plugin_id] = {"version": want, "runtime_digest": digest, "lock_runtime": locked_runtime}
    ckrs_dist = ctx.ckrs / "plugin-dist" / "ckrs"
    ckrs_tree = tree_digest(ckrs_dist)
    manifest_sha = sha256_file(ckrs_dist / "plugin.json") if (ckrs_dist / "plugin.json").is_file() else ""
    if ckrs_tree != str(ckrs_lock.get("plugin_tree_sha256") or ""):
        errors.append("CKRS_TREE_MISMATCH")
    if manifest_sha != str(ckrs_lock.get("plugin_manifest_sha256") or ""):
        errors.append("CKRS_MANIFEST_MISMATCH")
    if str((profile.get("plugin_bindings") or {}).get("ckrs") or "") != str(ckrs_lock.get("product_version") or ""):
        errors.append("CKRS_PROFILE_VERSION_MISMATCH")
    release_zip = ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-skills-plugin.zip"
    receipt = read_json(ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-release-receipt.json", {}) or {}
    if not release_zip.is_file():
        errors.append("CKRS_RELEASE_ZIP_MISSING")
    else:
        zsha = sha256_file(release_zip)
        if str((receipt.get("release_artifact") or {}).get("sha256") or "") != zsha:
            errors.append("CKRS_RECEIPT_ZIP_SHA_MISMATCH")
        try:
            _prefix, files = norm_archive(release_zip)
            # Archive tree digest over packaging policy (skip tests/cache) must equal dist tree.
            tmp = ctx.scratch / "r09_ckrs_zip"
            if tmp.exists():
                shutil.rmtree(tmp)
            tmp.mkdir(parents=True, exist_ok=True)
            for rel, data in files.items():
                if rel.startswith("tests/") or "__pycache__" in rel or rel.endswith((".pyc", ".pyo")):
                    continue
                target = tmp / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            if tree_digest(tmp) != ckrs_tree:
                errors.append("CKRS_ZIP_TREE_MISMATCH")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"CKRS_ZIP_UNREADABLE:{type(exc).__name__}")
    if str(receipt.get("plugin_tree_sha256") or "") != ckrs_tree:
        errors.append("CKRS_RECEIPT_TREE_MISMATCH")
    observed["ckrs"] = {"tree": ckrs_tree, "manifest_sha": manifest_sha, "errors": sorted(set(errors))}
    return not errors, {"errors": sorted(set(errors)), **observed}


def parse_tsv(path: Path) -> list[dict[str, str]]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines:
        return []
    header = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        parts += [""] * (len(header) - len(parts))
        rows.append({header[i]: parts[i] for i in range(len(header))})
    return rows


def _normalize_scope_seg(seg: str) -> str:
    s = seg.strip().replace("\\", "/").rstrip("/")
    while s.startswith("./"):
        s = s[2:]
    return s


def _scope_repo(seg: str) -> str:
    if seg.startswith("AES-CKRS/"):
        return "CKRS"
    if seg.startswith("AES-PA-ASES/"):
        return "PA"
    if seg.startswith("AES/"):
        return "AES"
    return "UNKNOWN"


def _scope_overlaps(a: str, b: str) -> bool:
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def r10_ambp_exclusive_scopes(ctx: Ctx) -> tuple[bool, dict]:
    dag = ctx.aes / "AMBP" / "dag.tsv"
    if not dag.is_file():
        return False, {"error": "AMBP/dag.tsv missing"}
    rows = parse_tsv(dag)
    by_id = {r.get("task_id", ""): r for r in rows}
    required_ids = [f"T{n}" for n in range(138, 150)] + [f"T{n}" for n in range(209, 226)]
    broad_exact = {
        "repo", "remote", "AES", "AES/src", "AES/v1", "AES/v1/tests", "AES/tests",
        "AES/plugin-dist", "AES/release", "AES/core", "AES/AMBP",
        "AES-CKRS", "AES-CKRS/plugin-dist", "AES-CKRS/releases",
        "AES-PA-ASES", "AES-PA-ASES/src", "src", "src/aes", "tests",
        "plugin-dist", "plugin-dist/ckrs", "release", "v1", "v1/tests",
    }
    errors: list[str] = []
    task_scopes: dict[str, list[str]] = {}
    owners_by_task: dict[str, str] = {}
    for tid in required_ids:
        row = by_id.get(tid)
        if not row:
            errors.append(f"TASK_MISSING:{tid}")
            continue
        raw_scope = str(row.get("write_scope") or "").strip()
        segs = [_normalize_scope_seg(s) for s in raw_scope.split(";") if s.strip()]
        task_scopes[tid] = segs
        if not segs:
            errors.append(f"SCOPE_EMPTY:{tid}")
            continue
        repos = set()
        for seg in segs:
            if seg in broad_exact or seg.endswith("/*"):
                errors.append(f"BROAD_SCOPE:{tid}:{seg}")
            repo = _scope_repo(seg)
            if repo == "UNKNOWN":
                errors.append(f"SCOPE_NOT_REPO_PREFIXED:{tid}:{seg}")
            else:
                repos.add(repo)
            parts = PurePosixPath(seg).parts
            if len(parts) < 2:
                errors.append(f"NON_SPECIFIC_SCOPE:{tid}:{seg}")
        if len(repos) != 1:
            errors.append(f"MIXED_REPO_SCOPE:{tid}:{'|'.join(sorted(repos)) or 'none'}")
        elif repos:
            owners_by_task[tid] = next(iter(repos))

    # Every pair of task scopes must be disjoint (including directory prefixes).
    ids = [tid for tid in required_ids if tid in task_scopes]
    for i, ta in enumerate(ids):
        for tb in ids[i + 1:]:
            for sa in task_scopes[ta]:
                for sb in task_scopes[tb]:
                    if _scope_overlaps(sa, sb):
                        errors.append(f"SCOPE_OVERLAP:{ta}:{sa}|{tb}:{sb}")

    all_scopes = [s for segs in task_scopes.values() for s in segs]
    v1_tests_covered = any(s.startswith("AES/v1/tests/") for s in all_scopes)
    if not v1_tests_covered:
        errors.append("V1_TESTS_NOT_IN_WRITE_SCOPE")
    return not errors, {
        "errors": sorted(set(errors)),
        "task_scopes": task_scopes,
        "task_repo_owner": owners_by_task,
        "v1_tests_covered": v1_tests_covered,
        "checked_task_count": len(required_ids),
    }


def r11_cr_child_closure(ctx: Ctx) -> tuple[bool, dict]:
    amendment = ctx.aes / "AMBP" / "governance" / "CR-CLOSURE-AMENDMENT-R15.tsv"
    if not amendment.is_file():
        return False, {"error": "CR-CLOSURE-AMENDMENT-R15.tsv missing"}
    rows = {r.get("cr_id", ""): r for r in parse_tsv(amendment)}
    errors: list[str] = []
    facade_re = re.compile(r"src/aes/(?:knowledge|oirp|compiler|sbb|fde|delivery)_v1\.py|src/aes/trust_anchors\.py")
    focused = ["CR-V1-07", "CR-V1-08", "CR-V1-09", "CR-V1-10", "CR-V1-11", "CR-V1-15"]
    observed = {}
    for crid in focused:
        row = rows.get(crid)
        if not row:
            errors.append(f"CR_AMENDMENT_MISSING:{crid}")
            continue
        if not str(row.get("status") or "").startswith("CLOSED"):
            errors.append(f"CR_AMENDMENT_NOT_CLOSED:{crid}")
        ev = str(row.get("closure_evidence") or "")
        observed[crid] = ev
        if facade_re.search(ev):
            errors.append(f"CR_STILL_AES_FACADE:{crid}")
        paths = [p.strip().replace("\\", "/") for p in ev.split(";") if p.strip()]
        if not paths:
            errors.append(f"CR_NO_EVIDENCE_PATHS:{crid}")
            continue
        exists_flags = []
        child_module = []
        tests = []
        receipts = []
        for rel in paths:
            if rel.startswith("AES/"):
                p = ctx.aes / rel[4:]
            elif rel.startswith("AES-CKRS/"):
                p = ctx.ckrs / rel[len("AES-CKRS/"):]
            elif rel.startswith("AES-PA-ASES/"):
                p = ctx.pa / rel[len("AES-PA-ASES/"):]
            else:
                p = ctx.source_workspace / rel
            exists = p.is_file()
            exists_flags.append(exists)
            if not exists:
                errors.append(f"CR_EVIDENCE_PATH_MISSING:{crid}:{rel}")
                continue
            if (rel.startswith("AES-CKRS/") or rel.startswith("AES-PA-ASES/")) and rel.endswith(".py") and \
                    ("/src/pa_ases/" in rel or "ckrs_runtime/" in rel):
                child_module.append(rel)
            if rel.endswith(".py") and ("/tests/" in rel or Path(rel).name.startswith("test_")):
                tests.append(rel)
            if "receipt" in rel.lower() or "/evidence/" in rel:
                receipts.append(rel)
        if not child_module:
            errors.append(f"CR_CHILD_CANONICAL_MODULE_MISSING:{crid}")
        if not tests:
            errors.append(f"CR_CHILD_TEST_MISSING:{crid}")
        if not receipts:
            errors.append(f"CR_CHILD_RECEIPT_MISSING:{crid}")
    return not errors, {"errors": sorted(set(errors)), "focused": observed,
                        "amendment": str(amendment)}


def r12_ambp_mirror(ctx: Ctx) -> tuple[bool, dict]:
    root = ctx.aes / "AMBP"
    mirror = root / "r15"
    r14 = root / "r14"
    manifest_path = root / "MIRROR-SYNC.json"
    manifest = read_json(manifest_path)
    if not isinstance(manifest, dict):
        return False, {"error": "MIRROR-SYNC.json missing/invalid"}
    errors: list[str] = []
    if manifest.get("kind") != "AMBP_MIRROR_SYNC":
        errors.append("MANIFEST_KIND_INVALID")
    required_active = [
        "README.md", "dag.tsv", "sources.json", "acceptance/cases.tsv",
        "governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md",
        "governance/CR-INNER-CHAIN-CLOSURE-01.md", "governance/CR-CLOSURE-AMENDMENT-R15.tsv",
        "bundle/bundle.json", "bundle/dag.tsv", "bundle/discovery.json",
        "bundle/packs/01-intent-outcomes.md", "bundle/packs/02-domain-requirements.md",
        "bundle/packs/03-architecture-contracts.md", "bundle/packs/04-implementation-verification.md",
        "blueprint/01-intent-outcomes.md", "blueprint/02-domain-requirements.md",
        "blueprint/03-architecture-contracts.md", "blueprint/04-implementation-verification.md",
    ]
    imm = manifest.get("immutable_r14_snapshot")
    if not isinstance(imm, dict):
        errors.append("IMMUTABLE_SNAPSHOT_MISSING")
        imm = {}
    imm_files = imm.get("files") if isinstance(imm.get("files"), dict) else {}
    baseline_commit = str(imm.get("baseline_commit") or "")
    if not imm.get("revision"):
        errors.append("IMMUTABLE_REVISION_MISSING")
    if not baseline_commit:
        errors.append("IMMUTABLE_BASELINE_COMMIT_MISSING")
    elif (ctx.aes / ".git").exists():
        ck = git(ctx.aes, "cat-file", "-e", f"{baseline_commit}^{{commit}}")
        if ck["returncode"] != 0:
            errors.append(f"IMMUTABLE_BASELINE_COMMIT_UNKNOWN:{baseline_commit}")
    else:
        errors.append("AES_GIT_REQUIRED_FOR_IMMUTABLE_SNAPSHOT_CHECK")

    # 1) Every actual file under AMBP/r14 must equal the baseline git object and
    # the manifest's immutable hash map must declare exactly that full file set.
    actual_r14 = {
        p.relative_to(r14).as_posix(): p for p in sorted(r14.rglob("*")) if p.is_file()
    } if r14.is_dir() else {}
    baseline_r14: dict[str, bytes] = {}
    if baseline_commit and (ctx.aes / ".git").exists():
        ls = subprocess.run(
            ["git", "-C", str(ctx.aes), "ls-tree", "-r", "--name-only", baseline_commit, "AMBP/r14"],
            capture_output=True, timeout=30,
        )
        if ls.returncode != 0:
            errors.append("R14_BASELINE_TREE_UNREADABLE")
        else:
            for line in ls.stdout.decode("utf-8", "replace").splitlines():
                relp = line.strip()
                if not relp.startswith("AMBP/r14/"):
                    continue
                rel = relp[len("AMBP/r14/"):]
                cp = subprocess.run(
                    ["git", "-C", str(ctx.aes), "show", f"{baseline_commit}:{relp}"],
                    capture_output=True, timeout=30,
                )
                if cp.returncode != 0:
                    errors.append(f"R14_BASELINE_OBJECT_MISSING:{rel}")
                else:
                    baseline_r14[rel] = cp.stdout
    if baseline_r14 and set(actual_r14) != set(baseline_r14):
        errors.append("R14_FILE_SET_MISMATCH")
    if baseline_r14 and set(imm_files) != set(baseline_r14):
        errors.append("IMMUTABLE_DECLARATION_SET_MISMATCH")
    for rel, path in sorted(actual_r14.items()):
        actual_hash = sha256_file(path)
        declared = str(imm_files.get(rel) or "")
        if not declared:
            errors.append(f"IMMUTABLE_SHA_UNDECLARED:{rel}")
        elif declared != actual_hash:
            errors.append(f"IMMUTABLE_SHA_MISMATCH:{rel}")
        if rel in baseline_r14 and sha256_bytes(baseline_r14[rel]) != actual_hash:
            errors.append(f"R14_CHANGED_FROM_BASELINE:{rel}")

    # 2) Every file under AMBP/r15 must be declared either as an active pair
    # (byte-identical root counterpart) or in r15_only (additive r15-only file).
    actual_r15 = {
        p.relative_to(mirror).as_posix(): p for p in sorted(mirror.rglob("*")) if p.is_file()
    } if mirror.is_dir() else {}
    active_pairs_raw = manifest.get("active_pairs")
    if not isinstance(active_pairs_raw, list):
        errors.append("ACTIVE_PAIRS_MISSING")
        active_pairs_raw = []
    active_by_rel: dict[str, dict] = {}
    for item in active_pairs_raw:
        if not isinstance(item, dict) or not item.get("rel"):
            errors.append("ACTIVE_PAIR_ENTRY_INVALID")
            continue
        rel = str(item["rel"])
        if rel in active_by_rel:
            errors.append(f"ACTIVE_PAIR_DUPLICATE:{rel}")
        active_by_rel[rel] = item
    r15_only_raw = manifest.get("r15_only") or []
    if not isinstance(r15_only_raw, list):
        errors.append("R15_ONLY_INVALID")
        r15_only_raw = []
    r15_only = {str(x) for x in r15_only_raw}
    if set(active_by_rel) & r15_only:
        errors.append("R15_ACTIVE_R15_ONLY_OVERLAP")
    undeclared = sorted(set(actual_r15) - set(active_by_rel) - r15_only)
    if undeclared:
        errors.append("R15_UNDECLARED_FILES:" + ",".join(undeclared))
    missing_active = sorted(set(required_active) - set(active_by_rel))
    if missing_active:
        errors.append("ACTIVE_REQUIRED_PAIR_MISSING:" + ",".join(missing_active))
    hashes = {}
    for rel in sorted(active_by_rel):
        a, b = root / rel, mirror / rel
        if not a.is_file() or not b.is_file():
            errors.append(f"ACTIVE_MISSING:{rel}:root={a.is_file()}:r15={b.is_file()}")
            continue
        ha, hb = sha256_file(a), sha256_file(b)
        hashes[rel] = {"root": ha, "r15": hb}
        if ha != hb:
            errors.append(f"ACTIVE_MISMATCH:{rel}")
        entry = active_by_rel[rel]
        if str(entry.get("root_sha256") or "") != ha:
            errors.append(f"ACTIVE_ROOT_SHA_UNDECLARED_MISMATCH:{rel}")
        if str(entry.get("mirror_sha256") or "") != hb:
            errors.append(f"ACTIVE_MIRROR_SHA_UNDECLARED_MISMATCH:{rel}")
    for rel in sorted(r15_only):
        if rel not in actual_r15:
            errors.append(f"R15_ONLY_FILE_MISSING:{rel}")

    # 3) Active root historical CR rows must be append-only relative to the
    # baseline commit (r15 may add rows but may not rewrite historical bytes).
    if baseline_commit and (ctx.aes / ".git").exists():
        for rel in ("governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md"):
            cp = subprocess.run(
                ["git", "-C", str(ctx.aes), "show", f"{baseline_commit}:AMBP/{rel}"],
                capture_output=True, timeout=30,
            )
            if cp.returncode != 0:
                errors.append(f"ACTIVE_CR_BASELINE_MISSING:{rel}")
                continue
            current = (root / rel).read_bytes() if (root / rel).is_file() else b""
            if not current.startswith(cp.stdout):
                errors.append(f"ACTIVE_CR_HISTORY_REWRITTEN:{rel}")
    return not errors, {
        "errors": sorted(set(errors)),
        "active_pairs": hashes,
        "immutable_r14_count": len(actual_r14),
        "manifest_immutable_count": len(imm_files),
        "r15_file_count": len(actual_r15),
        "r15_only": sorted(r15_only),
        "policy": manifest.get("policy"),
    }


def r13_ownership_boundary(ctx: Ctx) -> tuple[bool, dict]:
    path = ctx.aes / "AMBP" / "governance" / "OWNERSHIP-BOUNDARY.json"
    data = read_json(path)
    if not isinstance(data, dict):
        return False, {"error": "OWNERSHIP-BOUNDARY.json missing/invalid"}
    errors = []
    if data.get("kind") != "AMBP_OWNERSHIP_BOUNDARY":
        errors.append("KIND_INVALID")
    entries = data.get("entries")
    if not isinstance(entries, dict):
        errors.append("ENTRIES_INVALID")
        entries = {}
    allowed_decisions = {"KEEP_IN_AES", "MOVE_TO_CHILD", "SHARED_HARNESS_WITH_CONTRACT"}
    observed = {}
    for key in ("cee_v1", "jit_v1", "prefab_v1"):
        e = entries.get(key)
        if not isinstance(e, dict):
            errors.append(f"MISSING:{key}")
            continue
        observed[key] = e
        if not str(e.get("owner") or "").strip():
            errors.append(f"OWNER_MISSING:{key}")
        if str(e.get("decision") or "") not in allowed_decisions:
            errors.append(f"DECISION_INVALID:{key}")
        refs = e.get("consumer_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"CONSUMER_REFS_MISSING:{key}")
        else:
            for ref in refs:
                rel = str(ref)
                p1 = ctx.aes / rel
                p2 = ctx.workspace / rel
                if not p1.is_file() and not p2.is_file():
                    errors.append(f"CONSUMER_REF_MISSING:{key}:{rel}")
    return not errors, {"errors": errors, "entries": observed}


def _approved_github_remote(remote: str) -> bool:
    return bool(re.fullmatch(r"https://github\.com/shw097-team/AES(?:\.git)?/?", remote.strip()))


def _remote_refs(remote: str, patterns: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    """Observe remote refs without trusting a local JSON claim.

    In fixture self-test mode only, a local bare repo is read directly from its
    ref files (sandbox-safe).  Real post mode always invokes `git ls-remote`.
    """
    remote_path = Path(remote)
    raw: dict[str, str] = {}
    peeled: dict[str, str] = {}
    if fixture_mode() and remote_path.is_dir():
        packed: dict[str, str] = {}
        packed_file = remote_path / "packed-refs"
        if packed_file.is_file():
            for line in packed_file.read_text(encoding="utf-8", errors="replace").splitlines():
                if not line or line.startswith(("#", "^")):
                    continue
                parts = line.split()
                if len(parts) == 2:
                    packed[parts[1]] = parts[0]
        for ref in patterns:
            p = remote_path / Path(ref)
            if p.is_file():
                raw[ref] = p.read_text(encoding="utf-8").strip()
            elif ref in packed:
                raw[ref] = packed[ref]
        for ref, sha in raw.items():
            if ref.endswith("^{}"):
                peeled[ref[:-3]] = sha
            else:
                peeled.setdefault(ref, sha)
        return raw, peeled
    res = run_cmd(["git", "ls-remote", remote, *patterns], timeout=90)
    if res["returncode"] != 0:
        raise RuntimeError((res["stderr"] or "git ls-remote failed")[:400])
    for line in res["stdout"].splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        sha, ref = parts
        if ref.endswith("^{}"):
            peeled[ref[:-3]] = sha
        else:
            raw[ref] = sha
            peeled.setdefault(ref, sha)
    return raw, peeled


def _expected_child_remote(name: str, pins: dict[str, str]) -> tuple[str, list[str]]:
    if name == "AES-CKRS":
        return (
            "refs/heads/aes-series/aes-ckrs/main",
            [f"refs/tags/aes-ckrs/v{pins['ckrs']}"],
        )
    return (
        "refs/heads/aes-series/aes-pa-ases/main",
        [
            f"refs/tags/aes-pa-ases/blueprint-compiler-v{pins['pa-ases-blueprint-compiler']}",
            f"refs/tags/aes-pa-ases/fde-stack-v{pins['pa-ases-fde-stack']}",
        ],
    )


def _local_child_checks(ctx: Ctx, name: str, repo: Path, comp: dict,
                        receipt_path: Path, pins: dict[str, str]) -> tuple[list[str], dict]:
    errors: list[str] = []
    item: dict[str, Any] = {"repo": str(repo), "receipt": str(receipt_path)}
    if not (repo / ".git").exists():
        return [f"GIT_REPO_MISSING:{name}"], item
    status = git_text(repo, "status", "--porcelain=v1", "--untracked-files=all")
    head = git_text(repo, "rev-parse", "HEAD")
    tree = git_text(repo, "rev-parse", "HEAD^{tree}")
    item.update({"head": head, "tree": tree, "dirty": bool(status)})
    if status:
        errors.append(f"CHILD_DIRTY:{name}")
    if not str(comp.get("source_commit") or "") or head != str(comp.get("source_commit")):
        errors.append(f"LOCK_COMMIT_MISMATCH:{name}")
    if not str(comp.get("source_tree") or "") or tree != str(comp.get("source_tree")):
        errors.append(f"LOCK_TREE_MISMATCH:{name}")
    tags = [t.strip() for t in git_text(repo, "tag", "--points-at", "HEAD").splitlines() if t.strip()]
    item["tags_at_head"] = tags
    release_tag = str(comp.get("release_tag") or "")
    if not release_tag or release_tag not in tags:
        errors.append(f"RELEASE_TAG_NOT_AT_HEAD:{name}:{release_tag}")
    if name == "AES-CKRS" and f"v{pins['ckrs']}" not in tags:
        errors.append(f"CKRS_VERSION_TAG_NOT_AT_HEAD:{name}")
    if name == "AES-PA-ASES":
        for tag in (f"pa-ases-blueprint-compiler-v{pins['pa-ases-blueprint-compiler']}",
                    f"pa-ases-fde-stack-v{pins['pa-ases-fde-stack']}"):
            if tag not in tags:
                errors.append(f"PA_TAG_NOT_AT_HEAD:{tag}")
    receipt = read_json(receipt_path, {}) or {}
    item["receipt_release_tag"] = receipt.get("release_tag")
    if not receipt:
        errors.append(f"RECEIPT_MISSING:{name}")
        return errors, item
    src_commit = str(receipt.get("source_commit") or "")
    if not src_commit:
        errors.append(f"RECEIPT_SOURCE_COMMIT_MISSING:{name}")
    else:
        anc = git(repo, "merge-base", "--is-ancestor", src_commit, head)
        if anc["returncode"] != 0:
            errors.append(f"RECEIPT_COMMIT_NOT_ANCESTOR:{name}")
        else:
            cnt = git_text(repo, "rev-list", "--count", f"{src_commit}..HEAD")
            if not cnt.isdigit() or int(cnt) > 1:
                errors.append(f"RECEIPT_COMMIT_DISTANCE_INVALID:{name}:{cnt}")
            src_tree = git_text(repo, "rev-parse", f"{src_commit}^{{tree}}")
            if str(receipt.get("source_tree") or "") != src_tree:
                errors.append(f"RECEIPT_TREE_BINDING_MISMATCH:{name}")
    receipt_tag = str(receipt.get("release_tag") or "")
    if not receipt_tag or receipt_tag not in tags:
        errors.append(f"RECEIPT_TAG_MISMATCH:{name}")
    if name == "AES-CKRS":
        if str(receipt.get("plugin_tree_sha256") or "") != str(comp.get("plugin_tree_sha256") or ""):
            errors.append("RECEIPT_TREE_MISMATCH:AES-CKRS")
        zpath = ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-skills-plugin.zip"
        zsha = sha256_file(zpath) if zpath.is_file() else ""
        if not zsha or str((receipt.get("release_artifact") or {}).get("sha256") or "") != zsha:
            errors.append("RECEIPT_ZIP_MISMATCH:AES-CKRS")
    else:
        if str(receipt.get("runtime_payload_sha256") or "") != str(comp.get("runtime_payload_sha256") or ""):
            errors.append("RECEIPT_RUNTIME_MISMATCH:AES-PA-ASES")
        plugins = receipt.get("plugins") if isinstance(receipt.get("plugins"), dict) else {}
        locked_zips = comp.get("plugin_zip_sha256") or {}
        for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
            ent = plugins.get(pid) if isinstance(plugins.get(pid), dict) else {}
            if str(ent.get("version") or "") != pins[pid]:
                errors.append(f"RECEIPT_PLUGIN_VERSION_MISMATCH:{pid}")
            if str(ent.get("zip_sha256") or "") != str(locked_zips.get(f"{pid}.zip") or ""):
                errors.append(f"RECEIPT_PLUGIN_ZIP_MISMATCH:{pid}")
    return errors, item


def _readback_state(ctx: Ctx) -> tuple[str, dict]:
    path = ctx.aes / "evidence" / "v1" / "delivery" / "remote-readback.json"
    if not path.is_file():
        return "ABSENT", {}
    data = read_json(path, {}) or {}
    status = str(data.get("status") or "")
    if status == "HOLD_NO_RELEASE" and data.get("claimed_published") is False:
        return "HOLD_NO_RELEASE", data
    if status in ("PUBLISHED_AND_READBACK", "PUBLISHED") and data.get("claimed_published") is True:
        return "PUBLISHED", data
    return "UNKNOWN", data


def _publication_claim_present(ctx: Ctx) -> bool:
    p = ctx.aes / "evidence" / "r15" / "remote" / "publication.json"
    if not p.is_file():
        return False
    data = read_json(p, {}) or {}
    status = str(data.get("status") or "")
    return (data.get("claimed_published") is True
            or status in ("PUBLISHED", "PUBLISHED_AND_READBACK")
            or bool(data.get("assets")))


def r14_child_remote_bloodline(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    lock = ctx.lock()
    comps = lock.get("components") or {}
    errors: list[str] = []
    details: dict[str, Any] = {}
    checks = [
        ("AES-CKRS", ctx.source_workspace / "AES-CKRS", comps.get("AES-CKRS") or {},
         ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-release-receipt.json"),
        ("AES-PA-ASES", ctx.source_workspace / "AES-PA-ASES", comps.get("AES-PA-ASES") or {},
         ctx.pa / "delivery" / "evidence" / "v1-owner-runtime-2026-12-24" / "release-receipt.json"),
    ]
    grant_status, grant_data, grant_errors = release_grant_state(ctx)
    if grant_status == "INVALID":
        errors.extend(grant_errors)
    for name, repo, comp, receipt_path in checks:
        item_errors, item = _local_child_checks(ctx, name, repo, comp, receipt_path, pins)
        errors.extend(item_errors)
        details[name] = item
        if grant_status != "GRANTED":
            continue
        origin = git_text(repo, "remote", "get-url", "origin")
        item["origin"] = origin
        if not origin:
            errors.append(f"REMOTE_MISSING:{name}")
            continue
        if fixture_mode():
            if not Path(origin).is_dir():
                errors.append(f"FIXTURE_REMOTE_NOT_FOUND:{name}")
                continue
        elif not _approved_github_remote(origin):
            errors.append(f"LOCAL_OR_UNAPPROVED_REMOTE:{name}:{origin}")
            continue
        branch_ref, tag_refs = _expected_child_remote(name, pins)
        try:
            raw, peeled = _remote_refs(origin, [branch_ref, *tag_refs, *[t + "^{}" for t in tag_refs]])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"REMOTE_LS_FAILED:{name}:{exc}")
            continue
        head = git_text(repo, "rev-parse", "HEAD")
        item["remote_branch_ref"] = branch_ref
        item["remote_branch_actual"] = raw.get(branch_ref)
        if raw.get(branch_ref) != head:
            errors.append(f"REMOTE_BRANCH_MISMATCH:{name}:{branch_ref}")
        observed_tags = {}
        for tref in tag_refs:
            actual = peeled.get(tref) or raw.get(tref)
            observed_tags[tref] = {"ref": raw.get(tref), "commit": actual}
            if not raw.get(tref) or actual != head:
                errors.append(f"REMOTE_TAG_MISMATCH:{name}:{tref}")
        item["remote_tags_actual"] = observed_tags
    if grant_status != "GRANTED":
        rb_state, _rb = _readback_state(ctx)
        if rb_state not in ("ABSENT", "HOLD_NO_RELEASE"):
            errors.append("REMOTE_PUBLICATION_CLAIMED_WITHOUT_GRANT")
        if _publication_claim_present(ctx):
            errors.append("HOLD_PUBLICATION_CLAIM_PRESENT")
        return not errors, {
            "errors": sorted(set(errors)),
            "repos": details,
            "conditional_status": "HOLD_NO_RELEASE",
            "release_grant": grant_status,
        }
    return not errors, {
        "errors": sorted(set(errors)),
        "repos": details,
        "conditional_status": "PUBLISHED_AND_READBACK",
        "release_grant": "GRANTED",
        "grant_id": grant_data.get("grant_id"),
    }


def _fixture_asset_hashes(remote: str, required: list[str]) -> dict[str, dict]:
    store = Path(remote + ".assets")
    out: dict[str, dict] = {}
    for name in required:
        p = store / name
        if not p.is_file():
            raise FileNotFoundError(f"fixture asset missing: {name}")
        data = p.read_bytes()
        out[name] = {"bytes": len(data), "sha256": sha256_bytes(data)}
    return out


def _github_asset_hashes(remote: str, tag: str, required: list[str], scratch: Path) -> dict[str, dict]:
    m = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?", remote.strip())
    if not m:
        raise ValueError(f"unsupported remote: {remote}")
    owner, repo = m.group(1), m.group(2)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "aes-remediation-harness",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    api = f"https://api.github.com/repos/{owner}/{repo}/releases/tags/{urllib.parse.quote(tag, safe='')}"
    req = urllib.request.Request(api, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        release = json.loads(resp.read().decode("utf-8"))
    assets = {str(a.get("name") or ""): a for a in release.get("assets", []) if isinstance(a, dict)}
    out: dict[str, dict] = {}
    dldir = scratch / "r15_assets"
    dldir.mkdir(parents=True, exist_ok=True)
    for name in required:
        meta = assets.get(name)
        if not meta:
            raise FileNotFoundError(f"GitHub release asset missing: {name}")
        url = meta.get("browser_download_url") or meta.get("url")
        if not url:
            raise RuntimeError(f"GitHub asset download URL missing: {name}")
        rheaders = dict(headers)
        rheaders["Accept"] = "application/octet-stream"
        rq = urllib.request.Request(url, headers=rheaders)
        with urllib.request.urlopen(rq, timeout=120) as resp:
            data = resp.read()
        out[name] = {"bytes": len(data), "sha256": sha256_bytes(data)}
        (dldir / name).write_bytes(data)
    return out


def r15_aes_remote_readback(ctx: Ctx) -> tuple[bool, dict]:
    actual_subject, _subject_manifest, subject_errors = current_subject_binding(ctx)
    oracle_sha = sha256_file(ctx.oracle_path)
    exact_sha = sha256_file(ctx.exact_set_path)
    path = ctx.aes / "evidence" / "v1" / "delivery" / "remote-readback.json"
    data = read_json(path)
    grant_status, grant_data, grant_errors = release_grant_state(ctx)
    errors: list[str] = list(subject_errors)
    if grant_status == "INVALID":
        return False, {"errors": grant_errors, "release_grant": "INVALID"}
    if not isinstance(data, dict):
        return False, {"errors": ["REMOTE_READBACK_MISSING_OR_INVALID"], "release_grant": grant_status}
    digest = str(data.get("receipt_digest") or "")
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    if not digest or digest != sha256_json(body):
        errors.append("RECEIPT_DIGEST_MISMATCH")
    if data.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CLAIM_CEILING_MISMATCH")
    if data.get("host_authenticity_verified") is not False:
        errors.append("HOST_ATTESTATION_UPGRADED")
    if str(data.get("subject_tree_digest") or "") != actual_subject:
        errors.append("SUBJECT_DIGEST_MISMATCH")
    if str(data.get("oracle_sha256") or "") != oracle_sha:
        errors.append("ORACLE_SHA_MISMATCH")
    if str(data.get("exact_set_sha256") or "") != exact_sha:
        errors.append("EXACT_SET_SHA_MISMATCH")

    if grant_status != "GRANTED":
        if data.get("status") != "HOLD_NO_RELEASE":
            errors.append("HOLD_STATUS_MISSING")
        if data.get("claimed_published") is not False:
            errors.append("HOLD_CLAIMS_PUBLISHED")
        if data.get("assets"):
            errors.append("HOLD_HAS_PUBLISHED_ASSETS")
        for fld in ("remote_main_sha", "tag_ref_sha", "tag_target_commit"):
            if data.get(fld):
                errors.append(f"HOLD_HAS_{fld.upper()}")
        if _publication_claim_present(ctx):
            errors.append("HOLD_PUBLICATION_CLAIM_PRESENT")
        return not errors, {
            "errors": sorted(set(errors)),
            "conditional_status": "HOLD_NO_RELEASE",
            "release_grant": grant_status,
            "path": str(path),
        }

    if data.get("status") not in ("PUBLISHED_AND_READBACK", "PUBLISHED"):
        errors.append("PUBLISHED_STATUS_MISSING")
    if data.get("claimed_published") is not True:
        errors.append("PUBLISHED_FLAG_NOT_TRUE")
    required_fields = ("remote", "branch", "tag", "remote_main_sha", "tag_ref_sha",
                       "tag_target_commit", "assets")
    for field in required_fields:
        if not data.get(field):
            errors.append(f"FIELD_MISSING:{field}")
    assets = data.get("assets") if isinstance(data.get("assets"), list) else []
    names = [str(a.get("name") or "") for a in assets if isinstance(a, dict)]
    if len(names) != len(set(names)) or len(names) < 4:
        errors.append("ASSET_SET_INVALID")
    pins = ctx.version_pins()
    required_asset_names = {
        f"aes-{pins['aes']}-plugin.zip",
        f"ckrs-{pins['ckrs']}-skills-plugin.zip",
        f"pa-ases-blueprint-compiler-{pins['pa-ases-blueprint-compiler']}.zip",
        f"pa-ases-fde-stack-{pins['pa-ases-fde-stack']}.zip",
    }
    missing_assets = sorted(required_asset_names - set(names))
    if missing_assets:
        errors.append("REQUIRED_ASSETS_MISSING:" + ",".join(missing_assets))
    local_map = {
        f"aes-{pins['aes']}-plugin.zip": ctx.aes / "release" / f"aes-{pins['aes']}-plugin.zip",
        f"ckrs-{pins['ckrs']}-skills-plugin.zip": ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-skills-plugin.zip",
        f"pa-ases-blueprint-compiler-{pins['pa-ases-blueprint-compiler']}.zip": ctx.pa / "plugin-dist" / "pa-ases-blueprint-compiler.zip",
        f"pa-ases-fde-stack-{pins['pa-ases-fde-stack']}.zip": ctx.pa / "plugin-dist" / "pa-ases-fde-stack.zip",
    }
    remote = str(data.get("remote") or "")
    if fixture_mode():
        rp = Path(remote)
        if not rp.is_absolute():
            rp = (ctx.source_workspace / rp).resolve()
        remote = str(rp)
        if not Path(remote).is_dir():
            errors.append("FIXTURE_REMOTE_NOT_FOUND")
    elif not _approved_github_remote(remote):
        errors.append(f"LOCAL_OR_UNAPPROVED_REMOTE:{remote}")
    if errors:
        return False, {"errors": sorted(set(errors)), "release_grant": "GRANTED"}
    branch = str(data.get("branch") or "")
    tag = str(data.get("tag") or "")
    branch_ref = f"refs/heads/{branch}"
    tag_ref = f"refs/tags/{tag}"
    try:
        raw, peeled = _remote_refs(remote, [branch_ref, tag_ref, tag_ref + "^{}"])
        actual_branch = raw.get(branch_ref)
        actual_tag_ref = raw.get(tag_ref)
        actual_tag_commit = peeled.get(tag_ref)
        if not actual_branch or not actual_tag_ref or not actual_tag_commit:
            raise RuntimeError("required remote branch/tag refs not found")
    except Exception as exc:  # noqa: BLE001
        return False, {"errors": [f"REMOTE_LS_OR_REF_FAILED:{exc}"], "release_grant": "GRANTED"}
    repo = ctx.source_workspace / "AES"
    local_head = git_text(repo, "rev-parse", "HEAD")
    local_tag_commit = git_text(repo, "rev-parse", f"{tag}^{{commit}}")
    if not local_head or not local_tag_commit:
        errors.append("LOCAL_AES_HEAD_OR_TAG_MISSING")
    if str(data.get("tag_target_commit") or "") != local_tag_commit:
        errors.append("LOCAL_TAG_TARGET_MISMATCH")
    if actual_tag_commit != local_tag_commit:
        errors.append("REMOTE_TAG_COMMIT_MISMATCH")
    if str(data.get("tag_ref_sha") or "") != actual_tag_ref:
        errors.append("REMOTE_TAG_REF_SHA_MISMATCH")
    if actual_branch not in {local_head, str(data.get("remote_main_sha") or "")}:
        errors.append("REMOTE_MAIN_STALE")
    if str(data.get("remote_main_sha") or "") not in {local_head, local_tag_commit}:
        errors.append("RECEIPT_MAIN_UNKNOWN_COMMIT")
    store_hashes: dict[str, dict] = {}
    if not errors:
        try:
            if fixture_mode():
                store_hashes = _fixture_asset_hashes(remote, sorted(required_asset_names))
            else:
                store_hashes = _github_asset_hashes(remote, tag, sorted(required_asset_names), ctx.scratch)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"ASSET_READBACK_FAILED:{type(exc).__name__}:{exc}")
    for a in assets:
        if not isinstance(a, dict):
            errors.append("ASSET_ENTRY_INVALID")
            continue
        nm = str(a.get("name") or "")
        local = local_map.get(nm)
        actual = store_hashes.get(nm)
        if not local or not local.is_file():
            errors.append(f"LOCAL_ASSET_MISSING:{nm}")
            continue
        want_sha = sha256_file(local)
        want_bytes = local.stat().st_size
        if a.get("status") not in (200, 201):
            errors.append(f"ASSET_STATUS:{nm}")
        if nm in required_asset_names and not actual:
            errors.append(f"REMOTE_ASSET_UNVERIFIED:{nm}")
            continue
        if actual:
            if actual["sha256"] != want_sha:
                errors.append(f"REMOTE_ASSET_SHA_MISMATCH:{nm}")
            if actual["bytes"] != want_bytes:
                errors.append(f"REMOTE_ASSET_BYTES_MISMATCH:{nm}")
            if str(a.get("sha256") or "") != actual["sha256"]:
                errors.append(f"RECEIPT_ASSET_SHA_MISMATCH:{nm}")
            if a.get("bytes") is not None and int(a.get("bytes")) != actual["bytes"]:
                errors.append(f"RECEIPT_ASSET_BYTES_MISMATCH:{nm}")
    return not errors, {
        "errors": sorted(set(errors)),
        "conditional_status": "PUBLISHED_AND_READBACK",
        "release_grant": "GRANTED",
        "grant_id": grant_data.get("grant_id"),
        "observed_remote": {
            "branch_ref": branch_ref, "branch_sha": actual_branch,
            "tag_ref": tag_ref, "tag_ref_sha": actual_tag_ref,
            "tag_commit": actual_tag_commit,
        },
        "observed_assets": store_hashes,
    }


def r16_release_docs(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    errors: list[str] = []
    hashes: dict[str, str] = {}
    groups = {
        "aes": (ctx.aes, ["README.md", f"RELEASE-v{pins['aes']}.md", "HANDOFF.md", "CLOSEOUT.md"]),
        "ambp": (ctx.aes / "AMBP", ["README.md", "r15/README.md"]),
        "ckrs": (ctx.ckrs, ["README.md", "AGENTS.md", "RELEASE-STATUS.md", "VERSION.json"]),
        "pa": (ctx.pa, ["README.md", "AGENTS.md", "QUALIFICATION-STATUS.md"]),
    }
    texts: dict[str, str] = {}
    for group, (base, rels) in groups.items():
        chunk = []
        for rel in rels:
            p = base / rel
            key = f"{group}:{rel}"
            if not p.is_file():
                errors.append(f"DOC_MISSING:{key}")
                continue
            hashes[key] = sha256_file(p)
            chunk.append(p.read_text(encoding="utf-8", errors="replace"))
        texts[group] = "\n".join(chunk)
    low = {k: v.lower() for k, v in texts.items()}
    for ver in (pins["aes"], pins["ckrs"], pins["pa-ases-blueprint-compiler"], pins["pa-ases-fde-stack"]):
        if ver not in texts["aes"]:
            errors.append(f"AES_DOC_VERSION_MISSING:{ver}")
    aes_low = low["aes"]
    if not any(tok in aes_low for tok in ("src/pa_ases", "plugin runtime", "runtime.json", "runtime payload")):
        errors.append("DOC_PA_RUNTIME_PACKAGING_MISSING")
    if not ("child_runtime" in aes_low and ("cache" in aes_low or "stale" in aes_low) and "pin" in aes_low):
        errors.append("DOC_CACHE_PIN_MISSING")
    if not (pins["ckrs"] in texts["ckrs"] and "knowledge_v1" in texts["ckrs"] and "production" in low["ckrs"]):
        errors.append("CKRS_DOC_SEMANTICS_MISSING")
    if not (pins["pa-ases-blueprint-compiler"] in texts["pa"]
            and pins["pa-ases-fde-stack"] in texts["pa"]
            and "production" in low["pa"]
            and any(tok in low["pa"] for tok in ("src/pa_ases", "v1 module", "v1 runtime", "runtime"))):
        errors.append("PA_DOC_SEMANTICS_MISSING")
    if not ("r15" in low["ambp"] and "r14" in low["ambp"]
            and any(tok in low["ambp"] for tok in ("immutable", "snapshot", "不可變"))):
        errors.append("AMBP_DOC_MIRROR_POLICY_MISSING")
    version_json = read_json(ctx.ckrs / "VERSION.json", {}) or {}
    if str(version_json.get("version") or "") != pins["ckrs"]:
        errors.append("CKRS_VERSION_JSON_MISMATCH")
    release = ctx.aes / f"RELEASE-v{pins['aes']}.md"
    if release.is_file():
        text = release.read_text(encoding="utf-8", errors="replace")
        if re.search(r"新增\s*runtime（v1 modules）[^\n]*(knowledge_v1|oirp_v1|compiler_v1|sbb_v1|fde_v1|delivery_v1)", text):
            errors.append("STALE_S0_RUNTIME_CLAIM")
    return not errors, {"errors": sorted(set(errors)), "hashes": hashes}


def r17_release_tests(ctx: Ctx) -> tuple[bool, dict]:
    errors: list[str] = []
    aes_dir, aes_src, aes_errors = valid_aes_cache(ctx)
    if aes_errors:
        errors.extend(f"INSTALLED_AES_CACHE:{e}" for e in aes_errors)
    test_root = ctx.aes / "v1" / "tests"
    all_tests = sorted(test_root.glob("test_*.py")) if test_root.is_dir() else []
    categories = {
        "installed_nonworkspace": re.compile(r"(installed|non_workspace|nonworkspace)", re.I),
        "stale_cache": re.compile(r"stale.*cache|cache.*stale", re.I),
        "metadata_only": re.compile(r"metadata.*only|metadata_only", re.I),
        "missing_pa": re.compile(r"missing.*pa|missing_pa", re.I),
    }
    candidates: list[Path] = []
    cat_hits: dict[str, list[str]] = {k: [] for k in categories}
    for p in all_tests:
        try:
            tree = ast.parse(p.read_text(encoding="utf-8-sig"), filename=str(p))
        except Exception:
            continue
        matched_any = False
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                for cname, rx in categories.items():
                    if rx.search(node.name):
                        cat_hits[cname].append(node.name)
                        matched_any = True
        if matched_any:
            candidates.append(p)
    for cname, hits in cat_hits.items():
        if not hits:
            errors.append(f"TEST_CATEGORY_MISSING:{cname}")
    if not candidates:
        errors.append("NO_MATCHING_TESTS")
    clean_home = ctx.scratch / "r17_clean_home"
    clean_cwd = ctx.scratch / "r17_clean_cwd"
    if clean_home.exists():
        shutil.rmtree(clean_home)
    if clean_cwd.exists():
        shutil.rmtree(clean_cwd)
    clean_home.mkdir(parents=True, exist_ok=True)
    clean_cwd.mkdir(parents=True, exist_ok=True)
    staged, stage_errors = stage_installed_cache(ctx, clean_home)
    errors.extend(stage_errors)
    observed: dict[str, Any] = {
        "errors": errors,
        "candidates": [str(p) for p in candidates],
        "category_function_hits": cat_hits,
        "staged": {k: str(v) for k, v in staged.items()},
        "fixture_mode": fixture_mode(),
    }
    if errors:
        return False, observed
    installed_paths: list[Path] = []
    staged_aes = staged_aes_src(staged)
    if staged_aes:
        installed_paths.append(staged_aes)
    pa_comp = staged.get("pa-ases-blueprint-compiler")
    if pa_comp:
        rt, _pkg = pa_runtime_dir(pa_comp)
        if rt:
            installed_paths.append(rt)
    pa_fde = staged.get("pa-ases-fde-stack")
    if pa_fde:
        rt, _pkg = pa_runtime_dir(pa_fde)
        if rt:
            installed_paths.append(rt)
    ck = staged.get("ckrs")
    if ck:
        installed_paths.append(ck / "scripts")
    # Never pass a workspace path to pytest.
    for p in installed_paths:
        try:
            p.resolve().relative_to(ctx.workspace.resolve())
            errors.append(f"PYTEST_PATH_UNDER_WORKSPACE:{p}")
        except ValueError:
            pass
    if errors:
        observed["errors"] = sorted(set(errors))
        return False, observed
    junit = ctx.scratch / "r17_junit.xml"
    env = subprocess_env(ctx, home=clean_home, pythonpaths=installed_paths)
    argv = [
        sys.executable, "-B", "-m", "pytest", "-v",
        "--import-mode=importlib", "-p", "no:cacheprovider",
        f"--junitxml={junit}", *[str(p) for p in candidates],
    ]
    run = run_cmd(argv, cwd=clean_cwd, env=env, timeout=180)
    observed["pytest"] = run
    observed["pythonpaths"] = [str(p) for p in installed_paths]
    observed["cwd"] = str(clean_cwd)
    observed["home"] = str(clean_home)
    if run["returncode"] != 0:
        errors.append("PYTEST_FAILED")
    if not junit.is_file():
        errors.append("JUNIT_MISSING")
        observed["errors"] = sorted(set(errors))
        return False, observed
    try:
        root = ET.parse(junit).getroot()
        cases = list(root.iter("testcase"))
        failures = sum(1 for c in cases if c.find("failure") is not None)
        errs = sum(1 for c in cases if c.find("error") is not None)
        skips = sum(1 for c in cases if c.find("skipped") is not None)
        passed_names = []
        for c in cases:
            if c.find("failure") is None and c.find("error") is None and c.find("skipped") is None:
                passed_names.append(str(c.attrib.get("name") or ""))
        observed["junit"] = {
            "total": len(cases), "failures": failures, "errors": errs,
            "skipped": skips, "passed_names": passed_names,
        }
        if not cases or failures or errs or skips:
            errors.append(f"PYTEST_RESULT_INVALID:t={len(cases)},f={failures},e={errs},s={skips}")
        if len(passed_names) < 4:
            errors.append("PYTEST_PASSED_LT_4")
        for cname, rx in categories.items():
            if not any(rx.search(n) for n in passed_names):
                errors.append(f"PASSED_TEST_CATEGORY_MISSING:{cname}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"JUNIT_PARSE_ERROR:{type(exc).__name__}")
    observed["errors"] = sorted(set(errors))
    return not errors, observed


def r18_exact_set_integrity(ctx: Ctx) -> tuple[bool, dict]:
    # The CLI validates globally before running cases; re-validate here for an
    # explicit observed record in the report.
    try:
        validate_exact_set(ctx.oracle_path, ctx.exact_set_path, set(CHECKS))
        ok = True
        err = None
    except ConfigError as exc:
        ok = False
        err = str(exc)
    return ok, {
        "oracle": str(ctx.oracle_path),
        "oracle_sha256": sha256_file(ctx.oracle_path) if ctx.oracle_path.is_file() else "",
        "exact_set": str(ctx.exact_set_path),
        "exact_set_sha256": sha256_file(ctx.exact_set_path) if ctx.exact_set_path.is_file() else "",
        "case_count": len(CHECKS),
        "error": err,
    }


def r19_pa_assure_binding(ctx: Ctx) -> tuple[bool, dict]:
    pa_src, label = pa_package_for_check(ctx)
    if not pa_src or not (pa_src / "pa_ases" / "assure.py").is_file():
        return False, {"error": f"PA assure.py unavailable: {label}"}
    oracle = ctx.load_oracle()
    ids = [str(c.get("id")) for c in oracle.get("cases", []) if isinstance(c, dict)]
    oracle_map = {str(c.get("id")): str(c.get("expected") or "")
                  for c in oracle.get("cases", []) if isinstance(c, dict)}
    actual_subject, _subject_manifest, subject_errors = current_subject_binding(ctx)
    receipt_src = ctx.aes / "evidence" / "remediation" / "receipt.json"
    raw_dir = ctx.aes / "evidence" / "remediation" / "raw"
    if subject_errors:
        return False, {"error": "SUBJECT_BINDING_INVALID", "errors": subject_errors}
    if not receipt_src.is_file():
        return False, {"error": "actual remediation receipt missing"}
    root = ctx.scratch / "r19"
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    receipt_obj = read_json(receipt_src)
    if not isinstance(receipt_obj, dict):
        return False, {"error": "actual remediation receipt invalid"}
    tampered = json.loads(canonical_json(receipt_obj))
    tampered["scope"] = "R19-TAMPERED"
    tampered_path = root / "receipt-tampered.json"
    tampered_path.write_text(canonical_json(tampered), encoding="utf-8")
    oracle_path = root / "oracle.json"
    oracle_path.write_text(json.dumps(oracle_map, ensure_ascii=False), encoding="utf-8")
    ids_path = root / "ids.json"
    ids_path.write_text(json.dumps(ids, ensure_ascii=False), encoding="utf-8")
    code = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from pa_ases.assure import consume
receipt = Path(sys.argv[2])
tampered = Path(sys.argv[3])
raw_root = Path(sys.argv[4])
oracle = json.loads(Path(sys.argv[5]).read_text(encoding="utf-8"))
expected = json.loads(Path(sys.argv[6]).read_text(encoding="utf-8"))
subject = sys.argv[7]
good = consume(receipt, expected_exact=expected, expected_subject_digest=subject,
               oracle=oracle, raw_root=raw_root, expected_scope="remediation-post")
bad = consume(tampered, expected_exact=expected, expected_subject_digest=subject,
              oracle=oracle, raw_root=raw_root, expected_scope="remediation-post")
print(json.dumps({
    "ok": good.get("ok") is True and good.get("verdict") == "ACCEPTED"
          and bad.get("ok") is False and "RECEIPT_TAMPER" in (bad.get("problems") or []),
    "good": good, "bad": bad,
}, ensure_ascii=False))
"""
    probe = write_probe(ctx, "r19_consume_probe", code)
    env = subprocess_env(ctx, pythonpaths=[pa_src])
    res = run_cmd([
        sys.executable, "-B", str(probe), str(pa_src), str(receipt_src),
        str(tampered_path), str(receipt_src.parent), str(oracle_path), str(ids_path), actual_subject,
    ], cwd=ctx.scratch, env=env, timeout=60)
    observed: dict[str, Any] = {
        "source": str(pa_src), "label": label, "probe": res,
        "expected_case_count": len(ids), "subject_tree_digest": actual_subject,
    }
    ok = False
    if res["returncode"] == 0 and res["stdout"].strip():
        try:
            parsed = json.loads(res["stdout"].strip().splitlines()[-1])
            observed["parsed"] = parsed
            ok = parsed.get("ok") is True
        except Exception:
            pass
    return ok, observed


def r20_bundle_contract(ctx: Ctx) -> tuple[bool, dict]:
    bundle_dir = ctx.aes / "AMBP" / "bundle"
    bundle_path = bundle_dir / "bundle.json"
    bundle = read_json(bundle_path)
    if not isinstance(bundle, dict):
        return False, {"error": "bundle.json missing/invalid"}
    errors: list[str] = []
    files = bundle.get("files") if isinstance(bundle.get("files"), list) else []
    roles = {str(f.get("role") or ""): f for f in files if isinstance(f, dict)}
    expected_roles = {"pack01", "pack02", "pack03", "pack04", "dag", "discovery"}
    if set(roles) != expected_roles or len(files) != 6:
        errors.append("MEMBER_SET_NOT_EXACT_6")
    for f in files:
        if not isinstance(f, dict):
            errors.append("MEMBER_INVALID")
            continue
        p = bundle_dir / str(f.get("path") or "")
        if not p.is_file():
            errors.append(f"MEMBER_MISSING:{f.get('path')}")
        elif sha256_file(p) != str(f.get("sha256") or ""):
            errors.append(f"MEMBER_SHA_MISMATCH:{f.get('path')}")
    body_content = {k: v for k, v in bundle.items() if k not in {"bundle_digest", "content_digest", "created_at"}}
    if bundle.get("content_digest") != sha256_json(body_content):
        errors.append("CONTENT_DIGEST_MISMATCH")
    body_bundle = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    if bundle.get("bundle_digest") != sha256_json(body_bundle):
        errors.append("BUNDLE_DIGEST_MISMATCH")
    dag_bundle = bundle_dir / "dag.tsv"
    dag_root = ctx.aes / "AMBP" / "dag.tsv"
    if dag_bundle.is_file() and dag_root.is_file() and sha256_file(dag_bundle) != sha256_file(dag_root):
        errors.append("BUNDLE_DAG_NOT_MIRRORED")
    pa_src, label = pa_package_for_check(ctx)
    cli = {"returncode": None, "stdout": "", "stderr": ""}
    if not pa_src:
        errors.append(f"PA_SOURCE_MISSING:{label}")
    else:
        env = subprocess_env(ctx, pythonpaths=[pa_src])
        cli = run_cmd([sys.executable, "-B", "-m", "pa_ases", "bundle-info", "--bundle", str(bundle_dir)],
                      cwd=ctx.scratch, env=env, timeout=60)
        if cli["returncode"] != 0:
            errors.append("BUNDLE_INFO_CLI_FAILED")
        else:
            try:
                out = json.loads(cli["stdout"])
                if str(out.get("bundle_digest") or "") != str(bundle.get("bundle_digest") or ""):
                    errors.append("BUNDLE_INFO_DIGEST_MISMATCH")
                if int(out.get("file_count") or 0) != 6:
                    errors.append("BUNDLE_INFO_FILE_COUNT")
            except Exception:
                errors.append("BUNDLE_INFO_JSON_INVALID")
    return not errors, {"errors": sorted(set(errors)), "bundle_digest": bundle.get("bundle_digest"), "cli": cli}


def _validate_remediation_receipt(ctx: Ctx) -> tuple[list[str], dict]:
    errors: list[str] = []
    actual_subject, subject_manifest, subject_errors = current_subject_binding(ctx)
    errors.extend(f"SUBJECT:{e}" for e in subject_errors)
    path = ctx.aes / "evidence" / "remediation" / "receipt.json"
    out_dir = path.parent
    raw_dir = out_dir / "raw"
    data = read_json(path)
    if not isinstance(data, dict):
        return errors + ["REMEDIATION_RECEIPT_MISSING_OR_INVALID"], {"path": str(path)}
    oracle = ctx.load_oracle()
    ids = [str(c.get("id")) for c in oracle.get("cases", []) if isinstance(c, dict)]
    expected_map = {str(c.get("id")): str(c.get("expected") or "")
                    for c in oracle.get("cases", []) if isinstance(c, dict)}
    digest = str(data.get("receipt_digest") or "")
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    if not digest or digest != sha256_json(body):
        errors.append("RECEIPT_DIGEST_MISMATCH")
    if data.get("kind") != "PAASES_ASSURANCE_RECORD":
        errors.append("KIND_MISMATCH")
    if data.get("generator") != "pa_ases.assure.run_exact_set":
        errors.append("GENERATOR_MISMATCH")
    if data.get("verdict") != "PASS":
        errors.append("VERDICT_NOT_PASS")
    if data.get("failures"):
        errors.append("FAILURES_NOT_EMPTY")
    if data.get("problems"):
        errors.append("PROBLEMS_NOT_EMPTY")
    if data.get("subject_tree_checked") is not True:
        errors.append("SUBJECT_TREE_UNCHECKED")
    if data.get("product_claim") is not None:
        errors.append("PRODUCT_CLAIM_NOT_NULL")
    if data.get("scope") != "remediation-post":
        errors.append("SCOPE_MISMATCH")
    if data.get("subject") != "aes-r15-remediation":
        errors.append("SUBJECT_LABEL_MISMATCH")
    if not str(data.get("run_id") or "").strip():
        errors.append("RUN_ID_MISSING")
    if data.get("subject_tree_digest") != actual_subject:
        errors.append("SUBJECT_DIGEST_MISMATCH")
    exact = [str(x) for x in (data.get("exact_set") or [])]
    if exact != ids:
        errors.append("EXACT_SET_MISMATCH")
    cases = data.get("cases") if isinstance(data.get("cases"), list) else []
    cids = [str(c.get("case_id")) for c in cases if isinstance(c, dict)]
    if cids != ids or len(cases) != len(ids):
        errors.append("CASES_EXACT_SET_MISMATCH")
    if not raw_dir.is_dir():
        errors.append("RAW_DIR_MISSING")
    for case in cases:
        if not isinstance(case, dict):
            errors.append("CASE_INVALID")
            continue
        cid = str(case.get("case_id") or "")
        if case.get("exit") != 0:
            errors.append(f"CASE_EXIT_NONZERO:{cid}")
        if case.get("expected") != expected_map.get(cid):
            errors.append(f"CASE_EXPECTED_MISMATCH:{cid}")
        obs = case.get("observed")
        if not isinstance(obs, dict):
            errors.append(f"CASE_OBSERVED_INVALID:{cid}")
            obs = {}
        if obs.get("skipped"):
            errors.append(f"CASE_SKIPPED:{cid}")
        if obs.get("expected_echo_only"):
            errors.append(f"CASE_ECHO_ONLY:{cid}")
        if case.get("subject_digest") != actual_subject:
            errors.append(f"CASE_SUBJECT_MISMATCH:{cid}")
        if case.get("scope") != "remediation-post" or case.get("subject") != "aes-r15-remediation":
            errors.append(f"CASE_SCOPE_MISMATCH:{cid}")
        raw_ref = case.get("raw_ref")
        if not raw_ref:
            errors.append(f"CASE_RAW_REF_MISSING:{cid}")
            continue
        raw_path = (out_dir / str(raw_ref)).resolve()
        try:
            raw_path.relative_to(out_dir.resolve())
        except Exception:
            errors.append(f"CASE_RAW_PATH_ESCAPE:{cid}")
            continue
        if not raw_path.is_file():
            errors.append(f"CASE_RAW_MISSING:{cid}")
            continue
        if sha256_file(raw_path) != str(case.get("raw_sha256") or ""):
            errors.append(f"CASE_RAW_SHA_MISMATCH:{cid}")
            continue
        raw_doc = read_json(raw_path)
        if not isinstance(raw_doc, dict):
            errors.append(f"CASE_RAW_INVALID:{cid}")
            continue
        if (raw_doc.get("case_id") != cid
                or raw_doc.get("run_id") != data.get("run_id")
                or raw_doc.get("exit") != 0
                or raw_doc.get("expected") != case.get("expected")
                or raw_doc.get("observed") != obs
                or raw_doc.get("subject_digest") != actual_subject
                or raw_doc.get("scope") != "remediation-post"
                or raw_doc.get("subject") != "aes-r15-remediation"):
            errors.append(f"CASE_RAW_BINDING_MISMATCH:{cid}")
    return errors, {
        "path": str(path),
        "subject_tree_digest": actual_subject,
        "subject_manifest": subject_manifest,
        "case_count": len(cases),
        "producer_contract": "pa_ases.assure.run_exact_set",
    }


def _validate_remote_readback_receipt(ctx: Ctx) -> tuple[list[str], dict]:
    errors: list[str] = []
    actual_subject, _subject_manifest, subject_errors = current_subject_binding(ctx)
    path = ctx.aes / "evidence" / "v1" / "delivery" / "remote-readback.json"
    data = read_json(path)
    if not isinstance(data, dict):
        return ["REMOTE_READBACK_MISSING_OR_INVALID"], {"path": str(path)}
    digest = str(data.get("receipt_digest") or "")
    body = {k: v for k, v in data.items() if k != "receipt_digest"}
    if not digest or digest != sha256_json(body):
        errors.append("REMOTE_READBACK_DIGEST_MISMATCH")
    if data.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("REMOTE_READBACK_CLAIM_CEILING")
    if data.get("host_authenticity_verified") is not False:
        errors.append("REMOTE_READBACK_HOST_ATTESTATION")
    errors.extend(f"SUBJECT:{e}" for e in subject_errors)
    if str(data.get("subject_tree_digest") or "") != actual_subject:
        errors.append("REMOTE_READBACK_SUBJECT_MISMATCH")
    if str(data.get("oracle_sha256") or "") != sha256_file(ctx.oracle_path):
        errors.append("REMOTE_READBACK_ORACLE_SHA_MISMATCH")
    if str(data.get("exact_set_sha256") or "") != sha256_file(ctx.exact_set_path):
        errors.append("REMOTE_READBACK_EXACT_SHA_MISMATCH")
    return errors, {"path": str(path), "subject_tree_digest": actual_subject}


def r21_receipt_seals(ctx: Ctx) -> tuple[bool, dict]:
    e1, o1 = _validate_remediation_receipt(ctx)
    e2, o2 = _validate_remote_readback_receipt(ctx)
    errors = [f"REMEDIATION:{e}" for e in e1] + [f"REMOTE_READBACK:{e}" for e in e2]
    return not errors, {
        "errors": sorted(set(errors)),
        "remediation": o1,
        "remote_readback": o2,
        "receipt_bound_to_independent_subject": True,
    }


def r22_manifest_secret_claim(ctx: Ctx) -> tuple[bool, dict]:
    path = ctx.aes / "DELIVERY-MANIFEST.json"
    manifest = read_json(path)
    if not isinstance(manifest, dict):
        return False, {"error": "DELIVERY-MANIFEST.json missing/invalid"}
    errors: list[str] = []
    if manifest.get("kind") != "AES_DELIVERY_MANIFEST":
        errors.append("MANIFEST_KIND")
    files = manifest.get("files") if isinstance(manifest.get("files"), list) else []
    if not files:
        errors.append("MANIFEST_EMPTY")
    scanned = 0
    secret_hits = []
    for entry in files:
        if not isinstance(entry, dict):
            errors.append("MANIFEST_ENTRY_INVALID")
            continue
        rel = str(entry.get("path") or "")
        p = (ctx.aes / rel).resolve()
        try:
            p.relative_to(ctx.aes.resolve())
        except Exception:
            errors.append(f"MANIFEST_PATH_ESCAPE:{rel}")
            continue
        if not p.is_file():
            errors.append(f"MANIFEST_FILE_MISSING:{rel}")
            continue
        if sha256_file(p) != str(entry.get("sha256") or ""):
            errors.append(f"MANIFEST_SHA_MISMATCH:{rel}")
        if entry.get("bytes") is not None and p.stat().st_size != int(entry["bytes"]):
            errors.append(f"MANIFEST_BYTES_MISMATCH:{rel}")
        if p.stat().st_size <= 2_000_000:
            data = p.read_bytes()
            if any(pat.search(data) for pat in SECRET_PATTERNS):
                secret_hits.append(rel)
            scanned += 1
            if rel.endswith((".json", ".md", ".py", ".txt", ".toml", ".yml", ".yaml")):
                txt = data.decode("utf-8", "replace")
                if re.search(r'host_authenticity_verified["\']?\s*[:=]\s*true', txt, re.I):
                    errors.append(f"HOST_ATTESTATION_CLAIM:{rel}")
    if secret_hits:
        errors.append("SECRET_PATTERN_FOUND:" + ",".join(secret_hits[:5]))
    rb = read_json(ctx.aes / "evidence" / "v1" / "delivery" / "remote-readback.json", {}) or {}
    if rb.get("claim_ceiling") != CLAIM_CEILING or rb.get("host_authenticity_verified") is not False:
        errors.append("CLAIM_CEILING_NOT_PRESERVED")
    return not errors, {"errors": sorted(set(errors))[:40], "entries": len(files), "scanned": scanned, "secret_hits": secret_hits}


def _facade_is_thin(path: Path) -> tuple[bool, dict]:
    if not path.is_file():
        return False, {"exists": False}
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    imported = "child_runtime" in parse_python_imports(path)
    return (len(lines) <= 60 and imported), {"exists": True, "effective_lines": len(lines), "imports_child_runtime": imported}


def r23_capability_placement(ctx: Ctx) -> tuple[bool, dict]:
    audit_path = ctx.aes / "AMBP" / "governance" / "capability-placement.json"
    audit = read_json(audit_path)
    if not isinstance(audit, dict):
        return False, {"error": "capability-placement.json missing/invalid"}
    errors = []
    if audit.get("kind") != "AMBP_CAPABILITY_PLACEMENT_AUDIT":
        errors.append("KIND_INVALID")
    entries = audit.get("capabilities")
    if not isinstance(entries, dict):
        errors.append("CAPABILITIES_INVALID")
        entries = {}
    observed = {}
    for cap, (owner, rel) in CHILD_CAPABILITIES.items():
        e = entries.get(cap)
        if not isinstance(e, dict):
            errors.append(f"ENTRY_MISSING:{cap}")
            continue
        if e.get("owner") != owner:
            errors.append(f"OWNER_MISMATCH:{cap}")
        if owner == "AES-CKRS":
            canonical = ctx.ckrs / "plugin-dist" / "ckrs" / "scripts" / "ckrs_runtime" / "knowledge_v1.py"
        else:
            # canonical PA runtime is packaged under plugin-dist/dist/src/pa_ases
            canonical = None
            for plugin_id, _default in PA_PLUGINS:
                rt_dir, pkg = pa_runtime_dir(ctx.pa / "plugin-dist" / plugin_id)
                if pkg and (pkg / f"{cap}.py").is_file():
                    canonical = pkg / f"{cap}.py"
                    break
            if canonical is None:
                canonical = ctx.pa / rel
        if not canonical.is_file():
            errors.append(f"CANONICAL_MISSING:{cap}")
            continue
        digest = sha256_file(canonical)
        if str(e.get("sha256") or "") != digest:
            errors.append(f"DIGEST_MISMATCH:{cap}")
        actual_rel = canonical.relative_to(ctx.workspace).as_posix()
        if str(e.get("canonical_path") or "") not in (actual_rel, rel):
            errors.append(f"PATH_MISMATCH:{cap}")
        facade = ctx.aes / "src" / "aes" / f"{cap}.py"
        thin, info = _facade_is_thin(facade)
        if not thin:
            errors.append(f"FACADE_NOT_THIN_OR_NOT_DELEGATING:{cap}")
        observed[cap] = {"owner": owner, "sha256": digest, "facade": info}
    return not errors, {"errors": sorted(set(errors)), "capabilities": observed}


def r24_substance_dashboard(ctx: Ctx) -> tuple[bool, dict]:
    pins = ctx.version_pins()
    for rel in ("evidence/v1/governance/substance-dashboard.json",
                "AMBP/evidence/substance-dashboard.json"):
        path = ctx.aes / rel
        if path.is_file():
            break
    else:
        return False, {"error": "substance-dashboard.json missing"}
    data = read_json(path, {})
    if not isinstance(data, dict):
        return False, {"error": "substance-dashboard.json invalid"}
    errors = []
    if data.get("kind") != "AES_SUBSTANCE_DASHBOARD":
        errors.append("KIND_INVALID")
    entries = data.get("entries")
    if not isinstance(entries, dict):
        errors.append("ENTRIES_INVALID")
        entries = {}
    expected_keys = {
        f"ckrs@{pins['ckrs']}": ("ckrs", ctx.ckrs / "releases" / f"ckrs-{pins['ckrs']}-skills-plugin.zip"),
        f"pa-ases-blueprint-compiler@{pins['pa-ases-blueprint-compiler']}": (
            "pa", ctx.pa / "plugin-dist" / "pa-ases-blueprint-compiler.zip"),
        f"pa-ases-fde-stack@{pins['pa-ases-fde-stack']}": (
            "pa", ctx.pa / "plugin-dist" / "pa-ases-fde-stack.zip"),
    }
    observed = {}
    for key, (_kind, zip_path) in expected_keys.items():
        e = entries.get(key)
        if not isinstance(e, dict):
            errors.append(f"ENTRY_MISSING:{key}")
            continue
        if int(e.get("runtime_loc") or 0) <= 0:
            errors.append(f"RUNTIME_LOC_ZERO:{key}")
        pi = e.get("production_importers")
        if not isinstance(pi, list) or not pi:
            errors.append(f"PRODUCTION_IMPORTERS_MISSING:{key}")
        tests = e.get("tests")
        if not (isinstance(tests, list) and tests) and int(e.get("tests_count") or 0) <= 0:
            errors.append(f"TESTS_MISSING:{key}")
        zsha = sha256_file(zip_path) if zip_path.is_file() else ""
        if not zsha or str(e.get("zip_sha256") or "") != zsha:
            errors.append(f"ZIP_SHA_MISMATCH:{key}")
        receipts = e.get("receipts")
        if not isinstance(receipts, list) or not receipts:
            errors.append(f"RECEIPTS_MISSING:{key}")
        observed[key] = {"runtime_loc": e.get("runtime_loc"), "zip_sha256": zsha}
    return not errors, {"errors": sorted(set(errors)), "entries": observed}


def r25_clean_pin_integrity(ctx: Ctx) -> tuple[bool, dict]:
    lock = ctx.lock()
    comps = lock.get("components") or {}
    errors = []
    repos = {}
    for name, path, comp in (
        ("AES", ctx.source_workspace / "AES", None),
        ("AES-CKRS", ctx.source_workspace / "AES-CKRS", comps.get("AES-CKRS") or {}),
        ("AES-PA-ASES", ctx.source_workspace / "AES-PA-ASES", comps.get("AES-PA-ASES") or {}),
    ):
        if not (path / ".git").exists():
            errors.append(f"GIT_REPO_MISSING:{name}")
            continue
        status = git_text(path, "status", "--porcelain=v1", "--untracked-files=all")
        head = git_text(path, "rev-parse", "HEAD")
        tree = git_text(path, "rev-parse", "HEAD^{tree}")
        dirty = [x for x in status.splitlines() if x.strip()]
        repos[name] = {"head": head, "tree": tree, "dirty_lines": dirty}
        if dirty:
            errors.append(f"WORKTREE_DIRTY:{name}:{len(dirty)}")
        if comp is not None:
            if str(comp.get("source_commit") or "") != head:
                errors.append(f"LOCK_COMMIT_MISMATCH:{name}")
            if str(comp.get("source_tree") or "") != tree:
                errors.append(f"LOCK_TREE_MISMATCH:{name}")
    return not errors, {"errors": sorted(set(errors)), "repos": repos}


CHECKS: dict[str, Callable[[Ctx], tuple[bool, dict]]] = {
    "R-01": r01_pa_dist_runtime,
    "R-02": r02_pa_zip_runtime,
    "R-03": r03_installed_cache_probe,
    "R-04": r04_child_runtime_pin,
    "R-05": r05_ckrs_version_metadata,
    "R-06": r06_ckrs_production_consumer,
    "R-07": r07_pa_production_consumer,
    "R-08": r08_binding_live_cache,
    "R-09": r09_identity_chain,
    "R-10": r10_ambp_exclusive_scopes,
    "R-11": r11_cr_child_closure,
    "R-12": r12_ambp_mirror,
    "R-13": r13_ownership_boundary,
    "R-14": r14_child_remote_bloodline,
    "R-15": r15_aes_remote_readback,
    "R-16": r16_release_docs,
    "R-17": r17_release_tests,
    "R-18": r18_exact_set_integrity,
    "R-19": r19_pa_assure_binding,
    "R-20": r20_bundle_contract,
    "R-21": r21_receipt_seals,
    "R-22": r22_manifest_secret_claim,
    "R-23": r23_capability_placement,
    "R-24": r24_substance_dashboard,
    "R-25": r25_clean_pin_integrity,
}


def workspace_git_summary(workspace: Path) -> dict:
    out = {}
    for name in ("AES", "AES-CKRS", "AES-PA-ASES"):
        repo = workspace / name
        if not (repo / ".git").exists():
            out[name] = {"present": False}
            continue
        status = git_text(repo, "status", "--porcelain=v1", "--untracked-files=all")
        lines = [x for x in status.splitlines() if x.strip()]
        out[name] = {
            "present": True,
            "head": git_text(repo, "rev-parse", "HEAD"),
            "dirty_lines": lines,
            "dirty_count": len(lines),
        }
    return out


def prepare_context(args: argparse.Namespace, scratch: Path) -> tuple[Ctx, dict]:
    workspace = Path(args.workspace).resolve()
    oracle_path = Path(args.oracle).resolve()
    exact_path = Path(args.exact_set).resolve()
    if args.install_root:
        install_root = Path(args.install_root).resolve()
    else:
        install_root = (Path.home() / ".codex" / "plugins" / "cache").resolve()
    if args.mode == "baseline":
        base_lock = read_json(Path(args.base_lock).resolve(), {}) if args.base_lock else {}
        commits = {
            "AES": (base_lock.get("commits") or {}).get("AES")
            or "6d38d9628b62ee467151f026543fb2bc81f6372f",
            "AES-CKRS": (base_lock.get("commits") or {}).get("AES-CKRS")
            or "7104d26814309ac4635366db44775df5d9710447",
            "AES-PA-ASES": (base_lock.get("commits") or {}).get("AES-PA-ASES")
            or "633358414f4d98318646799dda250a323e9d4008",
        }
        snap = scratch / "baseline_snapshot"
        snap.mkdir(parents=True, exist_ok=True)
        for name, commit in commits.items():
            repo = workspace / name
            if not (repo / ".git").exists():
                raise ConfigError("BASELINE_REPO_MISSING", str(repo))
            safe_extract_archive(commit, repo, snap / name)
        ctx = Ctx(snap, mode="baseline", oracle_path=oracle_path,
                  exact_set_path=exact_path, install_root=install_root,
                  scratch=scratch, source_workspace=workspace, base_lock=base_lock or {"commits": commits})
        meta = {"snapshot": "git-archive-committed", "commits": commits,
                "source_wip": workspace_git_summary(workspace)}
        return ctx, meta
    meta = {"snapshot": "worktree", "source_wip": workspace_git_summary(workspace)}
    ctx = Ctx(workspace, mode="post", oracle_path=oracle_path,
              exact_set_path=exact_path, install_root=install_root,
              scratch=scratch, source_workspace=workspace)
    return ctx, meta


def run_case(ctx: Ctx, case: dict) -> dict:
    cid = case["id"]
    started = time.time()
    try:
        ok, observed = CHECKS[cid](ctx)
    except Exception as exc:  # noqa: BLE001
        ok = False
        observed = {"exception": f"{type(exc).__name__}: {exc}"}
    return {
        "case_id": cid,
        "title": case.get("title"),
        "priority": case.get("priority"),
        "owner": case.get("owner"),
        "expected": case.get("expected"),
        "status": "PASS" if ok else "FAIL",
        "ok": bool(ok),
        "observed": observed,
        "duration_ms": int((time.time() - started) * 1000),
    }


def write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", required=True, help="AES workspace root containing AES, AES-CKRS, AES-PA-ASES")
    ap.add_argument("--mode", choices=("baseline", "post"), default="post")
    ap.add_argument("--report", required=True, help="Output report JSON path")
    ap.add_argument("--oracle", default=str(Path(__file__).resolve().parent.parent / "oracle-remediation.json"))
    ap.add_argument("--exact-set", default=str(Path(__file__).resolve().parent.parent / "exact-set.txt"))
    ap.add_argument("--install-root", default=None, help="Installed plugin cache root (default ~/.codex/plugins/cache)")
    ap.add_argument("--base-lock", default=str(Path(__file__).resolve().parent.parent / "baseline-lock.json"))
    ap.add_argument("--case", default=None, help="Run one case id and write PA-compatible observation")
    ap.add_argument("--case-out", default=None)
    ap.add_argument("--emit-pa-oracle", default=None, help="Write {case_id: expected} JSON for PA assure-consume")
    ap.add_argument("--keep-scratch", action="store_true")
    args = ap.parse_args(argv)

    report_path = Path(args.report).resolve()
    scratch_root = report_path.parent / "_scratch"
    scratch_root.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix=f"verify-{args.mode}-", dir=str(scratch_root)))
    t0 = time.time()
    try:
        try:
            oracle, pa_oracle = validate_exact_set(
                Path(args.oracle).resolve(), Path(args.exact_set).resolve(), set(CHECKS)
            )
            if args.emit_pa_oracle:
                out = Path(args.emit_pa_oracle)
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(pa_oracle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except ConfigError as exc:
            report = {
                "schema_version": SCHEMA_VERSION,
                "kind": "AES_REMEDIATION_VALIDATION_REPORT",
                "mode": args.mode,
                "workspace": str(Path(args.workspace).resolve()),
                "generated_at": now_utc(),
                "ok": False,
                "verdict": "FAIL_CLOSED",
                "exit_code": 2,
                "error": {"code": exc.code, "detail": exc.detail, "message": str(exc)},
                "claim_ceiling": CLAIM_CEILING,
            }
            write_report(report_path, report)
            print(json.dumps({"verdict": "FAIL_CLOSED", "error": report["error"], "report": str(report_path)}, ensure_ascii=False))
            return 2

        try:
            ctx, meta = prepare_context(args, scratch)
            ctx.oracle = oracle
        except ConfigError as exc:
            report = {
                "schema_version": SCHEMA_VERSION,
                "kind": "AES_REMEDIATION_VALIDATION_REPORT",
                "mode": args.mode,
                "workspace": str(Path(args.workspace).resolve()),
                "generated_at": now_utc(),
                "ok": False,
                "verdict": "FAIL_CLOSED",
                "exit_code": 2,
                "error": {"code": exc.code, "detail": exc.detail, "message": str(exc)},
                "claim_ceiling": CLAIM_CEILING,
            }
            write_report(report_path, report)
            print(json.dumps({"verdict": "FAIL_CLOSED", "error": report["error"], "report": str(report_path)}, ensure_ascii=False))
            return 2

        # Post precondition: dirty worktree is never accepted as post state.
        preconditions = []
        if args.mode == "post":
            for name, info in meta["source_wip"].items():
                if not info.get("present"):
                    preconditions.append(f"REPO_MISSING:{name}")
                elif info.get("dirty_count", 0):
                    preconditions.append(f"WORKTREE_DIRTY:{name}:{info.get('dirty_count')}")
            if preconditions:
                report = {
                    "schema_version": SCHEMA_VERSION,
                    "kind": "AES_REMEDIATION_VALIDATION_REPORT",
                    "mode": args.mode,
                    "workspace": str(Path(args.workspace).resolve()),
                    "generated_at": now_utc(),
                    "ok": False,
                    "verdict": "PRECONDITION_FAILED",
                    "exit_code": 3,
                    "preconditions": preconditions,
                    "source_wip": meta.get("source_wip"),
                    "oracle": {
                        "path": str(Path(args.oracle).resolve()),
                        "sha256": sha256_file(Path(args.oracle).resolve()),
                        "exact_set_sha256": sha256_file(Path(args.exact_set).resolve()),
                        "count": len(oracle["cases"]),
                    },
                    "claim_ceiling": CLAIM_CEILING,
                }
                write_report(report_path, report)
                print(json.dumps({"verdict": "PRECONDITION_FAILED", "preconditions": preconditions, "report": str(report_path)}, ensure_ascii=False))
                return 3

        if args.case:
            case = next((c for c in oracle["cases"] if c["id"] == args.case), None)
            if case is None:
                raise ConfigError("CASE_UNKNOWN", args.case)
            result = run_case(ctx, case)
            if args.case_out:
                out = Path(args.case_out).resolve()
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["ok"] else 1

        results = []
        for case in oracle["cases"]:
            results.append(run_case(ctx, case))
        failures = [r["case_id"] for r in results if not r["ok"]]
        verdict = "PASS" if not failures and len(results) == len(oracle["cases"]) else "FAIL"
        report = {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_REMEDIATION_VALIDATION_REPORT",
            "mode": args.mode,
            "workspace": str(Path(args.workspace).resolve()),
            "effective_workspace": str(ctx.workspace),
            "install_root": str(ctx.install_root),
            "generated_at": now_utc(),
            "duration_ms": int((time.time() - t0) * 1000),
            "ok": verdict == "PASS",
            "verdict": verdict,
            "exit_code": 0 if verdict == "PASS" else 1,
            "snapshot": meta,
            "oracle": {
                "path": str(Path(args.oracle).resolve()),
                "sha256": sha256_file(Path(args.oracle).resolve()),
                "exact_set_path": str(Path(args.exact_set).resolve()),
                "exact_set_sha256": sha256_file(Path(args.exact_set).resolve()),
                "count": len(oracle["cases"]),
                "required_case_ids": oracle["required_case_ids"],
            },
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r["ok"]),
                "failed": len(failures),
                "failures": failures,
            },
            "cases": results,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "product_claim": None,
        }
        write_report(report_path, report)
        print(json.dumps({
            "verdict": verdict,
            "mode": args.mode,
            "total": report["summary"]["total"],
            "passed": report["summary"]["passed"],
            "failed": report["summary"]["failed"],
            "failures": failures,
            "report": str(report_path),
        }, ensure_ascii=False))
        return 0 if verdict == "PASS" else 1
    finally:
        if not args.keep_scratch:
            shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
