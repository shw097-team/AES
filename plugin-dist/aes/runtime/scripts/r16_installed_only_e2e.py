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
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent


def _safe_extract(zip_path: Path, dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        members = [info for info in zf.infolist() if not info.is_dir()]
        for info in members:
            rel = Path(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError(f"unsafe zip member: {info.filename}")
            target = (dest / rel).resolve()
            try:
                target.relative_to(dest.resolve())
            except ValueError as exc:
                raise ValueError(f"zip member escapes install root: {info.filename}") from exc
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
    return {"name": zip_path.name, "sha256": hashlib.sha256(zip_path.read_bytes()).hexdigest(),
            "bytes": zip_path.stat().st_size, "files": len(members)}


def artifact_zips(workspace: Path) -> dict:
    pin = json.loads((ROOT / "core/release-pin.json").read_text(encoding="utf-8"))
    out = {"aes": (ROOT / pin["release_zip"]).resolve()}
    pa_root = workspace / "AES-PA-ASES" / "plugin-dist"
    for plugin in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        meta = json.loads((pa_root / plugin / "plugin.json").read_text(encoding="utf-8"))
        out[plugin] = pa_root / f"{plugin}-{meta['version']}-{meta.get('buildRevision', 'r17-20261225')}.zip"
    ckrs_root = workspace / "AES-CKRS"
    ck_meta = json.loads((ckrs_root / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))
    out["ckrs"] = ckrs_root / "releases" / f"ckrs-{ck_meta['version']}-skills-plugin.zip"
    for name, path in out.items():
        if not path.is_file():
            raise FileNotFoundError(f"release artifact missing: {name}: {path}")
    return out


def install_artifacts(temp_root: Path, workspace: Path | None = None) -> Path:
    """Install the four release ZIP artifacts (no live src/ overlay)."""
    ws = Path(workspace).resolve() if workspace else WORKSPACE
    installed = temp_root / "installed"
    if installed.exists():
        shutil.rmtree(installed)
    installed.mkdir(parents=True, exist_ok=True)
    zips = artifact_zips(ws)
    _safe_extract(zips["aes"], installed)
    _safe_extract(zips["pa-ases-blueprint-compiler"], installed)
    _safe_extract(zips["pa-ases-fde-stack"], installed)
    _safe_extract(zips["ckrs"], installed / "ckrs")
    required = [
        installed / "aes" / "runtime" / "src" / "aes" / "cli.py",
        installed / "aes" / "runtime" / "src" / "aes" / "intent_binding_v1.py",
        installed / "pa-ases-blueprint-compiler" / "src" / "pa_ases" / "compiler_v1.py",
        installed / "pa-ases-fde-stack" / "src" / "pa_ases" / "cli.py",
        installed / "ckrs" / "scripts" / "ckrs.py",
        installed / "ckrs" / "scripts" / "ckrs_runtime" / "knowledge_v1.py",
    ]
    for p in required:
        if not p.is_file():
            raise FileNotFoundError(f"installed artifact missing required file: {p}")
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
    ws = Path(workspace).resolve() if workspace else WORKSPACE
    if temp_root is None:
        temp_root = Path(tempfile.mkdtemp(prefix="aes-r16-installed-e2e-"))
    temp_root = Path(temp_root).resolve()
    installed = install_artifacts(temp_root, ws)
    artifact_meta = []
    for name, zp in artifact_zips(ws).items():
        artifact_meta.append({"name": name, "file": zp.name,
                              "sha256": hashlib.sha256(zp.read_bytes()).hexdigest(),
                              "bytes": zp.stat().st_size})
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
    try:
        release_status = json.loads((ROOT / "core/release-pin.json").read_text(encoding="utf-8")).get(
            "release_status", "HOLD_NO_RELEASE")
    except Exception:  # noqa: BLE001
        release_status = "HOLD_NO_RELEASE"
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
        "artifacts": artifact_meta,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "release_status": release_status,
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
