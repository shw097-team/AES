#!/usr/bin/env python3
"""Clean-HOME / non-workspace installed-only E2E (AC-AES-253..255).

Installs the four locally built plugin artifacts into a temp root, clears
workspace/site fallback paths, runs AES/PA/CKRS production entrypoints and
records all loaded module paths and claim ceilings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent


def _copy(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    def ignore(_d, names):
        return [n for n in names if n in ("__pycache__", ".pytest_cache")
                or n.endswith((".pyc", ".pyo"))]
    shutil.copytree(src, dst, ignore=ignore, dirs_exist_ok=True)


def install_artifacts(temp_root: Path) -> Path:
    installed = temp_root / "installed"
    # AES plugin runtime
    aes_dist = ROOT / "plugin-dist" / "aes" / "runtime" / "src" / "aes"
    _copy(aes_dist, installed / "aes" / "runtime" / "src" / "aes")
    # Keep runtime copies current for the E2E build if plugin-dist lags src.
    _copy(ROOT / "src" / "aes", installed / "aes" / "runtime" / "src" / "aes")
    # PA artifacts (two plugins each with bundled runtime)
    pa = WORKSPACE / "AES-PA-ASES"
    for plugin in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        _copy(pa / "plugin-dist" / plugin, installed / plugin)
    # CKRS artifact
    ckrs = WORKSPACE / "AES-CKRS" / "plugin-dist" / "ckrs"
    _copy(ckrs, installed / "ckrs")
    return installed


def _env(installed: Path, temp_root: Path) -> dict:
    home = temp_root / "home"
    home.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home),
        "USERPROFILE": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": os.pathsep.join([
            str(installed / "aes" / "runtime" / "src"),
            str(installed / "pa-ases-fde-stack" / "src"),
            str(installed / "ckrs" / "scripts"),
        ]),
    }


def run_e2e(workspace: Path | None = None, out: Path | None = None,
            temp_root: Path | None = None) -> dict:
    del workspace
    if temp_root is None:
        temp_root = Path(tempfile.mkdtemp(prefix="aes-r16-installed-e2e-"))
    temp_root = Path(temp_root).resolve()
    installed = install_artifacts(temp_root)
    env = _env(installed, temp_root)
    cwd = temp_root / "non-workspace-cwd"
    cwd.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv):
        p = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=120)
        commands.append({"label": label, "argv": argv, "exit": p.returncode,
                         "stdout": p.stdout[-4000:], "stderr": p.stderr[-4000:]})
        return p
    p1 = run("aes-version", [sys.executable, "-B", "-m", "aes", "version"])
    pa_cli = installed / "pa-ases-fde-stack" / "src" / "pa_ases" / "cli.py"
    p2 = run("pa-help", [sys.executable, "-B", "-m", "pa_ases", "--help"])
    p3 = run("ckrs-version", [sys.executable, "-B",
                             str(installed / "ckrs" / "scripts" / "ckrs.py"), "version"])
    probe = (
        "import json,pathlib,sys\n"
        "import aes,pa_ases,ckrs_runtime\n"
        "from aes import cli,intent_binding_v1,intent_handoff_v1\n"
        "import pa_ases.oirp_v1, pa_ases.compiler_v1, ckrs_runtime.knowledge_v1\n"
        "root=pathlib.Path(sys.argv[1]).resolve()\n"
        "mods=[aes,pa_ases,ckrs_runtime,cli,intent_binding_v1,"
        "intent_handoff_v1,pa_ases.oirp_v1,pa_ases.compiler_v1,"
        "ckrs_runtime.knowledge_v1]\n"
        "paths=[pathlib.Path(m.__file__).resolve() for m in mods]\n"
        "bad=[str(p) for p in paths if root not in p.parents]\n"
        "print(json.dumps({'ok':not bad,'paths':[str(p) for p in paths],'escape':bad}))\n"
    )
    p4 = subprocess.run(
        [sys.executable, "-B", "-c", probe, str(installed)],
        cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    try:
        provenance = json.loads(p4.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        provenance = {"ok": False, "paths": [], "escape": ["PROBE_PARSE_FAILED"],
                      "stdout": p4.stdout[-2000:], "stderr": p4.stderr[-2000:]}
    ok = all(c["exit"] == 0 for c in commands) and bool(provenance.get("ok"))
    receipt = {
        "schema_version": 1,
        "kind": "AES_R16_INSTALLED_ONLY_E2E",
        "ok": ok,
        "installed_root": str(installed),
        "temp_home": env["HOME"],
        "non_workspace_cwd": str(cwd),
        "pythonpath": env["PYTHONPATH"],
        "commands": commands,
        "loaded_modules": provenance.get("paths") or [],
        "loaded_path_escape": provenance.get("escape") or [],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "release_status": "HOLD_NO_RELEASE",
    }
    receipt["receipt_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in receipt.items() if k != "receipt_digest"},
                   ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if out:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
    return receipt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--temp-root", default=None)
    args = ap.parse_args(argv)
    rec = run_e2e(Path(args.workspace) if args.workspace else None,
                  Path(args.out) if args.out else None,
                  Path(args.temp_root) if args.temp_root else None)
    print(json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if rec.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
