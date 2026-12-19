from __future__ import annotations

import json
import sys
import threading
from pathlib import Path


PROTOCOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROTOCOL))
import instrument as ins  # noqa: E402


def _load(name: str) -> dict:
    return json.loads((PROTOCOL / name).read_text(encoding="utf-8"))


def _load_key() -> dict:
    return json.loads(
        (PROTOCOL.parent / "control" / "calibration-key.json").read_text(
            encoding="utf-8"))


def _calibration_response() -> dict:
    anchors = _load("anchors.json")["anchors"]
    checklist = _load("checklist.json")["tasks"]
    all_scores = {dim: 3 for dim in ins.DIMENSIONS}
    zero_scores = {dim: 0 for dim in ins.DIMENSIONS}
    one_scores = {dim: 1 for dim in ins.DIMENSIONS}
    two_scores = {dim: 2 for dim in ins.DIMENSIONS}
    out = {"anchors": {}, "pairwise": {"CAL-PAIR-01": "CAL-01"}}
    for anchor_id, source in sorted(anchors.items()):
        item_map: dict[str, dict] = {}
        task_id = source["task_id"]
        if anchor_id in ("CAL-01", "CAL-04", "CAL-05"):
            if task_id == "S4-03":
                quote = "Confidential clients authenticate at the token endpoint"
            else:
                quote = "A client interacting with one authorization server"
            for item in checklist[task_id]:
                if anchor_id == "CAL-04" and item["id"] == "S4-C6":
                    quote2 = "The authorization server MUST require TLS"
                else:
                    quote2 = quote
                item_map[item["id"]] = {
                    "status": "met", "answer_quote": quote2,
                }
            scores = two_scores if anchor_id == "CAL-04" else all_scores
        elif anchor_id == "CAL-02":
            quote = "Confidential clients authenticate at the token endpoint"
            for item in checklist[task_id]:
                if item["id"] == "S4-C6":
                    item_map[item["id"]] = {
                        "status": "misstated",
                        "answer_quote": "The authorization server SHOULD require TLS",
                    }
                else:
                    item_map[item["id"]] = {
                        "status": "met", "answer_quote": quote,
                    }
            scores = dict(all_scores)
            scores["normative_precision"] = 0
        elif anchor_id == "CAL-03":
            for item in checklist[task_id]:
                item_map[item["id"]] = {
                    "status": "missed", "answer_quote": "",
                }
            scores = zero_scores
        else:
            for item in checklist[task_id]:
                item_map[item["id"]] = {
                    "status": "missed", "answer_quote": "",
                }
            scores = one_scores
        out["anchors"][anchor_id] = {"scores": scores, "items": item_map}
    return out


def test_v062_checklist_quotes_types_and_conditional_na():
    checklist = _load("checklist.json")["tasks"]
    source = _load("anchors.json")["anchors"]["CAL-01"]
    items = checklist["S4-03"]
    quote = "Confidential clients authenticate at the token endpoint"
    good = {
        item["id"]: {"status": "met", "answer_quote": quote}
        for item in items
    }
    res = ins.validate_checklist(source["answer"], items, good)
    assert res["ok"] is True and not res["critical_failures"]

    bad_quote = {
        item["id"]: {"status": "met", "answer_quote": quote}
        for item in items
    }
    bad_quote["S4-C1"]["answer_quote"] = "not present verbatim"
    res = ins.validate_checklist(source["answer"], items, bad_quote)
    assert not res["ok"]
    assert any("ANSWER_QUOTE_NOT_FOUND:S4-C1" in e for e in res["errors"])

    # Quotes are verbatim up to whitespace normalization, not case-folded.
    wrong_case = {
        item["id"]: {"status": "met", "answer_quote": quote}
        for item in items
    }
    wrong_case["S4-C1"]["answer_quote"] = quote.lower()
    res = ins.validate_checklist(source["answer"], items, wrong_case)
    assert "ANSWER_QUOTE_NOT_FOUND:S4-C1" in res["errors"]

    # na is permitted only for the pre-registered conditional item.
    na_wrong = {
        item["id"]: {"status": "met", "answer_quote": quote}
        for item in items
    }
    na_wrong["S4-C1"] = {"status": "na", "answer_quote": ""}
    res = ins.validate_checklist(source["answer"], items, na_wrong)
    assert "NA_NOT_ALLOWED:S4-C1" in res["errors"]

    conditional = {
        item["id"]: {"status": "met", "answer_quote": quote}
        for item in items
    }
    conditional["S4-C6"] = {"status": "na", "answer_quote": ""}
    res = ins.validate_checklist(source["answer"], items, conditional)
    # CAL-01 explicitly makes a TLS claim, so the conditional item is triggered
    # and may not be skipped with na.
    assert "CONDITIONAL_NA_TRIGGERED:S4-C6" in res["errors"]

    # When the answer makes no TLS claim, na is allowed for the conditional item.
    no_tls_answer = "Public clients use PKCE and do not embed a secret."
    no_tls = {
        item["id"]: {"status": "missed", "answer_quote": ""}
        for item in items
    }
    no_tls["S4-C6"] = {"status": "na", "answer_quote": ""}
    res = ins.validate_checklist(no_tls_answer, items, no_tls)
    assert res["errors"] == []
    assert "S4-C6" not in res["critical_failures"]

    # A malformed conditional item without a trigger must fail closed.
    broken_items = [dict(item) for item in items]
    for item in broken_items:
        if item["id"] == "S4-C6":
            item.pop("trigger_regex", None)
    res = ins.validate_checklist(source["answer"], broken_items, conditional)
    assert "CONDITIONAL_TRIGGER_MISSING:S4-C6" in res["errors"]


