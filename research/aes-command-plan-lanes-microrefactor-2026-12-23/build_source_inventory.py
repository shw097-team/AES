#!/usr/bin/env python3
"""Build a deterministic read-only source inventory for this R0 research run."""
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
    out.append(
        {
            "path": path.relative_to(WS).as_posix(),
            "role": role,
            "group": group,
            "bytes": len(data),
            "lines": lines,
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    )


files: list[dict] = []
upgrade = WS / "source" / "AES v1.0.0 全棧全域面微重構升級"
for p in sorted(upgrade.rglob("*"), key=lambda x: x.as_posix()):
    if p.is_file() and p.suffix.lower() == ".md":
        add(p, "attachments", "attached_source_or_plan", files)
tutorials = WS / "source" / "AI教程_1208"
for p in sorted(tutorials.glob("*.md")):
    add(p, "tutorials", "tutorial_support", files)

aes = WS / "AES"
for rel in [
    "AGENTS.md",
    "README.md",
    "pyproject.toml",
    "core/profiles/aes-joint.json",
    "core/AES.lock.json",
    ".codex/agents/aes_scope_reviewer.toml",
    ".github/workflows/validate.yml",
    "plugin-dist/aes/plugin.json",
    "plugin-dist/aes/.codex-plugin/plugin.json",
]:
    add(aes / rel, "aes_repo", "current_aes_repo", files)
for p in sorted((aes / "src" / "aes").glob("*.py")):
    add(p, "aes_repo", "current_aes_runtime_source", files)
for name in [
    "test_orchestration.py",
    "test_round_guard.py",
    "test_vnext_host_native_m2.py",
    "test_vnext_parallel.py",
    "test_vnext_runtime.py",
    "test_vnext_cli.py",
    "test_vnext_research_evidence.py",
    "test_ambp_r12_upgrade.py",
    "test_evidence_acceptance.py",
    "test_cli_and_isolation.py",
]:
    add(aes / "tests" / name, "aes_repo", "current_aes_test", files)

pa = WS / "AES-PA-ASES"
for rel in [
    "AGENTS.md",
    "README.md",
    "pyproject.toml",
    "QUALIFICATION-STATUS.md",
    "TRUST.md",
    "plugin-dist/pa-ases-blueprint-compiler/plugin.json",
    "plugin-dist/pa-ases-fde-stack/plugin.json",
]:
    add(pa / rel, "paases_repo", "current_paases_repo", files)
for p in sorted((pa / "src" / "pa_ases").glob("*.py")):
    add(p, "paases_repo", "current_paases_runtime_source", files)
for name in [
    "test_r2_p8_strict_gate_assure_deliver.py",
    "test_execution_recovery.py",
    "test_effect_intent.py",
    "test_gate_trust_root.py",
    "test_deliver_recovery.py",
    "test_reconcile.py",
    "test_rca.py",
]:
    add(pa / "tests" / name, "paases_tests", "current_paases_test", files)

for slug in [
    "aes-v1.0.0-fullstack-microrefactor-2026-12-23",
    "aes-ckrs-microrefactor-2026-12-23",
    "aes-paases-blueprint-compiler-microrefactor-2026-12-23",
    "aes-paases-fde-stack-microrefactor-2026-12-23",
]:
    base = WS / "research" / slug
    for name in [
        "README.md",
        "research-report.md",
        "PLAN.md",
        "TASKS.md",
        "external-research.md",
        "fde-plan-dag.json",
        "bc-plan-dag.json",
        "research-dag.json",
        "evidence-ledger.md",
        "reverse-audit.md",
    ]:
        add(base / name, slug, "prior_r0_research", files)

main_plan = upgrade / "研究計劃" / "指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md"
payload = {
    "schema_version": 1,
    "kind": "AesCommandPlanReviewLanesResearchSourceInventory",
    "created_at": "2026-12-23T00:00:00+00:00",
    "baseline_commit": "6a11fa9870a674c336712f65616215bf11c6e196",
    "paases_head": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
    "ckrs_head": "1323841667cacc78aa30caf397e5c3415c32b1af",
    "main_plan": {
        "path": main_plan.relative_to(WS).as_posix(),
        "lines": len(main_plan.read_text(encoding="utf-8").splitlines()),
        "sha256": hashlib.sha256(main_plan.read_bytes()).hexdigest(),
    },
    "files": files,
}
(RUN / "source-inventory.json").write_text(
    json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
)
print(f"inventoried={len(files)} main_plan_sha={payload['main_plan']['sha256']}")
