#!/usr/bin/env python3
"""Build a minimal *synthetic* fixed fixture for harness self-tests only.

This is not a product remediation and never proves the real repository fixed.
It creates three tiny clean git repos, local bare remotes, installed cache,
release archives, AMBP mirror/bundle and sealed evidence so every required
positive contract can be exercised offline.  Mutants are produced by copying
this fixture and changing one contract-bearing file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

from verify_remediation import (
    PA_PLUGINS, PA_V1_MODULES, canonical_json, compute_subject_manifest, pa_subject_tree_digest, runtime_digest,
    sha256_bytes, sha256_file, sha256_json, tree_digest,
)


def rmtree_force(path: Path) -> None:
    def _onerror(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        func(p)
    shutil.rmtree(path, onerror=_onerror)


def run(argv: list[str], cwd: Path | None = None) -> None:
    cp = subprocess.run([str(x) for x in argv], cwd=str(cwd) if cwd else None,
                        capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(f"command failed: {argv}\n{cp.stdout}\n{cp.stderr}")


def write(path: Path, data: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def deterministic_zip(path: Path, files: dict[str, bytes]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, files[name])


def init_repo(repo: Path, remote: Path, branch: str = "main") -> None:
    run(["git", "init", "-b", branch], cwd=repo)
    run(["git", "config", "user.name", "Synthetic Fixture"], cwd=repo)
    run(["git", "config", "user.email", "fixture@example.invalid"], cwd=repo)
    run(["git", "add", "-A"], cwd=repo)
    run(["git", "commit", "-m", "synthetic fixed fixture"], cwd=repo)
    remote.parent.mkdir(parents=True, exist_ok=True)
    run(["git", "init", "--bare", str(remote)], cwd=remote.parent)
    run(["git", "remote", "add", "origin", str(remote)], cwd=repo)
    sync_remote_refs(repo, remote)


def sync_remote_refs(repo: Path, remote: Path) -> None:
    """Populate local bare refs without git transport (sandbox-safe fixture)."""
    cp = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads", "refs/tags"],
        cwd=str(repo), capture_output=True, text=True, check=True,
    )
    for line in cp.stdout.splitlines():
        if not line.strip():
            continue
        ref, sha = line.split()
        target = remote / Path(ref)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(sha + "\n", encoding="utf-8")


def git_commit(repo: Path, message: str) -> None:
    run(["git", "add", "-A"], cwd=repo)
    cp = subprocess.run(["git", "commit", "-m", message], cwd=str(repo),
                        capture_output=True, text=True)
    if cp.returncode != 0 and "nothing to commit" not in (cp.stdout + cp.stderr):
        raise RuntimeError(cp.stdout + cp.stderr)


def git_out(repo: Path, *args: str) -> str:
    cp = subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr)
    return cp.stdout.strip()


PA_MODULES: dict[str, str] = {
    "__init__.py": '__version__ = "0.1.0"\n',
    "v1_common.py": '"""Synthetic PA v1 common glue."""\nMARKER = "PA_V1_COMMON"\n',
    "oirp_v1.py": (
        'ROUTE_PATHS = ("CONTRACT_PROJECTION",)\n'
        'COMPILE_PATHS = ("CREATE",)\n'
        'def ingest_sources(sources):\n'
        '    return {"ok": True, "count": len(sources or []), "marker": "PA_OIRP_V1"}\n'
    ),
    "compiler_v1.py": (
        'from .oirp_v1 import COMPILE_PATHS, ROUTE_PATHS\n'
        'def compile_path_receipt(bundle, **kwargs):\n'
        '    return {"ok": True, "bundle": str(bundle), "route": kwargs.get("route")}\n'
    ),
    "sbb_v1.py": (
        'def validate_decision(record, now=None):\n'
        '    return [] if isinstance(record, dict) else ["INVALID_RECORD"]\n'
    ),
    "fde_v1.py": (
        'def validate_rca(record):\n'
        '    return {"ok": True, "kind": "SYNTHETIC_FDE_RCA"}\n'
        'def nine_gate_receipt(record):\n'
        '    return {"ok": True, "kind": "SYNTHETIC_FDE_GATES"}\n'
    ),
    "delivery_v1.py": (
        'def verify_sha256sums(path):\n'
        '    return {"ok": True, "path": str(path)}\n'
        'def install_plugin(*args, **kwargs):\n'
        '    return {"ok": True}\n'
        'def verify_install(*args, **kwargs):\n'
        '    return {"ok": True}\n'
        'def rollback_install(*args, **kwargs):\n'
        '    return {"ok": True}\n'
    ),
    "assure_v1.py": (
        '"""Synthetic PA v1 pytest-summary guard."""\n'
        'def pytest_summary_allowed(text, allowed):\n'
        '    return any(str(a) in str(text) for a in (allowed or []))\n'
    ),
    "assure.py": r'''
"""Synthetic PA assure consume subset (receipt re-adjudication)."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _sha_file(path: Path) -> str:
    return _sha_bytes(Path(path).read_bytes())

def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def consume(receipt_path: Path, *, expected_exact: list[str],
            expected_subject_digest: str, oracle: dict, raw_root: Path | None = None,
            expected_scope: str | None = None, **kwargs) -> dict:
    problems: list[str] = []
    try:
        receipt = json.loads(Path(receipt_path).read_text(encoding="utf-8"))
    except Exception:
        return {"ok": False, "verdict": "REJECTED", "problems": ["RECEIPT_UNREADABLE"]}
    if receipt.get("kind") != "PAASES_ASSURANCE_RECORD":
        problems.append("FOREIGN_RECEIPT")
    if receipt.get("generator") != "pa_ases.assure.run_exact_set":
        problems.append("FOREIGN_GENERATOR")
    if receipt.get("verdict") != "PASS" or receipt.get("failures"):
        problems.append("SUMMARY_NOT_PASS")
    if sorted(receipt.get("exact_set") or []) != sorted(expected_exact):
        problems.append("EXACT_SET_MISMATCH")
    if receipt.get("subject_tree_digest") != expected_subject_digest:
        problems.append("STALE_OR_FOREIGN_SUBJECT")
    if expected_scope is not None and receipt.get("scope") != expected_scope:
        problems.append("SCOPE_MISMATCH")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != _sha_bytes(_canonical(body).encode("utf-8")):
        problems.append("RECEIPT_TAMPER")
    ids = [c.get("case_id") for c in receipt.get("cases", []) if isinstance(c, dict)]
    if sorted(ids) != sorted(expected_exact):
        problems.append("MISSING_OR_EXTRA_CASE")
    for case in receipt.get("cases", []):
        cid = case.get("case_id")
        if case.get("exit") != 0:
            problems.append(f"RAW_FAIL:{cid}")
        if not str(oracle.get(cid) or "").strip():
            problems.append("ORACLE_INCOMPLETE")
        raw_ref = case.get("raw_ref")
        if not raw_ref:
            problems.append(f"RAW_REF_MISSING:{cid}")
            continue
        raw_base = Path(raw_root) if raw_root else Path(receipt_path).parent
        raw_path = raw_base / raw_ref
        if not raw_path.is_file():
            problems.append(f"RAW_MISSING:{cid}")
            continue
        raw_bytes = raw_path.read_bytes()
        if _sha_bytes(raw_bytes) != case.get("raw_sha256"):
            problems.append(f"RAW_MISMATCH:{cid}")
            continue
        raw_doc = json.loads(raw_bytes.decode("utf-8"))
        if raw_doc.get("case_id") != cid or raw_doc.get("observed") != case.get("observed"):
            problems.append(f"RAW_CASE_MISMATCH:{cid}")
    ok = not problems
    return {"ok": ok, "verdict": "ACCEPTED" if ok else "REJECTED",
            "problems": sorted(set(problems)), "mode": "strict",
            "receipt_digest": receipt.get("receipt_digest")}
''',
    "chain.py": (
        'from . import assure_v1, compiler_v1, oirp_v1\n'
        'def run_chain(sources):\n'
        '    return {"ok": True, "ingest": oirp_v1.ingest_sources(sources)}\n'
    ),
    "cli.py": r'''
