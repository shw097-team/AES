"""Evidence-driven JQ aggregation (no averaging, no self-grading).

Each dimension is PROVEN only when its own evidence proves it. Missing or
protected-only evidence yields HOLD; any failed check yields FAIL.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.util import read_json, write_json  # noqa: E402


def load(p):
    return read_json(p) if Path(p).is_file() else None


def main(product: Path, evidence: Path, out: Path) -> int:
    product = Path(product)
    ev = Path(evidence)
    b3 = load(ev / "B3-EVIDENCE.json")
    b4 = load(ev / "B4-EVIDENCE.json")
    t = load(ev / "T-CASES.json")
    qs = load(ev / "QS-CASES.json")
    s6 = load(ev / "SRC06-T.json")
    sh = load(ev / "b5-selfhost" / "selfhost.json")
    ac = load(ev / "AC08-NATIVE.json")
    probe = load(ev / "HOST-PROBE-CODEX.json")
    gap = load(ev / "GAP-MATRIX.json")
    closure = load(ev / "DELIVERY-CLOSURE.json")
    jq_prev = load(ev / "JQ-MAPPING.json") or {}
    attest = load(ev / "RESULT-MANIFEST.json")  # absent until protected run

    dims = {}

    def put(name, status, reason, refs):
        dims[name] = {"status": status, "reason": reason, "evidence": refs}

    b3_ok = bool(b3) and (b3.get("assurance") or {}).get("verdict") == "PASS"
    p50_ok = bool(b4) and (b4.get("poc0") or {}).get("verdict") == "PASS"
    t_ok = bool(t) and t.get("pass", 0) >= 30
    qs_ok = bool(qs) and qs.get("pass") == 24
    s6_ok = bool(s6) and s6.get("pass") == 31
    sh_ok = bool(sh) and sh.get("verdict") == "PASS_LOCAL" and (sh.get("steps", {}).get("vn_preserved", {}).get("digest_unchanged") is True)
    ac_ok = bool(ac) and ac.get("verdict") == "PASS_NATIVE"
    probe_ok = bool(probe) and probe.get("status") == "VERIFIED_LOCAL"
    deliver_ok = bool(closure) and closure.get("verdict") == "PASS"

    put("OVE", "PROVEN_LOCAL" if (b3_ok and p50_ok and qs_ok and deliver_ok) else "FAIL",
        "B3 thin, PoC0 50, PoC1/PoC2 and private delivery all observed",
        ["B3-EVIDENCE.json", "B4-EVIDENCE.json", "QS-CASES.json", "DELIVERY-CLOSURE.json"])

    covered = (gap or {}).get("covered", 0)
    total = (gap or {}).get("total_cases", 291)
    formal = bool(attest) and attest.get("verdict") == "PASS" and (attest.get("product_subject") or {}).get("ok") is True
    if formal and covered == total:
        rcv_status = "PROVEN"
    elif covered == total:
        rcv_status = "PROVEN_LOCAL"
    else:
        rcv_status = "HOLD"
    formal_cases = 0
    if attest:
        checks = (attest.get("product_subject") or {}).get("checks") or {}
        formal_cases = len([k for k in checks if k != "identity"])
    put("RCV", rcv_status,
        f"local coverage {covered}/{total}; protected verdict covers {formal_cases} cases",
        ["GAP-MATRIX.json"])

    put("IAQA", "PROVEN_LOCAL" if (b3_ok and p50_ok and sh_ok and ac_ok and probe_ok and t_ok and s6_ok) else "FAIL",
        "contracts, DAG, recovery, self-host and native parallel evidence",
        ["B3-EVIDENCE.json", "b5-selfhost/selfhost.json", "AC08-NATIVE.json",
         "HOST-PROBE-CODEX.json", "T-CASES.json", "SRC06-T.json"])

    gaca = "PROVEN_LOCAL" if formal else "HOLD"
    put("GACA", gaca, "formal grant and protected verdict required; trust-root seam not yet activated",
        ["RESULT-MANIFEST.json (absent)", "delivery/ACTION-REQUIRED-trust-root.md"])

    eifs = "PROVEN_LOCAL" if formal else (
        "PROVEN_LOCAL" if (b3_ok and p50_ok and t_ok and qs_ok and s6_ok) else "FAIL")
    put("EIFS", eifs, "per-case raw binding and consumer re-adjudication; attestation pending protected run",
        ["B3-EVIDENCE.json", "B4-EVIDENCE.json", "T-CASES.json", "QS-CASES.json", "SRC06-T.json"])

    order = ["OVE", "RCV", "IAQA", "GACA", "EIFS"]
    blocking = [k for k in order if dims[k]["status"] not in ("PROVEN", "PROVEN_LOCAL")]
    verdict = "HOLD" if blocking else "PASS"
    record = {"schema_version": 1, "kind": "JQ_BOUND", "dimensions": dims,
              "blocking_dimensions": blocking, "verdict": verdict,
              "coverage": covered, "total": total,
              "note": "no averaging; each dimension is separately conjunctive"}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "JQ-BOUND.json", record)
    print(json.dumps({"verdict": verdict, "blocking": blocking,
                      "statuses": {k: dims[k]["status"] for k in order}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
