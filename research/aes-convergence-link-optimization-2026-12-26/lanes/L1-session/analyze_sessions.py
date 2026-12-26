#!/usr/bin/env python3
r"""Read-only quantitative analysis of Codex JSONL session logs (L1 lane).

Scope:
  C:\Users\user\.codex\sessions\2026\12\26\*.jsonl

The script only reads the Codex session directory. Its sole write target is
metrics.json next to this script (or the path supplied with --output).
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


DEFAULT_SESSIONS_ROOT = Path(r"C:\Users\user\.codex\sessions\2026\12\26")
TAIPEI = timezone(timedelta(hours=8))

KEY_SESSIONS: list[tuple[str, str, str]] = [
    (
        "01a2afc9-6dab-70a0-8766-c994fa359d16",
        "aes_v1_1_2_r20_patch_and_promotion",
        "08:39 起：AES 全棧修補、v1.1.2/r20 升階發布、安裝與舊版移除",
    ),
    (
        "01a2afe2-15f2-7d01-ba00-72e2c90009f9",
        "dual_ambp_full_compilation",
        "雙 AMBP 全量編譯與初次交付（v1.0/v1.1 系列）",
    ),
    (
        "01a2b033-5c3f-72c2-af77-cc16d849f7a5",
        "dual_ambp_reaudit_and_active_r21",
        "雙 AMBP 再審計、R1–R20 blocking 輪次、目前 R21 活躍 thread",
    ),
    (
        "01a2b1c2-14cd-7bc3-8ca4-a02eac367162",
        "cmitp_r1_r2_r3_research",
        "CMITP R1 研究、意圖糾偏、R2 官方直連、R3 准入／結案移交",
    ),
    (
        "01a2b242-7fd9-71e3-b888-0b2432e4f6bb",
        "cmitp_r4_ambp_adjacent",
        "CMITP R4 AMBP 編寫（相鄰 thread，非 R1/R2 主體）",
    ),
    (
        "01a2b249-bffb-7320-a84a-1b78964ddfea",
        "aes_convergence_research_parent_2018",
        "本次 AES 工程收斂研究 parent（20:18 啟動；已 spawn 本 L1）",
    ),
]

TOOL_CATEGORY = {
    "exec_command": "terminal_process",
    "write_stdin": "terminal_process",
    "apply_patch": "edit_patch",
    "spawn_agent": "orchestration",
    "wait_agent": "orchestration",
    "close_agent": "orchestration",
    "send_input": "orchestration",
    "create_goal": "goal_control",
    "get_goal": "goal_control",
    "update_goal": "goal_control",
    "web_search": "research_web",
}

TOOL_LIKE_EVENT_ITEMS = {
    "CommandExecution",
    "FileChange",
    "CollabAgentToolCall",
    "McpToolCall",
    "DynamicToolCall",
    "WebSearch",
}

FORMULAS = {
    "main_agent_tool_calls": (
        "len(unique projection_id) over response_item payload.type in "
        "{function_call, custom_tool_call, web_search_call}; projection_id="
        "payload.call_id or payload.id; subagent rollout files excluded"
    ),
    "naive_projection_sum": (
        "raw response_item tool-call records + event_msg item_completed tool-like items; "
        "reported only to show double-count risk"
    ),
    "deduped_union": (
        "len(unique response projection ids union event item_completed ids); "
        "used as a cross-projection integrity check"
    ),
    "wall_clock_seconds": "last_record_timestamp - first_record_timestamp",
    "active_wall_clock_excluding_explicit_pause": (
        "wall_clock_seconds - sum(next thread_goal_updated status=active timestamp "
        "- preceding status=paused timestamp)"
    ),
    "compaction_count": "count(type == 'compacted')",
    "spawn_agent_successful": (
        "count unique agent_id parsed from function_call_output whose call_id matches "
        "a main-agent spawn_agent function_call and whose JSON has agent_id"
    ),
    "spawn_agent_failed": (
        "count spawn_agent calls whose matched function_call_output is not JSON with agent_id"
    ),
    "tool_category_distribution": (
        "sum unique main-agent tool calls grouped by TOOL_CATEGORY; unknown names -> other"
    ),
    "post_closure_activity": (
        "counts of records/tool calls/messages with raw_line strictly greater than the "
        "update_goal(status=complete) call line (and, separately, the following closure "
        "task_complete message line)"
    ),
    "blocking_round_clues": (
        "structured subagent_notification user messages; verdict parsed from explicit "
        "verdict/verdict_recommendation fields or decision phrases; blocking IDs parsed "
        "from R<n>-BLK-<m> and generic BLK-<m>; notification-level evidence is a lower "
        "bound on review rounds because lanes/adversarial verifiers can report separately"
    ),
}


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def iso_taipei(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(TAIPEI).isoformat(timespec="seconds")


def compact_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        parts: list[str] = []
        for item in value:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        value = "\n".join(parts)
    if not isinstance(value, str):
        value = str(value)
    return re.sub(r"\s+", " ", value).strip()


def payload_text(payload: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("content", "text", "last_agent_message", "message"):
        value = payload.get(key)
        text = compact_text(value)
        if text:
            parts.append(text)
    return " ".join(parts)


def first_record_tool_call(payload: dict[str, Any]) -> tuple[str, str] | None:
    typ = payload.get("type")
    if typ in ("function_call", "custom_tool_call"):
        name = str(payload.get("name") or typ)
        projection_id = str(payload.get("call_id") or payload.get("id") or "")
        return name, projection_id
    if typ == "web_search_call":
        projection_id = str(payload.get("id") or "")
        return "web_search", projection_id
    return None


def read_session_meta(path: Path) -> dict[str, Any] | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for _, line in zip(range(5), fh):
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if obj.get("type") == "session_meta" and isinstance(obj.get("payload"), dict):
                    return obj["payload"]
    except OSError:
        return None
    return None


def classify_source(meta: dict[str, Any] | None) -> tuple[bool, str, str | None]:
    """Return (is_main, source_kind, parent_thread_id)."""
    payload = meta or {}
    source = payload.get("source")
    parent = payload.get("parent_thread_id")
    if isinstance(source, dict) and "subagent" in source:
        sub = source.get("subagent")
        if isinstance(sub, dict):
            if sub.get("other") == "guardian":
                return False, "subagent_guardian", parent
            thread_spawn = sub.get("thread_spawn")
            if isinstance(thread_spawn, dict):
                parent = thread_spawn.get("parent_thread_id") or parent
            return False, "subagent_thread_spawn", parent
        return False, "subagent_other", parent
    if isinstance(source, str):
        return True, source, parent
    if source is None:
        return True, "unknown", parent
    return True, json.dumps(source, ensure_ascii=False, sort_keys=True), parent


def extract_verdict(body: str) -> str:
    # Structured fields are most reliable.
    m = re.search(
        r'"(?:verdict|verdict_recommendation)"\s*:\s*"(REJECT|ACCEPT)"', body
    )
    if m:
        return m.group(1)
    m = re.search(
        r"(?:verdict|verdict_recommendation)\s*[:=]\s*\*{0,2}\s*`?(REJECT|ACCEPT)",
        body,
        re.I,
    )
    if m:
        return m.group(1).upper()
    # Decision tokens embedded in prose/identifiers.
    if re.search(r"\bREJECT(?:_|\b)", body):
        return "REJECT"
    if re.search(r"\bBLOCKED\b", body):
        return "BLOCKED"
    if "REPAIR_REQUIRED" in body:
        return "REPAIR_REQUIRED"
    if re.search(r"\bACCEPT\b", body):
        return "ACCEPT"
    return "UNKNOWN"


def parse_notification(text: str, line_no: int, timestamp: str | None) -> dict[str, Any] | None:
    m = re.search(
        r"<subagent_notification>\s*(\{.*?\})\s*</subagent_notification>",
        text,
        re.DOTALL,
    )
    if not m:
        return None
    try:
        envelope = json.loads(m.group(1))
    except json.JSONDecodeError:
        return {
            "line": line_no,
            "timestamp_utc": timestamp,
            "parse_error": True,
        }
    status = envelope.get("status")
    if isinstance(status, dict):
        status_keys = list(status.keys())
        body = (
            status.get("completed")
            or status.get("failed")
            or status.get("cancelled")
            or status.get("shutdown")
            or " ".join(str(v) for v in status.values())
        )
    else:
        status_keys = ["raw"]
        body = status
    if not isinstance(body, str):
        body = json.dumps(body, ensure_ascii=False, sort_keys=True)

    explicit_round_ids: dict[str, list[str]] = collections.defaultdict(list)
    for round_no, item_no in re.findall(r"\bR(\d+)-BLK[-_](\d+)\b", body):
        value = f"R{int(round_no)}-BLK-{int(item_no):02d}"
        if value not in explicit_round_ids[f"R{int(round_no)}"]:
            explicit_round_ids[f"R{int(round_no)}"].append(value)

    generic_ids: list[str] = []
    for item_no in re.findall(r"(?<!R\d-)\bBLK[-_](\d+)\b", body):
        value = f"BLK-{int(item_no):02d}"
        if value not in generic_ids:
            generic_ids.append(value)

    round_hints: set[int] = {int(x) for x in re.findall(r"\bR(\d+)-BLK[-_]\d+\b", body)}
    round_hints.update(int(x) for x in re.findall(r"\bRound\s+(\d+)\b", body, re.I))

    flat = compact_text(body)
    return {
        "line": line_no,
        "timestamp_utc": timestamp,
        "timestamp_taipei": iso_taipei(parse_ts(timestamp)),
        "agent_path": envelope.get("agent_path"),
        "status_keys": status_keys,
        "verdict": extract_verdict(body),
        "round_hints": sorted(round_hints),
        "explicit_blocking_ids_by_round": {
            key: sorted(values) for key, values in sorted(explicit_round_ids.items())
        },
        "generic_blocking_ids": sorted(generic_ids),
        "body_chars": len(body),
        "snippet": flat[:220],
    }


def parse_call_goal_status(arguments: Any) -> str | None:
    if isinstance(arguments, dict):
        status = arguments.get("status")
        return str(status) if status is not None else None
    if not isinstance(arguments, str):
        return None
    try:
        parsed = json.loads(arguments)
    except json.JSONDecodeError:
        m = re.search(r'"status"\s*:\s*"([^"]+)"', arguments)
        return m.group(1) if m else None
    if isinstance(parsed, dict):
        status = parsed.get("status")
        return str(status) if status is not None else None
    return None


def parse_call_arguments(arguments: Any) -> dict[str, Any] | None:
    if isinstance(arguments, dict):
        return arguments
    if not isinstance(arguments, str):
        return None
    try:
        value = json.loads(arguments)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def activity_after(line_no: int, parsed: dict[str, Any]) -> dict[str, Any]:
    calls_after = [c for c in parsed["unique_calls"] if c["line"] > line_no]
    task_starts_after = [e for e in parsed["task_started"] if e["line"] > line_no]
    task_completes_after = [e for e in parsed["task_complete"] if e["line"] > line_no]
    assistant_after = [
        m for m in parsed["messages"] if m["line"] > line_no and m["role"] == "assistant"
    ]
    user_after = [
        m for m in parsed["messages"] if m["line"] > line_no and m["role"] == "user"
    ]
    marker_ts = parsed["line_timestamps"].get(line_no)
    last_ts = parsed["last_ts"]
    elapsed = (
        (last_ts - marker_ts).total_seconds()
        if marker_ts is not None and last_ts is not None
        else None
    )
    return {
        "records_after": parsed["raw_lines"] - line_no,
        "tool_calls_after": len(calls_after),
        "tool_names_after": dict(sorted(collections.Counter(c["name"] for c in calls_after).items())),
        "task_started_after": len(task_starts_after),
        "task_complete_after": len(task_completes_after),
        "assistant_messages_after": len(assistant_after),
        "user_messages_after": len(user_after),
        "elapsed_to_last_record_seconds": round(elapsed, 3) if elapsed is not None else None,
        "elapsed_to_last_record_hms": hms(elapsed),
    }


def hms(seconds: float | None) -> str | None:
    if seconds is None:
        return None
    total = int(round(seconds))
    sign = "-" if total < 0 else ""
    total = abs(total)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{sign}{hours:02d}:{minutes:02d}:{secs:02d}"


def parse_main_session(paths: list[Path], role: str, role_zh: str) -> dict[str, Any]:
    """Parse one logical session from one or more contiguous rollout segments.

    A session can be split into a new top-level JSONL file with the same
    session id. Segment files are ordered by their session_meta timestamp.
    `line` in output records is a synthetic global ordinal across segments;
    `source_line` is the physical line number in `source_file`.
    """
    parsed: dict[str, Any] = {
        "raw_lines": 0,
        "parsed_lines": 0,
        "json_parse_errors": [],
        "line_timestamps": {},
        "first_ts": None,
        "last_ts": None,
        "unique_calls": [],
        "response_call_records_raw": 0,
        "duplicate_response_call_ids": [],
        "item_completed_tool_records": 0,
        "item_completed_tool_ids": [],
        "item_completed_type_counts": collections.Counter(),
        "spawn_calls": {},
        "spawn_results": [],
        "compactions": [],
        "task_started": [],
        "task_complete": [],
        "goal_state_events": [],
        "messages": [],
        "notifications": [],
        "assistant_r21_mentions": [],
        "max_gap": None,
        "line_sources": {},
    }
    meta: dict[str, Any] | None = None
    seen_projection_ids: set[str] = set()
    call_names_by_id: dict[str, str] = {}
    previous_ts: datetime | None = None
    previous_line = 0
    previous_source_file: str | None = None
    previous_source_line: int | None = None
    ordinal_line = 0
    segment_info: list[dict[str, Any]] = []

    for segment_index, path in enumerate(paths):
        size_before = path.stat().st_size
        segment_first_ts: datetime | None = None
        segment_last_ts: datetime | None = None
        segment_raw_lines = 0
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for source_line, line in enumerate(fh, 1):
                ordinal_line += 1
                segment_raw_lines = source_line
                parsed["raw_lines"] = ordinal_line
                parsed["line_sources"][ordinal_line] = (path.name, source_line)
                # `line_no` is the global ordinal used for ordering/comparisons.
                line_no = ordinal_line
                src_file = path.name
                src_line = source_line
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    parsed["json_parse_errors"].append(
                        {
                            "line": line_no,
                            "source_file": src_file,
                            "source_line": src_line,
                            "error": str(exc)[:160],
                        }
                    )
                    continue
                parsed["parsed_lines"] += 1
                ts_raw = obj.get("timestamp")
                ts = parse_ts(ts_raw)
                if ts is not None:
                    if segment_first_ts is None:
                        segment_first_ts = ts
                    segment_last_ts = ts
                    parsed["line_timestamps"][line_no] = ts
                    if parsed["first_ts"] is None:
                        parsed["first_ts"] = ts
                    parsed["last_ts"] = ts
                    if previous_ts is not None:
                        gap = (ts - previous_ts).total_seconds()
                        if parsed["max_gap"] is None or gap > parsed["max_gap"]["seconds"]:
                            parsed["max_gap"] = {
                                "seconds": round(gap, 3),
                                "hms": hms(gap),
                                "from_line": previous_line,
                                "to_line": line_no,
                                "from_source_file": previous_source_file,
                                "from_source_line": previous_source_line,
                                "to_source_file": src_file,
                                "to_source_line": src_line,
                                "from_timestamp_utc": iso_utc(previous_ts),
                                "to_timestamp_utc": iso_utc(ts),
                            }
                    previous_ts = ts
                    previous_line = line_no
                    previous_source_file = src_file
                    previous_source_line = src_line

                typ = obj.get("type")
                payload = obj.get("payload")
                if not isinstance(payload, dict):
                    payload = {}

                if typ == "session_meta" and meta is None:
                    meta = payload
                    continue

                if typ == "compacted":
                    parsed["compactions"].append(
                        {
                            "line": line_no,
                            "source_file": src_file,
                            "source_line": src_line,
                            "timestamp_utc": iso_utc(ts),
                            "timestamp_taipei": iso_taipei(ts),
                            "window_number": payload.get("window_number"),
                        }
                    )
                    continue

                if typ == "response_item":
                    ptype = payload.get("type")
                    call_info = first_record_tool_call(payload)
                    if call_info is not None:
                        name, projection_id = call_info
                        parsed["response_call_records_raw"] += 1
                        if not projection_id:
                            projection_id = f"line:{line_no}:{name}"
                        if projection_id in seen_projection_ids:
                            parsed["duplicate_response_call_ids"].append(
                                {
                                    "line": line_no,
                                    "source_file": src_file,
                                    "source_line": src_line,
                                    "projection_id": projection_id,
                                    "name": name,
                                }
                            )
                        else:
                            seen_projection_ids.add(projection_id)
                            record = {
                                "line": line_no,
                                "source_file": src_file,
                                "source_line": src_line,
                                "timestamp_utc": iso_utc(ts),
                                "timestamp_taipei": iso_taipei(ts),
                                "name": name,
                                "projection_id": projection_id,
                                "category": TOOL_CATEGORY.get(name, "other"),
                                "goal_status": (
                                    parse_call_goal_status(payload.get("arguments"))
                                    if name == "update_goal"
                                    else None
                                ),
                            }
                            parsed["unique_calls"].append(record)
                            call_names_by_id[projection_id] = name
                            if name == "spawn_agent":
                                parsed["spawn_calls"][projection_id] = {
                                    "line": line_no,
                                    "source_file": src_file,
                                    "source_line": src_line,
                                    "timestamp_utc": iso_utc(ts),
                                }
                    elif ptype == "function_call_output":
                        call_id = str(payload.get("call_id") or "")
                        if call_id in parsed["spawn_calls"]:
                            output = payload.get("output")
                            output_text = (
                                output
                                if isinstance(output, str)
                                else json.dumps(output, ensure_ascii=False)
                            )
                            agent_id = None
                            try:
                                out_obj = json.loads(output_text)
                                if isinstance(out_obj, dict) and out_obj.get("agent_id"):
                                    agent_id = str(out_obj["agent_id"])
                            except (json.JSONDecodeError, TypeError):
                                pass
                            spawn_call = parsed["spawn_calls"][call_id]
                            parsed["spawn_results"].append(
                                {
                                    "call_id": call_id,
                                    "spawn_line": spawn_call["line"],
                                    "spawn_source_file": spawn_call["source_file"],
                                    "spawn_source_line": spawn_call["source_line"],
                                    "output_line": line_no,
                                    "output_source_file": src_file,
                                    "output_source_line": src_line,
                                    "timestamp_utc": iso_utc(ts),
                                    "success": agent_id is not None,
                                    "agent_id": agent_id,
                                    "output_prefix": compact_text(output_text)[:180],
                                }
                            )
                    elif ptype == "message":
                        role_name = str(payload.get("role") or "")
                        text_value = payload.get("content")
                        text = compact_text(text_value)
                        parsed["messages"].append(
                            {
                                "line": line_no,
                                "source_file": src_file,
                                "source_line": src_line,
                                "timestamp_utc": iso_utc(ts),
                                "role": role_name,
                                "chars": len(text),
                            }
                        )
                        if role_name == "user":
                            notification = parse_notification(
                                text, line_no, iso_utc(ts)
                            )
                            if notification is not None:
                                notification["source_file"] = src_file
                                notification["source_line"] = src_line
                                parsed["notifications"].append(notification)
                        if (
                            role_name == "assistant"
                            and re.search(r"\br?21\b|R21|r21", text)
                            and len(parsed["assistant_r21_mentions"]) < 12
                        ):
                            parsed["assistant_r21_mentions"].append(
                                {
                                    "line": line_no,
                                    "source_file": src_file,
                                    "source_line": src_line,
                                    "timestamp_utc": iso_utc(ts),
                                    "snippet": text[:260],
                                }
                            )
                    continue

                if typ == "event_msg":
                    etype = payload.get("type")
                    if etype == "task_started":
                        parsed["task_started"].append(
                            {
                                "line": line_no,
                                "source_file": src_file,
                                "source_line": src_line,
                                "timestamp_utc": iso_utc(ts),
                                "timestamp_taipei": iso_taipei(ts),
                                "turn_id": payload.get("turn_id"),
                            }
                        )
                    elif etype == "task_complete":
                        msg_text = compact_text(payload.get("last_agent_message"))
                        parsed["task_complete"].append(
                            {
                                "line": line_no,
                                "source_file": src_file,
                                "source_line": src_line,
                                "timestamp_utc": iso_utc(ts),
                                "timestamp_taipei": iso_taipei(ts),
                                "turn_id": payload.get("turn_id"),
                                "claims_closure": bool(
                                    re.search(
                                        r"任務已完成|已完成|已結案|任務已結案|Goal 已標記|完成狀態",
                                        msg_text,
                                    )
                                ),
                                "mentions_pause": bool(
                                    re.search(r"暫停|paused", msg_text, re.I)
                                ),
                                "message_prefix": msg_text[:320],
                            }
                        )
                    elif etype == "item_completed":
                        item = payload.get("item")
                        if isinstance(item, dict):
                            item_type = str(item.get("type") or "")
                            if item_type in TOOL_LIKE_EVENT_ITEMS:
                                item_id = str(item.get("id") or "")
                                parsed["item_completed_type_counts"][item_type] += 1
                                parsed["item_completed_tool_records"] += 1
                                if item_id:
                                    parsed["item_completed_tool_ids"].append(item_id)
                    elif etype == "thread_goal_updated":
                        goal = payload.get("goal")
                        status = goal.get("status") if isinstance(goal, dict) else None
                        parsed["goal_state_events"].append(
                            {
                                "line": line_no,
                                "source_file": src_file,
                                "source_line": src_line,
                                "timestamp_utc": iso_utc(ts),
                                "timestamp_taipei": iso_taipei(ts),
                                "status": status,
                                "objective": compact_text(
                                    goal.get("objective") if isinstance(goal, dict) else ""
                                )[:220],
                            }
                        )
                    continue

        size_after = path.stat().st_size
        segment_info.append(
            {
                "segment_index": segment_index,
                "source_file": str(path),
                "source_filename": path.name,
                "file_bytes_before_read": size_before,
                "file_bytes_after_read": size_after,
                "file_stable_during_read": size_before == size_after,
                "file_mib_after_read": round(size_after / (1024 * 1024), 3),
                "raw_lines": segment_raw_lines,
                "first_timestamp_utc": iso_utc(segment_first_ts),
                "last_timestamp_utc": iso_utc(segment_last_ts),
            }
        )

    size_before_total = sum(s["file_bytes_before_read"] for s in segment_info)
    size_after_total = sum(s["file_bytes_after_read"] for s in segment_info)
    unique_calls = parsed["unique_calls"]
    exact_counts = collections.Counter(c["name"] for c in unique_calls)
    category_counts = collections.Counter(c["category"] for c in unique_calls)
    response_ids = {c["projection_id"] for c in unique_calls}
    item_ids = set(parsed["item_completed_tool_ids"])
    union_ids = response_ids | item_ids

    spawn_results = parsed["spawn_results"]
    successful_spawn_ids = sorted(
        {row["agent_id"] for row in spawn_results if row.get("agent_id")}
    )
    spawn_summary = {
        "spawn_agent_calls": len(parsed["spawn_calls"]),
        "spawn_results_observed": len(spawn_results),
        "spawn_agent_successful_ids": len(successful_spawn_ids),
        "spawn_agent_successful_agent_ids": successful_spawn_ids,
        "spawn_agent_failed": sum(1 for row in spawn_results if not row["success"]),
        "spawn_agent_pending_at_snapshot": len(parsed["spawn_calls"]) - len(spawn_results),
        "failed_result_prefixes": [
            row["output_prefix"] for row in spawn_results if not row["success"]
        ],
    }

    # Pause intervals are taken from explicit goal state transitions.
    pause_intervals: list[dict[str, Any]] = []
    open_pause: dict[str, Any] | None = None
    for ev in parsed["goal_state_events"]:
        status = ev.get("status")
        ev_dt = parse_ts(ev.get("timestamp_utc"))
        if status == "paused" and open_pause is None:
            open_pause = ev
        elif status == "active" and open_pause is not None:
            start_dt = parse_ts(open_pause.get("timestamp_utc"))
            seconds = (
                (ev_dt - start_dt).total_seconds()
                if ev_dt is not None and start_dt is not None
                else None
            )
            pause_intervals.append(
                {
                    "start_line": open_pause["line"],
                    "start_timestamp_utc": open_pause["timestamp_utc"],
                    "start_timestamp_taipei": iso_taipei(start_dt),
                    "end_line": ev["line"],
                    "end_timestamp_utc": ev["timestamp_utc"],
                    "end_timestamp_taipei": iso_taipei(ev_dt),
                    "seconds": round(seconds, 3) if seconds is not None else None,
                    "hms": hms(seconds),
                }
            )
            open_pause = None

    wall_clock_seconds: float | None = None
    elapsed_hms: str | None = None
    if parsed["first_ts"] is not None and parsed["last_ts"] is not None:
        wall_clock_seconds = (parsed["last_ts"] - parsed["first_ts"]).total_seconds()
        elapsed_hms = hms(wall_clock_seconds)
    paused_seconds = sum(
        (p["seconds"] or 0.0) for p in pause_intervals
    )
    active_seconds = (
        wall_clock_seconds - paused_seconds
        if wall_clock_seconds is not None
        else None
    )

    goal_complete_calls = [
        call
        for call in unique_calls
        if call["name"] == "update_goal" and call.get("goal_status") == "complete"
    ]
    goal_complete_lines = [call["line"] for call in goal_complete_calls]

    closure_claims = []
    for call in goal_complete_calls:
        gc_line = call["line"]
        following_message = next(
            (
                e
                for e in parsed["task_complete"]
                if e["line"] > gc_line and e.get("claims_closure")
            ),
            None,
        )
        closure_claims.append(
            {
                "goal_complete_call_line": gc_line,
                "goal_complete_source_file": call["source_file"],
                "goal_complete_source_line": call["source_line"],
                "goal_complete_timestamp_utc": call["timestamp_utc"],
                "goal_complete_timestamp_taipei": call["timestamp_taipei"],
                "closure_message": following_message,
                "activity_after_goal_complete_call": activity_after(gc_line, parsed),
                "activity_after_closure_message": (
                    activity_after(following_message["line"], parsed)
                    if following_message
                    else None
                ),
            }
        )

    turn_phases = []
    for start_event in parsed["task_started"]:
        end_event = next(
            (
                e
                for e in parsed["task_complete"]
                if e["line"] > start_event["line"]
            ),
            None,
        )
        start_dt = parse_ts(start_event["timestamp_utc"])
        if end_event:
            end_dt = parse_ts(end_event["timestamp_utc"])
            end_line = end_event["line"]
        else:
            end_dt = parsed["last_ts"]
            end_line = parsed["raw_lines"] + 1
        phase_calls = [
            c
            for c in unique_calls
            if start_event["line"] < c["line"] < end_line
        ]
        seconds = (
            (end_dt - start_dt).total_seconds()
            if start_dt is not None and end_dt is not None
            else None
        )
        phase_tool_counts = collections.Counter(c["name"] for c in phase_calls)
        phase_category_counts = collections.Counter(c["category"] for c in phase_calls)
        turn_phases.append(
            {
                "phase_index": len(turn_phases) + 1,
                "start_line": start_event["line"],
                "start_source_file": start_event["source_file"],
                "start_source_line": start_event["source_line"],
                "start_timestamp_utc": start_event["timestamp_utc"],
                "start_timestamp_taipei": start_event["timestamp_taipei"],
                "end_line": end_event["line"] if end_event else None,
                "end_source_file": end_event["source_file"] if end_event else None,
                "end_source_line": end_event["source_line"] if end_event else None,
                "end_timestamp_utc": iso_utc(end_dt),
                "end_timestamp_taipei": iso_taipei(end_dt),
                "open_at_snapshot": end_event is None,
                "wall_clock_seconds": round(seconds, 3) if seconds is not None else None,
                "wall_clock_hms": hms(seconds),
                "tool_calls": len(phase_calls),
                "exact_name_counts": dict(sorted(phase_tool_counts.items())),
                "category_counts": dict(sorted(phase_category_counts.items())),
                "task_complete_claims_closure": (
                    bool(end_event.get("claims_closure")) if end_event else False
                ),
                "task_complete_mentions_pause": (
                    bool(end_event.get("mentions_pause")) if end_event else False
                ),
            }
        )

    goal_state_changes = [
        {
            "line": ev["line"],
            "source_file": ev["source_file"],
            "source_line": ev["source_line"],
            "timestamp_utc": ev["timestamp_utc"],
            "timestamp_taipei": ev["timestamp_taipei"],
            "status": ev["status"],
        }
        for ev in parsed["goal_state_events"]
    ]

    notifications = parsed["notifications"]
    verdict_counts = collections.Counter(n.get("verdict", "PARSE_ERROR") for n in notifications)
    blocking_rounds: dict[str, list[str]] = collections.defaultdict(list)
    for note in notifications:
        for round_key, values in note.get("explicit_blocking_ids_by_round", {}).items():
            for value in values:
                if value not in blocking_rounds[round_key]:
                    blocking_rounds[round_key].append(value)

    # Persist the source-line timestamp table only as spot-check anchors, not all lines.
    spot_lines = {1, parsed["raw_lines"]}
    spot_lines.update(c["line"] for c in parsed["compactions"])
    spot_lines.update(e["line"] for e in parsed["task_started"])
    spot_lines.update(e["line"] for e in parsed["task_complete"])
    spot_lines.update(gc_line for gc_line in goal_complete_lines)
    spot_lines.update(ev["line"] for ev in parsed["goal_state_events"])
    spot_lines.update(n["line"] for n in notifications)
    spot_lines.update(m["line"] for m in parsed["assistant_r21_mentions"])
    raw_spot_meta = []
    for line_no in sorted(spot_lines):
        if line_no > parsed["raw_lines"] or line_no not in parsed["line_timestamps"]:
            continue
        ts = parsed["line_timestamps"][line_no]
        source_file, source_line = parsed["line_sources"].get(
            line_no, (None, None)
        )
        raw_spot_meta.append(
            {
                "line": line_no,
                "source_file": source_file,
                "source_line": source_line,
                "timestamp_utc": iso_utc(ts),
                "timestamp_taipei": iso_taipei(ts),
            }
        )

    meta = meta or {}
    out: dict[str, Any] = {
        "session_id": str(meta.get("id") or paths[0].name),
        "role": role,
        "role_zh": role_zh,
        "source_file": str(paths[0]) if len(paths) == 1 else None,
        "source_filename": paths[0].name if len(paths) == 1 else None,
        "source_files": [str(p) for p in paths],
        "source_filenames": [p.name for p in paths],
        "source_segment_count": len(paths),
        "source_meta": {
            "session_id": meta.get("id"),
            "session_id_meta": meta.get("session_id"),
            "cwd": meta.get("cwd"),
            "originator": meta.get("originator"),
            "cli_version": meta.get("cli_version"),
            "source": meta.get("source"),
        },
        "snapshot": {
            "file_bytes_before_read": size_before_total,
            "file_bytes_after_read": size_after_total,
            "file_stable_during_read": size_before_total == size_after_total,
            "file_mib_after_read": round(size_after_total / (1024 * 1024), 3),
            "raw_lines": parsed["raw_lines"],
            "parsed_lines": parsed["parsed_lines"],
            "json_parse_errors": parsed["json_parse_errors"],
            "segments": segment_info,
        },
        "time": {
            "first_timestamp_utc": iso_utc(parsed["first_ts"]),
            "first_timestamp_taipei": iso_taipei(parsed["first_ts"]),
            "last_timestamp_utc": iso_utc(parsed["last_ts"]),
            "last_timestamp_taipei": iso_taipei(parsed["last_ts"]),
            "wall_clock_seconds": round(wall_clock_seconds, 3)
            if wall_clock_seconds is not None
            else None,
            "wall_clock_hms": elapsed_hms,
            "explicit_pause_intervals": pause_intervals,
            "explicit_paused_seconds": round(paused_seconds, 3),
            "active_wall_clock_excluding_explicit_pause_seconds": round(active_seconds, 3)
            if active_seconds is not None
            else None,
            "active_wall_clock_excluding_explicit_pause_hms": hms(active_seconds),
            "max_consecutive_record_gap": parsed["max_gap"],
        },
        "compaction": {
            "count": len(parsed["compactions"]),
            "events": parsed["compactions"],
        },
        "tool_calls": {
            "main_agent_unique_calls": len(unique_calls),
            "raw_response_call_records": parsed["response_call_records_raw"],
            "duplicate_response_call_ids": parsed["duplicate_response_call_ids"],
            "event_item_completed_tool_records": parsed["item_completed_tool_records"],
            "event_item_completed_type_counts": dict(
                sorted(parsed["item_completed_type_counts"].items())
            ),
            "naive_projection_sum": parsed["response_call_records_raw"]
            + parsed["item_completed_tool_records"],
            "deduped_union_across_projections": len(union_ids),
            "projection_only_differences": {
                "response_only_count": len(response_ids - item_ids),
                "item_completed_only_count": len(item_ids - response_ids),
                "item_completed_only_ids": sorted(item_ids - response_ids)[:20],
            },
            "exact_name_counts": dict(sorted(exact_counts.items())),
            "category_counts": dict(sorted(category_counts.items())),
            "category_mapping": TOOL_CATEGORY,
        },
        "spawn": {
            **spawn_summary,
            "internal_guardian_children_inventory_note": (
                "direct child rollout inventory is reported separately in scope; "
                "guardian rollouts are not spawn_agent calls"
            ),
        },
        "goals": {
            "state_events": goal_state_changes,
            "complete_call_count": len(goal_complete_lines),
        },
        "closure_claims": closure_claims,
        "turn_phases": turn_phases,
        "task_boundaries": {
            "task_started": parsed["task_started"],
            "task_complete": parsed["task_complete"],
        },
        "subagent_notifications": {
            "count": len(notifications),
            "verdict_counts": dict(sorted(verdict_counts.items())),
            "explicit_blocking_ids_by_round": {
                key: sorted(values) for key, values in sorted(blocking_rounds.items())
            },
            "notifications": notifications,
        },
        "assistant_r21_mentions": parsed["assistant_r21_mentions"],
        "raw_line_spot_check_anchors": raw_spot_meta,
    }
    return out


def inventory_sessions(root: Path) -> tuple[list[Path], dict[str, Any]]:
    paths = sorted(root.glob("*.jsonl"))
    main_rows: list[dict[str, Any]] = []
    child_rows: list[dict[str, Any]] = []
    metadata_by_path: dict[Path, dict[str, Any] | None] = {}
    for path in paths:
        meta = read_session_meta(path)
        metadata_by_path[path] = meta
        is_main, source_kind, parent = classify_source(meta)
        row = {
            "id": (meta or {}).get("id"),
            "file": path.name,
            "source_kind": source_kind,
            "parent_thread_id": parent,
            "bytes": path.stat().st_size,
            "meta_timestamp": (meta or {}).get("timestamp"),
        }
        if is_main:
            main_rows.append(row)
        else:
            child_rows.append(row)
    child_counts: dict[str, dict[str, Any]] = {}
    for row in child_rows:
        parent = row.get("parent_thread_id")
        if not parent:
            continue
        bucket = child_counts.setdefault(
            parent,
            {"direct_child_rollouts": 0, "thread_spawn_rollouts": 0, "guardian_rollouts": 0},
        )
        bucket["direct_child_rollouts"] += 1
        if row["source_kind"] == "subagent_guardian":
            bucket["guardian_rollouts"] += 1
        else:
            bucket["thread_spawn_rollouts"] += 1
    top_level_groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for row in main_rows:
        if row.get("id"):
            top_level_groups[str(row["id"])].append(row)
    return paths, {
        "total_jsonl_files": len(paths),
        "top_level_sessions": main_rows,
        "top_level_file_count": len(main_rows),
        "top_level_unique_session_count": len(top_level_groups),
        "top_level_count": len(top_level_groups),
        "top_level_groups": [
            {
                "session_id": sid,
                "segment_count": len(rows),
                "files": [row["file"] for row in rows],
            }
            for sid, rows in sorted(top_level_groups.items())
        ],
        "excluded_non_top_level_rollouts": len(child_rows),
        "children_by_parent_id": child_counts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions-root", type=Path, default=DEFAULT_SESSIONS_ROOT)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().with_name("metrics.json"),
    )
    args = parser.parse_args()

    root = args.sessions_root.resolve()
    paths, inventory = inventory_sessions(root)
    by_id: dict[str, list[Path]] = collections.defaultdict(list)
    ordered_rows = sorted(
        (row for row in inventory["top_level_sessions"] if row.get("id")),
        key=lambda row: (str(row.get("meta_timestamp") or ""), str(row.get("file"))),
    )
    for row in ordered_rows:
        by_id[str(row["id"])].append(root / str(row["file"]))
    missing = [sid for sid, _, _ in KEY_SESSIONS if sid not in by_id]
    if missing:
        raise SystemExit(f"Key sessions missing from {root}: {missing}")

    generated_at = datetime.now(timezone.utc)

    role_info = {
        sid: {
            "role": role,
            "role_zh": role_zh,
        }
        for sid, role, role_zh in KEY_SESSIONS
    }
    key_sessions: dict[str, Any] = {}
    for sid, role, role_zh in KEY_SESSIONS:
        session = parse_main_session(by_id[sid], role, role_zh)
        child_inventory = inventory["children_by_parent_id"].get(sid, {})
        session["spawn"]["direct_child_rollout_inventory"] = child_inventory
        key_sessions[role] = session

    key_ids = {sid for sid, _, _ in KEY_SESSIONS}
    inventory["top_level_sessions"] = [
        {
            **row,
            "key_role": role_info.get(row.get("id"), {}).get("role"),
            "key_role_zh": role_info.get(row.get("id"), {}).get("role_zh"),
        }
        for row in inventory["top_level_sessions"]
    ]

    metrics = {
        "schema_version": "1.0",
        "generated_at_utc": iso_utc(generated_at),
        "generated_at_taipei": iso_taipei(generated_at),
        "snapshot_note": (
            "Active threads can append while this script runs. Each session records "
            "bytes before/after its own read; the current parent and active R21 thread "
            "are lower bounds at snapshot time."
        ),
        "sessions_root": str(root),
        "formulas": FORMULAS,
        "method_notes": [
            "Only top-level session JSONL files (session_meta.source not a subagent object) are counted as main agents.",
            "Tool calls are counted from response_item function_call, custom_tool_call, and web_search_call records, deduplicated by call_id/id.",
            "event_msg item_completed tool-like items are a second projection and are not added to the canonical count; naive_projection_sum demonstrates the overcount.",
            "Subagent notifications embedded as user messages are evidence, not main-agent tool calls.",
            "A task_complete or long gap is not treated as active work; explicit paused goal intervals are subtracted from wall clock, while wait_agent/tool wait/tool execution time remains in active wall clock because JSONL timestamps do not expose a reliable idle signal.",
            "Tool counts for the active 20:18 parent and active R21 thread are lower bounds and may change after the recorded snapshot.",
        ],
        "scope_inventory": inventory,
        "key_session_id_list": [sid for sid, _, _ in KEY_SESSIONS],
        "key_session_count": len(key_ids),
        "sessions": key_sessions,
        "cross_session_summary": [
            {
                "session_id": session["session_id"],
                "role": session["role"],
                "role_zh": session["role_zh"],
                "first_timestamp_taipei": session["time"]["first_timestamp_taipei"],
                "last_timestamp_taipei": session["time"]["last_timestamp_taipei"],
                "wall_clock_hms": session["time"]["wall_clock_hms"],
                "active_wall_clock_excluding_explicit_pause_hms": session["time"][
                    "active_wall_clock_excluding_explicit_pause_hms"
                ],
                "file_mib": session["snapshot"]["file_mib_after_read"],
                "raw_lines": session["snapshot"]["raw_lines"],
                "main_agent_tool_calls": session["tool_calls"]["main_agent_unique_calls"],
                "compaction_count": session["compaction"]["count"],
                "spawn_agent_calls": session["spawn"]["spawn_agent_calls"],
                "spawn_agent_successful": session["spawn"][
                    "spawn_agent_successful_ids"
                ],
                "spawn_agent_failed": session["spawn"]["spawn_agent_failed"],
                "tool_category_counts": session["tool_calls"]["category_counts"],
                "closure_claim_count": len(session["closure_claims"]),
            }
            for session in key_sessions.values()
        ],
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {args.output}")
    for row in metrics["cross_session_summary"]:
        print(
            f"{row['role']}: calls={row['main_agent_tool_calls']} "
            f"wall={row['wall_clock_hms']} file={row['file_mib']}MiB "
            f"compact={row['compaction_count']} spawn_ok={row['spawn_agent_successful']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
