from decimal import Decimal

import pytest

from pa_ases import quant, semantic
from pa_ases.util import PaAsesError


def test_point_in_time_and_replay(tmp_path):
    bars = [quant.Bar("A", "d1", "d1T16", Decimal("100")),
            quant.Bar("A", "d2", "d2T18", Decimal("105"))]
    assert [b.ts for b in quant.point_in_time(bars, "d2T17")] == ["d1"]
    orders = [{"key": "o", "instrument": "A", "qty": "1", "fill_id": "f", "price": "100"}]
    assert quant.replay(bars, orders, 1, "v").get("digest") == quant.replay(bars, orders, 1, "v").get("digest")
    assert quant.replay(bars, orders, 1, "v")["digest"] != quant.replay(bars, orders, 2, "v")["digest"]


def test_fill_dedupe_and_kill(tmp_path):
    ledger = quant.Ledger()
    ledger.submit(quant.Order("o", "A", Decimal("5")))
    assert ledger.apply_fill("o", "f1", Decimal("5"), Decimal("10"), quant.CostModel())["code"] == "APPLIED"
    assert ledger.apply_fill("o", "f1", Decimal("5"), Decimal("10"), quant.CostModel())["code"] == "DUPLICATE_FILL"
    pep = quant.RiskPEP(Decimal("10"), Decimal("1000"))
    pep.killed = True
    assert pep.check(quant.Order("n", "A", Decimal("1")), Decimal("10"))["code"] == "KILLED"


def test_idempotent_quant_state(tmp_path):
    st = quant.QuantState(tmp_path / "s.json")
    assert st.submit("k", {"q": "1"})["code"] == "ACCEPTED"
    assert st.submit("k", {"q": "1"})["code"] == "DUPLICATE"
    with pytest.raises(PaAsesError):
        st.submit("k", {"q": "2"})
    assert quant.QuantState(tmp_path / "s.json").data["orders"]["k"]["status"] == "INTENDED"


def test_semantic_types_aliases_and_times(tmp_path):
    w = semantic.World(tmp_path / "w.json")
    w.add_entity("P1", "person", "王小明", ["小明"])
    with pytest.raises(PaAsesError):
        w.add_entity("X", "robot", "非法")
    w.add_entity("O1", "org", "公司")
    w.add_fact("P1", "works_at", "O1", valid_time="2025-01-01", event_time="2024-12-01",
               recorded_at="2026-01-01", source="hr")
    assert w.query("works_at", as_of="2024-12-31") == []
    assert len(w.query("works_at", as_of="2025-06-01")) == 1
    with pytest.raises(PaAsesError):
        w.add_fact("P1", "works_at", "O1", valid_time="2025", event_time="2025",
                   recorded_at="2026", source="")


def test_semantic_action_pep_and_idempotency(tmp_path):
    w = semantic.World(tmp_path / "w.json")
    w.add_entity("P1", "person", "甲", ["甲一"])
    caps = {"agent": {"tools": ["set-label"], "scopes": ["entity:P1"]}}
    v0 = w.state["version"]
    ok = w.act(principal="agent", tool="set-label", entity_id="P1", label="VIP",
               expected_version=v0, key="k", capabilities=caps)
    assert ok["code"] == "APPLIED" and ok["postcondition_verified"]
    assert w.act(principal="agent", tool="set-label", entity_id="P1", label="VIP",
                 expected_version=v0, key="k", capabilities=caps)["code"] == "DUPLICATE"
    assert w.act(principal="nobody", tool="set-label", entity_id="P1", label="X",
                 expected_version=w.state["version"], key="k2", capabilities=caps)["code"] == "DENIED_TOOL"
    assert w.act(principal="agent", tool="set-label", entity_id="P1", label="X",
                 expected_version=v0, key="k3", capabilities=caps)["code"] == "VERSION_CONFLICT"


def test_semantic_migration_and_delete(tmp_path):
    assert semantic.migration_check("onto/1", "onto/2")["allowed"] is True
    assert semantic.migration_check("onto/2", "onto/1")["allowed"] is False
    w = semantic.World(tmp_path / "w.json")
    w.add_entity("P1", "person", "甲")
    w.delete_entity("P1")
    assert w.replay()["tombstones"] == ["P1"]
