#!/usr/bin/env python3
"""Materialize frozen tasks/prompts/rubric for the three-arm protocol."""
from __future__ import annotations

import json
from pathlib import Path


PROTOCOL = Path(__file__).resolve().parent
WORKSPACE = PROTOCOL.parents[2]
OLD = WORKSPACE / "work" / "ckrs-v06-native-ab-2026.12.19" / "protocol"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, obj) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def main() -> None:
    chosen = ["S1-02", "S2-03", "S3-02", "S4-03"]
    old_tasks = read(OLD / "tasks.json")
    by_id = {t["task_id"]: t for t in old_tasks["tasks"]}
    tasks_doc = {
        "schema_version": 1,
        "kind": "RFCV061ThreeArmTasks",
        "captured_at": old_tasks["captured_at"],
        "source_suite_ref": old_tasks["source_suite_ref"],
        "source_corpus_ref": old_tasks["source_corpus_ref"],
        "selection_note": (
            "Four public-RFC dev/pilot tasks frozen before execution: "
            "S1-02, S2-03, S3-02, S4-03 overlap the v0.5 pilot and v0.6.0 R1. "
            "Personal/community directional three-arm pilot, not a formal "
            "held-out benchmark."
        ),
        "task_count": len(chosen),
        "task_ids": chosen,
        "corpus_files": old_tasks["corpus_files"],
        "tasks": [by_id[t] for t in chosen],
    }
    write(PROTOCOL / "tasks.json", tasks_doc)

    suffix = (
        "請僅依目前工作目錄中的 RFC 原文回答下列問題，並清楚標示檔名、"
        "章節與行號作為佐證：\n\n"
    )
    prefixes = {
        "ckrs061": "你必須掛載使用 CKRS v0.6.1 外掛程式 + 對應工具鏈。",
        "ckrs050": "你必須掛載使用 CKRS v0.5.0 外掛程式 + 對應工具鏈。",
        "native": "你必須不掛載使用 CKRS 外掛程式 + 對應工具鏈。",
    }
    prompts = {
        "schema_version": 1,
        "kind": "RFCV061ThreeArmPrompts",
        "repeats_per_arm": 1,
        "judges": 2,
        "suffix": suffix,
        "prefixes": prefixes,
        "difference_boundary": (
            "Only the leading mount/non-mount instruction differs; "
            "the task suffix and question are byte-identical across all arms."
        ),
        "tasks": {
            task_id: {
                arm: prefix + suffix + by_id[task_id]["question"]
                for arm, prefix in prefixes.items()
            }
            for task_id in chosen
        },
    }
    write(PROTOCOL / "prompts.json", prompts)

    rubric = read(OLD / "rubric.json")
    rubric["kind"] = "RFCV061ThreeArmRubric"
    rubric["judge_output_schema"]["task_preferences"] = {
        "<task_id>": {
            "preferred_case": "CASE-XX or tie",
            "reason": "short string",
        }
    }
    rubric["judge_output_schema"]["cases"]["CASE-XX"]["task_id"] = (
        "one of the four task ids"
    )
    rubric["scale"] = (
        "0=absent/wrong, 1=major gaps, 2=partial, 3=good/solid and correct, "
        "4=excellent/near-flawless and unusually complete"
    )
    rubric["scoring_calibration"] = (
        "Reserve 4 for a near-flawless response with no material omission, "
        "no unsupported claim, precise normative strength, and checkable "
        "locators. A fully correct, useful answer should normally receive 3. "
        "Do not award 4 merely for length, formatting, or a generic method "
        "claim. Judge only the supplied answer content."
    )
    rubric["required_points_note"] = (
        "required_points_covered must list only point_ids present in the "
        "CASE.json for that case; empty list if none; do not invent ids."
    )
    write(PROTOCOL / "rubric.json", rubric)


if __name__ == "__main__":
    main()
