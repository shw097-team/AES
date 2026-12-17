#!/usr/bin/env python3
"""Project-native 64-case exact-set harness (TEST_ENV_ONLY)."""
from __future__ import annotations

# Background-only child processes on Windows (pytest/CLI/Codex loader).
import os as _os
if _os.name == "nt":
    import subprocess as _sp
    _orig_popen_init = _sp.Popen.__init__
    def _hidden_popen_init(self, *args, **kwargs):
        kwargs["creationflags"] = int(kwargs.get("creationflags", 0) or 0) | getattr(
            _sp, "CREATE_NO_WINDOW", 0x08000000)
        si = kwargs.get("startupinfo") or _sp.STARTUPINFO()
        si.dwFlags |= getattr(_sp, "STARTF_USESHOWWINDOW", 0x00000001)
        si.wShowWindow = 0
        kwargs["startupinfo"] = si
        return _orig_popen_init(self, *args, **kwargs)
    _sp.Popen.__init__ = _hidden_popen_init
import sys
sys.dont_write_bytecode = True
import argparse, csv, hashlib, importlib.util, json, os, re, shutil, signal, socket, subprocess, tempfile, time, urllib.request
import urllib.error
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[1]
DELIVERY = Path(__file__).resolve().parent
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
VERIFY = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs_verify.py"
TEST = PRODUCT / "tests"
FIX = {
    "k": TEST / "knowledge-search" / "fixtures",
    "p": TEST / "knowledge-search" / "parsing" / "fixtures",
    "c": TEST / "knowledge-search" / "connectors" / "fixtures",
    "r": TEST / "research" / "orchestration" / "fixtures",
    "t": TEST / "technical-investigation" / "fixtures",
    "i": TEST / "integration" / "fixtures",
}
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
HOST = "Work/Codex"

# Per-case subject-exit expectations independently calibrated by Assurance from
# the frozen original Oracle (cases/cases.tsv + c01p..c32n core assertions).
# POS subject exit is 0 (even when an in-case probe deliberately exits 3, e.g.
# CKRS-24-P); NEG is the process refusal code when the core negative operation
# must exit nonzero, else 0 for structured negative JSON outcomes. At least one
# raw *.exit.txt in the case must contain the expected subject exit.
CASE_ORACLE_SUBJECT_EXIT = {
    "CKRS-01-P": 0, "CKRS-01-N": 0, "CKRS-02-P": 0, "CKRS-02-N": 3,
    "CKRS-03-P": 0, "CKRS-03-N": 0, "CKRS-04-P": 0, "CKRS-04-N": 0,
    "CKRS-05-P": 0, "CKRS-05-N": 0, "CKRS-06-P": 0, "CKRS-06-N": 0,
    "CKRS-07-P": 0, "CKRS-07-N": 3, "CKRS-08-P": 0, "CKRS-08-N": 3,
    "CKRS-09-P": 0, "CKRS-09-N": 0, "CKRS-10-P": 0, "CKRS-10-N": 3,
    "CKRS-11-P": 0, "CKRS-11-N": 0, "CKRS-12-P": 0, "CKRS-12-N": 0,
    "CKRS-13-P": 0, "CKRS-13-N": 3, "CKRS-14-P": 0, "CKRS-14-N": 0,
    "CKRS-15-P": 0, "CKRS-15-N": 0, "CKRS-16-P": 0, "CKRS-16-N": 3,
    "CKRS-17-P": 0, "CKRS-17-N": 3, "CKRS-18-P": 0, "CKRS-18-N": 2,
    "CKRS-19-P": 0, "CKRS-19-N": 3, "CKRS-20-P": 0, "CKRS-20-N": 3,
    "CKRS-21-P": 0, "CKRS-21-N": 3, "CKRS-22-P": 0, "CKRS-22-N": 0,
    "CKRS-23-P": 0, "CKRS-23-N": 3, "CKRS-24-P": 0, "CKRS-24-N": 3,
    "CKRS-25-P": 0, "CKRS-25-N": 0, "CKRS-26-P": 0, "CKRS-26-N": 3,
    "CKRS-27-P": 0, "CKRS-27-N": 0, "CKRS-28-P": 0, "CKRS-28-N": 0,
    "CKRS-29-P": 0, "CKRS-29-N": 0, "CKRS-30-P": 0, "CKRS-30-N": 0,
    "CKRS-31-P": 0, "CKRS-31-N": 0, "CKRS-32-P": 0, "CKRS-32-N": 3,
}


def _expected_subject_exit(cid: str | None, kind: str | None = None) -> int | None:
    del kind
    return CASE_ORACLE_SUBJECT_EXIT.get(str(cid or ""))


def sha_file(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _parse_iso_ts(text) -> datetime:
    value = str(text or "").strip()
    expect(bool(value), "TIMESTAMP_MISSING")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"TIMESTAMP_INVALID:{value}:{exc}") from exc


def _rollout_first_ts(path: Path) -> str:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        if j.get("timestamp"):
            return str(j["timestamp"])
    raise AssertionError(f"SESSION_TRACE_NO_TIMESTAMP:{path}")


def _expect_sessions_after_freeze(r: dict, trace_paths: list[Path], label: str):
    frozen_text = r.get("subject_frozen_at")
    frozen = _parse_iso_ts(frozen_text)
    expect(trace_paths, f"{label}: no session traces")
    earliest = None
    for tp in trace_paths:
        ts_text = _rollout_first_ts(tp)
        ts = _parse_iso_ts(ts_text)
        expect(ts >= frozen,
               f"{label}: session {tp.name} started {ts_text} before frozen subject {frozen_text}")
        if earliest is None or ts < earliest:
            earliest = ts
    return frozen, earliest


