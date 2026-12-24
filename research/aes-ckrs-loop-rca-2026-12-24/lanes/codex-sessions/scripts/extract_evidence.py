#!/usr/bin/env python3
"""Pass 2: rescan included sessions and extract decision/tool evidence.

Only compact, redacted evidence snippets are written; full tool outputs are not
copied. Credential-like strings are replaced before persistence.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
PASS1 = LANE / "_pass1.json"
OUT = LANE / "_pass2_evidence.json"
CUTOFF = os.environ.get("AES_TASK03_CUTOFF", "2026-12-24T01:33:00Z")

INCLUDED_ROOTS = {
    "01a28c81-e809-7531-a9d3-bd2b83eebafb",
    "01a28f3c-b296-7fc0-81c7-b1490fbc36ab",
    "01a29639-b74f-7f61-9e0a-f711056090cc",
    "01a2976a-c390-7e72-a339-7ba82b9a1a15",
    "01a298aa-a80b-7122-84a7-a2fddecfd1ce",
    "01a29b21-28d8-7030-a305-b80b25378887",
    "01a2a1a2-fad0-70e1-8007-55049b5f0ceb",
    "01a2a2e1-62d1-7c02-ae47-708916e2a236",
    "01a2a32c-7ec7-7b12-bf4e-cabef32b5485",
    "01a2a379-81fe-78e3-a254-c21002732e9f",
}
PA_ASES_ONLY_CHILDREN_PREFIX = "01a28c88"

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"(?i)\b(?:sk|pk)-[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)(?:token|password|passwd|secret|authorization|api[_-]?key)\s*[:=]\s*[^\s,;\"']+"), "[REDACTED_CREDENTIAL]"),
    (re.compile(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]{12,}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)C:\\Users\\user\\\.codex\\auth\.json"), "[AUTH_PATH_REDACTED]"),
]

SELECT_CMD_RE = re.compile(
    r"(?i)(?:"
    r"git\s+(?:status|diff|log|show|add|commit|push|tag|branch|remote|rev-parse|checkout|switch|fetch|merge|reset|clean)"
    r"|gh\s+(?:release|repo|api)"
    r"|codex\s+plugin"
    r"|plugin-dist"
    r"|plugins?[\\/]+cache"
    r"|compress-archive|\.zip\b|zipfile"
    r"|pytest|unittest|verify|fsar|manifest|doctor|tests[\\/]|cases\.tsv"
    r"|sha256sum|get-filehash"
    r"|python(?:\.exe)?\s+(?:-B\s+)?(?:-m\s+)?(?:pytest|aes|pa_ases|cnpgp|build|twine|pip)"
    r")",
)

INTEREST_RE = re.compile(
    r"(?i)(?:passed|failed|error|exception|collected|exit\s*code|"
    r"\bOK\b|\bPASS\b|\bFAIL\b|\bHOLD\b|\bACCEPT\b|\bREJECT\b|blocker|verdict|"
    r"commit|branch|push|upstream|remote:|->|"
    r"insertion|deletion|files?\s+changed|create\s+mode|rename|"
    r"working tree|clean|modified:|untracked|nothing to commit|"
    r"version|plugin|ckrs|blueprint|compiler|\bfde\b|marketplace|"
    r"installed|enabled|disabled|cache|"
    r"\.zip\b|sha-?256|digest|manifest|"
    r"\"name\"|\"version\"|"
    r"https?://github\.com|"
    r"tests? completed|warnings?|skipped|deselected|"
    r"修订|修補|推送|提交|版本|安裝|外掛|測試|通過|失敗|阻斷)",
)


def redact(s: str) -> str:
    out = s
    for rx, repl in SECRET_PATTERNS:
        out = rx.sub(repl, out)
    return out


def clip(s: str, n: int) -> str:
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
    t = text
    t = re.sub(r"(?is)<environment_context>.*?</environment_context>", "", t)
    t = re.sub(r"(?is)<codex_apps_client_time_context>.*?</codex_apps_client_time_context>", "", t)
    t = re.sub(r"(?is)<permissions instructions>.*?</permissions instructions>", "", t)
    t = re.sub(r"(?is)<app-context>.*?</app-context>", "", t)
    return t.strip()


def parse_cmd_args(name: str, raw) -> tuple[str, str]:
    if not isinstance(raw, str):
        raw = json.dumps(raw, ensure_ascii=False)
    cmd = raw
    workdir = ""
    if name in ("exec_command", "write_stdin", "function_call"):
        try:
            o = json.loads(raw)
            if isinstance(o, dict):
                if isinstance(o.get("cmd"), str):
                    cmd = o["cmd"]
                elif isinstance(o.get("chars"), str):
                    cmd = o["chars"]
                    name = "write_stdin"
                workdir = o.get("workdir") or ""
        except Exception:
            pass
    return cmd, workdir


def process_output(out: str):
    text = out or ""
    exit_code = None
    m = re.search(r"Process exited with code (-?\d+)", text)
    if m:
        exit_code = int(m.group(1))
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines() if ln.strip()]
    # strip exec wrapper header lines
    lines = [ln for ln in lines if not ln.startswith(("Chunk ID:", "Wall time:", "Process exited with code", "Original token count:", "Output:"))]
    matched = [ln for ln in lines if INTEREST_RE.search(ln)]
    if len(matched) > 28:
        # favor final lines plus first lines; tests summary often at end
        matched = matched[:10] + ["…"] + matched[-18:]
    first = lines[:4]
    return {
        "exit_code": exit_code,
        "line_count": len(lines),
        "first_lines": [clip(x, 240) for x in first],
        "matched_lines": [clip(x, 260) for x in matched],
    }


def scan_session(sid: str, session: dict):
    files = [Path(f["file"]) for f in session["files"]]
    messages = []
    tool_evidence = []
    patch_targets = []
    patch_counts = {}
    pending = {}
    tool_calls_total = 0
    tool_outputs_total = 0
    seen_msg = set()
    for p in files:
        with p.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if CUTOFF and o.get("timestamp") and o.get("timestamp") > CUTOFF:
                    continue
                if o.get("type") != "response_item":
                    continue
                pay = o.get("payload") or {}
                ordinal = o.get("ordinal")
                ts = o.get("timestamp")
                ptype = pay.get("type")
                if ptype == "message":
                    role = pay.get("role")
                    if role not in ("user", "assistant"):
                        continue
                    key = (ordinal, ts, role)
                    if key in seen_msg:
                        continue
                    seen_msg.add(key)
                    txt = content_text(pay.get("content"))
                    if role == "user":
                        txt = clean_user_text(txt)
                    if not txt.strip():
                        continue
                    messages.append({
                        "file": str(p),
                        "ordinal": ordinal,
                        "timestamp": ts,
                        "role": role,
                        "text": redact(txt),
                        "len": len(txt),
                    })
                elif ptype in ("function_call", "custom_tool_call", "local_shell_call"):
                    tool_calls_total += 1
                    name = pay.get("name") or ptype
                    raw = pay.get("arguments") or pay.get("input") or pay.get("action") or ""
                    call_id = pay.get("call_id")
                    if name == "apply_patch":
                        text = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
                        for pm in re.finditer(r"^\*\*\* (Add|Update|Delete|Move to) File: (.+?)\s*$", text, re.M):
                            kind, target = pm.group(1), pm.group(2).strip()
                            patch_counts[target] = patch_counts.get(target, 0) + 1
                            if len(patch_targets) < 800:
                                patch_targets.append({
                                    "file": str(p), "ordinal": ordinal, "timestamp": ts,
                                    "kind": kind, "target": target,
                                })
                        continue
                    cmd, workdir = parse_cmd_args(name, raw)
                    is_selected = bool(SELECT_CMD_RE.search(cmd)) or name == "write_stdin"
                    if not is_selected:
                        continue
                    rec = {
                        "file": str(p),
                        "ordinal": ordinal,
                        "timestamp": ts,
                        "name": name,
                        "call_id": call_id,
                        "workdir": workdir,
                        "command": clip(cmd, 900),
                        "command_len": len(cmd),
                    }
                    if call_id:
                        pending[call_id] = rec
                    # output may never arrive; attach placeholder later
                    tool_evidence.append(rec)
                elif ptype in ("function_call_output", "custom_tool_call_output"):
                    tool_outputs_total += 1
                    call_id = pay.get("call_id")
                    rec = pending.pop(call_id, None) if call_id else None
                    if rec is None:
                        continue
                    out = pay.get("output")
                    if not isinstance(out, str):
                        out = json.dumps(out, ensure_ascii=False)
                    rec["output"] = process_output(out)
    messages.sort(key=lambda x: (x["timestamp"] or "", x["ordinal"] if isinstance(x["ordinal"], int) else 0))
    # Drop tool records without output? Keep them; they may be apply_patch or calls interrupted.
    # Cap per session to keep scratch bounded, preserving last records and high-value ones.
    def priority(r):
        c = r["command"].lower()
        s = 0
        if re.search(r"git\s+(commit|push|tag|remote|status|diff|log)", c):
            s += 5
        if "codex plugin" in c or "plugin-dist" in c or ".zip" in c or "compress-archive" in c:
            s += 4
        if "pytest" in c or "fsar" in c or "verify" in c or "doctor" in c:
            s += 3
        if r.get("workdir"):
            s += 1
        return s
    if len(tool_evidence) > 450:
        # Keep last 250 plus highest-priority first 200 by priority/ordinal
        ranked = sorted(tool_evidence, key=lambda r: (priority(r), r["ordinal"] if isinstance(r["ordinal"], int) else -1), reverse=True)[:220]
        keep_ids = {id(x) for x in ranked}
        trimmed = [x for x in tool_evidence[-260:] if id(x) not in keep_ids]
        tool_evidence = sorted(trimmed + ranked, key=lambda r: (r["timestamp"] or "", r["ordinal"] if isinstance(r["ordinal"], int) else 0))
    return {
        "session_id": sid,
        "messages": messages,
        "tool_evidence": tool_evidence,
        "patch_targets": patch_targets,
        "patch_counts": patch_counts,
        "tool_calls_total": tool_calls_total,
        "tool_outputs_total": tool_outputs_total,
        "message_count": len(messages),
    }


def main():
    p1 = json.loads(PASS1.read_text(encoding="utf-8"))
    selected = []
    for sid, s in p1["sessions"].items():
        if s["metadata_session_id"] not in INCLUDED_ROOTS:
            continue
        if s["thread_source"] == "guardian_review":
            continue
        if s["thread_source"] == "subagent" and sid.startswith(PA_ASES_ONLY_CHILDREN_PREFIX):
            continue
        selected.append((sid, s))
    print("included sessions to scan:", len(selected), flush=True)
    results = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(scan_session, sid, s): sid for sid, s in selected}
        for fut in concurrent.futures.as_completed(futs):
            sid = futs[fut]
            try:
                results[sid] = fut.result()
            except Exception as e:
                print("ERR", sid, repr(e), flush=True)
                results[sid] = {"session_id": sid, "error": repr(e)}
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", OUT, "sessions", len(results), flush=True)


if __name__ == "__main__":
    main()
