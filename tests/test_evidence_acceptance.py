import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_e2e_summary_and_bindings():
    e2e = ROOT / "evidence" / "vnext" / "e2e"
    historical = ROOT / "evidence" / "e2e" / "e2e-summary.json"
    if historical.is_file():
        old = json.loads(historical.read_text(encoding="utf-8"))
        assert old["version"] == "0.4.0" and old["ambp_revision"] == "2026.12.20-r4"
    summary = json.loads((e2e / "e2e-summary.json").read_text(encoding="utf-8"))
    # evidence/vnext/e2e is regenerated for the current AMBP release.
    assert summary["ok"] is True and summary["version"] == "1.0.0"
    assert summary["ambp_revision"] == "2026.12.23-r14"
    bundle = json.loads((ROOT / "AMBP" / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "core" / "AES.lock.json").read_text(encoding="utf-8"))
    verify_receipt = json.loads((e2e / "ambp-bundle-verify.json").read_text(encoding="utf-8"))
    assert summary["steps"]["ambp_bundle"]["bundle_digest"] == bundle["bundle_digest"]
    assert summary["steps"]["ambp_bundle"]["content_digest"] == bundle["content_digest"]
    assert verify_receipt["bundle_digest"] == bundle["bundle_digest"]
    assert verify_receipt["content_digest"] == bundle["content_digest"]
    live_bundle = json.loads((ROOT / "AMBP" / "r19" / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    assert lock["components"]["AES"]["ambp_bundle_digest"] == live_bundle["bundle_digest"]
    assert lock["components"]["AES"]["ambp_bundle_content_digest"] == live_bundle["content_digest"]
    assert summary["steps"]["host_probe"]["plan_available"] is False
    assert summary["steps"]["host_probe"]["plan_mode"] == "portable_execplan_fallback"
    assert summary["steps"]["activation_gate"]["ok"] is True
    assert summary["steps"]["activation_gate"]["unactivated_begin_refused"] == "ACTIVATION_REQUIRED"
    assert summary["steps"]["round_guard"]["round3_state"] == "EXHAUSTED"
    assert summary["steps"]["round_guard"]["fourth_begin_refused"] == "TERMINAL_STATE"
    bind = json.loads((e2e / "ckrs-v050-binding-receipt.json").read_text(encoding="utf-8"))
    assert bind["kind"] == "AES_CKRS_V050_BINDING_RECEIPT"
    assert bind["contract_family"] == "ckrs-v0.5.0"
    assert bind["host_authenticity_verified"] is False
    assert bind["acceptance_scope"] == "LOCAL_TEST_ENV_ONLY_STRUCTURAL"
    assert bind["checks"]["run_binding_verified"] is True
    assert bind["checks"]["manifest_verified"] is True
    assert bind["child_ckrs_run"]["jit_status"] == "COMPLETE"
    assert summary["steps"]["ckrs_binding"].get("activation_accepts_binding") is True
    assert summary["steps"]["ckrs_live_binding"]["status"] == "VERIFIED_READBACK"
    cee = json.loads((e2e / "cee-synthetic-demo.json").read_text(encoding="utf-8"))
    assert cee["synthetic"] is True
    assert "NOT evidence" in cee["note"]
    assert cee["evaluation"]["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_loop_log_bounded_and_complete_stages():
    text = (ROOT / "evidence" / "loop" / "LOOP-LOG-v0.5.0-r6.md").read_text(encoding="utf-8")
    nums = [int(n) for n in re.findall(r"(?m)^## Iteration (\d+)\b", text)]
    assert 1 <= len(nums) <= 5
    assert nums == list(range(1, len(nums) + 1))
    low = text.lower()
    for kw in ("execute", "review", "test", "research", "rca", "repair", "regression", "acceptance"):
        assert kw in low, kw
