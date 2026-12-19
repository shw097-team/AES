from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path


ROOT = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\ckrs-v05-upgrade-2026.12.19"
)
PRODUCT = ROOT / "product"
RESEARCH = (
    PRODUCT / "research" / "v0.5.0-outcome-closure-2026.12.19"
)
PROTOCOL = RESEARCH / "ab_rfc_pilot_2026-12-19"
RUN_ID = os.environ.get("CKRS_RFC_RUN_ID", "r3")
RUN_ROOT = ROOT / f"ab_rfc_pilot_2026-12-19_{RUN_ID}"
RESULTS = PROTOCOL / "results"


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


def main() -> None:
    if RESULTS.exists():
        raise SystemExit(f"results directory already exists: {RESULTS}")
    result = read_json(RUN_ROOT / "result.json")
    tasks_doc = read_json(PROTOCOL / "tasks.json")
    task_ids = [t["task_id"] for t in tasks_doc["tasks"]]
    RESULTS.mkdir(parents=True)

    for name in (
        "AB_RESULT.md", "result.json", "run-meta.json",
        "usage-audit.json", "blind-manifest.json",
    ):
        src = RUN_ROOT / name
        if src.is_file():
            shutil.copyfile(src, RESULTS / name)

    telemetry_dir = RESULTS / "telemetry"
    telemetry_dir.mkdir()
    preflight_dir = RESULTS / "preflight"
    preflight_dir.mkdir()
    for task_id in task_ids:
        src_summary = RUN_ROOT / "tasks" / task_id / "out" / "summary.json"
        shutil.copyfile(src_summary, telemetry_dir / f"{task_id}-summary.json")
        src_preflight = (
            RUN_ROOT / "preflight" / task_id / "control" / "preflight.json")
        shutil.copyfile(
            src_preflight, preflight_dir / f"{task_id}-preflight.json")
    runtime_probe = (
        RUN_ROOT / "preflight" / "runtime_probe" / "runtime-probe.json")
    if runtime_probe.is_file():
        shutil.copyfile(runtime_probe, preflight_dir / "runtime-probe.json")

    controls = RESULTS / "control"
    controls.mkdir()
    shutil.copyfile(
        RUN_ROOT / "control" / "rfc_mapping.json",
        controls / "rfc_mapping.json")
    shutil.copyfile(
        PROTOCOL / "protocol-manifest.json",
        RESULTS / "protocol-manifest.json")

    judges_dir = RESULTS / "judges"
    judges_dir.mkdir()
    for label in ("j1", "j2"):
        shutil.copyfile(
            RUN_ROOT / "judges" / f"{label}_result.json",
            judges_dir / f"{label}_result.json")

    reports_dir = RESULTS / "reports"
    reports_dir.mkdir()
    specs_dir = RESULTS / "case-specs"
    specs_dir.mkdir()
    for case_dir in sorted((RUN_ROOT / "judge_input" / "j1").glob("CASE-*")):
        case_id = case_dir.name
        report = case_dir / "report.md"
        final_message = case_dir / "final_message.txt"
        if report.is_file():
            shutil.copyfile(report, reports_dir / f"{case_id}.md")
        elif final_message.is_file():
            shutil.copyfile(final_message, reports_dir / f"{case_id}.md")
        if final_message.is_file():
            shutil.copyfile(
                final_message, reports_dir / f"final_message_{case_id}.txt")
        case_json = case_dir / "CASE.json"
        if case_json.is_file():
            shutil.copyfile(case_json, specs_dir / f"{case_id}.json")

    write_json(RESULTS / "telemetry-summary.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotTelemetrySummary",
        "run_id": RUN_ID,
        "verdict": result.get("verdict"),
        "telemetry": result.get("telemetry"),
        "gates": result.get("gates"),
    })

    files = []
    for path in sorted(RESULTS.rglob("*")):
        if path.is_file() and path.name != "archive-manifest.json":
            rel = path.relative_to(RESULTS).as_posix()
            files.append({
                "path": rel,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            })
    write_json(RESULTS / "archive-manifest.json", {
        "schema_version": 1,
        "kind": "RFCDevPilotArchiveManifest",
        "archived_at": datetime.now().astimezone().isoformat(),
        "run_id": RUN_ID,
        "product_commit": result.get("run_meta", {}).get("product_commit"),
        "verdict": result.get("verdict"),
        "file_count": len(files),
        "files": files,
    })
    print("archived", len(files), "files to", RESULTS)


if __name__ == "__main__":
    main()
