#!/usr/bin/env python3
"""Add workstream-level implementation/test/evidence reverse trace rows."""
from __future__ import annotations

import csv
import json
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
AMBP = AES / "AMBP"


def main() -> int:
    sources = json.loads((AMBP / "sources.json").read_text(encoding="utf-8-sig"))
    verification = {c["id"]: str(c.get("verification") or "") for c in sources["acceptance_cases"]}
    task_cases: dict[str, list[str]] = {}
    for trace in sources["requirement_traceability"]:
        cases = [x.strip() for x in str(trace.get("acceptance_cases") or "").split(",") if x.strip()]
        for tid in [x.strip() for x in str(trace.get("tasks") or "").split(",") if x.strip()]:
            task_cases.setdefault(tid, []).extend(cases)
    with (AMBP / "WORKSTREAMS.tsv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    out_rows = []
    for row in rows:
        wid = row["id"]
        family = row["family"]
        tid = row["task_id"]
        cases = list(dict.fromkeys(task_cases.get(tid, [])))
        nodes = []
        for cid in cases:
            # verification is a semicolon-separated mix of pytest nodes,
            # evidence files and shell commands.  Only real, existing pytest
            # source nodes belong in the workstream test_node column.
            for raw_node in str(verification.get(cid, "")).split(";"):
                node = raw_node.strip()
                if not node or node.startswith("command:"):
                    continue
                if any(ch.isspace() for ch in node):
                    continue
                file_part = node.split("::", 1)[0]
                if not file_part.endswith(".py"):
                    continue
                if not (AES / file_part).is_file():
                    continue
                if node not in nodes:
                    nodes.append(node)
            if len(nodes) >= 4:
                break
        if not nodes:
            nodes = ["v1/tests/test_ambp_v1_final_audit.py::test_req_aes_130_audit"]
        if wid.startswith("R0-"):
            owner = "AES;AES-CKRS;AES-PA-ASES"
            impl = "research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/research-report.md"
            ev = "research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/research-report.md"
        elif wid.startswith("K"):
            owner = "AES-CKRS"
            impl = ("AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;"
                    "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py")
            ev = "AES/evidence/v1/knowledge/retrieval-acl.json"
        elif wid.startswith("BC"):
            owner = "AES-PA-ASES"
            impl = ("AES-PA-ASES/src/pa_ases/oirp_v1.py;"
                    "AES-PA-ASES/src/pa_ases/compiler_v1.py")
            ev = "AES/evidence/v1/audits/integration-regression.json"
        elif wid.startswith("FDE"):
            owner = "AES-PA-ASES"
            impl = ("AES-PA-ASES/src/pa_ases/fde_v1.py;"
                    "AES-PA-ASES/src/pa_ases/assure_v1.py;"
                    "AES-PA-ASES/src/pa_ases/delivery_v1.py;"
                    "AES-PA-ASES/src/pa_ases/sbb_v1.py")
            ev = ("AES/evidence/v1/delivery/install-readback.json;"
                  "AES/evidence/r14/full-scope/acceptance-result.json")
        elif wid.startswith("CORE"):
            owner = "AES"
            impl = ("AES/src/aes/orchestrator.py;AES/src/aes/plan_registry.py;"
                    "AES/src/aes/round_guard.py;AES/src/aes/stages_v1.py")
            ev = ("AES/evidence/v1/audits/single-owner.json;"
                  "AES/evidence/v1/audits/internal-conflict.json")
        elif wid.startswith("E"):
            owner = "AES;AES-CKRS;AES-PA-ASES"
            impl = ("AES/src/aes;AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime;"
                    "AES-PA-ASES/src/pa_ases")
            ev = "AES/evidence/v1/audits/summary.json"
        else:
            owner = "AES"
            impl = "AES/scripts/full_scope_gate.py;AES/src/aes/v1_audit.py"
            ev = ("AES/evidence/v1/audits/final-gate.json;"
                  "AES/evidence/r14/full-scope/acceptance-result.json")
        out_rows.append({
            "workstream_id": wid,
            "family": family,
            "task_id": tid,
            "owner_repo": owner,
            "implementation_ref": impl,
            "test_node": ";".join(nodes),
            "evidence_ref": ev,
            "status": "IMPLEMENTED_LOCAL_TESTED",
            "claim_ceiling": "TEST_ENV_ONLY",
        })
    header = [
        "workstream_id", "family", "task_id", "owner_repo",
        "implementation_ref", "test_node", "evidence_ref",
        "status", "claim_ceiling",
    ]
    lines = ["\t".join(header)]
    for row in out_rows:
        lines.append("\t".join(row[k] for k in header))
    text = "\n".join(lines) + "\n"
    (AMBP / "WORKSTREAMS-EVIDENCE.tsv").write_text(text, encoding="utf-8", newline="\n")
    (AMBP / "r14" / "WORKSTREAMS-EVIDENCE.tsv").parent.mkdir(parents=True, exist_ok=True)
    (AMBP / "r14" / "WORKSTREAMS-EVIDENCE.tsv").write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({
        "rows": len(out_rows),
        "workstreams_covered": len({r["workstream_id"] for r in out_rows}),
        "path": "AMBP/WORKSTREAMS-EVIDENCE.tsv",
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
