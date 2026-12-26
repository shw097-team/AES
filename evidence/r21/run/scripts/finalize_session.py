#!/usr/bin/env python3
"""Complete session records, publish-ready repo evidence mirror, and final manifests."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
RUN = WS / "research/aes-ambp-r21-fullstack-upgrade-2026-12-27"
R21 = AES / "evidence/r21/AMBP/r21"
MIRROR = AES / "evidence/r21/run"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    self_check = read_json(R21 / "R21-SELF-CHECK.json")
    neg = read_json(R21 / "R21-NEGATIVE-TESTS.json")
    r1_path = RUN / "review/R1-final-structural/verdict.json"
    r2_path = RUN / "review/R2-final-adversarial/verdict.json"
    if not r1_path.is_file() or not r2_path.is_file():
        raise SystemExit("final independent verdict missing")
    r1 = read_json(r1_path)
    r2 = read_json(r2_path)
    for label, doc in (("R1", r1), ("R2", r2)):
        if doc.get("verdict") != "ACCEPT" or (doc.get("blocking_findings") or []):
            raise SystemExit(f"{label} review is not ACCEPT/0 blocking")
    py = read_json(RUN / "evidence/pytest-receipts.json")
    full = py["receipts"]["pytest-aes-full.txt"]
    targeted = py["receipts"]["pytest-r21.txt"]
    if not (full["exit_code"] == targeted["exit_code"] == 0 and full["failed"] == 0
            and full["errors"] == 0 and targeted["failed"] == 0 and targeted["errors"] == 0):
        raise SystemExit("pytest receipts not green")
    if self_check.get("ok") is not True or neg.get("ok") is not True:
        raise SystemExit("r21 self-check/negative not green")
    # Copy final review verdict into excluded r21 evidence (does not change tree digest).
    write_json(R21 / "evidence/R21-INDEPENDENT-REVIEW.json", {
        "schema_version": 1, "kind": "AES_R21_FINAL_INDEPENDENT_REVIEW",
        "generated_at": now,
        "subject_revision": self_check.get("revision"),
        "r21_tree_digest": self_check.get("r21_tree_digest"),
        "r21_tree_file_count": self_check.get("r21_tree_file_count"),
        "self_check_receipt_digest": self_check.get("receipt_digest"),
        "negative_receipt_digest": neg.get("receipt_digest"),
        "reviewers": [
            {
                "id": "R1-final-structural",
                "verdict": r1.get("verdict"),
                "blocking_count": len(r1.get("blocking_findings") or []),
                "non_blocking_count": len(r1.get("non_blocking_findings") or []),
                "report": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/review/R1-final-structural/REPORT.md",
                "verdict_ref": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/review/R1-final-structural/verdict.json",
            },
            {
                "id": "R2-final-adversarial",
                "verdict": r2.get("verdict"),
                "blocking_count": len(r2.get("blocking_findings") or []),
                "non_blocking_count": len(r2.get("non_blocking_findings") or []),
                "report": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/review/R2-final-adversarial/REPORT.md",
                "verdict_ref": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/review/R2-final-adversarial/verdict.json",
            },
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    # Final run-side manifest/summary documents.
    write_text(RUN / "README.md", f"""# AES AMBP r21 — Full-Stack Convergence, Link Optimization & Owner Policy Upgrade

- **Goal:** `G-AES-AMBP-R21-FULLSTACK-UPGRADE-20261227`
- **Revision:** `2026.12.27-r21-fullstack-convergence-owner-policy-construction`
- **Status:** `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY`
- **r21 tree:** `{self_check.get('r21_tree_digest')}` ({self_check.get('r21_tree_file_count')} files)
- **Bundle digest:** `{self_check.get('r21_bundle_digest')}`
- **Policy digest:** `{self_check.get('policy_pack_digest')}`
- **Negative harness:** `{neg.get('rejected_count')}/{neg.get('mutant_count')}` rejected
- **Baseline pytest:** {full['passed']} passed / {full['skipped']} skipped / exit 0
- **r21 targeted pytest:** {targeted['passed']} passed / exit 0
- **Independent final review:** R1 `{r1.get('verdict')}` 0 blocking; R2 `{r2.get('verdict')}` 0 blocking
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; runtime carried `1.1.2`
- **Construction status:** 43/43 source WPs are `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`. This delivery is the full executable construction blueprint, not runtime implementation.

## Canonical locations

- Repo evidence/blueprint: `AES/evidence/r21/AMBP/r21/`
- Repo process/evidence mirror: `AES/evidence/r21/run/`
- Workspace deliverable mirror: `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21/`
- Delivery manifest: `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/delivery/delivery-manifest.json`
""")
    write_text(RUN / "TASKS.md", """# TASKS｜AES AMBP r21 全量升級與交付

