"""Installed-only intent-fidelity E2E support (TEST_ENV_ONLY)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
CLAIM_CEILING = "TEST_ENV_ONLY"


def _copy(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    def _ignore(_dir, names):
        return [n for n in names if n in ("__pycache__", ".pytest_cache")
                or n.endswith((".pyc", ".pyo"))]
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=_ignore)


def prepare_installed_root(tmp_path: Path) -> Path:
    """Install four artifacts into a clean temp root (no workspace writes)."""
    installed = Path(tmp_path) / "installed"
    installed.mkdir(parents=True, exist_ok=True)
    # AES facade/runtime: copy the plugin-dist runtime skeleton then overlay
    # the current canonical AES source (simulating a freshly built artifact).
    aes_src = ROOT / "src" / "aes"
    _copy(aes_src, installed / "aes" / "runtime" / "src" / "aes")
    # Two PA artifacts with bundled runtime.
    pa_src = WORKSPACE / "AES-PA-ASES" / "src" / "pa_ases"
    for name in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        _copy(pa_src, installed / name / "src" / "pa_ases")
    # CKRS artifact (script + runtime package only; avoid copying unrelated
    # reference trees while concurrently edited).
    ckrs_src = WORKSPACE / "AES-CKRS" / "plugin-dist" / "ckrs"
    ckrs_dst = installed / "ckrs"
    for rel in ("plugin.json", "scripts/ckrs.py", "scripts/ckrs_runtime"):
        src = ckrs_src / rel
        dst = ckrs_dst / rel
        if src.is_dir():
            _copy(src, dst)
        elif src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return installed


def _clean_env(installed: Path, tmp_path: Path) -> dict:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(tmp_path / "home"),
        "USERPROFILE": str(tmp_path / "home"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": os.pathsep.join([
            str(installed / "aes" / "runtime" / "src"),
            str(installed / "pa-ases-fde-stack" / "src"),
            str(installed / "ckrs" / "scripts"),
        ]),
    }
    for key in ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"):
        env.pop(key, None)
    return env


def write_intent_fixture(tmp_path: Path) -> dict:
    sys.path.insert(0, str(ROOT / "tests"))
    from intent_fidelity_fixtures import (
        make_goal_card, make_ledger, make_plan, make_request,
    )
    tmp_path = Path(tmp_path)
    out = tmp_path / "intent"
    out.mkdir(parents=True, exist_ok=True)
    ledger = make_ledger()
    goal = make_goal_card(ledger)
    plan = make_plan(ledger)
    req = make_request(ledger)
    for name, obj in (("ledger.json", ledger), ("goal.json", goal),
                      ("plan.json", plan), ("request.json", req)):
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8", newline="\n")
    return {"dir": out, "ledger": ledger, "goal": goal, "plan": plan, "request": req}


def run_installed_e2e(tmp_path: Path, *, override_root: Path | None = None) -> dict:
    """Run CLI intent-verify + handoff capsule roundtrip from clean HOME/cwd."""
    tmp_path = Path(tmp_path).resolve()
    installed = Path(override_root).resolve() if override_root else prepare_installed_root(tmp_path)
    fixture = write_intent_fixture(tmp_path)
    cwd = tmp_path / "non-workspace-cwd"
    cwd.mkdir(parents=True, exist_ok=True)
    (tmp_path / "home").mkdir(parents=True, exist_ok=True)
    env = _clean_env(installed, tmp_path)
    if override_root is not None:
        env["PYTHONPATH"] = os.pathsep.join([
            str(installed / "aes" / "runtime" / "src"),
            str(installed / "pa-ases-fde-stack" / "src"),
            str(installed / "ckrs" / "scripts"),
        ])
    out_path = tmp_path / "intent-verify.json"
    cmd = [
        sys.executable, "-B", "-m", "aes", "intent-verify",
        "--ledger", str(fixture["dir"] / "ledger.json"),
        "--goal-card", str(fixture["dir"] / "goal.json"),
        "--plan", str(fixture["dir"] / "plan.json"),
        "--request", str(fixture["dir"] / "request.json"),
        "--out", str(out_path),
    ]
    p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    if p.returncode != 0:
        return {"ok": False, "error": "INTENT_VERIFY_CLI_FAILED",
                "returncode": p.returncode, "stdout": p.stdout[-2000:],
                "stderr": p.stderr[-2000:], "installed_root": str(installed)}
    receipt = json.loads(out_path.read_text(encoding="utf-8"))
    if receipt.get("ok") is not True:
        return {"ok": False, "error": "INTENT_VERIFY_NOT_OK", "receipt": receipt,
                "installed_root": str(installed)}

    # Verify loaded module provenance and handoff capsule in same clean env.
    probe = (
        "import json, pathlib, sys\n"
        "import aes, pa_ases, ckrs_runtime\n"
        "from aes import intent_handoff_v1, intent_binding_v1, cli\n"
        "import pa_ases.oirp_v1\n"
        "import ckrs_runtime.knowledge_v1\n"
        "root=pathlib.Path(sys.argv[1]).resolve()\n"
        "mods=[aes,pa_ases,ckrs_runtime,intent_handoff_v1,intent_binding_v1,cli,"
        "pa_ases.oirp_v1,ckrs_runtime.knowledge_v1]\n"
        "paths=[pathlib.Path(m.__file__).resolve() for m in mods]\n"
        "assert all(root in list(p.parents) or p==root for p in paths), paths\n"
        "ledger=json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))\n"
        "cap=intent_handoff_v1.create_handoff_capsule(ledger,projection_id='P-GOAL')\n"
        "rec=intent_handoff_v1.verify_handoff_capsule(cap,ledger=ledger)\n"
        "print(json.dumps({'ok':True,'paths':[str(p) for p in paths],"
        "'capsule_digest':cap['capsule_digest'],'receipt_ok':rec['ok']}))\n"
    )
    probe_proc = subprocess.run(
        [sys.executable, "-B", "-c", probe, str(installed),
         str(fixture["dir"] / "ledger.json")],
        cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    if probe_proc.returncode != 0:
        return {"ok": False, "error": "INSTALLED_PROVENANCE_FAILED",
                "returncode": probe_proc.returncode,
                "stdout": probe_proc.stdout[-2000:],
                "stderr": probe_proc.stderr[-2000:],
                "installed_root": str(installed)}
    provenance = json.loads(probe_proc.stdout.strip().splitlines()[-1])
    return {
        "ok": bool(receipt.get("ok") and provenance.get("ok")),
        "installed_root": str(installed),
        "loaded_paths": provenance["paths"],
        "capsule_digest": provenance["capsule_digest"],
        "intent_trace": receipt,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "release_status": "HOLD_NO_RELEASE",
        "release_grant": None,
    }