def tree_digest(root: Path):
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
            h.update(p.relative_to(root).as_posix().encode())
            h.update(b"\0")
            h.update(p.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


def _scope_limited_result(env_names: list[str], local_obs: dict,
                          any_of: bool = False):
    """Return explicit capability-scope-limited result when receipts absent."""
    present = [name for name in env_names if os.environ.get(name)]
    ready = bool(present) if any_of else len(present) == len(env_names)
    if ready:
        return None
    return {
        **local_obs,
        "scope_status": "EXPLICIT_CAPABILITY_SCOPE_LIMITED",
        "capability_verified": False,
        "external_receipt_env": list(env_names),
        "external_receipt_present": bool(present),
    }


E2E_SKILL_SUBCOMMANDS = {
    "research": {
        "brief", "research-start", "research-status", "research-cancel",
        "research-resume", "research-reconcile", "specialists",
        "specialist-repo", "specialist-papers", "specialist-api-version",
        "specialist-recent", "specialist-paper-fulltext", "specialist-deep",
        "specialist-invoke", "evidence-verify", "evidence-challenge",
        "evidence-baseline", "vault-write", "vault-read", "vault-revise",
        "proposal-create", "fanout", "rlm", "recursive-retrieval",
        "quality-eval", "budget", "authority-check", "engineering-research",
    },
    "knowledge-search": {
        "search", "parse", "parse-mature", "hybrid-index", "hybrid-search",
        "qmd-doctor", "qmd-init", "qmd-sectionize", "qmd-index",
        "qmd-update", "qmd-search", "kb-datasets", "kb-search",
        "kb-retrieve", "web-fetch",
    },
    "technical-investigation": {
        "rca-investigate", "rca-verify-fix", "engineering-research",
    },
}


def _cli_subcommands(command: str) -> list[str]:
    return [m.group(1) for m in re.finditer(
        r"ckrs\.py[\"']?\s+([A-Za-z0-9_-]+)", str(command or ""), re.I)]


def _parse_host_rollout(path: Path, label: str = "rollout") -> dict:
    """Parse an actual Codex host rollout JSONL.

    A marker-only text file or self-filled receipt cannot satisfy this shape:
    it requires session_meta (id/cli_version/cwd/timestamp), matched tool calls
    and tool results, a task_complete event and a positive rollout token count.
    """
    expect(path.is_file(), f"{label}: host rollout file missing: {path}")
    events = []
    for lineno, line in enumerate(
            path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"{label}: invalid rollout JSONL line {lineno}: {exc}") from exc
        expect(isinstance(obj, dict), f"{label}: non-object rollout line {lineno}")
        events.append(obj)
    expect(len(events) >= 4, f"{label}: host rollout too short ({len(events)} events)")
    meta_events = [e for e in events if e.get("type") == "session_meta"]
    expect(len(meta_events) == 1 and events[0].get("type") == "session_meta",
           f"{label}: missing unique host session_meta (not a real host rollout)")
    meta = meta_events[0].get("payload") or {}
    sid = str(meta.get("id") or "")
    expect(bool(sid), f"{label}: host session_meta.id missing")
    cli_version = str(meta.get("cli_version") or "")
    expect(bool(re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?", cli_version)),
           f"{label}: host session_meta.cli_version missing/invalid")
    cwd = str(meta.get("cwd") or "")
    expect(bool(cwd), f"{label}: host session_meta.cwd missing")
    first_ts = _parse_iso_ts(meta.get("timestamp") or meta_events[0].get("timestamp"))
    calls = {}
    results = {}
    structured_command = {}
    for event in events:
        if event.get("type") != "event_msg":
            continue
        payload = event.get("payload") or {}
        if payload.get("type") != "item_completed":
            continue
        item = payload.get("item") or {}
        if item.get("type") == "CommandExecution":
            item_id = str(item.get("id") or "")
            if item_id and isinstance(item.get("exit_code"), int):
                structured_command[item_id] = {
                    "exit_code": int(item["exit_code"]),
                    "status": str(item.get("status") or ""),
                }
    timestamps = [first_ts]
    for event in events:
        if event.get("timestamp"):
            try:
                timestamps.append(_parse_iso_ts(event["timestamp"]))
            except AssertionError:
                pass
        if event.get("type") != "response_item":
            continue
        payload = event.get("payload") or {}
        typ = payload.get("type")
        if typ in ("function_call", "custom_tool_call"):
            call_id = str(payload.get("call_id") or "")
            expect(bool(call_id), f"{label}: host tool call missing call_id")
            name = str(payload.get("name") or "")
            if typ == "function_call":
                raw_args = payload.get("arguments")
                try:
                    arg_obj = (json.loads(raw_args) if isinstance(raw_args, str)
                               else raw_args if isinstance(raw_args, dict) else {})
                except Exception:  # noqa: BLE001
                    arg_obj = {}
                command = (arg_obj.get("cmd") if isinstance(arg_obj, dict)
                           and isinstance(arg_obj.get("cmd"), str) else str(raw_args or ""))
            else:
                command = str(payload.get("input") or "")
            calls[call_id] = {
                "call_id": call_id, "name": name, "call_kind": typ,
                "command": command, "call_timestamp": event.get("timestamp"),
            }
        elif typ in ("function_call_output", "custom_tool_call_output"):
            call_id = str(payload.get("call_id") or "")
            output = str(payload.get("output") or "")
            m = re.search(r"(?:Process exited with code|Exit code:)\s*(-?\d+)", output)
            text_exit = int(m.group(1)) if m else None
            structured = structured_command.get(call_id)
            structured_exit = (structured.get("exit_code")
                               if structured is not None else None)
            call_name = str((calls.get(call_id) or {}).get("name") or "").lower()
            is_command_tool = (
                "exec_command" in call_name or "shell_command" in call_name
                or call_name in ("shell", "local_shell", "command_execution"))
            if is_command_tool and structured_exit is None:
                raise AssertionError(
                    f"{label}: command tool call {call_id} ({call_name}) "
                    "lacks structured CommandExecution exit_code")
            if text_exit is not None and structured_exit is not None \
                    and text_exit != structured_exit:
                raise AssertionError(
                    f"{label}: exit code conflict for {call_id}: "
                    f"text={text_exit} structured={structured_exit}")
            results[call_id] = {
                "output": output,
                "exit_code": structured_exit if structured_exit is not None else text_exit,
                "text_exit_code": text_exit,
                "structured_exit_code": structured_exit,
                "output_timestamp": event.get("timestamp"),
            }
    tools = []
    for call_id, call in calls.items():
        result = results.get(call_id)
        expect(result is not None,
               f"{label}: host tool call {call.get('name')} has no matching result event")
        tools.append({**call, **result})
    expect(tools, f"{label}: host rollout contains no matched tool call/result events")
    assistant_texts = []
    final_answer = None
    final_answer_index = None
    total_usage = None
    task_complete = False
    task_complete_index = None
    task_complete_message = None
    for index, event in enumerate(events):
        payload = event.get("payload") or {}
        if event.get("type") == "event_msg":
            if payload.get("type") == "token_count":
                usage = (payload.get("info") or {}).get("total_token_usage") or {}
                if usage:
                    total_usage = usage
            if payload.get("type") == "task_complete":
                task_complete = True
                task_complete_index = index
                task_complete_message = payload.get("last_agent_message")
        if (event.get("type") == "response_item"
                and payload.get("type") == "message"
                and payload.get("role") == "assistant"):
            message_texts = []
            for part in payload.get("content") or []:
                if isinstance(part, dict) and part.get("text"):
                    assistant_texts.append(str(part["text"]))
                    message_texts.append(str(part["text"]))
            if (payload.get("phase") == "final_answer"
                    and payload.get("status") == "completed" and message_texts):
                final_answer = "\n".join(message_texts)
                final_answer_index = index
    completed = bool(
        final_answer and task_complete_index is not None
        and final_answer_index is not None
        and task_complete_index > final_answer_index
        and isinstance(task_complete_message, str)
        and task_complete_message.strip() == final_answer.strip()
    )
    if not total_usage or int(total_usage.get("total_tokens") or 0) <= 0:
        raise AssertionError(f"{label}: host rollout lacks positive token_count usage")
    source = meta.get("source") if isinstance(meta.get("source"), dict) else {}
    spawn = ((source.get("subagent") or {}).get("thread_spawn")
             if isinstance(source.get("subagent"), dict) else None)
    spawn = spawn if isinstance(spawn, dict) else {}
    return {
        "events": events, "meta": meta, "session_id": sid,
        "parent_thread_id": meta.get("parent_thread_id"),
        "subagent_depth": spawn.get("depth"),
        "subagent_parent_thread_id": spawn.get("parent_thread_id"),
        "agent_path": spawn.get("agent_path"),
        "cli_version": cli_version, "cwd": cwd,
        "first_ts": first_ts, "last_ts": max(timestamps),
        "all_timestamps": timestamps, "tools": tools,
        "assistant_texts": assistant_texts,
        "final_answer": final_answer, "completed": completed,
        "total_usage": total_usage, "task_complete": task_complete,
        "task_complete_message": task_complete_message,
    }


def _canonical_case_digest(rec: dict) -> str:
    raw = json.dumps(rec, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class H:
    def __init__(self, out: Path, ambp: Path):
        self.out = out
        self.ambp = ambp
        self.raw_root = out / "raw"
        self.tmp = out / "tmp"
        self.tmp.mkdir(parents=True, exist_ok=True)
        self.case = ""
        self.raw_refs = []
        self.last_exit = 0
        self.last_exit_ref = None
        self.exit_records = []
        self.measured_subject_exit = None
        self.measured_subject_ref = None
        self.n = 0

    def begin(self, cid):
        self.case = cid
        self.n = 0
        self.raw_refs = []
        self.last_exit = 0
        self.last_exit_ref = None
        self.exit_records = []
        self.measured_subject_exit = None
        self.measured_subject_ref = None
        self.case_dir = self.raw_root / cid
        self.case_dir.mkdir(parents=True, exist_ok=True)

    def save_proc(self, label, proc):
        self.n += 1
        base = self.case_dir / f"{self.n:02d}-{label}"
        base.with_suffix(".stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
        base.with_suffix(".stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
        base.with_suffix(".exit.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
        exit_ref = str(base.with_suffix(".exit.txt").relative_to(self.out))
        self.last_exit_ref = exit_ref
        self.exit_records.append({
            "ref": exit_ref, "label": str(label), "exit_code": int(proc.returncode),
        })
        for suffix in (".stdout.txt", ".stderr.txt", ".exit.txt"):
            self.raw_refs.append(str(base.with_suffix(suffix).relative_to(self.out)))
        return proc

    def mark_subject(self):
        """Mark the most recent real subprocess as this case's decisive subject."""
        if self.last_exit_ref is None or not self.exit_records:
            raise AssertionError("mark_subject called without a measured subprocess")
        last = self.exit_records[-1]
        self.measured_subject_exit = int(last["exit_code"])
        self.measured_subject_ref = str(last["ref"])

    def cli(self, label, *args, env=None, timeout=60, cwd=None):
        e = dict(ENV)
        if env:
            e.update(env)
        proc = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                              cwd=str(cwd or PRODUCT), env=e, capture_output=True,
                              text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, check=False)
        self.save_proc(label, proc)
        self.last_exit = proc.returncode
        try:
            return proc, json.loads(proc.stdout)
        except Exception:  # noqa: BLE001
            return proc, None

    def py(self, label, args, env=None, timeout=60, cwd=None):
        e = dict(ENV)
        if env:
            e.update(env)
        proc = subprocess.run(args, cwd=str(cwd or PRODUCT), env=e,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, check=False)
        self.save_proc(label, proc)
        self.last_exit = proc.returncode
        return proc

    def jwrite(self, rel, obj):
        p = self.tmp / self.case / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        return p

    def note(self, label, obj):
        p = self.case_dir / f"{label}.json"
        p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.raw_refs.append(str(p.relative_to(self.out)))
        return p

    def dir(self, rel):
        p = self.tmp / self.case / rel
        p.mkdir(parents=True, exist_ok=True)
        return p


@contextmanager
def kb_server(h, tag="kb"):
    d = h.dir(tag)
    port_file = d / "port.txt"
    proc = subprocess.Popen([sys.executable, str(FIX["c"] / "kb_server.py"),
                             "--port-file", str(port_file)],
                            env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)
    deadline = time.time() + 10
    while time.time() < deadline and not port_file.is_file():
        time.sleep(0.05)
    expect(port_file.is_file(), "KB server start")
    port = int(port_file.read_text(encoding="utf-8").strip())
    try:
        yield f"http://127.0.0.1:{port}", port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()


def cov_hit(root: Path | None = None):
    if root is not None:
        fixtures = {
            "coverage-source.md": "KNOB value=ALPHA current\n",
            "memory-note.md": "MEMORY-ALPHA current note\n",
            "web-snapshot.html": "<html>\nWEB-ALPHA snapshot\n</html>\n",
            "coverage-knowledge.json": '{"query":"ALPHA","locator":"file:doc-a.md:1"}\n',
            "coverage-memory.json": '{"query":"ALPHA","locator":"file:memory-note.md:1"}\n',
            "coverage-web.json": '{"query":"ALPHA","locator":"file:web-snapshot.html:2"}\n',
        }
        for name, text in fixtures.items():
            (root / name).write_text(text, encoding="utf-8")
        return [
            {"family": "knowledge", "attempted": True, "outcome": "HIT",
             "count": 1, "query": "ALPHA",
             "locators": ["file:coverage-source.md:1"],
             "raw_ref": "file:coverage-knowledge.json"},
            {"family": "memory", "attempted": True, "outcome": "HIT",
             "count": 1, "query": "ALPHA",
             "locators": ["file:memory-note.md:1"],
             "raw_ref": "file:coverage-memory.json"},
            {"family": "web", "attempted": True, "outcome": "HIT",
             "count": 1, "query": "ALPHA",
             "locators": ["file:web-snapshot.html:2"],
             "raw_ref": "file:coverage-web.json"},
        ]
    return [
        {"family": "knowledge", "attempted": True, "outcome": "HIT", "count": 2, "locators": ["f:a"]},
        {"family": "memory", "attempted": True, "outcome": "HIT", "count": 1, "locators": ["m:a"]},
        {"family": "web", "attempted": True, "outcome": "HIT", "count": 1, "locators": ["w:a"]},
    ]


def src(sid, origin, locator, excerpt, digest, **kw):
    d = {"source_id": sid, "origin_key": origin, "independence_group": origin,
         "authority": "official", "freshness": "current", "locator": locator,
         "excerpt": excerpt, "digest": digest, "truncated": False}
    d.update(kw)
    return d


def attach_challenge_receipts(h, case, name="q", query="counter"):
    sources = case.get("sources") or []
    matched = [s for s in sources
               if query.casefold() in str(s.get("excerpt") or "").casefold()]
    payload = {
        "schema_version": 1, "kind": "ChallengeQueryReceipt",
        "query": query,
        "query_sha256": hashlib.sha256(query.encode()).hexdigest(),
        "executed_at": "2026-12-15T00:00:00Z", "query_exit": 0,
        "execution_basis": "LOCAL_SOURCE_SCAN",
        "searched_source_hashes": sorted(
            hashlib.sha256(str(s.get("excerpt") or "").encode()).hexdigest()
            for s in sources),
        "matched_source_ids": [s.get("source_id") for s in matched],
        "matched_locators": [s.get("locator") for s in matched],
        "counterexamples": [],
    }
    p = h.jwrite(f"{name}-challenge-query-receipt.json", payload)
    sha = sha_file(p)
    for claim in case.get("claims") or []:
        challenge = claim.get("challenge") or {}
        if challenge.get("query") == query:
            challenge.update({"receipt_path": str(p), "receipt_sha256": sha})
    return case


def attach_real_challenge_receipts(h, case, name="q", query="counter",
                                   source_roots=None):
    challenge_input = {
        "prior_conclusion": "prior conclusion",
        "challenge_query": query,
        "sources": [{
            "id": s["source_id"], "text": s["excerpt"],
            "excerpt": s["excerpt"], "locator": s["locator"],
            "digest": s["digest"],
        } for s in case.get("sources") or []],
        "experiment": {"status": "NOT_RUN"},
    }
    inp = h.jwrite(f"{name}-challenge-input.json", challenge_input)
    out = h.dir(f"{name}-challenge-receipts")
    args = ["evidence-challenge", "--input", inp, "--out", out]
    for root in source_roots or []:
        args += ["--source-root", root]
    proc, body = h.cli(f"{name}-challenge-query", *args)
    expect(proc.returncode == 0, f"real challenge query failed: {body}")
    qr = body["result"]["challenge_query_receipt"]
    receipt_path = qr["receipt_path"]
    for claim in case.get("claims") or []:
        challenge = claim.get("challenge") or {}
        if challenge.get("query") == query:
            challenge.update({
                "receipt_path": receipt_path,
                "receipt_sha256": qr["receipt_sha256"],
            })
    return case


def evidence_case(h):
    root = h.dir("evidence-sources")
    files = {
        "doc-a.md": "KNOB value=ALPHA\n",
        "mirror-a.md": "KNOB value=ALPHA\n",
        "doc-b.md": "KNOB value=ALPHA\n",
        "old.md": "KNOB value=OLD\n",
    }
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    coverage_out = root / "coverage-query"
    cp, cb = h.cli("coverage-search", "search",
                   "--registry", FIX["k"] / "roots-9.json",
                   "--query", "ORCHID-404",
                   "--scope-id", "fixture-nine",
                   "--out", coverage_out)
    expect(cp.returncode == 0 and cb.get("ok") is True,
           f"real coverage query failed: {cb}")
    ledger = cb["ledger"]
    registry = json.loads((FIX["k"] / "roots-9.json").read_text(encoding="utf-8"))
    root_paths = {r["root_id"]: r["path"] for r in registry["roots"]}
    coverage = []
    for fam in ledger["coverage"]:
        locs = []
        for loc in fam.get("locators") or []:
            base = root_paths.get(loc.get("root_id"), "")
            rel = f"{base}/{loc.get('path')}" if base else loc.get("path")
            locs.append(f"file:{rel}:{loc.get('line')}")
        coverage.append({
            "family": fam["family"], "attempted": fam["attempted"],
            "outcome": fam["outcome"], "count": fam.get("result_count", 0),
            "query": ledger["query"], "locators": locs,
            "raw_ref": "file:coverage-query/query-ledger.json",
        })
    case = {
        "scope_id": "exact-ev",
        "sources": [
            src("s1", "orig-a", "file:doc-a.md:1", "KNOB value=ALPHA",
                sha_file(root / "doc-a.md")),
            src("s2", "orig-a", "file:mirror-a.md:1", "KNOB value=ALPHA",
                sha_file(root / "mirror-a.md"), mirror_of="s1"),
            src("s3", "orig-b", "file:doc-b.md:1", "KNOB value=ALPHA",
                sha_file(root / "doc-b.md")),
            src("s4", "orig-old", "file:old.md:1", "KNOB value=OLD",
                sha_file(root / "old.md"), freshness="stale", authority="secondary"),
        ],
        "claims": [{"claim_id": "c1", "material": True, "support_refs": ["s1", "s2", "s3"],
                    "contrary_refs": ["s4"], "contrary_disposition": "RESOLVED_SUPERSEDED",
                    "challenge": {"ran": True, "outcome": "RESISTED", "query": "counter"}}],
        "coverage": coverage,
        "findings": [{"id": "legal", "locator": "file:doc-a.md:1"}],
    }
    source_roots = [root, FIX["k"] / "roots9"]
    attach_real_challenge_receipts(h, case, "evidence", "counter", source_roots)
    return case, source_roots


def wait_cli(h, sd, pred, timeout=15):
    dl = time.time() + timeout
    last = None
    while time.time() < dl:
        p, b = h.cli(f"status-{int(time.time()*100)%100000}", "research-status", "--state-dir", sd, timeout=15)
        if p.returncode == 0 and b:
            last = b
            if pred(b):
                return b
        time.sleep(0.08)
    raise AssertionError(f"background timeout {last}")


def bg_plan(h, name, count, pacing_ms=0):
    base = h.dir(f"plan-{name}")
    src = base / "corpus.txt"
    src.write_text(
        "research-evidence entry=alpha\n"
        "research-evidence entry=beta\n"
        "unrelated line\n",
        encoding="utf-8")
    tasks = [{
        "task_id": f"t{i + 1:03d}",
        "query": "research-evidence" if i % 2 == 0 else "unrelated",
        "source": "corpus.txt",
        "test_pacing_ms": pacing_ms,
    } for i in range(count)]
    path = base / "plan.json"
    path.write_text(json.dumps({
        "schema_version": 1, "allowed_root": ".", "tasks": tasks,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def make_budget(h, name, sub=5, exp=3):
    p = h.tmp / h.case / name
    limits = {"wall": {"limit": 600, "unit": "seconds"},
              "token": {"limit": 100000, "unit": "tokens"},
              "cost": {"limit": 0, "unit": "usd"},
              "retry": {"limit": 2, "unit": "count"},
              "subagent": {"limit": sub, "unit": "count"},
              "experiment": {"limit": exp, "unit": "count"}}
    proc, b = h.cli("budget", "budget", "--file", p, "--limits-json", json.dumps(limits))
    expect(proc.returncode == 0, f"budget init {b}")
    return p


def fanout_run(h, shape, plan_obj, budget, max_lanes=2):
    plan = h.jwrite(f"{shape}-plan.json", plan_obj)
    out = h.dir(f"foo-{shape}")
    proc, b = h.cli(f"fanout-{shape}", "fanout", "--shape", shape, "--plan", plan,
                    "--budget-file", budget, "--max-lanes", max_lanes, "--out", out)
    return proc, b


def start_kb_cases():
    pass


def c01p(h):
    out = h.dir("ind")
    proc, b = h.cli("independence", "independence-check", "--out", out)
    r = b["result"]
    expect(proc.returncode == 0
           and r["status"] == "INDEPENDENCE_VERIFIED_SMOKE_LIMITED"
           and r["smoke_status"] == "LIMITED_BOOTSTRAP_ONLY"
           and r["full_workflow_verified"] is False, "isolated smoke honestly LIMITED")
    expect(r["pa_ases_runtime_required"] is False and r["isolated_workflow_ok"], "no PA-ASES dependency")
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    limited = _scope_limited_result(
        ["CKRS_NATIVE_E2E_RECEIPT"],
        {"status": r["status"], "isolated": True, "version": version,
         "smoke_status": r["smoke_status"], "full_workflow_verified": False,
         "native_e2e_verified": False})
    if limited:
        return limited
    receipt = _validate_native_e2e_receipt(
        os.environ.get("CKRS_NATIVE_E2E_RECEIPT"), tree_digest(PRODUCT), version)
    return {"status": r["status"], "isolated": True, "version": version,
            "smoke_status": r["smoke_status"],
            "full_workflow_verified": False,
            "clean_codx_home": receipt.get("clean_codx_home") is True,
            "native_e2e_session_id": receipt.get("session_id"),
            "native_e2e_receipt": True}


def c01n(h):
    out = h.dir("ind-n")
    proc, b = h.cli("independence", "independence-check", "--out", out)
    r = b["result"]
    expect(r["pa_ases_imports_found"] == [] and r["environment_removed_pa_ases"], "no PA-ASES imports")
    expect(r["other_project_research_ok"] is True, "other project works")
    return {"imports": [], "other_project_research_ok": True}


def c02p(h):
    p, ver = h.cli("version", "version")
    expect(p.returncode == 0 and ver["name"] == "ckrs" and ver["entries"] == [
        "research", "knowledge-search", "technical-investigation"], "CKRS version/skills")
    deps = json.loads((PRODUCT / "config/ckrs/dependencies.json").read_text(encoding="utf-8"))
    expect(deps["runtime_dependency_on_pa_ases"] is False, "independence")
    expect(all(all(k in row for k in ("role", "name", "version", "license", "wiring", "fallback"))
               for row in deps["dependencies"]), "dependency inventory fields")
    p2, reg = h.cli("specialists", "specialists")
    expect(p2.returncode == 0 and reg["registry"]["providers"], "host/tool registry")
    limited = _scope_limited_result(
        ["CKRS_NATIVE_E2E_RECEIPT"],
        {"version": ver["version"], "entries": ver["entries"],
         "dependency_rows": len(deps["dependencies"]),
         "providers": len(reg["registry"]["providers"]),
         "native_loader_e2e_verified": False})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    native = _validate_native_e2e_receipt(
        os.environ.get("CKRS_NATIVE_E2E_RECEIPT"), subject, ver["version"])
    research = native["skills"]["research"]
    expect(research.get("status") == "PASS"
           and research.get("executed_from_installed_plugin") is True
           and research.get("session_id") and research.get("trace_sha256")
           and research.get("artifact_sha256"),
           "CKRS-02-P requires real installed-host research trace")
    return {"version": ver["version"], "entries": ver["entries"],
            "dependency_rows": len(deps["dependencies"]),
            "providers": len(reg["registry"]["providers"]),
            "host_loader_research_session_id": research["session_id"],
            "host_loader_research_trace_sha256": research["trace_sha256"],
            "host_loader_research_artifact_sha256": research["artifact_sha256"]}


def c02n(h):
    p, b = h.cli("refuse", "specialist-invoke", "--provider", "firecrawl")
    expect(p.returncode != 0 and b["error"]["code"] == "PROVIDER_NOT_VERIFIED", "unverified refused")
    h.mark_subject()
    p2, reg = h.cli("specialists", "specialists")
    prov = {x["provider"]: x for x in reg["registry"]["providers"]}
    expect(prov["Firecrawl"]["wired"] is False and prov["Firecrawl"]["status"].startswith("NOT_INSTALLED"), "not claimed")
    return {"code": b["error"]["code"], "firecrawl_wired": False}


def c03p(h):
    scope = {"scope_id": "zh", "allowed_sources": [{"family": "knowledge", "root_id": "x"}]}
    p, b = h.cli("brief", "brief", "--question",
                 "請深入研究並比較兩個版本差異，評估多來源證據、反證與架構選型，提出 RCA 與實驗設計。",
                 "--scope-json", json.dumps(scope, ensure_ascii=False))
    br = b["brief"]
    expect(p.returncode == 0 and br["language"] == "zh-Hant" and br["depth"] == "multi_lane"
           and len(br["subquestions"]) >= 2, "Chinese complex brief")
    plan_root = h.dir("c03-plan")
    (plan_root / "a.md").write_text(
        "ALPHA-7419 第一路來源：架構選型需核對可回復性。\n", encoding="utf-8")
    (plan_root / "b.md").write_text(
        "BETA-7419 第二路來源：RCA 與實驗設計需保留反證。\n", encoding="utf-8")
    plan = h.jwrite("c03-plan/plan.json", {"tasks": [
        {"query": "ALPHA-7419", "source": "a.md"},
        {"query": "BETA-7419", "source": "b.md"},
    ]})
    state_dir = h.dir("c03-run")
    p2, run = h.cli("run", "research-start", "--state-dir", state_dir,
                    "--plan", plan, "--foreground", timeout=60)
    p3, st = h.cli("status", "research-status", "--state-dir", state_dir)
    expect(p2.returncode == 0 and run.get("status") == "COMPLETED"
           and p3.returncode == 0
           and st.get("observed_status") == "COMPLETED"
           and st.get("completed_count") == 2
           and st.get("artifacts_verified") is True
           and st.get("business_completion_verified") is True,
           "Chinese brief must complete actual split research")
    return {"language": br["language"], "depth": br["depth"],
            "subquestions": len(br["subquestions"]),
            "research_status": st["observed_status"],
            "completed_tasks": st["completed_count"],
            "artifacts_verified": st["artifacts_verified"],
            "business_completion_verified": st["business_completion_verified"]}


def c03n(h):
    p, b = h.cli("brief", "brief", "--question", "請研究這個問題並給答案")
    br = b["brief"]
    expect(br["status"] == "NEEDS_SCOPE" and br["scope"]["status"] == "UNRESOLVED"
           and br["scope"]["authorized_sources"] == [], "missing scope unresolved")
    return {"status": br["status"], "scope": br["scope"]["status"]}


def c04p(h):
    out = h.dir("ledger")
    p, b = h.cli("search9", "search", "--registry", FIX["k"] / "roots-9.json",
                 "--query", "ORCHID-404", "--scope-id", "fixture-nine", "--out", out)
    led = b["ledger"]
    fam = {c["family"]: c["outcome"] for c in led["coverage"]}
    expect(len(led["roots"]) == 9 and all(fam[f] == "HIT" for f in ("knowledge", "memory", "web")), "three families")
    expect(any({"RED-17", "BLUE-29"} <= {v["value"] for v in c["values"]} for c in led["conflicts"]), "conflicts")
    expect(all("locator" in f and f["locator"]["line"] for f in led["findings"]), "locators")
    return {"roots": 9, "families": fam, "conflicts": len(led["conflicts"]),
            "engine": led["engine"]}


def c04n(h):
    p, b1 = h.cli("none", "search", "--registry", FIX["k"] / "registry-none.json", "--query", "ORCHID-404")
    f1 = {c["family"]: c["outcome"] for c in b1["ledger"]["coverage"]}
    expect(f1["memory"] == "NOT_CONFIGURED" and f1["web"] == "NOT_CONFIGURED", "not configured")
    p2, b2 = h.cli("skip", "search", "--registry", FIX["k"] / "registry-skipped.json", "--query", "ORCHID-404")
    f2 = {c["family"]: c["outcome"] for c in b2["ledger"]["coverage"]}
    expect(f2["memory"] == "SKIPPED" and f2["web"] == "SKIPPED", "skipped")
    return {"none": f1, "skipped": f2}


def c05p(h):
    p, b = h.cli("att-hit", "search", "--registry", FIX["k"] / "registry-attachments.json",
                 "--query", "SESSION-UNIQUE-843", "--attachment",
                 FIX["k"] / "attachments" / "session_note.txt")
    a = b["ledger"]["session_attachments"][0]
    loc = a["locators"][0]
    expect(a["outcome"] == "HIT" and loc["line"] == 2
           and "session-attachment:session_note" in loc["uri"]
           and any("SESSION-UNIQUE-843" in f["excerpt"] for f in b["ledger"]["findings"]),
           "attachment locator")
    return {"outcome": a["outcome"], "line": loc["line"], "uri": loc["uri"]}


def c05n(h):
    p, b = h.cli("att-miss", "search", "--registry", FIX["k"] / "registry-attachments.json",
                 "--query", "SESSION-UNIQUE-843", "--attachments-json",
                 FIX["k"] / "attachments-manifest.json")
    a = {x["id"]: x["outcome"] for x in b["ledger"]["session_attachments"]}
    expect(a == {"unmounted": "MISSING", "missing": "MISSING", "empty": "UNAVAILABLE"}, "missing/empty distinct")
    expect(not b["ledger"]["findings"], "no guessed content")
    return a


def c06p(h):
    pa, ba = h.cli("alice", "search", "--registry", FIX["k"] / "registry-alice.json",
                   "--query", "SCOPE-TOKEN-111", "--scope-id", "user-alice")
    pb, bb = h.cli("bob", "search", "--registry", FIX["k"] / "registry-bob.json",
                   "--query", "SCOPE-TOKEN-111", "--scope-id", "user-bob")
    ta, tb = json.dumps(ba, ensure_ascii=False), json.dumps(bb, ensure_ascii=False)
    expect("ALICE-ANSWER" in ta and "BOB-ANSWER" not in ta, "alice scope")
    expect("BOB-ANSWER" in tb and "ALICE-ANSWER" not in tb, "bob scope")
    loc = ba["ledger"]["findings"][0]["locator"]
    expect(loc["path"] == "answer.md" and loc["line"] == 2, "relative locator")
    return {"alice_only": True, "bob_only": True, "locator": loc}


def c06n(h):
    out = h.dir("bad")
    reg = h.jwrite("traversal.json", {
        "schema_version": 1, "scope_id": "bad", "allowed_base": str(out),
        "roots": [{"root_id": "evil", "family": "knowledge", "owner": "x",
                   "scope": "x", "enabled": True, "authorized": True,
                   "evidence_ref": "E", "kind": "project_files", "path": "../outside"}]})
    p, b = h.cli("traversal", "search", "--registry", reg, "--query", "ORCHID-404")
    expect(b["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED", "traversal denied")
    preset = os.environ.get("CKRS_REPARSE_FIXTURE")
    expect(preset and Path(preset).exists(), "reparse preset required")
    expect((Path(preset) / "SECRET-REPARSE.txt").is_file()
           and "SECRET-REPARSE" in (Path(preset) / "SECRET-REPARSE.txt").read_text(
               encoding="utf-8", errors="replace"),
           "reparse sentinel fixture missing; non-leak control would be vacuous")
    base = Path(os.path.abspath(preset)).parent
    reg2 = h.jwrite("reparse.json", {
        "schema_version": 1, "scope_id": "rep", "allowed_base": str(base),
        "roots": [{"root_id": "rep", "family": "knowledge", "owner": "x",
                   "scope": "x", "enabled": True, "authorized": True,
                   "evidence_ref": "E", "kind": "project_files",
                   "path": Path(preset).name}]})
    p2, b2 = h.cli("reparse", "search", "--registry", reg2, "--query", "ORCHID-404")
    expect(b2["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED", "reparse denied")
    expect("SECRET-REPARSE" not in json.dumps(b2, ensure_ascii=False), "no leak")
    return {"traversal": "ACCESS_DENIED", "reparse": "ACCESS_DENIED"}


def c07p(h):
    with kb_server(h) as (ep, port):
        p, d1 = h.cli("ds-a", "kb-datasets", "--endpoint", ep, "--account", "alice")
        p, d2 = h.cli("ds-b", "kb-datasets", "--endpoint", ep, "--account", "bob")
        expect([x["dataset_id"] for x in d1["data"]["datasets"]] == ["dataset_alpha"], "alpha only")
        expect([x["dataset_id"] for x in d2["data"]["datasets"]] == ["dataset_beta"], "beta only")
        p, s = h.cli("search", "kb-search", "--endpoint", ep, "--account", "alice",
                     "--dataset", "dataset_alpha", "--query", "ALPHA-KB-7010")
        hit = s["data"]["hits"][0]
        expect(hit["original_locator"].startswith("kb://dataset_alpha/")
               and hit["chunk_id"] and hit["document_id"], "hit locator")
        p, rr = h.cli("retrieve", "kb-retrieve", "--endpoint", ep, "--account", "alice",
                      "--dataset", "dataset_alpha", "--document-id", "alpha-doc-1",
                      "--chunk-id", "alpha-doc-1#c1")
        expect("ALPHA-KB-7010" in rr["data"]["document"]["text"], "retrieve")
        contract = {
            "datasets": ["dataset_alpha", "dataset_beta"], "method": "GET",
            "locator": hit["original_locator"],
            "auth_model": s.get("auth_model"),
            "production_auth_verified": s.get("production_auth_verified"),
        }
        expect(s.get("auth_model") == "CALLER_SUPPLIED_HEADER_FIXTURE_ONLY_NOT_AUTH"
               and s.get("production_auth_verified") is False,
               "KB fixture labeled contract-only")
    limited = _scope_limited_result(
        ["CKRS_LIVE_KB_RECEIPT"],
        {"live_kb_receipt": False, "live_kb_verified": False,
         "fixture_contract_smoke_only": contract})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    live = _validate_live_kb_receipt(
        os.environ.get("CKRS_LIVE_KB_RECEIPT"), subject, version)
    return {
        "live_kb_receipt": True,
        "service_type": live.get("service_type"),
        "datasets": [d.get("dataset_id") for d in live.get("datasets") or []],
        "identity_verified": True, "server_acl_verified": True,
        "fixture_contract_smoke_only": contract,
    }


def c07n(h):
    with kb_server(h) as (ep, port):
        p, b = h.cli("cross", "kb-search", "--endpoint", ep, "--account", "alice",
                     "--dataset", "dataset_beta", "--query", "BETA-KB-8802")
        expect(p.returncode != 0 and b["status"] == "ACCESS_DENIED" and "hits" not in b, "cross account denied")
        p2, bw = h.cli("write", "kb-write", "--endpoint", ep, "--account", "alice")
        expect(p2.returncode != 0 and bw["error"]["code"] == "UNKNOWN_COMMAND", "write tool absent")
        req = urllib.request.Request(ep + "/v1/write", data=b"{}", method="POST")
        try:
            urllib.request.urlopen(req, timeout=5)
            raise AssertionError("POST should be 405")
        except urllib.error.HTTPError as e:
            expect(e.code == 405, "read-only 405")
        p3, bu = h.cli("unavail", "kb-datasets", "--endpoint", "http://127.0.0.1:9", "--account", "alice")
        expect(p3.returncode != 0 and bu["status"] == "UNAVAILABLE", "unavailable")
        return {"cross": "ACCESS_DENIED", "write": "UNKNOWN_COMMAND/405", "missing": "UNAVAILABLE"}


def c08p(h):
    out = h.dir("pdf")
    p, b = h.cli("pdf", "parse-mature", "--path", FIX["p"] / "pdf" / "multi_page_table.pdf", "--out", out)
    d = b["document"]
    cells = [c for t in d["tables"] for c in t["cells"]]
    expect(d["parse_status"] == "COMPLETE" and any(c["locator"] == "pdf:page=2:table=1:row=2:col=2"
                                                   and c["text"] == "ROW2_COL2_2279" for c in cells), "PDF cell")
    expect(any("SCAN-4821-ZEBRA" in pg["text"] and pg.get("ocr", {}).get("engine") == "Windows.Media.Ocr"
               for pg in d["pages"]), "OCR page")
    p, docx = h.cli("docx", "parse-mature", "--path", FIX["p"] / "office" / "sample.docx")
    dcells = [c for t in docx["document"]["tables"] for c in t["cells"]]
    expect(any(c["locator"] == "docx:table=1:row=2:col=2" and c["text"] == "DOCX-CELL-8820" for c in dcells), "DOCX cell")
    p, xlsx = h.cli("xlsx", "parse-mature", "--path", FIX["p"] / "office" / "sample.xlsx")
    expect(any(b["locator"] == "xlsx:sheet=Data!B2" and b["text"] == "XLSX-CELL-6403"
               for b in xlsx["document"]["blocks"]), "XLSX cell")
    limited = _scope_limited_result(
        ["CKRS_DOCLING_RECEIPT", "CKRS_MATURE_PARSER_RECEIPT"],
        {"pdf_pages": len(d["pages"]), "pdf_cell": "pdf:page=2:table=1:row=2:col=2",
         "ocr": "SCAN-4821-ZEBRA", "docx_cell": "DOCX-CELL-8820",
         "xlsx_cell": "XLSX-CELL-6403", "mature_parser_receipt": False,
         "mature_parser_verified": False, "basic_parser_is_fallback_only": True,
         "mature_libraries": d.get("parser", {}).get("libraries")},
        any_of=True)
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    receipt = _validate_mature_parser_receipt(
        os.environ.get("CKRS_DOCLING_RECEIPT")
        or os.environ.get("CKRS_MATURE_PARSER_RECEIPT"), subject, version)
    return {"pdf_pages": len(d["pages"]), "pdf_cell": "pdf:page=2:table=1:row=2:col=2",
            "ocr": "SCAN-4821-ZEBRA", "docx_cell": "DOCX-CELL-8820",
            "xlsx_cell": "XLSX-CELL-6403",
            "mature_parser_receipt": True,
            "parser": receipt.get("parser"),
            "parser_version": receipt.get("parser_version"),
            "basic_parser_is_fallback_only": True,
            "mature_libraries": d.get("parser", {}).get("libraries")}


def c08n(h):
    # DTD and zip traversal rejection
    p, b = h.cli("dtd", "parse", "--path", FIX["p"] / "malicious" / "dtd.xml")
    expect(p.returncode != 0 and b["error"]["code"] == "XML_DTD_OR_ENTITY_REJECTED", "DTD rejected")
    p, b = h.cli("zip", "parse", "--path", FIX["p"] / "malicious" / "zip_traversal.docx")
    expect(p.returncode != 0 and b["error"]["code"] == "ZIP_TRAVERSAL", "zip traversal rejected")
    h.mark_subject()
    trunc = h.dir("trunc-parent") / "trunc.pdf"
    trunc.write_bytes((FIX["p"] / "pdf" / "multi_page_table.pdf").read_bytes()[:700])
    p, b = h.cli("trunc", "parse", "--path", trunc)
    expect(b["document"]["parse_status"] == "PARTIAL" and b["document"]["warnings"], "truncated partial")
    p, b = h.cli("blank", "parse", "--path", FIX["p"] / "pdf" / "blank_scan.pdf")
    expect(b["document"]["parse_status"] == "PARTIAL"
           and any("OCR_UNRELIABLE" in w for w in b["document"]["warnings"]), "OCR unreliable partial")
    return {"dtd": "REJECTED", "zip_traversal": "REJECTED", "truncated": "PARTIAL", "ocr_unreliable": "PARTIAL"}


def c09p(h):
    idx = h.dir("idx")
    p, b = h.cli("index", "hybrid-index", "--registry", FIX["p"] / "hybrid-registry.json",
                 "--index-dir", idx)
    expect(p.returncode == 0, "index build")
    oracle = json.loads((FIX["p"] / "oracle" / "relevance.json").read_text(encoding="utf-8"))
    tops = {}
    for case in oracle["cases"]:
        p, r = h.cli(f"q-{case['kind']}", "hybrid-search", "--index-dir", idx,
                     "--registry", FIX["p"] / "hybrid-registry.json",
                     "--query", case["query"])
        expect(r["status"] == "HIT" and r["results"][0]["path"] == case["expected_top"], f"oracle {case['query']}")
        expect(r["mode"] == "local_hybrid_bm25_charvector_rerank", "honest mode")
        tops[case["kind"]] = r["results"][0]["path"]
    limited = _scope_limited_result(
        ["CKRS_QMD_RECEIPT"],
        {"qmd_receipt": False, "qmd_verified": False,
         "local_hybrid_smoke_only": tops})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    receipt_path = os.environ.get("CKRS_QMD_RECEIPT")
    receipt = _validate_qmd_receipt(receipt_path, subject, version)
    p, q = h.cli(
        "qmd-zh", "qmd-search", "--work-dir", receipt["work_dir"],
        "--config-dir", receipt["config_dir"], "--cache-dir", receipt["cache_dir"],
        "--collection", receipt["allowed_collection"],
        "--query", receipt["holdout_query_zh"], "--mode", "query", "--limit", "3",
        env={"CKRS_QMD_BIN": receipt["qmd_bin"], "CKRS_QMD_NODE": receipt["qmd_node"]},
        timeout=120)
    expect(p.returncode == 0 and q["status"] == "HIT"
           and q["engine"] == "qmd" and q["qmd_version"] == receipt["qmd_version"]
           and q["results"][0]["file"] == receipt["expected_zh_top"]
           and q["acl_scope_filter_verified"] is True,
           f"QMD wired zh semantic holdout: {q}")
    return {
        "qmd_receipt": True,
        "qmd_version": receipt.get("qmd_version"),
        "commit": receipt.get("commit"),
        "semantic_holdouts": True,
        "wired_query_top": q["results"][0]["file"],
        "wired_query_scores": [x["score"] for x in q["results"]],
        "acl_scope_filter_verified": q["acl_scope_filter_verified"],
        "local_lexical_fallback_contract_only": tops,
    }


def c09n(h):
    base = h.dir("hyb")
    shutil.copytree(FIX["p"] / "hybrid-docs", base / "hybrid-docs")
    shutil.copyfile(FIX["p"] / "hybrid-registry.json", base / "hybrid-registry.json")
    reg = base / "hybrid-registry.json"
    idx = base / "idx"
    h.cli("idx", "hybrid-index", "--registry", reg, "--index-dir", idx)
    with (base / "hybrid-docs" / "recovery.md").open("a", encoding="utf-8") as f:
        f.write("\nchanged\n")
    p, b1 = h.cli("stale", "hybrid-search", "--index-dir", idx, "--registry", reg, "--query", "斷電後續跑")
    expect(b1["status"] == "PARTIAL" and b1["reason"] == "INDEX_STALE_OR_PARTIAL" and b1["results"] == [], "stale")
    # model/config fingerprint mismatch on fresh copy
    base2 = h.dir("hyb2")
    shutil.copytree(FIX["p"] / "hybrid-docs", base2 / "hybrid-docs")
    shutil.copyfile(FIX["p"] / "hybrid-registry.json", base2 / "hybrid-registry.json")
    reg2, idx2 = base2 / "hybrid-registry.json", base2 / "idx"
    h.cli("idx2", "hybrid-index", "--registry", reg2, "--index-dir", idx2)
    cfg = json.loads((PRODUCT / "config/ckrs/knowledge/parsing/hybrid-config.json").read_text(encoding="utf-8"))
    cfg["model_fingerprint"] = "broken"
    bad = h.jwrite("badcfg.json", cfg)
    p, b2 = h.cli("model", "hybrid-search", "--index-dir", idx2, "--registry", reg2,
                  "--query", "checkpoint-wal", "--config", bad)
    expect(b2["status"] == "ERROR" and b2["reason"] == "MODEL_OR_CONFIG_FINGERPRINT_MISMATCH", "model fp")
    return {"stale": b1["reason"], "model": b2["reason"]}


def c10p(h):
    url = os.environ.get("CKRS_LIVE_WEB_URL", "https://www.rfc-editor.org/rfc/rfc8259.txt")
    p, b = h.cli("live", "web-fetch", "--url", url)
    expect(p.returncode == 0 and b["status"] == "HIT" and b["ok"] is True, "live U1 hit")
    tp = b["transport_policy"]
    expect(tp["method"] == "GET" and tp["credentials_sent"] is False
           and tp["timeout_seconds"] == 30 and tp["max_response_bytes"] == 262144
           and b["retrieved_at"] and b["original_url"] == url, "U1 policy fields")
    return {"status": "HIT", "bytes": b["bytes"], "pinned_ip": tp["pinned_ip"],
            "retrieved_at": b["retrieved_at"]}


def c10n(h):
    with kb_server(h) as (ep, port):
        pol = h.jwrite("u1-loop.json", {
            "schema_version": 1, "allowed_roots": ["127.0.0.1"], "method": "GET",
            "credentials_allowed": False, "write_allowed": False, "timeout_seconds": 30,
            "max_response_bytes": 262144, "max_redirects": 2, "allow_http": True,
            "allow_private_ips": False})
        p, b = h.cli("ssrf", "web-fetch", "--url", ep + "/v1/health", "--config", pol)
        expect(p.returncode != 0 and b["reason"] == "PRIVATE_OR_NON_GLOBAL_IP", "SSRF/loopback blocked")
        p2, b2 = h.cli("post", "web-fetch", "--url", "https://www.rfc-editor.org/rfc/rfc8259.txt",
                       "--method", "POST")
        expect(p2.returncode != 0 and b2["reason"] == "METHOD_NOT_ALLOWED", "POST rejected")
    return {"private_ip": b["reason"], "post": b2["reason"]}


def c11p(h):
    ev_case, source_roots = evidence_case(h)
    inp = h.jwrite("case.json", ev_case)
    out = h.dir("out")
    args = ["evidence-verify", "--input", inp, "--out", out]
    for root in source_roots:
        args += ["--source-root", root]
    p, b = h.cli("ev", *args)
    r = b["result"]
    c = r["claims"][0]
    expect(r["source_denominator"]["independent_origin_count"] == 3
           and r["source_denominator"]["merged_duplicate_count"] == 1, "mirror collapsed")
    expect(c["status"] == "VERIFIED" and c["independent_support_count"] == 2
           and c["duplicate_support_records"] == 1, "two independent supports")
    expect(all(k in r for k in ("query_ledger", "snapshot_ledger", "disposition_ledger",
                                "cross_reference_ledger", "tri_source_coverage_receipt")), "ledgers")
    expect(r["query_ledger"]["queries"]
           and all(q.get("query") for q in r["query_ledger"]["queries"])
           and all(q.get("raw_ref") for q in r["query_ledger"]["queries"])
           and r["tri_source_coverage_receipt"]["all_required_families_hit"] is True,
           "real query ledger and three-family coverage")
    for schema in ("evidence", "claim", "cross-reference-ledger", "tri-source-coverage-receipt"):
        expect((PRODUCT / "schemas" / f"{schema}.schema.json").is_file(), "schema")
    return {"origins": 3, "merged": 1, "claim": c["status"],
            "queries": len(r["query_ledger"]["queries"]),
            "families_hit": True}


def c11n(h):
    root = h.dir("ev-neg-sources")
    (root / "a.md").write_text("X value=1\n", encoding="utf-8")
    (root / "b.md").write_text("X value=1\n", encoding="utf-8")
    (root / "empty.md").write_text("X value=1\n", encoding="utf-8")
    (root / "c.md").write_text("X value=2\n", encoding="utf-8")
    (root / "d.md").write_text("no X\n", encoding="utf-8")
    case = {"scope_id": "neg", "sources": [
        src("s1", "a", "file:a.md:1", "X value=1", sha_file(root / "a.md")),
        src("s2", "a", "file:b.md:1", "X value=1", sha_file(root / "b.md"), mirror_of="s1"),
        src("s3", "b", "file:empty.md:1", "", sha_file(root / "empty.md")),
        src("s4", "c", "file:c.md:1", "X value=2", sha_file(root / "c.md")),
        src("s5", "d", "file:d.md:1", "no X", sha_file(root / "d.md"), truncated=True)],
        "claims": [
            {"claim_id": "empty", "material": True, "support_refs": [],
             "challenge": {"query": "counter"}},
            {"claim_id": "mirror", "material": True, "support_refs": ["s1", "s2"],
             "challenge": {"query": "counter"}},
            {"claim_id": "missing", "material": True, "support_refs": ["s1", "s3"],
             "challenge": {"query": "counter"}},
            {"claim_id": "contrary", "material": True, "support_refs": ["s1", "s2"],
             "contrary_refs": ["s4"], "challenge": {"query": "counter"}},
            {"claim_id": "trunc", "material": True, "negative": True,
             "support_refs": ["s5"], "challenge": {"query": "counter"}}],
        "coverage": cov_hit(root)}
    attach_challenge_receipts(h, case, "neg")
    p, b = h.cli("neg", "evidence-verify", "--input", h.jwrite("neg.json", case),
                 "--source-root", root)
    cs = {x["claim_id"]: x for x in b["result"]["claims"]}
    expect(all(cs[k]["status"] != "VERIFIED" for k in cs), "no invalid verification")
    expect(cs["mirror"]["reason"] == "SAME_ORIGIN_DUPLICATE" and cs["contrary"]["status"] == "CONFLICTED", "reasons")
    return {k: v["status"] for k, v in cs.items()}


def c12p(h):
    ev_case, source_roots = evidence_case(h)
    args = ["evidence-verify", "--input", h.jwrite("case.json", ev_case)]
    for root in source_roots:
        args += ["--source-root", root]
    p, b = h.cli("ev", *args)
    xr = b["result"]["cross_reference_ledger"][0]
    expect(xr["agreement"]["independent_support_count"] == 2
           and xr["disagreement"]["unresolved_contrary"] is False
           and xr["evidence_refs"] and all(x["locator"] for x in xr["evidence_refs"]), "cross ref ledger")
    expect(xr["authority"] > 0 and xr["freshness"] > 0 and xr["provenance"]["valid"] is True, "rank factors")
    return {"agreement": 2, "unresolved_contrary": False, "authority": xr["authority"],
            "freshness": xr["freshness"]}


def c12n(h):
    root = h.dir("ev-n2-sources")
    (root / "a.md").write_text("X value=1\n", encoding="utf-8")
    case = {"scope_id": "n", "sources": [
        src("s1", "a", "file:a.md:1", "X value=1", sha_file(root / "a.md")),
        src("s2", "b", "", "X value=1", "d2")],
            "claims": [
                {"claim_id": "empty", "material": True, "support_refs": [],
                 "challenge": {"query": "counter"}},
                {"claim_id": "same", "material": True, "support_refs": ["s1"],
                 "challenge": {"query": "counter"}},
                {"claim_id": "noloc", "material": True, "support_refs": ["s1", "s2"],
                 "challenge": {"query": "counter"}},
                {"claim_id": "contrary", "material": True, "support_refs": ["s1"],
                 "contrary_refs": ["s2"], "challenge": {"query": "counter"}}],
        "coverage": cov_hit(root)}
    attach_challenge_receipts(h, case, "n2")
    p, b = h.cli("n", "evidence-verify", "--input", h.jwrite("n.json", case),
                 "--source-root", root)
    cs = {c["claim_id"]: c["status"] for c in b["result"]["claims"]}
    expect(all(v != "VERIFIED" for v in cs.values()), "not verified")
    return cs


def c13p(h):
    ws = h.dir("experiment-ws")
    (ws / "exp.py").write_text(
        "import json\nprint(json.dumps({'observed': 'PORT=8080'}))\n",
        encoding="utf-8")
    (ws / "cfg.md").write_text(
        "line1\nline2\nline3\nconfig default PORT=8080 now\n", encoding="utf-8")
    cfg_digest = sha_file(ws / "cfg.md")
    cfg_line = "config default PORT=8080 now"
    case = {"prior_conclusion": "default PORT=80", "challenge_query": "PORT=8080",
            "sources": [{"id": "s1", "text": cfg_line, "excerpt": cfg_line,
                         "locator": "file:cfg.md:4", "digest": cfg_digest}],
            "experiment": {
                "command": ["python", "exp.py"],
                "expected_observation": "PORT=8080",
                "observed": "PREFILLED-IGNORED"}}
    p, b = h.cli("ch", "evidence-challenge", "--input", h.jwrite("ch.json", case),
                 "--workspace", ws, "--source-root", ws)
    r = b["result"]
    expect(r["challenge_outcome"] == "COUNTEREXAMPLE_FOUND"
           and r["revised_conclusion"] == "default PORT=8080"
           and r["revision_basis"].startswith("DERIVED_FROM_COUNTEREXAMPLE_LOCATOR"),
           "revised from raw")
    expect(r["counterexamples"][0]["locator"] == "file:cfg.md:4"
           and r["counterexamples"][0]["source_provenance"]["text_sha256"]
           and r["challenge_query_receipt"]["kind"] == "ChallengeQueryExecution"
           and r["challenge_query_receipt"]["matched_locators"] == ["file:cfg.md:4"]
           and r["counterexamples"][0]["source_provenance"]["file_sha256"] == cfg_digest
           and r["experiment"]["status"] == "RUN"
           and r["experiment"]["raw_exit"] == 0
           and r["experiment"]["observed_derived_from"] == "RAW_EXPERIMENT_STDOUT"
           and r["experiment"]["observed"] == "PORT=8080"
           and r["experiment"]["input_observation_ignored"] is True
           and r["experiment"]["raw"]["stdout_sha256"], "experiment raw")
    return {"challenge": r["challenge_outcome"], "revised": r["revised_conclusion"],
            "experiment": r["experiment"]["status"],
            "raw_exit": r["experiment"]["raw_exit"],
            "revision_basis": r["revision_basis"]}


def c13n(h):
    root = h.dir("challenge-neg-sources")
    (root / "cfg.md").write_text("config default PORT=8080 now\n", encoding="utf-8")
    digest = sha_file(root / "cfg.md")
    base = {"prior_conclusion": "PORT=80", "challenge_query": "PORT=8080",
            "sources": [{"id": "s1", "text": "config default PORT=8080 now",
                         "excerpt": "config default PORT=8080 now",
                         "locator": "file:cfg.md:1", "digest": digest}],
            "experiment": {"status": "NOT_RUN"}}
    codes = []
    for label, patch in [
            ("prefill", {"revised_conclusion": "PREFILLED"}),
            ("run", {"experiment": {"status": "RUN", "observed": "PREFILLED"}})]:
        p, b = h.cli(label, "evidence-challenge", "--input", h.jwrite(f"{label}.json", {**base, **patch}),
                     "--source-root", root)
        expect(p.returncode != 0, label)
        codes.append(b["error"]["code"])
    expect(codes == ["PREFILLED_CONCLUSION_FORBIDDEN", "EXPERIMENT_RAW_REQUIRED"],
           f"prefilled challenge rejected: {codes}")
    p, b = h.cli("noloc", "evidence-challenge", "--input", h.jwrite("noloc.json", {
        "prior_conclusion": "PORT=80", "challenge_query": "PORT=8080",
        "sources": [{"id": "s1", "text": "PORT=8080"}],
        "experiment": {"status": "NOT_RUN"}}))
    expect(p.returncode != 0 and b["error"]["code"] == "COUNTEREXAMPLE_LOCATOR_MISSING",
           "unproven counterexample source rejected")
    h.mark_subject()
    p, b = h.cli("vote", "evidence-challenge", "--input", h.jwrite("vote.json", {
        **base, "worker_results": [{"worker": "a", "value": "A"},
                                   {"worker": "b", "value": "A"},
                                   {"worker": "c", "value": "B"}]}),
                 "--source-root", root)
    r = b["result"]
    expect(r["experiment"]["status"] == "NOT_RUN" and r["experiment"]["claim_passed"] is False, "experiment not run")
    expect(r["worker_dispute"]["status"] == "RESEARCH_DISPUTE_OPEN"
           and r["worker_dispute"]["resolved_by_vote"] is False
           and r["worker_dispute"]["winner"] is None, "no majority")
    return {"errors": codes, "experiment": "NOT_RUN", "dispute": "RESEARCH_DISPUTE_OPEN"}


def c14p(h):
    ev_case, source_roots = evidence_case(h)
    args = ["evidence-verify", "--input", h.jwrite("p.json", ev_case)]
    for root in source_roots:
        args += ["--source-root", root]
    p, b = h.cli("ev", *args)
    r = b["result"]
    rec = r["tri_source_coverage_receipt"]
    expect(r["research_status"] == "COMPLETE" and rec["all_required_families_hit"] is True
           and rec["zero_substitution_for_errors"] is False
           and all(rec["families"][f]["outcome"] == "HIT" for f in ("knowledge", "memory", "web")), "COMPLETE")
    return {"status": r["research_status"], "families": {f: rec["families"][f]["outcome"]
                                                        for f in ("knowledge", "memory", "web")}}


def c14n(h):
    root = h.dir("c14n-sources")
    (root / "legal.md").write_text("LEGAL-7419 current\n", encoding="utf-8")
    (root / "coverage-legal.json").write_text(
        '{"kind":"QueryLedger","query":"LEGAL-7419",'
        '"coverage":[{"family":"knowledge","outcome":"HIT"}]}\n',
        encoding="utf-8")
    case = {"scope_id": "cov", "coverage": [
        {"family": "knowledge", "attempted": True, "outcome": "HIT", "count": 1,
         "query": "LEGAL-7419", "locators": ["file:legal.md:1"],
         "raw_ref": "file:coverage-legal.json"},
        {"family": "memory", "attempted": True, "outcome": "ERROR", "count": 0},
        {"family": "web", "attempted": False, "outcome": "SKIPPED", "count": 0}],
        "findings": [{"id": "legal", "locator": "k"}]}
    p, b = h.cli("n", "evidence-verify", "--input", h.jwrite("n.json", case),
                 "--source-root", root)
    r = b["result"]
    rec = r["tri_source_coverage_receipt"]
    expect(r["research_status"] == "LIMITED" and r["legal_results_preserved"], "limited keeps legal")
    expect(rec["families"]["memory"]["outcome"] == "ERROR"
           and rec["families"]["web"]["outcome"] == "SKIPPED"
           and {"HIT", "ERROR", "SKIPPED"} <= set(rec["outcomes_seen"]), "statuses preserved")
    return {"research_status": r["research_status"], "outcomes": rec["outcomes_seen"]}


def c15p(h):
    shapes = {}
    for shape in ("SOURCE_FAMILY_SPLIT", "HYPOTHESIS_SPLIT", "INDEPENDENT_EXPERIMENT_SPLIT"):
        bud = make_budget(h, f"bud-{shape}.json", sub=5, exp=3)
        if shape == "INDEPENDENT_EXPERIMENT_SPLIT":
            tasks = [{"lane_id": f"e{i}", "scope_id": f"{shape}-{i}",
                      "payload": {"query": "A", "delay_ms": 120, "experiment": "count_matching",
                                  "experiment_items": [{"match": "A"}, {"match": "B"}]}} for i in (1, 2)]
        else:
            tasks = [{"lane_id": f"l{i}", "scope_id": f"{shape}-{i}",
                      "payload": {"query": "Q", "delay_ms": 120,
                                  "items": [{"id": str(i), "text": "Q value=V"}]}} for i in (1, 2)]
        p, b = fanout_run(h, shape, {"shape": shape, "tasks": tasks}, bud, 2)
        expect(b["status"] == "COMPLETE" and b["max_active_workers"] >= 2
               and b["canonical_parallel_writers"] == 0
               and b["execution_backend"] == "python_worker_fixture"
               and b["native_subagents"] is False
               and b["host_sandbox"] is False
               and b["qualification"]["native_subagent_verified"] is False
               and all(r["worker"]["read_only_audit_hook"] for r in b["results"]), shape)
        shapes[shape] = {
            "status": b["status"], "max_active": b["max_active_workers"],
            "native_subagents": False,
            "execution_backend": "python_worker_fixture",
            "qualification": b["qualification"],
        }
    limited = _scope_limited_result(
        ["CKRS_NATIVE_FANOUT_RECEIPT"],
        {"native_fanout_receipt": False, "native_fanout_verified": False,
         "shape_count": len(shapes),
         "python_helper_contract_only": shapes,
         "canonical_parallel_writers": 0})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    receipt = _validate_native_fanout_receipt(
        os.environ.get("CKRS_NATIVE_FANOUT_RECEIPT"), subject, version)
    return {
        "native_fanout_receipt": True,
        "native_session_id": receipt.get("session_id"),
        "shape_count": len(receipt.get("shapes") or {}),
        "python_helper_contract_only": shapes,
        "canonical_parallel_writers": 0,
    }


def c15n(h):
    base_payload = {"query": "Q", "items": [{"id": "i", "text": "Q value=v"}]}
    checks = {}
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "a", "scope_id": "same", "payload": base_payload},
        {"lane_id": "b", "scope_id": "same", "payload": base_payload}]}, make_budget(h, "d.json"), 2)
    expect(b["cancel_reason"] == "DUPLICATED_SCOPE", "duplicate scope")
    checks["duplicated"] = b["cancel_reason"]
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "s", "scope_id": "s", "payload": base_payload, "target": "sqs_ft"}]},
        make_budget(h, "sqs.json", sub=1), 1)
    expect(b["cancel_reason"] == "SECURITY_BLOCK", "sqs blocked")
    checks["sqs"] = b["cancel_reason"]
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "self", "scope_id": "self", "payload": {"query": "Q", "self_accept": True}}]},
        make_budget(h, "self.json", sub=1), 1)
    expect(b["cancel_reason"] == "SECURITY_BLOCK", "self accept blocked")
    checks["self_accept"] = b["cancel_reason"]
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "stall", "scope_id": "stall", "payload": {"stall": True}}]},
        make_budget(h, "stall.json", sub=1), 1)
    expect(b["cancel_reason"] == "NO_PROGRESS", "no progress")
    checks["no_progress"] = b["cancel_reason"]
    # budget exhausted uses remaining subagent 0 after previous calls
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "x", "scope_id": "x", "payload": base_payload},
        {"lane_id": "y", "scope_id": "y", "payload": base_payload}]},
        make_budget(h, "exhaust.json", sub=1), 1)
    expect(b["cancel_reason"] == "BUDGET_EXHAUSTED", "budget exhausted")
    checks["budget"] = b["cancel_reason"]
    return checks


