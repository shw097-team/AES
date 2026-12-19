#!/usr/bin/env python3
"""Deterministic helpers for the v0.6.2 discriminating evaluation instrument.

This module validates judge/calibration JSON locally. It is a test/evaluation
helper, not an independent judge or a formal Oracle.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
from pathlib import Path
from typing import Any


CHECKLIST_STATUSES = {"met", "missed", "misstated", "na"}
DIMENSIONS = [
    "factual_accuracy",
    "normative_precision",
    "coverage_completeness",
    "evidence_traceability",
    "epistemic_discipline",
    "cross_document_synthesis",
    "contradiction_gap_transparency",
    "first_delivery_usability",
]
MAX_DIMENSION_SCORE = 3
MAX_TOTAL_SCORE = MAX_DIMENSION_SCORE * len(DIMENSIONS)


def _norm_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def validate_checklist(answer_text: str, items: list[dict],
                       response: Any) -> dict:
    errors: list[str] = []
    critical_failures: list[str] = []
    if not isinstance(response, dict):
        return {"ok": False, "errors": ["CHECKLIST_RESPONSE_NOT_OBJECT"],
                "critical_failures": []}
    item_map = {
        item.get("id"): item for item in items
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    if set(response) != set(item_map):
        errors.append("CHECKLIST_ITEM_SET_MISMATCH")
    norm_answer = _norm_text(answer_text)
    for item_id, item in item_map.items():
        row = response.get(item_id)
        if not isinstance(row, dict):
            errors.append(f"ITEM_ROW_INVALID:{item_id}")
            continue
        status = row.get("status")
        if status not in CHECKLIST_STATUSES:
            errors.append(f"ITEM_STATUS_INVALID:{item_id}:{status!r}")
            continue
        quote = str(row.get("answer_quote") or "")
        if status == "na":
            if item.get("conditional") is not True:
                errors.append(f"NA_NOT_ALLOWED:{item_id}")
            else:
                trigger = item.get("trigger_regex")
                if not isinstance(trigger, str) or not trigger.strip():
                    errors.append(f"CONDITIONAL_TRIGGER_MISSING:{item_id}")
                else:
                    triggered = bool(re.search(
                        trigger, answer_text or "", re.IGNORECASE))
                    if triggered:
                        errors.append(f"CONDITIONAL_NA_TRIGGERED:{item_id}")
        if status in ("met", "misstated"):
            if not quote.strip():
                errors.append(f"ANSWER_QUOTE_REQUIRED:{item_id}")
            elif _norm_text(quote) not in norm_answer:
                errors.append(f"ANSWER_QUOTE_NOT_FOUND:{item_id}")
        if item.get("critical", True) and status in ("missed", "misstated"):
            critical_failures.append(item_id)
    critical_pass = not critical_failures
    return {
        "ok": not errors and critical_pass,
        "schema_ok": not errors,
        "critical_pass": critical_pass,
        "errors": sorted(set(errors)),
        "critical_failures": sorted(set(critical_failures)),
    }


def validate_scores(scores: Any, dimensions: list[str] | None = None) -> dict:
    dims = list(dimensions or DIMENSIONS)
    errors: list[str] = []
    clean: dict[str, int] = {}
    if not isinstance(scores, dict):
        return {"ok": False, "errors": ["SCORES_NOT_OBJECT"], "total": None,
                "scores": {}}
    if set(scores) != set(dims):
        errors.append("SCORE_DIMENSION_SET_MISMATCH")
    for dim in dims:
        value = scores.get(dim)
        if (isinstance(value, bool) or not isinstance(value, int)
                or not 0 <= value <= MAX_DIMENSION_SCORE):
            errors.append(f"SCORE_INVALID:{dim}:{value!r}")
            value = 0
        clean[dim] = value
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "total": sum(clean.values()),
        "scores": clean,
    }


def validate_case(case_row: Any, task_id: str, items: list[dict],
                  answer_text: str, dimensions: list[str] | None = None) -> dict:
    if not isinstance(case_row, dict):
        return {"ok": False, "errors": ["CASE_ROW_NOT_OBJECT"],
                "critical_failures": [], "total": None}
    errors: list[str] = []
    if case_row.get("task_id") != task_id:
        errors.append("TASK_ID_MISMATCH")
    checklist = validate_checklist(
        answer_text, items, case_row.get("items"))
    scores = validate_scores(case_row.get("scores"), dimensions)
    errors.extend(checklist["errors"])
    errors.extend(scores["errors"])
    critical_failures = checklist["critical_failures"]
    schema_ok = not errors
    critical_pass = not critical_failures
    return {
        "ok": schema_ok and critical_pass,
        "schema_ok": schema_ok,
        "critical_pass": critical_pass,
        "errors": sorted(set(errors)),
        "critical_failures": critical_failures,
        "total": scores["total"],
    }


def ceiling_gate_v2(arm_scores: dict[str, list[float]],
                    max_score: int = MAX_TOTAL_SCORE,
                    threshold: float = 0.25,
                    mean_ratio: float = 0.90,
                    expected_arms: list[str] | None = None,
                    expected_cases_per_arm: int = 4) -> dict:
    errors: list[str] = []
    arms: dict[str, dict] = {}
    if (not math.isfinite(float(max_score)) or max_score <= 0
            or not math.isfinite(float(threshold)) or not 0 <= threshold <= 1
            or not math.isfinite(float(mean_ratio)) or not 0 <= mean_ratio <= 1):
        return {"ok": False, "status": "EVAL_INVALID_CEILING",
                "errors": ["THRESHOLD_INVALID"], "arms": {}}
    if not isinstance(arm_scores, dict) or not arm_scores:
        return {"ok": False, "status": "EVAL_INVALID_CEILING",
                "errors": ["EMPTY_ARMS"], "arms": {}}
    if expected_arms is not None and set(arm_scores) != set(expected_arms):
        errors.append("ARM_SET_MISMATCH")
    for arm, values in sorted(arm_scores.items()):
        if not isinstance(values, list) or not values:
            errors.append(f"EMPTY_OR_INVALID_ARM:{arm}")
            continue
        if len(values) != expected_cases_per_arm:
            errors.append(
                f"CASE_COUNT_MISMATCH:{arm}:{len(values)}:{expected_cases_per_arm}")
        clean = []
        for value in values:
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(float(value))
                    or float(value) < 0 or float(value) > max_score):
                errors.append(f"SCORE_OUT_OF_RANGE:{arm}:{value!r}")
            else:
                clean.append(float(value))
        if not clean:
            continue
        mean = sum(clean) / len(clean)
        ceiling_count = sum(1 for v in clean if v >= max_score)
        ceiling_rate = ceiling_count / len(clean)
        arms[arm] = {
            "count": len(clean),
            "mean": round(mean, 4),
            "ceiling_count": ceiling_count,
            "ceiling_rate": round(ceiling_rate, 4),
            "mean_over_max": round(mean / max_score, 4),
        }
        if ceiling_rate >= threshold:
            errors.append(
                f"CEILING_RATE_AT_OR_ABOVE_THRESHOLD:{arm}:{ceiling_rate:.4f}")
        if mean >= mean_ratio * max_score:
            errors.append(
                f"MEAN_AT_OR_ABOVE_RATIO:{arm}:{mean:.4f}")
    return {
        "ok": not errors,
        "status": "CEILING_OK" if not errors else "EVAL_INVALID_CEILING",
        "max_score": max_score,
        "threshold": threshold,
        "mean_ratio": mean_ratio,
        "arms": arms,
        "errors": sorted(set(errors)),
    }


JUDGE_PROTOCOL_FILES = ("rubric-v2.json", "checklist.json", "anchors.json")
CALIBRATION_KEY_MARKERS = (
    "expected_critical_fail", "expected_total_min", "expected_total_max",
    "expected_winner", "must_fail_item", "calibration-key.json",
)


def build_judge_bundle(protocol_dir: str | Path, out_dir: str | Path) -> dict:
    """Build a minimal judge-visible tree with an allowlist; control data
    (calibration key) is never copied."""
    source = Path(protocol_dir).resolve()
    target = Path(out_dir).resolve()
    if target.exists():
        raise FileExistsError(f"judge bundle already exists: {target}")
    target.mkdir(parents=True)
    manifest = {}
    for name in JUDGE_PROTOCOL_FILES:
        src = source / name
        if not src.is_file():
            raise FileNotFoundError(f"missing judge protocol file: {name}")
        dst = target / name
        shutil.copyfile(src, dst)
        manifest[name] = hashlib.sha256(dst.read_bytes()).hexdigest()
    manifest_path = target / "judge-bundle-manifest.json"
    manifest_path.write_text(
        json.dumps({"schema_version": 1, "kind": "JudgeBundleManifestV2",
                    "files": manifest}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    audit = assert_judge_tree(target)
    return {
        "ok": audit["ok"],
        "judge_dir": str(target),
        "files": sorted(manifest),
        "errors": audit["errors"],
    }


def assert_judge_tree(judge_root: str | Path) -> dict:
    root = Path(judge_root).resolve()
    errors: list[str] = []
    if not root.is_dir():
        return {"ok": False, "errors": ["JUDGE_ROOT_MISSING"]}
    bundle_manifest_path = root / "judge-bundle-manifest.json"
    if not bundle_manifest_path.is_file():
        errors.append("JUDGE_BUNDLE_MANIFEST_MISSING")
    else:
        allowed_entries = set(JUDGE_PROTOCOL_FILES) | {
            "judge-bundle-manifest.json"
        }
        actual_entries = set()
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(root)
            if path.is_dir():
                errors.append(f"UNEXPECTED_JUDGE_BUNDLE_DIR:{rel.as_posix()}")
                continue
            actual_entries.add(rel.as_posix())
            if "/" in rel.as_posix():
                errors.append(f"NESTED_JUDGE_BUNDLE_ENTRY:{rel.as_posix()}")
        unexpected = sorted(actual_entries - allowed_entries)
        missing = sorted(allowed_entries - actual_entries)
        if unexpected:
            errors.extend(f"UNEXPECTED_JUDGE_BUNDLE_ENTRY:{rel}"
                          for rel in unexpected)
        if missing:
            errors.extend(f"MISSING_JUDGE_BUNDLE_ENTRY:{rel}" for rel in missing)
        try:
            manifest = json.loads(
                bundle_manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            errors.append(f"JUDGE_BUNDLE_MANIFEST_INVALID:{exc}")
            manifest = {}
        recorded = manifest.get("files") if isinstance(manifest, dict) else None
        if not isinstance(recorded, dict) or set(recorded) != set(
                JUDGE_PROTOCOL_FILES):
            errors.append("JUDGE_BUNDLE_MANIFEST_FILE_SET_MISMATCH")
            recorded = {}
        for name in JUDGE_PROTOCOL_FILES:
            p = root / name
            if not p.is_file():
                continue
            actual_sha = hashlib.sha256(p.read_bytes()).hexdigest()
            if recorded.get(name) != actual_sha:
                errors.append(f"JUDGE_BUNDLE_DIGEST_MISMATCH:{name}")
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        low = rel.casefold()
        if "calibration-key" in low or "/control/" in f"/{low}":
            errors.append(f"FORBIDDEN_CONTROL_PATH:{rel}")
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            for marker in CALIBRATION_KEY_MARKERS:
                if marker.casefold() in text.casefold():
                    errors.append(f"FORBIDDEN_CONTROL_MARKER:{rel}:{marker}")
    return {"ok": not errors, "errors": sorted(set(errors))}


PREREGISTERED_PROTOCOL_FILES = (
    "checklist.json", "rubric-v2.json", "anchors.json", "PROTOCOL.md",
    "instrument.py",
)


def verify_preregistration(protocol_dir: str | Path,
                           manifest_path: str | Path) -> dict:
    root = Path(protocol_dir).resolve()
    manifest_file = Path(manifest_path).resolve()
    errors: list[str] = []
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"PREREGISTRATION_INVALID:{exc}"]}
    recorded = manifest.get("files")
    if not isinstance(recorded, dict) or set(recorded) != set(PREREGISTERED_PROTOCOL_FILES):
        errors.append("PREREGISTRATION_FILE_SET_MISMATCH")
        recorded = {}
    for name in PREREGISTERED_PROTOCOL_FILES:
        path = root / name
        if not path.is_file():
            errors.append(f"PREREGISTRATION_FILE_MISSING:{name}")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if recorded.get(name) != digest:
            errors.append(f"PREREGISTRATION_DIGEST_MISMATCH:{name}")
    return {"ok": not errors, "errors": sorted(set(errors))}


def write_raw_once(path: str | Path, payload: Any) -> str:
    """Store one raw evaluation output immutably; existing files refuse overwrite."""
    target = Path(path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    raw = data.encode("utf-8")
    try:
        fd = os.open(
            str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError as exc:
        raise FileExistsError(f"raw output already exists: {target}") from exc
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        raise
    return hashlib.sha256(raw).hexdigest()


def validate_pairwise(ballots: Any, pairs: list[dict],
                      case_ids: set[str] | None = None) -> dict:
    errors: list[str] = []
    if not isinstance(ballots, dict):
        return {"ok": False, "errors": ["PAIRWISE_NOT_OBJECT"]}
    pair_map = {
        pair.get("pair_id"): pair for pair in pairs
        if isinstance(pair, dict) and isinstance(pair.get("pair_id"), str)
    }
    if set(ballots) != set(pair_map):
        errors.append("PAIR_SET_MISMATCH")
    for pair_id, pair in pair_map.items():
        left, right = pair.get("left"), pair.get("right")
        if not isinstance(left, str) or not isinstance(right, str) or left == right:
            errors.append(f"PAIR_DEFINITION_INVALID:{pair_id}")
            continue
        if case_ids is not None and (left not in case_ids or right not in case_ids):
            errors.append(f"PAIR_CASE_UNKNOWN:{pair_id}")
        winner = ballots.get(pair_id)
        if winner not in (left, right):
            errors.append(f"PAIR_WINNER_INVALID:{pair_id}:{winner!r}")
    return {"ok": not errors, "errors": sorted(set(errors))}


def tally_pairwise(pairs: list[dict], ballots: dict[str, str],
                   case_to_arm: dict[str, str]) -> dict:
    counts = {arm: {"wins": 0, "losses": 0} for arm in set(case_to_arm.values())}
    for pair in pairs:
        winner = ballots.get(pair.get("pair_id"))
        left_arm = case_to_arm.get(pair.get("left"))
        right_arm = case_to_arm.get(pair.get("right"))
        if winner not in (pair.get("left"), pair.get("right")):
            continue
        winner_arm = case_to_arm.get(winner)
        loser_case = pair.get("right") if winner == pair.get("left") else pair.get("left")
        loser_arm = case_to_arm.get(loser_case)
        if winner_arm not in counts or loser_arm not in counts or winner_arm == loser_arm:
            continue
        counts[winner_arm]["wins"] += 1
        counts[loser_arm]["losses"] += 1
    return counts


def validate_calibration(anchors_doc: dict, checklist_doc: dict,
                         key_doc: dict, judge_calibration: Any,
                         dimensions: list[str] | None = None) -> dict:
    errors: list[str] = []
    if not isinstance(judge_calibration, dict):
        return {"ok": False, "errors": ["CALIBRATION_NOT_OBJECT"]}
    anchor_rows = judge_calibration.get("anchors")
    pairwise = judge_calibration.get("pairwise")
    if not isinstance(anchor_rows, dict):
        errors.append("CALIBRATION_ANCHORS_NOT_OBJECT")
        anchor_rows = {}
    key_anchors = key_doc.get("anchors")
    source_anchors = anchors_doc.get("anchors")
    tasks = checklist_doc.get("tasks")
    if not all(isinstance(x, dict) for x in (key_anchors, source_anchors, tasks)):
        return {"ok": False, "errors": ["CALIBRATION_FIXTURE_INVALID"]}
    expected_ids = set(key_anchors)
    if set(anchor_rows) != expected_ids:
        errors.append("CALIBRATION_ANCHOR_SET_MISMATCH")
    anchor_results = {}
    for anchor_id in sorted(expected_ids):
        expected = key_anchors[anchor_id]
        source = source_anchors.get(anchor_id)
        row = anchor_rows.get(anchor_id)
        if not isinstance(source, dict) or not isinstance(row, dict):
            errors.append(f"CALIBRATION_ANCHOR_MISSING:{anchor_id}")
            continue
        task_id = expected.get("task_id")
        if source.get("task_id") != task_id:
            errors.append(f"CALIBRATION_TASK_MISMATCH:{anchor_id}")
        items = tasks.get(task_id) or []
        checklist = validate_checklist(
            source.get("answer") or "", items, row.get("items"))
        scores = validate_scores(row.get("scores"), dimensions)
        anchor_errors = checklist["errors"] + scores["errors"]
        failed = bool(checklist["critical_failures"])
        if failed != bool(expected.get("expected_critical_fail")):
            anchor_errors.append(
                f"CALIBRATION_CRITICAL_EXPECTATION:{anchor_id}:{failed}")
        must_item = expected.get("must_fail_item")
        if must_item:
            item_row = (row.get("items") or {}).get(must_item) or {}
            if item_row.get("status") not in ("missed", "misstated"):
                anchor_errors.append(
                    f"CALIBRATION_REQUIRED_ITEM_FAIL:{anchor_id}:{must_item}")
        zero_dim = expected.get("zero_dimension")
        if zero_dim and scores["scores"].get(zero_dim) != 0:
            anchor_errors.append(
                f"CALIBRATION_ZERO_DIMENSION:{anchor_id}:{zero_dim}")
        total = scores["total"]
        if isinstance(total, int):
            low = expected.get("expected_total_min")
            high = expected.get("expected_total_max")
            if low is not None and total < low:
                anchor_errors.append(f"CALIBRATION_TOTAL_TOO_LOW:{anchor_id}:{total}")
            if high is not None and total > high:
                anchor_errors.append(f"CALIBRATION_TOTAL_TOO_HIGH:{anchor_id}:{total}")
        errors.extend(anchor_errors)
        anchor_results[anchor_id] = {
            "critical_failures": checklist["critical_failures"],
            "total": total,
            "errors": sorted(set(anchor_errors)),
        }
    pairs = key_doc.get("pairs") or []
    pair_result = validate_pairwise(
        pairwise, [{"pair_id": p.get("pair_id"), "left": p.get("left"),
                    "right": p.get("right")} for p in pairs],
        set(expected_ids),
    )
    errors.extend(pair_result["errors"])
    for pair in pairs:
        pair_id = pair.get("pair_id")
        actual = pairwise.get(pair_id) if isinstance(pairwise, dict) else None
        expected_winner = pair.get("expected_winner")
        if actual != expected_winner:
            errors.append(
                f"CALIBRATION_PAIR_PREFERENCE:{pair_id}:{actual!r}!={expected_winner!r}")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "anchors": anchor_results,
    }
