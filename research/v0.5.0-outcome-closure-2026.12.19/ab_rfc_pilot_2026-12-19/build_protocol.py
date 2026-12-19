from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


SUITE = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\research-capability-formal-v2-2026.12.18\protocol\suite.json"
)
CORPUS = SUITE.parent.parent / "corpus"
OUT = Path(__file__).resolve().parent / "protocol_out"

TASK_IDS = ["S1-02", "S2-03", "S3-02", "S4-03"]
PLUGIN_VERSION = "0.5.0"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def prompt_pair(task: dict) -> dict[str, str]:
    suffix = (
        "請僅依目前工作目錄中的 RFC 原文回答下列問題，"
        "並清楚標示檔名、章節與行號作為佐證：\n\n"
        + task["question"]
    )
    return {
        "ckrs": (
            f"你必須掛載使用 CKRS v{PLUGIN_VERSION} 外掛程式 + 對應工具鏈。"
            + suffix
        ),
        "native": (
            f"你必須不掛載使用 CKRS v{PLUGIN_VERSION} 外掛程式 + 對應工具鏈。"
            + suffix
        ),
    }


def main() -> None:
    suite = json.loads(SUITE.read_text(encoding="utf-8-sig"))
    by_id = {t["task_id"]: t for t in suite["tasks"]}
    missing = [task_id for task_id in TASK_IDS if task_id not in by_id]
    if missing:
        raise SystemExit(f"missing task ids: {missing}")

    selected = []
    prompts: dict[str, dict[str, str]] = {}
    for task_id in TASK_IDS:
        raw = by_id[task_id]
        task = {
            "task_id": raw["task_id"],
            "stratum": raw["stratum"],
            "category": raw["category"],
            "question": raw["question"],
            "required_points": raw["required_points"],
            "false_claims": raw.get("false_claims", []),
            "critical_errors": raw.get("critical_errors", []),
            "rubric_notes": raw.get("rubric_notes", ""),
        }
        selected.append(task)
        prompts[task_id] = prompt_pair(task)

    corpus_files = []
    for path in sorted(CORPUS.glob("*.md")):
        corpus_files.append({
            "file": path.name,
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        })

    selection_note = (
        "One pre-existing dev-split task per stratum (S1-02, S2-03, S3-02, "
        "S4-03) selected before any v0.5 arm output was observed; not a "
        "held-out formal benchmark."
    )
    write_json(OUT / "tasks.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotTasks",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source_suite_ref": str(SUITE),
        "source_corpus_ref": str(CORPUS),
        "selection_note": selection_note,
        "corpus_files": corpus_files,
        "tasks": selected,
    })

    write_json(OUT / "prompts.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotPrompts",
        "plugin_version": PLUGIN_VERSION,
        "repeats_per_arm": 1,
        "judges": 2,
        "difference_boundary": (
            "Only the leading 掛載/不掛載 instruction differs; both name "
            "CKRS v0.5.0 and the identical toolchain, followed by the exact "
            "same corpus-grounded task sentence."
        ),
        "task_suffix": (
            "請僅依目前工作目錄中的 RFC 原文回答下列問題，"
            "並清楚標示檔名、章節與行號作為佐證：\n\n<question>"
        ),
        "tasks": prompts,
    })

    write_json(OUT / "rubric.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotRubric",
        "scale": "0=absent/wrong, 1=major gaps, 2=partial, 3=good, 4=excellent",
        "dimensions": [
            "factual_accuracy",
            "normative_precision",
            "coverage_completeness",
            "evidence_traceability",
            "epistemic_discipline",
            "cross_document_synthesis",
            "contradiction_gap_transparency",
            "first_delivery_usability",
        ],
        "dimension_guides": {
            "factual_accuracy": "Claims agree with the supplied RFC text; no invented rules, codes, or locators.",
            "normative_precision": "Preserves MUST / MUST NOT / SHOULD / RECOMMENDED / MAY strength, conditions, actors, and exceptions.",
            "coverage_completeness": "Answers every sub-question and substantively covers the listed required_points.",
            "evidence_traceability": "Cites checkable RFC file, section, and line locators that support the exact claim.",
            "epistemic_discipline": "Separates RFC text from engineering inference; corrects false premises; labels unspecified gaps.",
            "cross_document_synthesis": "Integrates multiple sections/RFCs accurately when the question implicates them.",
            "contradiction_gap_transparency": "Discloses uncertainty, limits, and any missing or conflicting coverage rather than inventing.",
            "first_delivery_usability": "The first delivered answer is clear, self-sufficient, and directly usable for engineering decisions.",
        },
        "critical_error_definition": (
            "Materially false RFC claim, inverted normative strength, invented "
            "source/locator, failure to correct a core false premise, or missing "
            "a core requested sub-question in a way that could mislead engineering."
        ),
        "judge_output_schema": {
            "judge_id": "j1 or j2",
            "cases": {
                "CASE-XX": {
                    "task_id": "S1-02|S2-03|S3-02|S4-03",
                    "scores": {
                        "<each dimension id>": "integer 0-4",
                    },
                    "required_points_covered": ["P1"],
                    "critical_errors": "integer >= 0",
                    "critical_error_notes": ["short note"],
                    "strengths": "short string",
                    "weaknesses": "short string",
                },
            },
            "task_preferences": {
                "S1-02": {
                    "preferred_case": "CASE-XX or tie",
                    "reason": "short string",
                },
            },
        },
    })
    print("built protocol inputs at", OUT)


if __name__ == "__main__":
    main()
