#!/usr/bin/env python3
"""Read-only incremental scan of Codex sessions after 2026-12-24T01:33:00Z.

Writes only into this lane. Secret-bearing tool arguments/outputs are redacted.
Deterministic session cutoff: 2026-12-24T02:18:00Z. First-round RCA root
01a2a598 is additionally truncated at 2026-12-24T02:15:19Z (start of round 2).
"""
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, sqlite3, subprocess
from collections import Counter, defaultdict
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
WS = LANE.parents[3]
CODEX = Path.home() / ".codex"
CUT = "2026-12-24T01:33:00Z"
END = "2026-12-24T02:18:00Z"
ROUND2 = "2026-12-24T02:15:19Z"

SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{10,}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)Basic\s+[A-Za-z0-9+/=]{12,}"), "Basic [REDACTED]"),
    (re.compile(r"https://[^/\s:@]+:[^/\s@]+@"), "https://[REDACTED]@"),
    (re.compile(r"(?i)(x-access-token:|token\s*[:=]\s*|password\s*[:=]\s*)[^\s\"'`,;]+"), r"\1[REDACTED]"),
    (re.compile(r"account_scoped|creator_user_id|creator_account_id"), "[ACCOUNT_META]"),
]
def redact(s: str) -> str:
    out = s
    for rx, repl in SECRET_PATTERNS:
        out = rx.sub(repl, out)
    return out
def clip(s: str, n: int = 500) -> str:
    return redact(re.sub(r"\s+", " ", s).strip())[:n]
def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    return ""

KEY_ORDS = {
    "01a2a379-81fe-78e3-a254-c21002732e9f": [5998, 6006, 6036, 6181, 6216, 6369,
        6467, 6482, 6578, 6585, 6641, 6648, 6655, 6662, 6726, 6733, 6840, 6944,
        6951, 6968, 6996, 7083, 7111, 7140, 7156, 7178, 7187, 7217, 7224, 7239,
        7246, 7253, 7281, 7288, 7295, 7309],
    "01a2a5c2-6af7-7510-8785-9c9af83a1268": [380],
    "01a2a5b8-3eb4-7e33-bb3c-97db0f62f47c": [401],
    "01a2a59e-db7b-73d1-8079-4a44e2cab9d3": [789],
    "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3": [912, 1325, 1412, 1420],
}

AES_ROOTS = {
    "01a2a379-81fe-78e3-a254-c21002732e9f": ("root_fix_release", "included", "AES v1.0.0 ownership fix, commits, tags, push, release, readback"),
    "01a2a5b4-5f7e-7293-8402-745c717e6f52": ("guardian", "included", "guardian for fix/release session"),
    "01a2a5c2-6af7-7510-8785-9c9af83a1268": ("fresh_reviewer", "included", "post-fix independent FSAR reviewer ACCEPT"),
    "01a2a5c9-992b-78f2-a806-d22092ddd1ac": ("fast_reviewer_aborted", "included", "fast reviewer, aborted"),
    "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3": ("first_round_rca_root_and_round2_boundary", "mixed", "first-round RCA root; after 02:15:19Z is current round 2 RCA"),
    "01a2a59e-db7b-73d1-8079-4a44e2cab9d3": ("first_round_codex_sessions_lane", "included", "Faraday completed T03 corpus at 01:41Z"),
    "01a2a59e-dba3-77a1-bcf9-1591a4644572": ("guardian", "included", "guardian for Faraday"),
    "01a2a5b8-3eb4-7e33-bb3c-97db0f62f47c": ("first_round_fresh_reviewer", "included", "Meitner ACCEPT with 7 nonblocking findings"),
    "01a2a59c-d4ba-7f23-a231-013e2baa3ef1": ("guardian", "included", "guardian for first-round RCA root"),
    "01a2a5d7-6080-7b40-b6ed-31dc02b8cd27": ("round2_lane", "excluded_current_rca", "current round-2 ckrs-versions lane"),
    "01a2a5d7-6216-7c21-9d16-17b182809be7": ("round2_lane", "excluded_current_rca", "current round-2 compiler-fde-versions lane"),
    "01a2a5d7-631c-7cf3-88c8-84080bde7d04": ("round2_lane", "excluded_current_rca", "current round-2 aes-ownership lane"),
    "01a2a5d7-6421-7a70-9701-e33223b9163d": ("round2_lane", "excluded_current_rca", "current round-2 sessions-intent lane"),
    "01a2a5d7-60ab-70e2-ad62-e3213f42c848": ("guardian", "excluded_current_rca", "round-2 guardian"),
}
CURRENT_EXCLUDED = {k for k, v in AES_ROOTS.items() if v[1] == "excluded_current_rca"}