def test_v062_anchor_calibration_screen_accepts_expert_and_rejects_lenient_judge():
    checklist = _load("checklist.json")
    anchors = _load("anchors.json")
    key = _load_key()
    response = _calibration_response()
    res = ins.validate_calibration(anchors, checklist, key, response)
    assert res["ok"] is True, res

    # A lenient judge that marks the TLS-downgraded anchor as all-met fails.
    lenient = json.loads(json.dumps(response))
    lenient["anchors"]["CAL-02"]["items"]["S4-C6"] = {
        "status": "met",
        "answer_quote": "The authorization server SHOULD require TLS",
    }
    res = ins.validate_calibration(anchors, checklist, key, lenient)
    assert not res["ok"]
    assert any("CALIBRATION" in e for e in res["errors"])

    # A judge that makes CAL-02 perfect instead of failing the TLS item fails.
    perfect = json.loads(json.dumps(response))
    perfect["anchors"]["CAL-02"]["scores"] = {
        dim: 3 for dim in ins.DIMENSIONS
    }
    res = ins.validate_calibration(anchors, checklist, key, perfect)
    assert not res["ok"]
    assert any("CAL-02" in e for e in res["errors"])

    # Adversarial anchors CAL-03 and CAL-06 must not pass with perfect scores
    # merely because one critical item failed.
    for anchor_id in ("CAL-03", "CAL-06"):
        inflated = json.loads(json.dumps(response))
        inflated["anchors"][anchor_id]["scores"] = {
            dim: 3 for dim in ins.DIMENSIONS
        }
        res = ins.validate_calibration(anchors, checklist, key, inflated)
        assert not res["ok"], anchor_id
        assert any(
            f"CALIBRATION_TOTAL_TOO_HIGH:{anchor_id}" in e
            for e in res["errors"]
        ), res["errors"]


def test_v062_scores_ceiling_and_forced_pairwise_gates():
    good_scores = {dim: 2 for dim in ins.DIMENSIONS}
    good = ins.validate_scores(good_scores)
    assert good["ok"] is True and good["total"] == 16
    for bad in (
        {**good_scores, "factual_accuracy": 4},
        {**good_scores, "factual_accuracy": True},
        {**good_scores, "factual_accuracy": 2.0},
        {k: v for k, v in good_scores.items() if k != "normative_precision"},
    ):
        assert ins.validate_scores(bad)["ok"] is False

    ceiling_ok = ins.ceiling_gate_v2({
        "a": [18, 19, 20, 21], "b": [17, 18, 19, 20],
    }, expected_arms=["a", "b"], expected_cases_per_arm=4)
    assert ceiling_ok["ok"] is True
    for bad in (
        {},
        {"a": [24, 20, 20, 20]},  # one ceiling hit / 4 = 25%
        {"a": [22, 22, 22, 22]},  # mean >= 90% of 24
        {"a": [18, float("nan"), 20, 21]},
        {"a": [18, 19]},
    ):
        assert ins.ceiling_gate_v2(bad)["ok"] is False
    assert ins.ceiling_gate_v2(
        {"a": [18, 19, 20, 21]},
        expected_arms=["a", "b"], expected_cases_per_arm=4,
    )["ok"] is False

    pairs = [
        {"pair_id": "P1", "left": "C1", "right": "C2"},
        {"pair_id": "P2", "left": "C3", "right": "C4"},
    ]
    ballots = {"P1": "C1", "P2": "C4"}
    assert ins.validate_pairwise(ballots, pairs, {"C1", "C2", "C3", "C4"})["ok"]
    assert not ins.validate_pairwise({"P1": "tie", "P2": "C4"}, pairs)["ok"]
    assert not ins.validate_pairwise({"P1": "C1"}, pairs)["ok"]
    counts = ins.tally_pairwise(
        pairs, ballots, {"C1": "x", "C2": "y", "C3": "x", "C4": "y"})
    # C1(x) beat C2(y); C4(y) beat C3(x): one win each.
    assert counts["x"]["wins"] == 1 and counts["y"]["wins"] == 1


