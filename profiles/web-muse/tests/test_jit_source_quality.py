"""JIT+ source-quality gate (blueprint v4): classification, ratio cap,
material-claim support quality, suspicious-declaration heuristics."""
from __future__ import annotations

import json

import pytest

from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import WebMuseError

CHAPTERS = ["架構與機制比較", "效能與成本宣稱分級", "矛盾與爭議",
            "維運與風險", "適用場景矩陣", "參考架構與決策樹",
            "可執行驗證協定與切換門檻", "證據缺口清單"]


def make_service(tmp_path):
    policy = make_policy(tmp_path / "policy.json",
                         allowed_roots=["example.test"])
    return WebMuseService(tmp_path / "data", policy_path=policy)


def item(i, quality="CURRENT_PRIMARY", url=None, title=None):
    it = {"url": url or f"https://s{i}.example.test/doc{i}",
          "title": title or f"Doc{i}",
          "text": f"Fact {i}: value {i} units.\n",
          "retrieved_at": "2026-12-17T00:10:00+08:00",
          "operator_statement": "Fetched via platform browser.open.",
          "source_tool": "browser.open"}
    if quality is not None:
        it["source_quality"] = quality
    return it


def setup_task(tmp_path, items):
    service = make_service(tmp_path)
    st = service.jit_intake({"items": items}, question="Q?",
                            scope_id="srcq")
    draft = "# 報告\n" + "".join(
        f"## {c}\n這是本章的實質內容，包含比較、數字與判斷依據，長度足夠。\n"
        for c in CHAPTERS)
    draft += "## 來源清單\n" + "".join(f"- {it['url']}\n" for it in items)
    return service, st["task_id"], draft


def good_meta(**over):
    meta = {"searches": 60, "opens": 40, "primary_sources": 10,
            "independent_measurements": 3, "parallel_lanes": 3,
            "adversarial_rounds": 1, "gap_rounds": 1,
            "wall_seconds": 900,
            "local_leg": {"qmd_vsearch_rounds": 1,
                          "ckrs_local_search_rounds": 1,
                          "local_hits": 0, "no_hit_disclosed": True}}
    meta.update(over)
    return meta


def test_quality_ratio_over_25pct_blocked(tmp_path):
    items = [item(i) for i in range(10)] + [
        item(10 + i, "LEGACY") for i in range(3)] + [
        item(13 + i, "THIRD_PARTY_SUMMARY") for i in range(2)]
    service, tid, draft = setup_task(tmp_path, items)  # 5/15 = 33%
    res = service.jit_check(tid, draft, good_meta())
    assert res["ok"] is False
    assert "source_quality_ratio" in {f["item"] for f in res["failures"]}
    assert res["source_quality"]["counts"]["LEGACY"] == 3


def test_quality_ratio_within_cap_passes(tmp_path):
    items = [item(i) for i in range(11)] + [
        item(11, "LEGACY"), item(12, "THIRD_PARTY_SUMMARY"),
        item(13, "INDEPENDENT_MEASUREMENT"),
        item(14, "INDEPENDENT_MEASUREMENT")]
    service, tid, draft = setup_task(tmp_path, items)  # 2/15 = 13%
    service.jit_claims(tid, draft, [{
        "claim_id": "C1", "text": "關鍵主張數字 42。", "material": True,
        "support": [{"url": items[0]["url"], "line": 12,
                     "excerpt": "Fact 0: value 0 units."}]}])
    res = service.jit_check(tid, draft, good_meta(
        independent_measurements=2))
    assert res["ok"] is True, res["failures"]
    assert res["source_quality"]["gate_applied"] is True


def test_partial_declaration_blocked_nonwaivable(tmp_path):
    items = [item(i) for i in range(14)] + [item(14, None)]
    service, tid, draft = setup_task(tmp_path, items)
    res = service.jit_check(tid, draft, good_meta(),
                            waive=["source_quality_undeclared"])
    assert res["ok"] is False
    assert "source_quality_undeclared" in {
        f["item"] for f in res["failures"]}


def test_invalid_quality_rejected_at_intake(tmp_path):
    service = make_service(tmp_path)
    with pytest.raises(WebMuseError):
        service.jit_intake({"items": [item(0, "BEST_EVER")]},
                           question="Q?", scope_id="srcq")


