"""Read-only doctor checks for the PA-ASES handoff state.

The doctor never writes, never touches the network and never lets a missing
path escape as a traceback.  Each check is a small independent observable so a
handoff can be inspected while it is still incomplete.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .deliver import verify_install
from .util import read_json, sha256_file

SCHEMA_VERSION = 1
PRODUCT = "PRODUCT_HOLD"

IGNORED_FILES = {"install-receipt.json", ".codex-remote-plugin-install.json"}
IGNORED_DIRS = {".codex-plugin", "__pycache__"}


def _mark(problems: list[str], code: str) -> None:
    if code not in problems:
        problems.append(code)


def _result(ok: bool, message_zh: str, codes: list[str],
            **fields) -> dict:
    detail = {"message_zh": message_zh, **fields}
    if codes:
        detail["problem"] = codes[0]
        detail["problems"] = list(codes)
    return {"ok": bool(ok), "detail": detail}


def _guarded(name: str, fn, problems: list[str]) -> dict:
    """Run one check without ever leaking a traceback from ``doctor``."""
    try:
        result = fn()
        for code in result.get("detail", {}).get("problems", []):
            _mark(problems, code)
        return result
    except Exception as exc:  # noqa: BLE001 - doctor must stay observable
        code = f"{name.upper()}_CHECK_FAILED"
        _mark(problems, code)
        return _result(False, f"{name} 檢查失敗（{type(exc).__name__}）：{exc}",
                       [code])


def _check_ambp(ambp: Path, problems: list[str]) -> dict:
    codes: list[str] = []
    if not ambp.exists():
        codes.append("AMBP_PATH_MISSING")
        return _result(False, f"AMBP 路徑不存在：{ambp}", codes,
                       revision=None, spec_sha=None)
    target = ambp / "ACTIVE-TARGET.json"
    if not target.is_file():
        codes.append("ACTIVE_TARGET_MISSING")
        return _result(False, f"缺 ACTIVE-TARGET.json：{target}", codes,
                       revision=None, spec_sha=None)
    try:
        doc = read_json(target)
    except Exception as exc:  # noqa: BLE001
        codes.append("ACTIVE_TARGET_INVALID")
        return _result(False, f"ACTIVE-TARGET.json 無法讀取：{exc}", codes,
                       revision=None, spec_sha=None)
    if not isinstance(doc, dict):
        codes.append("ACTIVE_TARGET_INVALID")
        return _result(False, "ACTIVE-TARGET.json 不是物件", codes,
                       revision=None, spec_sha=None)

    revision = doc.get("revision")
    spec_sha = doc.get("spec_sha256")
    product = doc.get("product")
    release_allowed = doc.get("release_allowed")
    expected = doc.get("candidate_manifest_sha256")

    if not isinstance(revision, str) or not revision.strip():
        codes.append("REVISION_MISSING")
    if product != PRODUCT:
        codes.append("PRODUCT_NOT_HOLD")
    if release_allowed is not False:
        codes.append("RELEASE_ALLOWED_WITH_HOLD")
    if not isinstance(expected, str) or not expected.strip():
        codes.append("CANDIDATE_MANIFEST_SHA_MISSING")

    candidates: list[Path] = []
    local_root = doc.get("local_root")
    if isinstance(local_root, str) and local_root.strip():
        base = Path(local_root)
        if not base.is_absolute():
            base = ambp / base
        candidates.append(base / "governance" / "manifest.json")
    candidates.append(ambp / "governance" / "manifest.json")

    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = os.path.normcase(os.path.abspath(str(candidate)))
        if key not in seen:
            seen.add(key)
            unique.append(candidate)

    hashes: list[dict] = []
    for candidate in unique:
        if candidate.is_file():
            try:
                hashes.append({"path": str(candidate),
                               "sha256": sha256_file(candidate)})
            except OSError as exc:
                hashes.append({"path": str(candidate),
                               "error": f"{type(exc).__name__}: {exc}"})

    matched = [item for item in hashes
               if isinstance(expected, str) and item.get("sha256") == expected]
    if not hashes:
        if isinstance(expected, str) and expected.strip():
            codes.append("MANIFEST_MISSING")
    elif not matched and isinstance(expected, str) and expected.strip():
        codes.append("MANIFEST_SHA_MISMATCH")

    chosen = matched[0] if matched else (hashes[0] if hashes else None)
    detail_fields = {
        "revision": revision,
        "spec_sha": spec_sha,
        "product": product,
        "release_allowed": release_allowed,
        "candidate_manifest_sha256": expected,
        "manifest_path": chosen.get("path") if chosen else None,
        "manifest_sha256": chosen.get("sha256") if chosen else None,
        "manifest_candidates": hashes,
    }
    message = "AMBP 作用中目標可觀測" if not codes else "AMBP 檢查失敗"
    return _result(not codes, message, codes, **detail_fields)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          text=True, timeout=60)


def _git_error_code(exc: Exception, stderr: str = "") -> str:
    text = str(stderr or "").lower()
    if isinstance(exc, FileNotFoundError):
        return "GIT_UNAVAILABLE"
    if isinstance(exc, subprocess.TimeoutExpired):
        return "GIT_TIMEOUT"
    if "dubious ownership" in text or "unsafe repository" in text \
            or "safe.directory" in text:
        return "GIT_UNSAFE_OWNERSHIP"
    if "not a git repository" in text:
        return "NOT_A_GIT_WORKTREE"
    return "GIT_COMMAND_FAILED"


def _check_repo(repo: Path, problems: list[str]) -> dict:
    codes: list[str] = []
    if not repo.exists():
        codes.append("REPO_PATH_MISSING")
        return _result(False, f"repo 路徑不存在：{repo}", codes,
                       branch=None, head=None, tree=None, status=[])
    if not repo.is_dir():
        codes.append("REPO_NOT_A_DIRECTORY")
        return _result(False, f"repo 不是目錄：{repo}", codes,
                       branch=None, head=None, tree=None, status=[])

    try:
        probe = _git(repo, "rev-parse", "--is-inside-work-tree")
    except (OSError, subprocess.TimeoutExpired) as exc:
        code = _git_error_code(exc)
        codes.append(code)
        return _result(False, f"git 無法執行：{exc}", codes,
                       branch=None, head=None, tree=None, status=[])
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        code = _git_error_code(RuntimeError("git probe failed"), probe.stderr)
        codes.append(code)
        return _result(False, f"git 工作樹檢查失敗：{probe.stderr.strip()}", codes,
                       branch=None, head=None, tree=None, status=[])

    branch = None
    head = None
    tree = None
    status_lines: list[str] = []

    for label, argv in (("branch", ("rev-parse", "--abbrev-ref", "HEAD")),
                        ("head", ("rev-parse", "HEAD")),
                        ("tree", ("rev-parse", "HEAD^{tree}"))):
        try:
            proc = _git(repo, *argv)
        except (OSError, subprocess.TimeoutExpired) as exc:
            codes.append(_git_error_code(exc))
            continue
        value = proc.stdout.strip()
        if proc.returncode != 0 or not value:
            codes.append(_git_error_code(RuntimeError("git failed"), proc.stderr))
            continue
        if label == "branch":
            branch = value
        elif label == "head":
            head = value
        else:
            tree = value

    try:
        porcelain = _git(repo, "status", "--porcelain")
    except (OSError, subprocess.TimeoutExpired) as exc:
        codes.append(_git_error_code(exc))
        porch = ""
    else:
        porch = porcelain.stdout
        if porcelain.returncode != 0:
            codes.append(_git_error_code(RuntimeError("status failed"), porcelain.stderr))
    status_lines = [line for line in porch.splitlines() if line]
    if status_lines:
        codes.append("REPO_DIRTY")

    ok = not codes and bool(head) and bool(tree) and not status_lines
    message = "repo 乾淨且 HEAD/tree 可解析" if ok else "repo 檢查失敗"
    return _result(ok, message, codes, branch=branch, head=head, tree=tree,
                   status=status_lines, status_count=len(status_lines))


def _receipt_readback_ok(receipt: dict) -> tuple[bool, str | None]:
    readback = receipt.get("readback")
    if not isinstance(readback, list):
        return False, "READBACK_INVALID"
    if not readback:
        return False, "READBACK_EMPTY"
    for entry in readback:
        if not isinstance(entry, dict) or entry.get("ok") is not True:
            return False, "READBACK_FAILED"
    return True, None


def _check_private(private: Path, problems: list[str]) -> dict:
    codes: list[str] = []
    if not private.exists():
        codes.append("PRIVATE_PATH_MISSING")
        return _result(False, f"私人安裝路徑不存在：{private}", codes)

    root = private.parent if private.name == "install-receipt.json" else private
    receipt_path = (private if private.name == "install-receipt.json"
                    else private / "install-receipt.json")
    if not receipt_path.is_file():
        codes.append("INSTALL_RECEIPT_MISSING")
        return _result(False, f"缺 install-receipt.json：{receipt_path}", codes,
                       receipt_path=str(receipt_path))
    try:
        receipt = read_json(receipt_path)
    except Exception as exc:  # noqa: BLE001
        codes.append("INSTALL_RECEIPT_INVALID")
        return _result(False, f"install-receipt.json 無法讀取：{exc}", codes,
                       receipt_path=str(receipt_path))
    if not isinstance(receipt, dict):
        codes.append("INSTALL_RECEIPT_INVALID")
        return _result(False, "install-receipt.json 不是物件", codes,
                       receipt_path=str(receipt_path))

    readback_ok, readback_problem = _receipt_readback_ok(receipt)
    if readback_problem:
        codes.append(readback_problem)

    tree = verify_install(root)
    if tree.get("ok") is not True:
        codes.append("PRIVATE_TREE_INVALID")

    lkg_info = None
    lkg_root = root.parent / f"{root.name}.lkg"
    lkg_receipt = lkg_root / "install-receipt.json"
    if lkg_receipt.is_file():
        try:
            lkg = read_json(lkg_receipt)
            lkg_ok, lkg_problem = _receipt_readback_ok(lkg)
            lkg_tree = verify_install(lkg_root)
            if lkg_problem:
                codes.append("LKG_READBACK_FAILED")
            if lkg_tree.get("ok") is not True:
                codes.append("LKG_TREE_INVALID")
            lkg_info = {
                "path": str(lkg_receipt),
                "version": lkg.get("version") if isinstance(lkg, dict) else None,
                "dist_digest": (lkg.get("dist_digest")
                                if isinstance(lkg, dict) else None),
                "file_count": (lkg.get("file_count")
                               if isinstance(lkg, dict) else None),
                "readback_ok": lkg_ok,
                "problem": lkg_problem,
                "tree_ok": lkg_tree.get("ok"),
                "tree_problem": lkg_tree.get("problem"),
            }
        except Exception as exc:  # noqa: BLE001
            codes.append("LKG_RECEIPT_INVALID")
            lkg_info = {"path": str(lkg_receipt),
                        "problem": "LKG_RECEIPT_INVALID",
                        "error": f"{type(exc).__name__}: {exc}"}

    ok = not codes
    message = "私人安裝 receipt 可讀且讀回通過" if ok else "私人安裝檢查失敗"
    return _result(
        ok, message, codes,
        receipt_path=str(receipt_path),
        version=receipt.get("version"),
        dist_digest=receipt.get("dist_digest"),
        file_count=receipt.get("file_count"),
        formal=receipt.get("formal"),
        release_class=receipt.get("release_class"),
        readback_ok=readback_ok,
        readback_count=(len(receipt.get("readback"))
                        if isinstance(receipt.get("readback"), list) else None),
        tree_ok=tree.get("ok"),
        tree_problem=tree.get("problem"),
        lkg=lkg_info,
    )


def _plugin_records(plugin_dist: Path) -> list[dict]:
    records: list[dict] = []
    for manifest in sorted(plugin_dist.glob("*/plugin.json")):
        if not manifest.is_file():
            continue
        record = {
            "path": str(manifest),
            "dir": manifest.parent,
            "name": None,
            "version": None,
            "problem": None,
        }
        try:
            doc = read_json(manifest)
        except Exception as exc:  # noqa: BLE001
            record["problem"] = "PLUGIN_JSON_INVALID"
            record["error"] = f"{type(exc).__name__}: {exc}"
            records.append(record)
            continue
        if not isinstance(doc, dict):
            record["problem"] = "PLUGIN_JSON_INVALID"
            record["error"] = "plugin.json 不是物件"
            records.append(record)
            continue
        name = doc.get("name")
        version = doc.get("version")
        record["name"] = name if isinstance(name, str) else None
        record["version"] = version if isinstance(version, str) else None
        if not record["name"] or not record["version"]:
            record["problem"] = "PLUGIN_META_MISSING"
        records.append(record)
    return records


def _check_plugin_dist(plugin_dist: Path, problems: list[str],
                       repo: Path | None = None) -> dict:
    codes: list[str] = []
    if not plugin_dist.exists():
        codes.append("PLUGIN_DIST_MISSING")
        return _result(False, f"plugin-dist 路徑不存在：{plugin_dist}", codes,
                       plugins=[])
    if not plugin_dist.is_dir():
        codes.append("PLUGIN_DIST_NOT_A_DIRECTORY")
        return _result(False, f"plugin-dist 不是目錄：{plugin_dist}", codes,
                       plugins=[])

    records = _plugin_records(plugin_dist)
    if not records:
        codes.append("PLUGIN_JSON_MISSING")
    for record in records:
        if record["problem"]:
            codes.append(record["problem"])
        pdir = Path(record["path"]).parent
        if repo is not None and pdir.name in (
                "pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
            src_pkg = Path(repo) / "src" / "pa_ases"
            for rel in ("policy_gate.py", "gate.py", "chain_gates.py"):
                src_file = src_pkg / rel
                dist_file = pdir / "src" / "pa_ases" / rel
                if not dist_file.is_file():
                    codes.append(
                        f"{'POLICY_GATE' if rel == 'policy_gate.py' else 'CHAIN_GATES' if rel == 'chain_gates.py' else 'GATE'}"
                        f"_MISSING_IN_PLUGIN_DIST:{pdir.name}")
                elif src_file.is_file():
                    try:
                        if sha256_file(dist_file) != sha256_file(src_file):
                            codes.append(f"PLUGIN_DIST_SOURCE_HASH_MISMATCH:{pdir.name}:{rel}")
                    except OSError:
                        codes.append(f"PLUGIN_DIST_HASH_UNREADABLE:{pdir.name}:{rel}")

    plugins = [{"name": record["name"], "version": record["version"],
                "path": record["path"], "problem": record["problem"]}
               for record in records]
    expected = None
    if repo is not None:
        pyproject = Path(repo) / "pyproject.toml"
        if pyproject.is_file():
            try:
                import tomllib
                expected = tomllib.loads(pyproject.read_text(encoding="utf-8")).get(
                    "project", {}).get("version")
            except Exception:
                expected = None
    ok = bool(records) and not codes
    message = "至少一個 plugin 且 name/version 完整" if ok else "plugin-dist 檢查失敗"
    return _result(ok, message, codes, plugins=plugins,
                   plugin_count=len(records), product_version=expected)


def _resolve_cache_root(cache: Path, dir_name: str, name: str | None,
                        version: str | None, allow_self: bool) -> Path | None:
    if allow_self and (cache / "plugin.json").is_file():
        return cache

    bases: list[Path] = []
    seen: set[str] = set()
    for base_name in (dir_name, name):
        if not base_name:
            continue
        base = cache / base_name
        key = os.path.normcase(os.path.abspath(str(base)))
        if key not in seen:
            seen.add(key)
            bases.append(base)

    for base in bases:
        if version and (base / version).is_dir():
            candidate = base / version
            if (candidate / "plugin.json").is_file() or any(candidate.iterdir()):
                return candidate

    for base in bases:
        if base.is_dir() and ((base / "plugin.json").is_file()
                              or any(base.iterdir())):
            return base

    for base in bases:
        if not base.is_dir():
            continue
        version_dirs = [item for item in sorted(base.iterdir())
                        if item.is_dir() and (item / "plugin.json").is_file()]
        if len(version_dirs) == 1:
            return version_dirs[0]
    return None


def _tree_hashes(root: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames
                             if name not in IGNORED_DIRS)
        rel_dir = Path(dirpath).relative_to(root)
        for filename in sorted(filenames):
            rel = rel_dir / filename
            if rel.name in IGNORED_FILES:
                continue
            if any(part in IGNORED_DIRS for part in rel.parts):
                continue
            hashes[rel.as_posix()] = sha256_file(Path(dirpath) / filename)
    return hashes


def _check_cache(cache: Path, plugin_dist: Path | None,
                 problems: list[str]) -> dict:
    codes: list[str] = []
    if plugin_dist is None:
        codes.append("CACHE_REQUIRES_PLUGIN_DIST")
        return _result(False, "cache 檢查需要 --plugin-dist", codes,
                       plugins={})
    if not plugin_dist.exists():
        codes.append("PLUGIN_DIST_MISSING")
        return _result(False, f"plugin-dist 路徑不存在：{plugin_dist}", codes,
                       plugins={})
    if not cache.exists():
        codes.append("CACHE_PATH_MISSING")
        return _result(False, f"cache 路徑不存在：{cache}", codes,
                       plugins={})
    if not cache.is_dir():
        codes.append("CACHE_NOT_A_DIRECTORY")
        return _result(False, f"cache 不是目錄：{cache}", codes,
                       plugins={})

    records = _plugin_records(plugin_dist)
    if not records:
        codes.append("PLUGIN_JSON_MISSING")
        return _result(False, "plugin-dist 沒有任何 plugin.json", codes,
                       plugins={})

    allow_self = len(records) == 1
    plugin_details: dict[str, dict] = {}
    all_missing: list[str] = []
    all_extra: list[str] = []
    all_changed: list[str] = []
    for record in records:
        dir_name = record["dir"].name
        name = record["name"]
        version = record["version"]
        key = name or dir_name
        cache_root = _resolve_cache_root(cache, dir_name, name, version,
                                         allow_self)
        if cache_root is None:
            codes.append("CACHE_PLUGIN_MISSING")
            dist_hashes = _tree_hashes(record["dir"])
            missing = sorted(dist_hashes)
            plugin_details[key] = {
                "cache_root": None,
                "missing": missing,
                "extra": [],
                "changed": [],
                "ok": False,
            }
            all_missing.extend(missing)
            continue

        dist_hashes = _tree_hashes(record["dir"])
        cache_hashes = _tree_hashes(cache_root)
        missing = sorted(set(dist_hashes) - set(cache_hashes))
        extra = sorted(set(cache_hashes) - set(dist_hashes))
        changed = sorted(rel for rel in set(dist_hashes) & set(cache_hashes)
                         if dist_hashes[rel] != cache_hashes[rel])
        drift = bool(missing or extra or changed)
        if drift:
            codes.append("CACHE_DRIFT")
        plugin_details[key] = {
            "cache_root": str(cache_root),
            "dist_root": str(record["dir"]),
            "missing": missing,
            "extra": extra,
            "changed": changed,
            "ok": not drift,
        }
        all_missing.extend(missing)
        all_extra.extend(extra)
        all_changed.extend(changed)

    ok = not codes and all(item["ok"] for item in plugin_details.values())
    message = "cache 與 plugin-dist 無漂移" if ok else "cache 與 plugin-dist 有漂移"
    return _result(ok, message, codes, plugins=plugin_details,
                   missing=all_missing, extra=all_extra, changed=all_changed)


def run_checks(ambp: Path | None = None, repo: Path | None = None,
               private: Path | None = None, plugin_dist: Path | None = None,
               cache: Path | None = None) -> dict:
    """Run every supplied read-only check and return a stable handoff document."""
    checks: dict[str, dict] = {}
    problems: list[str] = []

    if ambp is not None:
        checks["ambp"] = _guarded(
            "ambp", lambda: _check_ambp(Path(ambp), problems), problems)
    if repo is not None:
        checks["repo"] = _guarded(
            "repo", lambda: _check_repo(Path(repo), problems), problems)
    if private is not None:
        checks["private"] = _guarded(
            "private", lambda: _check_private(Path(private), problems),
            problems)
    if plugin_dist is not None:
        checks["plugin_dist"] = _guarded(
            "plugin_dist",
            lambda: _check_plugin_dist(Path(plugin_dist), problems,
                                       Path(repo) if repo is not None else None),
            problems)
    if cache is not None:
        dist = Path(plugin_dist) if plugin_dist is not None else None
        checks["cache"] = _guarded(
            "cache", lambda: _check_cache(Path(cache), dist, problems),
            problems)

    if not checks:
        problems.append("NO_CHECKS_REQUESTED")

    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "PAASES_DOCTOR",
        "ok": bool(checks) and all(check["ok"] for check in checks.values()),
        "checks": checks,
        "problems": problems,
        "product": PRODUCT,
        "formal": False,
    }
