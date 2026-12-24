"""Classify every uncovered acceptance case with the reason it is not yet proven."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.util import read_json, write_json  # noqa: E402


def load(p):
    return read_json(p) if Path(p).is_file() else {}


def classify(case_id: str) -> str:
    if case_id.startswith(("SRC05:", "CTRL01:")):
        return "PROTECTED_OR_INCIDENT_GATE"
    if case_id.startswith("SRC06:"):
        return "EVIDENCE_PIPELINE_GATE"
    if "T05" in case_id or "T06" in case_id or "SURFACE" in case_id:
        return "CROSS_HOST_INSTALL"
    if case_id.startswith("SRC04:T"):
        return "ENGINEERING_T_NOT_IMPLEMENTED"
    return "NOT_IMPLEMENTED"


def main(product: Path, evidence: Path, out: Path) -> int:
    rows = list(csv.DictReader((product / "acceptance" / "cases.tsv").open(encoding="utf-8-sig"),
                               delimiter="\t"))
    ev = Path(evidence)
    covered = set()
    covered |= set((load(ev / "B3-EVIDENCE.json").get("assurance") or {}).get("exact_set") or [])
    covered |= set((load(ev / "B4-EVIDENCE.json").get("poc0") or {}).get("exact_set") or [])
    covered |= {k for k, v in (load(ev / "T-CASES.json").get("cases") or {}).items() if v.get("ok")}
    covered |= {k for k, v in (load(ev / "QS-CASES.json").get("cases") or {}).items() if v.get("ok")}
    covered |= {k for k, v in (load(ev / "SRC06-T.json").get("cases") or {}).items() if v.get("ok")}

    gaps = []
    for row in rows:
        cid = row["case_id"]
        if cid in covered:
            continue
        gaps.append({"case_id": cid, "source": row["source"], "req": row["req"],
                     "scope": row["scope"], "expected": row["expected"],
                     "class": classify(cid)})
    by_class = {}
    for gap in gaps:
        by_class.setdefault(gap["class"], []).append(gap["case_id"])
    result = {
        "schema_version": 1,
        "kind": "ACCEPTANCE_GAP_MATRIX",
        "total_cases": len(rows),
        "covered": len(covered & {r["case_id"] for r in rows}),
        "uncovered": len(gaps),
        "coverage_ratio": round(len(covered & {r["case_id"] for r in rows}) / len(rows), 4),
        "by_class": {k: {"count": len(v), "cases": sorted(v)} for k, v in sorted(by_class.items())},
        "gaps": gaps,
        "note": "Nothing here is claimed as passing; protected and host items require Owner action.",
    }
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "GAP-MATRIX.json", result)
    print(json.dumps({"covered": result["covered"], "uncovered": result["uncovered"],
                      "by_class": {k: v["count"] for k, v in result["by_class"].items()}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
