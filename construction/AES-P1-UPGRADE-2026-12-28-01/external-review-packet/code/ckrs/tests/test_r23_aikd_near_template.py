"""R-01 / P0-6 delta: duplicate-degree, near-template and 56/10 regression."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_ROOT = PLUGIN_ROOT / "scripts"
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from ckrs_runtime import aikd  # noqa: E402

CLI = PLUGIN_ROOT / "scripts" / "ckrs.py"
FIXTURE = PLUGIN_ROOT / "tests" / "fixtures" / "aikd_56_capsule_10_content.json"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def test_historical_56_capsule_10_content_regression_is_blocked_by_new_detector():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(data["clusters"]) == 56
    defs = {c["capsule"]["definition"] for c in data["clusters"]}
    mechs = {c["capsule"]["mechanism"] for c in data["clusters"]}
    assert len(defs) == 10 and len(mechs) == 10
    result = aikd.evaluate_corpus(data, command="aikd-preview")
    assert result["status"] == "FAIL_REPLACEMENT"
    assert result["replacement"]["gates"]["capsules_non_template"] is False
    # The old exact-full-fingerprint check did not fire (other fields/prose differ).
    assert not any(v.startswith("CAPSULE_TEMPLATE_DUPLICATE:")
                   for v in result["template_violations"])
    assert any(v.startswith("CAPSULE_TEMPLATE_FIELD_DUPLICATE")
               for v in result["template_violations"])
    assert any(v.startswith("CAPSULE_TEMPLATE_DUPLICATE_DEGREE:definition")
               for v in result["template_violations"])
    assert any(v.startswith("CAPSULE_TEMPLATE_DUPLICATE_DEGREE:mechanism")
               for v in result["template_violations"])
    dd = result["template_duplicate_degree"]
    for field in ("definition", "mechanism"):
        m = dd["by_field"][field]
        assert m["n"] == 56 and m["groups"] == 10
        assert m["duplicate_fraction"] == 0.8214
        assert m["max_group_size"] == 6 and m["max_duplicate_degree"] == 5
        assert m["degree_exceeded"] is True and m["violated"] is True
    # Coverage/structural gates were complete, proving the detector is the block.
    assert result["coverage"]["semantic"]["complete"] is True
    assert result["coverage"]["body"]["numerator"] == 56 * 12
    assert result["template_duplicate_degree"]["thresholds"]["near_template_dice"] == 0.75


def test_near_template_single_token_difference_is_blocked():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    # Two definitions share 3 of 4 tokens -> Dice 6/(4+4)=0.75; other unique.
    data["clusters"][0]["capsule"]["definition"] = "alpha beta gamma delta"
    data["clusters"][1]["capsule"]["definition"] = "alpha beta gamma epsilon"
    for i in range(2, 56):
        data["clusters"][i]["capsule"]["definition"] = (
            f"distinct definition words {i} tok{i} extra{i}")
    for i in range(56):
        data["clusters"][i]["capsule"]["mechanism"] = (
            f"distinct mechanism words {i} mech{i} more{i}")
    result = aikd.evaluate_corpus(data, command="aikd-preview")
    assert result["status"] == "FAIL_REPLACEMENT"
    near = result["template_duplicate_degree"]["near_template_pairs"]
    assert any(p["field"] == "definition" and p["cluster_id"] == "c002"
               and p["similar_to"] == "c001" and p["similarity"] == 0.75 for p in near)
    assert any(v.startswith("CAPSULE_TEMPLATE_NEAR_DUPLICATE:c002:definition")
               for v in result["template_violations"])
    # Degree threshold alone did not trigger here (only 1 near pair among 56).
    assert result["template_duplicate_degree"]["by_field"]["definition"]["degree_exceeded"] is False
    assert result["template_duplicate_degree"]["by_field"]["definition"]["violated"] is True


def test_cjk_tokenisation_and_distinct_variants_not_flagged():
    a = aikd._template_tokens("私人自用標準必須完整")
    b = aikd._template_tokens("私人工具完全不同的句子")
    assert "私" in a and "人" in a
    assert aikd._template_similarity(a, b) < 0.75
    assert aikd._template_tokens("x") == frozenset({"x"})


def test_ordinary_two_cluster_fixture_still_passes_without_template_violation():
    fx = PLUGIN_ROOT.parents[1] / "evidence" / "r23" / "fixture-corpus.json"
    if not fx.is_file():
        return
    data = json.loads(fx.read_text(encoding="utf-8"))
    result = aikd.evaluate_corpus(data, command="aikd-preview")
    assert result["replacement"]["gates"]["capsules_non_template"] is True
    assert result["template_duplicate_degree"]["violations"] == []


def test_cli_aikd_preview_fails_with_exit_1_and_records_degree():
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), "aikd-preview", "--input", str(FIXTURE)],
        capture_output=True, text=True, encoding="utf-8", env=ENV, timeout=60,
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    body = json.loads(proc.stdout)
    assert body["ok"] is False
    assert body["result"]["status"] == "FAIL_REPLACEMENT"
    assert body["result"]["template_duplicate_degree"]["by_field"]["definition"]["n"] == 56