def test_suspicious_declaration_disclosed(tmp_path):
    items = [item(i) for i in range(14)] + [item(
        14, "CURRENT_PRIMARY",
        url="https://medium.example.test/best-tools-2024",
        title="Top 10 Best Tools 2024")]
    service, tid, draft = setup_task(tmp_path, items)
    res = service.jit_check(tid, draft, good_meta())
    assert res["source_quality"]["suspicious"], res["source_quality"]
    assert "source_quality_suspicious" in {
        f["item"] for f in res["failures"]} | set(res["waived"])


def test_material_claim_needs_quality_support(tmp_path):
    items = [item(i) for i in range(13)] + [
        item(13, "LEGACY"), item(14, "THIRD_PARTY_SUMMARY")]
    service, tid, draft = setup_task(tmp_path, items)
    claims = [{"claim_id": "C1", "text": "關鍵主張數字 42。",
               "material": True,
               "support": [{"url": items[13]["url"], "line": 12,
                            "excerpt": "Fact 13: value 13 units."}]}]
    service.jit_claims(tid, draft, claims)
    res = service.jit_check(tid, draft, good_meta(),
                            waive=["material_support_quality"])
    assert res["ok"] is False
    assert "material_support_quality" in {
        f["item"] for f in res["failures"]}


def test_quality_stored_and_tamper_detected(tmp_path):
    items = [item(i) for i in range(15)]
    service, tid, draft = setup_task(tmp_path, items)
    task_dir = service.tasks_dir / tid
    rec = json.loads(next((task_dir / "fetches").glob("*/record.json"))
                     .read_text(encoding="utf-8"))
    assert rec["source_quality"] == "CURRENT_PRIMARY"
    # relabel record quality -> ledger cross-check must fail closed
    rec_path = next((task_dir / "fetches").glob("*/record.json"))
    rec["source_quality"] = "LEGACY"
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(WebMuseError):
        service.jit_check(tid, draft, good_meta())


def test_no_claim_gate_not_vacuous_pass(tmp_path):
    items = [item(i, "COMPETITOR") for i in range(15)]
    service, tid, draft = setup_task(tmp_path, items)
    res = service.jit_check(tid, draft, good_meta())
    assert res["ok"] is False
    assert "material_support_quality" in {f["item"] for f in res["failures"]}


def test_url_variants_do_not_dilute(tmp_path):
    items = [item(i) for i in range(10)] + [
        item(10 + i, "LEGACY") for i in range(5)] + [
        item(20 + i, "CURRENT_PRIMARY",
             url=f"https://s{i}.example.test/doc{i}?utm_source=x#frag")
        for i in range(5)]
    service, tid, draft = setup_task(tmp_path, items)
    res = service.jit_check(tid, draft, good_meta())
    assert res["source_quality"]["total"] == 15
    assert "source_quality_ratio" in {f["item"] for f in res["failures"]}


def test_reintake_correction_latest_wins(tmp_path):
    items = [item(i) for i in range(14)] + [item(14, None)]
    service, tid, draft = setup_task(tmp_path, items)
    service.jit_intake({"items": [item(14, "CURRENT_PRIMARY")]},
                       task_id=tid)
    service.jit_claims(tid, draft, [{
        "claim_id": "C1", "text": "關鍵主張數字 42。", "material": True,
        "support": [{"url": items[0]["url"], "line": 12,
                     "excerpt": "Fact 0: value 0 units."}]}])
    res = service.jit_check(tid, draft, good_meta(
        independent_measurements=0))
    assert "source_quality_undeclared" not in {
        f["item"] for f in res["failures"]}


def test_claims_array_tamper_detected(tmp_path):
    items = [item(i) for i in range(15)]
    service, tid, draft = setup_task(tmp_path, items)
    service.jit_claims(tid, draft, [{
        "claim_id": "C1", "text": "關鍵主張數字 42。", "material": True,
        "support": [{"url": items[0]["url"], "line": 12,
                     "excerpt": "Fact 0: value 0 units."}]}])
    gate_path = service.tasks_dir / tid / "jit-claims.json"
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    gate["claims"][0]["material"] = False
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    with pytest.raises(WebMuseError):
        service.jit_check(tid, draft, good_meta())