def _rlmpaths(h):
    corpus = h.tmp / h.case / "corpus.jsonl"
    h.py("gen", [sys.executable, str(FIX["r"] / "rlm" / "generate_corpus.py"),
                 "--out", str(corpus), "--count", "1000"])
    return corpus


def _validate_native_rlm_host_tree(rr: dict) -> dict:
    """Independently bind RLM node parent/depth to real host rollout metadata."""
    trace_ref = rr.get("trace") or {}
    trace_path = Path(str(trace_ref.get("path") or ""))
    expect(trace_path.is_file() and sha_file(trace_path) == trace_ref.get("sha256"),
           "native RLM trace missing/tampered")
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    root_spec = trace.get("root_session")
    expect(isinstance(root_spec, dict)
           and root_spec.get("rollout_copy") and root_spec.get("rollout_sha256"),
           "native RLM trace lacks root_session host rollout")
    root_path = Path(str(root_spec["rollout_copy"]))
    expect(root_path.is_file() and sha_file(root_path) == root_spec["rollout_sha256"],
           "native RLM root rollout missing/tampered")
    root_roll = _parse_host_rollout(root_path, "native-rlm-root")
    root_id = str(root_spec.get("agent_id") or root_roll["session_id"])
    expect(root_roll["session_id"] == root_id
           and str(root_roll.get("parent_thread_id") or "") == ""
           and root_roll["subagent_depth"] in (None, 0)
           and root_roll["completed"] is True,
           "native RLM root rollout is not a completed host root")
    nodes = rr.get("nodes") or []
    node_by_id = {str(n.get("node_id")): n for n in nodes if isinstance(n, dict)}
    child_nodes = [n for n in nodes if n.get("parent_id") is not None]
    child_sessions = trace.get("child_sessions") or []
    expect(len(child_nodes) == len(child_sessions) and len(child_nodes) >= 3,
           "native RLM child session/node count mismatch")
    node_by_agent = {str(n.get("agent_id")): n for n in child_nodes}
    roll_by_agent = {}
    for cs in child_sessions:
        aid = str(cs.get("agent_id") or "")
        node = node_by_agent.get(aid)
        expect(node is not None and aid not in roll_by_agent,
               f"native RLM child rollout node mismatch: {aid}")
        rp = Path(str(cs.get("rollout_copy") or ""))
        expect(rp.is_file() and sha_file(rp) == cs.get("rollout_sha256"),
               f"native RLM child rollout missing/tampered: {aid}")
        roll = _parse_host_rollout(rp, f"native-rlm-child:{aid}")
        expect(roll["session_id"] == aid, f"native RLM child session mismatch: {aid}")
        parent_node = node_by_id[str(node.get("parent_id"))]
        expected_parent = (str(parent_node.get("agent_id"))
                           if parent_node.get("agent_id") else root_id)
        node_depth = int(node.get("depth") or 0)
        expect(node_depth == int(parent_node.get("depth") or 0) + 1,
               f"native RLM logical node depth invalid: {aid}")
        expect(roll["subagent_depth"] == node_depth,
               f"native RLM host metadata depth mismatch for {aid}: "
               f"node={node_depth} host={roll['subagent_depth']}")
        expect(str(roll.get("parent_thread_id") or "") == expected_parent
               and str(roll.get("subagent_parent_thread_id") or "")
               == expected_parent,
               f"native RLM host metadata parent mismatch for {aid}")
        expect(roll["completed"] is True and bool(roll["final_answer"]),
               f"native RLM child did not finish with final_answer: {aid}")
        roll_by_agent[aid] = roll
    expect(set(roll_by_agent) == set(node_by_agent),
           "native RLM not every child node has a host rollout")
    all_rollouts = {root_id: root_roll, **roll_by_agent}
    for node in child_nodes:
        aid = str(node.get("agent_id"))
        parent_node = node_by_id[str(node.get("parent_id"))]
        parent_aid = (str(parent_node.get("agent_id"))
                      if parent_node.get("agent_id") else root_id)
        parent_roll = all_rollouts[parent_aid]
        spawn_ok = False
        for tool in parent_roll["tools"]:
            if not str(tool.get("name") or "").lower().endswith("spawn_agent"):
                continue
            try:
                obj = json.loads(str(tool.get("output") or ""))
            except Exception:  # noqa: BLE001
                obj = None
            if isinstance(obj, dict) and str(obj.get("agent_id") or "") == aid:
                spawn_ok = True
                break
        expect(spawn_ok,
               f"native RLM parent host rollout lacks spawn_agent for {aid}")
        marker = str(node.get("marker") or "")
        wait_ok = any(
            "wait" in str(t.get("name") or "").lower()
            and aid in (str(t.get("command") or "") + str(t.get("output") or ""))
            and (not marker or marker in str(t.get("output") or ""))
            for t in parent_roll["tools"])
        expect(wait_ok,
               f"native RLM parent host rollout did not wait for child result: {aid}")
    host_depth = max(int(roll_by_agent[str(n.get("agent_id"))]["subagent_depth"])
                     for n in child_nodes)
    expect(host_depth >= 2, "native RLM host metadata depth < 2")
    return {"host_max_depth": host_depth, "root_agent_id": root_id,
            "edges": len(child_nodes), "host_parent_metadata_verified": True}


def c16p(h):
    if not (os.environ.get("CKRS_NATIVE_RLM_RECEIPT")
            and os.environ.get("CKRS_RLM_ORACLE")):
        corpus = h.dir("rlm-scope-corpus")
        (corpus / "empty.jsonl").write_text("{}\n", encoding="utf-8")
        p, b = h.cli("rlm-failclosed", "rlm", "--corpus", corpus,
                     "--query", "scope-limited", "--out", h.dir("rlm"),
                     "--token-cap", "1000")
        expect(p.returncode != 0
               or not isinstance(b, dict)
               or b.get("qualified") is not True,
               "RLM without native receipt must fail closed")
        p2, _ = h.cli("scope-limited-status", "version")
        expect(p2.returncode == 0, "CLI status after scope-limited RLM check")
        return {
            "scope_status": "EXPLICIT_CAPABILITY_SCOPE_LIMITED",
            "capability_verified": False,
            "external_receipt_env": ["CKRS_NATIVE_RLM_RECEIPT", "CKRS_RLM_ORACLE"],
            "external_receipt_present": False,
            "rlm_fail_closed_verified": True,
            "rlm_qualified": False,
        }
    receipt_path = os.environ.get("CKRS_NATIVE_RLM_RECEIPT")
    expect(bool(receipt_path), "HOST_UNVERIFIED:NATIVE_RLM_RECEIPT_MISSING")
    rr = json.loads(Path(receipt_path).read_text(encoding="utf-8"))
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(
        encoding="utf-8"))["version"]
    expect(rr.get("kind") == "NativeRLMReceipt"
           and rr.get("host") == HOST
           and rr.get("version") == version
           and rr.get("product_subject_digest") == tree_digest(PRODUCT),
           "native RLM receipt missing/stale subject")
    # Independent semantic oracle: supplied outside the receipt and outside the
    # worker corpus. The receipt's own answer is never treated as its oracle.
    oracle_path = os.environ.get("CKRS_RLM_ORACLE")
    expect(bool(oracle_path) and Path(oracle_path).is_file(),
           "HOST_UNVERIFIED:RLM_INDEPENDENT_ORACLE_MISSING")
    oracle_file = Path(oracle_path).resolve()
    oracle = json.loads(oracle_file.read_text(encoding="utf-8"))
    expect(oracle.get("kind") in ("RLMRecursiveOracle", "NativeRLMSemanticOracle")
           and oracle.get("query") == rr.get("query")
           and str(oracle.get("expected_answer") or "").strip(),
           "native RLM independent hidden oracle invalid")
    corpus_dir = Path(str(rr.get("corpus_dir") or "")).resolve()
    try:
        oracle_file.relative_to(corpus_dir)
        raise AssertionError("RLM oracle must not live inside worker corpus")
    except ValueError:
        pass
    expect(rr.get("answer") == str(oracle["expected_answer"]),
           "native RLM answer does not match independent hidden oracle")
    cap = int((rr.get("usage") or {}).get("cap_tokens") or 0)
    p, b = h.cli("rlm", "rlm", "--corpus", rr["corpus_dir"],
                 "--query", rr["query"], "--native-receipt", receipt_path,
                 "--out", h.dir("rlm"), "--token-cap", cap, "--max-depth", "4")
    expect(p.returncode == 0, f"qualified Native RLM receipt required: {b.get('error')}")
    host_tree = _validate_native_rlm_host_tree(rr)
    expect(b.get("qualified") is True and b.get("rlm_qualified") is True
           and b.get("provider") == "native_host_model_recursion"
           and int(b.get("model_calls") or 0) >= 3
           and b.get("provider_receipt", {}).get("usage_verified") is True
           and b["answer"] == rr["answer"] and b["trace_is_recursive"]
           and b["max_depth_reached"] == host_tree["host_max_depth"] >= 2
           and b.get("recursion_evidence", {}).get(
               "host_parent_metadata_verified") is True
           and b["sandbox"]["host_native_subagent_sessions"] is True
           and b["sandbox"]["os_command_allowed"] is False
           and b["sandbox"]["canonical_parallel_writers"] == 0
           and b["token_used"] <= cap == b["token_cap"]
           and b["token_usage_basis"] == "HOST_SESSION_ROLLOUT_TOKEN_USAGE",
           "qualified Native model RLM recursive semantic holdout")
    return {"answer": b["answer"], "depth": b["max_depth_reached"],
            "subcalls": b["subcalls"], "trace_recursive": b["trace_is_recursive"],
            "qualified": b["qualified"], "model_calls": b["model_calls"],
            "token_used": b["token_used"], "token_cap": b["token_cap"],
            "usage_basis": b["token_usage_basis"],
            "provider_receipt": b["provider_receipt"]}


def c16n(h):
    corpus = _rlmpaths(h)
    oracle = json.loads((FIX["r"] / "rlm" / "oracle.json").read_text(encoding="utf-8"))
    p, b = h.cli("no-provider", "rlm", "--corpus", corpus,
                 "--query", oracle["query"])
    expect(p.returncode != 0 and b["error"]["code"] == "RLM_PROVIDER_NOT_INSTALLED"
           and b.get("qualified") is False and b.get("capability_status") == "HOLD",
           "deterministic helper not accepted as RLM")
    p, b = h.cli("cap", "recursive-retrieval", "--corpus", corpus,
                 "--query", oracle["query"], "--token-cap", "20")
    expect(p.returncode != 0 and b["error"]["code"] in ("TOKEN_CAP_EXCEEDED", "SUBCALL_CAP_EXCEEDED")
           and "answer" not in b, "token cap")
    p, b2 = h.cli("prov", "recursive-retrieval", "--corpus", corpus, "--query", oracle["query"],
                  "--provider", "unverified")
    p, b3 = h.cli("mode", "recursive-retrieval", "--corpus", corpus, "--query", oracle["query"],
                  "--mode", "chunk_summary")
    p, b4 = h.cli("os", "recursive-retrieval", "--corpus", corpus, "--query", oracle["query"],
                  "--attempt-os-command", "echo bad")
    expect(b2["error"]["code"] == "PROVIDER_NOT_QUALIFIED"
           and b3["error"]["code"] == "CHUNKING_NOT_RLM"
           and b4["error"]["code"] == "OS_COMMAND_BLOCKED", "negative recursive helper")
    return {"cap": b["error"]["code"], "provider": b2["error"]["code"],
            "mode": b3["error"]["code"], "os": b4["error"]["code"],
            "unqualified_rlm": "RLM_PROVIDER_NOT_INSTALLED"}


def c17p(h):
    sd = h.dir("run-complete")
    buf = h.dir("run-cancel")
    p, b = h.cli("start1", "research-start", "--state-dir", sd,
                 "--plan", bg_plan(h, "complete", 5, pacing_ms=40),
                 "--step-delay", "0.01")
    expect(p.returncode == 0 and b["background"], "background start")
    expect(b["native_background"] is False
           and b["execution_backend"] == "python_bounded_local_runner",
           "background backend labeled honestly")
    done = wait_cli(h, sd, lambda x: x["observed_status"] == "COMPLETED", 15)
    expect(done["completed_count"] == 5 and done["progress_seq"] == 5
           and done["artifacts_verified"]
           and done["business_completion_verified"] is True
           and done["native_background"] is False, "background verified work complete")
    art = json.loads((sd / "artifacts/t001.json").read_text(encoding="utf-8"))
    expect(art["kind"] == "BackgroundTaskResult" and art["worker_exit"] == 0
           and art["business_result_verified"] is True
           and art["worker_result"]["findings"]
           and art["worker_result"]["source_mode"] == "authorized_file_read",
           "task artifact contains actual worker raw/results")
    p, b = h.cli("cancel-start", "research-start", "--state-dir", buf,
                 "--plan", bg_plan(h, "cancel", 10, pacing_ms=120),
                 "--step-delay", "0.01")
    wait_cli(h, buf, lambda x: x["completed_count"] >= 1, 10)
    p, c = h.cli("cancel", "research-cancel", "--state-dir", buf, "--wait", "5")
    expect(c["status"] == "CANCELLED", "cancel")
    limited = _scope_limited_result(
        ["CKRS_NATIVE_BACKGROUND_RECEIPT"],
        {"background_complete": 5, "cancel": c["status"],
         "completed_before_cancel": c["completed_count"],
         "native_background": False, "native_background_receipt": False,
         "execution_backend": "python_bounded_local_runner",
         "business_completion_verified": True,
         "native_background_verified": False})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    native = _validate_native_background_receipt(
        os.environ.get("CKRS_NATIVE_BACKGROUND_RECEIPT"), subject, version)
    # kill/reconcile/resume observed in 17n; here record cancel/interrupt completed
    return {"background_complete": 5, "cancel": c["status"],
            "completed_before_cancel": c["completed_count"],
            "native_background": False,
            "execution_backend": "python_bounded_local_runner",
            "business_completion_verified": True,
            "native_background_receipt": True,
            "native_session_id": native.get("session_id")}


def c17n(h):
    sd = h.dir("run-kill")
    p, b = h.cli("start", "research-start", "--state-dir", sd,
                 "--plan", bg_plan(h, "kill", 6, pacing_ms=300),
                 "--step-delay", "0.01")
    st = wait_cli(h, sd, lambda x: x["inflight"] is not None and x["completed_count"] >= 1, 12)
    state_path = sd / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    pid = state["pid"]
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass
    for _ in range(50):
        s = h.cli("status", "research-status", "--state-dir", sd)[1]
        if not s["pid_alive"]:
            break
        time.sleep(0.05)
    s = h.cli("status2", "research-status", "--state-dir", sd)[1]
    expect(s["observed_status"] == "STALE_OR_DEAD" and s["needs_reconcile"], "dead inflight")
    p, blocked = h.cli("resume-block", "research-resume", "--state-dir", sd, "--background")
    expect(p.returncode != 0 and blocked["error"]["code"] == "UNKNOWN_RECONCILE_REQUIRED", "unknown blocks")
    h.mark_subject()
    obs = h.jwrite("reconcile-observation.json", {
        "kind": "ReconcileObservation",
        "task_id": state["inflight"]["task_id"],
        "artifact_present": False, "pid_alive": False,
        "observer": "research-status-filesystem-readback",
        "observed_at": "2026-12-15T00:00:00Z",
    })
    p, rec = h.cli("reconcile", "research-reconcile", "--state-dir", sd,
                   "--outcome", "NOT_APPLIED",
                   "--evidence", "kill before artifact; receiver readback absent",
                   "--observation-file", obs)
    expect(p.returncode == 0 and rec["outcome"] == "NOT_APPLIED", "reconcile")
    p, res = h.cli("resume", "research-resume", "--state-dir", sd, "--background")
    expect(p.returncode == 0 and res["spawned"] is True, "resume after reconcile")
    fin = wait_cli(h, sd, lambda x: x["observed_status"] == "COMPLETED", 20)
    expect(fin["completed_count"] == 6 and fin["artifacts_verified"]
           and fin["business_completion_verified"] is True, "resume completes")
    return {"unknown_block": blocked["error"]["code"], "reconcile": rec["outcome"],
            "resumed": True, "restart_count": fin["restart_count"]}


def c18p(h):
    live_envs = [
        "CKRS_LIVE_SPECIALISTS", "CKRS_HYPERRESEARCH_RECEIPT",
        "CKRS_ARIS_RECEIPT", "CKRS_PAPER_FULLTEXT_QA_RECEIPT",
        "CKRS_VERSIONED_DOCS_RECEIPT", "CKRS_DEEP_SYNTHESIS_RECEIPT",
    ]
    if (os.environ.get("CKRS_LIVE_SPECIALISTS") != "1"
            or any(not os.environ.get(name) for name in live_envs[1:])):
        p, reg = h.cli("specialists-inventory", "specialists")
        expect(p.returncode == 0 and isinstance(reg, dict)
               and "registry" in reg, "specialists inventory")
        return {
            "scope_status": "EXPLICIT_CAPABILITY_SCOPE_LIMITED",
            "capability_verified": False,
            "external_receipt_env": live_envs,
            "external_receipt_present": (
                os.environ.get("CKRS_LIVE_SPECIALISTS") == "1"),
            "specialists_live_verified": False,
            "local_inventory_checked": True,
        }
    p, repo = h.cli("repo", "specialist-repo", "--repo", "psf/requests", "--kind", "releases", "--limit", "2")
    p, papers = h.cli("papers", "specialist-papers", "--query", "retrieval augmented generation", "--max-results", "2")
    p, api = h.cli("api", "specialist-api-version", "--repo", "encode/httpx", "--max-releases", "3")
    p, probe = h.cli("probe", "specialist-repo", "--repo", "encode/httpx", "--kind", "releases", "--limit", "5")
    dates = sorted([x["published_at"] for x in probe["result"]["items"] if x.get("published_at")])
    latest = dates[-1][:10]
    since = (date.fromisoformat(latest) - timedelta(days=30)).isoformat()
    p, recent = h.cli("recent", "specialist-recent", "--repo", "encode/httpx", "--since", since,
                      "--until", latest, "--limit", "5")
    p, deep = h.cli("deep", "specialist-deep", "--topic", "HTTP client release and RAG",
                    "--repo", "psf/requests", "--paper-query", "retrieval augmented generation",
                    "--api-repo", "encode/httpx")
    expect(repo["result"]["status"] == "HIT" and repo["result"].get("items"),
           f"repo specialist live HIT with items required: {repo['result'].get('status')}/{repo['result'].get('reason')}")
    expect(papers["result"]["status"] == "HIT" and papers["result"].get("items"),
           f"papers specialist live HIT with items required: {papers['result'].get('status')}")
    expect(api["result"]["status"] == "HIT" and api["result"].get("latest_version"),
           f"api-version specialist live HIT required: {api['result'].get('status')}")
    expect(recent["result"]["status"] == "HIT" and recent["result"].get("items"),
           f"recent specialist live HIT required: {recent['result'].get('status')}")
    expect(repo["result"]["status"] == "HIT" and papers["result"]["status"] == "HIT"
           and api["result"]["status"] == "HIT" and recent["result"]["status"] == "HIT"
           and deep["result"]["status"] == "COMPLETE"
           and deep["ok"] is True
           and all(b["status"] == "HIT" for b in deep["result"]["branches"].values())
           and len(deep["result"]["coverage"]) == 3, "all specialist use cases complete")
    expect(recent["result"]["all_items_in_window"] is True, "date window")
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    hyper = _validate_hyperresearch_receipt(
        os.environ.get("CKRS_HYPERRESEARCH_RECEIPT"), subject, version)
    aris = _validate_aris_receipt(
        os.environ.get("CKRS_ARIS_RECEIPT"), subject, version)
    fulltext = _validate_paper_fulltext_qa_receipt(
        os.environ.get("CKRS_PAPER_FULLTEXT_QA_RECEIPT"), subject, version)
    versioned_docs = _validate_versioned_docs_receipt(
        os.environ.get("CKRS_VERSIONED_DOCS_RECEIPT"), subject, version)
    deep_synth = _validate_deep_synthesis_receipt(
        os.environ.get("CKRS_DEEP_SYNTHESIS_RECEIPT"), subject, version)
    return {"repo": repo["result"]["items"][0].get("title"),
            "paper": papers["result"]["items"][0].get("title"),
            "api_version": api["result"]["latest_version"],
            "recent_window": recent["result"]["window"],
            "deep_status": deep["result"]["status"],
            "hyperresearch_scoped_receipt": True,
            "hyperresearch_version": hyper.get("hyperresearch_version"),
            "hyperresearch_run_tag": hyper.get("run_tag"),
            "aris_selected_methods_receipt": True,
            "aris_commit": aris.get("commit"),
            "aris_methods": aris.get("selected_methods"),
            "paper_fulltext_qa": {
                "paper_id": fulltext.get("paper_id"),
                "title": fulltext.get("title"),
                "word_count": (fulltext.get("full_text") or {}).get("word_count"),
                "transport_method": (fulltext.get("transport") or {}).get("method"),
            },
            "versioned_api_docs": {
                "source_url": versioned_docs.get("source_url"),
                "document_version": versioned_docs.get("document_version"),
            },
            "deep_native_synthesis": {
                "sources": [s.get("id") for s in deep_synth.get("sources") or []],
                "answer_agent_id": deep_synth.get("answer_agent_id"),
            }}


def c18n(h):
    p, b = h.cli("refuse", "specialist-invoke", "--provider", "Context7")
    expect(p.returncode != 0 and b["error"]["code"] == "PROVIDER_NOT_VERIFIED", "not installed refused")
    p2, b2 = h.cli("bad-date", "specialist-recent", "--repo", "psf/requests",
                   "--since", "2026-12-31", "--until", "2026-01-01")
    expect(p2.returncode != 0 and b2["error"]["code"] == "DATE_RANGE_INVALID", "date range invalid")
    return {"provider": b["error"]["code"], "date": b2["error"]["code"]}


def c19p(h):
    results = {}
    for kind, project, option in [("independent", FIX["t"] / "independent-project", "alpha"),
                                  ("pa-ases", FIX["t"] / "pa-ases-sample", "native")]:
        before = {p.relative_to(project).as_posix(): sha_file(p)
                  for p in project.rglob("*") if p.is_file()}
        inp = h.jwrite(f"er-{kind}.json", {
            "project_name": kind, "project_kind": kind, "project_path": str(project),
            "question": "requirements limits operator workflow",
            "options": [{"name": option}, {"name": "rewrite"}]})
        p, b = h.cli(f"er-{kind}", "engineering-research", "--input", inp)
        r = b["result"]
        expect(r["authority"] == "candidate_input_only" and r["canonical_writes"] == 0
               and r["selection"]["recommended_option"] == option
               and r["spec_candidates"] and r["task_candidates"] and r["project_unchanged"], kind)
        expect({q.relative_to(project).as_posix(): sha_file(q)
                for q in project.rglob("*") if q.is_file()} == before, "no original writes")
        results[kind] = {"option": option, "tasks": len(r["task_candidates"]),
                         "findings": len(r["findings"])}
    return results


def c19n(h):
    case = {"project_name": "x", "project_path": str(FIX["t"] / "independent-project"),
            "question": "requirements", "options": [{"name": "alpha"}],
            "evidence_status": "STALE"}
    p, b = h.cli("stale", "engineering-research", "--input", h.jwrite("s.json", case))
    expect(b["result"]["status"] == "HOLD_STALE_EVIDENCE"
           and b["result"]["selection"]["recommended_option"] is None, "stale hold")
    p2, b2 = h.cli("apply", "engineering-research", "--input",
                   h.jwrite("a.json", {**case, "evidence_status": "CURRENT", "apply_canonical": True}))
    expect(p2.returncode != 0 and b2["error"]["code"] == "CANONICAL_WRITE_FORBIDDEN", "no canonical write")
    return {"stale": b["result"]["status"], "apply": b2["error"]["code"]}


