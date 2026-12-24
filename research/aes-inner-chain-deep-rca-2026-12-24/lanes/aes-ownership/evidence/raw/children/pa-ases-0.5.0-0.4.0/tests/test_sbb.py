"""R2-P8 SBB per-tool state machine and fail-closed admission (REQ-AES-042)."""

import json

import pytest

from pa_ases import sbb
from pa_ases.util import PaAsesError


def named(need_id="need-search", tool_id="ripgrep"):
    ledger = sbb.new_ledger()
    sbb.discover(ledger, {"tool_id": tool_id, "name": "ripgrep",
                          "need_id": need_id, "version": "14.1.0"})
    return ledger


def selected(need_id="need-search", tool_id="ripgrep"):
    ledger = named(need_id, tool_id)
    sbb.select(ledger, tool_id, reason="既有 native grep 不足，需跨檔案正則")
    return ledger


def qualified(need_id="need-search", tool_id="ripgrep"):
    ledger = selected(need_id, tool_id)
    sbb.qualify(
        ledger, tool_id,
        pin="14.1.0",
        license_status="MIT",
        smoke={"ok": True, "cmd": "rg --version"},
        exit_code=0,
        fallback="系統 grep",
        rollback="移除 PATH shim 並還原 pin",
    )
    return ledger


def grant(need_id="need-search", grant_id="G1"):
    return {"grant_id": grant_id, "need_id": need_id,
            "owner_explicit": True, "approved_by": "Owner"}


def test_full_valid_lifecycle_and_state_records(tmp_path):
    ledger = qualified()
    tool = sbb.activate(ledger, "ripgrep", grant=grant())
    assert tool["state"] == "Active"
    assert tool["active_grant"]["grant_id"] == "G1"
    assert tool["qualified"]["exit"] == 0
    assert tool["installed"] is False and tool["side_effects"] == "not_performed"
    history_states = [h["state"] for h in tool["history"]]
    assert history_states == ["Named", "Selected", "Qualified", "Active"]
    phases = [e["phase"] for e in ledger["events"]]
    assert phases[0] == "DISCOVER"
    assert set(phases) <= set(sbb.PHASES)
    assert "ADMIT" in phases
    sbb.reassess(ledger, "ripgrep", reason="native 能力已覆蓋", outcome="RETAINED")
    assert ledger["events"][-1]["phase"] == "REASSESS"
    out = sbb.write_decisions(ledger, tmp_path / "sbb")
    tsv = (tmp_path / "sbb" / "SBB-DECISIONS.tsv").read_text(encoding="utf-8")
    header = tsv.splitlines()[0].split("\t")
    assert "tool_id" in header and "state" in header and "grant_id" in header
    row = tsv.splitlines()[1].split("\t")
    assert row[header.index("state")] == "Active"
    assert row[header.index("grant_id")] == "G1"
    assert row[header.index("installed")] == "False"
    assert row[header.index("side_effects")] == "not_performed"
    doc = json.loads((tmp_path / "sbb" / "SBB-DECISIONS.json").read_text(encoding="utf-8"))
    assert doc["tools"][0]["state"] == "Active"
    assert any(e["phase"] == "REASSESS" for e in doc["events"])


def test_state_machine_rejects_skipping_states():
    ledger = named()
    with pytest.raises(PaAsesError) as exc:
        sbb.qualify(ledger, "ripgrep", pin="1", license_status="MIT",
                    smoke="ok", exit_code=0, fallback="grep", rollback="rm")
    assert exc.value.code == "SBB_TRANSITION_INVALID"
    with pytest.raises(PaAsesError) as exc2:
        sbb.activate(ledger, "ripgrep", grant=grant())
    assert exc2.value.code == "SBB_TRANSITION_INVALID"
    ledger2 = selected()
    with pytest.raises(PaAsesError) as exc3:
        sbb.activate(ledger2, "ripgrep", grant=grant())
    assert exc3.value.code == "SBB_TRANSITION_INVALID"


def test_selected_requires_selection_reason():
    ledger = named()
    for reason in ("", "   ", None):
        with pytest.raises(PaAsesError) as exc:
            sbb.select(ledger, "ripgrep", reason=reason)
        assert exc.value.code == "SBB_SELECTION_REASON_REQUIRED"
    assert ledger["tools"]["ripgrep"]["state"] == "Named"


@pytest.mark.parametrize(
    "kwargs,code",
    [
        ({"pin": ""}, "SBB_PIN_REQUIRED"),
        ({"license_status": ""}, "SBB_LICENSE_REQUIRED"),
        ({"license_status": "unknown"}, "SBB_LICENSE_NOT_ACCEPTED"),
        ({"license_status": "denied"}, "SBB_LICENSE_NOT_ACCEPTED"),
        ({"smoke": None}, "SBB_SMOKE_REQUIRED"),
        ({"smoke": {"ok": False}}, "SBB_SMOKE_FAILED"),
        ({"exit_code": None, "smoke": "ran"}, "SBB_EXIT_REQUIRED"),
        ({"exit_code": 1}, "SBB_EXIT_NONZERO"),
        ({"exit_code": 2, "smoke": {"ok": True, "exit": 2}}, "SBB_EXIT_NONZERO"),
        ({"fallback": ""}, "SBB_FALLBACK_REQUIRED"),
        ({"rollback": ""}, "SBB_ROLLBACK_REQUIRED"),
    ],
)
def test_qualified_hard_gates_reject_missing_or_failed_evidence(kwargs, code):
    ledger = selected()
    base = dict(pin="14.1.0", license_status="MIT",
                smoke={"ok": True, "exit": 0}, exit_code=0,
                fallback="grep", rollback="rm")
    base.update(kwargs)
    with pytest.raises(PaAsesError) as exc:
        sbb.qualify(ledger, "ripgrep", **base)
    assert exc.value.code == code
    assert ledger["tools"]["ripgrep"]["state"] == "Selected"