"""Synthetic PA CLI with v1 production imports and bundle-info."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from . import (assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1, sbb_v1)

def _canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def _sha_json(obj) -> str:
    return hashlib.sha256(_canonical(obj).encode("utf-8")).hexdigest()

import hashlib

def _validate_bundle(bundle_dir: Path) -> dict:
    bundle = json.loads((bundle_dir / "bundle.json").read_text(encoding="utf-8"))
    files = bundle.get("files") or []
    if len(files) != 6:
        raise ValueError("bundle must have 6 members")
    for f in files:
        data = (bundle_dir / f["path"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != f["sha256"]:
            raise ValueError(f"member hash mismatch: {f['path']}")
    bc = {k: v for k, v in bundle.items() if k not in {"bundle_digest", "content_digest", "created_at"}}
    if _sha_json(bc) != bundle.get("content_digest"):
        raise ValueError("content_digest mismatch")
    bb = {k: v for k, v in bundle.items() if k != "bundle_digest"}
    if _sha_json(bb) != bundle.get("bundle_digest"):
        raise ValueError("bundle_digest mismatch")
    return {"mission_id": bundle.get("mission_id"), "revision": bundle.get("revision"),
            "bundle_digest": bundle.get("bundle_digest"), "file_count": len(files)}

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pa_ases")
    sub = ap.add_subparsers(dest="cmd")
    bi = sub.add_parser("bundle-info")
    bi.add_argument("--bundle", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "bundle-info":
        print(json.dumps(_validate_bundle(Path(args.bundle)), ensure_ascii=False))
        return 0
    ap.print_help()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
''',
    "__main__.py": "from .cli import main\nraise SystemExit(main())\n",
}


CHILD_RUNTIME = r'''
"""Synthetic fixed resolver used only by the minimal self-test fixture."""
from __future__ import annotations
import hashlib, importlib, json, os, sys
from pathlib import Path

STRICT_PIN = True
PA_REQUIRED = ("v1_common.py", "oirp_v1.py", "compiler_v1.py", "sbb_v1.py", "fde_v1.py", "delivery_v1.py", "assure_v1.py")

class ChildRuntimeError(RuntimeError):
    def __init__(self, code, message=""):
        super().__init__(message or code)
        self.code = code

def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def _runtime_digest(pkg: Path) -> str:
    rows = []
    if pkg.is_dir():
        for p in sorted(pkg.rglob("*.py")):
            rel = p.relative_to(pkg)
            if any(x in {"__pycache__", ".pytest_cache"} for x in rel.parts):
                continue
            rows.append(rel.as_posix() + "\0" + _sha(p) + "\n")
    return hashlib.sha256("".join(rows).encode()).hexdigest()

def _tree_digest(root: Path) -> str:
    rows = []
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(root)
            if any(x in {"tests", "__pycache__", ".pytest_cache", ".git"} for x in rel.parts) or p.suffix in {".pyc", ".pyo"}:
                continue
            rows.append(rel.as_posix() + "\0" + _sha(p) + "\n")
    return hashlib.sha256("".join(rows).encode()).hexdigest()

def _aes_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "core" / "AES.lock.json").is_file():
            return parent
    return here.parents[2]

def _lock() -> dict:
    try:
        return json.loads((_aes_root() / "core" / "AES.lock.json").read_text(encoding="utf-8-sig"))
    except Exception:
        return {}

def _pins():
    lock = _lock()
    comps = lock.get("components") or {}
    ck = comps.get("AES-CKRS") or {}
    pa = comps.get("AES-PA-ASES") or {}
    pl = pa.get("plugins") or {}
    return {
        "ckrs_version": str(ck.get("product_version") or ""),
        "ckrs_tree": str(ck.get("plugin_tree_sha256") or ""),
        "pa_versions": {str(x) for x in pl.values() if x},
        "pa_digest": str(pa.get("runtime_payload_sha256") or ""),
    }

def _ckrs_valid(root: Path, pin: dict) -> bool:
    rt = root / "scripts" / "ckrs_runtime"
    if not (rt / "__init__.py").is_file():
        return False
    manifest = {}
    try:
        manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8-sig"))
    except Exception:
        pass
    if STRICT_PIN:
        if str(manifest.get("version") or "") != pin["ckrs_version"]:
            return False
        if pin["ckrs_tree"] and _tree_digest(root) != pin["ckrs_tree"]:
            return False
        return (rt / "knowledge_v1.py").is_file()
    return True

def _pa_source(root: Path):
    for cand in (root, root / "src", root / "runtime"):
        if (cand / "pa_ases" / "__init__.py").is_file():
            return cand.resolve()
    return None

def _pa_valid(root: Path, pin: dict):
    src = _pa_source(root)
    if src is None:
        return None
    pkg = src / "pa_ases"
    if any(not (pkg / m).is_file() for m in PA_REQUIRED):
        return None
    plugin_root = root if (root / "plugin.json").is_file() else root.parent
    try:
        manifest = json.loads((plugin_root / "plugin.json").read_text(encoding="utf-8-sig"))
        rt = json.loads((plugin_root / "runtime.json").read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    digest = _runtime_digest(pkg)
    if str(manifest.get("version") or "") not in pin["pa_versions"]:
        return None
    if rt.get("kind") != "PA_ASES_PLUGIN_RUNTIME" or str(rt.get("plugin_version") or "") != str(manifest.get("version") or ""):
        return None
    if rt.get("runtime_digest") != digest or (pin["pa_digest"] and digest != pin["pa_digest"]):
        return None
    return src

def _cache_plugin_roots():
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if not cache.is_dir():
        return []
    roots = []
    for manifest in cache.rglob("plugin.json"):
        try:
            obj = json.loads(manifest.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if obj.get("name"):
            roots.append(manifest.parent.resolve())
    return sorted(set(roots), key=lambda p: str(p).casefold())

def resolve_ckrs_root():
    pin = _pins()
    raw = os.environ.get("AES_CKRS_ROOT") or os.environ.get("CKRS_PLUGIN_ROOT") or os.environ.get("CKRS_HOME")
    if raw:
        base = Path(raw).expanduser()
        for cand in (base, base / "plugin-dist" / "ckrs", base / "ckrs"):
            if _ckrs_valid(cand, pin):
                return cand.resolve()
        raise ChildRuntimeError("CHILD_RUNTIME_INVALID_ENV:AES-CKRS", f"invalid CKRS root: {raw}")
    for root in _cache_plugin_roots():
        try:
            manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if manifest.get("name") == "ckrs" and _ckrs_valid(root, pin):
            return root.resolve()
    return None

def resolve_pa_root():
    pin = _pins()
    raw = os.environ.get("AES_PA_ASES_ROOT") or os.environ.get("PA_ASES_ROOT") or os.environ.get("PA_ASES_HOME")
    if raw:
        base = Path(raw).expanduser()
        found = _pa_valid(base, pin)
        if found is None and (base / "src").is_dir():
            found = _pa_valid(base, pin)
        if found is not None:
            return found
        raise ChildRuntimeError("CHILD_RUNTIME_INVALID_ENV:AES-PA-ASES", f"invalid PA root: {raw}")
    for root in _cache_plugin_roots():
        try:
            manifest = json.loads((root / "plugin.json").read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if manifest.get("name") not in {"pa-ases-blueprint-compiler", "pa-ases-fde-stack"}:
            continue
        found = _pa_valid(root, pin)
        if found is not None:
            return found
    return None

def load_ckrs_module(name: str):
    root = resolve_ckrs_root()
    if root is None:
        raise ChildRuntimeError("CHILD_RUNTIME_MISSING:AES-CKRS")
    scripts = root / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    mod = importlib.import_module("ckrs_runtime." + name)
    if not Path(mod.__file__).resolve().is_relative_to(scripts.resolve()):
        raise ChildRuntimeError("CHILD_RUNTIME_PATH_ESCAPE:AES-CKRS")
    return mod

def load_pa_module(name: str):
    root = resolve_pa_root()
    if root is None:
        raise ChildRuntimeError("CHILD_RUNTIME_MISSING:AES-PA-ASES")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    mod = importlib.import_module("pa_ases." + name)
    if not Path(mod.__file__).resolve().is_relative_to(root.resolve()):
        raise ChildRuntimeError("CHILD_RUNTIME_PATH_ESCAPE:AES-PA-ASES")
    return mod
'''


FIXTURE_BINDING = r'''
"""Synthetic fixed binding checker (fixture only)."""
from __future__ import annotations
import hashlib, json, zipfile
from pathlib import Path

def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def _tree(root: Path) -> str:
    rows = []
    if root.is_dir():
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(root)
            if any(x in {"__pycache__", ".git", ".pytest_cache"} for x in rel.parts) or p.suffix in {".pyc", ".pyo"}:
                continue
            rows.append({"path": rel.as_posix(), "sha256": _sha(p)})
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def _rt_digest(pkg: Path) -> str:
    rows = []
    if pkg.is_dir():
        for p in sorted(pkg.rglob("*.py")):
            rel = p.relative_to(pkg)
            if any(x in {"__pycache__", ".pytest_cache"} for x in rel.parts):
                continue
            rows.append(rel.as_posix() + "\0" + _sha(p) + "\n")
    return hashlib.sha256("".join(rows).encode()).hexdigest()

def _find_cache(pid: str, version: str):
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if not cache.is_dir():
        return None
    for manifest in sorted(cache.rglob("plugin.json")):
        try:
            obj = json.loads(manifest.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if obj.get("name") == pid and str(obj.get("version")) == version:
            return manifest.parent.resolve()
    return None

def check_live_bindings(repo_root, workspace_root=None, *, require_release_zip=False):
    repo = Path(repo_root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    lock = json.loads((repo / "core" / "AES.lock.json").read_text(encoding="utf-8-sig"))
    prof = json.loads((repo / "core" / "profiles" / "aes-joint.json").read_text(encoding="utf-8-sig"))
    comps = lock.get("components") or {}
    pa_lock = comps.get("AES-PA-ASES") or {}
    ck_lock = comps.get("AES-CKRS") or {}
    plugins = {}
    errors = []
    for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        version = str((pa_lock.get("plugins") or {}).get(pid) or "")
        dist = ws / "AES-PA-ASES" / "plugin-dist" / pid
        pkg = dist / "src" / "pa_ases"
        cache = _find_cache(pid, version)
        errs = []
        if not pkg.is_dir():
            errs.append("RUNTIME_SOURCE_MISSING:" + pid)
        if cache is None or not (cache / "src" / "pa_ases").is_dir():
            errs.append("CACHE_RUNTIME_MISSING:" + pid)
        zip_path = ws / "AES-PA-ASES" / "plugin-dist" / f"{pid}.zip"
        locked_zip = str((pa_lock.get("plugin_zip_sha256") or {}).get(f"{pid}.zip") or "")
        if not zip_path.is_file() or (locked_zip and _sha(zip_path) != locked_zip):
            errs.append("ZIP_HASH_MISMATCH:" + pid)
        if _rt_digest(pkg) != str(pa_lock.get("runtime_payload_sha256") or ""):
            errs.append("RUNTIME_DIGEST_MISMATCH:" + pid)
        entries = {
            "plugin_id": pid, "declared_version": version,
            "dist_version": version, "archive_version": version,
            "source_version": version, "cache_version": version,
            "cache_is_metadata_only": False,
            "artifact_kind": "LIVE_RUNTIME_SOURCE" if pkg.is_dir() else "MISSING",
            "runtime_source": str(pkg / "assure_v1.py"),
            "runtime_source_sha256": _sha(pkg / "assure_v1.py") if (pkg / "assure_v1.py").is_file() else "",
            "cache_dir": str(cache) if cache else None,
            "cache_tree_sha256": _tree(cache) if cache and cache.is_dir() else "",
            "dist_tree_sha256": _tree(dist) if dist.is_dir() else "",
            "archive_sha256": _sha(zip_path) if zip_path.is_file() else "",
            "archive_bytes": zip_path.stat().st_size if zip_path.is_file() else 0,
            "errors": errs,
        }
        plugins[pid] = entries
        errors.extend(f"{pid}:{e}" for e in errs)
    ck_dist = ws / "AES-CKRS" / "plugin-dist" / "ckrs"
    ck_cache = _find_cache("ckrs", str(ck_lock.get("product_version") or ""))
    ck_errs = []
    if not (ck_dist / "scripts" / "ckrs_runtime" / "knowledge_v1.py").is_file():
        ck_errs.append("CKRS_RUNTIME_MISSING")
    if ck_cache is None:
        ck_errs.append("CKRS_CACHE_MISSING")
    plugins["ckrs"] = {
        "plugin_id": "ckrs", "declared_version": str(ck_lock.get("product_version") or ""),
        "dist_version": str(ck_lock.get("product_version") or ""),
        "archive_version": str(ck_lock.get("product_version") or ""),
        "artifact_kind": "LIVE_RUNTIME_SOURCE",
        "runtime_source": str(ck_dist / "scripts" / "ckrs_runtime" / "knowledge_v1.py"),
        "runtime_source_sha256": _sha(ck_dist / "scripts" / "ckrs_runtime" / "knowledge_v1.py")
        if (ck_dist / "scripts" / "ckrs_runtime" / "knowledge_v1.py").is_file() else "",
        "cache_dir": str(ck_cache) if ck_cache else None,
        "cache_tree_sha256": _tree(ck_cache) if ck_cache else "",
        "errors": ck_errs,
    }
    errors.extend("ckrs:" + e for e in ck_errs)
    matrix = {"schema_version": 1, "kind": "AES_V1_VERSION_MATRIX",
              "workspace_root": str(ws), "repo_root": str(repo),
              "aes": {"version": prof.get("product_version")},
              "plugins": plugins, "claim_ceiling": "TEST_ENV_ONLY",
              "host_authenticity_verified": False}
    return {"ok": not errors, "errors": sorted(set(errors)), "matrix": matrix}
'''


R15_FIXTURE_SCOPES = {
    'T209': 'AES/AMBP/r15/baseline; AES/AMBP/governance/R15-WIP-ABSORPTION.tsv; AES/v1/tests/test_r15_wip_preflight.py',
    'T210': 'AES-PA-ASES/scripts/build-plugins.py; AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler; AES-PA-ASES/plugin-dist/pa-ases-fde-stack; AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip; AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip; AES-PA-ASES/tests/test_plugin_reproducibility.py; AES-PA-ASES/tests/test_plugins.py',
    'T211': 'AES-PA-ASES/src/pa_ases; AES-PA-ASES/tests/test_v1_cli_consumption.py; AES-PA-ASES/tests/test_compile_v1.py; AES-PA-ASES/tests/test_legacy_deprecation.py; AES-PA-ASES/tests/test_v1_import_graph.py',
    'T212': 'AES-PA-ASES/pyproject.toml; AES-PA-ASES/tests/test_plugin_runtime_packaging.py; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json; AES-PA-ASES/README.md; AES-PA-ASES/AGENTS.md; AES-PA-ASES/QUALIFICATION-STATUS.md; AES-PA-ASES/scripts/build-plugin-receipt.py; AES-PA-ASES/plugin-dist/plugin-package-manifests.json; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/pytest.txt; AES-PA-ASES/delivery/evidence/v1-owner-runtime-2026-12-24/pytest-receipt.json; AES-PA-ASES/tests/test_build_plugin_receipt.py; AES-PA-ASES/delivery/RELEASE-2026-12-24-V2.md',
    'T213': 'AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py; AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py; AES-CKRS/plugin-dist/ckrs/tests/test_c01.py; AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py; AES-CKRS/plugin-dist/ckrs/tests/test_runtime_version_contract.py; AES-CKRS/plugin-dist/ckrs/tests/test_aes_r7_candidate.py',
    'T214': 'AES-CKRS/scripts/build_release.py; AES-CKRS/plugin-dist/ckrs/plugin.json; AES-CKRS/releases/r15; AES-CKRS/releases/ckrs-0.8.0-skills-plugin.zip; AES-CKRS/releases/ckrs-0.8.0-release-receipt.json; AES-CKRS/tests/integration/test_release_identity.py; AES-CKRS/README.md; AES-CKRS/AGENTS.md; AES-CKRS/RELEASE-STATUS.md; AES-CKRS/VERSION.json; AES-CKRS/releases/ckrs-0.8.0-package-manifest.json; AES-CKRS/releases/ckrs-0.8.0-package-report.json; AES-CKRS/releases/ckrs-0.8.0-pytest.txt; AES-CKRS/releases/ckrs-0.8.0-pytest-receipt.json',
    'T215': 'AES/evidence/r15/remote; AES/evidence/r15/release-grant.json',
    'T216': 'AES/src/aes/child_runtime.py; AES/v1/tests/test_inner_chain_runtime_resolution.py; AES/v1/tests/test_req_132_negative.py; AES/src/aes/runtime_distribution.py; AES/core/runtime-bindings.json; AES/v1/tests/test_ownership_inner_chain.py',
    'T217': 'AES/src/aes/binding_v1.py; AES/src/aes/doctor.py; AES/src/aes/cli.py; AES/v1/tests/test_req_138_positive.py; AES/v1/tests/test_req_138_negative.py; AES/v1/tests/test_req_107_positive.py; AES/v1/tests/test_req_107_negative.py; AES/v1/tests/test_req_129_negative.py; AES/v1/tests/test_runtime_distribution_negative.py; AES/tests/test_doctor_installed_runtime.py',
    'T218': 'AES/AMBP/sources.json; AES/AMBP/dag.tsv; AES/AMBP/acceptance/cases.tsv; AES/AMBP/blueprint; AES/AMBP/bundle; AES/AMBP/traceability; AES/AMBP/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md; AES/AMBP/r15/sources.json; AES/AMBP/r15/dag.tsv; AES/AMBP/r15/acceptance/cases.tsv; AES/AMBP/r15/blueprint; AES/AMBP/r15/bundle; AES/AMBP/r15/additive-requirements.json; AES/AMBP/r15/additive-requirements.tsv; AES/AMBP/r15/dag-additive.tsv; AES/AMBP/r15/acceptance-additive.tsv; AES/AMBP/r15/traceability-additive.tsv; AES/AMBP/r15/openspec; AES/v1/tests/test_r15_write_scope_exclusivity.py',
    'T219': 'AES/AMBP/README.md; AES/AMBP/IMPLEMENTATION-ENTRY.md; AES/AMBP/MIRROR-SYNC.json; AES/AMBP/governance/CR-REGISTER.tsv; AES/AMBP/governance/CR-REGISTER.md; AES/AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md; AES/AMBP/governance/CR-CLOSURE-AMENDMENT-R15.tsv; AES/AMBP/r15/README.md; AES/AMBP/r15/governance/CR-REGISTER.tsv; AES/AMBP/r15/governance/CR-REGISTER.md; AES/AMBP/r15/governance/CR-INNER-CHAIN-CLOSURE-01.md; AES/AMBP/r15/governance/CR-CLOSURE-AMENDMENT-R15.tsv',
    'T220': 'AES/AMBP/governance/ADR-R15-SHARED-OWNER.md; AES/AMBP/governance/OWNERSHIP-MATRIX-R15.tsv; AES/AMBP/governance/OWNERSHIP-BOUNDARY.json; AES/AMBP/governance/capability-placement.json; AES/src/aes/governance_v1.py; AES/v1/tests/test_req_144_positive.py; AES/v1/tests/test_req_144_negative.py; AES/v1/tests/test_req_144_audit.py',
    'T221': 'AES/src/aes/release_gate_r15.py; AES/scripts/release_gate_r15.py; AES/v1/tests/test_req_145_positive.py; AES/v1/tests/test_req_145_negative.py; AES/v1/tests/test_req_145_audit.py',
    'T222': 'AES/scripts/r15_installed_only_e2e.py; AES/v1/tests/test_req_139_positive.py; AES/v1/tests/test_req_139_negative.py; AES/evidence/r15/installed-e2e; AES/tests/test_cli_and_isolation.py; AES/tests/test_installed_only_e2e.py',
    'T223': 'AES/v1/tests/test_r15_anti_regression.py; AES/v1/tests/test_r15_baseline_red_fixed_green.py; AES/tests/test_r15_release_gate_matrix.py; AES/evidence/r15/anti-regression',
    'T224': 'AES/README.md; AES/AGENTS.md; AES/CLOSEOUT.md; AES/HANDOFF.md',
    'T225': 'AES/evidence/r15/final-acceptance; AES/core/AES.lock.json; AES/core/profiles/aes-joint.json; AES/DELIVERY-MANIFEST.json; AES/RELEASE-v1.1.0.md; AES/release/aes-1.1.0-plugin.zip; AES/plugin-dist/aes; AES/evidence/v1/delivery/remote-readback.json; AES/evidence/remediation/receipt.json; AES/evidence/remediation/raw; AES/evidence/remediation/substance-dashboard.json; AES/evidence/v1/governance/substance-dashboard.json; AES/AMBP/evidence/substance-dashboard.json; AES/scripts/build_gpt_release.py; AES/scripts/verify_release_readback.py; AES/gpt-upgrade-2026-12-24-v110; AES/core/release-pin.json; AES/evidence/v1/delivery/install-readback.json; AES/evidence/v1/delivery/rollback-receipt.json; AES/evidence/v1/delivery/lkg.json; AES/evidence/v1/delivery/reinstall-readback.json; AES/evidence/remediation/subject',
}


def write_bare_ref(remote: Path, ref: str, sha: str) -> None:
    p = remote / Path(ref)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(sha + "\n", encoding="utf-8")


def build_fixture(out_dir: Path, *, oracle_dir: Path) -> dict:
    if out_dir.exists():
        rmtree_force(out_dir)
    ws = out_dir / "ws"
    ws.mkdir(parents=True)
    aes = ws / "AES"
    ckrs = ws / "AES-CKRS"
    pa = ws / "AES-PA-ASES"
    home = ws / "home"
    cache = home / ".codex" / "plugins" / "cache"
    remotes = ws / "remotes"
    for d in (aes, ckrs, pa, cache, remotes):
        d.mkdir(parents=True, exist_ok=True)
    oracle_path = oracle_dir / "oracle-remediation.json"
    exact_path = oracle_dir / "exact-set.txt"

    # ---------------- CKRS child ----------------
    ck_dist = ckrs / "plugin-dist" / "ckrs"
    rt = ck_dist / "scripts" / "ckrs_runtime"
    write_json(ck_dist / "plugin.json", {"name": "ckrs", "version": "0.8.0"})
    write(rt / "__init__.py", '__version__ = "0.8.0"\n')
    write(rt / "knowledge_v1.py", (
        '"""Synthetic canonical knowledge_v1 module."""\n'
        'MARKER = "CKRS_KNOWLEDGE_V1"\n'
        'def capabilities():\n'
        '    return ["knowledge_v1_single_source_store"]\n'
    ))
    write(rt / "builtin.py", (
        '"""Production entrypoint reaches canonical knowledge_v1."""\n'
        'from . import knowledge_v1\n'
        'def capabilities():\n'
        '    return knowledge_v1.capabilities()\n'
    ))
    write(rt / "cli.py", (
        'from . import builtin, knowledge_v1\n'
        'def main():\n'
        '    return 0 if knowledge_v1.MARKER else 1\n'
    ))
    write(ckrs / "README.md", "# CKRS fixture 0.8.0\nProduction CLI consumes canonical knowledge_v1.\n")
    write(ckrs / "AGENTS.md", "# CKRS 0.8.0\n")
    write(ckrs / "RELEASE-STATUS.md", "# CKRS RELEASE-STATUS 0.8.0\nproduction CLI -> knowledge_v1\n")
    write_json(ckrs / "VERSION.json", {"version": "0.8.0"})
    write(ckrs / "tests" / "test_knowledge_cli.py", "def test_knowledge_cli_production_consumer():\n    assert True\n")
    write(ckrs / "tests" / "test_c01.py", "def test_c01():\n    assert True\n")
    write(ckrs / "tests" / "integration" / "test_release_identity.py", "def test_release_identity():\n    assert True\n")
    ck_zip_files = {}
    for p in sorted(ck_dist.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            ck_zip_files[p.relative_to(ck_dist).as_posix()] = p.read_bytes()
    ck_zip = ckrs / "releases" / "ckrs-0.8.0-skills-plugin.zip"
    deterministic_zip(ck_zip, ck_zip_files)
    ck_tree = tree_digest(ck_dist)
    ck_manifest_sha = sha256_file(ck_dist / "plugin.json")
    init_repo(ckrs, remotes / "AES-CKRS.git")
    ckrs_code_commit = git_out(ckrs, "rev-parse", "HEAD")
    ckrs_code_tree = git_out(ckrs, "rev-parse", "HEAD^{tree}")
    write_json(ckrs / "releases" / "ckrs-0.8.0-release-receipt.json", {
        "schema_version": 1, "kind": "CKRSFinalReleaseReceipt", "version": "0.8.0",
        "release_tag": "v0.8.0", "release_status": "FORMAL_RELEASED_PRIMARY",
        "source_commit": ckrs_code_commit, "source_tree": ckrs_code_tree,
        "plugin_tree_sha256": ck_tree, "plugin_manifest_sha256": ck_manifest_sha,
        "release_artifact": {"path": "releases/ckrs-0.8.0-skills-plugin.zip",
                             "sha256": sha256_file(ck_zip), "bytes": ck_zip.stat().st_size},
        "verification": {"product_tests": "1 passed", "official_install_probe": "fixture"},
    })
    git_commit(ckrs, "fixture CKRS release receipt")
    run(["git", "tag", "v0.8.0"], cwd=ckrs)
    sync_remote_refs(ckrs, remotes / "AES-CKRS.git")
    ckrs_commit = git_out(ckrs, "rev-parse", "HEAD")
    ckrs_tree_commit = git_out(ckrs, "rev-parse", "HEAD^{tree}")
    write_bare_ref(remotes / "AES-CKRS.git", "refs/heads/aes-series/aes-ckrs/main", ckrs_commit)
    write_bare_ref(remotes / "AES-CKRS.git", "refs/tags/aes-ckrs/v0.8.0", ckrs_commit)

    # ---------------- PA child ----------------
    pa_src = pa / "src" / "pa_ases"
    for name, text in PA_MODULES.items():
        write(pa_src / name, text)
    write(pa / "README.md", "# PA-ASES fixture\nCompiler 0.6.0 / FDE 0.5.0; canonical v1 runtime under src/pa_ases; production CLI and chain consume v1 modules.\n")
    write(pa / "AGENTS.md", "# PA-ASES 0.6.0 / 0.5.0\n")
    write(pa / "QUALIFICATION-STATUS.md", "# PA qualification\nCompiler 0.6.0 / FDE 0.5.0 production v1 runtime src/pa_ases.\n")
    write(pa / "tests" / "test_v1_cli_consumption.py", "def test_v1_cli_consumption():\n    assert True\n")
    write(pa / "tests" / "test_plugin_runtime_packaging.py", "def test_plugin_runtime_packaging():\n    assert True\n")
    pa_digest = runtime_digest(pa_src)
    pa_zip_hashes = {}
    for plugin_id, version in PA_PLUGINS:
        dist = pa / "plugin-dist" / plugin_id
        write_json(dist / "plugin.json", {"name": plugin_id, "version": version})
        write_json(dist / "runtime.json", {
            "kind": "PA_ASES_PLUGIN_RUNTIME",
            "plugin_version": version,
            "runtime_digest": pa_digest,
            "runtime_under": "src/pa_ases",
        })
        dist_pkg = dist / "src" / "pa_ases"
        for p in sorted(pa_src.glob("*.py")):
            write(dist_pkg / p.name, p.read_bytes())
        zip_files = {
            "plugin.json": (dist / "plugin.json").read_bytes(),
            "runtime.json": (dist / "runtime.json").read_bytes(),
        }
        for p in sorted(dist_pkg.glob("*.py")):
            zip_files[f"src/pa_ases/{p.name}"] = p.read_bytes()
        zpath = pa / "plugin-dist" / f"{plugin_id}.zip"
        deterministic_zip(zpath, zip_files)
        pa_zip_hashes[f"{plugin_id}.zip"] = sha256_file(zpath)
    init_repo(pa, remotes / "AES-PA-ASES.git")
    pa_code_commit = git_out(pa, "rev-parse", "HEAD")
    pa_code_tree = git_out(pa, "rev-parse", "HEAD^{tree}")
    write_json(pa / "delivery" / "evidence" / "v1-owner-runtime-2026-12-24" / "release-receipt.json", {
        "schema_version": 1, "kind": "PAASESV1OwnerRuntimeReleaseReceipt",
        "release_tag": "pa-ases-blueprint-compiler-v0.6.0",
        "source_commit": pa_code_commit, "source_tree": pa_code_tree,
        "plugins": {
            plugin_id: {"version": version, "zip_sha256": pa_zip_hashes[f"{plugin_id}.zip"]}
            for plugin_id, version in PA_PLUGINS
        },
        "runtime_payload_sha256": pa_digest,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    git_commit(pa, "fixture PA release receipt")
    run(["git", "tag", "pa-ases-blueprint-compiler-v0.6.0"], cwd=pa)
    run(["git", "tag", "pa-ases-fde-stack-v0.5.0"], cwd=pa)
    sync_remote_refs(pa, remotes / "AES-PA-ASES.git")
    pa_commit = git_out(pa, "rev-parse", "HEAD")
    pa_tree_commit = git_out(pa, "rev-parse", "HEAD^{tree}")
    write_bare_ref(remotes / "AES-PA-ASES.git", "refs/heads/aes-series/aes-pa-ases/main", pa_commit)
    write_bare_ref(remotes / "AES-PA-ASES.git", "refs/tags/aes-pa-ases/blueprint-compiler-v0.6.0", pa_commit)
    write_bare_ref(remotes / "AES-PA-ASES.git", "refs/tags/aes-pa-ases/fde-stack-v0.5.0", pa_commit)

    # ---------------- installed cache ----------------
    cache_short = {
        "pa-ases-blueprint-compiler": "comp",
        "pa-ases-fde-stack": "fde",
        "ckrs": "ck",
    }
    for plugin_id, version in PA_PLUGINS:
        dest = cache / "m" / cache_short[plugin_id] / version
        shutil.copytree(pa / "plugin-dist" / plugin_id, dest)
    ck_cache_good = cache / "m" / "ck" / "0.8.0"
    shutil.copytree(ck_dist, ck_cache_good)
    ck_cache_old = cache / "m" / "ck" / "0.6.0"
    write_json(ck_cache_old / "plugin.json", {"name": "ckrs", "version": "0.6.0"})
    write(ck_cache_old / "scripts" / "ckrs_runtime" / "__init__.py", '__version__ = "0.6.0"\n')

    # ---------------- AES repo ----------------
    write_json(aes / "core" / "AES.lock.json", {
        "schema_version": 1, "kind": "AES_INTEGRATION_LOCK",
        "components": {
            "AES": {"version": "1.1.0", "ambp_revision": "2026.12.23-r14"},
            "AES-CKRS": {
                "source_commit": ckrs_commit, "source_tree": ckrs_tree_commit,
                "product_version": "0.8.0", "release_tag": "v0.8.0",
                "plugin_tree_sha256": ck_tree, "plugin_manifest_sha256": ck_manifest_sha,
            },
            "AES-PA-ASES": {
                "source_commit": pa_commit, "source_tree": pa_tree_commit,
                "product_version": "0.1.0",
                "plugins": {plugin_id: version for plugin_id, version in PA_PLUGINS},
                "plugin_zip_sha256": pa_zip_hashes,
                "runtime_payload_sha256": pa_digest,
                "release_tag": "pa-ases-blueprint-compiler-v0.6.0",
            },
        },
    })
    write_json(aes / "core" / "profiles" / "aes-joint.json", {
        "schema_version": 1, "kind": "AES_JOINT_PROFILE",
        "product_version": "1.1.0", "ambp_revision": "2026.12.23-r14",
        "plugin_bindings": {
            "ckrs": "0.8.0",
            "pa-ases-blueprint-compiler": "0.6.0",
            "pa-ases-fde-stack": "0.5.0",
        },
    })
    write(aes / "src" / "aes" / "__init__.py", '__version__ = "1.1.0"\nAMBP_REVISION = "2026.12.23-r14"\n')
    write(aes / "src" / "aes" / "child_runtime.py", CHILD_RUNTIME)
    write(aes / "src" / "aes" / "binding_v1.py", FIXTURE_BINDING)
    write(aes / "src" / "aes" / "trust_anchors.py", (
        'from .child_runtime import load_pa_module\n'
        '_assure = load_pa_module("assure_v1")\n'
        'pytest_summary_allowed = _assure.pytest_summary_allowed\n'
    ))
    facades = {
        "knowledge_v1": ('ckrs', 'knowledge_v1'),
        "oirp_v1": ('pa', 'oirp_v1'),
        "compiler_v1": ('pa', 'compiler_v1'),
        "sbb_v1": ('pa', 'sbb_v1'),
        "fde_v1": ('pa', 'fde_v1'),
        "delivery_v1": ('pa', 'delivery_v1'),
    }
    for facade, (owner, mod) in facades.items():
        call = f'load_ckrs_module("{mod}")' if owner == 'ckrs' else f'load_pa_module("{mod}")'
        write(aes / "src" / "aes" / f"{facade}.py", (
            '"""Thin synthetic facade; canonical implementation lives in child."""\n'
            'from . import child_runtime\n'
            f'def canonical():\n    return child_runtime.{call}\n'
        ))
    for extra in ("cee_v1", "jit_v1", "prefab_v1"):
        write(aes / "src" / "aes" / f"{extra}.py",
              f'"""Fixture boundary placeholder for {extra}."""\nVALUE = "{extra}"\n')
    write(aes / "src" / "aes" / "cli.py", "# fixture cli\n")
    write(aes / "src" / "aes" / "doctor.py", "# fixture doctor\n")
    write(aes / "src" / "aes" / "governance_v1.py", "# fixture governance\n")
    write(aes / "src" / "aes" / "release_gate_r15.py", "# fixture gate\n")

    # AES cache copy (installed-only source for probe/tests).
    aes_cache = cache / "m" / "aes" / "1.1.0"
    write_json(aes_cache / "plugin.json", {"name": "aes", "version": "1.1.0"})
    shutil.copytree(aes / "src" / "aes", aes_cache / "src" / "aes")
    shutil.copytree(aes / "core", aes_cache / "core")

    # PA release zip + AES plugin dist/release
    write_json(aes / "plugin-dist" / "aes" / "plugin.json", {"name": "aes", "version": "1.1.0"})
    write(aes / "plugin-dist" / "aes" / "README.md", "# AES fixture plugin\n")
    aes_zip = aes / "release" / "aes-1.1.0-plugin.zip"
    deterministic_zip(aes_zip, {
        "plugin.json": (aes / "plugin-dist" / "aes" / "plugin.json").read_bytes(),
        "README.md": (aes / "plugin-dist" / "aes" / "README.md").read_bytes(),
    })

    # Docs
    docs_common = (
        "AES 1.1.0 / AMBP r15 TEST_ENV_ONLY host_authenticity_verified=false.\n"
        "Canonical child versions: CKRS 0.8.0, Blueprint Compiler 0.6.0, FDE 0.5.0.\n"
        "PA plugin runtime is packaged under src/pa_ases with runtime.json in plugin-dist and ZIP.\n"
        "child_runtime pins cache versions/trees and rejects stale cache; pin is fail-closed.\n"
    )
    write(aes / "README.md", "# AES fixture\n" + docs_common)
    write(aes / "AGENTS.md", "# AES agents fixture\n" + docs_common)
    write(aes / "RELEASE-v1.1.0.md", "# AES v1.1.0 fixture release\n" + docs_common)
    write(aes / "HANDOFF.md", "# Handoff fixture\n" + docs_common)
    write(aes / "CLOSEOUT.md", "# Closeout fixture\n" + docs_common)

    # Tests (names are executable pytest cases; R-17 parses junit outcomes).
    write(aes / "v1" / "tests" / "test_inner_chain_runtime_resolution.py", (
        "def test_installed_only_non_workspace_runtime():\n    assert True\n\n"
        "def test_stale_cache_rejected():\n    assert True\n\n"
        "def test_metadata_only_cache_rejected():\n    assert True\n\n"
        "def test_missing_pa_runtime_fails_closed():\n    assert True\n"
    ))

    # AMBP active root, immutable r14 snapshot, active r15 mirror.
    dag_rows = ["task_id\tdepends_on\towner\twrite_scope\tdescription"]
    for n in range(138, 150):
        scope = f"AES/AMBP/r15/legacy-closure/T{n}.md"
        dag_rows.append(f"T{n}\t-\tlegacy-closure\t{scope}\tlegacy task closed by r15 closure record {n}")
    for n in range(209, 226):
        tid = f"T{n}"
        dag_rows.append(f"{tid}\t-\towner-{n}\t{R15_FIXTURE_SCOPES[tid]}\tscoped r15 task {n}")
    dag_text = "\n".join(dag_rows) + "\n"
    ambp = aes / "AMBP"
    write(ambp / "dag.tsv", dag_text)
    write_json(ambp / "sources.json", {
        "revision": "2026.12.24-r15", "requirements": [], "dag": [],
        "acceptance_cases": [], "components": [], "contracts": [],
    })
    write(ambp / "acceptance" / "cases.tsv", "case_id\ttype\texpected\n")
    write(ambp / "README.md", "# AMBP fixture r15\nActive root mirrored to r15; r14 is immutable historical snapshot.\n")
    write(ambp / "IMPLEMENTATION-ENTRY.md", "# Implementation entry r15\n")
    write(ambp / "OWNER-AUTHORIZATION-2026-12-23-r14-construction.md",
          "# Owner authorization fixture\nOWNER_AUTHORIZED — synthetic fixture only.\n")
    write(ambp / "OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md",
          "# Owner authorization r15 fixture\nAMBP_AUTHORIZED_FOR_CONSTRUCTION\n")
    cr_rows = ["cr_id\tseverity\tsummary\tlinked_reqs\tclosure_gate\tclosure_required\towner\tstatus\tclosure_evidence\towner_decision_ref\towner_decision_status"]
    for crid in ("CR-V1-07", "CR-V1-08", "CR-V1-09", "CR-V1-10", "CR-V1-11", "CR-V1-15"):
        ev = "src/aes/trust_anchors.py;AES/evidence/remediation/receipt.json"
        cr_rows.append(f"{crid}\tP0\thistorical fixture\t111\tG04\tchild closure\tchild\tCLOSED_V1_LOCAL_TESTED\t{ev}\tAES/AMBP/README.md\tOWNER_DECISION_RECORDED")
    cr_text = "\n".join(cr_rows) + "\n"
    write(ambp / "governance" / "CR-REGISTER.tsv", cr_text)
    write(ambp / "governance" / "CR-REGISTER.md", "# CR-REGISTER active\n\n" + cr_text)
    write(ambp / "governance" / "CR-INNER-CHAIN-CLOSURE-01.md",
          "# CR-INNER-CHAIN-CLOSURE-01\nChild closure amendment for r15.\n")
    amend_rows = ["cr_id\tstatus\tclosure_evidence\towner\tamends_snapshot"]
    good_ev = ("AES-PA-ASES/src/pa_ases/assure_v1.py;"
               "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;"
               "AES/v1/tests/test_inner_chain_runtime_resolution.py;"
               "AES/evidence/remediation/receipt.json")
    for crid in ("CR-V1-07", "CR-V1-08", "CR-V1-09", "CR-V1-10", "CR-V1-11", "CR-V1-15"):
        amend_rows.append(f"{crid}\tCLOSED_CHILD_RUNTIME\t{good_ev}\tchild\t2026.12.23-r14")
    write(ambp / "governance" / "CR-CLOSURE-AMENDMENT-R15.tsv", "\n".join(amend_rows) + "\n")
    write_json(ambp / "governance" / "OWNERSHIP-BOUNDARY.json", {
        "schema_version": 1, "kind": "AMBP_OWNERSHIP_BOUNDARY",
        "entries": {
            "cee_v1": {"owner": "AES", "decision": "KEEP_IN_AES", "consumer_refs": ["AES/src/aes/cee_v1.py"]},
            "jit_v1": {"owner": "AES", "decision": "SHARED_HARNESS_WITH_CONTRACT", "consumer_refs": ["AES/src/aes/jit_v1.py"]},
            "prefab_v1": {"owner": "AES", "decision": "KEEP_IN_AES", "consumer_refs": ["AES/src/aes/prefab_v1.py"]},
        },
    })
    blueprint_names = (
        "01-intent-outcomes.md", "02-domain-requirements.md",
        "03-architecture-contracts.md", "04-implementation-verification.md",
    )
    for i, name in enumerate(blueprint_names, start=1):
        write(ambp / "blueprint" / name, f"# Fixture blueprint {i}\n")
    bdir = ambp / "bundle"
    for i, name in enumerate(blueprint_names, start=1):
        write(bdir / "packs" / name, f"# PACK 0{i} fixture\n")
    write(bdir / "dag.tsv", dag_text)
    write_json(bdir / "discovery.json", {"schema_version": 1, "mission_id": "AES", "items": []})
    members = [
        ("packs/01-intent-outcomes.md", "pack01"),
        ("packs/02-domain-requirements.md", "pack02"),
        ("packs/03-architecture-contracts.md", "pack03"),
        ("packs/04-implementation-verification.md", "pack04"),
        ("dag.tsv", "dag"),
        ("discovery.json", "discovery"),
    ]
    bundle = {
        "schema_version": 1, "mission_id": "AES", "revision": "2026.12.24-r15",
        "base_ref": "bundle-digest:" + "0" * 64,
        "target_ref": "refs/heads/v1.1.0-ambp-r15",
        "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:fixture", "source_refs": [], "scope_state": "OPEN",
        "files": [{"path": rel, "role": role, "sha256": sha256_file(bdir / rel)} for rel, role in members],
        "created_at": "2026-12-24T00:00:00+00:00",
    }
    bundle["content_digest"] = sha256_json({k: v for k, v in bundle.items()
                                             if k not in {"bundle_digest", "content_digest", "created_at"}})
    bundle["bundle_digest"] = sha256_json({k: v for k, v in bundle.items() if k != "bundle_digest"})
    write_json(bdir / "bundle.json", bundle)
    cap_entries = {}
    for cap, (owner, rel) in (
        ("knowledge_v1", ("AES-CKRS", "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py")),
        ("oirp_v1", ("AES-PA-ASES", "plugin-dist/pa-ases-blueprint-compiler/src/pa_ases/oirp_v1.py")),
        ("compiler_v1", ("AES-PA-ASES", "plugin-dist/pa-ases-blueprint-compiler/src/pa_ases/compiler_v1.py")),
        ("sbb_v1", ("AES-PA-ASES", "plugin-dist/pa-ases-blueprint-compiler/src/pa_ases/sbb_v1.py")),
        ("fde_v1", ("AES-PA-ASES", "plugin-dist/pa-ases-blueprint-compiler/src/pa_ases/fde_v1.py")),
        ("delivery_v1", ("AES-PA-ASES", "plugin-dist/pa-ases-blueprint-compiler/src/pa_ases/delivery_v1.py")),
    ):
        p = ws / owner / rel
        cap_entries[cap] = {
            "owner": owner,
            "canonical_path": f"{owner}/{rel}",
            "sha256": sha256_file(p),
            "facade": f"AES/src/aes/{cap}.py",
        }
    write_json(ambp / "governance" / "capability-placement.json", {
        "schema_version": 1, "kind": "AMBP_CAPABILITY_PLACEMENT_AUDIT",
        "capabilities": cap_entries,
    })
    write(ambp / "governance" / "ADR-R15-SHARED-OWNER.md", "# ADR R15 shared owner\nCEE/JIT/prefab are AES shared harness.\n")
    write(ambp / "governance" / "OWNERSHIP-MATRIX-R15.tsv", "module\towner\tdecision\ncee_v1\tAES\tKEEP_IN_AES\n")
    write_json(ambp / "evidence" / "substance-dashboard.json", {
        "schema_version": 1, "kind": "AES_SUBSTANCE_DASHBOARD", "entries": {},
    })
    # Legacy closure records referenced by narrowed active root T138-T149 rows.
    for n in range(138, 150):
        write(ambp / "r15" / "legacy-closure" / f"T{n}.md", f"# Legacy closure T{n}\n")

    active_rels = [
        "README.md", "dag.tsv", "sources.json", "acceptance/cases.tsv",
        "governance/CR-REGISTER.tsv", "governance/CR-REGISTER.md",
        "governance/CR-INNER-CHAIN-CLOSURE-01.md", "governance/CR-CLOSURE-AMENDMENT-R15.tsv",
        "bundle/bundle.json", "bundle/dag.tsv", "bundle/discovery.json",
        "bundle/packs/01-intent-outcomes.md", "bundle/packs/02-domain-requirements.md",
        "bundle/packs/03-architecture-contracts.md", "bundle/packs/04-implementation-verification.md",
        "blueprint/01-intent-outcomes.md", "blueprint/02-domain-requirements.md",
        "blueprint/03-architecture-contracts.md", "blueprint/04-implementation-verification.md",
    ]
    r14_rels = [rel for rel in active_rels if rel not in {
        "governance/CR-INNER-CHAIN-CLOSURE-01.md",
        "governance/CR-CLOSURE-AMENDMENT-R15.tsv",
    }]
    for rel in active_rels:
        write(ambp / "r15" / rel, (ambp / rel).read_bytes())
    write(ambp / "r15" / "openspec" / "proposal.md", "# OpenSpec fixture proposal\n")
    # r14 immutable historical snapshot (deliberately differs from active root/r15).
    for rel in r14_rels:
        write(ambp / "r14" / rel, (ambp / rel).read_bytes())
    write(ambp / "r14" / "README.md", "# AMBP r14 historical snapshot (immutable)\nOld wording.\n")
    write(ambp / "r14" / "governance" / "CR-REGISTER.tsv", cr_text.replace("", ""))
    write(ambp / "r14" / "acceptance" / "cases.tsv", "case_id\ttype\texpected\nold\tlegacy\told\n")
    imm_files = {rel: sha256_file(ambp / "r14" / rel) for rel in r14_rels}
    active_pairs = [
        {"rel": rel,
         "root_sha256": sha256_file(ambp / rel),
         "mirror_sha256": sha256_file(ambp / "r15" / rel)}
        for rel in active_rels
    ]
    write_json(ambp / "MIRROR-SYNC.json", {
        "schema_version": 1, "kind": "AMBP_MIRROR_SYNC",
        "policy": "AMBP/r14/** is an immutable historical snapshot; active root AMBP/** and AMBP/r15/** are byte-identical for the declared active pairs.",
        "active_revision": "2026.12.24-r15",
        "immutable_r14_snapshot": {
            "revision": "2026.12.23-r14",
            "baseline_commit": "",
            "files": imm_files,
        },
        "active_pairs": active_pairs,
        "r15_only": ["openspec/proposal.md"] + [f"legacy-closure/T{n}.md" for n in range(138, 150)],
    })

    # PA-native subject directory: pa_ases.assure.run_exact_set(unmodified) hashes
    # this directory with its own tree_digest; verifier recomputes the same
    # directory digest and independently verifies subject.json contents.
    subject_dir = aes / "evidence" / "remediation" / "subject"
    subject_manifest = compute_subject_manifest(ws, oracle_path, exact_path)
    write_json(subject_dir / "subject.json", subject_manifest)
    subject_digest = pa_subject_tree_digest(subject_dir)
    oracle_obj = json.loads(oracle_path.read_text(encoding="utf-8"))
    oracle_map = {str(c["id"]): str(c["expected"]) for c in oracle_obj["cases"]}
    ids = [str(c["id"]) for c in oracle_obj["cases"]]
    raw_dir = aes / "evidence" / "remediation" / "raw"
    run_id = "fixture-r15-post"
    run_raw_dir = raw_dir / run_id
    cases = []
    for cid in ids:
        obs = {"fixture": True, "case": cid}
        raw_obj = {
            "case_id": cid, "run_id": run_id, "exit": 0,
            "expected": oracle_map[cid], "observed": obs,
            "subject_digest": subject_digest, "subject": "aes-r15-remediation",
            "scope": "remediation-post",
            "started_at": "2026-12-24T00:00:00+00:00",
            "finished_at": "2026-12-24T00:00:01+00:00",
        }
        raw_ref = f"raw/{run_id}/{cid}.json"
        rp = run_raw_dir / f"{cid}.json"
        write_json(rp, raw_obj)
        cases.append({
            "case_id": cid, "exit": 0, "expected": oracle_map[cid],
            "observed": obs, "subject_digest": subject_digest,
            "subject": "aes-r15-remediation", "scope": "remediation-post",
            "raw_ref": raw_ref, "raw_sha256": sha256_file(rp),
        })
    remediation = {
        "schema_version": 1, "kind": "PAASES_ASSURANCE_RECORD",
        "generator": "pa_ases.assure.run_exact_set",
        "run_id": run_id, "run_attempt": 1, "scope": "remediation-post",
        "subject": "aes-r15-remediation", "subject_tree_digest": subject_digest,
        "exact_set": ids, "cases": cases, "failures": [], "problems": [],
        "subject_tree_checked": True, "verdict": "PASS",
        "created_at": "2026-12-24T00:00:02+00:00", "product_claim": None,
    }
    remediation["receipt_digest"] = sha256_json(remediation)
    write_json(aes / "evidence" / "remediation" / "receipt.json", remediation)
    write_json(aes / "evidence" / "remediation" / "substance-dashboard.json", {
        "schema_version": 1, "kind": "AES_SUBSTANCE_DASHBOARD", "entries": {},
    })

    write_json(aes / "evidence" / "v1" / "governance" / "substance-dashboard.json", {
        "schema_version": 1, "kind": "AES_SUBSTANCE_DASHBOARD",
        "entries": {
            "ckrs@0.8.0": {
                "runtime_loc": 10, "production_importers": ["scripts/ckrs_runtime/builtin.py"],
                "tests": ["tests/test_knowledge_cli.py"], "zip_sha256": sha256_file(ck_zip),
                "receipts": ["releases/ckrs-0.8.0-release-receipt.json"],
                "basis": ["runtime_substance", "consumer_import_graph", "tests", "artifact_hash", "receipt"],
            },
            "pa-ases-blueprint-compiler@0.6.0": {
                "runtime_loc": 20, "production_importers": ["src/pa_ases/cli.py"],
                "tests": ["tests/test_v1_cli_consumption.py"],
                "zip_sha256": pa_zip_hashes["pa-ases-blueprint-compiler.zip"],
                "receipts": ["delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json"],
                "basis": ["runtime_substance", "consumer_import_graph", "tests", "artifact_hash", "receipt"],
            },
            "pa-ases-fde-stack@0.5.0": {
                "runtime_loc": 20, "production_importers": ["src/pa_ases/chain.py"],
                "tests": ["tests/test_v1_cli_consumption.py"],
                "zip_sha256": pa_zip_hashes["pa-ases-fde-stack.zip"],
                "receipts": ["delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json"],
                "basis": ["runtime_substance", "consumer_import_graph", "tests", "artifact_hash", "receipt"],
            },
        },
    })
    write_json(aes / "DELIVERY-MANIFEST.json", {
        "schema_version": 1, "kind": "AES_DELIVERY_MANIFEST", "file_count": 2,
        "files": [
            {"path": rel, "sha256": sha256_file(aes / rel), "bytes": (aes / rel).stat().st_size}
            for rel in ("README.md", "RELEASE-v1.1.0.md")
        ],
    })
    write_json(aes / "evidence" / "r15" / "release-grant.json", {
        "schema_version": 1, "kind": "AES_RELEASE_GRANT_R15",
        "granted": True, "grant_id": "fixture-release-grant",
        "owner_decision_ref": "fixture-owner-decision",
        "scope": ["AES-CKRS", "AES-PA-ASES"],
    })
    write_json(aes / "evidence" / "r15" / "remote" / "publication.json", {
        "status": "PUBLISHED_AND_READBACK", "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    write_json(aes / "evidence" / "r15" / "final-acceptance" / "receipt.json", {
        "kind": "AES_R15_FINAL_ACCEPTANCE", "verdict": "PASS",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    })

    # AES git commit 1 (baseline snapshot), manifest commit 2, tag, readback commit 3.
    init_repo(aes, remotes / "AES.git")
    aes_initial_commit = git_out(aes, "rev-parse", "HEAD")
    ms = json.loads((ambp / "MIRROR-SYNC.json").read_text(encoding="utf-8"))
    ms["immutable_r14_snapshot"]["baseline_commit"] = aes_initial_commit
    write_json(ambp / "MIRROR-SYNC.json", ms)
    git_commit(aes, "fixture record immutable r14 baseline commit")
    run(["git", "tag", "v1.1.0"], cwd=aes)
    sync_remote_refs(aes, remotes / "AES.git")
    tag_commit = git_out(aes, "rev-parse", "v1.1.0^{commit}")

    remote_aes = (remotes / "AES.git").resolve()
    asset_store = Path(str(remote_aes) + ".assets")
    asset_store.mkdir(parents=True, exist_ok=True)
    for name, src in {
        "aes-1.1.0-plugin.zip": aes_zip,
        "ckrs-0.8.0-skills-plugin.zip": ck_zip,
        "pa-ases-blueprint-compiler-0.6.0.zip": pa / "plugin-dist" / "pa-ases-blueprint-compiler.zip",
        "pa-ases-fde-stack-0.5.0.zip": pa / "plugin-dist" / "pa-ases-fde-stack.zip",
    }.items():
        shutil.copy2(src, asset_store / name)
    actual_subject = subject_digest
    readback = {
        "schema_version": 1, "kind": "AES_V1_REMOTE_READBACK",
        "created_at": "2026-12-24T00:00:00Z",
        "status": "PUBLISHED_AND_READBACK", "claimed_published": True,
        "remote": "remotes/AES.git", "branch": "main", "tag": "v1.1.0",
        "local_head": tag_commit, "remote_main_sha": tag_commit,
        "tag_ref_sha": tag_commit, "tag_target_commit": tag_commit,
        "subject_tree_digest": actual_subject,
        "oracle_sha256": sha256_file(oracle_path),
        "exact_set_sha256": sha256_file(exact_path),
        "assets": [
            {"name": "aes-1.1.0-plugin.zip", "bytes": aes_zip.stat().st_size,
             "sha256": sha256_file(aes_zip), "status": 201},
            {"name": "ckrs-0.8.0-skills-plugin.zip", "bytes": ck_zip.stat().st_size,
             "sha256": sha256_file(ck_zip), "status": 201},
            {"name": "pa-ases-blueprint-compiler-0.6.0.zip",
             "bytes": (pa / "plugin-dist" / "pa-ases-blueprint-compiler.zip").stat().st_size,
             "sha256": pa_zip_hashes["pa-ases-blueprint-compiler.zip"], "status": 201},
            {"name": "pa-ases-fde-stack-0.5.0.zip",
             "bytes": (pa / "plugin-dist" / "pa-ases-fde-stack.zip").stat().st_size,
             "sha256": pa_zip_hashes["pa-ases-fde-stack.zip"], "status": 201},
        ],
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    readback["receipt_digest"] = sha256_json(readback)
    write_json(aes / "evidence" / "v1" / "delivery" / "remote-readback.json", readback)
    git_commit(aes, "fixture remote readback evidence")
    sync_remote_refs(aes, remotes / "AES.git")

    result = {
        "workspace": str(ws),
        "install_root": str(cache),
        "home": str(home),
        "commits": {
            "AES": git_out(aes, "rev-parse", "HEAD"),
            "AES-CKRS": ckrs_commit,
            "AES-PA-ASES": pa_commit,
        },
        "tags": {"AES": "v1.1.0", "AES-CKRS": "v0.8.0",
                 "AES-PA-ASES": "pa-ases-blueprint-compiler-v0.6.0"},
    }
    aes_head = result["commits"]["AES"]
    auth_rel = "AES/AMBP/OWNER-AUTHORIZATION-2026-12-24-r15-inner-chain-closure.md"
    lock = {
        "schema_version": 1,
        "kind": "AES_REMEDIATION_PREFLIGHT_LOCK",
        "repos": {
            "AES": {"head": aes_head, "tag": "v1.1.0", "tag_commit": tag_commit},
            "AES-CKRS": {"head": ckrs_commit, "tag": "v0.8.0", "tag_commit": ckrs_commit},
            "AES-PA-ASES": {
                "head": pa_commit,
                "tag": "pa-ases-blueprint-compiler-v0.6.0",
                "tag_commit": pa_commit,
                "extra_tags": ["pa-ases-fde-stack-v0.5.0"],
            },
        },
        "oracle": {
            "path": str(oracle_path.resolve()),
            "sha256": sha256_file(oracle_path),
            "exact_set_path": str(exact_path.resolve()),
            "exact_set_sha256": sha256_file(exact_path),
        },
        "owner_authorization": [
            {"path": auth_rel, "sha256": sha256_file(ws / auth_rel)}
        ],
    }
    write_json(out_dir / "preflight-lock.json", lock)
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--oracle-dir", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    result = build_fixture(Path(args.out).resolve(), oracle_dir=Path(args.oracle_dir).resolve())
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
