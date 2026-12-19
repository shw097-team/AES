#!/usr/bin/env python3
"""Build arm-blind judge cases from the three-arm run's delivery files."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import secrets
import shutil
import subprocess
import sys
from pathlib import Path


PROTOCOL = Path(__file__).resolve().parent.parent / "protocol"
ARMS = ("ckrs061", "ckrs050", "native")
REDACT_MARKERS = sorted([
    "skills/technical-investigation",
    "skills/knowledge-search",
    "host-receipt-verify",
    "research-bootstrap",
    "research-closeout",
    "engineering-research",
    "search-batch",
    "skills/research",
    "ckrs-local",
    "plugin-dist",
    "[ckrs]",
    "[native]",
    ".ckrs",
    "ckrs.py",
    "v0.6.1",
    "v0.6.0",
    "v0.5.0",
    "ckrs061",
    "ckrs050",
    "ckrs",
], key=len, reverse=True)
TEXT_SUFFIXES = {".md", ".txt", ".json", ".csv", ".jsonl", ".yaml", ".yml"}
REPORT_NAMES = {"research-report.md", "answer.md", "report.md"}
FORBIDDEN_ARTIFACTS = {
    "query-ledger.json", "batch-ledger.json", "roots-snapshot.json",
    "findings-full.json", "engineering-research.json", "tool-budget.json",
    "research-gate.json", "host-activation.json", "host-completion.json",
    "bootstrap-receipt.json", "jit-state.json", "delivery-manifest.json",
    "closeout-receipt.json",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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


def redact(text: str) -> tuple[str, list[dict]]:
    hits = []
    out = text
    for marker in REDACT_MARKERS:
        pattern = re.compile(re.escape(marker), re.IGNORECASE)
        count = len(pattern.findall(out))
        if count:
            out = pattern.sub("[REDACTED]", out)
            hits.append({"marker": marker, "count": count})
    return out, hits


def choose_report(delivery: Path) -> Path | None:
    files = [p for p in delivery.rglob("*") if p.is_file()]
    preferred = [
        p for p in files
        if p.name.casefold() == "research-report.md"
    ]
    if preferred:
        return max(preferred, key=lambda p: p.stat().st_size)
    alternatives = [
        p for p in files
        if p.name.casefold() in ("answer.md", "report.md")
    ]
    return max(alternatives, key=lambda p: p.stat().st_size) if alternatives else None


def copy_text(src: Path, dst: Path, redactions: list[dict]) -> bool:
    if src.suffix.casefold() not in TEXT_SUFFIXES:
        return False
    if src.stat().st_size > 2 * 1024 * 1024:
        return False
    try:
        text = src.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError, OSError):
        return False
    clean, hits = redact(text)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(clean, encoding="utf-8", newline="\n")
    if hits:
        redactions.append({
            "path": dst.as_posix(),
            "hits": hits,
        })
    return True


def make_case(cell_dir: Path, case_dir: Path, case_id: str,
              task: dict) -> dict:
    delivery = cell_dir / "delivery"
    answer_dir = case_dir / "answer"
    answer_dir.mkdir(parents=True)
    redactions: list[dict] = []
    copied: list[str] = []
    report_source = choose_report(delivery) if delivery.is_dir() else None
    excluded_roots: set[Path] = set()
    if delivery.is_dir():
        for gate_name in (
            "research-gate.json", "bootstrap-receipt.json",
            "host-activation.json", "host-completion.json",
        ):
            for gate in delivery.rglob(gate_name):
                if gate.parent != delivery:
                    excluded_roots.add(gate.parent)
    if delivery.is_dir():
        for src in sorted(delivery.rglob("*")):
            if not src.is_file():
                continue
            rel = src.relative_to(delivery)
            if any(part.startswith(".") for part in rel.parts):
                continue
            low_name = src.name.casefold()
            if low_name in FORBIDDEN_ARTIFACTS or "ckrs" in low_name:
                continue
            if any(root == src or root in src.parents for root in excluded_roots):
                continue
            if report_source is not None and src.resolve() == report_source.resolve():
                continue
            dst = answer_dir / rel
            if copy_text(src, dst, redactions):
                copied.append("answer/" + rel.as_posix())
    # Always expose the canonical report at a neutral top-level path.
    if report_source is not None and report_source.is_file():
        copy_text(report_source, case_dir / "report.md", redactions)
    last = cell_dir / "last-message.txt"
    if last.is_file():
        copy_text(last, case_dir / "final_message.txt", redactions)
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
    return {
        "copied": copied,
        "report_present": (case_dir / "report.md").is_file(),
        "final_message_present": (case_dir / "final_message.txt").is_file(),
        "redactions": redactions,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path, required=True)
    args = parser.parse_args(argv)
    judge_root = args.out_root / "judge_input"
    if judge_root.exists():
        raise SystemExit(f"judge_input already exists: {judge_root}")
    tasks_doc = read_json(PROTOCOL / "tasks.json")
    rubric = read_json(PROTOCOL / "rubric.json")
    tasks_by_id = {t["task_id"]: t for t in tasks_doc["tasks"]}
    tasks_doc["tasks"]  # validate

    rows = []
    mapping = read_json(args.out_root / "control" / "mapping.json")
    for cell_id, info in mapping.items():
        if info["task_id"] not in tasks_by_id:
            continue
        rows.append({
            "task_id": info["task_id"],
            "arm": info["arm"],
            "repeat": info["repeat"],
            "cell_id": cell_id,
            "out_root": args.out_root,
        })
    expected = len(tasks_by_id) * len(ARMS)
    if len(rows) != expected:
        raise SystemExit(f"expected {expected} cells, found {len(rows)}")
    rng = random.Random(secrets.randbits(64))
    rng.shuffle(rows)

    neutral_rubric = dict(rubric)
    neutral_rubric["kind"] = "ResearchQualityRubric"

    control = judge_root / "control"
    control.mkdir(parents=True)
    case_mapping = {}
    manifest_cases = []
    task_index: dict[str, list[str]] = {tid: [] for tid in tasks_by_id}
    first_judge = judge_root / "j1"
    first_judge.mkdir()
    for idx, row in enumerate(rows, start=1):
        case_id = f"CASE-{idx:02d}"
        case_mapping[case_id] = {
            "task_id": row["task_id"],
            "arm": row["arm"],
            "repeat": row["repeat"],
            "cell_id": row["cell_id"],
            "out_root_ref": row["out_root"].relative_to(args.out_root).as_posix(),
        }
        task_index[row["task_id"]].append(case_id)
        cell_dir = row["out_root"] / "cells" / row["cell_id"]
        info = make_case(
            cell_dir, first_judge / case_id, case_id,
            tasks_by_id[row["task_id"]],
        )
        manifest_cases.append({"case_id": case_id, **info})

    write_json(first_judge / "rubric.json", neutral_rubric)
    write_json(first_judge / "TASK_INDEX.json", {
        "schema_version": 1,
        "tasks": {tid: sorted(v) for tid, v in sorted(task_index.items())},
    })
    readme = (
        "你是獨立盲評者。只可讀取本目錄內的檔案；不得讀取、搜尋或列舉"
        "目錄外任何檔案、歷史、對話、git 或外部網路，亦不得修改檔案。\n"
        f"本目錄含 {len(rows)} 個中性案例（CASE-01..CASE-{len(rows):02d}），"
        f"分屬 {len(tasks_by_id)} 個 task_id；分組見 TASK_INDEX.json，"
        "每個 task_id 恰有 3 案。\n"
        "每案 answer/ 是交付檔案；report.md 若存在是主報告；"
        "final_message.txt 是最終訊息。方法敘述若出現 [REDACTED] 係"
        "中性化處理，只評實質研究內容，不猜測、不因自稱使用任何工具而加減分。\n"
        "使用 rubric.json 的 8 個維度（0-4 整數）逐一評分每個 CASE；"
        "依 CASE.json 的 required_points、critical_errors 與 rubric_notes "
        "判斷正確性、規範強度、覆蓋、引用與可取用性。\n"
        "請遵循 rubric 的 scoring_calibration：4 只給近乎無可挑剔者；"
        "完整正確但仍有一般深度限制通常為 3；勿因篇幅或格式給高分。\n"
        "每案列出 required_points_covered（只可填該 CASE 的 point_id）、"
        "critical_errors 整數、critical_error_notes、strengths、weaknesses。\n"
        f"全部評完後，對每个 task_id 從其 3 案中選 preferred_case "
        "（CASE id 或 tie）並寫 reason。\n"
        "只回傳一個有效 JSON 物件，不要 markdown code fence，不要前後說明；"
        "schema 見 rubric.json 的 judge_output_schema，cases 必須含全部 "
        f"{len(rows)} 案，task_preferences 必須含全部 {len(tasks_by_id)} 個 task_id。\n"
    )
    (first_judge / "README.txt").write_text(readme, encoding="utf-8", newline="\n")

    second_judge = judge_root / "j2"
    shutil.copytree(first_judge, second_judge)
    write_json(control / "rfc_mapping.json", {
        "schema_version": 1,
        "kind": "ThreeArmBlindMapping",
        "cases": case_mapping,
        "task_index": {k: sorted(v) for k, v in sorted(task_index.items())},
    })
    write_json(control / "blind-manifest.json", {
        "schema_version": 1,
        "kind": "ThreeArmBlindManifest",
        "cases": manifest_cases,
    })
    for judge in ("j1", "j2"):
        root = judge_root / judge
        audit_path = control / f"blind-audit-{judge}.json"
        proc = subprocess.run(
            [sys.executable, "-B", str(PROTOCOL / "blind_audit.py"),
             "audit", "--judge-root", str(root), "--out", str(audit_path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            print(proc.stdout, file=sys.stderr)
        print(judge, "blind audit rc", proc.returncode)
    print("prepared", len(rows), "cases at", judge_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
