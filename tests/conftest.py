import os
from pathlib import Path
from types import SimpleNamespace

import pytest


def resolve_ckrs_root() -> Path:
    """Resolve the pinned CKRS sibling: explicit env root first, then sibling."""
    supplied = os.environ.get("AES_CKRS_TEST_ROOT")
    if supplied:
        return Path(supplied).resolve()
    return (Path(__file__).resolve().parents[1].parent / "AES-CKRS").resolve()


@pytest.fixture
def ckrs_series_root() -> Path:
    return resolve_ckrs_root()


@pytest.fixture(autouse=True)
def _deterministic_local_process_probe(monkeypatch):
    """Contract-test local process observation (AMBP r9 REQ-AES-056).

    This only replaces ``aes.orchestration.shutil/subprocess`` inside pytest
    so contract tests do not depend on whether this machine has codex on PATH.
    It never introduces a production environment variable and never claims
    host authenticity (host_authenticity_verified stays False).  Real host
    lanes run separately; tests that check missing-codex behavior override
    ``aes.orchestration.shutil`` inside the test body.
    """
    import aes.orchestration as orch

    def fake_which(name):
        return {"git": "C:/fixture/bin/git.exe",
                "codex": "C:/fixture/bin/codex.cmd"}.get(name)

    def fake_run(cmd, **kwargs):
        exe = str(cmd[0]).lower()
        if "git" in exe and "--version" in cmd:
            return SimpleNamespace(returncode=0, stdout="git version 2.40.0\n", stderr="")
        if "git" in exe and "worktree" in cmd:
            return SimpleNamespace(returncode=0, stdout="worktree C:/fixture\nHEAD abcdef\n", stderr="")
        if "codex" in exe:
            return SimpleNamespace(returncode=0, stdout="codex-cli 0.0.0-fixture\n", stderr="")
        return SimpleNamespace(returncode=1, stdout="", stderr="")

    monkeypatch.setattr(orch, "shutil", SimpleNamespace(which=fake_which))
    monkeypatch.setattr(orch, "subprocess", SimpleNamespace(run=fake_run))


@pytest.fixture(autouse=True)
def _pinned_host_raw_root(tmp_path, monkeypatch):
    """Tests pin the local host-raw root to the test tmp dir.

    Production runs must configure AES_HOST_RAW_ROOT explicitly; caller JSON
    outside that pinned root stays COOPERATIVE_OBSERVATION.
    """
    monkeypatch.setenv("AES_HOST_RAW_ROOT", str(tmp_path))
