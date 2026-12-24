"""Render human-readable additive OpenSpec candidate from T02 machine specs."""

from __future__ import annotations

import csv
import json
from pathlib import Path

BASE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24")
LANE = BASE / "lanes/ambp-spec"
OUT = BASE / "handoff/ambp-r15/openspec/changes/inner-chain-closure"


def rows(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> int:
    reqs = json.loads((LANE / "additive-requirements.json").read_text(encoding="utf-8"))
    tasks = rows(LANE / "dag-additive.tsv")
    acs = rows(LANE / "acceptance-additive.tsv")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "proposal.md").write_text(
        "# Change: inner-chain closure remediation (r15 additive)\n\n"
        "- Base: AES AMBP r14 `2026.12.23-r14` / bundle `3bfb9bf0…`.\n"
        "- Additive only: retain all 130 REQ / 208 DAG / 228 AC; add 16 REQ / 17 tasks / 48 AC.\n"
        "- Authority: `OWNER-AUTHORIZATION-DRAFT` becomes valid only after Owner signs the r15 authorization and the candidate `authorization_ref` is updated and recompiled.\n"
        "- Scope: close PA runtime packaging, deterministic resolver/cache, CKRS/PA production consumption, installed-only E2E, exclusive AMBP ownership, CR/mirror/governance, child remote provenance, documentation, anti-regression and release-gate substance proof.\n"
        "- Non-goals: no fourth plugin/runtime/scheduler; no modification of historical tags, ZIPs or frozen receipts; no automatic release without separate release grant.\n",
        encoding="utf-8",
    )
    spec_lines = [
        "# r15 inner-chain closure — additive specification",
        "",
        "Normative additive deltas:",
        "",
    ]
    for r in reqs["requirements"]:
        spec_lines += [f"## {r['id']} ({r['priority']})", "", r["text"], ""]
    spec_lines += ["## Additive acceptance criteria", ""]
    for a in acs:
        spec_lines += [f"- **{a['id']}** ({a['kind']}, {a['requirement']}): {a['expected']}"]
    spec_lines += ["", "## Verification bindings", ""]
    for a in acs:
        spec_lines.append(f"- {a['id']}: `{a['verification']}`")
    (OUT / "spec.md").write_text("\n".join(spec_lines) + "\n", encoding="utf-8")
    task_lines = [
        "# r15 additive tasks",
        "",
    ]
    for t in tasks:
        task_lines += [
            f"## {t['task_id']} — {t['owner']}",
            "",
            f"- depends_on: `{t['depends_on']}`",
            f"- write_scope: `{t['write_scope']}`",
            f"- expected: {t['expected']}",
            f"- acceptance: `{t['acceptance']}`",
            f"- rollback: {t['rollback']}",
            "",
        ]
    (OUT / "tasks.md").write_text("\n".join(task_lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "reqs": len(reqs["requirements"]), "tasks": len(tasks), "acs": len(acs)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