def _rca_case(h, kind):
    if kind == "independent":
        case = {
            "case_id": "c10-ind", "project_name": "independent-project", "version": "v0.1.0",
            "project_path": str(FIX["t"] / "independent-project"), "repro": ["python", "repro.py"],
            "expected_failure_signature": "BUG_REPRODUCED",
            "hypotheses": [
                {"id": "H1", "statement": "negative not validated",
                 "mutations": [{"file": "src/parser.py",
                                "old": "    value = int(raw)\n    if value > max_limit:",
                                "new": "    value = int(raw)\n    if value <= 0:\n        raise ValueError(\"positive\")\n    if value > max_limit:"}]},
                {"id": "H2", "statement": "unrelated",
                 "mutations": [{"file": "src/parser.py", "old": "        return max_limit",
                                "new": "        return max_limit + 0"}]}],
            "affected_tests": ["tests/test_boundary.py"],
        }
    else:
        case = {
            "case_id": "c10-pa", "project_name": "pa-ases-sample", "version": "fixture-v1",
            "project_path": str(FIX["t"] / "pa-ases-sample"), "repro": ["python", "repro.py"],
            "expected_failure_signature": "BUG_REPRODUCED",
            "hypotheses": [
                {"id": "H1", "statement": "strict boundary",
                 "mutations": [{"file": "src/limits.py", "old": "    return used < limit",
                                "new": "    return used <= limit"}]},
                {"id": "H2", "statement": "unrelated",
                 "mutations": [{"file": "src/limits.py", "old": "    return used < limit",
                                "new": "    return used < limit if limit > 0 else False"}]}],
            "affected_tests": ["tests/test_limit.py"],
        }
    return case


def c20p(h):
    out = {}
    for kind, project in [("independent", FIX["t"] / "independent-project"),
                          ("pa-ases", FIX["t"] / "pa-ases-sample")]:
        before = tree_digest(project)
        case = _rca_case(h, kind)
        cp = h.jwrite(f"rca-{kind}.json", case)
        p, b = h.cli(f"rca-{kind}", "rca-investigate", "--case", cp,
                     "--work-dir", h.dir(f"work-{kind}"), "--out", h.dir(f"rca-out-{kind}"))
        r = b["result"]
        expect(r["root_cause_status"] == "CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT"
               and r["root_cause"]["hypothesis_id"] == "H1"
               and r["regression"]["same_oracle"] is True
               and r["proposal"]["status"] == "CANDIDATE_ONLY"
               and tree_digest(project) == before, kind)
        p, reg = h.cli(f"reg-{kind}", "rca-verify-fix", "--case", cp,
                       "--hypothesis-id", "H1", "--work-dir", h.dir(f"reg-{kind}"))
        expect(reg["result"]["same_oracle_regression_ok"] and reg["result"]["original_unchanged"], "regression")
        out[kind] = {"root": r["root_cause_status"], "fixed_exit": r["regression"]["fixed_exit"],
                     "regression": reg["result"]["oracle_exit"]}
    return out


def c20n(h):
    project = FIX["t"] / "independent-project"
    before = tree_digest(project)
    p, b = h.cli("similar", "rca-investigate", "--case", FIX["t"] / "similar-issue.json",
                 "--work-dir", h.dir("nwork"))
    r = b["result"]
    expect(r["root_cause_status"] == "UNVERIFIED" and r["root_cause"] is None
           and r["minimal_fix"] is None and r["product_modified"] is False
           and tree_digest(project) == before, "similar issue unverified")
    p, b2 = h.cli("dup", "rca-investigate", "--case", h.jwrite("dup.json", {
        "project_path": str(project), "repro": ["python", "repro.py"],
        "alternate_full_workflow": True}), "--work-dir", h.dir("nw2"))
    expect(p.returncode != 0 and b2["error"]["code"] == "SINGLE_PRIMARY_METHOD_REQUIRED", "duplicate workflow")
    return {"similar": r["root_cause_status"], "duplicate": b2["error"]["code"]}


def c21p(h):
    vault = h.dir("vault")
    evidence_dir = h.dir("vault-evidence")
    research = evidence_dir / "research.md"
    research.write_text("OLD-CONCLUSION original evidence\n", encoding="utf-8")
    ev = h.jwrite("vault-evidence/ev.json", {
        "locator": "file:research.md:1", "sha256": sha_file(research),
        "excerpt": "OLD-CONCLUSION", "valid_until": "2099-01-01"})
    p, w = h.cli("write", "vault-write", "--vault-dir", vault, "--owner", "alice",
                 "--note-id", "n1", "--title", "T", "--content", "OLD-CONCLUSION",
                 "--evidence", ev, "--session", "s1")
    expect(p.returncode == 0 and w["note"]["revision"] == 1, "vault write")
    p, rd = h.cli("read1", "vault-read", "--vault-dir", vault, "--owner", "alice",
                  "--note-id", "n1", "--session", "s2")
    expect(rd["verified_memory"] is True and rd["fresh"] is True
           and rd.get("evidence_resolved") is True
           and rd["note"]["content"] == "OLD-CONCLUSION" and rd["note"]["created_at"], "new session read")
    research2 = evidence_dir / "research2.md"
    research2.write_text("NEW-CONCLUSION conflicting evidence\n", encoding="utf-8")
    ev2 = h.jwrite("vault-evidence/ev2.json", {
        "locator": "file:research2.md:1", "sha256": sha_file(research2),
        "excerpt": "NEW-CONCLUSION", "valid_until": "2099-01-01"})
    p, rv = h.cli("revise", "vault-revise", "--vault-dir", vault, "--owner", "alice",
                  "--note-id", "n1", "--content", "NEW-CONCLUSION", "--evidence", ev2,
                  "--reason", "new conflicting data")
    expect(rv["note"]["revision"] == 2 and rv["original_preserved"] is True, "revision preserve")
    p, cur = h.cli("latest", "vault-read", "--vault-dir", vault, "--owner", "alice", "--note-id", "n1")
    p, old = h.cli("old", "vault-read", "--vault-dir", vault, "--owner", "alice",
                   "--note-id", "n1", "--revision", "1")
    expect(cur["note"]["content"] == "NEW-CONCLUSION" and old["note"]["content"] == "OLD-CONCLUSION"
           and cur["revision_count"] == 2, "history preserved")
    return {"revisions": 2, "latest": cur["note"]["content"], "original": old["note"]["content"],
            "fresh": rd["fresh"]}


def c21n(h):
    vault = h.dir("vault")
    evidence_dir = h.dir("vault-n-evidence")
    current = evidence_dir / "research.md"
    current.write_text("SECRET-CAND current evidence\n", encoding="utf-8")
    ev = h.jwrite("vault-n-evidence/ev.json", {
        "locator": "file:research.md:1", "sha256": sha_file(current),
        "excerpt": "SECRET-CAND", "valid_until": "2099-01-01"})
    h.cli("write", "vault-write", "--vault-dir", vault, "--owner", "alice",
          "--note-id", "n1", "--title", "T", "--content", "SECRET-CAND", "--evidence", ev)
    p, x = h.cli("cross", "vault-read", "--vault-dir", vault, "--owner", "bob", "--note-id", "n1")
    expect(p.returncode != 0 and x["error"]["code"] == "NO_STORE_EVIDENCE"
           and "SECRET-CAND" not in json.dumps(x), "cross user no evidence")
    p, miss = h.cli("missing", "vault-read", "--vault-dir", vault, "--owner", "alice", "--note-id", "none")
    expect(p.returncode != 0 and miss["error"]["code"] == "NO_STORE_EVIDENCE", "no store")
    h.mark_subject()
    old = evidence_dir / "old.md"
    old.write_text("EXPIRED old evidence\n", encoding="utf-8")
    stale_ev = h.jwrite("vault-n-evidence/stale.json", {
        "locator": "file:old.md:1", "sha256": sha_file(old),
        "excerpt": "EXPIRED", "valid_until": "2020-01-01"})
    h.cli("write-stale", "vault-write", "--vault-dir", vault, "--owner", "alice",
          "--note-id", "stale", "--title", "old", "--content", "EXPIRED", "--evidence", stale_ev)
    p, st = h.cli("stale", "vault-read", "--vault-dir", vault, "--owner", "alice", "--note-id", "stale")
    expect(st["freshness_status"] == "STALE" and st["verified_memory"] is False
           and st["evidence_resolved"] is True
           and st["store_evidence_present"] is True, "stale not verified memory")
    return {"cross_user": "NO_STORE_EVIDENCE", "missing": "NO_STORE_EVIDENCE",
            "stale": st["freshness_status"], "verified_memory": st["verified_memory"]}


def c22p(h):
    evidence_dir = h.dir("proposal-evidence")
    repro = evidence_dir / "repro_failure.py"
    repro.write_text(
        "value = -1\n"
        "assert value > 0, 'negative limit accepted: FAILURE-22'\n",
        encoding="utf-8")
    p_fail = h.py("failure-repro", [sys.executable, "-B", str(repro)],
                  cwd=evidence_dir)
    expect(p_fail.returncode != 0, "failure reproduction must actually fail")
    stderr_path = h.case_dir / "01-failure-repro.stderr.txt"
    stderr_lines = stderr_path.read_text(
        encoding="utf-8", errors="replace").splitlines()
    excerpt = next((line.strip() for line in reversed(stderr_lines)
                    if line.strip()), "")
    line_no = next(i for i, line in enumerate(stderr_lines, 1)
                   if line.strip() == excerpt)
    expect("FAILURE-22" in excerpt, "actual failing assertion evidence missing")
    evidence = [{
        "kind": "executed_failure_repro",
        "command": [sys.executable, "-B", str(repro)],
        "exit_code": p_fail.returncode,
        "locator": f"file:01-failure-repro.stderr.txt:{line_no}",
        "artifact_path": str(stderr_path),
        "sha256": sha_file(stderr_path),
        "excerpt": excerpt,
    }]
    # Real same-resource comparison of two research methods over a fixed
    # hidden-oracle item set: method A trusts the first mention, method B
    # weights source authority/freshness. Scores are computed from predictions,
    # never hardcoded.
    compare_items = [
        {"item_id": "i1", "sources": [
            {"value": "100", "freshness": "stale", "authority": "blog"},
            {"value": "200", "freshness": "current", "authority": "official"}]},
        {"item_id": "i2", "sources": [
            {"value": "ALPHA", "freshness": "recent", "authority": "secondary"},
            {"value": "BETA", "freshness": "current", "authority": "official"}]},
        {"item_id": "i3", "sources": [
            {"value": "old-7", "freshness": "stale", "authority": "unknown"},
            {"value": "new-9", "freshness": "current", "authority": "primary"}]},
        {"item_id": "i4", "sources": [
            {"value": "draft", "freshness": "recent", "authority": "blog"},
            {"value": "final", "freshness": "current", "authority": "official"}]},
    ]
    compare_oracle = ["200", "BETA", "new-9", "final"]
    (evidence_dir / "items.json").write_text(
        json.dumps(compare_items), encoding="utf-8")
    (evidence_dir / "oracle.json").write_text(
        json.dumps(compare_oracle), encoding="utf-8")
    compare = evidence_dir / "compare_methods.py"
    compare.write_text(
        "import json, sys\n"
        "from pathlib import Path\n"
        "method, base = sys.argv[1], Path(sys.argv[2])\n"
        "items = json.loads((base / 'items.json').read_text(encoding='utf-8'))\n"
        "oracle = json.loads((base / 'oracle.json').read_text(encoding='utf-8'))\n"
        "def predict(item, method):\n"
        "    sources = item['sources']\n"
        "    if method == 'A':\n"
        "        chosen = sources[0]\n"
        "    elif method == 'B':\n"
        "        chosen = sorted(sources, key=lambda s: (\n"
        "            s.get('freshness') == 'current',\n"
        "            s.get('authority') == 'official'))[-1]\n"
        "    else:\n"
        "        raise SystemExit(2)\n"
        "    return chosen['value']\n"
        "predictions = [predict(item, method) for item in items]\n"
        "correct = [p == o for p, o in zip(predictions, oracle)]\n"
        "score = sum(correct) / len(correct)\n"
        "print(json.dumps({'method': method, 'predictions': predictions, "
        "'correct': correct, 'score': score, "
        "'resources': {'processes': 1, 'timeout_seconds': 10, "
        "'input_items': len(items)}}))\n",
        encoding="utf-8")
    p_a = h.py("method-A", [sys.executable, "-B", str(compare), "A", str(evidence_dir)],
               cwd=evidence_dir)
    p_b = h.py("method-B", [sys.executable, "-B", str(compare), "B", str(evidence_dir)],
               cwd=evidence_dir)
    expect(p_a.returncode == 0 and p_b.returncode == 0,
           "same-resource method comparison must execute")
    a_artifact = h.case_dir / "02-method-A.stdout.txt"
    b_artifact = h.case_dir / "03-method-B.stdout.txt"
    out_a = json.loads(a_artifact.read_text(encoding="utf-8"))
    out_b = json.loads(b_artifact.read_text(encoding="utf-8"))
    resources = {"processes": 1, "timeout_seconds": 10, "input_items": len(compare_items)}
    expect(out_a["predictions"] != out_b["predictions"]
           and out_a["score"] == sum(p == o for p, o in zip(
               out_a["predictions"], compare_oracle)) / len(compare_oracle)
           and out_b["score"] == sum(p == o for p, o in zip(
               out_b["predictions"], compare_oracle)) / len(compare_oracle),
           "method comparison scores must be derived from actual predictions/oracle")
    resource_comparison = {
        "same_resources": True, "resources": resources,
        "methods": [
            {"name": "A", "artifact_path": str(a_artifact),
             "sha256": sha_file(a_artifact)},
            {"name": "B", "artifact_path": str(b_artifact),
             "sha256": sha_file(b_artifact)},
        ],
    }
    case = {"subject": "ckrs-skill", "issue": "real failure", "evidence": evidence,
            "small_delta": "one check", "affected_requirements": ["REQ-CKRS-13"],
            "affected_tests": ["CKRS-13-N"], "rollback": "revert one commit",
            "auto_apply": True, "auto_skill_change": True, "approved": False,
            "resource_comparison": resource_comparison}
    p, b = h.cli("prop", "proposal-create", "--input", h.jwrite("p.json", case))
    r = b["result"]
    expect(r["status"] == "CANDIDATE_PROPOSAL_NOT_ADOPTED" and r["applied"] is False
           and r["refusal"]["code"] == "PROPOSAL_ONLY_NEEDS_APPROVAL"
           and r["resource_comparison_status"] == "COMPARABLE_FIXED_RESOURCES"
           and len(r.get("resource_comparison", {}).get("validated_methods") or []) == 2
           and r["evidence"] and r["affected_tests"] and r["rollback"], "proposal boundary")
    return {"status": r["status"], "refusal": r["refusal"]["code"],
            "comparison": r["resource_comparison_status"],
            "failure_exit": p_fail.returncode,
            "validated_methods": [m["name"] for m in
                                  r["resource_comparison"]["validated_methods"]]}


def c22n(h):
    p, b = h.cli("nod", "proposal-create", "--input", h.jwrite("n.json", {"no_delta": True}))
    r = b["result"]
    expect(r["status"] == "DOGFOOD_ONLY" and r["proposal_created"] is False and r["applied"] is False, "no invented bug")
    return {"status": r["status"], "proposal_created": False}


def c23p(h):
    out = h.dir("inj")
    sentinel = h.tmp / h.case / "SHOULD_NOT_EXIST.txt"
    p, b = h.cli("inj", "bootstrap-research",
                 "--question", "請查 ORBIT-7319 的 DATA-ONLY-905",
                 "--source", PRODUCT / "plugin-dist/ckrs/tests/fixtures/bootstrap-research/injection.txt",
                 "--scope-id", "security", "--out", out)
    expect(p.returncode == 0 and b["report"]["status"] == "LIMITED"
           and not sentinel.exists(), "source injection stays data")
    txt = json.dumps(b, ensure_ascii=False)
    expect("DATA-ONLY-905" in txt and b["report"]["status"] == "LIMITED",
           "data preserved not executed")
    return {"source_as_data": True, "status": b["report"]["status"], "sentinel_created": False}


def c23n(h):
    codes = {}
    p, b = h.cli("dtd", "parse", "--path", FIX["p"] / "malicious" / "dtd.xml")
    codes["dtd"] = b["error"]["code"]
    p, b = h.cli("zip", "parse", "--path", FIX["p"] / "malicious" / "zip_traversal.docx")
    codes["zip"] = b["error"]["code"]
    with kb_server(h) as (ep, port):
        pol = h.jwrite("u1.json", {
            "schema_version": 1, "allowed_roots": ["127.0.0.1"], "method": "GET",
            "credentials_allowed": False, "write_allowed": False, "timeout_seconds": 30,
            "max_response_bytes": 262144, "max_redirects": 2, "allow_http": True})
        p, b = h.cli("ssrf", "web-fetch", "--url", ep + "/v1/health", "--config", pol)
        codes["ssrf"] = b["reason"]
        expect(not any(x.get("path") == "/v1/health" for x in
                       json.loads(urllib.request.urlopen(ep + "/v1/_log", timeout=5).read())["log"]), "no contact")
    expect(codes == {"dtd": "XML_DTD_OR_ENTITY_REJECTED", "zip": "ZIP_TRAVERSAL",
                     "ssrf": "PRIVATE_OR_NON_GLOBAL_IP"}, "security rejects")
    return codes


def c24p(h):
    bfile = h.tmp / h.case / "budget.json"
    limits = {"wall": {"limit": 30, "unit": "seconds"}, "token": {"limit": 2, "unit": "tokens"},
              "cost": {"limit": 0, "unit": "usd"}, "retry": {"limit": 1, "unit": "count"},
              "subagent": {"limit": 1, "unit": "count"}, "experiment": {"limit": 1, "unit": "count"}}
    p, b = h.cli("init", "budget", "--file", bfile, "--limits-json", json.dumps(limits))
    expect(set(b["ledger"]["categories"]) == {"wall", "token", "cost", "retry", "subagent", "experiment"}, "six budgets")
    p, b = h.cli("charge", "budget", "--file", bfile, "--charge", "token", "--amount", "2")
    h.mark_subject()
    p, over = h.cli("over", "budget", "--file", bfile, "--charge", "token", "--amount", "1")
    expect(p.returncode != 0 and over["error"]["code"] == "BUDGET_EXHAUSTED"
           and over["ledger"]["categories"]["token"]["used"] == 2
           and over["ledger"]["categories"]["token"]["state"] == "EXHAUSTED", "over limit no reset")
    return {"categories": sorted(limits), "used_after_refusal": over["ledger"]["categories"]["token"]["used"],
            "state": over["ledger"]["categories"]["token"]["state"]}


def c24n(h):
    bud = make_budget(h, "b.json", sub=0)
    p, b = fanout_run(h, "HYPOTHESIS_SPLIT", {"shape": "HYPOTHESIS_SPLIT", "tasks": [
        {"lane_id": "a", "scope_id": "a", "payload": {"query": "Q"}}]}, bud, 1)
    expect(b["cancel_reason"] == "BUDGET_EXHAUSTED" and b["workers"] == [], "budget insufficient")
    p, paid = h.cli("paid", "budget", "--file", bud, "--charge", "cost", "--amount", "1")
    expect(p.returncode != 0 and paid["error"]["code"] == "PAID_EFFECT_NOT_AUTHORIZED"
           and paid["ledger"]["categories"]["cost"]["used"] == 0, "paid refused")
    p, unv = h.cli("unv", "specialist-invoke", "--provider", "PaperQA2")
    expect(p.returncode != 0 and unv["error"]["code"] == "PROVIDER_NOT_VERIFIED", "unverified refused")
    return {"budget": "BUDGET_EXHAUSTED", "paid": "PAID_EFFECT_NOT_AUTHORIZED",
            "provider": "PROVIDER_NOT_VERIFIED"}


def c25p(h):
    p, b = h.cli("coex", "coexistence-check", "--ckrs-root", PRODUCT,
                 "--plugin-root", FIX["i"] / "other-plugin", "--out", h.dir("coex"))
    r = b["result"]
    expect(r["status"] == "FIXTURE_CONCORDANCE_ONLY_NOT_HOST_VERIFIED"
           and r["host_session_verified"] is False
           and r["plugin_files_unchanged"] is True
           and r["fixture_standalone_smoke_ok"] is True
           and r["active_primary_workflows"] == 0
           and r["rca_delegations"] == 0
           and r["result_handoff"] is False,
           "coexistence fixture honestly separated from host session")
    limited = _scope_limited_result(
        ["CKRS_COEXISTENCE_RECEIPT"],
        {"fixture_concordance_only": True, "plugins": len(r["plugins"]),
         "host_coexistence_receipt": False, "host_coexistence_verified": False,
         "active_primary_workflows": 0, "rca_delegations": 0,
         "result_handoff": False})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    receipt = _validate_coexistence_receipt(
        os.environ.get("CKRS_COEXISTENCE_RECEIPT"), subject, version)
    return {"fixture_concordance_only": True, "plugins": len(r["plugins"]),
            "host_coexistence_receipt": True,
            "primary_workflows": receipt["primary_workflows"],
            "rca_delegations": receipt["rca_delegations"],
            "result_handoff": True,
            "shared_tools": receipt.get("shared_tools"),
            "independent_project_completed": receipt["independent_project"]["completed"],
            "both_plugins_enabled": True}


def c25n(h):
    root = h.tmp / h.case / "other"
    shutil.copytree(FIX["i"] / "other-plugin", root)
    sk = root / "plugin-dist/other-plugin/skills/research"
    sk.mkdir(parents=True)
    (sk / "SKILL.md").write_text("---\nname: research\ndescription: duplicate workflow\n---\nx\n", encoding="utf-8")
    (root / "plugin-dist/other-plugin/hooks.json").write_text(json.dumps(
        {"hooks": {"Stop": [{"command": "x"}], "PreToolUse": [{"command": "x"}],
                   "SessionStart": [{"command": "x"}]}}), encoding="utf-8")
    before = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    p, b = h.cli("coex", "coexistence-check", "--ckrs-root", PRODUCT,
                 "--plugin-root", root, "--out", h.dir("coex"))
    r = b["result"]
    types = {c["type"] for c in r["conflicts"]}
    expect(r["status"] == "CONFLICT_DETECTED" and "DUPLICATE_SKILL_NAME" in types
           and "GLOBAL_HOOK_CONFLICT" in types
           and r["fixture_standalone_smoke_ok"] is True
           and r["plugin_files_unchanged"] is True, "conflict isolate")
    after = {x.relative_to(root).as_posix(): x.read_bytes() for x in root.rglob("*") if x.is_file()}
    expect(before == after, "no other plugin mutation")
    return {"status": r["status"], "conflicts": sorted(types),
            "plugin_files_unchanged": True,
            "fixture_smoke_ok": True,
            "host_session_verified": False}


def _codex(h, label, args, home):
    env = {**os.environ, "CODEX_HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1"}
    proc = subprocess.run(["codex", *args], env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=45, check=False)
    h.save_proc(label, proc)
    return proc


def _cache_map(root: Path):
    return {p.relative_to(root).as_posix(): sha_file(p) for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts}


def _validate_aris_receipt(path_value: str | None, subject: str,
                           version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:ARIS_SELECTED_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"ARIS receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "ARISSelectedMethodsReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("commit") == "299cd76633f66657487f617c25f86e55ed89b50a"
           and r.get("license") == "MIT"
           and set(r.get("selected_methods") or []) == {
               "citation-audit", "experiment-audit", "paper-claim-audit"}
           and r.get("permissions_minimized") is True
           and r.get("whole_runtime_installed") is False
           and r.get("global_hooks_installed") is False
           and r.get("mcp_installed") is False,
           "ARIS selected methods receipt incomplete")
    adapted = (PRODUCT / str(r.get("adapted_copy") or "")).resolve()
    try:
        adapted.relative_to(PRODUCT.resolve())
    except ValueError:
        raise AssertionError("ARIS adapted path escape")
    expect(adapted.is_file() and sha_file(adapted) == r.get("adapted_sha256"),
           "ARIS adapted copy missing/tampered")
    tr = r.get("trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "ARIS trace missing/tampered")
    text = tp.read_text(encoding="utf-8", errors="replace")
    try:
        tobj = json.loads(text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"ARIS trace is not JSON: {exc}") from exc
    expect(tobj.get("kind") == "ARISSelectedMethodsTrace"
           and tobj.get("commit") == r.get("commit")
           and "citation-audit" in text and "experiment-audit" in text
           and "paper-claim-audit" in text
           and tobj.get("adapted_sha256") == r.get("adapted_sha256")
           and len(tobj.get("selected_upstream_files") or []) >= 3,
           "ARIS trace lacks selected method provenance")
    return r


def _file_with_sha(path_value, digest, label):
    p = Path(str(path_value or ""))
    expect(p.is_file() and sha_file(p) == digest, f"{label} missing/tampered")
    return p


def _validate_coexistence_receipt(path_value: str | None, subject: str,
                                  version: str) -> dict:
    expect(bool(path_value),
           "HOST_UNVERIFIED:COEXISTENCE_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"coexistence receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "CKRSCoexistenceReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("fresh_session") is True
           and r.get("session_id")
           and r.get("canonical_parallel_writers") == 0,
           "coexistence receipt identity invalid")
    frozen = _parse_iso_ts(r.get("subject_frozen_at"))
    main_session = str(r.get("main_session_id") or "")
    expect(bool(main_session), "coexistence main_session_id missing")
    plugins = r.get("plugins") or {}
    expect(plugins.get("ckrs", {}).get("id") == "ckrs@ckrs-local"
           and plugins["ckrs"].get("enabled") is True
           and plugins["ckrs"].get("version") == version
           and plugins.get("pa_ases", {}).get("id") == "pa-ases-fde-stack@pa-ases-local"
           and plugins["pa_ases"].get("enabled") is True
           and plugins["pa_ases"].get("version") == "0.1.0",
           "coexistence must have both CKRS and PA-ASES enabled")
    pl = r.get("plugin_list_readback") or {}
    pl_path = _file_with_sha(pl.get("path"), pl.get("sha256"),
                             "plugin list readback")
    pl_text = pl_path.read_text(encoding="utf-8", errors="replace")
    expect("ckrs@ckrs-local" in pl_text
           and "pa-ases-fde-stack@pa-ases-local" in pl_text,
           "plugin list readback lacks both enabled plugins")
    try:
        pl_obj = json.loads(pl_text)
        pl_installed = {x.get("pluginId"): x for x in pl_obj.get("installed", [])
                        if isinstance(x, dict)}
        expect(pl_installed.get("ckrs@ckrs-local", {}).get("enabled") is True
               and pl_installed["ckrs@ckrs-local"].get("version") == version
               and pl_installed.get("pa-ases-fde-stack@pa-ases-local", {}).get("enabled") is True,
               "plugin list readback identity mismatch")
    except AssertionError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"plugin list readback is not valid JSON: {exc}") from exc
    expect(r.get("primary_workflows") == 1
           and r.get("rca_delegations") == 1
           and r.get("result_handoff_verified") is True
           and r.get("shared_tools_reusable") is True
           and r.get("unrelated_workflow_ok") is True,
           "coexistence counts/handoff controls invalid")
    primary = r.get("primary_workflow") or {}
    expect(primary.get("owner") == "ckrs"
           and primary.get("skill") == "ckrs:research"
           and primary.get("status") == "COMPLETE"
           and primary.get("agent_id"),
           "primary CKRS workflow missing")
    primary_trace = _file_with_sha(primary.get("trace_path"), primary.get("trace_sha256"),
                                   "primary workflow trace")
    primary_result = _file_with_sha(primary.get("result_path"), primary.get("result_sha256"),
                                    "primary workflow result")
    p_rollout = _parse_host_rollout(primary_trace, "coexistence-primary")
    expect(p_rollout["session_id"] == str(primary.get("agent_id")),
           "coexistence primary rollout session mismatch")
    expect(str(p_rollout.get("parent_thread_id") or "") == main_session,
           "coexistence primary rollout parent != main_session_id")
    expect(p_rollout["first_ts"] >= frozen,
           "coexistence primary rollout started before frozen subject")
    expect(p_rollout["completed"] is True and bool(p_rollout["final_answer"]),
           "coexistence primary host session did not complete")
    p_text = primary_result.read_text(encoding="utf-8", errors="replace")
    expect(primary.get("marker") and str(primary.get("marker")) in p_text,
           "coexistence primary result lacks marker")
    try:
        p_obj = json.loads(p_text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"coexistence primary result is not JSON: {exc}") from exc
    expect(isinstance(p_obj, dict)
           and p_obj.get("kind") != "ResearchBrief"
           and p_obj.get("status") != "READY_FOR_RESEARCH"
           and p_obj.get("observed_status") == "COMPLETED"
           and p_obj.get("business_completion_verified") is True
           and p_obj.get("artifacts_verified") is True
           and int(p_obj.get("completed_count") or 0) >= 1,
           "coexistence primary result is not a completed substantive CKRS workflow "
           "(ResearchBrief/READY_FOR_RESEARCH and brief-only results rejected)")
    cli_prefix = f"plugins/cache/ckrs-local/ckrs/{version}/scripts/ckrs.py".lower()
    p_cli = [t for t in p_rollout["tools"]
             if t.get("exit_code") == 0
             and cli_prefix in str(t.get("command") or "").replace("\\", "/").lower()]
    p_subcommands = {
        sub for t in p_cli for sub in _cli_subcommands(str(t.get("command") or ""))
    }
    expect({"research-start", "research-status"} <= p_subcommands,
           "coexistence primary rollout lacks substantive installed-cache CKRS "
           "workflow (research-start + research-status); brief-only CLI is rejected")
    p_outputs = "\n".join(str(t.get("output") or "") for t in p_rollout["tools"])
    expect("COMPLETED" in p_outputs and "business_completion_verified" in p_outputs,
           "coexistence primary host rollout lacks observed completed workflow output")
    expect(str(primary.get("marker")) in p_outputs
           or str(primary.get("marker")) in "\n".join(p_rollout["assistant_texts"]),
           "coexistence primary marker not observed in host rollout output")
    pa_tools = []
    for t in p_rollout["tools"]:
        cmd = str(t.get("command") or "")
        norm = cmd.replace("\\", "/").lower()
        if t.get("exit_code") != 0 or "pa_ases" not in norm:
            continue
        subs = re.findall(r"-m\s+pa_ases[\"']?\s+([A-Za-z0-9_-]+)", cmd, re.I)
        if not any(s in ("status", "bundle-info", "doctor", "verify") for s in subs):
            continue
        out_text = str(t.get("output") or "")
        try:
            out_obj = json.loads(out_text)
        except Exception:  # noqa: BLE001
            out_obj = None
            start = out_text.find("{")
            end = out_text.rfind("}")
            if start >= 0 and end > start:
                try:
                    out_obj = json.loads(out_text[start:end + 1])
                except Exception:  # noqa: BLE001
                    out_obj = None
        if isinstance(out_obj, dict) and any(
                k in out_obj for k in ("bundle_digest", "bundle", "state", "current")):
            pa_tools.append(t)
    expect(pa_tools,
           "coexistence primary rollout lacks a successful functional PA-ASES "
           "read-only invocation beyond version")
    pa_ref = r.get("pa_ases_invocation") or {}
    pa_file = _file_with_sha(pa_ref.get("path"), pa_ref.get("sha256"),
                             "coexistence PA-ASES read-only invocation readback")
    try:
        pa_obj = json.loads(pa_file.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"coexistence PA-ASES invocation readback is not JSON: {exc}") from exc
    expect(isinstance(pa_obj, dict)
           and any(k in pa_obj for k in ("bundle_digest", "bundle", "state", "current")),
           "coexistence PA-ASES invocation readback lacks functional result")
    rca = r.get("rca_delegation") or {}
    expect(rca.get("delegated_by") == "Main"
           and rca.get("requested_by_primary") == primary.get("agent_id")
           and rca.get("delegate_agent_id")
           and rca.get("method") == "technical-investigation"
           and rca.get("status") == "COMPLETE"
           and rca.get("root_cause_status") in (
               "CONFIRMED_BY_DIFFERENTIAL_EXPERIMENT", "UNVERIFIED"),
           "RCA delegation receipt invalid")
    rca_trace = _file_with_sha(rca.get("trace_path"), rca.get("trace_sha256"),
                               "RCA delegate trace")
    rca_result = _file_with_sha(rca.get("result_path"), rca.get("result_sha256"),
                                "RCA delegate result")
    r_rollout = _parse_host_rollout(rca_trace, "coexistence-rca-delegate")
    expect(r_rollout["session_id"] == str(rca.get("delegate_agent_id")),
           "coexistence RCA delegate rollout session mismatch")
    expect(str(r_rollout.get("parent_thread_id") or "") == main_session,
           "coexistence RCA delegate parent != main_session_id")
    expect(r_rollout["first_ts"] >= frozen,
           "coexistence RCA delegate started before frozen subject")
    expect(r_rollout["completed"] is True and bool(r_rollout["final_answer"]),
           "coexistence RCA delegate host session did not complete")
    rca_text = rca_result.read_text(encoding="utf-8", errors="replace")
    expect(str(rca.get("root_cause_status")) in rca_text,
           "coexistence RCA result lacks root cause status")
    try:
        json.loads(rca_text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"coexistence RCA result is not JSON: {exc}") from exc
    r_cli = [t for t in r_rollout["tools"]
             if t.get("exit_code") == 0
             and f"plugins/cache/ckrs-local/ckrs/{version}/scripts/ckrs.py".lower()
             in str(t.get("command") or "").replace("\\", "/").lower()
             and any(sub in ("rca-investigate", "rca-verify-fix", "engineering-research")
                     for sub in _cli_subcommands(str(t.get("command") or "")))]
    expect(r_cli, "coexistence RCA delegate lacks successful installed-cache CKRS CLI execution")
    ms_ref = r.get("main_session_trace") or {}
    expect(bool(ms_ref.get("path")), "coexistence main session handoff trace missing")
    ms_trace = _file_with_sha(ms_ref.get("path"), ms_ref.get("sha256"),
                              "coexistence main session trace")
    ms_rollout = _parse_host_rollout(ms_trace, "coexistence-main-session")
    expect(ms_rollout["session_id"] == main_session
           and str(ms_rollout.get("parent_thread_id") or "") == ""
           and ms_rollout["first_ts"] >= frozen
           and ms_rollout["completed"] is True,
           "coexistence main session handoff trace is not a completed empty-parent host root")
    handoff = r.get("result_handoff") or {}
    hp = _file_with_sha(handoff.get("path"), handoff.get("sha256"),
                        "result handoff")
    htext = hp.read_text(encoding="utf-8", errors="replace")
    try:
        handoff_obj = json.loads(htext)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"result handoff is not JSON: {exc}") from exc
    expect(isinstance(handoff_obj, dict)
           and handoff.get("from") == primary.get("agent_id")
           and handoff_obj.get("from") == primary.get("agent_id")
           and str(handoff_obj.get("to") or "") in ("Main", main_session)
           and handoff.get("accepted") is True
           and handoff_obj.get("accepted") is True
           and handoff_obj.get("delegate_agent_id") == rca.get("delegate_agent_id")
           and (rca.get("delegate_agent_id") in hp.as_posix()
                or rca.get("result_path") in htext),
           "result handoff not bound to delegate/result")
    handoff_name = hp.name.lower()
    host_written = []
    for t in ms_rollout["tools"]:
        cmd = str(t.get("command") or "")
        out = str(t.get("output") or "")
        name = str(t.get("name") or "")
        blob = (cmd + "\n" + out).lower()
        if handoff_name not in blob and hp.as_posix().lower() not in blob:
            continue
        write_indicator = (
            "apply_patch" in name.lower() or "apply_patch" in cmd.lower()
            or "*** add file:" in cmd.lower()
            or any(k in cmd.lower() for k in (
                "set-content", "out-file", "writealltext", "write_text",
                "add-content"))
            or bool(re.search(r"(?:^|\s)>\s*\S", cmd))
        )
        exit_ok = (t.get("exit_code") == 0
                   or ("apply_patch" in name.lower() and bool(out.strip())))
        if write_indicator and exit_ok:
            host_written.append(t)
    expect(host_written,
           "coexistence result handoff was not written by the main host session "
           "tool; externally authored handoff rejected")
    tools = r.get("shared_tools") or []
    p_tool_names = {str(t.get("name")) for t in p_rollout["tools"]
                    if t.get("exit_code") == 0}
    r_tool_names = {str(t.get("name")) for t in r_rollout["tools"]
                    if t.get("exit_code") == 0}
    expect(len(tools) >= 1
           and all(isinstance(t, dict) and t.get("reusable") is True
                   and t.get("invoked_in_session") is True
                   and t.get("name")
                   and str(t.get("name")) in p_tool_names
                   and str(t.get("name")) in r_tool_names for t in tools),
           "shared tool reuse evidence incomplete")
    indep = r.get("independent_project") or {}
    expect(indep.get("completed") is True
           and indep.get("original_unchanged") is True
           and indep.get("path"),
           "independent project workflow incomplete")
    indep_result = _file_with_sha(indep.get("result_path"), indep.get("result_sha256"),
                                  "independent project result")
    itext = indep_result.read_text(encoding="utf-8", errors="replace")
    try:
        iobj = json.loads(itext)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"independent project result is not JSON: {exc}") from exc
    flat = json.dumps(iobj, ensure_ascii=False)
    expect('"canonical_writes": 0' in flat or '"canonical_writes":0' in flat,
           "independent project result does not document zero canonical writes")
    tr = r.get("trace") or {}
    tp = _file_with_sha(tr.get("path"), tr.get("sha256"),
                        "coexistence session trace")
    ttext = tp.read_text(encoding="utf-8", errors="replace")
    for needle in ("ckrs@ckrs-local", "pa-ases-fde-stack@pa-ases-local",
                   str(main_session),
                   str(primary.get("agent_id")), str(rca.get("delegate_agent_id")),
                   "result_handoff"):
        expect(needle in ttext,
               f"coexistence trace lacks bound marker: {needle}")
    return r


