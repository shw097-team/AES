"""WP-05B host-neutral adapter contract, conformance suite and no-host-CLI run."""
import shutil
from pathlib import Path

import pytest

from aes.r21 import codex_adapter as ca
from aes.r21 import host_adapters as ha
from aes.r21.common import R21Error, verify_seal, write_json

ROOT = Path(__file__).resolve().parents[1]
CORE_FILES = [
    ROOT / "src" / "aes" / "r21" / "common.py",
    ROOT / "src" / "aes" / "r21" / "governance.py",
    ROOT / "src" / "aes" / "r21" / "runtime_loops.py",
    ROOT / "src" / "aes" / "r21" / "evaluation.py",
    ROOT / "src" / "aes" / "r21" / "cli_contract.py",
    ROOT / "src" / "aes" / "r21" / "host_adapters.py",
]


def _count_core_symbol_leaks():
    needles = ("codex", "~/.codex", ".codex")
    hits = 0
    for path in CORE_FILES:
        text = path.read_text(encoding="utf-8").lower()
        hits += sum(text.count(n) for n in needles)
    return hits


def test_wp_wp_05b(tmp_path, monkeypatch):
    # HostAdapter protocol contract methods exist
    for method in ("capabilities", "read", "write", "run", "spawn", "plan_export"):
        assert callable(getattr(ha.HostAdapter, method))

    # default codex adapter and fake second host both pass the conformance suite
    codex = ca.CodexHostAdapter(tmp_path / "codex-host")
    fake = ha.FakeSecondHostAdapter(tmp_path / "fake-host")
    codex_report = ha.adapter_conformance_suite(codex, tmp_path / "codex-host")
    fake_report = ha.adapter_conformance_suite(fake, tmp_path / "fake-host")
    assert codex_report["ok"] is True, codex_report
    assert fake_report["ok"] is True, fake_report
    assert codex_report["metrics"]["adapter_conformance_pass"] == 1.0
    assert fake_report["metrics"]["adapter_conformance_pass"] == 1.0
    verify_seal(codex_report)
    verify_seal(fake_report)

    # no-CLI environment: read-only plan + doctor + sample loop works without any binary search
    monkeypatch.setenv("PATH", "")
    def _no_which(*_a, **_k):
        raise AssertionError("core must not search host executables")
    monkeypatch.setattr(shutil, "which", _no_which)
    fake_root = tmp_path / "no-cli-host"
    (fake_root).mkdir(parents=True, exist_ok=True)
    (fake_root / "profile.json").write_text('{"profile": "aes-joint"}', encoding="utf-8")
    adapter = ha.FakeSecondHostAdapter(fake_root)
    loop = ha.readonly_plan_doctor_sample_loop(adapter)
    assert loop["ok"] is True
    assert loop["adapter"] == adapter.adapter_name
    assert loop["host_authenticity_verified"] is False
    assert loop["sample_loop"]["ok"] is True
    verify_seal(loop)

    # host receipt names adapter/version, not binary path
    receipt = ha.host_receipt(adapter, operation="probe", digest="a" * 64)
    assert receipt["adapter"] == adapter.adapter_name
    assert receipt["adapter_version"] == adapter.adapter_version
    text = str(receipt).lower()
    assert ".exe" not in text and ":\\" not in text and "/codex/" not in text
    assert receipt["host_authenticity_verified"] is False
    assert receipt["authority_created"] is False
    assert receipt["runtime_created"] is False

    # adapters cannot create authority or runtime; mint_grant is stripped
    exported = adapter.plan_export({
        "plan_id": "p", "host_authenticity_verified": True,
        "mint_grant": {"scope": "*"}, "authority": "OWNER",
    })
    assert exported["plan"]["host_authenticity_verified"] is False
    assert exported["plan"]["authority_created"] is False
    assert exported["plan"]["runtime_created"] is False
    assert "mint_grant" not in exported["plan"]

    # missing capability fails closed
    limited = ha.FakeSecondHostAdapter(tmp_path / "limited", capabilities={
        "write": False, "run": False, "spawn": False})
    with pytest.raises(ha.HostAdapterError) as exc:
        limited.write("a.txt", b"x")
    assert exc.value.code == "ADAPTER_CAPABILITY_MISSING"
    with pytest.raises(ha.HostAdapterError) as exc:
        limited.run(["echo", "hi"])
    assert exc.value.code == "ADAPTER_CAPABILITY_MISSING"
    with pytest.raises(ha.HostAdapterError) as exc:
        ha.require_capabilities(limited, ["write"])
    assert exc.value.code == "ADAPTER_CAPABILITY_MISSING"
    limited_report = ha.adapter_conformance_suite(limited, tmp_path / "limited")
    assert limited_report["ok"] is True

    # core has no host-specific symbols or executable search
    leaks = _count_core_symbol_leaks()
    assert leaks == 0
    core_text = "\n".join(p.read_text(encoding="utf-8") for p in CORE_FILES)
    assert "shutil.which" not in core_text
    assert "~/.codex" not in core_text
    metrics = {
        "adapter_conformance_pass": bool(codex_report["ok"] and fake_report["ok"]),
        "codex_symbol_leaks_in_core": leaks,
    }
    assert metrics["adapter_conformance_pass"] is True
    write_json(tmp_path / "adapter-metrics.json", metrics)


def test_ac_aes_414(tmp_path, monkeypatch):
    # no-host-CLI environment completes read-only plan + doctor + sample loop
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(shutil, "which",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("which called")))
    fake_root = tmp_path / "clean-vm"
    fake_root.mkdir()
    (fake_root / "profile.json").write_text('{"profile": "aes-joint"}', encoding="utf-8")
    fake = ha.FakeSecondHostAdapter(fake_root)
    loop = ha.readonly_plan_doctor_sample_loop(fake)
    assert loop["ok"] is True
    assert loop["doctor"]["ok"] is True
    assert loop["plan_export"]["adapter"] == "fake-second-host"
    assert loop["sample_loop"]["ok"] is True
    assert loop["host_authenticity_verified"] is False

    # adapter conformance passes for codex adapter and fake second host
    codex = ca.CodexHostAdapter(tmp_path / "codex-root")
    assert ha.adapter_conformance_suite(codex, tmp_path / "codex-root")["ok"] is True
    assert ha.adapter_conformance_suite(fake, fake_root)["ok"] is True

    # host receipt names adapter/version, not host binary path
    for adapter in (codex, fake):
        receipt = ha.host_receipt(adapter, operation="conformance")
        assert receipt["adapter"] == adapter.adapter_name
        assert receipt["adapter_version"] == adapter.adapter_version
        assert ".exe" not in str(receipt).lower()
        assert "\\" not in str(receipt)
        verify_seal(receipt)

    # adapters cannot create authority/runtime; missing capabilities fail closed
    plan = codex.plan_export({"plan_id": "x", "host_authenticity_verified": True,
                              "mint_grant": {"scope": "*"}})
    assert plan["plan"]["authority_created"] is False
    assert plan["plan"]["runtime_created"] is False
    assert "mint_grant" not in plan["plan"]
    no_write = ha.FakeSecondHostAdapter(tmp_path / "ro", capabilities={"write": False})
    with pytest.raises(R21Error) as exc:
        no_write.write("x.txt", b"data")
    assert exc.value.code == "ADAPTER_CAPABILITY_MISSING"
    # core modules carry no host-specific symbol leaks or executable search
    assert _count_core_symbol_leaks() == 0
