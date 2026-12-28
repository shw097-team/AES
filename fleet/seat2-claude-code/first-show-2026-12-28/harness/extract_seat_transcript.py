#!/usr/bin/env python3
"""Extract the Seat 2 final answer and model evidence from Claude's transcript.

Read-only against the transcript. Writes only under first-show dispatch/.
The final assistant text is preserved byte-for-byte as UTF-8; no decision text
is rewritten here.
"""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import json
from pathlib import Path

SEAT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code")
FIRST = SEAT / "first-show-2026-12-28"
DISPATCH = FIRST / "dispatch"
TRANSCRIPT = (
    FIRST
    / "claude-profile-orca"
    / "projects"
    / "C--Users-user-orca-projects-Home"
    / "d7ef47f7-de10-4839-8764-bf9a75464c67.jsonl"
)
EXPECTED_MODEL = "deepseek-v4.1-flash"
EXPECTED_CANONICAL = "deepseek/deepseek-v4.1-flash-1214"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(obj) -> str:
    return sha_bytes(
        json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def main() -> int:
    DISPATCH.mkdir(parents=True, exist_ok=True)
    transcript_bytes = TRANSCRIPT.read_bytes()
    rows = [
        json.loads(line)
        for line in transcript_bytes.decode("utf-8").splitlines()
        if line.strip()
    ]
    assistant_rows = [r for r in rows if r.get("type") == "assistant"]
    models = collections.Counter()
    tool_names = collections.Counter()
    tool_paths = set()
    for r in assistant_rows:
        msg = r.get("message") or {}
        if msg.get("model"):
            models[str(msg["model"])] += 1
        for c in msg.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                tool_names[str(c.get("name"))] += 1
                inp = c.get("input") or {}
                for key in ("file_path", "path"):
                    if isinstance(inp.get(key), str):
                        tool_paths.add(inp[key])
    text_rows = []
    for r in assistant_rows:
        msg = r.get("message") or {}
        text = "".join(
            c.get("text", "")
            for c in (msg.get("content") or [])
            if isinstance(c, dict) and c.get("type") == "text"
        )
        if text:
            text_rows.append((r, msg, text))
    if not text_rows:
        raise SystemExit("no assistant text rows found")
    final_row, final_msg, final_text = text_rows[-1]
    raw_decision = json.loads(final_text)
    final_bytes = final_text.encode("utf-8")
    raw_path = DISPATCH / "seat2-raw-decision.json"
    txt_path = DISPATCH / "seat2-final-response.txt"
    raw_path.write_bytes(final_bytes)
    txt_path.write_bytes(final_bytes)
    ts = [r.get("timestamp") for r in rows if r.get("timestamp")]
    first_ts = min(ts)
    last_ts = max(ts)
    first_dt = dt.datetime.fromisoformat(first_ts.replace("Z", "+00:00"))
    last_dt = dt.datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
    turn_duration = next(
        (r for r in rows if r.get("type") == "system" and r.get("subtype") == "turn_duration"),
        {},
    )
    system_rows = [r for r in rows if r.get("type") == "system"]
    session_id = next((r.get("sessionId") for r in rows if r.get("sessionId")), None)
    version = next((r.get("version") for r in rows if r.get("version")), None)
    usage = final_msg.get("usage") or {}
    all_models = sorted(models)
    model_gate_ok = (
        len(all_models) == 1
        and all_models[0] == EXPECTED_MODEL
        and final_msg.get("model") == EXPECTED_MODEL
        and raw_decision.get("model_self_declaration", {}).get("model_id") == EXPECTED_MODEL
        and raw_decision.get("model_self_declaration", {}).get("canonical_id") == EXPECTED_CANONICAL
        and raw_decision.get("model_self_declaration", {}).get("model_mismatch") is False
    )
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_TRANSCRIPT_EXTRACT_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seat_id": "seat2-claude-code",
        "transcript_path": str(TRANSCRIPT),
        "transcript_sha256": sha_bytes(transcript_bytes),
        "transcript_bytes": len(transcript_bytes),
        "session_id": session_id,
        "claude_code_version": version,
        "row_count": len(rows),
        "assistant_row_count": len(assistant_rows),
        "assistant_model_counts": dict(sorted(models.items())),
        "all_assistant_models_single_expected": all_models == [EXPECTED_MODEL],
        "tool_use_counts": dict(sorted(tool_names.items())),
        "tool_use_total": sum(tool_names.values()),
        "tool_paths_touched": sorted(tool_paths),
        "final_response_model": final_msg.get("model"),
        "final_response_stop_reason": final_msg.get("stop_reason"),
        "final_response_timestamp": final_row.get("timestamp"),
        "first_timestamp": first_ts,
        "last_timestamp": last_ts,
        "observed_session_seconds": round((last_dt - first_dt).total_seconds(), 3),
        "turn_duration_ms": turn_duration.get("durationMs"),
        "turn_message_count": turn_duration.get("messageCount"),
        "final_usage": usage,
        "raw_decision_path": str(raw_path),
        "raw_decision_sha256": sha_bytes(final_bytes),
        "raw_decision_canonical_sha256": canonical_digest(raw_decision),
        "raw_decision_schema": raw_decision.get("schema"),
        "raw_decision_overall_classification": raw_decision.get("overall_classification"),
        "model_hard_gate_expected": {
            "model_id": EXPECTED_MODEL,
            "canonical_id": EXPECTED_CANONICAL,
        },
        "model_hard_gate_ok": model_gate_ok,
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {
                "ok": model_gate_ok,
                "models": all_models,
                "assistant_rows": len(assistant_rows),
                "raw_sha256": receipt["raw_decision_sha256"],
                "canonical_sha256": receipt["raw_decision_canonical_sha256"],
                "overall": receipt["raw_decision_overall_classification"],
                "observed_session_seconds": receipt["observed_session_seconds"],
                "receipt": str(out),
            },
            ensure_ascii=False,
        )
    )
    return 0 if model_gate_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
