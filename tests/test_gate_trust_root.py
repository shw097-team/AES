"""U06/R2-P8 strict gate trust-root guards (candidate)."""
import json
from pathlib import Path

import pytest

from pa_ases.gate import AesGrantGate
from pa_ases.util import PaAsesError


def _grant(tmp_path, state_db):
    g = {"kind": "EXECUTION_GRANT", "grant_id": "grant-1", "task_id": "T01",
         "lane_id": "lane-main", "write_scope": ["evidence/x"],
         "digest": "a" * 64, "aes_state_db": str(state_db)}
    p = tmp_path / "grant.json"
    p.write_text(json.dumps(g), encoding="utf-8")
    return p


def _fake_root(tmp_path):
    root = tmp_path / "fake-aes"
    (root / "src" / "aes").mkdir(parents=True)
    return root


def test_gate_rejects_unapproved_state_db_and_root(tmp_path, monkeypatch):
    root = _fake_root(tmp_path)
    state_db = tmp_path / "state.db"
    state_db.write_text("state", encoding="utf-8")
    other_db = tmp_path / "other.db"
    other_db.write_text("state", encoding="utf-8")
    gf = _grant(tmp_path, state_db)

    gate = AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                        approved_state_db=other_db,
                        approved_aes_root=root)
    with pytest.raises(PaAsesError) as e:
        gate.verify_startup()
    assert e.value.code == "AES_VERIFY_GRANT_UNBOUND"

    monkeypatch.setenv("AES_APPROVED_ROOT", str(tmp_path / "other-root"))
    with pytest.raises(PaAsesError) as e2:
        AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                     approved_state_db=state_db)
    assert e2.value.code == "AES_VERIFY_GRANT_UNAVAILABLE"


def test_gate_requires_explicit_approved_anchors(tmp_path, monkeypatch):
    root = _fake_root(tmp_path)
    state_db = tmp_path / "state.db"
    state_db.write_text("state", encoding="utf-8")
    gf = _grant(tmp_path, state_db)
    monkeypatch.delenv("AES_APPROVED_STATE_DB", raising=False)
    monkeypatch.delenv("AES_APPROVED_ROOT", raising=False)
    with pytest.raises(PaAsesError) as e:
        AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                     approved_aes_root=root)
    assert e.value.code == "AES_VERIFY_GRANT_UNBOUND"
    with pytest.raises(PaAsesError) as e2:
        AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                     approved_state_db=state_db)
    assert e2.value.code == "AES_VERIFY_GRANT_UNAVAILABLE"


def test_gate_accepts_explicit_environment_anchors(tmp_path, monkeypatch):
    """Environment is allowed only when both anchors are actually present."""
    root = _fake_root(tmp_path)
    state_db = tmp_path / "state.db"
    state_db.write_text("state", encoding="utf-8")
    gf = _grant(tmp_path, state_db)
    monkeypatch.setenv("AES_APPROVED_ROOT", str(root))
    monkeypatch.setenv("AES_APPROVED_STATE_DB", str(state_db))
    # The gate constructs; verify_startup fails later because the fake root
    # has no AES CLI, proving it reached the explicit invocation path.
    gate = AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate")
    with pytest.raises(PaAsesError):
        gate.verify_startup()
