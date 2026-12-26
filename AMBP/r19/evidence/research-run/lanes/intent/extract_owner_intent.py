#!/usr/bin/env python3
"""Extract redacted, traceable Owner-authored user messages for AMBP r16 T02.

Read-only against the two source rollout JSONL files. Writes only
``owner_intent_anchors.json`` in this script's directory.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LANE_DIR = Path(__file__).resolve().parent
OUT_FILE = LANE_DIR / "owner_intent_anchors.json"

SOURCES = [
    {
        "label": "previous_remediation_session",
        "id_prefix": "O-PREV",
        "session_id": "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3",
        "path": Path(
            r"C:\Users\user\.codex\sessions\2026\12\24"
            r"\rollout-2026-12-24T09-09-27-01a2a598-8c8b-7962-a368-3ea4ab0cd0a3.jsonl"
        ),
    },
    {
        "label": "current_r16_session",
        "id_prefix": "O-CUR",
        "session_id": "01a2a774-4b45-7ec1-a860-ef85989263eb",
        "path": Path(
            r"C:\Users\user\.codex\sessions\2026\12\24"
            r"\rollout-2026-12-24T17-49-06-01a2a774-4b45-7ec1-a860-ef85989263eb.jsonl"
        ),
    },
]

R15_SOURCES = Path(
    r"C:\Projects\Agent_Workspace\AES_Workspace\research"
    r"\aes-inner-chain-remediation-plan-2026-12-24\handoff\ambp-r15\sources.json"
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stable_read(path: Path) -> bytes:
    """Read a file whose parent session may still be appending."""
    last_error: Exception | None = None
    for _ in range(8):
        try:
            before = path.stat()
            data = path.read_bytes()
            after = path.stat()
            if (
                before.st_size == after.st_size
                and before.st_mtime_ns == after.st_mtime_ns
                and len(data) == after.st_size
            ):
                return data
        except OSError as exc:  # pragma: no cover - operational guard
            last_error = exc
        time.sleep(0.25)
    raise RuntimeError(f"could not obtain a stable snapshot of {path.name}: {last_error}")


# Generic patterns only: no source credential path or value is embedded here.
REDACTION_RULES: list[tuple[str, re.Pattern[str], str]] = [
    (
        "windows_credential_file_path",
        re.compile(
            r"(?i)[A-Za-z]:[\\/](?:[^\\/\r\n「」\"'<>]+[\\/])*?"
            r"(?:API\s+KEY|credentials?|secrets?|\.aws|\.ssh)"
            r"(?:[\\/][^\\/\r\n「」\"'<>]+)+"
        ),
        "<REDACTED_CREDENTIAL_FILE_PATH>",
    ),
    (
        "posix_credential_file_path",
        re.compile(
            r"(?i)/(?:[^\s\r\n\"'<>]+/)*(?:\.aws/credentials|\.ssh/id_[A-Za-z0-9_]+"
            r"|api[_-]?key[^/\s]*\.(?:txt|json|key|pem))"
        ),
        "<REDACTED_CREDENTIAL_FILE_PATH>",
    ),
    (
        "private_key_block",
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
            re.DOTALL,
        ),
        "<REDACTED_PRIVATE_KEY>",
    ),
    (
        "api_key_like_token",
        re.compile(
            r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{12,}"
            r"|gh[pousr]_[A-Za-z0-9]{12,}"
            r"|github_pat_[A-Za-z0-9_]{12,}"
            r"|AKIA[0-9A-Z]{16}"
            r"|AIza[0-9A-Za-z_-]{20,})\b"
        ),
        "<REDACTED_SECRET>",
    ),
    (
        "bearer_token",
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{10,}"),
        "Bearer <REDACTED_SECRET>",
    ),
    (
        "secret_key_value",
        re.compile(
            r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|token|password"
            r"|passwd|secret|credential|pat)\b(\s*[:=]\s*[\"']?)"
            r"([^\s\"'<>」\r\n,;]{6,})"
        ),
        r"\1\2<REDACTED_SECRET>",
    ),
]


def redact_text(raw: str) -> tuple[str, list[dict[str, Any]]]:
    text = raw
    applied: list[dict[str, Any]] = []
    for rule_name, pattern, replacement in REDACTION_RULES:
        text, count = pattern.subn(replacement, text)
        if count:
            placeholder = (
                replacement
                if replacement.startswith("<")
                else "<REDACTED_SECRET>"
            )
            applied.append(
                {
                    "rule": rule_name,
                    "replacement": placeholder,
                    "occurrences": count,
                }
            )
    return text, applied


def classify_user_role_message(text: str) -> tuple[str, str]:
    """Return (classification, reason). Only 'owner' is included in anchors."""
    if not text.strip():
        return "empty", "empty user-role payload"
    stripped = text.lstrip()
    head = stripped[:800]
    if stripped.startswith("<environment_context>") or head.startswith(
        "<environment_context>"
    ):
        return "environment_context", "synthetic environment context injection"
    if stripped.startswith("<subagent_notification>"):
        return "subagent_notification", "agent/subagent completion or status notification"
    if (
        re.match(r"(?im)^\s*#+\s*AGENTS\.md\b", head)
        or stripped.startswith("<user_instructions>")
        or "AGENTS.md instructions" in head
    ):
        return "agents_instructions", "injected AGENTS.md/user instructions block"
    if (
        "The following is the Codex agent history" in text
        or re.search(r"(?im)^\s*(?:#+\s*)?approval[- ]review\b", head)
        or "approval-review transcript" in text.lower()
    ):
        return "approval_review_or_agent_history", "approval-review/agent-history transcript"
    return "owner", "non-synthetic user task/objective message"


def extract_text(payload: dict[str, Any]) -> str:
    content = payload.get("content")
    if not isinstance(content, list):
        return ""
    return "".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "input_text"
    )


def analyze_source(source: dict[str, Any], captured_at: str) -> dict[str, Any]:
    path: Path = source["path"]
    data = stable_read(path)
    rollout_sha = sha256_bytes(data)
    raw_lines = data.split(b"\n")
    if raw_lines and raw_lines[-1] == b"":
        raw_lines = raw_lines[:-1]

    first_record_ts = None
    session_meta_ts = None
    role_user_candidates: list[dict[str, Any]] = []
    anchor_index = 0

    for line_no, raw_line in enumerate(raw_lines, 1):
        try:
            record = json.loads(raw_line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"invalid JSONL at {path.name}:{line_no}: {exc}") from exc

        if first_record_ts is None:
            first_record_ts = record.get("timestamp")
        if record.get("type") == "session_meta":
            payload = record.get("payload") or {}
            session_meta_ts = payload.get("timestamp") or record.get("timestamp")

        payload = record.get("payload") or {}
        if not (
            record.get("type") == "response_item"
            and payload.get("type") == "message"
            and payload.get("role") == "user"
        ):
            continue

        raw_text = extract_text(payload)
        raw_bytes = raw_text.encode("utf-8")
        line_sha = sha256_bytes(raw_line)
        classification, reason = classify_user_role_message(raw_text)
        base = {
            "line_no": line_no,
            "ordinal": record.get("ordinal"),
            "timestamp_utc": record.get("timestamp"),
            "classification": classification,
            "reason": reason,
            "source_raw_text_bytes": len(raw_bytes),
            "source_raw_text_sha256": sha256_bytes(raw_bytes),
            "source_line_sha256": line_sha,
        }
        role_user_candidates.append(base)

        if classification != "owner":
            continue

        anchor_index += 1
        redacted_text, redaction_rules = redact_text(raw_text)
        anchor_id = f"{source['id_prefix']}-{anchor_index:02d}"
        locator = (
            f"session:{source['session_id']}/{record.get('timestamp')}"
            f"/line:{line_no}"
        )
        evidence_ref = (
            f"file:{path.as_posix()}#L{line_no};ordinal={record.get('ordinal')};"
            f"json_path=response_item.payload.content[0].text;"
            f"line_sha256={line_sha};rollout_sha256={rollout_sha}"
        )
        anchor = {
            "anchor_id": anchor_id,
            "session_id": source["session_id"],
            "rollout_file_name": path.name,
            "rollout_file_sha256": rollout_sha,
            "line_no": line_no,
            "ordinal": record.get("ordinal"),
            "timestamp_utc": record.get("timestamp"),
            "speaker": "Owner",
            "role": "explicit",
            "verbatim_text": redacted_text,
            "redacted_text_sha256": sha256_bytes(redacted_text.encode("utf-8")),
            "source_raw_text_sha256": sha256_bytes(raw_bytes),
            "source_raw_text_bytes": len(raw_bytes),
            "locator": locator,
            "redaction_applied": bool(redaction_rules),
            "redactions": redaction_rules,
            "source_evidence_ref": evidence_ref,
            "source_line_sha256": line_sha,
            "source_json_path": "response_item.payload.content[0].text",
        }
        source.setdefault("_anchors", []).append(anchor)

    excluded = [
        item for item in role_user_candidates if item["classification"] != "owner"
    ]
    breakdown = dict(sorted(Counter(x["classification"] for x in excluded).items()))
    anchors = source.pop("_anchors", [])
    return {
        "rollout_metadata": {
            "label": source["label"],
            "session_id": source["session_id"],
            "rollout_file_name": path.name,
            "rollout_source_path": path.as_posix(),
            "rollout_file_sha256": rollout_sha,
            "rollout_file_bytes": len(data),
            "rollout_file_lines": len(raw_lines),
            "first_record_timestamp_utc": first_record_ts,
            "session_meta_timestamp_utc": session_meta_ts,
            "snapshot_captured_at_utc": captured_at,
            "role_user_message_total": len(role_user_candidates),
            "owner_authored_user_message_count": len(anchors),
            "extracted_owner_message_count": len(anchors),
            "excluded_non_owner_user_role_count": len(excluded),
            "excluded_breakdown": breakdown,
            "excluded_user_role_messages": excluded,
        },
        "anchors": anchors,
    }


def verify_r15_o_r15_against_anchors(anchors: list[dict[str, Any]]) -> dict[str, Any]:
    r15_turns = []
    if R15_SOURCES.is_file():
        r15_doc = json.loads(R15_SOURCES.read_text(encoding="utf-8"))
        for turn in r15_doc.get("turns", []):
            if turn.get("id") in {"O-R15-01", "O-R15-02", "O-R15-03"}:
                r15_turns.append(turn)
    combined_owner_text = "\n".join(a["verbatim_text"] for a in anchors)
    found_as_exact_owner = [
        turn.get("id")
        for turn in r15_turns
        if turn.get("text") and turn["text"] in combined_owner_text
    ]
    return {
        "r15_sources_ref": R15_SOURCES.as_posix(),
        "r15_turns_found": [t.get("id") for t in r15_turns],
        "r15_turns_labeled_in_r15": [
            {
                "id": t.get("id"),
                "speaker": t.get("speaker"),
                "role": t.get("role"),
            }
            for t in r15_turns
        ],
        "r15_text_exactly_present_in_any_owner_anchor": bool(found_as_exact_owner),
        "matched_owner_anchor_ids_if_any": found_as_exact_owner,
        "origin_evidence": {
            "rollout_file_name": (
                "rollout-2026-12-24T09-09-27-"
                "01a2a598-8c8b-7962-a368-3ea4ab0cd0a3.jsonl"
            ),
            "line_no": 2486,
            "ordinal": 2485,
            "timestamp_utc": "2026-12-24T03:18:45.298Z",
            "record_type": "response_item",
            "payload_type": "function_call",
            "tool_name": "spawn_agent",
            "classification": "agent-authored_subagent_task_prompt",
        },
    }


def main() -> int:
    captured_at = utc_now()
    all_source_meta: list[dict[str, Any]] = []
    all_anchors: list[dict[str, Any]] = []
    for source in SOURCES:
        result = analyze_source(source, captured_at)
        all_source_meta.append(result["rollout_metadata"])
        all_anchors.extend(result["anchors"])

    excluded_breakdown: Counter[str] = Counter()
    for meta in all_source_meta:
        excluded_breakdown.update(meta["excluded_breakdown"])

    body = {
        "schema_version": "owner-intent-anchors-v1",
        "lane": "intent",
        "task_id": "T02",
        "generated_at_utc": captured_at,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "scope_note": (
            "Source rollouts are read-only. This extraction certifies only what is "
            "present in Owner-authored role=user response_item messages in the two "
            "named sessions. Analyst summaries live in report.md and are not Owner quotes."
        ),
        "filter_rules": [
            "Include only JSONL records with type=response_item, payload.type=message, payload.role=user.",
            "Extract text from response_item.payload.content[type=input_text] blocks in order.",
            "Exclude synthetic environment_context injections.",
            "Exclude subagent_notification records (agent/subagent completion or status notifications).",
            "Exclude injected AGENTS.md/user instruction blocks.",
            "Exclude approval-review or agent-history transcripts.",
            "Exclude empty user-role payloads.",
            "Do not classify assistant, developer, system, tool, or function_call records as Owner messages.",
        ],
        "redaction_policy": {
            "applies_to": "verbatim_text only; raw hashes/byte counts are computed before redaction",
            "credential_file_path_placeholder": "<REDACTED_CREDENTIAL_FILE_PATH>",
            "secret_value_placeholder": "<REDACTED_SECRET>",
            "private_key_placeholder": "<REDACTED_PRIVATE_KEY>",
            "rules": [name for name, _, _ in REDACTION_RULES],
            "no_credential_values_or_original_credential_paths_are_stored": True,
        },
        "field_definitions": {
            "verbatim_text": (
                "Decoded response_item user text after documented redaction; "
                "not the raw secret-bearing transcript if redaction_applied=true."
            ),
            "redacted_text_sha256": "SHA-256 of verbatim_text UTF-8 bytes as stored.",
            "source_raw_text_sha256": "SHA-256 of pre-redaction decoded text UTF-8 bytes.",
            "source_raw_text_bytes": "UTF-8 byte length of pre-redaction decoded text.",
            "locator": "session:<session_id>/<timestamp_utc>/line:<1-based JSONL line_no>.",
            "source_evidence_ref": (
                "Pinned rollout file + line + ordinal + JSON path + line SHA-256 "
                "+ rollout snapshot SHA-256."
            ),
        },
        "source_rollouts": all_source_meta,
        "aggregate_counts": {
            "source_rollout_count": len(all_source_meta),
            "role_user_message_total": sum(
                m["role_user_message_total"] for m in all_source_meta
            ),
            "total_owner_authored_user_messages": sum(
                m["owner_authored_user_message_count"] for m in all_source_meta
            ),
            "extracted_owner_message_count": len(all_anchors),
            "excluded_non_owner_user_role_message_total": sum(
                m["excluded_non_owner_user_role_count"] for m in all_source_meta
            ),
            "excluded_non_owner_breakdown": dict(sorted(excluded_breakdown.items())),
        },
        "owner_intent_anchors": all_anchors,
        "r15_synthetic_owner_marker_check": verify_r15_o_r15_against_anchors(all_anchors),
    }

    serialized = json.dumps(body, ensure_ascii=False, indent=2) + "\n"

    # Guard against leaking credential-shaped paths or tokens into output.
    for rule_name, pattern, _ in REDACTION_RULES:
        if pattern.search(serialized):
            if rule_name == "secret_key_value":
                continue
            raise SystemExit(f"refusing to write: output matched redaction rule {rule_name}")
    tmp_file = LANE_DIR / ".owner_intent_anchors.json.tmp"
    tmp_file.write_text(serialized, encoding="utf-8", newline="\n")
    tmp_file.replace(OUT_FILE)

    print(
        json.dumps(
            {
                "ok": True,
                "output": str(OUT_FILE),
                "output_sha256": sha256_bytes(OUT_FILE.read_bytes()),
                "generated_at_utc": captured_at,
                "aggregate_counts": body["aggregate_counts"],
                "source_snapshots": [
                    {
                        "label": m["label"],
                        "rollout_file_name": m["rollout_file_name"],
                        "rollout_file_sha256": m["rollout_file_sha256"],
                        "bytes": m["rollout_file_bytes"],
                        "lines": m["rollout_file_lines"],
                        "owner_count": m["owner_authored_user_message_count"],
                    }
                    for m in all_source_meta
                ],
                "anchors": [
                    {
                        "anchor_id": a["anchor_id"],
                        "line_no": a["line_no"],
                        "ordinal": a["ordinal"],
                        "timestamp_utc": a["timestamp_utc"],
                        "redaction_applied": a["redaction_applied"],
                        "redacted_rules": [r["rule"] for r in a["redactions"]],
                    }
                    for a in all_anchors
                ],
                "r15_marker_check": body["r15_synthetic_owner_marker_check"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
