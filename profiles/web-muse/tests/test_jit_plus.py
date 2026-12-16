"""JIT+ program gate (jit-check): floors, chapters, source URLs, budget."""
from __future__ import annotations

import json

from conftest import make_policy
from web_muse.service import WebMuseService


def make_service(tmp_path):
    policy = make_policy(tmp_path / "policy.json",
                         allowed_roots=["example.test"])
    return WebMuseService(tmp_path / "data", policy_path=policy)


def item(i):
    return {"url": f"https://s{i}.example.test/doc{i}",
            "title": f"Doc{i}", "text": f"Fact {i}: value {i} units.\n",
            "retrieved_at": "2026-12-17T00:10:00+08:00",
            "operator_statement": "Fetched via platform browser.open.",
            "source_tool": "browser.open"}


CHAPTERS = ["架構與機制比較", "效能與成本宣稱分級", "矛盾與爭議",
            "維運與風險", "適用場景矩陣", "參考架構與決策樹",
            "可執行驗證協定與切換門檻", "證據缺口清單"]


def setup_task(tmp_path, n=15, chapters=CHAPTERS, urls=True):
    service = make_service(tmp_path)
    st = service.jit_intake({"items": [item(i) for i in range(n)]},
                            question="Q?", scope_id="jitplus")
    draft = "# 報告\n" + "".join(f"## {c}\n這是本章的實質內容，包含比較、數字與判斷依據，長度足夠。\n" for c in chapters)
    if urls:
        draft += "## 來源清單\n" + "".join(
            f"- https://s{i}.example.test/doc{i}\n" for i in range(n))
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


def test_jit_check_passes_and_ledgers(tmp_path):
    service, tid, draft = setup_task(tmp_path)
    res = service.jit_check(tid, draft, good_meta())
    assert res["ok"] is True and res["failures"] == []
    assert res["counts"]["intake_sources"] == 15
    ledger = (service.tasks_dir / tid / "jit-ledger.jsonl").read_text(
        encoding="utf-8")
    assert "jit_check" in ledger


def test_jit_check_blocks_floors_chapters_budget(tmp_path):
    service, tid, draft = setup_task(tmp_path, chapters=CHAPTERS[:5])
    res = service.jit_check(tid, draft, good_meta(
        searches=5, opens=100, wall_seconds=9999, parallel_lanes=9))
    assert res["ok"] is False
    items = {f["item"] for f in res["failures"]}
    assert {"floor_searches", "budget_opens", "budget_wall_seconds",
            "budget_parallel_lanes"} <= items
    assert any(i.startswith("chapter_") for i in items)


def test_jit_check_source_urls_must_match_intake(tmp_path):
    service, tid, draft = setup_task(tmp_path, urls=False)
    res = service.jit_check(tid, draft, good_meta())
    assert res["ok"] is False
    assert "source_urls_missing" in {f["item"] for f in res["failures"]}


def test_jit_check_waive_disclosed_in_ledger(tmp_path):
    service, tid, draft = setup_task(tmp_path, chapters=CHAPTERS[:7])
    res = service.jit_check(tid, draft, good_meta(),
                            waive=["chapter_evidence_gaps"])
    assert res["ok"] is True
    assert res["waived"] == ["chapter_evidence_gaps"]
    ledger = (service.tasks_dir / tid / "jit-ledger.jsonl").read_text(
        encoding="utf-8")
    assert "chapter_evidence_gaps" in ledger


def test_jit_check_integrity_not_waivable(tmp_path):
    service, tid, draft = setup_task(tmp_path)
    res = service.jit_check(tid, draft, good_meta(intake_sources=99),
                            waive=["intake_count_mismatch"])
    assert res["ok"] is False
    assert "intake_count_mismatch" in {f["item"] for f in res["failures"]}


def test_jit_check_local_leg_required(tmp_path):
    service, tid, draft = setup_task(tmp_path)
    meta = good_meta()
    meta["local_leg"] = {"qmd_vsearch_rounds": 0,
                         "ckrs_local_search_rounds": 0,
                         "local_hits": 0, "no_hit_disclosed": False}
    res = service.jit_check(tid, draft, meta)
    items = {f["item"] for f in res["failures"]}
    assert {"local_qmd", "local_ckrs", "local_disclosure"} <= items
