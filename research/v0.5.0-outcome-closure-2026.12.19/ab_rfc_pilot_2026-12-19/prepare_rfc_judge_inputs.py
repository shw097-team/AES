from __future__ import annotations

import hashlib
import json
import os
import random
import secrets
import shutil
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
JUDGE_ROOT = RUN_ROOT / "judge_input"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def find_report(answer_root: Path) -> Path | None:
    candidates = list(answer_root.rglob("research-report.md"))
    if candidates:
        return max(candidates, key=lambda p: p.stat().st_size)
    mds = [
        p for p in answer_root.rglob("*.md")
        if not any(part.lower() == "searches" for part in p.parts)
        and p.name.lower() not in ("readme.md",)
    ]
    return max(mds, key=lambda p: p.stat().st_size) if mds else None


def copy_neutral(src: Path, dst: Path) -> list[dict]:
    copied = []
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src)
        parts = list(rel.parts)
        if parts and parts[0].lower().startswith("ckrs"):
            parts[0] = "workspace"
        target = dst.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, target)
        copied.append({
            "path": target.relative_to(dst.parent).as_posix(),
            "bytes": target.stat().st_size,
            "sha256": sha256_file(target),
        })
    return copied


def main() -> None:
    if JUDGE_ROOT.exists():
        raise SystemExit(f"judge input already exists: {JUDGE_ROOT}")
    tasks_doc = read_json(TASKS_PATH)
    tasks_by_id = {t["task_id"]: t for t in tasks_doc["tasks"]}
    rubric = read_json(RUBRIC_PATH)

    rows = []
    for task_id in tasks_by_id:
        out_root = RUN_ROOT / "tasks" / task_id / "out"
        mapping = read_json(out_root / "control" / "mapping.json")
        for cell_id, info in mapping.items():
            rows.append({
                "task_id": task_id,
                "arm": info["arm"],
                "repeat": info["repeat"],
                "cell_id": cell_id,
                "out_root": out_root,
            })
    if len(rows) != len(tasks_by_id) * 2:
        raise SystemExit(f"expected 2 cells per task, found {len(rows)}")

    rng = random.Random(secrets.randbits(64))
    rng.shuffle(rows)

    neutral_mapping = {}
    task_index: dict[str, list[str]] = {task_id: [] for task_id in tasks_by_id}
    judges = ("j1", "j2")
    for j in judges:
        (JUDGE_ROOT / j).mkdir(parents=True)

    manifest_cases = []
    for idx, row in enumerate(rows, start=1):
        case_id = f"CASE-{idx:02d}"
        task = tasks_by_id[row["task_id"]]
        cell_dir = row["out_root"] / "cells" / row["cell_id"]
        cell = read_json(cell_dir / "cell.json")
        neutral_mapping[case_id] = {
            "task_id": row["task_id"],
            "arm": row["arm"],
            "repeat": row["repeat"],
            "cell_id": row["cell_id"],
            "cell_valid": cell.get("valid"),
            "seed_mutated": cell.get("seed_mutated", []),
            "delivery_file_count": len(cell.get("delivery_files") or []),
        }
        task_index[row["task_id"]].append(case_id)

        for j in judges:
            case_dir = JUDGE_ROOT / j / case_id
            case_dir.mkdir(parents=True)
            answer_dir = case_dir / "answer"
            answer_dir.mkdir()
            files = []
            delivery = cell_dir / "delivery"
            if delivery.is_dir():
                files.extend(copy_neutral(delivery, answer_dir))
            last = cell_dir / "last-message.txt"
            if last.is_file():
                target = case_dir / "final_message.txt"
                shutil.copyfile(last, target)
                files.append({
                    "path": target.relative_to(case_dir).as_posix(),
                    "bytes": target.stat().st_size,
                    "sha256": sha256_file(target),
                })
            report = find_report(answer_dir)
            if report is not None:
                target = case_dir / "report.md"
                shutil.copyfile(report, target)
                files.append({
                    "path": "report.md",
                    "bytes": target.stat().st_size,
                    "sha256": sha256_file(target),
                })
            case_meta = {
                "case_id": case_id,
                "task_id": task["task_id"],
                "stratum": task["stratum"],
                "category": task["category"],
                "question": task["question"],
                "required_points": task["required_points"],
                "false_claims": task.get("false_claims", []),
                "critical_errors": task.get("critical_errors", []),
                "rubric_notes": task.get("rubric_notes", ""),
                "rubric_ref": "rubric.json",
            }
            write_json(case_dir / "CASE.json", case_meta)
            if j == "j1":
                manifest_cases.append({
                    "case_id": case_id,
                    "files": sorted(files, key=lambda x: x["path"]),
                })

        print(case_id, row["task_id"],
              "delivery_files", neutral_mapping[case_id]["delivery_file_count"])

    for j in judges:
        root = JUDGE_ROOT / j
        write_json(root / "rubric.json", rubric)
        write_json(root / "TASK_INDEX.json", {
            "schema_version": 1,
            "tasks": {
                task_id: sorted(case_ids)
                for task_id, case_ids in sorted(task_index.items())
            },
        })
        (root / "README.txt").write_text(
            "你是獨立盲評者。只可讀取本目錄內的檔案；不得讀取、搜尋或列舉"
            "目錄外任何檔案、歷史、對話或 git，亦不得修改檔案或執行工具。\n"
            "本目錄含 8 個案例（CASE-01..CASE-08），分屬 4 個 task_id；"
            "分組見 TASK_INDEX.json，每個 task_id 恰有 2 案。\n"
            "每案 answer/ 是交付檔案；report.md 若存在是 answer/ 內主報告的"
            "方便副本；final_message.txt 是最終訊息。\n"
            "請用 rubric.json 的 8 個維度（0-4 整數）逐一評分每個 CASE，"
            "並依 CASE.json 的 required_points、critical_errors 與 "
            "rubric_notes 判斷正確性、規範強度、覆蓋與引用。"
            "只評內容，不因報告自稱使用或未使用任何工具/方法而加減分。\n"
            "每個 CASE 需列出 required_points_covered（你判定已實質覆蓋的 "
            "point_id）、critical_errors 整數與簡短 notes。\n"
            "評完 8 案後，對每個 task_id 指出兩案中整體較佳者："
            "preferred_case 填較佳 CASE id 或 tie，並簡述 reason。\n"
            "只回傳一個有效 JSON 物件，不要 markdown code fence，"
            "不要任何前後說明；schema 見 rubric.json 的 "
            "judge_output_schema，cases 必須含全部 8 案，"
            "task_preferences 必須含全部 4 個 task_id。\n",
            encoding="utf-8", newline="\n",
        )

    write_json(RUN_ROOT / "control" / "rfc_mapping.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotBlindMapping",
        "cases": neutral_mapping,
        "task_index": task_index,
    })
    write_json(RUN_ROOT / "blind-manifest.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotBlindManifest",
        "cases": manifest_cases,
    })
    print("judge inputs prepared at", JUDGE_ROOT)


if __name__ == "__main__":
    main()
