"""Rebuild consolidated P2 external-review record from raw round files."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
EV = AES / "evidence/p2"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def main() -> int:
    rounds = []
    latest = None
    latest_n = None
    for out_p in sorted(EV.glob("EXTERNAL-REVIEW-DELTA-ROUND*.stdout.json"),
                        key=lambda p: int(re.search(r"ROUND(\d+)", p.name).group(1))):
        n = int(re.search(r"ROUND(\d+)", out_p.name).group(1))
        err_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.stderr.txt"
        exit_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.exit.txt"
        row = {
            "round": n,
            "raw_stdout_ref": str(out_p.relative_to(AES)).replace("\\", "/"),
            "raw_stdout_sha256": sha(out_p),
            "raw_stderr_ref": str(err_p.relative_to(AES)).replace("\\", "/"),
            "raw_stderr_sha256": sha(err_p),
            "exit_ref": str(exit_p.relative_to(AES)).replace("\\", "/"),
            "exit_code": int(exit_p.read_text(encoding="ascii").strip())
            if exit_p.is_file() else None,
        }
        verdict = None
        if out_p.is_file():
            try:
                d = json.loads(out_p.read_text(encoding="utf-8-sig"))
                r = d.get("result")
                if isinstance(r, str):
                    r = json.loads(r)
                if isinstance(r, dict) and r.get("decision") in ("PASS", "REJECT"):
                    verdict = r
                row.update({
                    "subtype": d.get("subtype"), "is_error": d.get("is_error"),
                    "terminal_reason": d.get("terminal_reason"),
                    "num_turns": d.get("num_turns"),
                    "duration_ms": d.get("duration_ms"),
                    "total_cost_usd": d.get("total_cost_usd"),
                    "decision": (verdict or {}).get("decision"),
                    "blocking_count": sum(1 for f in (verdict or {}).get("findings", [])
                                          if f.get("severity") == "blocking"),
                    "findings_summary": [
                        {"id": f.get("id"), "severity": f.get("severity"),
                         "file": f.get("file"), "detail": str(f.get("detail"))[:240]}
                        for f in ((verdict or {}).get("findings") or []) if isinstance(f, dict)
                    ],
                })
            except Exception as exc:
                row["parse_error"] = f"{type(exc).__name__}:{exc}"
        if verdict is not None:
            latest = verdict
            latest_n = n
        rounds.append(row)
    subject = json.loads((EV / "P2-SUBJECT.json").read_text(encoding="utf-8"))
    std = AES / "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md"
    doc = {
        "schema_version": 1,
        "kind": "AES_P2_EXTERNAL_REVIEW_DELTA",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "label": "未簽章外審/異 harness 複核",
        "signed": False,
        "host_authenticity_verified": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "subject_digest": subject.get("subject_digest"),
        "standard_version": "PRIVATE-ENOUGH-STANDARD-v3",
        "standard_sha256": sha(std),
        "reviewer": {
            "harness": "Claude Code 2.1.314",
            "provider": "OpenCode Go anthropic endpoint",
            "model": "deepseek-v4.1-flash",
            "canonical_model": "deepseek/deepseek-v4.1-flash-1214",
            "tools": ["Read", "Glob", "Grep"],
            "isolated_read_only": True,
            "same_model_bounded": True,
        },
        "verdict": latest,
        "latest_verdict_round": latest_n,
        "reject_rounds": [r["round"] for r in rounds if r.get("decision") == "REJECT"],
        "no_verdict_rounds": [r["round"] for r in rounds if not r.get("decision")],
        "rounds": rounds,
        "total_cost_usd": round(sum(float(r.get("total_cost_usd") or 0) for r in rounds), 6),
        "consolidated_status": (
            "EXTERNAL_REVIEW_LATEST_VERDICT_PASS_UNSIGNED_CROSS_HARNESS"
            if latest and latest.get("decision") == "PASS" else
            "EXTERNAL_REVIEW_LATEST_VERDICT_REJECT_PENDING_FIX" if latest else
            "EXTERNAL_REVIEW_NO_VERDICT"),
        "note": "Raw stdout/stderr/exit are kept verbatim; no verdict is rewritten or signed by Main.",
    }
    (EV / "EXTERNAL-REVIEW-DELTA.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({"rounds": len(rounds), "latest": latest_n,
                      "decision": (latest or {}).get("decision"),
                      "total_cost_usd": doc["total_cost_usd"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
