"""Cross-repo behavioral integration tests for AES r23 P0-4 and P0-6."""
from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parent
PA = WS / "AES-PA-ASES"
CKRS = WS / "AES-CKRS"


def test_p0_04_cross_repo_pa_chain_gates_real_and_tampered(tmp_path):
    pa_src = str(PA / "src")
    if pa_src not in sys.path:
        sys.path.insert(0, pa_src)
    from pa_ases import chain, chain_gates  # noqa: PLC0415
    from pa_ases.assure import tree_digest  # noqa: PLC0415
    out = tmp_path / "chain"
    res = chain.run_thin_chain(out, PA / "sources.json")
    assert res["status"] == "COMPLETE"
    consumer = json.loads((out / "v1-consumer-receipt.json").read_text(encoding="utf-8"))
    assert consumer["fde_gates_ok"] is True
    assert chain.verify_v1_consumer_receipt(consumer, out)["ok"] is True
    ev = json.loads((out / "assurance/nine-gate-evidence.json").read_text(encoding="utf-8"))
    subject = tree_digest(out / "bundle")
    assert chain_gates.validate_nine_gate_evidence(
        ev, subject_digest=subject, root=out)["ok"] is True
    bad = copy.deepcopy(ev)
    bad["oracle_lock"]["oracle_digest"] = "0" * 64
    assert chain_gates.validate_nine_gate_evidence(
        bad, subject_digest=subject, root=out)["ok"] is False


