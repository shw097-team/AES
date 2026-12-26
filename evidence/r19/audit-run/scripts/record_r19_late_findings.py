#!/usr/bin/env python3
from __future__ import annotations
import json
from pathlib import Path

A = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES")
R = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-v1.1.0-fullstack-audit-2026-12-26")
gp = A / "AMBP/r19/evidence/R19-GAP-REGISTER.json"
g = json.loads(gp.read_text(encoding="utf-8"))
new = [
    {"id": "R19-01", "status": "REMEDIATED",
     "summary": "r19 full-scope finalize retained r14 pins and whole-file oracle test nodes; r19 execution path and 87 exact function-node oracle cases now validated"},
    {"id": "R19-02", "status": "REMEDIATED",
     "summary": "Windows MAX_PATH failure extracting nested installed-E2E evidence; extended-length path extraction applied in test support and installed E2E script"},
    {"id": "R19-03", "status": "REMEDIATED",
     "summary": "readback verifier rejected honest evidence-only post-release commits; now accepts only evidence/manifest descendants and rejects any source/test drift"},
]
new_ids = {x["id"] for x in new}
g["findings"] = new + [x for x in g["findings"] if x.get("id") not in new_ids]
gp.write_text(json.dumps(g, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
              encoding="utf-8", newline="\n")

rp = A / "AMBP/r19/evidence/R19-AUDIT-REPORT.md"
t = rp.read_text(encoding="utf-8")
if "R19-01:" not in t:
    insert = ("- R19-01: r19 full-scope finalize retained r14 pins and whole-file oracle "
              "test nodes — REMEDIATED\n"
              "- R19-02: Windows MAX_PATH extraction of nested installed-E2E evidence — REMEDIATED\n"
              "- R19-03: readback verifier evidence-only post-release commits — REMEDIATED\n")
    t = t.replace("- L1-01:", insert + "- L1-01:", 1)
    rp.write_text(t, encoding="utf-8", newline="\n")

fp = R / "evidence/FINDINGS.json"
f = json.loads(fp.read_text(encoding="utf-8"))
existing = {x.get("id") for x in f["findings"]}
add = [
    {"id": "R19-01", "severity": "P0",
     "summary": "r19 finalize path still used r14-only pins/source layout and r17 whole-file oracle nodes",
     "remediation": "r19 full_scope execution branch, explicit r19 baseline pins, exact 87 function-node oracle selectors",
     "status": "FIXED_PENDING_FINAL_REGRESSION"},
    {"id": "R19-02", "severity": "P1",
     "summary": "installed-only E2E extraction failed on Windows MAX_PATH nested evidence members",
     "remediation": "extended-length path prefix for extraction writes in test support and installed E2E script",
     "status": "FIXED_PENDING_FINAL_REGRESSION"},
    {"id": "R19-03", "severity": "P1",
     "summary": "readback verifier could not accept honest evidence-only follow-up commits while still rejecting drift",
     "remediation": "ancestor+diff check restricted to evidence/ and DELIVERY-MANIFEST.json plus regression test",
     "status": "FIXED_PENDING_FINAL_REGRESSION"},
]
for x in add:
    if x["id"] not in existing:
        f["findings"].append(x)
f["finding_count"] = len(f["findings"])
fp.write_text(json.dumps(f, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

rca = R / "RCA-REPORT.md"
t = rca.read_text(encoding="utf-8")
if "## 6. Late-freeze loop findings" not in t:
    t += (
        "\n## 6. Late-freeze loop findings\n\n"
        "- **R19-01:** full-scope run passed under file-level r17 oracle nodes, but r19 "
        "finalize still used r14 pins and the 87-case oracle was weaker than the per-case "
        "source verification nodes. Fixed by strengthening all 87 r19 oracle nodes to exact "
        "pytest functions, adding the r19 execution validation branch/baseline pins, and "
        "rerunning the full-scope ledger.\n"
        "- **R19-02:** installed-only E2E nested historical evidence paths exceeded Windows "
        "MAX_PATH under sandbox temp roots. Fixed with extended-length extraction paths in "
        "test support and installed E2E.\n"
        "- **R19-03:** readback verifier now accepts only evidence/manifest commits after the "
        "tagged release commit and rejects any code/test/AMBP/release drift.\n"
    )
    rca.write_text(t, encoding="utf-8", newline="\n")
print("updated", len(g["findings"]), f["finding_count"])
