#!/usr/bin/env python3
"""Turn the advisory docket into a per-case sheet an independent signer can use.

For each case it emits: the frozen expected text, the artifacts with digests,
what is still missing, and the exact `adjudication_record.py make` invocation.
It refuses to list a case that is not on the approved adjudicated side or whose
artifacts do not match their digests.

  python signable_list.py --docket DOCKET.json --cases acceptance/cases.tsv \
         --contract PHASE-CONTRACT.json --evidence-root <M/evidence> \
         --subject <40hex> --tree <40hex> --json-out SHEET.json --md-out SHEET.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def evaluate(docket, cases_path, contract, evidence_root, subject, tree) -> dict:
    problems = []
    with Path(cases_path).open(encoding="utf-8-sig", newline="") as fh:
        expected = {r["case_id"].strip(): r.get("expected", "") for r in
                    csv.DictReader(fh, delimiter="\t")}
    adjudicated = set((contract.get("adjudicated") or {}).get("case_ids") or [])
    if not adjudicated:
        problems.append("CONTRACT_NOT_APPROVED")
    root = Path(evidence_root)
    rows = []
    for row in docket.get("rows") or []:
        cid = row.get("case_id")
        if cid not in expected:
            problems.append(f"CASE_NOT_IN_AUTHORITY:{cid}")
            continue
        if cid not in adjudicated:
            problems.append(f"CASE_NOT_ADJUDICATED:{cid}")
        arts, bad = [], False
        for art in row.get("artifacts") or []:
            rel = art.get("path")
            target = root / rel if rel else None
            if target is None or not target.is_file() or sha(target) != art.get("sha256"):
                bad = True
                problems.append(f"ARTIFACT_BAD:{cid}:{rel}")
                continue
            arts.append({"path": rel, "sha256": art["sha256"]})
        observe = (root / arts[0]["path"]) if len(arts) == 1 else None
        rows.append({
            "case_id": cid,
            "support": row.get("support"),
            "frozen_expected": expected[cid],
            "rationale": row.get("rationale", ""),
            "artifacts": arts,
            "still_missing": (row.get("rationale") or "").split("；")[-1]
            if row.get("support") == "PARTIAL" else "",
            "make_command": (
                "python delivery/tools/adjudication_record.py make "
                f"--cases acceptance/cases.tsv --case {cid} "
                f"--subject {subject} --tree {tree} "
                f"--observation <M/evidence>/{arts[0]['path'] if arts else '<raw>'} "
                "--procedure \"<what you did>\" --verdict PASS|FAIL "
                "--signer <your identity> --out <record>.json"),
            "signature": {"verdict": None, "signer": None, "signed_at": None},
        })
    return {
        "schema_version": 1,
        "kind": "ADJUDICATION_SIGNABLE_SHEET",
        "formal": False,
        "subject": subject,
        "tree": tree,
        "cases": len(rows),
        "direct": sum(1 for r in rows if r["support"] == "DIRECT"),
        "partial": sum(1 for r in rows if r["support"] == "PARTIAL"),
        "problems": problems,
        "rows": rows,
        "note": ("A signer reads each artifact, runs adjudication_record.py make and "
                 "signs; this sheet never contains a signature of its own."),
    }


def to_markdown(sheet: dict) -> str:
    lines = ["# 可簽版逐案表（advisory → 待獨立簽署）", "",
             f"subject `{sheet['subject']}` · tree `{sheet['tree']}` · "
             f"{sheet['cases']} 案（DIRECT {sheet['direct']}／PARTIAL {sheet['partial']}）", "",
             "| 案號 | 支持 | 凍結預期（節錄） | 證據 | 尚缺 |",
             "|---|---|---|---|---|"]
    for row in sheet["rows"]:
        arts = "<br>".join(f"`{a['path']}`" for a in row["artifacts"])
        exp = row["frozen_expected"].replace("|", "\\|")[:90]
        miss = (row["still_missing"] or "").replace("|", "\\|")[:120]
        lines.append(f"| `{row['case_id']}` | {row['support']} | {exp} | {arts} | {miss} |")
    lines += ["", "## 簽署方式", "",
              "對每一案執行（`<your identity>` 必須是 policy `trusted_principals` 中的身分）：", "",
              "```text", "python delivery/tools/adjudication_record.py make --cases acceptance/cases.tsv \\",
              "  --case <案號> --subject <40hex> --tree <40hex> --observation <M/evidence>/<證據檔> \\",
              "  --procedure \"你實際做了什麼\" --verdict PASS|FAIL --signer <your identity> --out <record>.json",
              "```", "",
              "本表不含任何簽名；`adjudication_record.verify` 會拒收 maker、未列入 principal、過期或未決的紀錄。"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docket", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--evidence-root", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--json-out", required=True)
    ap.add_argument("--md-out", required=True)
    a = ap.parse_args(argv)
    sheet = evaluate(json.loads(Path(a.docket).read_text(encoding="utf-8")),
                     Path(a.cases), json.loads(Path(a.contract).read_text(encoding="utf-8")),
                     Path(a.evidence_root), a.subject, a.tree)
    Path(a.json_out).write_text(json.dumps(sheet, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8", newline="\n")
    Path(a.md_out).write_text(to_markdown(sheet), encoding="utf-8", newline="\n")
    print(json.dumps({"cases": sheet["cases"], "problems": sheet["problems"]},
                     ensure_ascii=False))
    return 0 if not sheet["problems"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
