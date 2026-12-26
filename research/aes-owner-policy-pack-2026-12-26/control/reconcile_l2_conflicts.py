"""Reconcile L2 lane conflict IDs into one canonical 16-entry register.

Canonical order (identical IDs/topics in mapping.json, L2 REPORT.md and downstream
report/INTEGRATION_MAP references):
  C-01 D1-D6 overload / D1 label split
  C-02 D5 archive-dedupe vs tracked dedupe conflict
  C-03 D2/D3 gate semantics drift
  C-04 scope/wiring drift: D4 scope + D6 category drift + GATE-G5 wiring gap
  C-05 protected classes vs forbid_list vs deferred/rejected
  C-06 amendment vs CR / change classes
  C-07 receipt name overload
  C-08 policy_pack_digest vs existing policy_digest vs anchors
  C-09 policy object family layering
  C-10 before-work governance vs loop-step PEP
  C-11 'shadow' used for two objects
  C-12 budget duplicated in five places
  C-13 five content-layer items vs corrected Owner status
  C-14 external terminology vs convergence vocabulary
  C-15 ratification/double-sign vs single private Owner
  C-16 'closure' ambiguity (enforcement vs acceptance)
"""
from __future__ import annotations

import json
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
LANE = RUN / "lanes" / "L2-convergence"


def main() -> None:
    mp = LANE / "mapping.json"
    m = json.loads(mp.read_text(encoding="utf-8"))
    old = {c["id"]: c for c in m["conflicts"]}
    assert len(old) == 16
    c04 = dict(old["C-04"])
    c16_old = old["C-16"]
    c04["topic"] = "Scope/wiring drift: D4 scope & D6 category drift; GATE-G5 wiring gap (WP-05B, WP-07A feed no gate)"
    def _ev(x):
        return x if isinstance(x, list) else [str(x)]

    c04["evidence"] = _ev(old["C-04"]["evidence"]) + _ev(c16_old["evidence"])
    c04["verdict"] = old["C-04"]["verdict"] + " || GATE-G5 wiring: " + c16_old["verdict"]
    c04["reconciliation"] = old["C-04"]["reconciliation"] + " || " + c16_old["reconciliation"]
    new = [
        old["C-01"], old["C-02"], old["C-03"], c04,
        old["C-05"], old["C-06"], old["C-07"], old["C-08"], old["C-09"], old["C-10"], old["C-11"], old["C-12"],
        old["C-13"], old["C-14"],
        {
            "id": "C-15",
            "topic": "'Ratification' / 'relax=Owner' / 'double sign' vs single private Owner & no engineering decisions",
            "evidence": "PP:11,35,69,133-139; corrected Owner status",
            "verdict": "No second human: 'double sign' = proposer lane + independent fresh-context verifier agent (PP:35,69; JIT:52). relax=Owner = plain-language intent-level confirm of a proposed clause only for the 4 exception classes; tighten/clarify auto (PP-R-07).",
            "reconciliation": "promoted from L2 REPORT conflict register (was REPORT C-14); single private Owner, guardian is an independent agent/context not a second person",
        },
        {
            "id": "C-16",
            "topic": "'closure' ambiguity: enforcement closure vs acceptance closure",
            "evidence": "JIT:28,44,149; PP:10; RR:166; AC:140; JIT:103-104",
            "verdict": "Define ENFORCEMENT_CLOSURE (HOST_ENFORCED/GOVERNANCE_RUN) separately from ACCEPTANCE_CLOSURE (outcome predicate + CLAIM_RECEIPT_V1). Neither implies the other.",
            "reconciliation": "promoted from L2 REPORT conflict register (was REPORT C-15); claims carry enforcement_level and decision receipt",
        },
    ]
    assert [c["id"] for c in new] == [f"C-{i:02d}" for i in range(1, 17)]
    m["conflicts"] = new
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rp = LANE / "REPORT.md"
    lines = rp.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("| C-01 |"))
    end = start
    while end < len(lines) and lines[end].startswith("| C-"):
        end += 1
    rows = []
    for c in new:
        topic = str(c["topic"]).replace("|", "/").replace("\n", " ")
        ev = c["evidence"]
        evid = (", ".join(str(x) for x in ev) if isinstance(ev, list) else str(ev)).replace("|", "/").replace("\n", " ")
        verdict = (str(c["verdict"]) + " " + str(c.get("reconciliation", ""))).replace("|", "/").replace("\n", " ")
        rows.append(f"| {c['id']} | {topic} | {evid} | {verdict} |")
    lines[start:end] = rows
    text = "\n".join(lines) + "\n"
    text = text.replace("06A only (05B, 07A not wired — C-16)", "06A only (05B, 07A not wired — C-04)")
    rp.write_text(text, encoding="utf-8")
    print(json.dumps({"conflicts": len(new), "ids": [c["id"] for c in new]}))


if __name__ == "__main__":
    main()
