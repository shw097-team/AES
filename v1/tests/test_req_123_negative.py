"""REQ-AES-123 / AC-AES-211 negative: reject zero-fill, masquerade, gates, missing provenance."""

from __future__ import annotations

import copy
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AES_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import cee_v1  # noqa: E402


def _hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _record(contract: str, record_id: str, **fields) -> dict:
    record = {
        "kind": cee_v1.CONTRACTS[contract]["raw_record_kind"],
        "record_id": record_id,
        "contract": contract,
        "task_id": fields.pop("task_id", "T1"),
        "arm": fields.pop("arm", "N"),
        "origin": cee_v1.V1_ORIGIN,
        "aes_version": "1.0.0",
        "raw_ref": f"cee/raw/{record_id}.json",
    }
    record.update(fields)
    return record


def _valid_study() -> dict:
    dataset_digest = _hex("heldout-task-set")
    budget = {"max_tokens": 2000, "max_wall_seconds": 60}
    judge_id = "blind-judge-neg"
    records = []
    for arm, rounds_value in (("N", 1), ("J", 2)):
        records.append(
            _record(
                "BOUNDED_REPAIR",
                f"study-{arm}",
                arm=arm,
                task_id="T1",
                rounds=rounds_value,
                strategies=1,
                unknown_total=2,
                unknown_reconciled=2,
                model="deepseek-v4.1-flash",
                budget=dict(budget),
                held_out=True,
                dataset_digest=dataset_digest,
                judge_id=judge_id,
                blinded_to_arm=True,
                judged_quality=0.5 if arm == "N" else 1.0,
            )
        )
    return {
        "claim_scope": "DESCRIPTIVE_ONLY",
        "arms": ["N", "J"],
        "matching": {
            "tasks": ["T1"],
            "model": "deepseek-v4.1-flash",
            "budget": budget,
            "held_out": True,
            "dataset_digest": dataset_digest,
            "holdout_digest": _hex("holdout-seal"),
            "holdout_sealed": True,
        },
        "judge_provenance": {
            "judge_id": judge_id,
            "independent_of_maker": True,
            "blind": True,
            "raw_ref": "cee/judge/raw.json",
        },
        "records": records,
    }