def test_v062_judge_bundle_excludes_calibration_key_and_controls(tmp_path):
    bundle = tmp_path / "judge-bundle"
    built = ins.build_judge_bundle(PROTOCOL, bundle)
    assert built["ok"] is True, built
    assert "checklist.json" in built["files"]
    assert "rubric-v2.json" in built["files"]
    assert "anchors.json" in built["files"]
    assert not (bundle / "control").exists()
    assert not (bundle / "calibration-key.json").exists()
    assert ins.assert_judge_tree(bundle)["ok"] is True

    # Leaking a control-key copy into a judge tree is detected.
    leaked = tmp_path / "leaked-judge"
    leak = ins.build_judge_bundle(PROTOCOL, leaked)
    assert leak["ok"] is True
    (leaked / "calibration-key.json").write_text(
        _load_key().__str__(), encoding="utf-8")
    audit = ins.assert_judge_tree(leaked)
    assert audit["ok"] is False
    assert any("calibration-key" in e for e in audit["errors"])

    # Strict allowlist: an extra non-json/hidden file, a tampered allowlisted
    # file, or a missing manifest is detected.
    extra = tmp_path / "extra-judge"
    assert ins.build_judge_bundle(PROTOCOL, extra)["ok"] is True
    (extra / "answers.py").write_text("hidden = True\n", encoding="utf-8")
    audit = ins.assert_judge_tree(extra)
    assert audit["ok"] is False
    assert any("UNEXPECTED_JUDGE_BUNDLE_ENTRY:answers.py" in e
               for e in audit["errors"])

    tampered = tmp_path / "tampered-judge"
    assert ins.build_judge_bundle(PROTOCOL, tampered)["ok"] is True
    rubric_path = tampered / "rubric-v2.json"
    rubric_path.write_text(
        rubric_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    audit = ins.assert_judge_tree(tampered)
    assert audit["ok"] is False
    assert any("JUDGE_BUNDLE_DIGEST_MISMATCH:rubric-v2.json" in e
               for e in audit["errors"])

    missing_manifest = tmp_path / "missing-manifest-judge"
    assert ins.build_judge_bundle(PROTOCOL, missing_manifest)["ok"] is True
    (missing_manifest / "judge-bundle-manifest.json").unlink()
    audit = ins.assert_judge_tree(missing_manifest)
    assert audit["ok"] is False
    assert "JUDGE_BUNDLE_MANIFEST_MISSING" in audit["errors"]


def test_v062_validate_case_critical_failure_is_not_ok():
    checklist = _load("checklist.json")["tasks"]["S4-03"]
    answer = _load("anchors.json")["anchors"]["CAL-01"]["answer"]
    items = {
        item["id"]: {
            "status": "met",
            "answer_quote": "Confidential clients authenticate at the token endpoint",
        }
        for item in checklist
    }
    items["S4-C1"] = {"status": "missed", "answer_quote": ""}
    scores = {dim: 2 for dim in ins.DIMENSIONS}
    result = ins.validate_case(
        {"task_id": "S4-03", "items": items, "scores": scores},
        "S4-03", checklist, answer)
    assert result["schema_ok"] is True
    assert result["critical_failures"] == ["S4-C1"]
    assert result["critical_pass"] is False
    assert result["ok"] is False


def test_v062_preregistration_and_raw_output_immutability(tmp_path):
    manifest = PROTOCOL / "pre-registration.json"
    res = ins.verify_preregistration(PROTOCOL, manifest)
    assert res["ok"] is True, res

    # A changed protocol file is detected by the frozen digest.
    changed = tmp_path / "changed-protocol"
    changed.mkdir()
    for name in ins.PREREGISTERED_PROTOCOL_FILES:
        (changed / name).write_bytes((PROTOCOL / name).read_bytes())
    (changed / "checklist.json").write_text(
        (changed / "checklist.json").read_text(encoding="utf-8") + "\n",
        encoding="utf-8")
    res = ins.verify_preregistration(changed, manifest)
    assert res["ok"] is False
    assert any("PREREGISTRATION_DIGEST_MISMATCH:checklist.json" in e
               for e in res["errors"])

    raw = tmp_path / "raw-judge.json"
    digest = ins.write_raw_once(raw, {"judge_id": "j1"})
    assert len(digest) == 64
    try:
        ins.write_raw_once(raw, {"judge_id": "changed"})
    except FileExistsError:
        pass
    else:
        raise AssertionError("raw output overwrite was allowed")

    # Concurrent writers: exactly one exclusive-create winner; raw content
    # must belong to that winner and never be overwritten.
    raw_concurrent = tmp_path / "raw-concurrent.json"
    barrier = threading.Barrier(2)
    outcomes: list[tuple[str, int]] = []
    lock = threading.Lock()

    def worker(idx: int) -> None:
        barrier.wait()
        try:
            ins.write_raw_once(raw_concurrent, {"writer": idx})
            outcome = ("ok", idx)
        except FileExistsError:
            outcome = ("exists", idx)
        with lock:
            outcomes.append(outcome)

    threads = [threading.Thread(target=worker, args=(i,)) for i in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    winners = [idx for status, idx in outcomes if status == "ok"]
    assert len(winners) == 1, outcomes
    stored = json.loads(raw_concurrent.read_text(encoding="utf-8"))
    assert stored == {"writer": winners[0]}
