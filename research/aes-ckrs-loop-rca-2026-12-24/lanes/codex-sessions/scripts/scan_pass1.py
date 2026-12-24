#!/usr/bin/env python3
"""Pass 1: parallel, read-only scan of Codex rollout JSONL files.

Outputs a compact catalog used to audit inclusion/exclusion decisions.
No message/tool-output body is written to disk; only short redacted snippets.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

CODEX = Path(r"C:\Users\user\.codex")
SESSIONS = CODEX / "sessions"
INDEX = CODEX / "session_index.jsonl"
DB = CODEX / "state_5.sqlite"
LANE = Path(__file__).resolve().parents[1]
OUT = LANE / "_pass1.json"
CUTOFF = os.environ.get("AES_TASK03_CUTOFF", "2026-12-24T01:33:00Z")

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\b(?:sk|pk)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)(?:token|password|passwd|secret|authorization|api[_-]?key)\s*[:=]\s*[^\s,;\"']+"), "[REDACTED_CREDENTIAL]"),
    (re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{12,}"), "Bearer [REDACTED]"),
]

TERMS = {
    "ambp": r"\bambp\b",
    "aes_ambp": r"aes[\s_\-]{0,3}ambp|aes.{0,80}ambp",
    "fullstack": r"全棧|全栈|full[\s\-]?stack",
    "aes_fullstack": r"aes.{0,20}(?:全棧|全栈|full[\s\-]?stack)|(?:全棧|全栈|full[\s\-]?stack).{0,20}aes",
    "inner_chain": r"內鏈|内链|inner[\s\-]?chain",
    "ckrs": r"ckrs",
    "compiler": r"blueprint[\s_\-]?compiler|編譯器|编译器|\bcompiler\b",
    "fde": r"\bfde\b|fde[\s_\-]?stack|fde-stack",
    "apgge": r"apgge",
    "cnpgp": r"cnpgp",
    "hermes": r"hermes",
    "micro_refactor": r"微重構|微重构|全域整合|全域面|global.{0,12}refactor",
    "aes_v1": r"aes\s*v?1\.0\.0|aes[_\s\-]?1\.0\.0",
    "ambp_r14": r"r14|2026\.12\.23-r14",
    "git_status": r"git\s+status|git diff|git log",
    "git_commit": r"git\s+commit|commit\s+-m",
    "git_push": r"git\s+push|gh\s+release|gh\s+repo|git\s+tag",
    "plugin_add": r"codex\s+plugin\s+(?:add|install|remove|list)|plugin\s+add|plugin-dist|plugin_dist",
    "plugin_cache": r"plugins[\\/]+cache|plugin cache|cache[\\/]+.*(?:ckrs|compiler|fde|aes)",
    "zip": r"\.zip\b|Compress-Archive|zipfile|zip",
    "pytest": r"pytest|unittest|test_.*\.py|cases\.tsv",
}
TERM_RE = {k: re.compile(v, re.I) for k, v in TERMS.items()}
CMD_RE = re.compile(
    r"(?i)(git\s+(?:status|diff|log|add|commit|push|tag|branch|remote)|gh\s+(?:release|repo|api)|codex\s+plugin|plugin-dist|plugins?[\\/]+cache|pytest|python\s+.*(?:pytest|verify|test)|compress-archive|\.zip\b|copy-item|install|plugin\.json)",
)


def redact(s: str) -> str:
    out = s
    for rx, repl in SECRET_PATTERNS:
        out = rx.sub(repl, out)
    return out


def clip(s: str, n: int = 320) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = redact(s)
    return s[:n] + ("…" if len(s) > n else "")


def content_text(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    if isinstance(content, list):
        for c in content:
            if isinstance(c, str):
                parts.append(c)
            elif isinstance(c, dict):
                for key in ("text", "input_text", "output_text", "content"):
                    val = c.get(key)
                    if isinstance(val, str):
                        parts.append(val)
                        break
    return "\n".join(parts)


def clean_user_text(text: str) -> str:
    """Remove pure client-injected context from a user message."""
    t = text
    t = re.sub(r"(?is)<environment_context>.*?</environment_context>", "", t)
    t = re.sub(r"(?is)<codex_apps_client_time_context>.*?</codex_apps_client_time_context>", "", t)
    t = re.sub(r"(?is)<permissions instructions>.*?</permissions instructions>", "", t)
    t = re.sub(r"(?is)<app-context>.*?</app-context>", "", t)
    return t.strip()


def scan_file(p: Path):
    meta = {}
    metas = []
    cwd_set = []
    sid_set = []
    ts_min = None
    ts_max = None
    ord_min = None
    ord_max = None
    roles = Counter()
    msg_count = Counter()
    tool_names = Counter()
    tool_calls = 0
    text_all = []
    user_msgs = []
    assistant_tail = []
    signal_msgs = []
    cmd_hits = []
    parse_errors = 0
    line_count = 0
    with p.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line_count += 1
            try:
                o = json.loads(line)
            except Exception:
                parse_errors += 1
                continue
            # Deterministic snapshot boundary for the moving active session.
            if CUTOFF and o.get("timestamp") and o.get("timestamp") > CUTOFF:
                continue
            typ = o.get("type")
            pay = o.get("payload") or {}
            ts = o.get("timestamp")
            ordinal = o.get("ordinal")
            if ts:
                if ts_min is None or ts < ts_min:
                    ts_min = ts
                if ts_max is None or ts > ts_max:
                    ts_max = ts
            if isinstance(ordinal, int):
                if ord_min is None or ordinal < ord_min:
                    ord_min = ordinal
                if ord_max is None or ordinal > ord_max:
                    ord_max = ordinal
            if typ == "session_meta":
                metas.append({
                    "id": pay.get("id"),
                    "session_id": pay.get("session_id"),
                    "timestamp": pay.get("timestamp"),
                    "cwd": pay.get("cwd"),
                    "parent_thread_id": pay.get("parent_thread_id"),
                    "forked_from_id": pay.get("forked_from_id"),
                    "agent_nickname": pay.get("agent_nickname"),
                    "agent_role": pay.get("agent_role"),
                    "source": pay.get("source"),
                    "thread_source": pay.get("thread_source"),
                    "originator": pay.get("originator"),
                    "cli_version": pay.get("cli_version"),
                    "model_provider": pay.get("model_provider"),
                    "runtime_workspace_roots": pay.get("runtime_workspace_roots"),
                    "history_mode": pay.get("history_mode"),
                    "history_base": pay.get("history_base"),
                })
                if pay.get("cwd"):
                    cwd_set.append(pay["cwd"])
                if pay.get("session_id"):
                    sid_set.append(pay["session_id"])
                continue
            if typ == "turn_context":
                if pay.get("cwd"):
                    cwd_set.append(pay["cwd"])
                continue
            if typ == "response_item":
                ptype = pay.get("type")
                if ptype == "message":
                    role = pay.get("role")
                    roles[role or "unknown"] += 1
                    if role in ("user", "assistant"):
                        txt = content_text(pay.get("content"))
                        msg_count[role] += 1
                        if role == "user":
                            clean = clean_user_text(txt)
                            if clean:
                                user_msgs.append({"ordinal": ordinal, "timestamp": ts, "text": clean})
                        else:
                            assistant_tail.append({"ordinal": ordinal, "timestamp": ts, "text": txt})
                            if len(assistant_tail) > 8:
                                assistant_tail = assistant_tail[-8:]
                        text_all.append(txt)
                        # Retain only messages carrying corpus-relevant terms.
                        low = txt.lower()
                        if any(k in low for k in (
                            "ambp", "全棧", "全栈", "內鏈", "内链", "aes", "ckrs",
                            "compiler", "fde", "plugin", "微重構", "施工", "發布",
                        )):
                            signal_msgs.append({
                                "ordinal": ordinal, "timestamp": ts, "role": role,
                                "text": clip(txt, 900),
                            })
                            if len(signal_msgs) > 80:
                                signal_msgs = signal_msgs[-80:]
                elif ptype in ("function_call", "custom_tool_call", "local_shell_call"):
                    tool_calls += 1
                    name = pay.get("name") or ptype
                    tool_names[name] += 1
                    raw = pay.get("arguments") or pay.get("input") or pay.get("action") or ""
                    if not isinstance(raw, str):
                        raw = json.dumps(raw, ensure_ascii=False)
                    # command/arg text participates in keyword scoring
                    text_all.append(raw)
                    if CMD_RE.search(raw):
                        # Keep a short redacted snippet, never env/credential-bearing full text.
                        cmd_hits.append({
                            "ordinal": ordinal, "timestamp": ts, "name": name,
                            "snippet": clip(raw, 420), "raw_len": len(raw),
                        })
                        if len(cmd_hits) > 120:
                            cmd_hits = cmd_hits[-120:]
                elif ptype == "web_search_call":
                    tool_calls += 1
                    tool_names["web_search"] += 1
    all_text = "\n".join(text_all)
    kw = {k: len(rx.findall(all_text)) for k, rx in TERM_RE.items()}
    # Sample user messages: first 3 substantive + keyword-bearing + last 2, dedup.
    user_sample = []
    seen_ord = set()
    for idx, m in enumerate(user_msgs):
        if idx < 3 or idx >= len(user_msgs) - 2 or TERM_RE["ambp"].search(m["text"]) or TERM_RE["aes_fullstack"].search(m["text"]):
            if m["ordinal"] not in seen_ord:
                seen_ord.add(m["ordinal"])
                user_sample.append({
                    "ordinal": m["ordinal"], "timestamp": m["timestamp"],
                    "text": clip(m["text"], 900),
                })
        if len(user_sample) >= 18:
            break
    first_meta = metas[0] if metas else {}
    return {
        "file": str(p),
        "file_name": p.name,
        "file_size": p.stat().st_size,
        "line_count": line_count,
        "parse_errors": parse_errors,
        "metas": metas,
        "meta0": first_meta,
        "meta_count": len(metas),
        "cwd_set": sorted(set(cwd_set)),
        "session_id_set": sorted(set(sid_set)),
        "ts_min": ts_min,
        "ts_max": ts_max,
        "ord_min": ord_min,
        "ord_max": ord_max,
        "roles": dict(roles),
        "msg_count": dict(msg_count),
        "tool_calls": tool_calls,
        "tool_names": dict(tool_names),
        "kw": kw,
        "first_user": clip(user_msgs[0]["text"], 600) if user_msgs else "",
        "last_user": clip(user_msgs[-1]["text"], 500) if user_msgs else "",
        "user_samples": user_sample,
        "signal_samples": signal_msgs[-25:],
        "assistant_tail": [
            {"ordinal": x["ordinal"], "timestamp": x["timestamp"], "text": clip(x["text"], 600)}
            for x in assistant_tail[-3:]
        ],
        "cmd_hits": cmd_hits[-80:],
    }


def main():
    files = sorted(SESSIONS.rglob("*.jsonl"))
    print(f"scanning {len(files)} files ...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        records = list(ex.map(scan_file, files, chunksize=4))
    by_id = defaultdict(list)
    for r in records:
        tid = (r.get("meta0") or {}).get("id") or r["file_name"]
        by_id[tid].append(r)
    index_titles = {}
    if INDEX.exists():
        for line in INDEX.read_text(encoding="utf-8").splitlines():
            try:
                o = json.loads(line)
            except Exception:
                continue
            index_titles[o.get("id")] = {"thread_name": o.get("thread_name"), "updated_at": o.get("updated_at")}
    sqlite_rows = {}
    if DB.exists():
        con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        for row in con.execute(
            "select id,title,cwd,rollout_path,created_at,updated_at,thread_source,agent_nickname,agent_role,source,git_sha,git_branch,first_user_message from threads"
        ):
            sqlite_rows[row["id"]] = {k: row[k] for k in row.keys()}
        con.close()
    sessions = {}
    for tid, recs in by_id.items():
        recs = sorted(recs, key=lambda x: (x.get("ts_min") or "", x["file_name"]))
        def norm_cwd(c):
            if not c:
                return c
            return re.sub(r"^\\\\\?\\", "", c)
        cwds = []
        for r in recs:
            for c in r["cwd_set"]:
                nc = norm_cwd(c)
                if nc and nc not in cwds:
                    cwds.append(nc)
        meta0 = recs[0]["meta0"]
        kw = Counter()
        roles = Counter()
        msg_count = Counter()
        tool_names = Counter()
        tool_calls = 0
        for r in recs:
            kw.update(r["kw"])
            roles.update(r["roles"])
            msg_count.update(r["msg_count"])
            tool_names.update(r["tool_names"])
            tool_calls += r["tool_calls"]
        sigs = []
        for r in recs:
            sigs.extend(r["signal_samples"])
        sigs = sorted(sigs, key=lambda x: (x.get("timestamp") or "", x.get("ordinal") or 0))[-40:]
        user_samples = []
        for r in recs:
            user_samples.extend(r.get("user_samples", []))
        user_samples = user_samples[:24]
        cmd_hits = []
        for r in recs:
            cmd_hits.extend(r.get("cmd_hits", []))
        cmd_hits = cmd_hits[-120:]
        sqlr = sqlite_rows.get(tid)
        sidx = index_titles.get(tid)
        title = None
        title_source = None
        if sidx and sidx.get("thread_name"):
            title = sidx["thread_name"]
            title_source = "session_index.thread_name"
        elif sqlr and sqlr.get("title"):
            title = sqlr["title"]
            title_source = "state_5.threads.title"
            if len(title) > 180:
                title = title[:180] + "…"
        elif recs[0].get("first_user"):
            title = recs[0]["first_user"][:180]
            title_source = "first_user_message"
        session = {
            "session_id": tid,
            "metadata_session_id": meta0.get("session_id"),
            "parent_thread_id": meta0.get("parent_thread_id"),
            "forked_from_id": meta0.get("forked_from_id"),
            "agent_nickname": meta0.get("agent_nickname"),
            "agent_role": meta0.get("agent_role"),
            "cwd": cwds[0] if cwds else None,
            "cwd_set": cwds,
            "runtime_workspace_roots": meta0.get("runtime_workspace_roots"),
            "title": title,
            "title_source": title_source,
            "index": sidx,
            "sqlite_rollout_path": norm_cwd(sqlr.get("rollout_path")) if sqlr else None,
            "created_at": (recs[0].get("ts_min") or meta0.get("timestamp")),
            "updated_at": max((r.get("ts_max") or "") for r in recs) if recs else None,
            "meta_timestamp": meta0.get("timestamp"),
            "source": meta0.get("source"),
            "thread_source": meta0.get("thread_source") or (sqlr.get("thread_source") if sqlr else None),
            "originator": meta0.get("originator"),
            "cli_version": meta0.get("cli_version"),
            "model_provider": meta0.get("model_provider"),
            "sqlite_created_at": sqlr.get("created_at") if sqlr else None,
            "sqlite_updated_at": sqlr.get("updated_at") if sqlr else None,
            "files": [
                {
                    "file": r["file"],
                    "file_name": r["file_name"],
                    "file_size": r["file_size"],
                    "line_count": r["line_count"],
                    "parse_errors": r["parse_errors"],
                    "meta_count": r["meta_count"],
                    "ts_min": r["ts_min"],
                    "ts_max": r["ts_max"],
                    "ord_min": r["ord_min"],
                    "ord_max": r["ord_max"],
                    "history_base": (r["meta0"] or {}).get("history_base"),
                }
                for r in recs
            ],
            "roles": dict(roles),
            "msg_count": msg_count,
            "tool_calls": tool_calls,
            "tool_names": dict(tool_names),
            "kw": dict(kw),
            "first_user": recs[0].get("first_user"),
            "last_user": recs[-1].get("last_user"),
            "user_samples": user_samples,
            "signal_samples": sigs,
            "assistant_tail": recs[-1].get("assistant_tail", []),
            "cmd_hits": cmd_hits,
        }
        sessions[tid] = session
    out = {
        "snapshot_cutoff_utc": CUTOFF,
        "source_root": str(SESSIONS),
        "file_count": len(files),
        "unique_session_count": len(sessions),
        "multi_file_threads": {
            k: [x["file_name"] for x in v] for k, v in by_id.items() if len(v) > 1
        },
        "index_entry_count": len(index_titles),
        "sqlite_thread_count": len(sqlite_rows),
        "sessions": sessions,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT, "sessions", len(sessions), "files", len(files), flush=True)


if __name__ == "__main__":
    main()
