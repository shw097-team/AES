"""JQ five-dimension crosswalk (OVE/RCV/IAQA/GACA/EIFS) from real evidence."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.util import read_json, write_json  # noqa: E402


def load(path: Path):
    return read_json(path) if path.is_file() else None


def main(product: Path, evidence: Path, out: Path) -> int:
    product = Path(product)
    ev = Path(evidence)
    cases_path = product / "acceptance" / "cases.tsv"
    rows = list(csv.DictReader((cases_path.open(encoding="utf-8-sig")), delimiter="\t"))
    total = len(rows)
    b3 = load(ev / "B3-EVIDENCE.json") or {}
    b4 = load(ev / "B4-EVIDENCE.json") or {}
    ac = load(ev / "AC08-EVIDENCE.json") or {}
    sh = load(ev / "b5-selfhost" / "selfhost.json") or {}
    seam = load(ev / "GITHUB-SEAM-CHECK.json") or {}
    probe = load(ev / "HOST-PROBE-CODEX.json") or {}

    covered = set((b3.get("assurance") or {}).get("exact_set") or [])
    covered |= set((b4.get("poc0") or {}).get("exact_set") or [])
    tc = load(ev / "T-CASES.json") or {}
    covered |= {k for k, v in (tc.get("cases") or {}).items() if v.get("ok")}
    qs = load(ev / "QS-CASES.json") or {}
    covered |= {k for k, v in (qs.get("cases") or {}).items() if v.get("ok")}
    sg = load(ev / "SRC06-T.json") or {}
    covered |= {k for k, v in (sg.get("cases") or {}).items() if v.get("ok")}
    coverage = len(covered) / total if total else 0

    def dim(name, status, reason, refs):
        return {"dimension": name, "status": status, "reason": reason, "evidence": refs}

    dims = {
        "OVE": dim("OVE 價值/成果", "PARTIAL",
                   "B3 薄鏈與 B4 PoC0 全 50 案皆真跑通過；尚無 Owner 長期使用成果",
                   ["B3-EVIDENCE.json", "B4-EVIDENCE.json"]),
        "RCV": dim("RCV 需求覆蓋", "HOLD",
                   f"已覆蓋 {len(covered)}/{total} 案（{coverage:.1%}）；291 案其餘未執行，且缺受保護 oracle 判定",
                   ["acceptance/cases.tsv", "B3-EVIDENCE.json", "B4-EVIDENCE.json"]),
        "IAQA": dim("IAQA 架構/實作/恢復", "PROVEN_LOCAL",
                    "bundle 契約、原子匯入、DAG 冪等、exact-set 驗收、備份還原、自舉與乾淨重建皆實跑",
                    ["B4-EVIDENCE.json", "b5-selfhost/selfhost.json", "AC08-EVIDENCE.json"]),
        "GACA": dim("GACA 授權治理", "HOLD",
                    "Maker 無受保護產品 verdict；trust-root workflow 實查不執行候選程式；Chat/Work 私裝待 Owner",
                    ["GITHUB-SEAM-CHECK.json", "delivery/CHANGE-REQUEST-product-qualification-seam.md"]),
        "EIFS": dim("EIFS 證據完整性", "PARTIAL",
                    "逐案 raw、receipt digest、consumer 拒 stale/tamper/raw-fail 已成立；仍未由受保護 verifier 產生",
                    ["B3-EVIDENCE.json", "B4-EVIDENCE.json", "AC08-EVIDENCE.json"]),
    }
    result = {
        "schema_version": 1,
        "kind": "JQ_FIVE_DIMENSION_MAP",
        "case_total": total,
        "cases_covered": sorted(covered),
        "coverage_ratio": round(coverage, 4),
        "dimensions": dims,
        "verdict": "HOLD",
        "blocking_dimensions": [k for k, v in dims.items() if v["status"] != "PROVEN_LOCAL"],
        "host_probe": probe.get("status"),
        "ac08": ac.get("verdict"),
        "selfhost": sh.get("verdict"),
        "protected_verdict": None if seam.get("runs_product_assure") is False else "UNKNOWN",
    }
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "JQ-MAPPING.json", result)
    print(json.dumps({"verdict": result["verdict"], "coverage": result["coverage_ratio"],
                      "blocking": result["blocking_dimensions"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