def test_p0_06_cross_repo_aikd_true_fixture_and_fake_x_negative():
    ckrs_scripts = str(CKRS / "plugin-dist/ckrs/scripts")
    # Other installed-cache tests may have imported a temporary fixture copy
    # of ``ckrs_runtime`` into this pytest process.  Evict it so this
    # cross-repo test really loads the committed CKRS r23 plugin runtime.
    for name in [n for n in sys.modules
                 if n == "ckrs_runtime" or n.startswith("ckrs_runtime.")]:
        sys.modules.pop(name, None)
    while ckrs_scripts in sys.path:
        sys.path.remove(ckrs_scripts)
    sys.path.insert(0, ckrs_scripts)
    spec = importlib.util.spec_from_file_location(
        "ckrs_r23_test_fixture",
        CKRS / "plugin-dist/ckrs/tests/test_r23_aikd.py",
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    from ckrs_runtime import aikd  # noqa: PLC0415
    verdict, sig = mod.signed({
        "evaluator": "independent-cross-repo",
        "blinded": True, "closed_book": True, "frozen_target": True,
        "closed_book_correct_rate": 0.94, "critical_omissions": 0,
    })
    res = aikd.evaluate_corpus(
        mod.corpus_two(), nrtv_verdict=verdict,
        nrtv_signature=sig, command="aikd-preview")
    assert res["status"] == "PASS_STRUCTURAL_CONTRACT"
    assert res["replacement_claim_allowed"] is False
    assert res["coverage"]["source"]["denominator"] == 2
    assert res["coverage"]["semantic"]["denominator"] == 2
    assert res["coverage"]["body"]["denominator"] == 24
    assert all(len(c["prose_slots"]) == 12 for c in res["capsules_and_prose"])
    bad = {
        "domain": "x", "sources": [{"source_id": "x", "text": "x", "locator": "x"}],
        "terminology": [{"term": "x"}],
        "eee": [{"id": "x", "level": "x", "definition": "x", "mechanism": "x",
                 "workflow": "x", "example": "x", "risk": "x", "locator": "x"}],
        "clusters": [{"cluster_id": "x", "route": "x",
                      "capsule": {k: "x" for k in aikd.CAPSULE_FIELDS},
                      "prose": {k: "x" for k in aikd.SLOTS},
                      "evidence": [{"source_id": "x", "locator": "x", "quote": "x"}]}],
    }
    bad_res = aikd.evaluate_corpus(
        bad, nrtv_verdict=verdict, nrtv_signature=sig,
        command="aikd-replacement-check")
    assert bad_res["status"] != "PASS_STRUCTURAL_CONTRACT"
    assert bad_res["replacement"]["allowed"] is False


def test_p0_06_aes_consumer_real_ckrs_call_and_consumption_receipt(tmp_path):
    from aes import capability_routing  # noqa: PLC0415

    src = CKRS / "evidence/r23"
    out_base = tmp_path / "run"
    out_dir = out_base / "P0-6"
    res = capability_routing.invoke_and_consume_ckrs_aikd(
        workspace=WS,
        task_id="P0-6-AIKD-E2E",
        task_features=["full_heterogeneous_body_compilation"],
        corpus_path=src / "fixture-corpus.json",
        ckrs_plugin_root=CKRS / "plugin-dist/ckrs",
        output_dir=out_dir,
        base_dir=out_base,
        denominator_manifest_path=src / "AIKD-DENOMINATOR-MANIFEST.json",
        nrtv_verdict_path=src / "fixture-verdict.json",
        nrtv_signature_path=src / "fixture-signature.json",
        skill_name="research",
    )
    assert res["ok"] is True and res["triggered"] is True
    assert res["status"] == "INVOKED_AND_CONSUMED"
    for name in (
        "AIKD-TRIGGER.json", "AIKD-CLI-RECEIPT.json",
        "AIKD-CAPABILITY-INVOCATION.json",
        "AIKD-CONSUMER-HANDOFF.json",
        "AIKD-CAPABILITY-CONSUMPTION.json",
        "AIKD-CAPABILITY-ROUTING.json",
        "aikd-e2e/AIKD-RESULT.json",
        "aikd-e2e/AIKD-COVERAGE.json",
        "aikd-e2e/AIKD-OPEN.md",
    ):
        assert (out_dir / name).is_file(), name
    trigger = json.loads((out_dir / "AIKD-TRIGGER.json").read_text(encoding="utf-8"))
    assert trigger["status"] == "INVOKED"
    assert trigger["semantic_pass"] is False
    assert trigger["replacement_claim_allowed"] is False
    assert trigger["consumed_cli_receipt_digest"] == res["cli_receipt_digest"]
    assert trigger["trigger_basis"] == ["full_heterogeneous_body_compilation"]
    cons = json.loads(
        (out_dir / "AIKD-CAPABILITY-CONSUMPTION.json").read_text(encoding="utf-8"))
    assert cons["consumer"] == capability_routing.CAPABILITIES["ckrs_aikd"]["consumer"]
    assert cons["input_digest"] == res["result_digest"]
    assert cons["semantic_pass"] is False
    assert cons["consumer_output_digest"] == res["consumer_output_sha256"]
    verified = capability_routing.verify_aikd_receipts(
        out_dir, base_dir=out_base, task_id="P0-6-AIKD-E2E")
    assert verified["ok"], verified["errors"]
    routing = json.loads(
        (out_dir / "AIKD-CAPABILITY-ROUTING.json").read_text(encoding="utf-8"))
    validation = routing["validation"]
    assert validation["ok"] is True
    task_validation = validation["results"]["P0-6-AIKD-E2E"]
    assert task_validation["counts"]["INVOKED"] == 1
    assert task_validation["consumed"] == 1
    # Tampering the consumed result must invalidate the receipt chain.
    bad_base = tmp_path / "tampered"
    bad_out = bad_base / "P0-6"
    shutil.copytree(out_dir, bad_out)
    rp = bad_out / "aikd-e2e/AIKD-RESULT.json"
    rp.write_bytes(rp.read_bytes() + b"\n")
    bad = capability_routing.verify_aikd_receipts(
        bad_out, base_dir=bad_base, task_id="P0-6-AIKD-E2E")
    assert bad["ok"] is False
    assert any("AIKD_RESULT_SHA_MISMATCH" in e for e in bad["errors"])
    # No trigger means no AIKD sidecar at all.
    out_none = tmp_path / "no-trigger" / "P0-6"
    not_triggered = capability_routing.invoke_and_consume_ckrs_aikd(
        workspace=WS, task_id="P0-6-ORDINARY-RESEARCH",
        task_features=["ordinary_research"],
        corpus_path=src / "fixture-corpus.json",
        ckrs_plugin_root=CKRS / "plugin-dist/ckrs",
        output_dir=out_none,
        base_dir=tmp_path / "no-trigger",
    )
    assert not_triggered["triggered"] is False
    assert not_triggered["sidecar_created"] is False
    assert not out_none.exists()
