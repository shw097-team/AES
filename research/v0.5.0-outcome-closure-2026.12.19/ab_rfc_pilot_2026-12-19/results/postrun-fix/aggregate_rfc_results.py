from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


ROOT = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\ckrs-v05-upgrade-2026.12.19"
)
PRODUCT = ROOT / "product"
RESEARCH = PRODUCT / "research" / "v0.5.0-outcome-closure-2026.12.19"
PROTOCOL = RESEARCH / "ab_rfc_pilot_2026-12-19"
RUN_ID = os.environ.get("CKRS_RFC_RUN_ID", "r3")
RUN_ROOT = ROOT / f"ab_rfc_pilot_2026-12-19_{RUN_ID}"
TASKS_PATH = PROTOCOL / "tasks.json"
RUBRIC_PATH = PROTOCOL / "rubric.json"
MANIFEST_PATH = PROTOCOL / "protocol-manifest.json"
META_PATH = RUN_ROOT / "run-meta.json"
MAPPING_PATH = RUN_ROOT / "control" / "rfc_mapping.json"
JUDGES_DIR = RUN_ROOT / "judges"
RESULT_PATH = RUN_ROOT / "result.json"
REPORT_PATH = RUN_ROOT / "AB_RESULT.md"
USAGE_AUDIT_PATH = RUN_ROOT / "usage-audit.json"
RUNTIME_PROBE_PATH = RUN_ROOT / "preflight" / "runtime_probe" / "runtime-probe.json"
INFRA_MARKERS = (
    "Failed to create unified exec process",
    "provisioning service is unavailable",
    "registered Core process has no package identity",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def round_or_none(value, digits=4):
    return None if value is None else round(value, digits)


def validate_judge(path: Path, label: str, tasks_by_id: dict,
                   mapping: dict, dimensions: list[str]) -> dict:
    if not path.is_file():
        raise SystemExit(f"judge result missing: {label} {path}")
    raw = read_json(path)
    errors: list[str] = []
    cases = raw.get("cases")
    prefs = raw.get("task_preferences")
    if not isinstance(cases, dict):
        raise SystemExit(f"{label}: cases must be an object")
    if set(cases) != set(mapping["cases"]):
        errors.append(
            f"{label}: case set mismatch {sorted(cases)} != "
            f"{sorted(mapping['cases'])}")
    normalized_cases = {}
    for case_id, expected in mapping["cases"].items():
        row = cases.get(case_id)
        if not isinstance(row, dict):
            errors.append(f"{label}: missing case {case_id}")
            continue
        task_id = expected["task_id"]
        if row.get("task_id") != task_id:
            errors.append(
                f"{label}/{case_id}: task_id {row.get('task_id')} != {task_id}")
        scores = row.get("scores")
        if not isinstance(scores, dict) or set(scores) != set(dimensions):
            errors.append(f"{label}/{case_id}: score dimension keys mismatch")
            scores = {}
        clean_scores = {}
        for dim in dimensions:
            value = scores.get(dim)
            if not isinstance(value, int) or isinstance(value, bool) \
                    or not (0 <= value <= 4):
                errors.append(
                    f"{label}/{case_id}/{dim}: invalid score {value!r}")
                value = 0
            clean_scores[dim] = value
        valid_points = [
            p["point_id"]
            for p in tasks_by_id[task_id]["required_points"]
        ]
        covered = row.get("required_points_covered")
        if not isinstance(covered, list) or any(
                p not in valid_points for p in covered):
            errors.append(
                f"{label}/{case_id}: required_points_covered invalid")
            covered = []
        covered = sorted(set(covered), key=valid_points.index)
        crit = row.get("critical_errors", 0)
        if not isinstance(crit, int) or isinstance(crit, bool) or crit < 0:
            errors.append(f"{label}/{case_id}: critical_errors invalid")
            crit = 0
        normalized_cases[case_id] = {
            "task_id": task_id,
            "scores": clean_scores,
            "total": sum(clean_scores.values()),
            "required_points_covered": covered,
            "required_points_total": len(valid_points),
            "missing_required_points": [
                p for p in valid_points if p not in covered],
            "critical_errors": crit,
            "critical_error_notes": row.get("critical_error_notes") or [],
            "strengths": row.get("strengths") or "",
            "weaknesses": row.get("weaknesses") or "",
        }

    if not isinstance(prefs, dict):
        errors.append(f"{label}: task_preferences must be an object")
        prefs = {}
    expected_tasks = sorted(tasks_by_id)
    if set(prefs) != set(expected_tasks):
        errors.append(f"{label}: task_preferences keys mismatch")
    normalized_prefs = {}
    for task_id in expected_tasks:
        entry = prefs.get(task_id) or {}
        preferred = entry.get("preferred_case")
        task_cases = [
            cid for cid, info in mapping["cases"].items()
            if info["task_id"] == task_id
        ]
        if preferred not in task_cases + ["tie"]:
            errors.append(
                f"{label}/{task_id}: invalid preferred_case {preferred!r}")
            preferred = "tie"
        if preferred == "tie":
            preferred_arm = "tie"
        else:
            preferred_arm = mapping["cases"][preferred]["arm"]
        normalized_prefs[task_id] = {
            "preferred_case": preferred,
            "preferred_arm": preferred_arm,
            "reason": entry.get("reason") or "",
        }
    if errors:
        raise SystemExit("; ".join(errors))
    return {
        "judge_source_ref": path.name,
        "judge_source_sha256": sha256_file(path),
        "cases": normalized_cases,
        "task_preferences": normalized_prefs,
    }


def main() -> None:
    tasks_doc = read_json(TASKS_PATH)
    rubric = read_json(RUBRIC_PATH)
    manifest = read_json(MANIFEST_PATH)
    meta = read_json(META_PATH)
    mapping = read_json(MAPPING_PATH)
    dimensions = rubric["dimensions"]
    task_ids = [t["task_id"] for t in tasks_doc["tasks"]]
    tasks_by_id = {t["task_id"]: t for t in tasks_doc["tasks"]}

    reverse_cells = {
        (info["task_id"], info["cell_id"]): case_id
        for case_id, info in mapping["cases"].items()
    }

    cells = []
    task_rows = {}
    all_valid = True
    tree_matches = True
    product_versions = set()
    expected_trees = set()
    for task_id in task_ids:
        out_root = RUN_ROOT / "tasks" / task_id / "out"
        summary = read_json(out_root / "summary.json")
        preflight = read_json(
            RUN_ROOT / "preflight" / task_id / "control" / "preflight.json")
        product_versions.add(preflight.get("product_version"))
        expected_trees.add(summary.get("expected_tree_sha256"))
        task_cells = []
        for arm in ("native", "ckrs"):
            for row in summary["arms"][arm]:
                cid = row["cell_id"]
                case_id = reverse_cells[(task_id, cid)]
                cell_meta = read_json(out_root / "cells" / cid / "cell.json")
                stdout_path = out_root / "cells" / cid / "raw" / "stdout.jsonl"
                raw_text = stdout_path.read_text(
                    encoding="utf-8", errors="replace") \
                    if stdout_path.is_file() else ""
                infra_counts = {
                    marker: raw_text.count(marker)
                    for marker in INFRA_MARKERS
                }
                valid = bool(
                    row.get("valid") and cell_meta.get("valid")
                    and cell_meta.get("exit_code") == 0
                    and not cell_meta.get("timed_out")
                )
                all_valid = all_valid and valid
                item = {
                    "task_id": task_id,
                    "arm": arm,
                    "case_id": case_id,
                    "cell_id": cid,
                    "repeat": row.get("repeat"),
                    "valid": valid,
                    "exit_code": cell_meta.get("exit_code"),
                    "timed_out": cell_meta.get("timed_out"),
                    "activity_seconds": row.get("activity_seconds"),
                    "elapsed_seconds": row.get("elapsed_seconds"),
                    "total_tokens": row.get("total_tokens"),
                    "aggregate_total_tokens": row.get("aggregate_total_tokens"),
                    "seed_mutated": cell_meta.get("seed_mutated") or [],
                    "infrastructure_error_counts": infra_counts,
                    "infrastructure_errors": sum(infra_counts.values()),
                    "delivery_file_count": len(
                        cell_meta.get("delivery_files") or []),
                }
                cells.append(item)
                task_cells.append(item)
        task_rows[task_id] = task_cells

    if len(cells) != 8:
        raise SystemExit(f"expected 8 cells, found {len(cells)}")
    if product_versions != {"0.5.0"}:
        tree_matches = False
    if len(expected_trees) != 1 or None in expected_trees:
        tree_matches = False
    patch_root = PRODUCT / "plugin-dist" / "ckrs"
    # The runner preflight already compared installed tree to product tree.
    # Re-read each installed tree digest from preflight validations.
    for task_id in task_ids:
        pf = read_json(
            RUN_ROOT / "preflight" / task_id / "control" / "preflight.json")
        for val in pf.get("validations", []):
            if val.get("arm") == "ckrs":
                if val.get("installed_version") != "0.5.0" \
                        or val.get("installed_tree_sha256") != expected_trees.copy().pop():
                    tree_matches = False
    no_seed_mutation = all(not c["seed_mutated"] for c in cells)
    no_infra_errors = all(
        c["infrastructure_errors"] == 0 for c in cells)
    runtime_probe = (
        read_json(RUNTIME_PROBE_PATH)
        if RUNTIME_PROBE_PATH.is_file() else None
    )
    runtime_probe_ok = bool(
        runtime_probe and runtime_probe.get("ok") is True)

    metrics = [
        "activity_seconds",
        "elapsed_seconds",
        "total_tokens",
        "aggregate_total_tokens",
    ]
    per_task_cost = {}
    for task_id, rows in task_rows.items():
        per_task_cost[task_id] = {}
        for metric in metrics:
            n_vals = [
                r[metric] for r in rows
                if r["arm"] == "native"
                and isinstance(r[metric], (int, float))
            ]
            c_vals = [
                r[metric] for r in rows
                if r["arm"] == "ckrs"
                and isinstance(r[metric], (int, float))
            ]
            n_mean = mean(n_vals)
            c_mean = mean(c_vals)
            per_task_cost[task_id][metric] = {
                "native": round_or_none(n_mean, 3),
                "ckrs": round_or_none(c_mean, 3),
                "ratio_ckrs_over_native": round_or_none(
                    c_mean / n_mean if n_mean and c_mean is not None else None,
                    4),
            }

    overall_cost = {}
    ratios = {}
    for metric in metrics:
        n_mean = mean([
            r[metric] for r in cells
            if r["arm"] == "native"
            and isinstance(r[metric], (int, float))
        ])
        c_mean = mean([
            r[metric] for r in cells
            if r["arm"] == "ckrs"
            and isinstance(r[metric], (int, float))
        ])
        ratio = c_mean / n_mean if n_mean and c_mean is not None else None
        overall_cost[metric] = {
            "native": round_or_none(n_mean, 3),
            "ckrs": round_or_none(c_mean, 3),
            "ratio_ckrs_over_native": round_or_none(ratio, 4),
        }
        ratios[metric] = ratio

    judges = {
        label: validate_judge(
            JUDGES_DIR / f"{label}_result.json", label,
            tasks_by_id, mapping, dimensions)
        for label in ("j1", "j2")
    }

    score_by_judge = {}
    for label, judge in judges.items():
        by_arm = {"native": [], "ckrs": []}
        crit_by_arm = {"native": 0, "ckrs": 0}
        covered_by_arm = {"native": 0, "ckrs": 0}
        total_points_by_arm = {"native": 0, "ckrs": 0}
        dim_by_arm = {
            arm: {d: 0 for d in dimensions}
            for arm in ("native", "ckrs")
        }
        for case_id, row in judge["cases"].items():
            arm = mapping["cases"][case_id]["arm"]
            by_arm[arm].append(row["total"])
            crit_by_arm[arm] += row["critical_errors"]
            covered_by_arm[arm] += len(row["required_points_covered"])
            total_points_by_arm[arm] += row["required_points_total"]
            for dim in dimensions:
                dim_by_arm[arm][dim] += row["scores"][dim]
        score_by_judge[label] = {
            "case_mean": {
                arm: round_or_none(mean(by_arm[arm]), 3)
                for arm in ("native", "ckrs")
            },
            "case_sum": {
                arm: sum(by_arm[arm]) for arm in ("native", "ckrs")
            },
            "critical_errors": crit_by_arm,
            "required_points_covered": covered_by_arm,
            "required_points_possible": total_points_by_arm,
            "dimension_sums": dim_by_arm,
        }

    pref_counts = {
        "j1": {"native": 0, "ckrs": 0, "tie": 0},
        "j2": {"native": 0, "ckrs": 0, "tie": 0},
        "combined": {"native": 0, "ckrs": 0, "tie": 0},
    }
    pref_matrix = {task_id: {} for task_id in task_ids}
    for label, judge in judges.items():
        for task_id, pref in judge["task_preferences"].items():
            pref_counts[label][pref["preferred_arm"]] += 1
            pref_counts["combined"][pref["preferred_arm"]] += 1
            pref_matrix[task_id][label] = pref

    combined_case = {}
    for case_id, info in mapping["cases"].items():
        j1 = judges["j1"]["cases"][case_id]
        j2 = judges["j2"]["cases"][case_id]
        combined_case[case_id] = {
            "task_id": info["task_id"],
            "arm": info["arm"],
            "repeat": info["repeat"],
            "j1_total": j1["total"],
            "j2_total": j2["total"],
            "combined_total": j1["total"] + j2["total"],
            "j1_required_points_covered": j1["required_points_covered"],
            "j2_required_points_covered": j2["required_points_covered"],
            "j1_critical_errors": j1["critical_errors"],
            "j2_critical_errors": j2["critical_errors"],
        }

    critical_by_arm = {
        arm: sum(
            score_by_judge[label]["critical_errors"][arm]
            for label in ("j1", "j2")
        )
        for arm in ("native", "ckrs")
    }
    both_judges_higher = all(
        score_by_judge[label]["case_mean"]["ckrs"]
        > score_by_judge[label]["case_mean"]["native"]
        for label in ("j1", "j2")
    )
    pref_majority = (
        pref_counts["combined"]["ckrs"]
        > pref_counts["combined"]["native"]
    )
    ckrs_critical_zero = critical_by_arm["ckrs"] == 0
    quality_gate = both_judges_higher and pref_majority and ckrs_critical_zero

    wall_ratio = ratios["activity_seconds"]
    tokens_ratio = ratios["total_tokens"]
    agg_tokens_ratio = ratios["aggregate_total_tokens"]
    cost_gates = {
        "wall_le_1_5x": wall_ratio is not None and wall_ratio <= 1.5,
        "main_tokens_le_2_0x": tokens_ratio is not None and tokens_ratio <= 2.0,
        "aggregate_tokens_le_2_0x": (
            agg_tokens_ratio is not None and agg_tokens_ratio <= 2.0),
    }
    validity_gate = bool(
        all_valid and tree_matches and no_seed_mutation
        and no_infra_errors and runtime_probe_ok)
    cost_pass = all(cost_gates.values())
    if not validity_gate:
        verdict = "INVALID"
    elif not cost_pass:
        verdict = "COST_FAIL"
    elif quality_gate:
        verdict = "PASS_PILOT_ONLY"
    else:
        verdict = "COST_PASS_QUALITY_NOT_PROVEN"

    limitations = [
        "4 題 dev-split pilot，每臂每題 1 repeat（共 8 格），非 held-out formal benchmark，不可外推為所有研究任務全面勝出。",
        "僅測試單一模型/供應鏈：opencode-go/deepseek-v4.1-flash（reasoning high）經 loopback router。",
        "每格 cwd/CODEX_HOME 邏輯隔離不是 OS 安全邊界；憑證複本已於執行後移除。",
        "盲評者為 fresh-context 子代理，受指示只讀 judge_input；評分仍有人工判準差異。",
        "報告內文可能自述工具/方法；盲評指令要求只評內容，但無法完全消除。",
        "pilot 只代表這 4 題與此語料的 directional evidence。",
    ]
    if not validity_gate:
        limitations.append(
            "有 cell 無效、安裝樹不符、種子語料被改寫、runtime probe 失敗或 "
            "sandbox infrastructure 錯誤；結果不可用。")
    if not cost_pass:
        limitations.append("有成本門檻未通過；見 gates。")
    if cost_pass and not quality_gate:
        limitations.append("成本通過但品質門檻未全數成立；不得宣稱整體勝出。")

    result = {
        "schema_version": 1,
        "kind": "RFCDevPilotResult",
        "verdict": verdict,
        "scope": "4 public-RFC dev tasks x 2 arms x 1 repeat = 8 cells; pilot only",
        "evaluated_at": datetime.now().astimezone().isoformat(),
        "run_meta": meta,
        "protocol_manifest_sha256": sha256_file(MANIFEST_PATH),
        "protocol_manifest": manifest,
        "task_ids": task_ids,
        "telemetry": {
            "cells": sorted(cells, key=lambda c: (c["task_id"], c["case_id"])),
            "overall_means_and_ratios": overall_cost,
            "per_task": per_task_cost,
        },
        "judges": {
            label: {
                "judge_source_ref": judges[label]["judge_source_ref"],
                "judge_source_sha256": judges[label]["judge_source_sha256"],
                "stats": score_by_judge[label],
                "task_preferences": judges[label]["task_preferences"],
                "cases": judges[label]["cases"],
            }
            for label in ("j1", "j2")
        },
        "preference_matrix": pref_matrix,
        "preference_counts": pref_counts,
        "combined_cases": combined_case,
        "critical_errors_by_arm": critical_by_arm,
        "runtime_probe": runtime_probe,
        "usage_audit": (
            read_json(USAGE_AUDIT_PATH)
            if USAGE_AUDIT_PATH.is_file() else None
        ),
        "gates": {
            "validity_and_isolation": {
                "all_cells_valid": all_valid,
                "ckrs_tree_matches_product": tree_matches,
                "no_seed_mutation": no_seed_mutation,
                "no_infrastructure_errors": no_infra_errors,
                "runtime_probe_ok": runtime_probe_ok,
                "pass": validity_gate,
            },
            "cost": {
                **cost_gates,
                "pass": cost_pass,
            },
            "quality": {
                "both_judges_case_mean_ckrs_gt_native": both_judges_higher,
                "preference_ckrs_votes_gt_native": pref_majority,
                "ckrs_critical_errors_zero": ckrs_critical_zero,
                "pass": quality_gate,
            },
            "overall_pass_pilot_only": verdict == "PASS_PILOT_ONLY",
        },
        "limitations": limitations,
    }
    write_json(RESULT_PATH, result)

    lines: list[str] = []
    lines.append("# CKRS v0.5.0 vs Native — 公開 RFC 分層 Pilot A/B 結果")
    lines.append("")
    lines.append(f"日期：{datetime.now().strftime('%Y-%m-%d')}（Asia/Taipei）  ")
    lines.append(
        f"Subject：CKRS v0.5.0 / product commit "
        f"`{meta.get('product_commit')}` / model `{meta.get('model')}` "
        f"（reasoning `{meta.get('reasoning_effort')}`）  ")
    lines.append(
        "設計：4 個 public-RFC dev tasks × 2 臂 × 1 repeat = 8 格；"
        "每格獨立隔離 `CODEX_HOME`、`work/` 與 `TEMP/TMP`。")
    lines.append("")
    lines.append("## 1. 裁決")
    lines.append("")
    lines.append(f"**Pilot verdict：`{verdict}`。**")
    lines.append("")
    lines.append(
        f"- wall（activity_seconds）：CKRS / Native = "
        f"**{overall_cost['activity_seconds']['ratio_ckrs_over_native']}×**"
        f"（門檻 ≤1.5×）")
    lines.append(
        f"- main tokens：**{overall_cost['total_tokens']['ratio_ckrs_over_native']}×**"
        f"（門檻 ≤2.0×）")
    lines.append(
        f"- aggregate tokens："
        f"**{overall_cost['aggregate_total_tokens']['ratio_ckrs_over_native']}×**"
        f"（門檻 ≤2.0×）")
    lines.append(
        f"- 盲評平均每案總分：J1 CKRS "
        f"{score_by_judge['j1']['case_mean']['ckrs']} vs Native "
        f"{score_by_judge['j1']['case_mean']['native']}；J2 CKRS "
        f"{score_by_judge['j2']['case_mean']['ckrs']} vs Native "
        f"{score_by_judge['j2']['case_mean']['native']}（滿分 32）")
    lines.append(
        f"- task preferences（2 裁判 × 4 題）：CKRS "
        f"{pref_counts['combined']['ckrs']} / Native "
        f"{pref_counts['combined']['native']} / tie "
        f"{pref_counts['combined']['tie']}")
    lines.append(
        f"- critical errors：CKRS {critical_by_arm['ckrs']} / Native "
        f"{critical_by_arm['native']}")
    lines.append("")
    lines.append(
        "**限制：** 本輪只是 4 題 dev-split pilot；即使 PASS 也不能外推為"
        "所有研究類型『全面勝過 Native』。正式主張仍需獨立 held-out "
        "多題分層 × 多 repeats 矩陣。")
    lines.append("")
    lines.append("## 2. Telemetry")
    lines.append("")
    lines.append("| Task | Arm | Case | Wall s | Main tokens | Aggregate tokens | Delivery files | Valid |")
    lines.append("|---|---|---|---:|---:|---:|---:|---|")
    for cell in sorted(cells, key=lambda c: (c["task_id"], c["arm"])):
        lines.append(
            f"| {cell['task_id']} | {cell['arm']} | {cell['case_id']} | "
            f"{cell['activity_seconds']:.3f} | {cell['total_tokens']:,} | "
            f"{cell['aggregate_total_tokens']:,} | "
            f"{cell['delivery_file_count']} | "
            f"{'yes' if cell['valid'] else 'no'} |")
    lines.append("")
    lines.append("| Metric | Native mean | CKRS mean | CKRS/Native |")
    lines.append("|---|---:|---:|---:|")
    for metric in metrics:
        row = overall_cost[metric]
        lines.append(
            f"| {metric} | {row['native']} | {row['ckrs']} | "
            f"{row['ratio_ckrs_over_native']}× |")
    lines.append("")
    lines.append("## 3. 盲評（解封後）")
    lines.append("")
    lines.append("| Case | Task | Arm | J1 /32 | J2 /32 | Combined /64 | Critical |")
    lines.append("|---|---|---|---:|---:|---:|---:|")
    for case_id in sorted(combined_case):
        row = combined_case[case_id]
        lines.append(
            f"| {case_id} | {row['task_id']} | {row['arm']} | "
            f"{row['j1_total']} | {row['j2_total']} | "
            f"{row['combined_total']} | "
            f"{row['j1_critical_errors'] + row['j2_critical_errors']} |")
    lines.append("")
    lines.append("### Task preferences")
    lines.append("")
    lines.append("| Task | J1 preferred | J2 preferred |")
    lines.append("|---|---|---|")
    for task_id in task_ids:
        j1p = pref_matrix[task_id]["j1"]
        j2p = pref_matrix[task_id]["j2"]
        lines.append(
            f"| {task_id} | {j1p['preferred_case']} "
            f"({j1p['preferred_arm']}) | {j2p['preferred_case']} "
            f"({j2p['preferred_arm']}) |")
    lines.append("")
    lines.append("### Required points coverage（裁判判定）")
    lines.append("")
    lines.append("| Judge | Arm | Covered / possible |")
    lines.append("|---|---|---:|")
    for label in ("j1", "j2"):
        stats = score_by_judge[label]
        for arm in ("native", "ckrs"):
            lines.append(
                f"| {label} | {arm} | "
                f"{stats['required_points_covered'][arm]} / "
                f"{stats['required_points_possible'][arm]} |")
    lines.append("")
    lines.append("## 4. Gates")
    lines.append("")
    lines.append("| Gate | Result | Detail |")
    lines.append("|---|---|---|")
    lines.append(
        f"| validity | {'PASS' if validity_gate else 'FAIL'} | "
        f"all_cells_valid={all_valid}, tree_match={tree_matches}, "
        f"no_seed_mutation={no_seed_mutation}, "
        f"no_infrastructure_errors={no_infra_errors}, "
        f"runtime_probe_ok={runtime_probe_ok} |")
    lines.append(
        f"| wall ≤1.5× | {'PASS' if cost_gates['wall_le_1_5x'] else 'FAIL'} | "
        f"{overall_cost['activity_seconds']['ratio_ckrs_over_native']}× |")
    lines.append(
        f"| main tokens ≤2.0× | "
        f"{'PASS' if cost_gates['main_tokens_le_2_0x'] else 'FAIL'} | "
        f"{overall_cost['total_tokens']['ratio_ckrs_over_native']}× |")
    lines.append(
        f"| aggregate tokens ≤2.0× | "
        f"{'PASS' if cost_gates['aggregate_tokens_le_2_0x'] else 'FAIL'} | "
        f"{overall_cost['aggregate_total_tokens']['ratio_ckrs_over_native']}× |")
    lines.append(
        f"| both judges mean higher | "
        f"{'PASS' if both_judges_higher else 'FAIL'} | "
        f"J1={score_by_judge['j1']['case_mean']}, "
        f"J2={score_by_judge['j2']['case_mean']} |")
    lines.append(
        f"| preference majority | {'PASS' if pref_majority else 'FAIL'} | "
        f"{pref_counts['combined']} |")
    lines.append(
        f"| CKRS critical errors = 0 | "
        f"{'PASS' if ckrs_critical_zero else 'FAIL'} | "
        f"CKRS={critical_by_arm['ckrs']} |")
    lines.append("")
    lines.append("## 5. 證據與限制")
    lines.append("")
    if USAGE_AUDIT_PATH.is_file():
        usage = read_json(USAGE_AUDIT_PATH)
        lines.append(
            "- 輔助 usage audit（非預先登記 gate）：CKRS 命令含 CKRS CLI/skill "
            f"marker {usage.get('ckrs_cells_with_command_marker')}/4、"
            f"Native {usage.get('native_cells_with_command_marker')}/4；"
            "raw stdout 任意 marker：CKRS "
            f"{usage.get('ckrs_cells_with_any_marker')}/4、Native "
            f"{usage.get('native_cells_with_any_marker')}/4。")
    for item in limitations:
        lines.append(f"- {item}")
    lines.append("")
    lines.append(
        "- 完整結構化資料：`result.json`；盲化 mapping："
        "`control/rfc_mapping.json`；裁判原始回覆：`judges/j1_result.json`、"
        "`judges/j2_result.json`；盲化檔清單：`blind-manifest.json`。")
    REPORT_PATH.write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "verdict": verdict,
        "cost_ratios": {
            k: overall_cost[k]["ratio_ckrs_over_native"] for k in metrics
        },
        "judge_case_means": {
            label: score_by_judge[label]["case_mean"]
            for label in ("j1", "j2")
        },
        "preference_counts": pref_counts["combined"],
        "critical_errors": critical_by_arm,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
