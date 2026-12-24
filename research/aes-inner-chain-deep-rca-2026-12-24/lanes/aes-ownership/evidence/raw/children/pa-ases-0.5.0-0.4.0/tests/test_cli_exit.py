"""CLI must not report success when the chain verdict is not COMPLETE."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pa_ases.cli as cli  # noqa: E402


def run_chain(monkeypatch, tmp_path, status):
    monkeypatch.setattr(cli, "run_thin_chain", lambda root, sources: {"status": status, "steps": []})
    return cli.main([
        "chain",
        "--root", str(tmp_path / "run"),
        "--sources", str(tmp_path / "sources.json"),
    ])


def test_failed_chain_exits_nonzero(monkeypatch, tmp_path):
    assert run_chain(monkeypatch, tmp_path, "FAILED") == 1


def test_complete_chain_exits_zero(monkeypatch, tmp_path):
    assert run_chain(monkeypatch, tmp_path, "COMPLETE") == 0


def test_execute_on_an_unimported_root_is_a_named_refusal(tmp_path):
    """A missing bundle import must be a named failure, not a traceback.

    Exit stays 1: the frozen qualification oracle records 1 for this case
    (SRC04:T13), and observable behaviour is part of the contract.
    """
    code = cli.main(["execute", "--root", str(tmp_path / "empty-root"),
                     "--sources", str(tmp_path / "sources.json")])
    assert code == 1


def test_status_on_an_unimported_root_is_a_named_refusal(tmp_path):
    code = cli.main(["status", "--root", str(tmp_path / "empty-root")])
    assert code == 2
