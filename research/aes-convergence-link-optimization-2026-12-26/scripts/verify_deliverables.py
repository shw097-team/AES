#!/usr/bin/env python3
"""Self-check and secret scan for the AES convergence research run.

Only writes evidence/verification/* inside this run directory.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
OUT = RUN / "evidence" / "verification"
OUT.mkdir(parents=True, exist_ok=True)

REQUIRED = [
    "GOAL.md", "PLAN.md", "TASKS.md", "research-report.md", "brief.json", "jit-state.json",
    "report-audit.json", "control/dag.json", "control/authorized-scope.json",
    "deliverables/RCA_MATRIX.json", "deliverables/RCA.md", "deliverables/TRIANGULATION.md",
    "deliverables/ARCHITECTURE_CONTRACT.md", "deliverables/UPGRADE_BACKLOG.json",
    "deliverables/ROADMAP.md", "deliverables/EXECUTION_DAG.json", "deliverables/OWNER_DECISIONS.md",
    "deliverables/SOURCES.json", "deliverables/JIT_CONVERGENCE_ADDENDUM.md", "deliverables/JIT_SOURCES.json",
    "lanes/L1-session/REPORT.md", "lanes/L1-session/metrics.json",
    "lanes/L2-codebase/REPORT.md", "lanes/L2-codebase/source_map.json",
    "lanes/L3-audit-recheck/REPORT.md", "lanes/L3-audit-recheck/claim_audit.json",
    "lanes/L4-external/REPORT.md", "lanes/L4-external/sources.json",
    "lanes/J1-dynamic-harness/REPORT.md", "lanes/J1-dynamic-harness/sources.json",
    "lanes/J2-runtime-feedback/REPORT.md", "lanes/J2-runtime-feedback/sources.json",
    "lanes/J3-stopping-rules/REPORT.md", "lanes/J3-stopping-rules/sources.json",
    "lanes/J4-local-gap/REPORT.md", "lanes/J4-local-gap/gap_map.json",
    "scripts/convergence_harness.py", "scripts/test_convergence_harness.py",
    "evidence/harness/receipt.json", "evidence/toolchain/toolchain-and-snapshot.json",
    "evidence/toolchain/loop-audit.json", "evidence/report-corpus/MANIFEST.json",
]

errors: list[str] = []
warnings: list[str] = []
for rel in REQUIRED:
    if not (RUN / rel).is_file():
        errors.append(f"MISSING:{rel}")

json_files = []
for base in (RUN, RUN / "deliverables", RUN / "lanes", RUN / "control", RUN / "evidence"):
    for p in base.rglob("*.json"):
        if "report-corpus" in p.parts:
            continue
        json_files.append(p)
json_files = sorted(set(json_files))
json_bad = []
for p in json_files:
    try:
        json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        json_bad.append({"path": str(p.relative_to(RUN)), "error": str(exc)})
if json_bad:
    errors.append(f"JSON_INVALID:{len(json_bad)}")

backlog = json.loads((RUN / "deliverables/UPGRADE_BACKLOG.json").read_text(encoding="utf-8"))
wps = backlog["work_packages"]
ids = {w["id"] for w in wps}
bad_deps = [(w["id"], d) for w in wps for d in w["depends_on"] if d not in ids]
if bad_deps:
    errors.append(f"BACKLOG_BAD_DEPS:{bad_deps}")

graph = {w["id"]: list(w["depends_on"]) for w in wps}
state: dict[str, int] = {}
cycle = []
def visit(n: str) -> None:
    if state.get(n) == 1:
        cycle.append(n)
        return
    if state.get(n) == 2:
        return
    state[n] = 1
    for m in graph[n]:
        visit(m)
    state[n] = 2
for n in graph:
    visit(n)
if cycle:
    errors.append(f"BACKLOG_CYCLE:{cycle}")

for w in wps:
    for field in ("title", "priority", "size", "risk", "summary", "invariants", "acceptance", "metrics", "rollback"):
        if not w.get(field):
            errors.append(f"WP_FIELD_MISSING:{w.get('id')}:{field}")
    if w["status"] != "PROPOSED_NOT_IMPLEMENTED":
        errors.append(f"WP_STATUS_INVALID:{w['id']}")

jit_ids = {"WP-JH-01", "WP-JF-01", "WP-JS-01"}
if not jit_ids.issubset(ids):
    errors.append("JIT_WPS_MISSING")
jit_map = backlog.get("jit_addendum", {}).get("g_mapping", {})
if set(jit_map) != jit_ids:
    errors.append("JIT_G_MAPPING_INCOMPLETE")
for wid in jit_ids:
    allowed_g = {"G0", "G1", "G2", "G3", "G4"}
    if not jit_map.get(wid) or not set(jit_map[wid]).issubset(allowed_g):
        errors.append(f"JIT_G_MAPPING_INVALID:{wid}")
boundary = backlog.get("execution_boundary", {})
for key in ("research_stop_after_delivery", "no_auto_construction", "no_new_runtime_or_scheduler"):
    if boundary.get(key) is not True:
        errors.append(f"EXECUTION_BOUNDARY_MISSING:{key}")

dag = json.loads((RUN / "deliverables/EXECUTION_DAG.json").read_text(encoding="utf-8"))
edges = {(e["from"], e["to"]) for e in dag.get("edges", [])}
cp = dag.get("critical_path", [])
if not cp or any((a, b) not in edges for a, b in zip(cp, cp[1:])):
    errors.append("DAG_CRITICAL_PATH_NON_EDGE")
seq5 = dag.get("next_decision_sequence", [])
pos5 = {x: i for i, x in enumerate(seq5)}
for w in wps:
    if w["id"] in pos5:
        for dep in w["depends_on"]:
            if dep in pos5 and pos5[dep] > pos5[w["id"]]:
                errors.append(f"DAG_SEQUENCE_VIOLATION:{dep}->{w['id']}")
g0 = next((n for n in dag.get("nodes", []) if n["id"] == "GATE-G0"), {})
if not g0.get("depends_on"):
    errors.append("GATE_G0_NO_INBOUND")

owner_wps = {w["id"] for w in wps if w["owner_decision_required"]}
owner_text = (RUN / "deliverables/OWNER_DECISIONS.md").read_text(encoding="utf-8")
for wid in sorted(owner_wps):
    if wid not in owner_text:
        errors.append(f"OWNER_WP_UNMAPPED:{wid}")

report = (RUN / "research-report.md").read_text(encoding="utf-8")
for token in ("Root Cause", "Recommendation", "Evidence", "Limitations", "TEST_ENV_ONLY"):
    if token not in report:
        errors.append(f"REPORT_TOKEN_MISSING:{token}")

# Secret scan: generic token patterns + exact authorized token comparison in memory.
patterns = {
    "github_pat": re.compile(r"\b(?:ghp|github_pat|gho|ghu|ghs)_[A-Za-z0-9_]{20,}\b"),
    "openai_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "aws_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "bearer_value": re.compile(r"(?i)authorization:\s*bearer\s+[A-Za-z0-9._-]{16,}"),
}
token_path = Path(r"C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt")
exact = token_path.read_text(encoding="utf-8").strip() if token_path.is_file() else ""
secret_findings = []
scanned = 0
skipped_binary = 0
for p in RUN.rglob("*"):
    if not p.is_file():
        continue
    if p.suffix.lower() in {".zip", ".png", ".jpg", ".jpeg", ".pdf", ".exe"}:
        skipped_binary += 1
        continue
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        skipped_binary += 1
        continue
    scanned += 1
    for name, rx in patterns.items():
        if rx.search(text):
            secret_findings.append({"file": str(p.relative_to(RUN)), "pattern": name})
    if exact and exact in text:
        secret_findings.append({"file": str(p.relative_to(RUN)), "pattern": "authorized_github_token_exact"})

if secret_findings:
    errors.append(f"SECRET_FINDINGS:{len(secret_findings)}")

audit = json.loads((RUN / "report-audit.json").read_text(encoding="utf-8"))
if not audit.get("ok"):
    errors.append("REPORT_AUDIT_NOT_OK")

harness = json.loads((RUN / "evidence/harness/receipt.json").read_text(encoding="utf-8"))
if harness.get("exit_code") != 0:
    errors.append("HARNESS_NOT_PASS")

hashes = []
for rel in REQUIRED:
    p = RUN / rel
    if p.is_file():
        data = p.read_bytes()
        hashes.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})

receipt = {
    "schema": "aes.convergence.self_check.v1",
    "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    "ok": not errors,
    "errors": errors,
    "warnings": warnings,
    "required_checked": len(REQUIRED),
    "json_checked": len(json_files),
    "json_invalid": json_bad,
    "work_packages": len(wps),
    "report_audit": {
        "ok": audit.get("ok"), "missing_dimensions": audit.get("missing_dimensions"),
        "distinct_locator_count": audit.get("distinct_locator_count"),
        "source_coverage_ratio": (audit.get("source_inventory") or {}).get("source_coverage_ratio"),
    },
    "harness": {"exit_code": harness.get("exit_code"), "log": harness.get("log")},
    "secret_scan": {
        "scanned": scanned, "skipped_binary": skipped_binary,
        "findings_count": len(secret_findings), "findings": secret_findings,
        "exact_token_available": bool(exact),
    },
    "files": hashes,
    "claim_ceiling": "TEST_ENV_ONLY",
    "limitation": "Structural self-check only; independent semantic review is a separate receipt.",
}
(OUT / "self-check.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"ok": receipt["ok"], "errors": errors, "json_checked": len(json_files),
                  "secret_findings": len(secret_findings), "out": str(OUT / "self-check.json")},
                 ensure_ascii=False))
raise SystemExit(0 if receipt["ok"] else 1)