def test_req_123_negative():
    assert cee_v1.evaluate_descriptive(_valid_study())["ok"] is True

    # 1. Missing metric filled with 0 -> rejected; null/NOT_MEASURED is correct.
    zero_fill = cee_v1.evaluate_convergence(
        {
            "COST_LATENCY": [
                _record(
                    "COST_LATENCY",
                    "zero-fill-1",
                    missing_fields=["wall_seconds"],
                    wall_seconds=0,
                    tool_calls=1,
                )
            ]
        }
    )
    assert zero_fill["ok"] is False and zero_fill["status"] == "REJECTED"
    assert any("ZERO_FILL_FORBIDDEN:zero-fill-1:wall_seconds" in e for e in zero_fill["errors"])
    rejected_cost = zero_fill["contracts"]["COST_LATENCY"]
    assert rejected_cost["status"] == "REJECTED"
    assert rejected_cost["metrics"]["wall_seconds"]["value"] is None
    assert rejected_cost["metrics"]["wall_seconds"]["status"] == "NOT_MEASURED"
    assert rejected_cost["metrics"]["wall_seconds"]["value"] != 0

    zero_fill_status = cee_v1.evaluate_convergence(
        {
            "COST_LATENCY": [
                _record(
                    "COST_LATENCY",
                    "zero-fill-2",
                    field_status={"tokens": "NOT_MEASURED"},
                    tokens=0,
                )
            ]
        }
    )
    assert zero_fill_status["ok"] is False
    assert any("ZERO_FILL_FORBIDDEN:zero-fill-2:tokens" in e for e in zero_fill_status["errors"])

    zero_fill_flag = cee_v1.evaluate_convergence(
        {"COST_LATENCY": [_record("COST_LATENCY", "zero-fill-3", zero_filled=True)]}
    )
    assert zero_fill_flag["ok"] is False
    assert any("ZERO_FILL_FORBIDDEN:zero-fill-3" in e for e in zero_fill_flag["errors"])

    imputed = cee_v1.evaluate_convergence(
        {"COST_LATENCY": [_record("COST_LATENCY", "zero-fill-4", imputation="ZERO")]}
    )
    assert imputed["ok"] is False
    assert any("ZERO_FILL_FORBIDDEN:zero-fill-4" in e for e in imputed["errors"])

    # 2. Paper / historical r12 numbers masquerading as v1 measurements -> rejected.
    paper = cee_v1.evaluate_convergence(
        {
            "COST_LATENCY": [
                _record(
                    "COST_LATENCY",
                    "paper-1",
                    origin="PAPER_ARXIV_2612_05657",
                    wall_seconds=1.0,
                    tool_calls=2,
                )
            ]
        }
    )
    assert paper["ok"] is False and paper["status"] == "REJECTED"
    assert any("NON_V1_ORIGIN_REJECTED:paper-1" in e for e in paper["errors"])
    assert any("PAPER_OR_R12_MASQUERADE_REJECTED:paper-1" in e for e in paper["errors"])

    r12 = cee_v1.evaluate_convergence(
        {
            "BOUNDED_REPAIR": [
                _record(
                    "BOUNDED_REPAIR",
                    "r12-1",
                    origin="HISTORICAL_R12",
                    aes_version="0.11.0",
                    rounds=1,
                )
            ]
        }
    )
    assert r12["ok"] is False
    assert any("PAPER_OR_R12_MASQUERADE_REJECTED:r12-1" in e for e in r12["errors"])
    assert any("NON_V1_VERSION_REJECTED:r12-1" in e for e in r12["errors"])

    paper_source = cee_v1.evaluate_convergence(
        {
            "COST_LATENCY": [
                _record(
                    "COST_LATENCY",
                    "paper-2",
                    source_kind="ARXIV_PAPER",
                    tool_calls=1,
                )
            ]
        }
    )
    assert paper_source["ok"] is False
    assert any("PAPER_OR_R12_MASQUERADE_REJECTED:paper-2" in e for e in paper_source["errors"])

    paper_ref = cee_v1.evaluate_convergence(
        {
            "COST_LATENCY": [
                _record(
                    "COST_LATENCY",
                    "paper-3",
                    paper_ref="arXiv:2612.05657",
                    tool_calls=1,
                )
            ]
        }
    )
    assert paper_ref["ok"] is False
    assert any("PAPER_OR_R12_MASQUERADE_REJECTED:paper-3" in e for e in paper_ref["errors"])

    study = _valid_study()
    study["records"][0]["origin"] = "PAPER_ARXIV_2611_32973"
    study["records"][0]["aes_version"] = "0.11.0"
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "REJECTED"
    assert any("PAPER_OR_R12_MASQUERADE_REJECTED" in e for e in r["errors"])
    assert "NON_V1_ORIGIN_REJECTED" in " ".join(r["errors"])

    # 3. Relative-superiority release gate attempt -> rejected.
    study = _valid_study()
    study["release_gate"] = {"type": "relative_superiority", "min_delta": 0.05}
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "REJECTED"
    assert any("RELATIVE_SUPERIORITY_GATE_FORBIDDEN" in e for e in r["errors"])
    assert r["release_gate"] is None

    study = _valid_study()
    study["matching"]["superiority_gate"] = True
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "REJECTED"
    assert any("RELATIVE_SUPERIORITY_GATE_FORBIDDEN" in e for e in r["errors"])

    study = _valid_study()
    study["claim_scope"] = "RELATIVE_SUPERIORITY"
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "REJECTED"
    assert any("DESCRIPTIVE_ONLY_REQUIRED" in e for e in r["errors"])

    study = _valid_study()
    study["records"][0]["claim_scope"] = "ADVANTAGE_CLAIM"
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "REJECTED"
    assert any("DESCRIPTIVE_ONLY_REQUIRED" in e for e in r["errors"])

    # 4. Missing / non-blind / non-independent judge provenance -> LIMITED, no comparison.
    study = _valid_study()
    study.pop("judge_provenance")
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert r["comparison"] is None and r["descriptive_comparison"] is None
    assert any("BLIND_JUDGE_PROVENANCE_MISSING" in e for e in r["errors"])

    study = _valid_study()
    study["judge_provenance"]["independent_of_maker"] = False
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert "JUDGE_NOT_INDEPENDENT" in r["errors"]
    assert r["comparison"] is None

    study = _valid_study()
    study["judge_provenance"]["blind"] = False
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert "JUDGE_NOT_BLIND" in r["errors"]
    assert r["comparison"] is None

    study = _valid_study()
    study["judge_provenance"]["raw_ref"] = ""
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("BLIND_JUDGE_PROVENANCE_MISSING:raw_ref" in e for e in r["errors"])

    study = _valid_study()
    study["records"][1]["judge_id"] = "other-judge"
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("JUDGE_RECORD_MISMATCH" in e for e in r["errors"])

    study = _valid_study()
    study["records"][1]["blinded_to_arm"] = False
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("JUDGE_RECORD_NOT_BLIND" in e for e in r["errors"])

    # 5. Matching failures: model, budget, held-out, task set, empty records.
    study = _valid_study()
    study["records"][0]["model"] = "other-model"
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("MODEL_MISMATCH" in e for e in r["errors"])

    study = _valid_study()
    study["records"][0]["budget"] = {"max_tokens": 9999}
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("BUDGET_MISMATCH" in e for e in r["errors"])

    study = _valid_study()
    study["records"][0]["held_out"] = False
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("HELD_OUT_MISMATCH" in e for e in r["errors"])

    study = _valid_study()
    study["matching"]["held_out"] = False
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert "HELD_OUT_PROVENANCE_MISSING" in r["errors"]

    study = _valid_study()
    study["matching"]["tasks"] = ["T1", "T2"]
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert any("TASK_SET_MISMATCH" in e for e in r["errors"])

    study = _valid_study()
    study["records"] = [study["records"][0]]
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "LIMITED"
    assert "ARMS_REQUIRED" in r["errors"]

    study = _valid_study()
    study["records"] = []
    r = cee_v1.evaluate_descriptive(study)
    assert r["ok"] is False and r["status"] == "NOT_MEASURED"
    assert "RECORDS_REQUIRED" in r["errors"]
