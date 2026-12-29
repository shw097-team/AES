"""Rebuild AES/evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json as an honest
consolidated record of every external read-only review round.

Never manufacturers a verdict: rounds that ended without a parsable JSON
verdict are recorded as NO_VERDICT.  Later local fixes are recorded as
"applied locally, awaiting independent re-review" until a later round
actually returns a verdict."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
EV = AES / "evidence/p1-pev3"

ROUNDS = [
    (1, "EXTERNAL-REVIEW-DELTA.stdout.json", "EXTERNAL-REVIEW-DELTA.stderr.txt",
     "EXTERNAL-REVIEW-DELTA.exit.txt", "EXTERNAL-REVIEW-DELTA-ROUND1.json"),
    (2, "EXTERNAL-REVIEW-DELTA-ROUND2.stdout.json", "EXTERNAL-REVIEW-DELTA-ROUND2.stderr.txt",
     "EXTERNAL-REVIEW-DELTA-ROUND2.exit.txt", "EXTERNAL-REVIEW-DELTA-ROUND2.json"),
    (3, "EXTERNAL-REVIEW-DELTA-ROUND3.stdout.json", "EXTERNAL-REVIEW-DELTA-ROUND3.stderr.txt",
     "EXTERNAL-REVIEW-DELTA-ROUND3.exit.txt", "EXTERNAL-REVIEW-DELTA-ROUND3.json"),
    (4, "EXTERNAL-REVIEW-DELTA-ROUND4.stdout.json", "EXTERNAL-REVIEW-DELTA-ROUND4.stderr.txt",
     "EXTERNAL-REVIEW-DELTA-ROUND4.exit.txt", "EXTERNAL-REVIEW-DELTA-ROUND4.json"),
]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    rounds = []
    latest_verdict = None
    latest_verdict_round = None
    for n, out_name, err_name, exit_name, json_name in ROUNDS:
        out_p = EV / out_name
        stderr_p = EV / err_name
        exit_p = EV / exit_name
        jp = EV / json_name
        row = {
            "round": n,
            "raw_stdout_ref": f"evidence/p1-pev3/{out_name}",
            "raw_stdout_sha256": sha(out_p),
            "raw_stderr_ref": f"evidence/p1-pev3/{err_name}",
            "raw_stderr_sha256": sha(stderr_p),
            "exit_code": int(exit_p.read_text(encoding="ascii").strip())
            if exit_p.is_file() else None,
        }
        verdict = None
        if out_p.is_file():
            d = json.loads(out_p.read_text(encoding="utf-8-sig"))
            r = d.get("result")
            if isinstance(r, str):
                try:
                    r = json.loads(r)
                except Exception:
                    r = None
            if isinstance(r, dict) and r.get("decision") in ("PASS", "REJECT"):
                verdict = r
            row.update({
                "subtype": d.get("subtype"),
                "is_error": d.get("is_error"),
                "terminal_reason": d.get("terminal_reason"),
                "num_turns": d.get("num_turns"),
                "duration_ms": d.get("duration_ms"),
                "total_cost_usd": d.get("total_cost_usd"),
                "decision": (verdict or {}).get("decision"),
                "findings_summary": [
                    {"id": f.get("id") or f.get("finding_id"),
                     "severity": f.get("severity"),
                     "title": (f.get("title") or f.get("claim") or str(f.get("issue", "")))[:140]}
                    for f in ((verdict or {}).get("findings") or [])
                    if isinstance(f, dict)
                ],
            })
        if verdict is not None:
            latest_verdict = verdict
            latest_verdict_round = n
        rounds.append(row)

    # Optional round 5+ records (any EXTERNAL-REVIEW-DELTA-ROUND{N}.stdout.json >=5)
    for out_p in sorted(EV.glob("EXTERNAL-REVIEW-DELTA-ROUND*.stdout.json")):
        try:
            n = int(out_p.name.split("ROUND", 1)[1].split(".", 1)[0])
        except Exception:
            continue
        if n <= 4:
            continue
        d = json.loads(out_p.read_text(encoding="utf-8-sig"))
        r = d.get("result")
        if isinstance(r, str):
            try:
                r = json.loads(r)
            except Exception:
                r = None
        verdict = r if isinstance(r, dict) and r.get("decision") in ("PASS", "REJECT") else None
        exit_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.exit.txt"
        err_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.stderr.txt"
        rounds.append({
            "round": n,
            "raw_stdout_ref": f"evidence/p1-pev3/{out_p.name}",
            "raw_stdout_sha256": sha(out_p),
            "raw_stderr_ref": f"evidence/p1-pev3/{err_p.name}",
            "raw_stderr_sha256": sha(err_p),
            "exit_code": int(exit_p.read_text(encoding="ascii").strip())
            if exit_p.is_file() else None,
            "subtype": d.get("subtype"), "is_error": d.get("is_error"),
            "terminal_reason": d.get("terminal_reason"),
            "num_turns": d.get("num_turns"),
            "duration_ms": d.get("duration_ms"),
            "total_cost_usd": d.get("total_cost_usd"),
            "decision": (verdict or {}).get("decision"),
            "findings_summary": [
                {"id": f.get("id") or f.get("finding_id"),
                 "severity": f.get("severity"),
                 "title": (f.get("title") or f.get("claim") or str(f.get("issue", "")))[:140]}
                for f in ((verdict or {}).get("findings") or [])
                if isinstance(f, dict)
            ],
        })
        if verdict is not None and (latest_verdict_round is None or n > latest_verdict_round):
            latest_verdict = verdict
            latest_verdict_round = n

    closure = json.loads((EV / "P1-CLOSURE.json").read_text(encoding="utf-8"))
    r3 = EV / "EXTERNAL-REVIEW-DELTA-ROUND3.stdout.json"
    r3err = EV / "EXTERNAL-REVIEW-DELTA-ROUND3.stderr.txt"
    doc = {
        "schema_version": 1,
        "kind": "AES_P1_EXTERNAL_REVIEW_DELTA",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "label": "未簽章外審/異 harness 複核",
        "signed": False,
        "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "subject_digest": closure["subject_digest"],
        "reviewer": {
            "harness": "Claude Code 2.1.314",
            "provider": "OpenCode Go anthropic endpoint",
            "model": "deepseek-v4.1-flash",
            "canonical_model": "deepseek/deepseek-v4.1-flash-1214",
            "tools": ["Read"], "isolated_read_only": True,
            "owner_authorized": True,
        },
        # Kept at the last round that returned an actual verdict, so
        # existing readers see a concrete verdict rather than a blank.
        "raw_stdout_ref": "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND3.stdout.json",
        "raw_stdout_sha256": sha(r3),
        "raw_stderr_ref": "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND3.stderr.txt",
        "raw_stderr_sha256": sha(r3err),
        "verdict": latest_verdict,
        "latest_verdict_round": latest_verdict_round,
        "rounds": rounds,
        "total_verdict_rounds": sum(1 for r in rounds if r.get("decision")),
        "no_verdict_rounds": [r["round"] for r in rounds if not r.get("decision")],
        "total_cost_usd": round(sum(float(r.get("total_cost_usd") or 0) for r in rounds), 6),
        "consolidated_status": (
            "EXTERNAL_REVIEW_FINAL_VERDICT_IS_REJECT_FIXES_APPLIED_LOCALLY_PENDING_RE_REVIEW"
            if latest_verdict and latest_verdict.get("decision") == "REJECT"
            else "EXTERNAL_REVIEW_LATEST_VERDICT_PASS_UNSIGNED_CROSS_HARNESS"
            if latest_verdict and latest_verdict.get("decision") == "PASS"
            else "EXTERNAL_REVIEW_NO_VERDICT"
        ),
        "remediation_note": (
            "Round-1..4 findings were remediated locally with regression tests "
            "(tests/test_pev3_*.py, 87 passed, see TEST-RESULT-SUMMARY.json). "
            "A later external round that returned no verdict is recorded as "
            "NO_VERDICT (max_turns), never as PASS. This record does not claim "
            "an independent PASS; the last actual external verdict remains "
            "REJECT until a later external round returns PASS."
        ),
    }
    (EV / "EXTERNAL-REVIEW-DELTA.json").write_bytes(
        (json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({"rounds": len(rounds), "latest_verdict_round": latest_verdict_round,
                      "decision": (latest_verdict or {}).get("decision"),
                      "total_cost_usd": doc["total_cost_usd"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
