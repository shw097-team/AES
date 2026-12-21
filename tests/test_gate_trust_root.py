"""U06 strict gate trust-root guards (candidate)."""
import json
from pathlib import Path

import pytest

from pa_ases.gate import AesGrantGate
from pa_ases.util import PaAsesError


def _grant(tmp_path, state_db):
    g = {"kind": "EXECUTION_GRANT", "grant_id": "grant-1", "task_id": "T01", "lane_id": "lane-main",
         "write_scope": ["evidence/x"], "digest": "a" * 64, "aes_state_db": str(state_db)}
    p = tmp_path / "grant.json"
    p.write_text(json.dumps(g), encoding="utf-8")
    return p


def test_gate_rejects_unapproved_state_db_and_root(tmp_path, monkeypatch):
    root = tmp_path / "fake-aes"
    (root / "src" / "aes").mkdir(parents=True)
    state_db = tmp_path / "state.db"
    gf = _grant(tmp_path, state_db)
    gate = AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                        approved_state_db=tmp_path / "other.db")
    with pytest.raises(PaAsesError) as e:
        gate.verify_startup()
    assert e.value.code == "AES_VERIFY_GRANT_UNBOUND"
    # approved DB matches, but approved root mismatch -> fail closed before subprocess
    gate2 = AesGrantGate(aes_root=root, grant_file=gf, state_dir=tmp_path / "gate",
                         approved_state_db=state_db)
    monkeypatch.setenv("AES_APPROVED_ROOT", str(tmp_path / "other-root"))
    with pytest.raises(PaAsesError) as e2:
        gate2.verify_startup()
    assert e2.value.code == "AES_VERIFY_GRANT_UNAVAILABLE"
