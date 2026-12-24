"""Read-only integrity, package rebuild-to-temp, and provenance probe."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path


def find_workspace(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "AES").is_dir() and (p / "AES-CKRS").is_dir() and (p / "AES-PA-ASES").is_dir():
            return p
    raise RuntimeError("workspace not found")


HERE = Path(__file__).resolve().parent
WS = find_workspace(HERE)
TMP_ROOT = HERE / "tmp"
TMP_ROOT.mkdir(exist_ok=True)
PA_V1 = ("oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "assure_v1", "delivery_v1")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def run(cmd: list[str], cwd: Path) -> dict:
    cp = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    return {
        "cmd": cmd,
        "cwd": str(cwd),
        "returncode": cp.returncode,
        "stdout": cp.stdout.strip(),
        "stderr": cp.stderr.strip(),
    }


def git_info(repo: Path, tag_names: tuple[str, ...]) -> dict:
    tags = {}
    for tag in tag_names:
        tags[tag] = {
            "ref": run(["git", "rev-parse", f"refs/tags/{tag}"], repo),
            "commit": run(["git", "rev-list", "-n", "1", tag], repo),
            "type": run(["git", "cat-file", "-t", tag], repo),
        }
    return {
        "status_porcelain": run(["git", "status", "--porcelain"], repo),
        "head": run(["git", "rev-parse", "HEAD"], repo),
        "head_tree": run(["git", "rev-parse", "HEAD^{tree}"], repo),
        "branch": run(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo),
        "head_subject": run(["git", "show", "-s", "--format=%H%n%T%n%D%n%s", "HEAD"], repo),
        "describe_exact": run(["git", "describe", "--tags", "--exact-match", "HEAD"], repo),
        "tags": tags,
    }


def zip_summary(path: Path) -> dict:
    if not path.is_file():
        return {"exists": False, "path": str(path)}
    with zipfile.ZipFile(path) as zf:
        infos = zf.infolist()
        rows = []
        for info in infos:
            data = zf.read(info.filename)
            rows.append({
                "name": info.filename,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "date_time": list(info.date_time),
            })
    return {
        "exists": True,
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "file_count": len(rows),
        "members": rows,
    }


def compare_zip_to_dir(archive: Path, directory: Path, *, strip_prefix: str = "") -> dict:
    with zipfile.ZipFile(archive) as zf:
        zm = {}
        for info in zf.infolist():
            name = info.filename
            if strip_prefix and name.startswith(strip_prefix):
                name = name[len(strip_prefix):]
            zm[name] = zf.read(info.filename)
    dm = {
        p.relative_to(directory).as_posix(): p.read_bytes()
        for p in directory.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc", ".pyo")
    }
    return {
        "archive": str(archive),
        "directory": str(directory),
        "zip_files": len(zm),
        "dir_files": len(dm),
        "only_in_zip": sorted(set(zm) - set(dm)),
        "only_in_dir": sorted(set(dm) - set(zm)),
        "different_bytes": sorted(k for k in (set(zm) & set(dm)) if zm[k] != dm[k]),
    }


def load_module_from_path(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def rebuild_ckrs(actual_zip: Path) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="rebuild_ckrs_", dir=TMP_ROOT))
    # The real builder computes archive.relative_to(ROOT); redirect its ROOT
    # to an isolated copy so no repository path can be written.
    shutil.copytree(
        WS / "AES-CKRS/plugin-dist/ckrs",
        tmp / "plugin-dist/ckrs",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )
    mod = load_module_from_path("ckrs_build_release_probe", WS / "AES-CKRS/scripts/build_release.py")
    mod.ROOT = tmp
    mod.PLUGIN = tmp / "plugin-dist/ckrs"
    mod.RELEASES = tmp / "releases"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod.main()
    built = tmp / "releases" / actual_zip.name
    manifest = json.loads(
        (tmp / "releases/ckrs-0.7.0-package-manifest.json").read_text(encoding="utf-8")
    )
    report = json.loads(
        (tmp / "releases/ckrs-0.7.0-package-report.json").read_text(encoding="utf-8")
    )
    return {
        "tmp": str(tmp),
        "returncode": rc,
        "built_bytes": built.stat().st_size,
        "built_sha256": sha256_file(built),
        "actual_sha256": sha256_file(actual_zip),
        "byte_identical": built.read_bytes() == actual_zip.read_bytes(),
        "built_manifest_files": manifest["file_count"],
        "built_report": report,
        "stdout": buf.getvalue().strip(),
    }


def rebuild_pa(actual_zips: tuple[Path, Path]) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="rebuild_pa_", dir=TMP_ROOT))
    mod = load_module_from_path("pa_build_plugins_probe", WS / "AES-PA-ASES/scripts/build-plugins.py")
    mod.OUT = tmp / "plugin-dist"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod.main()
    rows = {}
    for actual in actual_zips:
        built = tmp / "plugin-dist" / actual.name
        rows[actual.name] = {
            "actual_sha256": sha256_file(actual),
            "built_sha256": sha256_file(built),
            "byte_identical": built.read_bytes() == actual.read_bytes(),
            "actual_bytes": actual.stat().st_size,
            "built_bytes": built.stat().st_size,
        }
    return {
        "tmp": str(tmp),
        "returncode": rc,
        "archives": rows,
        "stdout": buf.getvalue().strip().splitlines(),
    }


def cache_row(path: Path) -> dict:
    row = {"path": str(path), "exists": path.is_dir()}
    if not path.is_dir():
        return row
    pj = path / "plugin.json"
    if pj.is_file():
        try:
            row["plugin_version"] = json.loads(pj.read_text(encoding="utf-8-sig")).get("version")
        except Exception as exc:
            row["plugin_version_error"] = str(exc)
        row["plugin_json_sha256"] = sha256_file(pj)
    kp = path / "scripts/ckrs_runtime/knowledge_v1.py"
    row["knowledge_v1_exists"] = kp.is_file()
    if kp.is_file():
        row["knowledge_v1_sha256"] = sha256_file(kp)
        row["knowledge_v1_bytes"] = kp.stat().st_size
    row["child_runtime_exists"] = (path / "runtime/src/aes/child_runtime.py").is_file()
    row["pa_ases_runtime_exists"] = any(
        p.is_file() and p.suffix == ".py"
        for base in (path / "src/pa_ases", path / "runtime/src/pa_ases", path / "pa_ases")
        if base.is_dir()
        for p in base.rglob("*")
    )
    row["file_count"] = sum(1 for p in path.rglob("*") if p.is_file())
    return row


result: dict = {
    "workspace": str(WS),
    "git": {
        "AES": git_info(WS / "AES", ("v1.0.0",)),
        "AES-CKRS": git_info(WS / "AES-CKRS", ("v0.7.0", "v0.6.0")),
        "AES-PA-ASES": git_info(
            WS / "AES-PA-ASES",
            ("pa-ases-blueprint-compiler-v0.5.0", "pa-ases-fde-stack-v0.4.0"),
        ),
    },
    "runtime_hashes": {},
    "archives": {},
    "rebuild": {},
    "zip_vs_dir": {},
    "caches": {},
    "lock_manifest_consistency": {},
}

# Runtime file hashes across source, AES adapter, plugin-dist, local plugins, cache.
hash_sources = {
    "ckrs_knowledge_v1_repo": WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
    "ckrs_knowledge_v1_local_fullstack": WS / "codex-local-plugins/fullstack-v100/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
    "ckrs_knowledge_v1_cache_current": Path.home() / ".codex/plugins/cache/aes-current-v100-20261224/ckrs/0.7.0/scripts/ckrs_runtime/knowledge_v1.py",
    "aes_child_runtime_src": WS / "AES/src/aes/child_runtime.py",
    "aes_child_runtime_plugin_dist": WS / "AES/plugin-dist/aes/runtime/src/aes/child_runtime.py",
    "aes_knowledge_adapter_src": WS / "AES/src/aes/knowledge_v1.py",
    "aes_knowledge_adapter_plugin_dist": WS / "AES/plugin-dist/aes/runtime/src/aes/knowledge_v1.py",
}
for mod in PA_V1:
    hash_sources[f"pa_{mod}_repo"] = WS / "AES-PA-ASES/src/pa_ases" / f"{mod}.py"
for mod in ("oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1"):
    hash_sources[f"aes_{mod}_adapter_src"] = WS / "AES/src/aes" / f"{mod}.py"
    hash_sources[f"aes_{mod}_adapter_plugin_dist"] = WS / "AES/plugin-dist/aes/runtime/src/aes" / f"{mod}.py"
for key, path in hash_sources.items():
    result["runtime_hashes"][key] = {
        "path": str(path),
        "exists": path.is_file(),
        "bytes": path.stat().st_size if path.is_file() else None,
        "sha256": sha256_file(path) if path.is_file() else None,
    }

# Archives.
ckrs_zip = WS / "AES-CKRS/releases/ckrs-0.7.0-skills-plugin.zip"
pa_bp_zip = WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler.zip"
pa_fde_zip = WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack.zip"
aes_zip = WS / "AES/release/aes-1.0.0-plugin.zip"
for key, zp in {
    "ckrs_0_7_0": ckrs_zip,
    "pa_blueprint_compiler_0_5_0": pa_bp_zip,
    "pa_fde_stack_0_4_0": pa_fde_zip,
    "aes_1_0_0": aes_zip,
}.items():
    result["archives"][key] = zip_summary(zp)

# Presence tests inside each archive.
with zipfile.ZipFile(ckrs_zip) as zf:
    ck_names = set(zf.namelist())
    result["archives"]["ckrs_0_7_0"]["contains_knowledge_v1"] = (
        "scripts/ckrs_runtime/knowledge_v1.py" in ck_names
    )
    result["archives"]["ckrs_0_7_0"]["contains_tests"] = any(n.startswith("tests/") for n in ck_names)
for key in ("pa_blueprint_compiler_0_5_0", "pa_fde_stack_0_4_0"):
    names = [m["name"] for m in result["archives"][key]["members"]]
    result["archives"][key]["python_members"] = [n for n in names if n.endswith(".py")]
    result["archives"][key]["scripts_members"] = [n for n in names if "/scripts/" in n or n.startswith("scripts/")]
    result["archives"][key]["contains_pa_ases_runtime"] = any(
        "pa_ases" in n and n.endswith(".py") for n in names
    )
with zipfile.ZipFile(aes_zip) as zf:
    a_names = set(zf.namelist())
    result["archives"]["aes_1_0_0"]["contains_child_ckrs_runtime"] = any(
        "ckrs_runtime" in n for n in a_names
    )
    result["archives"]["aes_1_0_0"]["contains_child_pa_runtime"] = any(
        n.endswith("pa_ases/__init__.py") or "/pa_ases/" in n for n in a_names
    )

# Rebuild in lane-local temp and compare without touching repositories.
result["rebuild"]["ckrs"] = rebuild_ckrs(ckrs_zip)
result["rebuild"]["pa"] = rebuild_pa((pa_bp_zip, pa_fde_zip))

# ZIP vs checked-in plugin-dist / local plugin dirs.
result["zip_vs_dir"] = {
    "ckrs_repo_plugin_dist": compare_zip_to_dir(ckrs_zip, WS / "AES-CKRS/plugin-dist/ckrs"),
    "pa_bp_repo_plugin_dist": compare_zip_to_dir(
        pa_bp_zip, WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
        strip_prefix="pa-ases-blueprint-compiler/",
    ),
    "pa_fde_repo_plugin_dist": compare_zip_to_dir(
        pa_fde_zip, WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
        strip_prefix="pa-ases-fde-stack/",
    ),
    "aes_repo_plugin_dist": compare_zip_to_dir(aes_zip, WS / "AES/plugin-dist/aes", strip_prefix="aes/"),
    "ckrs_local_fullstack": compare_zip_to_dir(
        ckrs_zip, WS / "codex-local-plugins/fullstack-v100/ckrs"
    ),
    "pa_bp_local_fullstack": compare_zip_to_dir(
        pa_bp_zip, WS / "codex-local-plugins/fullstack-v100/pa-ases-blueprint-compiler",
        strip_prefix="pa-ases-blueprint-compiler/",
    ),
    "pa_fde_local_fullstack": compare_zip_to_dir(
        pa_fde_zip, WS / "codex-local-plugins/fullstack-v100/pa-ases-fde-stack",
        strip_prefix="pa-ases-fde-stack/",
    ),
    "aes_local_fullstack": compare_zip_to_dir(
        aes_zip, WS / "codex-local-plugins/fullstack-v100/aes", strip_prefix="aes/"
    ),
}

# Cache observations relevant to resolver fallback.
cache_root = Path.home() / ".codex/plugins/cache"
for key, path in {
    "ckrs_local_0_6_0": cache_root / "ckrs-local/ckrs/0.6.0",
    "ckrs_current_0_7_0": cache_root / "aes-current-v100-20261224/ckrs/0.7.0",
    "ckrs_fullstack_0_7_0": cache_root / "aes-fullstack-v100/ckrs/0.7.0",
    "aes_current_1_0_0": cache_root / "aes-current-v100-20261224/aes/1.0.0",
    "aes_fullstack_1_0_0": cache_root / "aes-fullstack-v100/aes/1.0.0",
    "pa_bp_current_0_5_0": cache_root / "aes-current-v100-20261224/pa-ases-blueprint-compiler/0.5.0",
    "pa_bp_fullstack_0_5_0": cache_root / "aes-fullstack-v100/pa-ases-blueprint-compiler/0.5.0",
    "pa_bp_legacy_0_4_0": cache_root / "pa-ases-aes-local/pa-ases-blueprint-compiler/0.4.0",
}.items():
    result["caches"][key] = cache_row(path)

# Manifest / receipt / lock direct comparisons.
ckrs_manifest = json.loads(
    (WS / "AES-CKRS/releases/ckrs-0.7.0-package-manifest.json").read_text(encoding="utf-8")
)
ckrs_receipt = json.loads(
    (WS / "AES-CKRS/releases/ckrs-0.7.0-release-receipt.json").read_text(encoding="utf-8")
)
aes_lock = json.loads((WS / "AES/core/AES.lock.json").read_text(encoding="utf-8"))
profile = json.loads((WS / "AES/core/profiles/aes-joint.json").read_text(encoding="utf-8"))
with zipfile.ZipFile(ckrs_zip) as zf:
    member_rows = {
        info.filename: {
            "bytes": len(zf.read(info.filename)),
            "sha256": sha256_bytes(zf.read(info.filename)),
        }
        for info in zf.infolist()
    }
manifest_rows = {r["path"]: {"bytes": r["bytes"], "sha256": r["sha256"]} for r in ckrs_manifest["files"]}
result["lock_manifest_consistency"] = {
    "ckrs_zip_sha_matches_manifest": sha256_file(ckrs_zip) == ckrs_manifest["archive_sha256"],
    "ckrs_zip_sha_matches_receipt": sha256_file(ckrs_zip) == ckrs_receipt["release_artifact"]["sha256"],
    "ckrs_bytes_matches_manifest": ckrs_zip.stat().st_size == ckrs_manifest["archive_bytes"],
    "ckrs_bytes_matches_receipt": ckrs_zip.stat().st_size == ckrs_receipt["release_artifact"]["bytes"],
    "ckrs_manifest_file_count": ckrs_manifest["file_count"],
    "ckrs_zip_member_count": len(member_rows),
    "ckrs_manifest_members_equal_zip": manifest_rows == member_rows,
    "ckrs_knowledge_v1_in_manifest": manifest_rows.get(
        "scripts/ckrs_runtime/knowledge_v1.py"
    ),
    "ckrs_knowledge_v1_on_disk": {
        "bytes": (WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py").stat().st_size,
        "sha256": sha256_file(WS / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"),
    },
    "lock_ckrs_commit": aes_lock["components"]["AES-CKRS"]["source_commit"],
    "lock_ckrs_tree": aes_lock["components"]["AES-CKRS"]["source_tree"],
    "lock_pa_commit": aes_lock["components"]["AES-PA-ASES"]["source_commit"],
    "lock_pa_tree": aes_lock["components"]["AES-PA-ASES"]["source_tree"],
    "lock_pa_zip_hashes": aes_lock["components"]["AES-PA-ASES"]["plugin_zip_sha256"],
    "actual_pa_zip_hashes": {
        pa_bp_zip.name: sha256_file(pa_bp_zip),
        pa_fde_zip.name: sha256_file(pa_fde_zip),
    },
    "lock_ckrs_zip_matches": (
        sha256_file(ckrs_zip) == ckrs_receipt["release_artifact"]["sha256"]
        and sha256_file(ckrs_zip) == ckrs_manifest["archive_sha256"]
    ),
    "lock_pa_zips_match": all(
        aes_lock["components"]["AES-PA-ASES"]["plugin_zip_sha256"][name]
        == sha256_file(WS / "AES-PA-ASES/plugin-dist" / name)
        for name in ("pa-ases-blueprint-compiler.zip", "pa-ases-fde-stack.zip")
    ),
    "profile_plugin_bindings": profile["plugin_bindings"],
    "profile_ckrs_tree": profile["ckrs_plugin_tree_sha256"],
}

out = HERE / "integrity.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "out": str(out),
    "ckrs_zip": {
        "sha256": result["archives"]["ckrs_0_7_0"]["sha256"],
        "files": result["archives"]["ckrs_0_7_0"]["file_count"],
        "contains_knowledge_v1": result["archives"]["ckrs_0_7_0"]["contains_knowledge_v1"],
        "rebuild_identical": result["rebuild"]["ckrs"]["byte_identical"],
    },
    "pa_blueprint_zip": {
        "sha256": result["archives"]["pa_blueprint_compiler_0_5_0"]["sha256"],
        "files": result["archives"]["pa_blueprint_compiler_0_5_0"]["file_count"],
        "python_members": result["archives"]["pa_blueprint_compiler_0_5_0"]["python_members"],
        "contains_pa_ases_runtime": result["archives"]["pa_blueprint_compiler_0_5_0"]["contains_pa_ases_runtime"],
    },
    "pa_fde_zip": {
        "sha256": result["archives"]["pa_fde_stack_0_4_0"]["sha256"],
        "files": result["archives"]["pa_fde_stack_0_4_0"]["file_count"],
        "python_members": result["archives"]["pa_fde_stack_0_4_0"]["python_members"],
        "contains_pa_ases_runtime": result["archives"]["pa_fde_stack_0_4_0"]["contains_pa_ases_runtime"],
    },
    "aes_zip": {
        "sha256": result["archives"]["aes_1_0_0"]["sha256"],
        "files": result["archives"]["aes_1_0_0"]["file_count"],
        "contains_child_ckrs_runtime": result["archives"]["aes_1_0_0"]["contains_child_ckrs_runtime"],
        "contains_child_pa_runtime": result["archives"]["aes_1_0_0"]["contains_child_pa_runtime"],
    },
    "pa_rebuild_identical": {
        k: v["byte_identical"] for k, v in result["rebuild"]["pa"]["archives"].items()
    },
    "zip_vs_dir_mismatches": {
        k: {
            "zip_files": v["zip_files"],
            "dir_files": v["dir_files"],
            "only_in_zip": len(v["only_in_zip"]),
            "only_in_dir": len(v["only_in_dir"]),
            "different_bytes": len(v["different_bytes"]),
        }
        for k, v in result["zip_vs_dir"].items()
    },
    "lock_manifest_consistency": result["lock_manifest_consistency"],
}, ensure_ascii=False, indent=2))
