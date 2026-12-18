from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"<V2_ROOT>")
SESSIONS = Path(r"<CODEX_HOME>\sessions")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def find_rollout(agent_id: str) -> Path:
    found = sorted(SESSIONS.rglob(f"rollout-*{agent_id}*.jsonl"))
    if not found:
        raise SystemExit(f"rollout not found for {agent_id}")
    return found[-1]


def parse_rollout(rollout: Path) -> dict:
    events = []
    with rollout.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            if ev.get("timestamp"):
                events.append(ev)
    tokens = []
    calls = []
    for ev in events:
        p = ev.get("payload") or {}
        if ev.get("type") == "event_msg" and p.get("type") == "token_count":
            info = p.get("info") or {}
            u = info.get("total_token_usage") or info.get("last_token_usage") or {}
            total = u.get("total_tokens")
            if total is None:
                total = int(u.get("input_tokens") or 0) + int(u.get("output_tokens") or 0)
            tokens.append({"ts": parse_ts(ev["timestamp"]), "total": int(total)})
        if ev.get("type") == "response_item" and p.get("type") in ("function_call", "custom_tool_call"):
            a = p.get("arguments")
            if a is None:
                a = p.get("input") or ""
            if not isinstance(a, str):
                a = json.dumps(a, ensure_ascii=False)
            calls.append({"ts": parse_ts(ev["timestamp"]), "name": str(p.get("name") or ""), "args": a})
    return {
        "first_ts": parse_ts(events[0]["timestamp"]) if events else None,
        "tokens": tokens, "calls": calls, "rollout_sha256": sha(rollout),
    }


def segment(parsed: dict, answer_dir: Path, task_ids: list[str], agent_id: str) -> dict:
    paths = []
    for tid in task_ids:
        p = answer_dir / f"{tid}.json"
        if not p.is_file():
            raise SystemExit(f"missing answer {p}")
        paths.append((datetime.fromtimestamp(p.stat().st_mtime, timezone.utc), tid, p))
    paths.sort(key=lambda x: x[0])
    out = {}
    prev_time = parsed["first_ts"]
    prev_total = 0
    for mtime, tid, p in paths:
        cand = [e for e in parsed["tokens"] if e["ts"] >= mtime]
        ev = cand[0] if cand else parsed["tokens"][-1]
        fallback = False
        if ev["total"] < prev_total:
            ev = parsed["tokens"][-1]
            fallback = True
        tokens = max(1, ev["total"] - prev_total)
        wall = max(0.001, (ev["ts"] - prev_time).total_seconds())
        seg_calls = [c for c in parsed["calls"] if prev_time < c["ts"] <= ev["ts"]]
        searches = 0
        opens = 0
        for c in seg_calls:
            a = c["args"].lower()
            if "qmd-search" in a or " rg " in a or "select-string" in a or "get-childitem" in a or "search" in c["name"].lower():
                searches += 1
            if "get-content" in a or "read" in a or "apply_patch" in c["name"].lower() or "apply_patch" in a:
                opens += 1
        boundary_traceable = (not fallback) and bool(cand)
        out[tid] = {
            "wall_seconds": round(wall, 4), "tokens": int(tokens), "usd": 0.0,
            "searches": int(searches), "opens": int(opens),
            "answer_sha256": sha(p),
            "answer_mtime_utc": mtime.isoformat(timespec="microseconds"),
            "boundary_prev_cumulative_tokens": int(prev_total),
            "boundary_cumulative_tokens": int(ev["total"]),
            "boundary_prev_time_utc": prev_time.isoformat(timespec="microseconds"),
            "boundary_time_utc": ev["ts"].isoformat(timespec="microseconds"),
            "boundary_traceable": bool(boundary_traceable),
            "batch_agent_id": agent_id,
            "rollout_sha256": parsed["rollout_sha256"],
            "telemetry_basis": "HOST_SUBAGENT_ROLLOUT_TOKEN_COUNT_AND_ANSWER_MTIME_BOUNDARY",
        }
        prev_time = ev["ts"]
        prev_total = ev["total"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True)
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--answer-root", required=True)
    ap.add_argument("--out", required=True)
    ns = ap.parse_args()
    jobs = json.loads(Path(ns.jobs).read_text(encoding="utf-8"))
    ledger = {}
    for line in Path(ns.ledger).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        ledger[obj["batch_id"]] = obj
    out: dict = {}
    for job in jobs:
        bid = job["batch_id"]
        entry = ledger.get(bid)
        if not entry:
            raise SystemExit(f"missing ledger entry {bid}")
        rep_key = f"repeat-{int(job['repeat'])}"
        out.setdefault(rep_key, {})
        if "segments" in entry:
            for seg in entry["segments"]:
                aid = seg["agent_id"]
                parsed = parse_rollout(find_rollout(aid))
                tids = seg["task_ids"]
                d = Path(ns.answer_root) / rep_key
                out[rep_key].update(segment(parsed, d, tids, aid))
        else:
            aid = entry["agent_id"]
            parsed = parse_rollout(find_rollout(aid))
            d = Path(ns.answer_root) / rep_key
            out[rep_key].update(segment(parsed, d, job["task_ids"], aid))
    Path(ns.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mode": ns.mode, "out": ns.out, "tasks": {k: len(v) for k, v in out.items()}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
