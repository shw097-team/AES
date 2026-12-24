"""R57/B5: representative Quant and Semantic slices, including cross-domain isolation."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from pa_ases.quant import CostModel, Ledger, Order, SummaryView
from pa_ases.util import PaAsesError

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


QUANT = _load("quant_paper_loop", ROOT / "examples" / "quant_paper_loop.py")
SEMANTIC = _load("semantic_world_loop", ROOT / "examples" / "semantic_world_loop.py")


def test_quant_slice_is_deterministic_and_point_in_time():
    out = QUANT.run()
    assert out["mode"] == "paper"
    assert out["digest_reproduced"] is True
    assert out["live_refused"] is True
    assert all(bar[2] <= out["decision_at"] for bar in out["visible_bars"])
    assert "C" not in out["universe"]["included"]
    assert "D" in out["universe"]["excluded_delisted"]
    assert any(r["code"] == "LIMIT_QTY" for r in out["refusals"])
    assert out["windows"]["ok"] is True
    assert out["windows"]["disjoint"] is True
    assert "mom-A-2026-01-03T16:00" in out["orders"]
    assert out["live_pep"]["code"] == "NO_LIVE_AUTH"
    from pa_ases import quant
    base = quant.replay([], [], seed=7, version="paper-2026-12-12")
    other_seed = quant.replay([], [], seed=8, version="paper-2026-12-12")
    other_version = quant.replay([], [], seed=7, version="paper-2026-12-13")
    assert base["digest"] != other_seed["digest"]
    assert base["digest"] != other_version["digest"]


def test_semantic_slice_policy_provenance_and_reversal(tmp_path):
    out = SEMANTIC.run(tmp_path)
    assert out["missing_source_rejected"] == "INVALID_REFERENCE"
    assert out["set_label"] == "APPLIED"
    assert out["restore_label"] == "APPLIED"
    assert out["duplicate_action"] == "DUPLICATE"
    assert out["denied_tool"] == "DENIED_TOOL"
    assert out["denied_scope"] == "DENIED_SCOPE"
    assert out["stale_version"] == "VERSION_CONFLICT"
    assert out["works_at_visible_before_delete"] == 1
    assert out["works_at_visible_after_delete"] == 0
    assert out["replay"]["facts"] < out["facts"]
    assert out["migration_forward"]["allowed"] is True
    assert out["migration_backward"]["allowed"] is False
    assert out["cross_domain_denied"] == "DENIED_READONLY"
    assert out["quant_ledger_untouched"] is True
    assert out["replay"]["visible_labels"] == {}
    assert out["replay"]["labels"] == {}  # delete removes the label


def test_cross_domain_view_cannot_write():
    ledger = Ledger()
    ledger.submit(Order(key="k", instrument="A", qty=1))
    view = SummaryView(ledger)
    with pytest.raises(PaAsesError):
        view.write_ledger({"cash": "0"})
    assert view.get("fill_count") == 0
