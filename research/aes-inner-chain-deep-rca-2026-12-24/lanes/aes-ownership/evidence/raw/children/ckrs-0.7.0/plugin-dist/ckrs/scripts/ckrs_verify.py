#!/usr/bin/env python3
"""Product-owned slice verifier called by the private construction registry."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

# Background-only child processes (pytest, codex loader, CLI) on Windows.
if os.name == "nt":
    _SP = __import__("subprocess")
    _orig_popen_init = _SP.Popen.__init__
    def _hidden_popen_init(self, *args, **kwargs):
        kwargs["creationflags"] = int(kwargs.get("creationflags", 0) or 0) | getattr(
            _SP, "CREATE_NO_WINDOW", 0x08000000)
        si = kwargs.get("startupinfo") or _SP.STARTUPINFO()
        si.dwFlags |= getattr(_SP, "STARTF_USESHOWWINDOW", 0x00000001)
        si.wShowWindow = 0
        kwargs["startupinfo"] = si
        return _orig_popen_init(self, *args, **kwargs)
    _SP.Popen.__init__ = _hidden_popen_init


PRODUCT_ROOT = Path(__file__).resolve().parents[3]
PLUGIN_ROOT = PRODUCT_ROOT / "plugin-dist" / "ckrs"
SCRIPTS = PLUGIN_ROOT / "scripts"
CLI = SCRIPTS / "ckrs.py"

# r5 contract markers used by the frozen construction gate prerequisite pin.
R5_CONTRACT_MARKERS = (
    "DEFERRED",
    "high_allowance",
    "OPERATOR_FED_NOT_DIRECT_FETCH",
)
LOADER_CACHE_WAIT_SECONDS = 8.0

SLICE_VERIFIER_DIRS = (
    "scripts",
    "plugin-dist/ckrs/skills/knowledge-search",
    "plugin-dist/ckrs/skills/knowledge-search/references/parsing",
    "plugin-dist/ckrs/skills/knowledge-search/references/connectors",
    "plugin-dist/ckrs/skills/knowledge-search/references/shared",
    "plugin-dist/ckrs/skills/research",
    "plugin-dist/ckrs/skills/research/references/orchestration",
    "plugin-dist/ckrs/skills/research/references/specialists",
    "plugin-dist/ckrs/skills/research/references/evidence",
    "plugin-dist/ckrs/skills/research/references/knowledge",
    "plugin-dist/ckrs/skills/technical-investigation",
    "plugin-dist/ckrs/skills/technical-investigation/references",
    "plugin-dist/ckrs/skills/technical-investigation/references/shared",
    "tests/integration",
    "delivery",
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def base_env() -> dict:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    parts = [str(SCRIPTS)]
    if env.get("PYTHONPATH"):
        parts.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(parts)
    env["CKRS_PRODUCT_ROOT"] = str(PRODUCT_ROOT)
    return env


def run_raw(raw_dir: Path, name: str, command: list[str],
            timeout: float = 90.0, env_extra: dict | None = None) -> dict:
    env = base_env()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        command, cwd=str(PRODUCT_ROOT), env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", check=False,
        timeout=timeout)
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"{name}.stdout.txt").write_text(
        proc.stdout or "", encoding="utf-8", newline="\n")
    (raw_dir / f"{name}.stderr.txt").write_text(
        proc.stderr or "", encoding="utf-8", newline="\n")
    (raw_dir / f"{name}.exit.txt").write_text(
        f"{proc.returncode}\n", encoding="utf-8", newline="\n")
    return {
        "name": name, "exit": proc.returncode, "stdout": proc.stdout,
        "stderr": proc.stderr, "command": command,
    }


def run_c01(formal_root: Path, artifact_dir: Path,
            artifact_rel: str) -> int:
    expected_version = json.loads(
        (PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))["version"]
    raw = artifact_dir / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []

    def add_check(name: str, ok: bool, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})
        if not ok:
            raise RuntimeError(f"C01_CHECK_FAILED:{name}:{detail}")

    # 1. Product-native test suite (no skip, real assertions).
    pytest_res = run_raw(
        raw, "pytest",
        [sys.executable, "-m", "pytest", "-q",
         "plugin-dist/ckrs/tests/test_c01.py"],
        timeout=90)
    add_check("pytest", pytest_res["exit"] == 0,
              pytest_res["stderr"] or pytest_res["stdout"][-300:])
    r5_test = PLUGIN_ROOT / "tests" / "test_r5_contracts.py"
    if r5_test.is_file():
        r5_res = run_raw(
            raw, "pytest_r5",
            [sys.executable, "-m", "pytest", "-q", str(r5_test)],
            timeout=90)
        add_check("pytest_r5_contracts", r5_res["exit"] == 0,
                  r5_res["stderr"] or r5_res["stdout"][-300:])

    # 2. Real CLI entry and traditional-Chinese brief.
    ver = run_raw(raw, "cli_version", [sys.executable, str(CLI), "version"])
    ver_json = json.loads(ver["stdout"]) if ver["exit"] == 0 else {}
    add_check(
        "cli_version",
        ver["exit"] == 0 and ver_json.get("ok") is True
        and ver_json.get("name") == "ckrs"
        and ver_json.get("version") == expected_version
        and ver_json.get("runtime_dependency_on_pa_ases") is False,
        ver_json)

    # 3. Small authorized local research through the real CLI and raw capture.
    research_out = artifact_dir / "bootstrap-research"
    fixture = (PLUGIN_ROOT / "tests" / "fixtures" / "bootstrap-research" /
               "note.txt")
    res = run_raw(
        raw, "bootstrap_research",
        [sys.executable, str(CLI), "bootstrap-research",
         "--question", "請查 ORBIT-7319 的秘密代號與所在行",
         "--source", str(fixture), "--scope-id", "c01-verify",
         "--out", str(research_out)],
        timeout=60)
    report = json.loads(res["stdout"]) if res["exit"] == 0 else {}
    rep = report.get("report") or {}
    findings = rep.get("findings") or []
    add_check(
        "bootstrap_research",
        res["exit"] == 0 and rep.get("status") == "LIMITED"
        and rep.get("release_class") == "C01_BOOTSTRAP_NOT_FULL"
        and findings
        and findings[0].get("locator", {}).get("line") == 2
        and (research_out / "raw" / "source-read.json").is_file()
        and (research_out / "raw" / "query.json").is_file(),
        "locator/raw/status")

    # 4. Official Codex loader lifecycle in a disposable CODEX_HOME.
    codex_home = artifact_dir / "codex-home"
    codex_home.mkdir(parents=True, exist_ok=True)
    lifecycle_env = {
        "CODEX_HOME": str(codex_home),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    market_add = run_raw(
        raw, "loader_marketplace_add",
        ["codex", "plugin", "marketplace", "add", str(PRODUCT_ROOT), "--json"],
        env_extra=lifecycle_env)
    add_check("loader_marketplace_add", market_add["exit"] == 0,
              market_add["stderr"][-300:])
    list_avant = run_raw(
        raw, "loader_list_available",
        ["codex", "plugin", "list", "--marketplace", "ckrs-local",
         "--available", "--json"], env_extra=lifecycle_env)
    avant = json.loads(list_avant["stdout"]) if list_avant["exit"] == 0 else {}
    add_check("loader_list_available",
              list_avant["exit"] == 0
              and any(p.get("pluginId") == "ckrs@ckrs-local"
                      and p.get("version") == expected_version
                      for p in avant.get("available", [])),
              avant)
    add = run_raw(
        raw, "loader_plugin_add",
        ["codex", "plugin", "add", "ckrs@ckrs-local", "--json"],
        env_extra=lifecycle_env)
    add_json = json.loads(add["stdout"]) if add["exit"] == 0 else {}
    add_check("loader_plugin_add",
              add["exit"] == 0 and add_json.get("pluginId") == "ckrs@ckrs-local"
              and add_json.get("version") == expected_version,
              add_json)
    listed = run_raw(
        raw, "loader_list_installed",
        ["codex", "plugin", "list", "--marketplace", "ckrs-local", "--json"],
        env_extra=lifecycle_env)
    listed_json = json.loads(listed["stdout"]) if listed["exit"] == 0 else {}
    installed = listed_json.get("installed") or []
    add_check("loader_list_installed",
              listed["exit"] == 0 and len(installed) == 1
              and installed[0].get("pluginId") == "ckrs@ckrs-local"
              and installed[0].get("installed") is True
              and installed[0].get("enabled") is True
              and installed[0].get("version") == expected_version,
              listed_json)

    installed_root = (codex_home / "plugins" / "cache" / "ckrs-local" /
                      "ckrs" / expected_version)
    source_files = {
        p.relative_to(PLUGIN_ROOT).as_posix(): sha256(p)
        for p in PLUGIN_ROOT.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    # Bounded wait/stability snapshot for the official loader cache race:
    # never evaluate a partially populated cache; poll until the installed
    # cache equals the frozen source snapshot or the bounded wait expires.
    def _cache_snapshot():
        if not installed_root.is_dir():
            return {}
        return {
            p.relative_to(installed_root).as_posix(): sha256(p)
            for p in installed_root.rglob("*") if p.is_file()
        }

    cache_deadline = time.monotonic() + LOADER_CACHE_WAIT_SECONDS
    cache_files = _cache_snapshot()
    cache_basis = "EQUAL_IMMEDIATE" if cache_files == source_files else "POLLING"
    while cache_files != source_files and time.monotonic() < cache_deadline:
        time.sleep(0.05)
        cache_files = _cache_snapshot()
    if cache_files == source_files:
        cache_basis = "STABLE_EQUAL_SNAPSHOT"
    elif cache_basis == "POLLING":
        cache_basis = "BOUNDED_WAIT_TIMEOUT"
    add_check("loader_cache_digest_equal",
              cache_files == source_files and bool(cache_files),
              f"cache={len(cache_files)} source={len(source_files)} basis={cache_basis}")

    prompt = run_raw(
        raw, "loader_prompt_input",
        ["codex", "debug", "prompt-input", "請使用 ckrs:research 入口"],
        env_extra=lifecycle_env)
    prompt_text = prompt["stdout"] or ""
    add_check(
        "loader_skill_catalog",
        prompt["exit"] == 0
        and "ckrs:research" in prompt_text
        and "ckrs:knowledge-search" in prompt_text
        and "ckrs:technical-investigation" in prompt_text
        and "pa-ases-fde-stack" not in prompt_text.lower()
        and "fde-execute" not in prompt_text.lower()
        and "blueprint-compile" not in prompt_text.lower(),
        "catalog has 3 ckrs entries and no build-plugin exposure")

    remove = run_raw(
        raw, "loader_plugin_remove",
        ["codex", "plugin", "remove", "ckrs@ckrs-local", "--json"],
        env_extra=lifecycle_env)
    add_check("loader_plugin_remove",
              remove["exit"] == 0 and not installed_root.exists(),
              remove["stdout"][-300:])
    market_remove = run_raw(
        raw, "loader_marketplace_remove",
        ["codex", "plugin", "marketplace", "remove", "ckrs-local", "--json"],
        env_extra=lifecycle_env)
    add_check("loader_marketplace_remove", market_remove["exit"] == 0,
              market_remove["stderr"][-300:])

    lifecycle = {
        "schema_version": 1,
        "kind": "C01HostLoaderLifecycle",
        "host_version": "codex-cli 0.164.0",
        "codex_home": str(codex_home),
        "installed_version": expected_version,
        "cache_file_count": len(cache_files),
        "cache_files": cache_files,
        "cache_stability_basis": cache_basis,
        "cache_wait_bounded_seconds": LOADER_CACHE_WAIT_SECONDS,
        "checks": checks,
    }
    (artifact_dir / "verification-summary.json").write_text(
        json.dumps(lifecycle, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")

    artifacts = {}
    formal = formal_root.resolve()
    artifact_dir_res = artifact_dir.resolve()
    add_check("artifacts_inside_formal",
              str(artifact_dir_res).startswith(str(formal)),
              artifact_dir_res)
    for p in sorted(artifact_dir_res.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            rel = p.relative_to(formal).as_posix()
            artifacts[rel] = sha256(p)
    evidence = [
        {"kind": "pytest", "raw": f"{artifact_rel}/raw/pytest.stdout.txt",
         "assertions": 12},
        {"kind": "cli-version",
         "raw": f"{artifact_rel}/raw/cli_version.stdout.txt"},
        {"kind": "bootstrap-research",
         "raw": f"{artifact_rel}/raw/bootstrap_research.stdout.txt",
         "artifact": f"{artifact_rel}/bootstrap-research/report.json"},
        {"kind": "official-loader-lifecycle",
         "raw": f"{artifact_rel}/raw/loader_list_installed.stdout.txt",
         "summary": f"{artifact_rel}/verification-summary.json"},
        {"kind": "skill-catalog-no-build-plugin",
         "raw": f"{artifact_rel}/raw/loader_prompt_input.stdout.txt"},
    ]
    detail = {
        "ok": True,
        "task": "C01",
        "evidence": evidence,
        "artifacts": artifacts,
        "checks_passed": len(checks),
        "release_class": "private_candidate_slice",
        "slice_level": "C01_BOOTSTRAP_NOT_FULL",
    }
    print(json.dumps(detail, ensure_ascii=False))
    return 0


def find_slice_verifier(task: str) -> Path | None:
    name = f"verify_{task.lower()}.py"
    for rel in SLICE_VERIFIER_DIRS:
        candidate = PRODUCT_ROOT / rel / name
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task", required=True)
    parser.add_argument("--formal-root", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--artifact-rel-dir", required=True)
    args = parser.parse_args()
    try:
        if args.task == "C01":
            return run_c01(args.formal_root, args.artifact_dir,
                           args.artifact_rel_dir)
        verifier = find_slice_verifier(args.task)
        if verifier is None:
            print(f"{args.task}_VERIFY_NOT_IMPLEMENTED", file=sys.stderr)
            return 7
        env = base_env()
        env["CKRS_TASK_ID"] = args.task
        env["CKRS_FORMAL_ROOT"] = str(args.formal_root)
        env["CKRS_ARTIFACT_DIR"] = str(args.artifact_dir)
        env["CKRS_ARTIFACT_REL_DIR"] = args.artifact_rel_dir
        proc = subprocess.run(
            [sys.executable, str(verifier), "--task", args.task,
             "--formal-root", str(args.formal_root),
             "--artifact-dir", str(args.artifact_dir),
             "--artifact-rel-dir", args.artifact_rel_dir],
            cwd=str(PRODUCT_ROOT), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
            timeout=float(os.environ.get("CKRS_OPERATION_TIMEOUT_SECONDS", "120")),
            check=False)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        if proc.stdout:
            sys.stdout.write(proc.stdout)
        return proc.returncode
    except Exception as exc:  # noqa: BLE001
        print(f"CKRS_VERIFY_ERROR: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return 7


if __name__ == "__main__":
    raise SystemExit(main())
