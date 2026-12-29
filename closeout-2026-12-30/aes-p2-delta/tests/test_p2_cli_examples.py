"""Smoke-test every P2 CLI example without reading source to guess formats."""
import json
import os
import subprocess
import sys
from pathlib import Path

from aes.p2 import cli_catalog as cc

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent


def test_all_p2_cli_examples_execute_and_help_is_json():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    for name, spec in cc.P2_COMMANDS.items():
        assert "--help" not in spec["example_argv"]
        argv = [sys.executable, "-B", "-m", "aes", *spec["example_argv"][1:]]
        cp = subprocess.run(
            argv, cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180)
        expect_ok = spec.get("expect_ok", True)
        expected_rc = 0 if expect_ok else 3
        assert cp.returncode == expected_rc, (
            name, cp.returncode, cp.stdout[-2000:], cp.stderr[-1000:])
        payload = json.loads(cp.stdout)
        if expect_ok:
            assert payload.get("ok") is True, (name, payload)
        else:
            assert payload.get("ok") is False, (name, payload)
            assert payload.get("reason_code") == spec.get("expected_reason_code"), (name, payload)
            assert payload.get("exit_code") == 3, (name, payload)
        # --help path for each command also returns stable JSON.
        hcp = subprocess.run(
            [sys.executable, "-B", "-m", "aes", "p2", name, "--help"],
            cwd=str(WORKSPACE), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60)
        assert hcp.returncode == 0
        h = json.loads(hcp.stdout)
        assert h.get("ok") is True and h.get("example_argv")
    # Top-level commands all have --help self-description.
    top = subprocess.run(
        [sys.executable, "-B", "-m", "aes", "--help"], cwd=str(WORKSPACE),
        env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=60)
    assert top.returncode == 0 and "p2" in top.stdout