def main():
    files = sorted((CODEX / "sessions" / "2026").glob("**/*.jsonl"))
    threads = {}
    all_after = []
    for p in files:
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        rows = []
        sid = parent = nick = None
        for line in lines:
            try:
                o = json.loads(line)
            except Exception:
                continue
            ts = o.get("timestamp") or ""
            pay = o.get("payload") if isinstance(o.get("payload"), dict) else {}
            if o.get("type") == "session_meta":
                sid = pay.get("id") or sid
                parent = pay.get("parent_thread_id") or parent
                nick = pay.get("agent_nickname") or nick
            # Current round-2 lanes were spawned 5-6 s after END; include their
            # metadata/records in the exclusion audit without treating them as evidence.
            upper = "9999-12-31T23:59:59Z" if sid in CURRENT_EXCLUDED else END
            if CUT < ts <= upper:
                rows.append(o)
        if not rows:
            continue
        if sid is None:
            sid = p.stem
        if sid not in threads:
            threads[sid] = {"session_id": sid, "parent_id": parent, "nickname": nick,
                            "files": [], "rows": [], "ts_min": None, "ts_max": None,
                            "ord_min": None, "ord_max": None}
        t = threads[sid]
        t["parent_id"] = t["parent_id"] or parent
        t["nickname"] = t["nickname"] or nick
        t["files"].append(str(p))
        t["rows"].extend(rows)
        for o in rows:
            ts = o.get("timestamp")
            t["ts_min"] = ts if t["ts_min"] is None or ts < t["ts_min"] else t["ts_min"]
            t["ts_max"] = ts if t["ts_max"] is None or ts > t["ts_max"] else t["ts_max"]
            od = o.get("ordinal")
            if isinstance(od, int):
                t["ord_min"] = od if t["ord_min"] is None or od < t["ord_min"] else t["ord_min"]
                t["ord_max"] = od if t["ord_max"] is None or od > t["ord_max"] else t["ord_max"]
        all_after.append(sid)

    # Detect E12/unrelated sessions for audit summary only.
    e12_ids = set()
    for sid, t in threads.items():
        for p in t["files"]:
            # state index map below is authoritative; fallback path/meta cwd omitted
            pass
    # state_5 metadata snapshot
    db = CODEX / "state_5.sqlite"
    con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cut_epoch = int(dt.datetime(2026, 12, 24, 1, 33, tzinfo=dt.timezone.utc).timestamp())
    state_rows = [dict(r) for r in con.execute(
        "select id,created_at,updated_at,cwd,source,thread_source from threads where updated_at>=? order by updated_at",
        (cut_epoch,))]
    con.close()
    state_by_id = {r["id"]: r for r in state_rows}

    # index lines & duplicates
    idx_rows = []
    for i, line in enumerate((CODEX / "session_index.jsonl").read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        try:
            o = json.loads(line)
        except Exception:
            continue
        idx_rows.append({"line": i, "id": o.get("id"), "updated_at": o.get("updated_at")})
    idx_after = [r for r in idx_rows if (r.get("updated_at") or "") > CUT]

    included = []
    out_rows = []
    for sid, t in sorted(threads.items()):
        info = AES_ROOTS.get(sid)
        cwd = (state_by_id.get(sid) or {}).get("cwd", "")
        if info is None:
            # Unrelated (E12 etc.) recorded only in summary.
            continue
        kind, status, desc = info
        rows = t["rows"]
        if sid == "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3":
            rows_for_counts = [o for o in rows if (o.get("timestamp") or "") < ROUND2]
        else:
            rows_for_counts = rows if status != "excluded_current_rca" else []
        msg_count = tool_count = 0
        for o in rows_for_counts:
            pay = o.get("payload") if isinstance(o.get("payload"), dict) else {}
            if o.get("type") == "response_item":
                if pay.get("type") == "message" and pay.get("role") in ("user", "assistant"):
                    msg_count += 1
                if pay.get("type") in ("function_call", "custom_tool_call", "function_call_output"):
                    tool_count += 1
        ords = KEY_ORDS.get(sid, [])
        present = {o.get("ordinal") for o in rows}
        key_ords = [{"ordinal": x, "present_after_cutoff": x in present} for x in ords]
        rec = {
            "session_id": sid, "parent_id": t["parent_id"], "nickname": t["nickname"],
            "kind": kind, "classification": status, "description": desc,
            "cwd": cwd, "ts_min_utc": t["ts_min"], "ts_max_utc": t["ts_max"],
            "ordinal_min_scanned": t["ord_min"], "ordinal_max_scanned": t["ord_max"],
            "records_after_cutoff": len(rows), "included_records": len(rows_for_counts),
            "excluded_current_rca_records": len(rows) - len(rows_for_counts) if sid == "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3" or sid in CURRENT_EXCLUDED else 0,
            "message_records_included": msg_count, "tool_records_included": tool_count,
            "files": [os.path.basename(x) for x in t["files"]],
            "key_ordinals": key_ords,
            "locator_scheme": f"{sid}#ordinal=<N>",
        }
        out_rows.append(rec)
        if status in ("included",):
            included.append(rec)

    # deterministic JSONL ordering: included first, then time
    out_rows.sort(key=lambda r: (0 if r["classification"] == "included" else 1 if r["classification"] == "mixed" else 2, r["ts_min_utc"] or ""))
    (LANE / "new-sessions.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out_rows), encoding="utf-8", newline="\n")

    # Unrelated session identifiers for audit
    unrelated = []
    for sid, t in sorted(threads.items()):
        if sid not in AES_ROOTS:
            unrelated.append({"session_id": sid, "parent_id": t["parent_id"], "nickname": t["nickname"],
                              "records_after_cutoff": len(t["rows"]), "cwd": (state_by_id.get(sid) or {}).get("cwd", "")})
    summary = {
        "schema_version": 1, "task": "T05 sessions-intent incremental scan",
        "lower_cutoff_exclusive": CUT, "session_cutoff_inclusive": END,
        "round2_root_exclusion_after": ROUND2, "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": {
            "session_files_scanned": len(files),
            "session_index_lines": len(idx_rows), "session_index_rows_after_cutoff": len(idx_after),
            "state_sqlite_threads_updated_after_cutoff": len(state_rows),
            "state_sqlite_max_updated_utc": dt.datetime.fromtimestamp(max(r["updated_at"] for r in state_rows), dt.timezone.utc).isoformat() if state_rows else None,
        },
        "threads_with_records_after_cutoff_all": len(all_after),
        "aes_topic_logical_threads": len(out_rows),
        "aes_topic_included": sum(1 for r in out_rows if r["classification"] == "included"),
        "aes_topic_mixed": sum(1 for r in out_rows if r["classification"] == "mixed"),
        "aes_topic_excluded_current_rca": sum(1 for r in out_rows if r["classification"] == "excluded_current_rca"),
        "unrelated_excluded_threads": len(unrelated),
        "unrelated_excluded": unrelated,
        "included_session_ids": [r["session_id"] for r in out_rows if r["classification"] == "included"],
        "mixed_session_ids": [r["session_id"] for r in out_rows if r["classification"] == "mixed"],
        "excluded_current_rca_session_ids": [r["session_id"] for r in out_rows if r["classification"] == "excluded_current_rca"],
        "fresh_host_cache_scan_time_note": {
            "path": "C:/Users/user/.codex/plugins/cache/aes-current-v100-20261224",
            "mtime_utc": "2026-12-24T02:19:20Z",
            "outside_session_cutoff": True,
            "versions": {"aes": "1.0.0", "ckrs": "0.7.0", "pa-ases-blueprint-compiler": "0.5.0", "pa-ases-fde-stack": "0.4.0"},
        },
    }
    (LANE / "evidence").mkdir(exist_ok=True)
    (LANE / "evidence" / "scan-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # curated redacted raw excerpts for key ordinals
    raw_lines = ["# Redacted selected session evidence (T05)\n",
                 f"window=({CUT}, {END}] round2_root_excluded_after={ROUND2}\n"]
    for sid in ["01a2a379-81fe-78e3-a254-c21002732e9f", "01a2a5c2-6af7-7510-8785-9c9af83a1268",
                "01a2a5b8-3eb4-7e33-bb3c-97db0f62f47c"]:
        t = threads.get(sid)
        if not t:
            continue
        by_ord = {o.get("ordinal"): o for o in t["rows"]}
        outputs = {}
        for o in t["rows"]:
            pay = o.get("payload") if isinstance(o.get("payload"), dict) else {}
            if pay.get("type") == "function_call_output" and pay.get("call_id"):
                outputs[pay["call_id"]] = o
        for od in KEY_ORDS.get(sid, []):
            o = by_ord.get(od)
            if not o:
                continue
            pay = o.get("payload") if isinstance(o.get("payload"), dict) else {}
            raw_lines.append(f"\n## {sid}#ordinal={od} ts={o.get('timestamp')} type={pay.get('type') or pay.get('role')}\n")
            if o.get("type") == "response_item" and pay.get("type") in ("function_call", "custom_tool_call"):
                args = pay.get("arguments") or pay.get("input") or ""
                raw_lines.append("CALL " + clip(str(args), 1400) + "\n")
                out = outputs.get(pay.get("call_id"))
                if out:
                    raw_lines.append(f"OUT ord={out.get('ordinal')}\n" + redact(out.get("payload", {}).get("output", ""))[:3200] + "\n")
            elif o.get("type") == "response_item" and pay.get("type") == "message":
                raw_lines.append(redact(text_of(pay.get("content")))[:6000] + "\n")
            else:
                raw_lines.append(clip(json.dumps(pay, ensure_ascii=False), 600) + "\n")
    (LANE / "evidence" / "selected-session-evidence-redacted.txt").write_text(
        "".join(raw_lines), encoding="utf-8", newline="\n")
    print(json.dumps({k: summary[k] for k in ["threads_with_records_after_cutoff_all","aes_topic_logical_threads","aes_topic_included","aes_topic_mixed","aes_topic_excluded_current_rca","unrelated_excluded_threads"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