@pytest.mark.parametrize(
    "bad_grant,code",
    [
        (None, "SBB_GRANT_REQUIRED"),
        ({"grant_id": "G1", "need_id": "need-search",
          "owner_explicit": True, "approved_by": "assistant"},
         "SBB_GRANT_OWNER_REQUIRED"),
        ({"grant_id": "", "need_id": "need-search",
          "owner_explicit": True}, "SBB_GRANT_ID_REQUIRED"),
        ({"grant_id": "G1", "need_id": "other",
          "owner_explicit": True}, "SBB_GRANT_NEED_MISMATCH"),
        ({"grant_id": "G1", "need_id": "",
          "owner_explicit": True}, "SBB_GRANT_NEED_REQUIRED"),
    ],
)
def test_active_requires_owner_explicit_per_need_grant(bad_grant, code):
    ledger = qualified()
    with pytest.raises(PaAsesError) as exc:
        sbb.activate(ledger, "ripgrep", grant=bad_grant)
    assert exc.value.code == code
    assert ledger["tools"]["ripgrep"]["state"] == "Qualified"


def test_active_rejects_reused_grant_across_needs():
    ledger = sbb.new_ledger()
    for tool_id, need_id in (("tool-a", "need-a"), ("tool-b", "need-b")):
        sbb.discover(ledger, {"tool_id": tool_id, "name": tool_id,
                              "need_id": need_id})
        sbb.select(ledger, tool_id, reason="candidate")
        sbb.qualify(ledger, tool_id, pin="1.0", license_status="MIT",
                    smoke="ok", exit_code=0, fallback="fallback",
                    rollback="rollback")
    # Same grant id cannot be bound to two needs.
    g = {"grant_id": "shared", "need_id": "need-a", "owner_explicit": True}
    sbb.activate(ledger, "tool-a", grant=g)
    g2 = {"grant_id": "shared", "need_id": "need-b", "owner_explicit": True}
    with pytest.raises(PaAsesError) as exc:
        sbb.activate(ledger, "tool-b", grant=g2)
    assert exc.value.code == "SBB_GRANT_REUSED"
    assert ledger["tools"]["tool-b"]["state"] == "Qualified"


def test_auto_install_and_download_are_forbidden_and_not_performed(tmp_path):
    ledger = sbb.new_ledger()
    with pytest.raises(PaAsesError) as exc:
        sbb.discover(ledger, {"tool_id": "x", "need_id": "n",
                              "auto_install": True})
    assert exc.value.code == "SBB_INSTALL_FORBIDDEN"
    assert "not performed" in exc.value.message_zh
    with pytest.raises(PaAsesError) as exc2:
        sbb.ensure_no_install({"download": "latest"})
    assert exc2.value.code == "SBB_INSTALL_FORBIDDEN"
    report = sbb.install_not_performed("x")
    assert report["performed"] is False
    assert report["status"] == "not_performed"
    # A blocked payload did not create a tool.
    assert ledger["tools"] == {}
    # Even a normal tool remains explicitly not installed.
    ledger2 = named()
    out = sbb.write_decisions(ledger2, tmp_path / "sbb")
    assert out["rows"][0]["installed"] is False
    assert out["rows"][0]["side_effects"] == "not_performed"


def test_reassess_can_eliminate_and_rollback_revokes_grant():
    ledger = qualified()
    sbb.activate(ledger, "ripgrep", grant=grant())
    tool = sbb.reassess(ledger, "ripgrep", reason="native 功能已足夠",
                        outcome="ELIMINATED", replacement="native search")
    assert tool["state"] == "Eliminated"
    assert tool["active_grant"] is None
    assert tool["replacement"] == "native search"
    assert ledger["events"][-1]["phase"] == "REASSESS"
    assert ledger["events"][-1]["action"] == "eliminated"
    rows = sbb.decision_rows(ledger)
    assert rows[0]["decision"] == "ELIMINATED"
    assert rows[0]["grant_id"] == ""

    ledger2 = qualified(tool_id="tool-b", need_id="need-b")
    sbb.activate(ledger2, "tool-b", grant=grant("need-b", "G2"))
    rolled = sbb.rollback(ledger2, "tool-b", reason="smoke 後發現不相容",
                          target="Qualified")
    assert rolled["state"] == "Qualified"
    assert rolled["active_grant"] is None
    assert ledger2["events"][-1]["phase"] == "REASSESS"
    with pytest.raises(PaAsesError) as exc:
        sbb.rollback(ledger2, "tool-b", reason="no", target="Active")
    assert exc.value.code == "SBB_TRANSITION_INVALID"
