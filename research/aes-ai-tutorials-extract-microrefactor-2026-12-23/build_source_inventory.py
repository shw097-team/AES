#!/usr/bin/env python3
"""Build read-only source inventory for AI教程_1208 extraction research."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent
WS = RUN.parents[1]


def add(path: Path, group: str, role: str, out: list[dict]) -> None:
    if not path.is_file():
        return
    data = path.read_bytes()
    try:
        lines = len(data.decode("utf-8-sig", errors="replace").splitlines())
    except Exception:
        lines = None
    out.append({
        "path": path.relative_to(WS).as_posix(), "role": role, "group": group,
        "bytes": len(data), "lines": lines, "sha256": hashlib.sha256(data).hexdigest(),
    })


files: list[dict] = []
tut = WS / "source" / "AI教程_1208"
for p in sorted(tut.glob("AI教程_1208_vol-*.md")):
    add(p, "tutorials", "primary_tutorial_corpus", files)

upgrade = WS / "source" / "AES v1.0.0 全棧全域面微重構升級"
for p in sorted(upgrade.rglob("*.md"), key=lambda x: x.as_posix()):
    add(p, "attachments", "blueprint_or_plan", files)

aes = WS / "AES"
for rel in [
    "AGENTS.md", "README.md", "pyproject.toml", "core/profiles/aes-joint.json",
    "core/AES.lock.json", ".codex/agents/aes_scope_reviewer.toml",
    ".github/workflows/validate.yml", "plugin-dist/aes/plugin.json",
    "plugin-dist/aes/.codex-plugin/plugin.json",
]:
    add(aes / rel, "aes_repo", "current_aes_repo", files)
for p in sorted((aes / "src" / "aes").glob("*.py")):
    add(p, "aes_repo", "current_aes_runtime_source", files)

pa = WS / "AES-PA-ASES"
for rel in [
    "AGENTS.md", "README.md", "pyproject.toml", "QUALIFICATION-STATUS.md",
    "plugin-dist/pa-ases-blueprint-compiler/plugin.json",
    "plugin-dist/pa-ases-fde-stack/plugin.json",
]:
    add(pa / rel, "paases_repo", "current_paases_repo", files)
for p in sorted((pa / "src" / "pa_ases").glob("*.py")):
    add(p, "paases_repo", "current_paases_runtime_source", files)

ck = WS / "AES-CKRS"
for rel in ["AGENTS.md", "README.md", "pyproject.toml", "plugin-dist/ckrs/plugin.json"]:
    add(ck / rel, "ckrs_repo", "current_ckrs_repo", files)

for slug in [
    "aes-v1.0.0-fullstack-microrefactor-2026-12-23",
    "aes-ckrs-microrefactor-2026-12-23",
    "aes-paases-blueprint-compiler-microrefactor-2026-12-23",
    "aes-paases-fde-stack-microrefactor-2026-12-23",
    "aes-command-plan-lanes-microrefactor-2026-12-23",
]:
    base = WS / "research" / slug
    for name in [
        "README.md", "research-report.md", "PLAN.md", "TASKS.md",
        "external-research.md", "evidence-ledger.md", "reverse-audit.md",
    ]:
        add(base / name, slug, "prior_r0_research", files)

main_docs = upgrade / "AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md"
payload = {
    "schema_version": 1,
    "kind": "AiTutorial1208ExtractionSourceInventory",
    "created_at": "2026-12-23T00:00:00+00:00",
    "baseline_commit": "6a11fa9870a674c336712f65616215bf11c6e196",
    "paases_head": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
    "ckrs_head": "1323841667cacc78aa30caf397e5c3415c32b1af",
    "primary_corpus": {
        "root": "source/AI教程_1208",
        "volumes": 10,
        "source_count": 242,
        "bytes": sum(f["bytes"] for f in files if f["group"] == "tutorials"),
        "lines": sum(f["lines"] or 0 for f in files if f["group"] == "tutorials"),
        "entries": [f for f in files if f["group"] == "tutorials"],
    },
    "reference_blueprint": {
        "path": main_docs.relative_to(WS).as_posix(),
        "lines": len(main_docs.read_text(encoding="utf-8").splitlines()),
        "sha256": hashlib.sha256(main_docs.read_bytes()).hexdigest(),
    },
    "files": files,
}
(RUN / "source-inventory.json").write_text(
    json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(f"files={len(files)} tutorial_files={len(payload['primary_corpus']['entries'])} bytes={payload['primary_corpus']['bytes']} lines={payload['primary_corpus']['lines']}")
