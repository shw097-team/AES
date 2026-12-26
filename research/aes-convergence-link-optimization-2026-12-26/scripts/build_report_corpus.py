#!/usr/bin/env python3
"""Copy only the human-review sources cited by the canonical report into a
bounded corpus so CKRS report-audit can run strict coverage honestly."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
WORKSPACE = RUN.parents[1]
REPORT = RUN / "research-report.md"
CORPUS = RUN / "evidence" / "report-corpus"

EXPLICIT = [
    "AES/AGENTS.md", "AES/HANDOFF.md", "AES/README.md", "AES/CLOSEOUT.md",
    "AES/src/aes/plan_registry.py", "AES/src/aes/full_scope.py",
    "AES/src/aes/research_adapter.py", "AES/src/aes/orchestrator.py",
    "AES/src/aes/cli.py", "AES/src/aes/evidence.py",
    "AES/src/aes/governance_v1.py", "AES/src/aes/host_adapter.py",
    "AES/src/aes/orchestration.py", "AES/src/aes/binding_v1.py",
    "AES/src/aes/jit_v1.py", "AES/src/aes/release_gate_r16.py",
    "AES/src/aes/__init__.py", "AES/src/aes/knowledge_v1.py",
    "AES/src/aes/loop_audit.py", "AES/src/aes/intent_audit_v1.py",
    "AES/src/aes/ckrs_v050_bridge.py",
    "AES/scripts/full_scope_gate.py", "AES/scripts/release_gate_r16.py",
    "AES/scripts/build_gpt_release.py",
    "AES/.github/workflows/validate.yml", "AES/pyproject.toml",
    "AES/v1/tests/test_req_116_positive.py",
    "AES/v1/tests/test_req_121_positive.py",
    "AES/AMBP/r20/validation/validate_r20.py",
    "AES/AMBP/r20/validation/validate_r20_negative.py",
    "AES/AMBP/r20/evidence/R20-GAP-REGISTER.json",
    "AES/evidence/r20/full-scope/acceptance-result.json",
    "AES/evidence/r20/full-scope/fsar-review.json",
    "AES/evidence/r20/full-scope/snapshot-MANIFEST.json",
    "AES/evidence/r20/tests/pytest-aes-full.txt",
    "AES/evidence/r20/tests/pytest-aes-full.receipt.json",
    "AES/evidence/r20/security/secret-scan.json",
]

text = REPORT.read_text(encoding="utf-8")
token_re = re.compile(
    r"(?<![A-Za-z0-9_./-])([A-Za-z0-9_.\-\u4e00-\u9fff/]+\.(?:md|py|json|toml|yml|yaml|txt))(?::\d+(?:-\d+)?)?"
)
found: set[str] = set(EXPLICIT)
for m in token_re.finditer(text):
    raw = m.group(1).replace("\\", "/").lstrip("./")
    if ("evidence/report-corpus" in raw
            or raw.startswith("research/aes-convergence-link-optimization-2026-12-26/")):
        continue
    p = WORKSPACE / raw
    if p.is_file():
        found.add(raw)
    else:
        # Lane files are named without the full prefix in prose.
        for base in (RUN, RUN / "deliverables", RUN / "lanes"):
            for cand in base.rglob(Path(raw).name):
                if cand.is_file() and cand.suffix == Path(raw).suffix:
                    crel = cand.relative_to(WORKSPACE).as_posix()
                    if ("evidence/report-corpus" not in crel
                            and not crel.startswith("research/aes-convergence-link-optimization-2026-12-26/")):
                        found.add(crel)
                    break

if CORPUS.exists():
    shutil.rmtree(CORPUS)
CORPUS.mkdir(parents=True)
rows = []
for rel in sorted(found):
    if ("evidence/report-corpus" in Path(rel).as_posix()
            or Path(rel).as_posix().startswith("research/aes-convergence-link-optimization-2026-12-26/")):
        continue
    src = WORKSPACE / rel
    if not src.is_file():
        continue
    dst = CORPUS / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    data = dst.read_bytes()
    rows.append({"source": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})

(CORPUS / "MANIFEST.json").write_text(
    json.dumps({"schema":"aes.report_corpus.v1","files":rows,"count":len(rows)},
               ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(f"copied {len(rows)} cited source files")