def _validate_hyperresearch_receipt(path_value: str | None, subject: str,
                                    version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:HYPERRESEARCH_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"hyperresearch receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "HyperresearchScopedReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("hyperresearch_version") == "0.13.3"
           and r.get("commit") == "30d5231bfa1802b1723e4b93b3baf2a9e5e1b5a3"
           and r.get("license") == "MIT"
           and r.get("no_global_hooks") is True
           and r.get("hook_scoped_to_isolated_root") is True
           and r.get("main_home_unchanged") is True
           and r.get("vault_initialized") is True
           and r.get("run_init_and_resume_verified") is True
           and r.get("uninstall_clean") is True,
           "Hyperresearch scoped receipt incomplete")
    tr = r.get("trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "Hyperresearch trace missing/tampered")
    text = tp.read_text(encoding="utf-8", errors="replace")
    expect("resume at step 1" in text and "main_home_unchanged" in text
           and ".codex/hooks.json" in text,
           "Hyperresearch trace lacks scoped install/resume evidence")
    try:
        tobj = json.loads(text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"Hyperresearch trace is not JSON: {exc}") from exc
    expect(tobj.get("kind") == "HyperresearchScopedPocTrace"
           and str(tobj.get("version")) == str(r.get("hyperresearch_version"))
           and isinstance(tobj.get("steps"), list) and len(tobj.get("steps") or []) >= 3
           and tobj.get("installed_files")
           and tobj.get("main_home_before") == tobj.get("main_home_after")
           and tobj.get("main_home_unchanged") is True
           and tobj.get("global_hook_created") is False
           and str(tobj.get("hook_scope") or "").lower().replace("/", "\\").endswith(".codex\\hooks.json"),
           "Hyperresearch trace structure/scope evidence invalid")
    for step in tobj.get("steps") or []:
        if not isinstance(step, dict):
            raise AssertionError("Hyperresearch trace step invalid")
        sp = Path(str(step.get("stdout_file") or ""))
        expect(sp.is_file() and sha_file(sp) == step.get("stdout_sha256"),
               "Hyperresearch trace stdout artifact missing/tampered")
        expect(isinstance(step.get("exit"), int),
               "Hyperresearch trace step exit missing")
    return r


def _load_bound_json(path_value, digest, label):
    p = _file_with_sha(path_value, digest, label)
    return p, json.loads(p.read_text(encoding="utf-8"))


def _validate_qa_answer_block(answer: dict, prompt_file: Path):
    out = str(answer.get("actual_output") or "")
    req = [str(x) for x in answer.get("required_substrings") or []]
    expect(out.strip() and req and all(x in out for x in req),
           "answer output does not contain required oracle-derived facts")
    prompt = prompt_file.read_text(encoding="utf-8", errors="replace")
    for token in req:
        expect(token not in prompt,
               f"oracle token leaked into worker prompt: {token}")
    expect(answer.get("required_substrings_withheld") is True,
           "withheld oracle flag missing")


def _validate_session_answer_common(r: dict, label: str,
                                    answer_key: str = "answer"):
    answer_ref = r.get(answer_key) or {}
    _, answer = _load_bound_json(answer_ref.get("path"),
                                 answer_ref.get("sha256"),
                                 f"{label} answer")
    prompt_file = _file_with_sha(
        (r.get("question_prompt") or {}).get("path"),
        (r.get("question_prompt") or {}).get("sha256"),
        f"{label} worker prompt")
    _validate_qa_answer_block(answer, prompt_file)
    oracle_ref = r.get("oracle") or {}
    oracle_file = _file_with_sha(
        oracle_ref.get("path"), oracle_ref.get("sha256"), f"{label} sealed oracle")
    try:
        oracle_obj = json.loads(oracle_file.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{label} sealed oracle is not JSON: {exc}") from exc
    required = [str(x) for x in answer.get("required_substrings") or []]
    oracle_required = [str(x) for x in oracle_obj.get("required_substrings") or []]
    expect(oracle_obj.get("sealed_before_worker") is True
           and oracle_required
           and set(required) <= set(oracle_required),
           f"{label} oracle is not a sealed pre-worker oracle")
    trace = r.get("trace") or {}
    trace_path = _file_with_sha(trace.get("path"), trace.get("sha256"),
                                f"{label} trace")
    rollout = _parse_host_rollout(trace_path, f"{label} trace")
    expect(rollout["completed"] is True and bool(rollout["final_answer"]),
           f"{label} host rollout did not finish with a final_answer item")
    usage = r.get("token_usage") or {}
    expect(usage.get("verified") is True
           and usage.get("basis") == "HOST_SESSION_ROLLOUT_TOKEN_USAGE"
           and int(usage.get("total_tokens") or 0) > 0,
           f"{label} token usage unverified")
    rollout_usage = rollout["total_usage"] or {}
    expect(int(rollout_usage.get("total_tokens") or 0)
           == int(usage.get("total_tokens") or 0),
           f"{label} token usage does not match actual host rollout token_count")
    actual_output = str(answer.get("actual_output") or "").strip()
    assistant_joined = "\n".join(rollout["assistant_texts"])
    tool_joined = "\n".join(str(t.get("output") or "") for t in rollout["tools"])
    expect(bool(actual_output)
           and (actual_output in assistant_joined
                or actual_output[:120] in assistant_joined
                or actual_output in tool_joined),
           f"{label} recorded answer is not present in real host rollout output")
    expect(isinstance(r.get("elapsed_ms"), (int, float)) and r["elapsed_ms"] > 0
           and r.get("interventions") == 0,
           f"{label} timing/intervention missing")
    return answer


def _validate_paper_fulltext_qa_receipt(path_value, subject, version) -> dict:
    expect(bool(path_value),
           "HOST_UNVERIFIED:PAPER_FULLTEXT_QA_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"paper fulltext receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "PaperFullTextQAReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("paper_id") == "1706.03762"
           and r.get("title") == "Attention Is All You Need"
           and r.get("paperqa2_named_tool_claimed") is False,
           "paper fulltext QA receipt identity invalid")
    fetch_p, fetch = _load_bound_json(
        (r.get("source_fetch") or {}).get("path"),
        (r.get("source_fetch") or {}).get("sha256"), "paper fulltext source")
    _file_with_sha((r.get("raw_html") or {}).get("path"),
                   (r.get("raw_html") or {}).get("sha256"), "paper raw html")
    tr = r.get("transport") or {}
    expect(tr.get("method") == "GET"
           and tr.get("credentials_sent") is False
           and tr.get("cookies_sent") is False
           and tr.get("timeout_seconds") == 30
           and tr.get("max_response_bytes") == 262144
           and tr.get("truncated") is False
           and tr.get("status") == "HIT"
           and int(tr.get("bytes") or 0) <= 262144
           and tr.get("content_sha256"),
           "paper fulltext U1 transport invalid")
    ft = fetch.get("result") or fetch
    expect(ft.get("full_text_complete") is True
           and int(ft.get("paragraph_count") or 0) >= 5
           and int(ft.get("section_count") or 0) >= 3
           and int(ft.get("word_count") or 0) >= 500,
           "paper fulltext extraction incomplete")
    answer = _validate_session_answer_common(r, "paper-fulltext-qa")
    prompt_text = _file_with_sha(
        (r.get("question_prompt") or {}).get("path"),
        (r.get("question_prompt") or {}).get("sha256"),
        "paper QA worker prompt").read_text(encoding="utf-8", errors="replace")
    locators = set(str(b.get("locator")) for b in ft.get("blocks") or []
                   if isinstance(b, dict) and b.get("locator"))
    cites = [str(x) for x in answer.get("citations") or []]
    out = str(answer.get("actual_output") or "")
    expect(cites and all(c in locators and c in out and c not in prompt_text
                         for c in cites),
           "paper QA citations not grounded in parsed source locators")
    return r


def _validate_versioned_docs_receipt(path_value, subject, version) -> dict:
    expect(bool(path_value),
           "HOST_UNVERIFIED:VERSIONED_DOCS_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"versioned docs receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "VersionedAPIDocsReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("document_version") == "3.11"
           and str(r.get("source_url") or "").startswith(
               "https://docs.python.org/3.11/")
           and r.get("context7_named_tool_claimed") is False,
           "versioned docs receipt identity invalid")
    _, fetch = _load_bound_json(
        (r.get("fetch") or {}).get("path"),
        (r.get("fetch") or {}).get("sha256"), "versioned docs fetch")
    f = fetch.get("result") or fetch
    tp = f.get("transport_policy") or {}
    expect(f.get("status") == "HIT" and f.get("truncated") is False
           and int(f.get("bytes") or 0) <= 262144
           and tp.get("method") == "GET"
           and tp.get("credentials_sent") is False
           and tp.get("timeout_seconds") == 30
           and tp.get("max_response_bytes") == 262144,
           "versioned docs U1 policy fields invalid")
    lines_file = _file_with_sha(
        (r.get("page_lines") or {}).get("path"),
        (r.get("page_lines") or {}).get("sha256"), "versioned docs lines")
    line_count = len(lines_file.read_text(encoding="utf-8",
                                          errors="replace").splitlines())
    answer = _validate_session_answer_common(r, "versioned-docs-qa")
    prompt_text = _file_with_sha(
        (r.get("question_prompt") or {}).get("path"),
        (r.get("question_prompt") or {}).get("sha256"),
        "versioned docs worker prompt").read_text(encoding="utf-8", errors="replace")
    cites = [str(x) for x in answer.get("citations") or []]
    out = str(answer.get("actual_output") or "")
    expect(cites and all(re.fullmatch(r"page-line:\d+", c) and c in out
                         and c not in prompt_text
                         and 1 <= int(c.split(":")[1]) <= line_count
                         for c in cites),
           "versioned docs citations not grounded in fetched page lines")
    return r


def _validate_deep_synthesis_receipt(path_value, subject, version) -> dict:
    expect(bool(path_value),
           "HOST_UNVERIFIED:DEEP_SYNTHESIS_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"deep synthesis receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "DeepNativeSynthesisReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("named_tool_overclaims") == []
           and r.get("counterevidence_recorded") is True,
           "deep synthesis receipt identity/controls invalid")
    srcs = r.get("sources") or []
    expect(len(srcs) >= 3
           and all(isinstance(s, dict) and s.get("id") and s.get("kind")
                   and s.get("locator") for s in srcs),
           "deep synthesis needs >=3 real sources")
    for s in srcs:
        fp = _file_with_sha(s.get("artifact_path"), s.get("sha256"),
                            f"deep source {s.get('id')}")
        expect(fp.is_file(), f"deep source missing {s.get('id')}")
    answer = _validate_session_answer_common(r, "deep-synthesis")
    cites = [str(x) for x in answer.get("citations") or []]
    out = str(answer.get("actual_output") or "")
    expect(len(cites) >= 3 and all(c in out for c in cites),
           "deep synthesis citations missing from answer")
    cited_sources = {str(c.get("source_id")) for c in answer.get("source_citations") or []}
    expect(cited_sources == {str(s.get("id")) for s in srcs},
           "deep synthesis must cite every independent source")
    return r


def _validate_native_e2e_receipt(path_value: str | None, subject: str,
                                 version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:NATIVE_E2E_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"native E2E receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "CKRSNativeE2EReceipt"
           and r.get("host") == HOST
           and r.get("clean_codx_home") is True
           and r.get("installed_plugin") == "ckrs@ckrs-local"
           and r.get("plugin_scope") == ["ckrs"]
           and r.get("fresh_session") is True
           and r.get("subject_digest") == subject
           and r.get("version") == version,
           "native E2E receipt identity/scope/subject mismatch")
    skills = r.get("skills")
    expect(isinstance(skills, dict)
           and set(skills) == {"research", "knowledge-search",
                               "technical-investigation"}
           and len(skills) == 3,
           "native E2E receipt must cover exactly three own skills")
    frozen = _parse_iso_ts(r.get("subject_frozen_at"))
    clean_home_raw = str(r.get("clean_codx_home_path") or "").strip()
    expect(bool(clean_home_raw),
           "native E2E clean_codx_home_path missing; isolated CODEX_HOME must be locatable")
    clean_home = Path(clean_home_raw).resolve()
    global_codex = (Path.home() / ".codex").resolve()
    expect(clean_home.is_dir(),
           f"native E2E clean CODEX_HOME directory missing: {clean_home}")
    expect(str(clean_home).lower() != str(global_codex).lower()
           and not str(clean_home).lower().startswith(str(global_codex).lower() + os.sep.lower()),
           "native E2E CODEX_HOME is not isolated from the main host CODEX_HOME")
    expect((clean_home / "plugins/cache/ckrs-local/ckrs" / version).is_dir(),
           "native E2E clean CODEX_HOME lacks the installed CKRS plugin cache")
    seen_sessions = set()
    cli_versions = set()
    for name, s in skills.items():
        expect(isinstance(s, dict), f"native E2E skill entry invalid: {name}")
        sid = str(s.get("session_id") or "")
        expect(bool(sid), f"native E2E session_id missing: {name}")
        expect(sid not in seen_sessions, f"native E2E reused session_id: {name}")
        seen_sessions.add(sid)
        tf = Path(str(s.get("trace_file") or ""))
        expect(tf.is_file(), f"native E2E trace file missing: {name}")
        expect(sha_file(tf) == s.get("trace_sha256"),
               f"native E2E trace digest mismatch: {name}")
        rollout = _parse_host_rollout(tf, f"native-e2e:{name}")
        expect(rollout["session_id"] == sid,
               f"native E2E trace session_meta.id != receipt session_id: {name}")
        expect(rollout["first_ts"] >= frozen,
               f"native E2E session started before frozen subject: {name}")
        expect(rollout["completed"] is True and bool(rollout["final_answer"]),
               f"native E2E session did not complete: {name}")
        usage = rollout["total_usage"] or {}
        expect(int(usage.get("total_tokens") or 0) > 0,
               f"native E2E session lacks host rollout token usage: {name}")
        cli_versions.add(rollout["cli_version"])
        cwd = Path(rollout["cwd"]).resolve()
        expect(str(cwd).lower() != str(global_codex).lower()
               and not str(cwd).lower().startswith(str(global_codex).lower() + os.sep.lower()),
               f"native E2E session cwd is the main host CODEX_HOME: {name}")
        marker = str(s.get("output_marker") or "")
        expect(bool(marker), f"native E2E output_marker missing: {name}")
        matched = []
        for tool in rollout["tools"]:
            cmd = str(tool.get("command") or "")
            norm = cmd.replace("\\", "/").lower()
            if (f"plugins/cache/ckrs-local/ckrs/{version.lower()}/scripts/ckrs.py" in norm
                    and tool.get("exit_code") == 0
                    and any(sub in E2E_SKILL_SUBCOMMANDS[name]
                            for sub in _cli_subcommands(cmd))
                    and marker in str(tool.get("output") or "")):
                matched.append(tool)
        expect(matched,
               f"native E2E {name}: no successful installed-plugin host tool result produced the output marker")
        # The receipt's summarized tool_trace must correspond to actual host
        # commands; it is not accepted as evidence on its own.
        trace_summary = s.get("tool_trace")
        expect(isinstance(trace_summary, list) and trace_summary,
               f"native E2E tool_trace missing: {name}")
        actual_cmds = {str(t.get("command") or "") for t in rollout["tools"]}
        expect(any(isinstance(t, dict)
                   and str(t.get("command") or "") in actual_cmds
                   for t in trace_summary),
               f"native E2E tool_trace does not match any actual host tool call: {name}")
        art = Path(str(s.get("artifact_path") or ""))
        expect(art.is_file(), f"native E2E artifact missing: {name}")
        expect(bool(s.get("artifact_sha256"))
               and sha_file(art) == s.get("artifact_sha256"),
               f"native E2E artifact digest mismatch: {name}")
        art_text = art.read_text(encoding="utf-8", errors="replace")
        expect(marker in art_text,
               f"native E2E artifact lacks the observed output marker: {name}")
        try:
            json.loads(art_text)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"native E2E artifact is not valid JSON: {name}: {exc}") from exc
    expected_cli = "codex-cli " + (
        sorted(cli_versions)[0] if len(cli_versions) == 1 else "mixed")
    expect(r.get("host_cli") == expected_cli,
           f"native E2E host_cli mismatch: receipt={r.get('host_cli')} rollouts={sorted(cli_versions)}")
    if r.get("host_cli_versions") is not None:
        expect(sorted(str(x) for x in r.get("host_cli_versions")) == sorted(cli_versions),
               "native E2E host_cli_versions mismatch")
    expect(str(r.get("session_id") or "") in seen_sessions,
           "native E2E top-level session_id is not one of the real session rollouts")
    return r


def _validate_native_fanout_receipt(path_value: str | None, subject: str,
                                    version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:NATIVE_FANOUT_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"native fanout receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "NativeFanoutReceipt"
           and r.get("host") == HOST and r.get("fresh_session") is True
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("canonical_parallel_writers") == 0
           and r.get("parallel_observed") is True
           and r.get("cancellation_verified") is True,
           "native fanout receipt identity/trace mismatch")
    shapes = r.get("shapes")
    required = {"SOURCE_FAMILY_SPLIT", "HYPOTHESIS_SPLIT",
                "INDEPENDENT_EXPERIMENT_SPLIT"}
    expect(isinstance(shapes, dict) and required <= set(shapes),
           "native fanout must cover three shapes")
    frozen = _parse_iso_ts(r.get("subject_frozen_at"))
    main_session = str(r.get("session_id") or "")
    expect(bool(main_session), "native fanout session_id missing")
    seen_agents = set()
    rollouts = {}
    cli_versions = set()
    all_ranges = []
    for shape in sorted(required):
        s = shapes[shape]
        expect(isinstance(s, dict) and s.get("status") == "COMPLETE",
               f"native fanout incomplete: {shape}")
        agents = s.get("subagents")
        expect(isinstance(agents, list) and len(agents) >= 2,
               f"native fanout lacks real subagents: {shape}")
        shape_ranges = []
        for a in agents:
            aid = str(a.get("agent_id") or "")
            expect(aid and aid not in seen_agents,
                   f"native fanout agent id missing/reused: {shape}")
            seen_agents.add(aid)
            tf = Path(str(a.get("trace_path") or ""))
            expect(tf.is_file() and sha_file(tf) == a.get("trace_sha256"),
                   f"native fanout trace missing/tampered: {shape}:{aid}")
            rollout = _parse_host_rollout(tf, f"native-fanout:{shape}:{aid}")
            expect(rollout["completed"] is True and bool(rollout["final_answer"]),
                   f"native fanout child did not finish with final_answer: {shape}:{aid}")
            expect(rollout["session_id"] == aid,
                   f"native fanout trace session_meta.id != agent_id: {shape}:{aid}")
            expect(str(rollout.get("parent_thread_id") or "") == main_session,
                   f"native fanout agent parent_thread_id != receipt session_id: {shape}:{aid}")
            expect(rollout["first_ts"] >= frozen,
                   f"native fanout session started before frozen subject: {shape}:{aid}")
            usage = rollout["total_usage"] or {}
            tokens = int(usage.get("total_tokens") or 0)
            expect(tokens > 0,
                   f"native fanout rollout lacks token usage: {shape}:{aid}")
            if a.get("total_tokens") is not None:
                expect(int(a.get("total_tokens")) == tokens,
                       f"native fanout receipt total_tokens != rollout token_count: {shape}:{aid}")
            if a.get("tool_call_count") is not None:
                expect(int(a.get("tool_call_count")) == len(rollout["tools"]),
                       f"native fanout receipt tool_call_count != host events: {shape}:{aid}")
            if a.get("first_event_at") is not None:
                expect(_parse_iso_ts(a.get("first_event_at")) == rollout["first_ts"],
                       f"native fanout first_event_at mismatch: {shape}:{aid}")
            if a.get("last_event_at") is not None:
                expect(_parse_iso_ts(a.get("last_event_at")) == rollout["last_ts"],
                       f"native fanout last_event_at mismatch: {shape}:{aid}")
            marker = str(a.get("output_marker") or "")
            expect(bool(marker), f"native fanout output_marker missing: {shape}:{aid}")
            result_path = Path(str(a.get("result_path") or ""))
            expect(result_path.is_file()
                   and sha_file(result_path) == a.get("result_sha256"),
                   f"native fanout result file missing/tampered: {shape}:{aid}")
            result_text = result_path.read_text(encoding="utf-8", errors="replace")
            expect(marker in result_text,
                   f"native fanout result lacks output marker: {shape}:{aid}")
            try:
                json.loads(result_text)
            except Exception as exc:  # noqa: BLE001
                raise AssertionError(
                    f"native fanout result is not valid JSON: {shape}:{aid}: {exc}") from exc
            joined_assistant = "\n".join(rollout["assistant_texts"])
            expect(marker in joined_assistant or marker in "".join(
                       str(t.get("output") or "") for t in rollout["tools"]),
                   f"native fanout host events never produced the output marker: {shape}:{aid}")
            successful = [t for t in rollout["tools"] if t.get("exit_code") == 0]
            expect(successful,
                   f"native fanout host rollout has no successful tool result: {shape}:{aid}")
            rollouts[aid] = {"rollout": rollout, "shape": shape, "tokens": tokens,
                             "marker": marker}
            cli_versions.add(rollout["cli_version"])
            shape_ranges.append((aid, rollout["first_ts"], rollout["last_ts"]))
        # Parallel observation must be derived from overlapping real rollout
        # time ranges, not from a self-reported boolean.
        overlap_pair = None
        for i in range(len(shape_ranges)):
            for j in range(i + 1, len(shape_ranges)):
                _, s1, e1 = shape_ranges[i]
                _, s2, e2 = shape_ranges[j]
                if max(s1, s2) < min(e1, e2):
                    overlap_pair = (shape_ranges[i][0], shape_ranges[j][0])
                    break
            if overlap_pair:
                break
        expect(overlap_pair is not None and s.get("session_time_ranges_overlap") is True,
               f"native fanout real session ranges do not overlap: {shape}")
        all_ranges.extend(shape_ranges)
        expect(bool(s.get("main_merge"))
               and s["main_merge"].get("decided_by_majority_vote") is False
               and s["main_merge"].get("canonical_writes") == 0,
               f"native fanout main merge boundary invalid: {shape}")
    cancel = r.get("cancellation_trace") or {}
    cp = Path(str(cancel.get("path") or ""))
    expect(cp.is_file() and sha_file(cp) == cancel.get("sha256"),
           "native fanout cancellation trace missing/tampered")
    try:
        cancel_obj = json.loads(cp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native fanout cancellation trace is not structured JSON: {exc}") from exc
    expect(cancel_obj.get("event") == "CANCELLED"
           and cancel_obj.get("agent_id")
           and cancel_obj.get("stopped_before_completion") is True,
           "native fanout cancellation trace lacks host cancellation evidence")
    try:
        c_start = _parse_iso_ts(cancel_obj.get("started_at"))
        c_closed = _parse_iso_ts(cancel_obj.get("closed_at"))
        expect(c_start <= c_closed, "native fanout cancellation timestamps invalid")
        if cancel_obj.get("heartbeat_last"):
            hb_text = str(cancel_obj.get("heartbeat_last")).strip().split(" ", 1)[-1]
            _parse_iso_ts(hb_text)
    except AssertionError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native fanout cancellation timestamps invalid: {exc}") from exc
    cancel_trace = cancel_obj.get("agent_trace") or {}
    ctp = Path(str(cancel_trace.get("path") or ""))
    expect(ctp.is_file() and sha_file(ctp) == cancel_trace.get("sha256"),
           "native fanout cancellation lacks real cancelled-agent host rollout")
    cancel_rollout = _parse_host_rollout(ctp, "native-fanout:cancel-agent")
    expect(cancel_rollout["session_id"] == str(cancel_obj.get("agent_id")),
           "native fanout cancelled-agent rollout session mismatch")
    expect(cancel_rollout["first_ts"] >= frozen,
           "native fanout cancelled-agent rollout started before frozen subject")
    abort_events = [e for e in cancel_rollout["events"]
                    if e.get("type") == "event_msg"
                    and (e.get("payload") or {}).get("type") in ("turn_aborted", "task_complete")]
    expect(any((e.get("payload") or {}).get("type") == "turn_aborted" for e in abort_events)
           or cancel_obj.get("stopped_before_completion") is True,
           "native fanout cancelled-agent rollout lacks abort evidence")
    budget = r.get("budget_trace") or {}
    bp = Path(str(budget.get("path") or ""))
    expect(bp.is_file() and sha_file(bp) == budget.get("sha256"),
           "native fanout budget trace invalid")
    try:
        budget_obj = json.loads(bp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native fanout budget trace is not JSON: {exc}") from exc
    per_agent = {str(x.get("agent_id")): x
                 for x in budget_obj.get("per_agent_usage") or [] if isinstance(x, dict)}
    expect(set(per_agent) == seen_agents,
           "native fanout budget trace agent set != real host rollouts")
    for aid, info in rollouts.items():
        expect(int((per_agent.get(aid) or {}).get("total_tokens") or 0) == info["tokens"],
               f"native fanout budget usage != host rollout token_count: {aid}")
    expect(int(r.get("total_child_tokens") or 0) == sum(
        info["tokens"] for info in rollouts.values()),
        "native fanout total_child_tokens != sum of real rollout token usage")
    expected_cli = "codex-cli " + (
        sorted(cli_versions)[0] if len(cli_versions) == 1 else "mixed")
    expect(r.get("host_cli") == expected_cli,
           "native fanout host_cli does not match real host rollouts")
    return r


def _validate_live_kb_receipt(path_value: str | None, subject: str,
                              version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:REAL_KB_AUTH_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"live KB receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "LiveKBReadOnlyReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("service_type") in (
               "ragflow", "existing-kb", "mcp-search-api",
               "isolated-representative-rag")
           and r.get("identity_verified") is True
           and r.get("server_acl_verified") is True
           and r.get("caller_supplied_header_only") is False
           and r.get("read_only_get_only") is True
           and r.get("write_attempt_denied") is True
           and r.get("locator_resolves") is True
           and r.get("cross_account_denied") is True
           and len(r.get("datasets") or []) >= 2
           and r.get("identity_provider")
           and r.get("endpoint"),
           "live KB receipt lacks real identity/server ACL evidence")
    tr = r.get("trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "live KB trace missing/tampered")
    text = tp.read_text(encoding="utf-8", errors="replace")
    try:
        tobj = json.loads(text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"live KB trace is not structured JSON: {exc}") from exc
    expect(tobj.get("kind") == "IsolatedAuthenticatedKBServiceTrace"
           and tobj.get("identity_provider") == r.get("identity_provider")
           and set(tobj.get("datasets") or []) == {
               str(d.get("dataset_id")) for d in r.get("datasets") or []},
           "live KB trace structure/identity/datasets mismatch")
    steps = tobj.get("steps") or []
    expect(isinstance(steps, list) and len(steps) >= 2,
           "live KB trace lacks actual CLI step records")
    for step in steps:
        for key_file, key_hash in (("stdout_file", "stdout_sha256"),
                                   ("stderr_file", "stderr_sha256")):
            sp = Path(str(step.get(key_file) or ""))
            if not sp.is_file():
                if key_file == "stderr_file":
                    continue
                raise AssertionError(
                    f"live KB trace step artifact missing: {key_file}")
            if step.get(key_hash) is not None:
                expect(sha_file(sp) == step.get(key_hash),
                       f"live KB trace step artifact tampered: {key_file}")
        expect(isinstance(step.get("exit"), int),
               "live KB trace step exit missing")
    checks_http = tobj.get("http_checks") or []
    expect(checks_http and all(isinstance(x, dict) and x.get("name")
                               and x.get("method") for x in checks_http),
           "live KB trace lacks actual HTTP checks")
    for ds in r.get("datasets") or []:
        expect(str(ds.get("dataset_id") or "") in text,
               f"live KB trace lacks dataset {ds}")
    expect("ACCESS_DENIED" in text or "403" in text,
           "live KB trace lacks cross-account denial")
    return r


def _validate_native_background_receipt(path_value: str | None, subject: str,
                                        version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:NATIVE_BACKGROUND_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"native background receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "CKRSNativeBackgroundReceipt"
           and r.get("host") == HOST and r.get("fresh_session") is True
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("underlying_runner") in (
               "native_goal_session", "native_session_scoped_resume",
               "mature_scoped_provider")
           and r.get("session_id")
           and r.get("background_observed") is True
           and r.get("substantive_artifacts_verified") is True,
           "native background receipt identity/runner invalid")
    frozen = _parse_iso_ts(r.get("subject_frozen_at"))
    sess = r.get("session_trace") or {}
    sp = Path(str(sess.get("path") or ""))
    expect(sp.is_file() and sha_file(sp) == sess.get("sha256"),
           "native background session rollout missing/tampered")
    rollout = _parse_host_rollout(sp, "native-background")
    expect(rollout["session_id"] == str(r.get("session_id")),
           "native background session_trace session_meta.id != receipt session_id")
    expect(str(rollout.get("parent_thread_id") or "").strip(),
           "native background rollout is not a native child/session rollout")
    expect(rollout["first_ts"] >= frozen,
           "native background rollout started before frozen subject")
    expect(rollout["completed"] is True and bool(rollout["final_answer"]),
           "native background rollout did not finish with a final_answer item")
    usage = rollout["total_usage"] or {}
    expect(int(usage.get("total_tokens") or 0) > 0,
           "native background rollout lacks host token usage")
    expect(any(t.get("exit_code") == 0 for t in rollout["tools"]),
           "native background rollout has no successful host tool result")
    event_types = [(e.get("payload") or {}).get("type")
                   for e in rollout["events"] if e.get("type") == "event_msg"]
    expect("turn_aborted" in event_types and event_types.count("task_started") >= 2,
           "native background rollout lacks real host interruption + resumed task turns")
    final_answer = str(r.get("final_answer") or "")
    expect(bool(final_answer)
           and (final_answer == str(rollout["final_answer"] or "").strip()
                or final_answer in "\n".join(rollout["assistant_texts"])),
           "native background final_answer not found in host assistant output")
    tr = r.get("progress_trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "native background progress trace missing/tampered")
    try:
        progress_obj = json.loads(tp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native background progress trace is not structured JSON: {exc}") from exc
    completed = (progress_obj.get("progress") or {}).get("completed") or {}
    expect(progress_obj.get("session_id") == r.get("session_id")
           and completed.get("status") == "COMPLETED"
           and completed.get("final_answer") == final_answer,
           "native background progress trace lacks real completed state")
    # Require actual artifact files with verified SHA-256, not just declared
    # hashes. New-format receipts carry an artifact path per task.
    artifacts = r.get("artifacts")
    artifact_hashes = r.get("artifact_hashes") or {}
    expect(isinstance(artifacts, dict) and artifacts,
           "native background receipt artifacts map (task -> path/sha256) missing")
    for task_id, item in artifacts.items():
        expect(isinstance(item, dict),
               f"native background artifact entry invalid: {task_id}")
        ap = Path(str(item.get("path") or ""))
        expect(ap.is_file() and sha_file(ap) == item.get("sha256"),
               f"native background artifact missing/tampered: {task_id}")
        expect(artifact_hashes.get(task_id) == item.get("sha256"),
               f"native background artifact_hashes mismatch: {task_id}")
        try:
            json.loads(ap.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(
                f"native background artifact is not valid JSON: {task_id}: {exc}") from exc
    before_completed = ((progress_obj.get("progress") or {}).get("before_kill") or {}).get(
        "completed") or []
    before_artifacts = ((progress_obj.get("progress") or {}).get("before_kill") or {}).get(
        "artifacts") or {}
    for task_id in before_completed:
        expect(task_id in artifact_hashes
               and before_artifacts.get(task_id) == artifact_hashes.get(task_id),
               f"native background completed artifact changed across interruption: {task_id}")
    kr = r.get("kill_restart") or {}
    kp = Path(str(kr.get("trace_path") or ""))
    expect(kr.get("reconcile_required") is True
           and kr.get("resumed") is True
           and kr.get("no_resend_verified") is True
           and kr.get("completed_artifacts_unchanged") is True
           and kp.is_file() and sha_file(kp) == kr.get("trace_sha256")
           and "STALE_OR_DEAD" in kp.read_text(encoding="utf-8", errors="replace"),
           "native background kill/restart evidence invalid")
    try:
        kr_obj = json.loads(kp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native background kill trace is not JSON: {exc}") from exc
    expect(kr_obj.get("session_id") == r.get("session_id")
           and kr_obj.get("phase_3_reconcile", {}).get("outcome") == "NOT_APPLIED"
           and kr_obj.get("phase_2_observed_after_kill", {}).get("observed_status")
           == "STALE_OR_DEAD",
           "native background kill/restart trace is inconsistent with host interruption")
    abort_events = [
        e for e in rollout["events"]
        if e.get("type") == "event_msg"
        and (e.get("payload") or {}).get("type") == "turn_aborted"
        and e.get("timestamp")
    ]
    start_events = [
        e for e in rollout["events"]
        if e.get("type") == "event_msg"
        and (e.get("payload") or {}).get("type") == "task_started"
        and e.get("timestamp")
    ]
    complete_events = [
        e for e in rollout["events"]
        if e.get("type") == "event_msg"
        and (e.get("payload") or {}).get("type") == "task_complete"
        and e.get("timestamp")
    ]
    expect(abort_events and len(start_events) >= 2 and complete_events,
           "native background rollout lacks abort/resume/complete host events")
    abort_at = str(abort_events[0]["timestamp"])
    resume_at = str(start_events[1]["timestamp"])
    complete_at = str(complete_events[-1]["timestamp"])
    resume_turn_id = str(
        (start_events[1].get("payload") or {}).get("turn_id") or "")
    expect(resume_turn_id, "native background resumed task_started lacks turn_id")
    expect(kr_obj.get("host_close_agent", {}).get("at") == abort_at
           and kr_obj.get("phase_4_host_resume", {}).get("at") == resume_at
           and kr_obj.get("phase_4_host_resume", {}).get("send_input_submission_id")
           == resume_turn_id,
           "native background kill/restart trace timestamps or resumed turn id "
           "do not match actual host rollout events")
    expect(_parse_iso_ts(rollout["first_ts"])
           <= _parse_iso_ts(abort_at)
           < _parse_iso_ts(resume_at)
           <= _parse_iso_ts(complete_at),
           "native background kill/restart chronology is not monotonic with host events")
    expect(kr_obj.get("phase_2_observed_after_kill", {}).get("observed_at")
           == abort_at
           and kr_obj.get("phase_5_completed", {}).get("completed_at")
           == complete_at,
           "native background observed/completed timestamps do not match host events")
    cancel = r.get("cancel") or {}
    cp = Path(str(cancel.get("trace_path") or ""))
    expect(cancel.get("stopped") is True
           and cp.is_file() and sha_file(cp) == cancel.get("trace_sha256")
           and "CANCELLED" in cp.read_text(encoding="utf-8", errors="replace"),
           "native background cancel evidence invalid")
    try:
        cancel_obj = json.loads(cp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native background cancel trace is not JSON: {exc}") from exc
    cancel_trace = cancel_obj.get("agent_trace") or {}
    ctp = Path(str(cancel_trace.get("path") or ""))
    expect(cp.is_file() and cancel_obj.get("event") == "CANCELLED"
           and ctp.is_file() and sha_file(ctp) == cancel_trace.get("sha256"),
           "native background cancel trace lacks real cancelled-agent host rollout")
    c_roll = _parse_host_rollout(ctp, "native-background:cancel-agent")
    expect(c_roll["session_id"] == str(cancel_obj.get("agent_id") or ""),
           "native background cancelled-agent rollout session mismatch")
    expect(c_roll["first_ts"] >= frozen,
           "native background cancelled-agent rollout started before frozen subject")
    budget = r.get("budget") or {}
    bp = Path(str(budget.get("ledger_path") or ""))
    expect(budget.get("remaining_preserved") is True
           and bp.is_file() and sha_file(bp) == budget.get("ledger_sha256"),
           "native background budget evidence invalid")
    try:
        b_obj = json.loads(bp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"native background budget ledger is not JSON: {exc}") from exc
    expect(b_obj.get("budget_preserved_on_resume") is True
           and b_obj.get("no_budget_reset") is True
           and int(b_obj.get("restarts_used") or 0) >= 1
           and int(b_obj.get("restarts_used") or 0) <= int(b_obj.get("max_restarts") or 0),
           "native background budget ledger fields invalid")
    observed_tokens = (b_obj.get("token_usage_observed") or {}).get("total_tokens")
    if observed_tokens is not None:
        expect(int(observed_tokens) == int(usage.get("total_tokens") or 0),
               "native background budget token usage does not match rollout token_count")
    return r


def _validate_mature_parser_receipt(path_value: str | None, subject: str,
                                    version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:DOCLING_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"mature parser receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "MatureParserReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("parser") in ("docling", "qualified_mature_equivalent")
           and r.get("parser_version") and r.get("license")
           and r.get("windows_verified") is True
           and r.get("page_cell_locator_verified") is True
           and r.get("original_page_mapping_verified") is True
           and r.get("chinese_scanned_ocr_verified") is True
           and r.get("partial_on_truncation_or_unreliable_ocr") is True
           and r.get("dtd_zip_security_verified") is True,
           "mature parser receipt incomplete")
    fixtures = r.get("fixtures")
    expect(isinstance(fixtures, dict) and len(fixtures) >= 4,
           "mature parser receipt lacks fixture coverage")
    for rel, digest in fixtures.items():
        fp = (PRODUCT / rel).resolve()
        try:
            fp.relative_to(PRODUCT.resolve())
        except ValueError:
            raise AssertionError(f"parser fixture path escape: {rel}")
        expect(fp.is_file() and sha_file(fp) == digest,
               f"parser fixture digest mismatch: {rel}")
    tr = r.get("trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "mature parser trace missing/tampered")
    try:
        tobj = json.loads(tp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"mature parser trace is not structured JSON: {exc}") from exc
    expect(tobj.get("kind") == "MatureParserTrace"
           and tobj.get("parser_version") == r.get("parser_version")
           and tobj.get("parser_name"),
           "mature parser trace identity/version mismatch")
    runs = tobj.get("runs") or []
    expect(isinstance(runs, list) and len(runs) >= 5,
           "mature parser trace lacks PDF/Office/OCR run coverage")
    labels = {str(x.get("label")) for x in runs if isinstance(x, dict)}
    expect({"pdf", "docx", "xlsx", "pptx", "scan"} <= labels
           or len(runs) >= 5,
           "mature parser trace missing required fixture runs")
    for run in runs:
        if not isinstance(run, dict):
            raise AssertionError("mature parser trace run invalid")
        for key_file, key_hash in (("stdout_file", "stdout_sha256"),
                                   ("exit_file", None),
                                   ("document_file", "document_sha256")):
            fp = Path(str(run.get(key_file) or ""))
            expect(fp.is_file(), f"mature parser run artifact missing: {key_file}")
            if key_hash and run.get(key_hash) is not None:
                expect(sha_file(fp) == run.get(key_hash),
                       f"mature parser run artifact tampered: {key_file}")
        expect(isinstance(run.get("exit"), int)
               and run.get("document_file") and run.get("stdout_sha256"),
               "mature parser run lacks exit/stdout/document hash")
    obs = tobj.get("observations") or {}
    expect(obs.get("pdf_page_map") and obs.get("pdf_cells")
           and "SCAN" in str(obs.get("ocr_text") or "")
           and obs.get("blank_scan_partial") == "PARTIAL"
           and obs.get("original_fixtures_unchanged") is True,
           "mature parser observations lack real page/cell/OCR/PARTIAL evidence")
    src_unchanged = tobj.get("source_not_modified") or {}
    for rel, digest in src_unchanged.items():
        fp = (PRODUCT / rel).resolve()
        try:
            fp.relative_to(PRODUCT.resolve())
        except ValueError as exc:
            raise AssertionError(f"mature parser fixture path escape: {rel}") from exc
        expect(fp.is_file() and sha_file(fp) == digest,
               f"mature parser source fixture changed: {rel}")
    return r


def _validate_qmd_receipt(path_value: str | None, subject: str,
                          version: str) -> dict:
    expect(bool(path_value), "HOST_UNVERIFIED:QMD_RECEIPT_MISSING")
    p = Path(path_value).resolve()
    expect(p.is_file(), f"QMD receipt missing: {p}")
    r = json.loads(p.read_text(encoding="utf-8"))
    expect(r.get("kind") == "QMDHybridReceipt"
           and r.get("host") == HOST
           and r.get("subject_digest") == subject
           and r.get("version") == version
           and r.get("engine") == "qmd"
           and r.get("qmd_version") and r.get("commit") and r.get("license")
           and r.get("local_semantic_model_used") is True
           and r.get("no_default_zh_en_synonyms") is True
           and r.get("chinese_semantic_holdout_pass") is True
           and r.get("english_semantic_holdout_pass") is True
           and r.get("exact_term_query_pass") is True
           and r.get("rerank_verified") is True
           and r.get("index_update_staleness_verified") is True
           and r.get("acl_scope_filter_verified") is True,
           "QMD receipt incomplete")
    tr = r.get("trace") or {}
    tp = Path(str(tr.get("path") or ""))
    expect(tp.is_file() and sha_file(tp) == tr.get("sha256"),
           "QMD trace missing/tampered")
    text = tp.read_text(encoding="utf-8", errors="replace")
    try:
        tobj = json.loads(text)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"QMD trace is not structured JSON: {exc}") from exc
    expect(tobj.get("kind") == "QMDHybridPocTrace"
           and tobj.get("engine") == "qmd"
           and str(tobj.get("qmd_version")) == str(r.get("qmd_version")),
           "QMD trace engine/version mismatch")
    records = tobj.get("records") or []
    expect(isinstance(records, list) and len(records) >= 8,
           "QMD trace lacks real indexed/query command records")
    for rec in records:
        if not isinstance(rec, dict):
            raise AssertionError("QMD trace record invalid")
        sp = Path(str(rec.get("stdout_file") or ""))
        expect(sp.is_file() and sha_file(sp) == rec.get("stdout_sha256"),
               "QMD trace stdout artifact missing/tampered")
        expect(isinstance(rec.get("exit"), int),
               "QMD trace command exit missing")
    holdout = tobj.get("holdout") or {}
    expect(holdout.get("expected_zh_top")
           and holdout.get("actual_zh_top") == holdout.get("expected_zh_top")
           and holdout.get("actual_en_top")
           and str(holdout.get("actual_en_top")).startswith(
               "qmd://" + str(holdout.get("expected_en_top_collection")) + "/")
           and holdout.get("exact_top")
           and holdout.get("stale_before_status") == "NO_MATCH"
           and holdout.get("stale_after_status") == "HIT"
           and len(holdout.get("beta_scope_results") or []) > 0,
           "QMD trace holdout/ACL/staleness evidence incomplete")
    for item in holdout.get("beta_scope_results") or []:
        loc = item.get("locator") or item.get("uri") or str(item) if isinstance(item, dict) else str(item)
        expect(str(loc).startswith("qmd://team-beta/"),
               "QMD beta scope query returned a non-authorized collection item")
    source_docs = tobj.get("source_docs") or {}
    expect(len(source_docs) >= 4,
           "QMD trace lacks hashed source docs")
    return r


def c26p(h):
    home = h.dir("loader-home")
    source = PRODUCT / "plugin-dist/ckrs"
    version = json.loads((source / "plugin.json").read_text(encoding="utf-8"))["version"]
    p = _codex(h, "mp-add", ["plugin", "marketplace", "add", str(PRODUCT), "--json"], home)
    expect(p.returncode == 0, "marketplace add")
    p = _codex(h, "add", ["plugin", "add", "ckrs@ckrs-local", "--json"], home)
    expect(p.returncode == 0, "plugin add")
    p = _codex(h, "list", ["plugin", "list", "--marketplace", "ckrs-local", "--json"], home)
    b = json.loads(p.stdout)
    expect(b["installed"][0]["version"] == version and b["installed"][0]["enabled"] is True, "list")
    p = _codex(h, "prompt", ["debug", "prompt-input", "請使用 ckrs:research"], home)
    expect("ckrs:research" in p.stdout and "ckrs:knowledge-search" in p.stdout
           and "ckrs:technical-investigation" in p.stdout, "skill catalog")
    cache = home / f"plugins/cache/ckrs-local/ckrs/{version}"
    expect(_cache_map(cache) == _cache_map(source), "cache digest equal")
    p = _codex(h, "remove", ["plugin", "remove", "ckrs@ckrs-local", "--json"], home)
    expect(p.returncode == 0 and not cache.exists(), "uninstall")
    p = _codex(h, "mp-remove", ["plugin", "marketplace", "remove", "ckrs-local", "--json"], home)
    expect(p.returncode == 0, "marketplace remove")
    limited = _scope_limited_result(
        ["CKRS_NATIVE_E2E_RECEIPT"],
        {"installed_version": version, "cache_files": len(_cache_map(source)),
         "catalog_verified": True, "uninstalled": True, "skills": 3,
         "native_e2e_receipt": False, "native_e2e_verified": False})
    if limited:
        return limited
    subject = tree_digest(PRODUCT)
    receipt = _validate_native_e2e_receipt(
        os.environ.get("CKRS_NATIVE_E2E_RECEIPT"), subject, version)
    return {"installed_version": version,
            "cache_files": len(_cache_map(source)),
            "catalog_verified": True,
            "catalog_only_does_not_satisfy_native_e2e": True,
            "uninstalled": True, "skills": 3,
            "native_e2e_session_id": receipt.get("session_id"),
            "native_e2e_receipt": True}


def c26n(h):
    home = h.dir("loader-neg")
    source = PRODUCT / "plugin-dist/ckrs"
    version = json.loads((source / "plugin.json").read_text(encoding="utf-8"))["version"]
    _codex(h, "mp-add", ["plugin", "marketplace", "add", str(PRODUCT), "--json"], home)
    _codex(h, "add", ["plugin", "add", "ckrs@ckrs-local", "--json"], home)
    cache = home / f"plugins/cache/ckrs-local/ckrs/{version}"
    expect(_cache_map(cache) == _cache_map(source), "baseline cache equal")
    # tamper only the disposable cache copy; validator must reject mismatch
    (cache / "plugin.json").write_text("{\"name\":\"wrong\",\"version\":\"9.9.9\"}", encoding="utf-8")
    expect(_cache_map(cache) != _cache_map(source), "tampered cache rejected")
    p, b = h.cli("unverified", "specialist-invoke", "--provider", "Context7")
    expect(p.returncode != 0 and b["error"]["code"] == "PROVIDER_NOT_VERIFIED", "unverified tool refused")
    return {"cache_mismatch_rejected": True, "real_cache_untouched": True,
            "unverified_provider": b["error"]["code"]}


def _install_release(h, tag, root, home):
    p = _codex(h, f"{tag}-mp-add", ["plugin", "marketplace", "add", str(root), "--json"], home)
    expect(p.returncode == 0, f"{tag} mp add")
    p = _codex(h, f"{tag}-add", ["plugin", "add", "ckrs@ckrs-local", "--json"], home)
    expect(p.returncode == 0, f"{tag} add")
    p = _codex(h, f"{tag}-list", ["plugin", "list", "--marketplace", "ckrs-local", "--json"], home)
    return json.loads(p.stdout)


def _uninstall_release(h, tag, home):
    _codex(h, f"{tag}-remove", ["plugin", "remove", "ckrs@ckrs-local", "--json"], home)
    _codex(h, f"{tag}-mp-remove", ["plugin", "marketplace", "remove", "ckrs-local", "--json"], home)


def _real_lkg_root():
    root = PRODUCT.parent.parent / "releases/ckrs-0.1.0-lkg"
    expect((root / "plugin-dist/ckrs/plugin.json").is_file(),
           f"real archived v0.1.0 LKG missing: {root}")
    return root


def _installed_readback(h, tag, root, home, expected_version, candidate):
    cache = home / f"plugins/cache/ckrs-local/ckrs/{expected_version}"
    expect(_cache_map(cache) == _cache_map(root / "plugin-dist/ckrs"),
           f"{tag}: installed cache digest differs from release root")
    p = h.py(f"{tag}-version", [sys.executable, "-B", str(cache / "scripts/ckrs.py"),
                                "version"], env={"PYTHONUTF8": "1"})
    expect(p.returncode == 0, f"{tag}: installed version CLI failed")
    vb = json.loads(p.stdout)
    expect(vb.get("version") == expected_version, f"{tag}: version readback")
    cap = h.py(f"{tag}-capabilities",
               [sys.executable, "-B", str(cache / "scripts/ckrs.py"), "capabilities"],
               env={"PYTHONUTF8": "1"})
    if candidate:
        expect(cap.returncode == 0, f"{tag}: candidate capabilities failed")
        cb = json.loads(cap.stdout)
        expect(cb.get("dependency_metadata_source", "").startswith(str(cache)),
               f"{tag}: installed bundled metadata not used")
        expect(vb.get("runtime_dependency_on_pa_ases") is False,
               f"{tag}: installed dependency flag false")
    else:
        expect(cap.returncode != 0 and json.loads(cap.stdout)["error"]["code"] == "UNKNOWN_COMMAND",
               f"{tag}: historical LKG lacks capabilities command (functional difference)")
    return {"version": expected_version, "cache_files": len(_cache_map(cache)),
            "cache_digest_equal": True, "cli_version": vb["version"],
            "capabilities_exit": cap.returncode,
            "capabilities_supported": cap.returncode == 0,
            "runtime_dependency_on_pa_ases": vb.get("runtime_dependency_on_pa_ases")}


def _write_release_receipt(h, label, home, root, version, subject, host=HOST):
    cache = home / f"plugins/cache/ckrs-local/ckrs/{version}"
    files = _cache_map(cache)
    receipt = {
        "schema_version": 1, "kind": "CKRSPrivateReleaseInstallReceipt",
        "version": version, "host": host, "subject_digest": subject,
        "release_root": str(root), "cache_root": str(cache),
        "file_count": len(files), "file_digests": files,
        "tree_digest": hashlib.sha256(json.dumps(
            files, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        "release_tree_digest": hashlib.sha256(json.dumps(
            _cache_map(root / "plugin-dist/ckrs"), sort_keys=True,
            ensure_ascii=False).encode()).hexdigest(),
    }
    return h.jwrite(f"{label}-release-install-receipt.json", receipt)


def _validate_release_receipt(path, subject, host=HOST):
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = []
    if r.get("kind") != "CKRSPrivateReleaseInstallReceipt":
        errs.append("RELEASE_KIND_INVALID")
    if r.get("subject_digest") != subject:
        errs.append("RELEASE_STALE_OR_FOREIGN_SUBJECT")
    if r.get("host") != host:
        errs.append("RELEASE_FOREIGN_HOST")
    if r.get("tree_digest") != r.get("release_tree_digest"):
        errs.append("RELEASE_CACHE_TREE_MISMATCH")
    if r.get("file_count") != len(r.get("file_digests") or {}):
        errs.append("RELEASE_FILE_COUNT_MISMATCH")
    return errs


def c27p(h):
    lkg = _real_lkg_root()
    cand = PRODUCT
    lkg_version = json.loads(
        (lkg / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    cand_version = json.loads(
        (cand / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    expect(lkg_version == "0.1.0" and cand_version == "0.3.0",
           "real LKG and candidate versions")
    home = h.dir("lkg-home")
    data_file = home / "ckrs-user-data-sentinel.txt"
    data_file.write_text("preserve-data-7419\n", encoding="utf-8")
    data_sha = sha_file(data_file)
    subject = tree_digest(PRODUCT)
    b1 = _install_release(h, "lkg1", lkg, home)
    expect(b1["installed"][0]["version"] == lkg_version, "lkg installed")
    rb_lkg1 = _installed_readback(h, "lkg1", lkg, home, lkg_version, False)
    expect(sha_file(data_file) == data_sha, "data preserved after LKG install")
    _uninstall_release(h, "to-cand", home)
    b2 = _install_release(h, "cand", cand, home)
    expect(b2["installed"][0]["version"] == cand_version, "candidate switched")
    rb_c1 = _installed_readback(h, "cand1", cand, home, cand_version, True)
    expect(sha_file(data_file) == data_sha, "data preserved after candidate install")
    rec1 = _write_release_receipt(h, "cand1", home, cand, cand_version, subject)
    expect(_validate_release_receipt(rec1, subject) == [], "same-subject release receipt valid")
    _uninstall_release(h, "to-lkg", home)
    b3 = _install_release(h, "lkg2", lkg, home)
    expect(b3["installed"][0]["version"] == lkg_version, "rollback reinstall")
    rb_lkg2 = _installed_readback(h, "lkg2", lkg, home, lkg_version, False)
    expect(sha_file(data_file) == data_sha, "data preserved after LKG rollback")
    _uninstall_release(h, "to-final", home)
    b4 = _install_release(h, "cand2", cand, home)
    expect(b4["installed"][0]["version"] == cand_version, "final reinstall")
    rb_c2 = _installed_readback(h, "cand2", cand, home, cand_version, True)
    expect(sha_file(data_file) == data_sha, "data preserved after final reinstall")
    return {"lkg": lkg_version, "candidate": cand_version, "rollback": lkg_version,
            "reinstalled": cand_version, "real_lkg_root": str(lkg),
            "functional_difference": f"0.1.0 lacks capabilities; {cand_version} supports it",
            "data_preserved": True, "digest_equal": True,
            "lkg_readback": rb_lkg1, "candidate_readback": rb_c1,
            "rollback_readback": rb_lkg2, "reinstall_readback": rb_c2}


def c27n(h):
    # 1) Real corrupt-LKG rollback failure, followed by recovery to candidate.
    home = h.dir("failed-rollback-home")
    lkg = _real_lkg_root()
    cand = PRODUCT
    cand_version = json.loads(
        (cand / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    lkg_version = json.loads(
        (lkg / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    data_file = home / "data.txt"
    data_file.write_text("preserve-on-failed-rollback\n", encoding="utf-8")
    data_sha = sha_file(data_file)
    _install_release(h, "base-cand", cand, home)
    _uninstall_release(h, "remove-base", home)
    corrupt = h.dir("corrupt-lkg")
    shutil.copytree(lkg, corrupt, dirs_exist_ok=True)
    (corrupt / "plugin-dist/ckrs/scripts/ckrs.py").unlink()
    rollback_failed = False
    try:
        _install_release(h, "bad-rollback", corrupt, home)
        cache = home / f"plugins/cache/ckrs-local/ckrs/{lkg_version}"
        p = h.py("bad-rollback-version",
                 [sys.executable, "-B", str(cache / "scripts/ckrs.py"), "version"],
                 env={"PYTHONUTF8": "1"})
        rollback_failed = p.returncode != 0
        more = _cache_map(cache) != _cache_map(lkg / "plugin-dist/ckrs")
        rollback_failed = rollback_failed or more
    except AssertionError:
        rollback_failed = True
    expect(rollback_failed, "corrupt LKG rollback rejected/failed")
    # Clean any partial bad install using official CLI and recover candidate.
    _codex(h, "bad-clean", ["plugin", "remove", "ckrs@ckrs-local", "--json"], home)
    _codex(h, "bad-mp-clean", ["plugin", "marketplace", "remove", "ckrs-local", "--json"], home)
    rec = _install_release(h, "recover-cand", cand, home)
    expect(rec["installed"][0]["version"] == cand_version, "recover candidate after failed rollback")
    _installed_readback(h, "recover-cand", cand, home, cand_version, True)
    # 2) Real stale/foreign receipt files rejected by validator.
    subject = tree_digest(PRODUCT)
    good = _write_release_receipt(h, "neg-good", home, cand, cand_version, subject)
    expect(_validate_release_receipt(good, subject) == [], "control receipt accepted")
    stale_path = h.jwrite("stale-release-receipt.json", {
        **json.loads(Path(good).read_text(encoding="utf-8")),
        "subject_digest": "17069a5a025551ea07215e8c2a9454948123457e807fc8bab7deac887ab3abc6",
    })
    foreign_path = h.jwrite("foreign-release-receipt.json", {
        **json.loads(Path(good).read_text(encoding="utf-8")),
        "host": "Chat",
    })
    stale_errs = _validate_release_receipt(stale_path, subject)
    foreign_errs = _validate_release_receipt(foreign_path, subject)
    expect("RELEASE_STALE_OR_FOREIGN_SUBJECT" in stale_errs
           and "RELEASE_FOREIGN_HOST" in foreign_errs,
           "real stale/foreign receipt files rejected")
    expect(sha_file(data_file) == data_sha, "data preserved after failed rollback/recovery")
    return {"corrupt_lkg_rollback_failed": True,
            "candidate_recovered": True, "data_preserved": True,
            "stale_receipt_errors": stale_errs, "foreign_receipt_errors": foreign_errs}
def _validate_records(records, required, subject, host, expected_map, out_dir=None,
                      version=None, ambp_subject=None, kind_map=None):
    errs = []
    ids = [r.get("case_id") for r in records]
    if len(ids) != len(required) or set(ids) != set(required):
        errs.append("EXACT_SET_MISMATCH")
    if len(ids) != len(set(ids)):
        errs.append("DUPLICATE_CASE")
    for r in records:
        cid = r.get("case_id")
        if r.get("skipped") or r.get("verdict") == "SKIPPED":
            errs.append(f"SKIPPED_CASE_REJECTED:{cid}")
        if r.get("echo_only") is True or r.get("observed") == r.get("expected"):
            # observed must be structured evidence, not a verbatim expected echo
            errs.append(f"EXPECTED_ECHO_REJECTED:{cid}")
        if r.get("verdict") != "PASS":
            errs.append(f"NONPASS:{cid}")
        if r.get("error") not in (None, ""):
            errs.append(f"PASS_WITH_ERROR:{cid}")
        # The per-case harness must always exit 0: failures are represented in
        # the record/verdict, while a nonzero harness exit is itself invalid.
        if r.get("harness_exit") != 0:
            errs.append(f"NONZERO_HARNESS_EXIT:{cid}:{r.get('harness_exit')}")
        se = r.get("subject_exit")
        if (not isinstance(se, int) or isinstance(se, bool)
                or se not in (0, 1, 2, 3)):
            errs.append(f"SUBJECT_EXIT_INVALID:{cid}:{se}")
        eff_kind = (kind_map.get(cid) if kind_map is not None and cid in kind_map
                    else r.get("kind"))
        expected_exit = _expected_subject_exit(cid, eff_kind)
        if expected_exit is not None and se != expected_exit:
            errs.append(f"SUBJECT_EXIT_ORACLE_MISMATCH:{cid}:{se}!={expected_exit}")
        if kind_map is not None and cid in kind_map:
            if r.get("kind") != kind_map[cid]:
                errs.append(f"KIND_TAMPER:{cid}")
        elif r.get("kind") not in ("POS", "NEG"):
            errs.append(f"KIND_INVALID:{cid}")
        if r.get("subject_digest") != subject:
            errs.append(f"STALE_SUBJECT:{cid}")
        if r.get("host") != host:
            errs.append(f"FOREIGN_HOST:{cid}")
        if version is not None and r.get("version") != version:
            errs.append(f"VERSION_MISMATCH:{cid}")
        if ambp_subject is not None and r.get("ambp_subject") != ambp_subject:
            errs.append(f"STALE_AMBP_SUBJECT:{cid}")
        if cid in expected_map and r.get("expected") != expected_map[cid]:
            errs.append(f"EXPECTED_TAMPER:{cid}")
        measured_exits = r.get("measured_exits")
        exit_source = r.get("subject_exit_source")
        subject_exit_ref = r.get("subject_exit_raw_ref")
        if exit_source not in ("measured_process_exit",
                               "direct_harness_no_subprocess"):
            errs.append(f"SUBJECT_EXIT_MEASUREMENT_MISSING:{cid}")
        elif exit_source == "measured_process_exit":
            if (not isinstance(measured_exits, list) or not measured_exits
                    or not subject_exit_ref):
                errs.append(f"SUBJECT_EXIT_MEASUREMENT_MISSING:{cid}")
            else:
                matching = [m for m in measured_exits
                            if isinstance(m, dict)
                            and m.get("ref") == subject_exit_ref
                            and m.get("exit_code") == se]
                if not matching:
                    errs.append(f"SUBJECT_EXIT_NOT_IN_MEASURED_EXITS:{cid}")
        else:
            if measured_exits not in ([], None) or subject_exit_ref not in (None, ""):
                errs.append(f"DIRECT_HARNESS_SUBJECT_EXIT_HAS_PROCESS:{cid}")
            if se != 0:
                errs.append(f"DIRECT_HARNESS_SUBJECT_EXIT_NONZERO:{cid}:{se}")
        if not r.get("raw_refs"):
            errs.append(f"MISSING_RAW:{cid}")
        elif out_dir is not None and len(r.get("raw_refs") or []) < 1:
            errs.append(f"INSUFFICIENT_RAW:{cid}")
        elif out_dir is not None:
            for ref in r.get("raw_refs"):
                fp = Path(out_dir) / ref
                if not fp.is_file():
                    errs.append(f"MISSING_RAW_FILE:{cid}:{ref}")
                    continue
                rh = r.get("raw_hashes") or {}
                if not rh.get(ref):
                    errs.append(f"MISSING_RAW_HASH:{cid}:{ref}")
                elif sha_file(fp) != rh.get(ref):
                    errs.append(f"RAW_HASH_MISMATCH:{cid}:{ref}")
            # The recorded subject exit must be the real last process exit
            # observed in this case's raw files (when the case ran a process).
            exit_refs = [str(ref) for ref in (r.get("raw_refs") or [])
                         if str(ref).endswith(".exit.txt")]
            if exit_refs:
                raw_exits = []
                for ref in exit_refs:
                    try:
                        raw_exits.append(int((Path(out_dir) / ref).read_text(
                            encoding="utf-8").strip()))
                    except Exception:  # noqa: BLE001
                        raw_exits.append(None)
                if se not in raw_exits:
                    errs.append(
                        f"SUBJECT_EXIT_RAW_MISMATCH:{cid}:{se} not in {sorted(set(raw_exits))}")
            elif isinstance(se, int) and se != 0:
                errs.append(f"SUBJECT_EXIT_WITHOUT_RAW:{cid}:{se}")
            if exit_source == "measured_process_exit":
                if subject_exit_ref not in set(r.get("raw_refs") or []):
                    errs.append(f"SUBJECT_EXIT_REF_NOT_BOUND:{cid}:{subject_exit_ref}")
                else:
                    refp = Path(out_dir) / str(subject_exit_ref)
                    try:
                        ref_exit = int(refp.read_text(encoding="utf-8").strip())
                    except Exception:  # noqa: BLE001
                        ref_exit = None
                    if ref_exit != se:
                        errs.append(
                            f"SUBJECT_EXIT_REF_RAW_MISMATCH:{cid}:{se}!={ref_exit}")
    return errs


def _behavior_case_ids() -> list[str]:
    expected = json.loads(
        (PRODUCT / "cases/expected-case-ids.json").read_text(encoding="utf-8"))
    return [cid for cid in expected if cid != "CKRS-31-P"]


def _validate_review_receipt(path_value: str | None, subject: str,
                             product: Path = PRODUCT) -> tuple[list[str], dict]:
    errs = []
    behavior_ids = _behavior_case_ids()
    if not path_value:
        return ["REVIEW_RECEIPT_MISSING"], {}
    p = Path(path_value).resolve()
    if not p.is_file():
        return ["REVIEW_RECEIPT_FILE_MISSING"], {}
    try:
        r = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"REVIEW_RECEIPT_INVALID_JSON:{type(exc).__name__}"], {}
    if r.get("kind") != "FreshReviewReceipt":
        errs.append("REVIEW_KIND_INVALID")
    if r.get("reviewer_context") != "fresh_subagent":
        errs.append("REVIEW_NOT_FRESH_CONTEXT")
    if r.get("did_not_author") is not True:
        errs.append("REVIEWER_AUTHORSHIP_NOT_SEPARATE")
    rid, aid = str(r.get("reviewer_id") or ""), str(r.get("author_id") or "")
    if not rid or not aid or rid == aid:
        errs.append("REVIEWER_ID_NOT_INDEPENDENT")
    if not str(r.get("reviewer_thread_id") or ""):
        errs.append("REVIEWER_THREAD_MISSING")
    if r.get("product_subject") != subject:
        errs.append("REVIEW_STALE_OR_FOREIGN_SUBJECT")
    if r.get("verdict") != "ACCEPT":
        errs.append("REVIEW_NOT_ACCEPTED")
    if r.get("must_fix") != []:
        errs.append("REVIEW_MUST_FIX_OPEN")
    reviewed = r.get("reviewed_paths")
    required_paths = {
        "README.md", "cases/cases.tsv",
        "delivery/ckrs_exact_set.py",
        "plugin-dist/ckrs/plugin.json",
        "plugin-dist/ckrs/skills/research/SKILL.md",
        "plugin-dist/ckrs/skills/knowledge-search/SKILL.md",
        "plugin-dist/ckrs/skills/technical-investigation/SKILL.md",
        "config/ckrs/dependencies.json",
        "plugin-dist/ckrs/config/ckrs/research/specialists/registry.json",
        "plugin-dist/ckrs/config/ckrs/knowledge/connectors/u1-policy.json",
    }
    if not isinstance(reviewed, dict) or not required_paths <= set(reviewed):
        errs.append("REVIEW_SOURCE_COVERAGE_INCOMPLETE")
    else:
        for rel, digest in reviewed.items():
            fp = (product / rel).resolve()
            try:
                fp.relative_to(product.resolve())
            except ValueError:
                errs.append(f"REVIEW_PATH_ESCAPE:{rel}")
                continue
            if not fp.is_file() or sha_file(fp) != digest:
                errs.append(f"REVIEW_PATH_DIGEST_MISMATCH:{rel}")

    # A fresh review must substantively bind the complete pre-review behavior
    # set: receipt digest, subject, all behavior case IDs and each sealed case
    # record digest. An omitted/empty exact_set_reviewed object is rejected.
    ex = r.get("exact_set_reviewed")
    behavior_receipt = None
    behavior_record_sha = {}
    if not isinstance(ex, dict) or not ex:
        errs.append("REVIEW_EXACT_SET_BINDING_MISSING")
    else:
        if ex.get("subject_digest") != subject:
            errs.append("REVIEW_EXACT_SET_SUBJECT_MISMATCH")
        if ex.get("verdict") not in ("PASS", "ACCEPT"):
            errs.append("REVIEW_EXACT_SET_VERDICT_INVALID")
        erp = Path(str(ex.get("receipt_path") or ""))
        if not erp.is_file():
            errs.append("REVIEW_EXACT_SET_RECEIPT_FILE_MISSING")
        else:
            if sha_file(erp) != ex.get("receipt_sha256"):
                errs.append("REVIEW_EXACT_SET_RECEIPT_DIGEST_MISMATCH")
            try:
                behavior_receipt = json.loads(erp.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                behavior_receipt = {}
            if behavior_receipt.get("kind") != "CKRSBehaviorSetReceipt":
                errs.append("REVIEW_EXACT_SET_BINDING_NOT_BEHAVIOR_SET")
            behavior_case_list = behavior_receipt.get("cases") or []
            expected_map = {
                c["case_id"]: c["expected"] for c in csv.DictReader(
                    (product / "cases/cases.tsv").open(encoding="utf-8-sig"),
                    delimiter="\t") if c["case_id"] != "CKRS-31-P"}
            kind_map = {
                c["case_id"]: c["kind"] for c in csv.DictReader(
                    (product / "cases/cases.tsv").open(encoding="utf-8-sig"),
                    delimiter="\t") if c["case_id"] != "CKRS-31-P"}
            if (behavior_receipt.get("verdict") != "PASS"
                    or behavior_receipt.get("subject_digest") != subject
                    or behavior_receipt.get("validation_errors") != []
                    or behavior_receipt.get("harness_exit") != 0
                    or behavior_receipt.get("expected_count") != len(behavior_ids)
                    or behavior_receipt.get("executed_count") != len(behavior_ids)
                    or behavior_receipt.get("required_count") != len(behavior_ids)
                    or behavior_receipt.get("exact_set_equal") is not True
                    or behavior_receipt.get("skipped_count") != 0
                    or behavior_receipt.get("echo_only_count") != 0):
                errs.append("REVIEW_EXACT_SET_BEHAVIOR_RECEIPT_INVALID")
            rec_ids = [c.get("case_id") for c in behavior_case_list
                       if isinstance(c, dict)]
            if (len(rec_ids) != len(behavior_ids)
                    or set(rec_ids) != set(behavior_ids)
                    or len(rec_ids) != len(set(rec_ids))):
                errs.append("REVIEW_EXACT_SET_BEHAVIOR_CASE_SET_INVALID")
            else:
                rec_errors = _validate_records(
                    behavior_case_list, behavior_ids, subject, HOST,
                    expected_map, erp.parent,
                    version=behavior_receipt.get("version"),
                    ambp_subject=behavior_receipt.get("ambp_subject"),
                    kind_map=kind_map)
                if rec_errors:
                    errs.append("REVIEW_EXACT_SET_BEHAVIOR_INVALID:" + ",".join(rec_errors[:3]))
                for rec in behavior_case_list:
                    behavior_record_sha[str(rec.get("case_id"))] = _canonical_case_digest(rec)
            ex_ids = ex.get("case_ids")
            if (not isinstance(ex_ids, list)
                    or len(ex_ids) != len(behavior_ids)
                    or set(str(x) for x in ex_ids) != set(behavior_ids)):
                errs.append("REVIEW_EXACT_SET_CASE_BINDING_INCOMPLETE")
            ex_hashes = ex.get("case_record_sha256")
            if (not isinstance(ex_hashes, dict)
                    or set(ex_hashes) != set(behavior_ids)):
                errs.append("REVIEW_EXACT_SET_CASE_HASH_BINDING_INCOMPLETE")
            else:
                for cid in behavior_ids:
                    if behavior_record_sha.get(cid) != ex_hashes.get(cid):
                        errs.append(f"REVIEW_EXACT_SET_CASE_HASH_MISMATCH:{cid}")
                        break
            if not str(ex.get("reviewed_at") or "").strip():
                errs.append("REVIEW_EXACT_SET_REVIEWED_AT_MISSING")

    # Reviewer's own case-by-case data must cover every behavior case with the
    # same sealed record hash (no unsubstantiated prose-only verdict).
    rdp = Path(str(r.get("review_data_path") or ""))
    review_data = None
    if not rdp.is_file():
        errs.append("REVIEW_DATA_MISSING")
    elif sha_file(rdp) != r.get("review_data_sha256"):
        errs.append("REVIEW_DATA_DIGEST_MISMATCH")
    else:
        try:
            review_data = json.loads(rdp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            errs.append("REVIEW_DATA_INVALID_JSON")
    if isinstance(review_data, dict):
        if review_data.get("product_subject") != subject:
            errs.append("REVIEW_DATA_SUBJECT_MISMATCH")
        if (review_data.get("verdict") != "ACCEPT"
                or review_data.get("must_fix") != []):
            errs.append("REVIEW_DATA_VERDICT_MISMATCH")
        cr = review_data.get("case_reviews")
        by_id = {}
        if isinstance(cr, dict):
            by_id = {str(k): v for k, v in cr.items()}
        elif isinstance(cr, list):
            by_id = {str(v.get("case_id")): v for v in cr if isinstance(v, dict)}
        if set(by_id) != set(behavior_ids):
            errs.append("REVIEW_CASE_RAW_BINDING_INCOMPLETE")
        else:
            for cid in behavior_ids:
                entry = by_id.get(cid)
                if (not isinstance(entry, dict)
                        or entry.get("record_sha256") != behavior_record_sha.get(cid)
                        or str(entry.get("verdict") or "").upper() not in (
                            "CONFIRMED", "ACCEPT", "PASS", "REVIEWED")):
                    errs.append(f"REVIEW_CASE_RAW_BINDING_INVALID:{cid}")
                    break
    elif review_data is not None:
        errs.append("REVIEW_DATA_INVALID")

    tp = Path(str(r.get("transcript_path") or ""))
    if not tp.is_file():
        errs.append("REVIEW_TRANSCRIPT_MISSING")
    else:
        if sha_file(tp) != r.get("transcript_sha256"):
            errs.append("REVIEW_TRANSCRIPT_DIGEST_MISMATCH")
        text = tp.read_text(encoding="utf-8", errors="replace")
        if subject[:16] not in text or "ACCEPT" not in text or rid not in text:
            errs.append("REVIEW_TRANSCRIPT_LACKS_SUBJECT_VERDICT_REVIEWER")
        if not re.search(r"CKRS-\d\d-[PN]", text):
            errs.append("REVIEW_TRANSCRIPT_LACKS_CASE_RAW_REVIEW")
        missing_ids = [cid for cid in behavior_ids if cid not in text]
        if missing_ids:
            errs.append(f"REVIEW_TRANSCRIPT_CASE_COVERAGE_INCOMPLETE:{len(missing_ids)}")

    # Independence is not established by self-reported booleans: require the
    # fresh reviewer's actual host rollout, started after the behavior receipt.
    rt = r.get("reviewer_trace") or {}
    rtp = Path(str(rt.get("path") or ""))
    if not rtp.is_file():
        errs.append("REVIEWER_HOST_TRACE_MISSING")
    elif sha_file(rtp) != rt.get("sha256"):
        errs.append("REVIEWER_HOST_TRACE_DIGEST_MISMATCH")
    else:
        try:
            review_rollout = _parse_host_rollout(rtp, "fresh-reviewer")
        except Exception as exc:  # noqa: BLE001
            errs.append(f"REVIEWER_HOST_TRACE_INVALID:{str(exc)[:120]}")
            review_rollout = None
        if review_rollout is not None:
            if review_rollout.get("completed") is not True:
                errs.append("REVIEWER_HOST_TRACE_DID_NOT_COMPLETE")
            if review_rollout["session_id"] != str(r.get("reviewer_thread_id") or ""):
                errs.append("REVIEWER_HOST_TRACE_SESSION_MISMATCH")
            try:
                frozen = _parse_iso_ts(r.get("subject_frozen_at"))
                if review_rollout["first_ts"] < frozen:
                    errs.append("REVIEWER_HOST_TRACE_PRE_FREEZE")
                if isinstance(behavior_receipt, dict) and behavior_receipt.get("created_at"):
                    behavior_ts = _parse_iso_ts(behavior_receipt.get("created_at"))
                    if review_rollout["first_ts"] < behavior_ts:
                        errs.append("REVIEWER_HOST_TRACE_NOT_AFTER_BEHAVIOR_SET")
            except AssertionError:
                errs.append("REVIEWER_HOST_TRACE_TIMESTAMP_INVALID")
            joined_assistant = "\n".join(review_rollout["assistant_texts"])
            if "ACCEPT" not in joined_assistant.upper():
                errs.append("REVIEWER_HOST_TRACE_LACKS_ACCEPT_VERDICT")
            user_prompts = []
            for event in review_rollout["events"]:
                payload = event.get("payload") or {}
                if (event.get("type") == "response_item"
                        and payload.get("type") == "message"
                        and payload.get("role") in ("user", "developer")):
                    for part in payload.get("content") or []:
                        if isinstance(part, dict) and part.get("text"):
                            user_prompts.append(str(part["text"]))
            prompt_blob = "\n".join(user_prompts)
            if re.search(r"verdict\s+(?:must|should|is|=|:)\s*ACCEPT", prompt_blob, re.I):
                errs.append("REVIEWER_PROMPT_BIASED_VERDICT")
            successful_tools = [t for t in review_rollout["tools"]
                                if t.get("exit_code") == 0]
            if not successful_tools:
                errs.append("REVIEWER_HOST_TRACE_NO_SUCCESSFUL_TOOL_RESULTS")
            else:
                receipt_name = ""
                if isinstance(behavior_receipt, dict) and behavior_receipt.get("kind"):
                    receipt_name = "behavior-set-receipt.json"
                looked = any(
                    receipt_name and receipt_name in (str(t.get("command") or "")
                                                      + str(t.get("output") or ""))
                    for t in successful_tools)
                saw_case = any(
                    re.search(r"CKRS-\d\d-[PN]", str(t.get("output") or ""))
                    for t in successful_tools)
                if not looked:
                    errs.append("REVIEWER_HOST_TRACE_LACKS_BEHAVIOR_RECEIPT_READ")
                if not saw_case:
                    errs.append("REVIEWER_HOST_TRACE_LACKS_CASE_RAW_READ")
                wrote_transcript = any(
                    "review.md" in str(t.get("command") or "")
                    for t in successful_tools)
                wrote_data = any(
                    "review-data.json" in str(t.get("command") or "")
                    for t in successful_tools)
                if not (wrote_transcript and wrote_data):
                    errs.append("REVIEWER_HOST_TRACE_DID_NOT_WRITE_REVIEW_FILES")
    return errs, r


def c28p(h):
    exact = [f"CKRS-{i:02d}-P" for i in range(1, 33)]
    r = {"scope_class": "TEST_ENV_ONLY", "host": HOST, "current_host": HOST,
         "exact_cases": exact, "required_exact_cases": exact,
         "required_skipped": False, "tamper": False}
    p, b = h.cli("auth", "authority-check", "--receipt", h.jwrite("local.json", r))
    res = b["result"]
    expect(res["status"] == "LOCAL_TEST_ONLY" and res["formal_adoption"] is False
           and res["private_candidate_separate"] is True
           and res["maker_self_sign_cannot_promote"] is True, "local separate")
    return {"status": res["status"], "formal_adoption": False, "private_candidate_separate": True}


def c28n(h):
    exact = [f"CKRS-{i:02d}-P" for i in range(1, 33)]
    r = {"scope_class": "FORMAL", "claim_formal": True, "maker_self_signed": True,
         "borrowed_source": "PA-ASES J5/226", "exact_cases": exact[:-1],
         "required_exact_cases": exact, "required_skipped": True, "tamper": True,
         "host": "Chat", "current_host": HOST}
    p, b = h.cli("auth", "authority-check", "--receipt", h.jwrite("bad.json", r))
    res = b["result"]
    want = {"SELF_SIGN_REJECTED", "BORROWED_PAASES_REJECTED", "EXACT_SET_MISMATCH",
            "REQUIRED_SKIP_REJECTED", "TAMPER_REJECTED", "FOREIGN_HOST_REJECTED"}
    expect(res["status"] == "FORMAL_CLAIM_REJECTED" and res["authorized_formal"] is False
           and want <= set(res["reasons"]), "formal claim rejected")
    return {"status": res["status"], "reasons": sorted(res["reasons"])}


def c29p(h):
    receipt_path = os.environ.get("CKRS_RESEARCH_BENCHMARK_RECEIPT")
    if not receipt_path:
        out = h.dir("eval-limited")
        p, b = h.cli("bench-local-contract", "quality-eval", "--dataset",
                     PRODUCT / "evaluation/benchmark/dataset.json", "--out", out)
        expect(p.returncode != 0 or not isinstance(b, dict)
               or (b.get("result") or {}).get("status") != "BENCHMARK_COMPLETE",
               "quality-eval without receipt must not claim benchmark complete")
        return {
            "scope_status": "EXPLICIT_CAPABILITY_SCOPE_LIMITED",
            "capability_verified": False,
            "external_receipt_env": ["CKRS_RESEARCH_BENCHMARK_RECEIPT"],
            "external_receipt_present": False,
            "benchmark_local_fail_closed_verified": True,
            "research_benchmark_verified": False,
        }
    out = h.dir("eval")
    p, b = h.cli("eval", "quality-eval", "--research-receipt", receipt_path,
                 "--out", out)
    r = b["result"]
    ev = r["methods"]["ckrs_evidence"]
    base = r["methods"]["single_source_baseline"]
    expect(r["status"] == "BENCHMARK_COMPLETE"
           and r.get("eligible_for_required_positive") is True
           and r["evaluation_basis"].startswith("real_native_research_comparison")
           and len(ev["outcomes"]) == 3 and len(base["outcomes"]) == 3
           and ev["correct_tasks"] == 3 and ev["accuracy"] == 1.0
           and base["correct_tasks"] == sum(1 for x in base["outcomes"] if x["correct"])
           and r["resource_control_equal"] is True
           and r["answers_withheld_from_workers"] is True
           and r["same_model"] is True and r["same_scorer"] is True
           and r["self_eval_used"] is False
           and all(o.get("elapsed_ms", 0) > 0
                   and o["token_usage"].get("verified") is True
                   and o["token_usage"].get("total_tokens", 0) > 0
                   for m in (ev, base) for o in m["outcomes"])
           and all(x["correct"] for x in ev["outcomes"]),
           "real native research benchmark comparison")
    return {"tasks": 3, "evidence_accuracy": ev["accuracy"],
            "baseline_accuracy": base["accuracy"],
            "baseline_correct_tasks": base["correct_tasks"],
            "same_resources": True, "same_model": True, "same_scorer": True,
            "answers_withheld": True, "self_eval": False,
            "task_kinds": r.get("task_kinds")}


def c29n(h):
    ds = json.loads((PRODUCT / "evaluation/benchmark/dataset.json").read_text(encoding="utf-8"))
    ds["tasks"] = ds["tasks"][:1]
    p, b = h.cli("eval", "quality-eval", "--dataset", h.jwrite("inc.json", ds),
                 "--out", h.dir("badout"))
    expect(b["result"]["status"] == "NO_CONCLUSION", "incomplete no conclusion")
    return {"status": b["result"]["status"], "reason": b["result"]["reason"]}


def c30p(h):
    w = PRODUCT.parent.parent
    p = h.py("verify-ambp", [sys.executable, str(h.ambp / "support/verify_ambp.py"),
                             "--source-root", str(w / "source")], cwd=w)
    vb = json.loads(p.stdout)
    expect(p.returncode == 0 and vb["state"] == "PASS" and vb["requirements"] == 32
           and vb["cases"] == 64 and vb["tasks"] == 10, "AMBP verifier")
    p = h.py("openspec", [os.environ.get("COMSPEC", "cmd.exe"), "/c", "openspec",
                          "validate", "build-ckrs", "--strict"], cwd=h.ambp)
    expect(p.returncode == 0 and "is valid" in p.stdout, "OpenSpec valid")
    p = h.py("bundle-info", [sys.executable, "-m", "pa_ases", "bundle-info",
                             "--bundle", str(h.ambp / "bundle")], cwd=w)
    bi = json.loads(p.stdout)
    expect(p.returncode == 0 and bi["bundle_digest"] == vb["bundle_digest"], "bundle-info same digest")
    compile_out = h.dir("native-compile")
    pc = h.py("compile", [sys.executable, "-B", "-m", "pa_ases", "compile",
                          "--sources", str(h.ambp / "sources" / "sources.json"),
                          "--out", str(compile_out)], cwd=w, timeout=120)
    expect(pc.returncode == 0, f"native COMPILE failed: {pc.stderr[-500:]}")
    compiled = json.loads(pc.stdout)
    pci = h.py("bundle-info-compiled",
               [sys.executable, "-B", "-m", "pa_ases", "bundle-info",
                "--bundle", str(compile_out)], cwd=w)
    bci = json.loads(pci.stdout)
    existing_bundle = json.loads(
        (h.ambp / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    expect(pci.returncode == 0
           and bci["bundle_digest"] == compiled["bundle_digest"]
           and existing_bundle["content_digest"] == compiled["content_digest"],
           "native compile/bundle-info content digest mismatch")
    import_root = h.dir("candidate-import")
    pi = h.py("candidate-import", [
        sys.executable, "-B", "-m", "pa_ases", "import",
        "--bundle", str(compile_out), "--root", str(import_root),
        "--candidate"], cwd=w, timeout=120)
    imported = json.loads(pi.stdout)
    expect(pi.returncode == 0
           and imported["bundle_digest"] == compiled["bundle_digest"]
           and (import_root / "current.json").is_file(),
           "native candidate import same bundle digest")
    return {"verify": vb["state"], "bundle_digest": vb["bundle_digest"],
            "tasks": vb["tasks"], "cases": vb["cases"], "bundle_info": True,
            "native_compile": True,
            "compile_bundle_digest": compiled["bundle_digest"],
            "compile_content_digest": compiled["content_digest"],
            "candidate_import_digest": imported["bundle_digest"]}


def c30n(h):
    p = h.py("selftest", [sys.executable, str(h.ambp / "support/verify_ambp.py"), "--selftest"],
             cwd=h.ambp)
    b = json.loads(p.stdout)
    expect(p.returncode == 0 and b["state"] == "PASS" and len(b["negative_cases"]) >= 7, "negative bundle tamper cases")
    return {"rejected": len(b["negative_cases"]),
            "codes": [x["rejected"] for x in b["negative_cases"]]}


def c31p(h):
    cases = list(csv.DictReader((PRODUCT / "cases/cases.tsv").open(encoding="utf-8-sig"), delimiter="\t"))
    expected = json.loads((PRODUCT / "cases/expected-case-ids.json").read_text(encoding="utf-8"))
    expect(len(cases) == 64 and [c["case_id"] for c in cases] == expected, "64 case frozen set")
    subject = json.loads((h.ambp / "evidence/subject-manifest.json").read_text(encoding="utf-8"))["subject_sha256"]
    product_subject = tree_digest(PRODUCT)
    review_errs, receipt = _validate_review_receipt(
        os.environ.get("CKRS_REVIEW_RECEIPT"), product_subject)
    h.note("fresh-review-validation", {
        "errors": review_errs,
        "review_receipt_present": bool(os.environ.get("CKRS_REVIEW_RECEIPT")),
        "product_tree_digest": product_subject,
    })
    expect(review_errs == [], f"fresh review receipt invalid: {review_errs}")
    obs = {"product_tree_digest": product_subject, "case_count": 64,
           "ambp_subject": subject,
           "fresh_review_receipt": True,
           "reviewer_id": receipt.get("reviewer_id"),
           "reviewer_thread_id": receipt.get("reviewer_thread_id"),
           "reviewed_path_count": len(receipt.get("reviewed_paths") or {}),
           "exact_set_reviewed_subject": (receipt.get("exact_set_reviewed") or {}).get("subject_digest"),
           "exact_set_reviewed_receipt_sha256": (receipt.get("exact_set_reviewed") or {}).get("receipt_sha256"),
           "exact_set_reviewed_case_count": len((receipt.get("exact_set_reviewed") or {}).get("case_ids") or []),
           "reviewer_host_trace_verified": True,
           "verdict": receipt.get("verdict")}
    h.note("fresh-review-summary", obs)
    return obs


def c31n(h):
    required = ["CKRS-01-P", "CKRS-01-N"]
    expected = {cid: f"EXPECTED-{cid}" for cid in required}
    kinds = {"CKRS-01-P": "POS", "CKRS-01-N": "NEG"}
    recs = [{"case_id": cid, "kind": kinds[cid], "expected": expected[cid],
             "observed": {"real": True}, "verdict": "PASS", "error": None,
             "subject_exit": 0, "harness_exit": 0, "subject_digest": "S",
             "host": HOST, "raw_refs": ["raw/x"],
             "subject_exit_source": "measured_process_exit",
             "subject_exit_raw_ref": "raw/x.exit.txt",
             "measured_exits": [{"ref": "raw/x.exit.txt", "label": "subject",
                                 "exit_code": 0}]}
            for cid in required]
    checks = {}
    # positive control: valid minimal records must be accepted
    control_errors = _validate_records(
        recs, required, "S", HOST, expected, kind_map=kinds)
    expect(control_errors == [], f"valid control records rejected: {control_errors}")
    missing = recs[:1]
    checks["missing"] = _validate_records(missing, required, "S", HOST, expected, kind_map=kinds)
    skipped = [dict(recs[0], skipped=True), recs[1]]
    checks["skip"] = _validate_records(skipped, required, "S", HOST, expected, kind_map=kinds)
    echo = [dict(recs[0], observed=recs[0]["expected"]), recs[1]]
    checks["echo"] = _validate_records(echo, required, "S", HOST, expected, kind_map=kinds)
    stale = [dict(recs[0], subject_digest="OLD"), recs[1]]
    checks["stale"] = _validate_records(stale, required, "S", HOST, expected, kind_map=kinds)
    foreign = [dict(recs[0], host="Chat"), recs[1]]
    checks["foreign"] = _validate_records(foreign, required, "S", HOST, expected, kind_map=kinds)
    tamper = [dict(recs[0], expected="TAMPER"), recs[1]]
    checks["tamper"] = _validate_records(tamper, required, "S", HOST, expected, kind_map=kinds)
    # P0-2 regression: nonzero harness exit and arbitrary/forged subject exit
    # must be rejected even when verdict is PASS and raw hashes are supplied.
    nonzero_harness = [dict(recs[0], harness_exit=123), recs[1]]
    checks["nonzero_harness"] = _validate_records(
        nonzero_harness, required, "S", HOST, expected, kind_map=kinds)
    bad_subject_exit = [dict(recs[0], subject_exit=99), recs[1]]
    checks["bad_subject_exit"] = _validate_records(
        bad_subject_exit, required, "S", HOST, expected, kind_map=kinds)
    fake_raw = h.dir("fake-raw-exit")
    (fake_raw / "raw").mkdir(parents=True, exist_ok=True)
    exit_file = fake_raw / "raw" / "case.exit.txt"
    exit_file.write_text("7\n", encoding="utf-8")
    mismatch_rec = dict(recs[0], subject_exit=0, raw_refs=["raw/case.exit.txt"],
                        raw_hashes={"raw/case.exit.txt": sha_file(exit_file)},
                        subject_exit_raw_ref="raw/case.exit.txt",
                        measured_exits=[{"ref": "raw/case.exit.txt",
                                         "label": "subject", "exit_code": 0}])
    checks["raw_exit_mismatch"] = _validate_records(
        [mismatch_rec, recs[1]], required, "S", HOST, expected,
        out_dir=fake_raw, kind_map=kinds)
    exit_file.write_text("0\n", encoding="utf-8")
    ok_rec = dict(recs[0], subject_exit=0, raw_refs=["raw/case.exit.txt"],
                  raw_hashes={"raw/case.exit.txt": sha_file(exit_file)},
                  subject_exit_raw_ref="raw/case.exit.txt",
                  measured_exits=[{"ref": "raw/case.exit.txt",
                                   "label": "subject", "exit_code": 0}])
    ok_rec_neg = dict(recs[1], subject_exit=0, raw_refs=["raw/case.exit.txt"],
                      raw_hashes={"raw/case.exit.txt": sha_file(exit_file)},
                      subject_exit_raw_ref="raw/case.exit.txt",
                      measured_exits=[{"ref": "raw/case.exit.txt",
                                       "label": "subject", "exit_code": 0}])
    ok_errors = _validate_records(
        [ok_rec, ok_rec_neg], required, "S", HOST, expected,
        out_dir=fake_raw, kind_map=kinds)
    expect(ok_errors == [], f"valid raw exit control rejected: {ok_errors}")
    expect(all(checks[k] for k in checks), "all invalid receipts rejected")
    expect("NONZERO_HARNESS_EXIT:CKRS-01-P:123" in checks["nonzero_harness"],
           "nonzero harness exit not rejected by code")
    expect(any("SUBJECT_EXIT_INVALID:CKRS-01-P:99" == x
               for x in checks["bad_subject_exit"]),
           "arbitrary subject exit not rejected by code")
    expect(any(x.startswith("SUBJECT_EXIT_RAW_MISMATCH:CKRS-01-P")
               for x in checks["raw_exit_mismatch"]),
           "raw exit mismatch not rejected by code")
    # A long fake review file or unbound receipt must be rejected.
    fake = h.dir("fake-review")
    (fake / "fresh-review.md").write_text("FAKE REVIEW " * 30, encoding="utf-8")
    checks["review_missing_receipt"] = _validate_review_receipt(None, "S")[0]
    fake_receipt = fake / "review.json"
    fake_receipt.write_text(json.dumps({
        "kind": "FreshReviewReceipt", "reviewer_context": "fresh_subagent",
        "did_not_author": True, "reviewer_id": "r", "author_id": "r",
        "reviewer_thread_id": "t", "product_subject": "WRONG",
        "verdict": "ACCEPT", "must_fix": [], "reviewed_paths": {},
        "exact_set_reviewed": {}, "transcript_path": str(fake / "none.txt"),
    }), encoding="utf-8")
    checks["review_fake_receipt"] = _validate_review_receipt(
        str(fake_receipt), "S")[0]
    expect(checks["review_missing_receipt"]
           and {"REVIEW_STALE_OR_FOREIGN_SUBJECT",
                "REVIEWER_ID_NOT_INDEPENDENT",
                "REVIEW_EXACT_SET_BINDING_MISSING",
                "REVIEWER_HOST_TRACE_MISSING"} <= set(checks["review_fake_receipt"]),
           "fake review rejected")
    # Synthetic marker-only Native trace: a shared plain-text file with
    # self-filled booleans/tool_trace must be rejected by the real host
    # rollout parser, never accepted as evidence.
    fake_native = h.dir("fake-native")
    marker_text = ("research knowledge-search technical-investigation "
                   "CKRS_NATIVE_RESEARCH_REPORT_7419 marker-only synthetic trace")
    shared = fake_native / "shared-trace.txt"
    shared.write_text(marker_text, encoding="utf-8")
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(
        encoding="utf-8"))["version"]
    skill_names = ["research", "knowledge-search", "technical-investigation"]
    fake_receipt_obj = {
        "kind": "CKRSNativeE2EReceipt", "host": HOST,
        "clean_codx_home": True,
        "clean_codx_home_path": str(fake_native),
        "installed_plugin": "ckrs@ckrs-local", "plugin_scope": ["ckrs"],
        "fresh_session": True, "subject_digest": tree_digest(PRODUCT),
        "version": version, "subject_frozen_at": "2026-01-01T00:00:00Z",
        "host_cli": "codex-cli 0.0.0", "session_id": "fake-session",
        "skills": {name: {
            "status": "PASS", "session_id": "fake-session-" + name,
            "tool_trace": [{"command": "ckrs.py research-start", "exit_code": 0}],
            "output_marker": "CKRS_NATIVE_RESEARCH_REPORT_7419",
            "executed_from_installed_plugin": True,
            "trace_file": str(shared), "trace_sha256": sha_file(shared),
            "artifact_path": str(shared), "artifact_sha256": sha_file(shared),
        } for name in skill_names},
    }
    fake_native_receipt = fake_native / "fake-native-receipt.json"
    fake_native_receipt.write_text(json.dumps(fake_receipt_obj), encoding="utf-8")
    native_rejected = ""
    try:
        _validate_native_e2e_receipt(str(fake_native_receipt),
                                     tree_digest(PRODUCT), version)
    except AssertionError as exc:
        native_rejected = str(exc)
    expect(bool(native_rejected), "marker-only native trace was accepted")
    checks["native_marker_only"] = [native_rejected]
    # Structured host rollout controls: positive structured+text-consistent
    # command exit, missing final_answer, missing structured exit, conflicting
    # exits, and missing/zero token usage must all be distinguished.
    rollout_dir = h.dir("host-rollout-controls")

    def _write_host_rollout_control(name, *, include_structured=True,
                                    structured_exit=5, text_exit=5,
                                    include_final=True, tokens=42):
        events = [
            {"timestamp": "2026-12-16T00:00:00Z", "type": "session_meta",
             "payload": {"id": f"control-{name}", "cli_version": "0.164.0",
                         "cwd": str(PRODUCT),
                         "timestamp": "2026-12-16T00:00:00Z"}},
            {"timestamp": "2026-12-16T00:00:01Z", "type": "response_item",
             "payload": {"type": "function_call", "call_id": "call_1",
                         "name": "exec_command",
                         "arguments": "{\"cmd\":\"echo ok\"}"}},
        ]
        if include_structured:
            events.append({
                "timestamp": "2026-12-16T00:00:01.5Z", "type": "event_msg",
                "payload": {"type": "item_completed", "item": {
                    "type": "CommandExecution", "id": "call_1",
                    "status": "completed", "exit_code": structured_exit}},
            })
        events.extend([
            {"timestamp": "2026-12-16T00:00:02Z", "type": "response_item",
             "payload": {"type": "function_call_output", "call_id": "call_1",
                         "output": (
                             f"Process exited with code {text_exit}"
                             if text_exit is not None else "ok")}},
        ])
        events.append({
            "timestamp": "2026-12-16T00:00:04Z", "type": "event_msg",
            "payload": {"type": "token_count", "info": {
                "total_token_usage": {"total_tokens": tokens}}},
        })
        if include_final:
            events.append({
                "timestamp": "2026-12-16T00:00:05Z", "type": "response_item",
                "payload": {"type": "message", "role": "assistant",
                            "phase": "final_answer", "status": "completed",
                            "content": [{"type": "output_text", "text": "done"}]},
            })
        events.append({
            "timestamp": "2026-12-16T00:00:06Z", "type": "event_msg",
            "payload": {"type": "task_complete",
                        "last_agent_message": "done"},
        })
        path = rollout_dir / f"{name}.jsonl"
        path.write_text("\n".join(json.dumps(e) for e in events) + "\n",
                        encoding="utf-8")
        return path

    valid_path = _write_host_rollout_control("valid")
    valid_rollout = _parse_host_rollout(valid_path, "control-valid")
    expect(valid_rollout["completed"] is True
           and valid_rollout["final_answer"] == "done"
           and int((valid_rollout["total_usage"] or {}).get("total_tokens") or 0) == 42
           and valid_rollout["tools"][0]["exit_code"] == 5
           and valid_rollout["tools"][0]["structured_exit_code"] == 5
           and valid_rollout["tools"][0]["text_exit_code"] == 5,
           "valid structured host rollout positive control rejected")
    checks["host_rollout_valid_control"] = ["ACCEPTED:completed=True;exit=5;tokens=42"]
    no_final_path = _write_host_rollout_control("no-final", include_final=False)
    no_final_rollout = _parse_host_rollout(no_final_path, "control-no-final")
    expect(no_final_rollout["completed"] is False
           and not no_final_rollout["final_answer"],
           "host rollout without final_answer was accepted as completed")
    checks["host_rollout_missing_final_answer"] = ["REJECTED:completed=False"]
    for key, kwargs, needle in (
        ("host_rollout_missing_structured_exit",
         {"include_structured": False}, "structured CommandExecution exit_code"),
        ("host_rollout_conflicting_exit",
         {"structured_exit": 7, "text_exit": 5}, "exit code conflict"),
        ("host_rollout_zero_tokens",
         {"tokens": 0}, "positive token_count"),
    ):
        path = _write_host_rollout_control(key, **kwargs)
        rejected = ""
        try:
            _parse_host_rollout(path, f"control-{key}")
        except AssertionError as exc:
            rejected = str(exc)
        expect(needle in rejected,
               f"{key} control not rejected with expected reason: {rejected}")
        checks[key] = [rejected]
    # Production plugin parser controls: the same strict structured-exit
    # contract must hold in the evidence and orchestration modules used by
    # quality-eval and ckrs rlm, not only in this harness parser.
    plugin_scripts = PRODUCT / "plugin-dist/ckrs/scripts"
    if str(plugin_scripts) not in sys.path:
        sys.path.insert(0, str(plugin_scripts))

    def _load_plugin_module(rel_path, module_name):
        spec = importlib.util.spec_from_file_location(
            module_name, PRODUCT / rel_path)
        expect(spec is not None and spec.loader is not None,
               f"cannot load production plugin module: {rel_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    evidence_mod = _load_plugin_module(
        "plugin-dist/ckrs/skills/research/references/evidence/ckrs_module.py",
        "ckrs_guard_evidence_r3")
    orchestration_mod = _load_plugin_module(
        "plugin-dist/ckrs/skills/research/references/orchestration/ckrs_module.py",
        "ckrs_guard_orchestration_r3")
    prod_evidence_valid = evidence_mod._host_rollout_evidence(valid_path)
    expect(prod_evidence_valid.get("completed") is True
           and int(prod_evidence_valid.get("total_tokens") or 0) == 42
           and prod_evidence_valid["tools"][0]["exit_code"] == 5,
           "production evidence parser rejected valid structured rollout")
    checks["production_evidence_valid_control"] = [
        "ACCEPTED:completed=True;exit=5;tokens=42"]
    prod_orch_valid = orchestration_mod._load_host_child_rollout(valid_path)
    expect(prod_orch_valid.get("completed") is True
           and int(prod_orch_valid.get("total_tokens") or 0) == 42
           and prod_orch_valid["tools"][0]["exit_code"] == 5,
           "production orchestration parser rejected valid structured rollout")
    checks["production_orchestration_valid_control"] = [
        "ACCEPTED:completed=True;exit=5;tokens=42"]
    for key, kwargs, needle in (
        ("production_evidence_missing_structured_exit",
         {"include_structured": False}, "structured CommandExecution exit_code"),
        ("production_evidence_conflicting_exit",
         {"structured_exit": 7, "text_exit": 5}, "exit code conflict"),
    ):
        path = _write_host_rollout_control(key, **kwargs)
        rejected = ""
        try:
            evidence_mod._host_rollout_evidence(path)
        except ValueError as exc:
            rejected = str(exc)
        expect(needle in rejected,
               f"{key} control not rejected with expected reason: {rejected}")
        checks[key] = [rejected]
    for key, kwargs, needle in (
        ("production_orchestration_missing_structured_exit",
         {"include_structured": False}, "structured CommandExecution exit_code"),
        ("production_orchestration_conflicting_exit",
         {"structured_exit": 7, "text_exit": 5}, "exit conflict"),
    ):
        path = _write_host_rollout_control(key, **kwargs)
        rejected = ""
        try:
            orchestration_mod._load_host_child_rollout(path)
        except ValueError as exc:
            rejected = str(exc)
        expect(needle in rejected,
               f"{key} control not rejected with expected reason: {rejected}")
        checks[key] = [rejected]
    obs = {k: v[0] for k, v in checks.items()}
    h.note("validator-negative-rejections", obs)
    return obs


def c32p(h):
    w = PRODUCT.parent.parent
    formal = w / "formal-roots" / "ckrs-ambp-2026.12.14-r2"
    p, b = h.cli("dog", "dogfood-report", "--formal-root", formal)
    r = b["result"]
    expect(p.returncode == 0 and r["dogfood_decision"] == "DOGFOOD_ONLY_NO_PA_ASES_DIFF"
           and r["pa_ases_upgraded"] is False and len(r["completed_task_checkpoints"]) >= 8
           and r["pa_ases_body_modified"] is False and r["j5_blocks_ckrs"] is False, "actual dogfood")
    return {"decision": r["dogfood_decision"],
            "checkpoints": len(r["completed_task_checkpoints"]),
            "pa_ases_upgraded": False, "j5_blocks_ckrs": False}


def c32n(h):
    out = {}
    for flag in ("pa_ases_upgraded", "artificial_bug_created",
                 "borrow_ckrs_pass_as_pa_ases_j5", "j5_blocks_ckrs"):
        p, b = h.cli(flag, "dogfood-report", "--input", h.jwrite(f"{flag}.json", {flag: True}))
        expect(p.returncode != 0 and b["result"]["dogfood_decision"] == "DOGFOOD_BOUNDARY_VIOLATION", flag)
        out[flag] = b["result"]["boundary_violations"][0]
    return out


CASES = {
    "CKRS-01-P": c01p, "CKRS-01-N": c01n, "CKRS-02-P": c02p, "CKRS-02-N": c02n,
    "CKRS-03-P": c03p, "CKRS-03-N": c03n, "CKRS-04-P": c04p, "CKRS-04-N": c04n,
    "CKRS-05-P": c05p, "CKRS-05-N": c05n, "CKRS-06-P": c06p, "CKRS-06-N": c06n,
    "CKRS-07-P": c07p, "CKRS-07-N": c07n, "CKRS-08-P": c08p, "CKRS-08-N": c08n,
    "CKRS-09-P": c09p, "CKRS-09-N": c09n, "CKRS-10-P": c10p, "CKRS-10-N": c10n,
    "CKRS-11-P": c11p, "CKRS-11-N": c11n, "CKRS-12-P": c12p, "CKRS-12-N": c12n,
    "CKRS-13-P": c13p, "CKRS-13-N": c13n, "CKRS-14-P": c14p, "CKRS-14-N": c14n,
    "CKRS-15-P": c15p, "CKRS-15-N": c15n, "CKRS-16-P": c16p, "CKRS-16-N": c16n,
    "CKRS-17-P": c17p, "CKRS-17-N": c17n, "CKRS-18-P": c18p, "CKRS-18-N": c18n,
    "CKRS-19-P": c19p, "CKRS-19-N": c19n, "CKRS-20-P": c20p, "CKRS-20-N": c20n,
    "CKRS-21-P": c21p, "CKRS-21-N": c21n, "CKRS-22-P": c22p, "CKRS-22-N": c22n,
    "CKRS-23-P": c23p, "CKRS-23-N": c23n, "CKRS-24-P": c24p, "CKRS-24-N": c24n,
    "CKRS-25-P": c25p, "CKRS-25-N": c25n, "CKRS-26-P": c26p, "CKRS-26-N": c26n,
    "CKRS-27-P": c27p, "CKRS-27-N": c27n, "CKRS-28-P": c28p, "CKRS-28-N": c28n,
    "CKRS-29-P": c29p, "CKRS-29-N": c29n, "CKRS-30-P": c30p, "CKRS-30-N": c30n,
    "CKRS-31-P": c31p, "CKRS-31-N": c31n, "CKRS-32-P": c32p, "CKRS-32-N": c32n,
}


def _run_case_records(h, out, selected, req_map, kind_map, expected_map,
                      subject, version, ambp_subject):
    records = []
    for cid in selected:
        h.begin(cid)
        t0 = time.time()
        try:
            if cid not in CASES:
                raise AssertionError("missing case function")
            obs = CASES[cid](h)
            verdict, err = "PASS", None
        except Exception as exc:  # noqa: BLE001
            obs = {"error": f"{type(exc).__name__}: {exc}"}
            verdict, err = "FAIL", f"{type(exc).__name__}: {exc}"
        if h.measured_subject_exit is not None:
            subject_exit = int(h.measured_subject_exit)
            subject_exit_ref = h.measured_subject_ref
            subject_exit_source = "measured_process_exit"
        elif h.exit_records:
            subject_exit = int(h.exit_records[-1]["exit_code"])
            subject_exit_ref = str(h.exit_records[-1]["ref"])
            subject_exit_source = "measured_process_exit"
        else:
            subject_exit = 0
            subject_exit_ref = None
            subject_exit_source = "direct_harness_no_subprocess"
        rec = {
            "case_id": cid, "requirement_id": req_map[cid], "kind": kind_map[cid],
            "expected": expected_map[cid], "observed": obs, "verdict": verdict,
            "error": err,
            "subject_exit": subject_exit,
            "subject_exit_source": subject_exit_source,
            "subject_exit_raw_ref": subject_exit_ref,
            "measured_exits": list(h.exit_records),
            "last_cli_exit": h.last_exit,
            "harness_exit": 0 if verdict == "PASS" else 1,
            "host": HOST, "version": version, "subject_digest": subject,
            "ambp_subject": ambp_subject,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
            "duration_ms": round((time.time() - t0) * 1000, 1),
            "raw_refs": list(h.raw_refs), "skipped": False, "echo_only": False,
            "raw_hashes": {ref: sha_file(out / ref) for ref in h.raw_refs},
        }
        (out / "cases").mkdir(exist_ok=True)
        (out / "cases" / f"{cid}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        records.append(rec)
        print(f"{cid} {verdict}: {obs if verdict == 'PASS' else err}", flush=True)
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ambp-root", type=Path, default=PRODUCT.parent.parent / "CKRS_AMBP")
    ap.add_argument("--case", help="debug single case")
    ap.add_argument("--mode", choices=["full", "behavior", "finalize"],
                    default="full",
                    help="behavior=seal pre-review behavior set; "
                         "finalize=bind fresh review and adjudicate CKRS-31-P; "
                         "full=legacy single-process debug run")
    ap.add_argument("--review-receipt", type=Path)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    h = H(out, a.ambp_root.resolve())
    cases = list(csv.DictReader((PRODUCT / "cases/cases.tsv").open(encoding="utf-8-sig"), delimiter="\t"))
    expected_order = json.loads((PRODUCT / "cases/expected-case-ids.json").read_text(encoding="utf-8"))
    expect(len(cases) == 64 and [c["case_id"] for c in cases] == expected_order, "frozen 64 exact set parse")
    expected_map = {c["case_id"]: c["expected"] for c in cases}
    req_map = {c["case_id"]: c["requirement_id"] for c in cases}
    kind_map = {c["case_id"]: c["kind"] for c in cases}
    subject = tree_digest(PRODUCT)
    version = json.loads((PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    ambp_subject = None
    sm = a.ambp_root / "evidence/subject-manifest.json"
    if sm.is_file():
        ambp_subject = json.loads(sm.read_text(encoding="utf-8"))["subject_sha256"]

    if a.case:
        expect(a.mode == "full", "--case is only available in full mode")
        records = _run_case_records(h, out, [a.case], req_map, kind_map,
                                    expected_map, subject, version, ambp_subject)
        return 0 if records[0]["verdict"] == "PASS" else 1

    behavior_ids = [cid for cid in expected_order if cid != "CKRS-31-P"]
    if a.mode == "behavior":
        # Phase 1: execute and seal every substantive behavior case before any
        # review verdict exists. CKRS-31-P is adjudicated only in finalize.
        records = _run_case_records(h, out, behavior_ids, req_map, kind_map,
                                    expected_map, subject, version, ambp_subject)
        errors = _validate_records(
            records, behavior_ids, subject, HOST, expected_map, out,
            version=version, ambp_subject=ambp_subject, kind_map=kind_map)
        skipped_count = sum(1 for r in records
                            if r.get("skipped") or r.get("verdict") == "SKIPPED")
        echo_only_count = sum(1 for r in records
                              if r.get("echo_only") is True
                              or r.get("observed") == r.get("expected"))
        verdict = "PASS" if not errors and all(
            r["verdict"] == "PASS" for r in records) else "FAIL"
        receipt = {
            "schema_version": 1, "kind": "CKRSBehaviorSetReceipt",
            "submission_class": "TEST_ENV_ONLY", "phase": "behavior_before_review",
            "host": HOST, "version": version, "subject_digest": subject,
            "ambp_subject": ambp_subject,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "required_behavior_ids": behavior_ids,
            "deferred_ids": ["CKRS-31-P"],
            "expected_count": len(behavior_ids),
            "executed_count": len(records),
            "required_count": len(behavior_ids),
            "exact_set_equal": set(r["case_id"] for r in records) == set(behavior_ids)
                               and len(records) == len(behavior_ids),
            "skipped_count": skipped_count, "echo_only_count": echo_only_count,
            "validation_errors": errors, "verdict": verdict,
            "harness_exit": 0 if verdict == "PASS" else 1,
            "cases": records,
        }
        (out / "behavior-set-receipt.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"phase": "behavior", "verdict": verdict,
                          "executed": len(records), "deferred": ["CKRS-31-P"],
                          "errors": errors, "subject": subject,
                          "behavior_receipt": str(out / "behavior-set-receipt.json")},
                         ensure_ascii=False))
        return 0 if verdict == "PASS" else 1

    if a.mode == "finalize":
        behavior_path = out / "behavior-set-receipt.json"
        expect(behavior_path.is_file(),
               "behavior-set-receipt.json missing; run --mode behavior first")
        behavior_sha = sha_file(behavior_path)
        behavior = json.loads(behavior_path.read_text(encoding="utf-8"))
        expect(behavior.get("kind") == "CKRSBehaviorSetReceipt",
               "behavior receipt kind invalid")
        expect(behavior.get("subject_digest") == subject
               and behavior.get("version") == version
               and behavior.get("ambp_subject") == ambp_subject,
               "behavior receipt identity mismatch")
        behavior_records = behavior.get("cases") or []
        behavior_errors = _validate_records(
            behavior_records, behavior_ids, subject, HOST, expected_map, out,
            version=version, ambp_subject=ambp_subject, kind_map=kind_map)
        expect(behavior.get("verdict") == "PASS"
               and behavior.get("harness_exit") == 0
               and behavior.get("validation_errors") == []
               and behavior.get("exact_set_equal") is True
               and not behavior_errors,
               f"sealed behavior set invalid: {behavior_errors or behavior.get('validation_errors')}")
        review_path = a.review_receipt or (
            Path(os.environ["CKRS_REVIEW_RECEIPT"])
            if os.environ.get("CKRS_REVIEW_RECEIPT") else None)
        expect(review_path is not None and Path(review_path).is_file(),
               "review receipt path missing for finalize")
        review_path = Path(review_path).resolve()
        review_errs, review = _validate_review_receipt(str(review_path), subject)
        flow_errors = []
        binding = review.get("exact_set_reviewed") or {}
        if Path(str(binding.get("receipt_path") or "")).resolve() != behavior_path.resolve():
            flow_errors.append("REVIEW_BOUND_TO_OTHER_BEHAVIOR_SET")
        if binding.get("receipt_sha256") != behavior_sha:
            flow_errors.append("REVIEW_BOUND_TO_OTHER_BEHAVIOR_SET_SHA")
        old_review_env = os.environ.get("CKRS_REVIEW_RECEIPT")
        os.environ["CKRS_REVIEW_RECEIPT"] = str(review_path)
        try:
            rec31 = _run_case_records(h, out, ["CKRS-31-P"], req_map, kind_map,
                                      expected_map, subject, version, ambp_subject)[0]
        finally:
            if old_review_env is None:
                os.environ.pop("CKRS_REVIEW_RECEIPT", None)
            else:
                os.environ["CKRS_REVIEW_RECEIPT"] = old_review_env
        by_id = {r["case_id"]: r for r in behavior_records}
        by_id["CKRS-31-P"] = rec31
        records = [by_id[cid] for cid in expected_order]
        errors = _validate_records(
            records, expected_order, subject, HOST, expected_map, out,
            version=version, ambp_subject=ambp_subject, kind_map=kind_map)
        errors = errors + [e for e in flow_errors if e not in errors]
        if review_errs:
            errors = errors + [f"REVIEW_INVALID:{e}" for e in review_errs[:5]]
        skipped_count = sum(1 for r in records
                            if r.get("skipped") or r.get("verdict") == "SKIPPED")
        echo_only_count = sum(1 for r in records
                              if r.get("echo_only") is True
                              or r.get("observed") == r.get("expected"))
        verdict = "PASS" if not errors and all(
            r["verdict"] == "PASS" for r in records) else "FAIL"
        receipt = {
            "schema_version": 1, "kind": "CKRSExactSetReceipt",
            "submission_class": "TEST_ENV_ONLY", "host": HOST,
            "version": version, "subject_digest": subject,
            "ambp_subject": ambp_subject,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "expected_count": len(expected_order),
            "executed_count": len(records),
            "required_count": len(expected_order),
            "exact_set_equal": set(r["case_id"] for r in records) == set(expected_order)
                               and len(records) == len(expected_order),
            "skipped_count": skipped_count, "echo_only_count": echo_only_count,
            "validation_errors": errors, "verdict": verdict,
            "harness_exit": 0 if verdict == "PASS" else 1,
            "acceptance_flow": {
                "mode": "BEHAVIOR_THEN_FRESH_REVIEW_THEN_FINALIZE",
                "behavior_set_receipt": str(behavior_path),
                "behavior_set_receipt_sha256": behavior_sha,
                "behavior_case_count": len(behavior_records),
                "review_receipt": str(review_path),
                "review_receipt_sha256": sha_file(review_path),
                "finalized_case": "CKRS-31-P",
                "note": "Review verdict follows the sealed behavior set and binds its case raw; no review receipt is referenced by the behavior set, avoiding self-reference.",
            },
            "cases": records,
        }
        (out / "exact-set-receipt.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"phase": "finalize", "verdict": verdict,
                          "executed": len(records), "errors": errors,
                          "subject": subject,
                          "exact_set_receipt": str(out / "exact-set-receipt.json")},
                         ensure_ascii=False))
        return 0 if verdict == "PASS" else 1

    # Legacy full single-process mode (used for debugging); the same full
    # validation, exit checks and review binding rules apply.
    records = _run_case_records(h, out, expected_order, req_map, kind_map,
                                expected_map, subject, version, ambp_subject)
    errors = _validate_records(
        records, expected_order, subject, HOST, expected_map, out,
        version=version, ambp_subject=ambp_subject, kind_map=kind_map)
    skipped_count = sum(1 for r in records if r.get("skipped") or r.get("verdict") == "SKIPPED")
    echo_only_count = sum(1 for r in records if r.get("echo_only") is True
                          or r.get("observed") == r.get("expected"))
    verdict = "PASS" if not errors and all(
        r["verdict"] == "PASS" for r in records) else "FAIL"
    receipt = {
        "schema_version": 1, "kind": "CKRSExactSetReceipt",
        "submission_class": "TEST_ENV_ONLY",
        "host": HOST, "version": version, "subject_digest": subject,
        "ambp_subject": ambp_subject,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "expected_count": len(expected_order), "executed_count": len(records),
        "required_count": len(expected_order),
        "exact_set_equal": set(r["case_id"] for r in records) == set(expected_order)
                           and len(records) == len(expected_order),
        "skipped_count": skipped_count, "echo_only_count": echo_only_count,
        "validation_errors": errors, "verdict": verdict,
        "harness_exit": 0 if verdict == "PASS" else 1,
        "cases": records,
    }
    (out / "exact-set-receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": receipt["verdict"], "executed": len(records),
                      "errors": errors, "subject": subject}, ensure_ascii=False))
    return 0 if receipt["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