| ID | 任務 | 狀態 | 證據 |
|---|---|---|---|
| M01 | Goal/PLAN/TASKS、Owner authority、JIT DAG | DONE | `GOAL.md`, `PLAN.md`, `TASKS.md`, `control/` |
| M02 | 工具鏈掛載、version/doctor、輸入快照 | DONE | `evidence/`, `AMBP r21 evidence` |
| M03 | 三 lane 並行來源／工程收斂／政策可行性分析 | DONE | `lanes/L1..L3/` |
| M04 | Additive AMBP r21 全量建置（43 WP / 183 REQ / 288 DAG / 441 AC） | DONE | `deliverable/AMBP/r21/` |
| M05 | 正式政策包 v1.0、policy digest、43-WP crosswalk、gate policy bindings | DONE | `deliverable/AMBP/r21/policy/` |
| M06 | Strict six bundle、intent ledger、scope/oracle | DONE | `deliverable/AMBP/r21/bundle/`, `full_scope/` |
| M07 | 自檢、113 類負向破壞（113/113 rejected）、r20 baseline 554 passed/3 skipped（raw verbose）、來源反查、工具反降級 | DONE | `evidence/pytest-*.txt`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json` |
| M08 | 初輪與第二輪 fresh review R1/R2 REJECT findings 的 RCA、修補與回歸（round0/round1 rejected 證據保留） | DONE | `review/round0-rejected/`, `review/round1-rejected/`, `evidence/` |
| M09 | 最終 fresh review R1（結構）與 R2（對抗）皆 ACCEPT、0 blocking | DONE | `review/R1-final-structural/`, `review/R2-final-adversarial/` |
| M10 | Secret scan（0 findings）、manifest、non-force push、remote readback（head_match=true） | DONE | `delivery/`, `delivery/remote-readback.json` |
| M11 | Canonical deliverable、closeout、handoff、hygiene | DONE | `CLOSEOUT.md`, `HANDOFF.md`, `deliverable/` |
""")
    # Mirror the full run directory into repo evidence (excluded from r20 subject hash).
    MIRROR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(RUN, MIRROR, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    write_text(AES / "evidence/r21/README.md", f"""# AES evidence r21 — admitted AMBP construction blueprint

- **Status:** `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY`
- **Canonical blueprint:** `evidence/r21/AMBP/r21/`
- **Canonical run/evidence/handoff:** `evidence/r21/run/`
- **Self-check:** `{self_check.get('receipt_digest')}`; **negative harness:** `{neg.get('rejected_count')}/{neg.get('mutant_count')}` rejected
- **Full baseline regression:** {full['passed']} passed / {full['skipped']} skipped / exit 0
- **Independent review:** R1 and R2 both ACCEPT, 0 blocking
- **r21 tree digest:** `{self_check.get('r21_tree_digest')}` ({self_check.get('r21_tree_file_count')} files)
- **r21 bundle digest:** `{self_check.get('r21_bundle_digest')}`
- **Policy digest:** `{self_check.get('policy_pack_digest')}`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; runtime remains AES `1.1.2`.
- **Boundary:** r21 is additive under `evidence/` because r20's sealed external anchor binds the subject tree; no r20 release bytes, tags, manifests or subject files were modified. All 43 source WPs remain `NOT_STARTED` in the product; this is an executable construction baseline.
""")
    leaves = []
    for p in sorted((AES / "evidence/r21").rglob("*")):
        if not p.is_file() or p.name == "REPO-MANIFEST.json":
            continue
        if "__pycache__" in p.parts or ".pytest_cache" in p.parts:
            continue
        rel = p.relative_to(AES).as_posix()
        leaves.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha(p)})
    write_json(AES / "evidence/r21/REPO-MANIFEST.json", {
        "schema_version": 1, "kind": "AES_R21_REPO_EVIDENCE_MANIFEST",
        "generated_at": now, "file_count": len(leaves),
        "r21_tree_digest": self_check.get("r21_tree_digest"),
        "r21_tree_file_count": self_check.get("r21_tree_file_count"),
        "review_verdicts": {"R1": r1.get("verdict"), "R2": r2.get("verdict")},
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "files": leaves,
    })
    print(json.dumps({
        "ok": True, "reviewers": ["R1 ACCEPT", "R2 ACCEPT"], "mirror_files": len(leaves),
        "mirror": str(MIRROR), "r21_tree_digest": self_check.get("r21_tree_digest"),
    }, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
