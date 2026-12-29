"""Single goal-to-deliverable facade with real host rollout capture."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
import base64
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING, REVISION
from .effect_policy import normalize_effect_target_scope
from .policy_defaults import (G0_CALIBRATED_HARD_CAPS, G0_CALIBRATED_META,
                              PEV3_CALIBRATED_HARD_CAPS, PEV3_CALIBRATED_META,
                              budget_exceeded)

RUN_KIND = "AES_R23_GOAL_RUN_V2"
EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache",
                 "node_modules", ".venv"}
CUSTODY_CONFIG_PATH = Path(r"C:\ProgramData\AES\rollout-custody\custody-config.json")
CUSTODY_PIN_PATH = Path(r"C:\ProgramData\AES\gate\custody-pin.json")
RUN_ID_RE = re.compile(r"^run-\d{8}T\d{6}Z-[0-9a-f]{8}$")


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_pinned_custody_config() -> tuple[dict[str, Any] | None, str | None, list[str]]:
    errors: list[str] = []
    try:
        raw = CUSTODY_CONFIG_PATH.read_bytes()
    except Exception:  # noqa: BLE001
        return None, None, ["CUSTODY_CONFIG_UNREADABLE"]
    cfg_sha = hashlib.sha256(raw).hexdigest()
    try:
        pin = json.loads(CUSTODY_PIN_PATH.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None, None, ["CUSTODY_PIN_UNREADABLE"]
    if not isinstance(pin, dict) or pin.get("kind") != "AES_R23_CUSTODY_PIN":
        return None, None, ["CUSTODY_PIN_KIND_INVALID"]
    if pin.get("custody_config_sha256") != cfg_sha:
        return None, cfg_sha, ["CUSTODY_CONFIG_PIN_MISMATCH"]
    try:
        cfg = json.loads(raw)
    except Exception:  # noqa: BLE001
        return None, cfg_sha, ["CUSTODY_CONFIG_INVALID_JSON"]
    if not isinstance(cfg, dict) or cfg.get("kind") != "AES_R23_CUSTODY_CONFIG":
        errors.append("CUSTODY_CONFIG_KIND_INVALID")
    if cfg.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CUSTODY_CONFIG_CLAIM_CEILING_INVALID")
    base = str(cfg.get("custody_base") or "")
    if not base or not Path(base).is_absolute():
        errors.append("CUSTODY_BASE_INVALID")
    main_sids = cfg.get("main_sids") or ([cfg.get("main_sid")] if cfg.get("main_sid") else [])
    main_sids = [str(x) for x in main_sids if str(x).startswith("S-")]
    if not main_sids:
        errors.append("CUSTODY_MAIN_SIDS_MISSING")
    if not str(cfg.get("codex_exe_sha256") or ""):
        errors.append("CUSTODY_CODEX_PIN_MISSING")
    if pin.get("codex_exe_sha256") and pin.get("codex_exe_sha256") != cfg.get("codex_exe_sha256"):
        errors.append("CUSTODY_CODEX_PIN_MISMATCH")
    return cfg, cfg_sha, errors


def _is_reparse_point(path: Path) -> bool:
    try:
        st = path.lstat()
        if path.is_symlink():
            return True
        return bool(getattr(st, "st_file_attributes", 0) & 0x400)
    except OSError:
        return False


def _safe_ref(root: Path, ref: Any, label: str, errors: list[str]) -> Path:
    if (not isinstance(ref, str) or not ref.strip()
            or Path(ref).is_absolute() or ref.startswith(("/", "\\"))
            or ".." in Path(ref).parts):
        errors.append(f"{label}_REF_UNSAFE")
        return root / "__unsafe_ref__"
    cand = (root / ref).resolve()
    try:
        cand.relative_to(root.resolve())
    except ValueError:
        errors.append(f"{label}_REF_ESCAPES_ROOT")
        return root / "__unsafe_ref__"
    return cand


def _protected_acl_errors(paths: list[Path], main_sids: set[str],
                          allowed_owner_sids: set[str] | None = None) -> list[str]:
    from .review_gate import (PROTECTED_OWNER_SIDS, inspect_windows_acl,  # noqa: PLC0415
                              protected_path_violations)
    keys = list(dict.fromkeys(str(Path(p)) for p in paths))
    if not main_sids:
        return ["CUSTODY_MAIN_SIDS_MISSING"]
    reports = inspect_windows_acl(keys)
    owners = set(allowed_owner_sids or PROTECTED_OWNER_SIDS)
    errors: list[str] = []
    for key in keys:
        violations = protected_path_violations(
            reports.get(key), main_sids, allowed_owner_sids=owners)
        if violations:
            errors.append(
                f"PROTECTED_CUSTODY_ACL_VIOLATION:{Path(key).name}:{violations[0]}")
    return errors


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def snapshot_workspace(root: str | Path, *, exclude: Path | None = None) -> dict[str, dict]:
    base = Path(root).resolve()
    ex = exclude.resolve() if exclude is not None else None
    out: dict[str, dict] = {}
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in p.parts):
            continue
        if ex is not None:
            try:
                p.relative_to(ex)
                continue
            except ValueError:
                pass
        rel = p.relative_to(base).as_posix()
        out[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    return out


def diff_snapshots(before: dict[str, dict], after: dict[str, dict]) -> dict[str, Any]:
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in set(before) & set(after)
                     if before[k]["sha256"] != after[k]["sha256"])
    return {
        "added": added,
        "changed": changed,
        "removed": removed,
        "changed_count": len(added) + len(changed) + len(removed),
        "after": after,
    }


def load_goal(goal: str) -> str:
    text = str(goal or "").strip()
    if text.startswith("@"):
        p = Path(text[1:])
        return p.read_text(encoding="utf-8", errors="replace").strip()
    return text


def normalize_oracle(oracle: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(oracle, dict):
        raise ValueError("ORACLE_NOT_OBJECT")
    raw = oracle.get("expected_files")
    files: dict[str, dict[str, Any]] = {}
    if isinstance(raw, dict):
        for rel, spec in raw.items():
            if isinstance(spec, str):
                files[str(rel)] = {"sha256": spec}
            elif isinstance(spec, dict):
                files[str(rel)] = dict(spec)
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict) and item.get("path"):
                files[str(item["path"])] = dict(item)
    elif oracle.get("artifact_path") and oracle.get("sha256"):
        files[str(oracle["artifact_path"])] = {
            "sha256": oracle["sha256"],
            **({"bytes": oracle["bytes"]} if "bytes" in oracle else {}),
        }
    if not files:
        raise ValueError("ORACLE_EXPECTED_FILES_MISSING")
    normalized: dict[str, dict[str, Any]] = {}
    for rel, spec in files.items():
        norm = rel.replace("\\", "/")
        if norm.startswith("/") or ".." in norm.split("/") or ":" in norm:
            raise ValueError(f"ORACLE_PATH_UNSAFE:{rel}")
        digest = str(spec.get("sha256") or "").lower()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"ORACLE_SHA256_INVALID:{rel}")
        row = {"sha256": digest}
        if isinstance(spec.get("bytes"), int):
            row["bytes"] = spec["bytes"]
        if isinstance(spec.get("content"), str):
            row["content_sha256"] = sha256_bytes(spec["content"].encode("utf-8"))
        normalized[norm] = row
    return {
        "schema_version": 1,
        "kind": "AES_R23_DISPOSABLE_ORACLE",
        "goal": str(oracle.get("goal") or ""),
        "expected_files": normalized,
    }


def _codex_home() -> Path:
    env = os.environ.get("CODEX_HOME")
    if env:
        return Path(env)
    if os.environ.get("USERPROFILE"):
        return Path(os.environ["USERPROFILE"]) / ".codex"
    return Path.home() / ".codex"


def _find_codex_wrapper() -> list[str] | None:
    override = os.environ.get("AES_CODEX_EXEC_CMD")
    if override:
        return [override]
    path = shutil.which("codex")
    if not path:
        return None
    p = Path(path)
    if p.suffix.lower() == ".ps1":
        return ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                "-File", str(p)]
    if p.suffix.lower() in (".cmd", ".bat"):
        return [os.environ.get("COMSPEC", "cmd.exe"), "/c", str(p)]
    return [str(p)]


def _parse_event_stream(text: str) -> dict[str, Any]:
    events = []
    thread_id = None
    session_id = None
    model = None
    tool_calls = 0
    commands = 0
    usage = {}
    seen_tool_items: set[str] = set()
    tool_item_types = {
        "command_execution", "CommandExecution", "mcp_tool_call",
        "file_change", "FileChange", "collab_tool_call", "web_search_call",
    }
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        events.append(obj)
        for key in ("thread_id", "session_id"):
            val = obj.get(key)
            if isinstance(val, str) and val:
                if key == "thread_id":
                    thread_id = thread_id or val
                else:
                    session_id = session_id or val
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        for key in ("thread_id", "session_id"):
            val = payload.get(key)
            if isinstance(val, str) and val:
                if key == "thread_id":
                    thread_id = thread_id or val
                else:
                    session_id = session_id or val
        if isinstance(obj.get("model"), str):
            model = obj["model"]
        if isinstance(payload.get("model"), str):
            model = payload["model"]
        if isinstance(obj.get("usage"), dict):
            usage = obj["usage"]
        if isinstance(payload.get("usage"), dict):
            usage = payload["usage"]
        # Count only completed item events (started+completed would double).
        if str(obj.get("type")) == "item.completed" \
                and isinstance(obj.get("item"), dict):
            item = obj["item"]
            item_id = str(item.get("id") or "")
            if item_id and item_id in seen_tool_items:
                continue
            itype = str(item.get("type") or "")
            if itype in tool_item_types or "command" in itype.lower() \
                    or "tool" in itype.lower() or "file_change" in itype.lower():
                if item_id:
                    seen_tool_items.add(item_id)
                tool_calls += 1
                if "command" in itype.lower():
                    commands += 1
    return {
        "event_count": len(events),
        "event_types": sorted({str(e.get("type")) for e in events}),
        "thread_id": thread_id,
        "session_id": session_id,
        "model": model,
        "tool_calls": tool_calls,
        "commands": commands,
        "usage": usage,
    }


def _find_rollout(*, started_at: float, thread_id: str | None,
                  session_id: str | None, workspace: Path) -> Path | None:
    root = _codex_home() / "sessions"
    if not root.is_dir():
        return None
    candidates = sorted(root.rglob("*.jsonl"),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    def _meta(path: Path) -> dict[str, Any]:
        try:
            with path.open("r", encoding="utf-8", errors="replace") as fh:
                for _ in range(8):
                    line = fh.readline()
                    if not line:
                        break
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    if obj.get("type") == "session_meta" \
                            and isinstance(obj.get("payload"), dict):
                        return obj["payload"]
        except OSError:
            pass
        return {}

    def _is_reviewer_subthread(meta: dict[str, Any]) -> bool:
        source = meta.get("source")
        return (meta.get("thread_source") in ("guardian_review", "subagent")
                or (isinstance(source, dict) and "subagent" in source))

    # Strict first pass: the main exec rollout's own session_meta id must be
    # the thread id reported by `codex exec --json`.  A guardian/reviewer
    # sub-thread can share the parent's session_id, so substring matching or
    # session_id-only matching would select the wrong rollout.
    for p in candidates:
        meta = _meta(p)
        if not meta or _is_reviewer_subthread(meta):
            continue
        if thread_id and meta.get("id") == thread_id:
            return p
        if not thread_id and session_id and meta.get("session_id") == session_id:
            return p
    # Second pass: same cwd, no explicit id available, still excluding
    # reviewer/subagent rollouts.
    ws_text = str(workspace.resolve()).replace("\\\\", "\\").casefold()
    for p in candidates:
        try:
            if p.stat().st_mtime < started_at - 20:
                continue
        except OSError:
            continue
        meta = _meta(p)
        if not meta or _is_reviewer_subthread(meta):
            continue
        cwd = str(meta.get("cwd") or "").replace("\\\\", "\\").casefold()
        if cwd == ws_text and (not thread_id
                               or meta.get("id") == thread_id):
            return p
    return None


def _extract_rollout(path: Path) -> dict[str, Any]:
    rows = []
    model = None
    effort = None
    thread_id = None
    session_id = None
    session_meta = None
    thread_source = None
    rollout_source = None
    is_reviewer_subthread = False
    tool_count = 0
    command_count = 0
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        rows.append(obj)
        typ = obj.get("type")
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}
        if typ == "session_meta":
            session_meta = payload
            thread_id = payload.get("id") or thread_id
            session_id = payload.get("session_id") or session_id
            thread_source = payload.get("thread_source")
            raw_source = payload.get("source")
            rollout_source = (raw_source.get("subagent")
                              if isinstance(raw_source, dict)
                              and isinstance(raw_source.get("subagent"), dict)
                              else raw_source)
            is_reviewer_subthread = bool(
                thread_source in ("guardian_review", "subagent")
                or (isinstance(raw_source, dict) and "subagent" in raw_source)
            )
        if typ == "event_msg" and payload.get("type") == "thread_settings_applied":
            settings = payload.get("thread_settings") or {}
            model = settings.get("model") or model
            effort = (settings.get("model_reasoning_effort")
                      or settings.get("effort") or effort)
            thread_id = payload.get("thread_id") or thread_id
        if typ == "event_msg" and payload.get("type") == "item_completed":
            item = payload.get("item") or {}
            if str(item.get("type", "")).lower().startswith("command"):
                command_count += 1
        if typ == "response_item" and payload.get("type") in (
                "function_call", "custom_tool_call"):
            tool_count += 1
    return {
        "path": path.as_posix(),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "session_meta": session_meta,
        "thread_source": thread_source,
        "rollout_source": rollout_source,
        "is_reviewer_subthread": is_reviewer_subthread,
        "thread_id": thread_id,
        "session_id": session_id,
        "model": model,
        "effort": effort,
        "tool_calls": tool_count,
        "commands": command_count,
        "record_count": len(rows),
        "has_native_session_meta": isinstance(session_meta, dict)
        and bool(session_meta.get("id")),
    }


def _path_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def verify_rollout_custody(
    rollout_path: str | Path,
    protected_root: str | Path,
    *,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Verify a rollout file is stored in a Main-unwritable protected tree."""
    from .review_gate import acl_receipt, path_main_writable

    p = Path(rollout_path).resolve()
    root = Path(protected_root).resolve()
    inside = _path_inside(p, root)
    sha = sha256_file(p) if p.is_file() else None
    file_acl = acl_receipt(p)
    root_acl = acl_receipt(root)
    parent_acl = acl_receipt(p.parent)
    main_writable = path_main_writable(p) if p.exists() else True
    parent_writable = path_main_writable(p.parent) if p.parent.exists() else True
    root_writable = path_main_writable(root) if root.exists() else True
    profile = Path.home().resolve()
    codex_home = _codex_home().resolve()
    in_main_profile = _path_inside(p, profile) or _path_inside(p, codex_home)
    errors: list[str] = []
    if not p.is_file():
        errors.append("ROLLOUT_CUSTODY_FILE_MISSING")
    if not inside:
        errors.append("ROLLOUT_CUSTODY_NOT_IN_PROTECTED_ROOT")
    if in_main_profile:
        errors.append("ROLLOUT_CUSTODY_IN_MAIN_PROFILE")
    if expected_sha256 is not None and sha != expected_sha256:
        errors.append("ROLLOUT_CUSTODY_HASH_MISMATCH")
    if main_writable or parent_writable or root_writable:
        errors.append("ROLLOUT_CUSTODY_MAIN_WRITABLE")
    if not file_acl.get("acl_readable") or not root_acl.get("acl_readable"):
        errors.append("ROLLOUT_CUSTODY_ACL_UNREADABLE")
    return {
        "schema_version": 1,
        "kind": "AES_R23_ROLLOUT_CUSTODY",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "protected_root": root.as_posix(),
        "frozen_path": p.as_posix(),
        "sha256": sha,
        "bytes": p.stat().st_size if p.is_file() else None,
        "inside_protected_root": inside,
        "in_main_profile_or_codex_home": in_main_profile,
        "main_writable": main_writable,
        "parent_main_writable": parent_writable,
        "root_main_writable": root_writable,
        "acl": file_acl,
        "parent_acl": parent_acl,
        "root_acl": root_acl,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def verify_oracle_custody(
    oracle_path: str | Path,
    protected_root: str | Path,
    *,
    expected_sha256: str | None = None,
    expected_oracle_digest: str | None = None,
) -> dict[str, Any]:
    """Verify the frozen oracle lives in a Main-unwritable protected tree."""
    from .review_gate import acl_receipt, path_main_writable

    p = Path(oracle_path).resolve()
    root = Path(protected_root).resolve()
    inside = _path_inside(p, root)
    sha = sha256_file(p) if p.is_file() else None
    oracle_digest = None
    normalized_ok = False
    if p.is_file():
        try:
            raw = json.loads(p.read_text(encoding="utf-8-sig"))
            norm = normalize_oracle(raw)
            norm["goal"] = norm.get("goal") or str(raw.get("goal") or "")
            oracle_digest = canonical_digest({
                "goal": norm["goal"],
                "expected_files": norm["expected_files"],
            })
            normalized_ok = True
        except Exception:  # noqa: BLE001
            normalized_ok = False
    file_acl = acl_receipt(p)
    root_acl = acl_receipt(root)
    parent_acl = acl_receipt(p.parent)
    main_writable = path_main_writable(p) if p.exists() else True
    root_writable = path_main_writable(root) if root.exists() else True
    errors: list[str] = []
    if not p.is_file():
        errors.append("ORACLE_CUSTODY_FILE_MISSING")
    if not inside:
        errors.append("ORACLE_CUSTODY_NOT_IN_PROTECTED_ROOT")
    if expected_sha256 is not None and sha != expected_sha256:
        errors.append("ORACLE_CUSTODY_HASH_MISMATCH")
    if not normalized_ok:
        errors.append("ORACLE_CUSTODY_INVALID")
    elif expected_oracle_digest is not None and oracle_digest != expected_oracle_digest:
        errors.append("ORACLE_CUSTODY_DIGEST_MISMATCH")
    if main_writable or root_writable:
        errors.append("ORACLE_CUSTODY_MAIN_WRITABLE")
    if not file_acl.get("acl_readable") or not root_acl.get("acl_readable"):
        errors.append("ORACLE_CUSTODY_ACL_UNREADABLE")
    return {
        "schema_version": 1,
        "kind": "AES_R23_ORACLE_CUSTODY",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "protected_root": root.as_posix(),
        "frozen_path": p.as_posix(),
        "sha256": sha,
        "oracle_digest": oracle_digest,
        "inside_protected_root": inside,
        "main_writable": main_writable,
        "root_main_writable": root_writable,
        "acl": file_acl,
        "parent_acl": parent_acl,
        "root_acl": root_acl,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _policy_precheck(files: dict[str, dict], *, state_path: str | Path | None = None,
                     mission_id: str = "M-AES-RUN", grant_id: str | None = None,
                     lease_id: str | None = None, now: float | None = None,
                     rollback_drill_receipt: dict[str, Any] | None = None,
                     touch_manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evaluate pinned policy with real persisted facts (no hardcoded facts).

    When the state DB/grant/lease are absent or stale the probe fails closed
    (grant_valid=false, rollback recorded=false, reversibility UNKNOWN unless
    a verified same-subject rollback drill receipt is supplied).  Caller
    self-reported facts are never accepted here.
    """
    from aes.r21 import policy_engine, policy_runtime
    from . import effect_policy

    policy, digest, _pin = policy_runtime.load_pinned_policy()
    if state_path is not None and grant_id and lease_id:
        probe = effect_policy.probe_effect_context(
            state_path, mission_id=mission_id, grant_id=grant_id,
            lease_id=lease_id, now=now)
        probe_source = "state_probe"
    else:
        probe = {"grant_valid": False, "rollback_path_recorded": False,
                 "reason": "STATE_PATH_OR_GRANT_LEASE_MISSING"}
        probe_source = "missing_state_fail_closed"
    checks = []
    all_ok = True
    surface_manifest_digest = None
    if isinstance(touch_manifest, dict):
        surface_manifest_digest = touch_manifest.get("table_digest")
    from . import touch_surface
    for rel in sorted(files):
        scope = normalize_effect_target_scope(rel)
        ext = Path(rel).suffix.lower()
        action = "DOC_WRITE" if ext in (".md", ".txt", ".json", ".tsv") else "CODE_EDIT"
        change = "DOCS_ONLY" if action == "DOC_WRITE" else "CODE"
        facts = effect_policy.build_effect_facts(
            target=rel,
            logical_operation="artifact-write:" + rel,
            action_kind=action,
            change_class=change,
            evidence={},
            budget={},
            probe=probe,
            authoritative_probe=True,
            rollback_drill_receipt=rollback_drill_receipt,
        )
        receipt = policy_engine.evaluate(
            policy, facts, policy_digest=digest,
            mission_id=mission_id, lane_id="run-facade",
            step_id="artifact-write:" + rel, seq=0,
            prev_receipt_hash=policy_engine.GENESIS_HASH,
        )
        allowed = receipt.get("verdict") == "AUTO"
        all_ok = all_ok and allowed
        g = touch_surface.grade_path(rel)
        checks.append({
            "path": rel, "action_kind": action, "target_scope": scope,
            "verdict": receipt.get("verdict"), "routing": receipt.get("routing"),
            "decision_id": receipt.get("decision_id"),
            "receipt_digest": receipt.get("receipt_digest"),
            "reversibility": facts.get("reversibility"),
            "facts_source": probe_source,
            "probe_reason": probe.get("reason"),
            "touch_surface_grade": g.get("grade"),
            "touch_surface_manifest_digest": surface_manifest_digest,
        })
    return {"ok": all_ok, "policy_digest": digest, "checks": checks,
            "facts_source": probe_source, "probe": probe,
            "caller_facts_trusted": False,
            "claim_ceiling": CLAIM_CEILING}


def _run_goal_legacy_disabled(
    goal: str,
    *,
    workspace: str | Path,
    out_dir: str | Path,
    oracle_path: str | Path,
    protected_root: str | Path | None = None,
    timeout_seconds: float = 900.0,
    host_command: list[str] | None = None,
    test_mode: bool = False,
) -> dict[str, Any]:
    """Execute one disposable goal, fail-closed on fake host/oracle issues."""
    ws = Path(workspace).resolve()
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    run_id = "run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    started_epoch = time.time()
    started_at = utcnow()
    goal_text = load_goal(goal)
    errors: list[str] = []
    exception_cards: list[dict[str, Any]] = []

    oracle_raw = json.loads(Path(oracle_path).read_text(encoding="utf-8-sig"))
    try:
        oracle = normalize_oracle(oracle_raw)
    except ValueError as exc:
        return _finish(
            out, run_id=run_id, started_at=started_at, goal=goal_text,
            ws=ws, errors=[str(exc)], exception_cards=[{
                "kind": "补政策／例外卡", "code": str(exc),
                "plain": "oracle 格式不合法，尚未執行宿主。",
            }], extra={"status": "HOLD"},
        )
    oracle["goal"] = oracle.get("goal") or goal_text
    oracle["oracle_digest"] = canonical_digest({
        "goal": oracle["goal"],
        "expected_files": oracle["expected_files"],
    })

    # External oracle and rollout custody.  A Main-writable oracle path cannot
    # pass the gate.
    proot = Path(protected_root).resolve() if protected_root is not None else None
    if proot is None:
        errors.append("ORACLE_PROTECTED_ROOT_REQUIRED")
        custody = {"ok": False, "error": "ORACLE_PROTECTED_ROOT_REQUIRED"}
    else:
        frozen = Path(oracle_path).resolve()
        live_oracle = verify_oracle_custody(
            frozen, proot, expected_oracle_digest=oracle["oracle_digest"])
        custody = {
            "ok": live_oracle["ok"],
            "protected_root": live_oracle["protected_root"],
            "frozen_path": live_oracle["frozen_path"],
            "frozen_sha256": live_oracle["sha256"],
            "oracle_digest": oracle["oracle_digest"],
            "inside_protected_root": live_oracle["inside_protected_root"],
            "acl": live_oracle["acl"],
            "parent_acl": live_oracle["parent_acl"],
        }
        if not custody["ok"]:
            if not live_oracle["inside_protected_root"]:
                errors.append("ORACLE_NOT_IN_PROTECTED_ROOT")
            elif not frozen.is_file():
                errors.append("ORACLE_FILE_MISSING")
            elif live_oracle["main_writable"] or live_oracle["root_main_writable"]:
                errors.append("ORACLE_CUSTODY_MAIN_WRITABLE")
            else:
                errors.extend(live_oracle.get("errors") or ["ORACLE_CUSTODY_INVALID"])
    if errors:
        return _finish(
            out, run_id=run_id, started_at=started_at, goal=goal_text,
            ws=ws, errors=errors, exception_cards=[{
                "kind": "补政策／例外卡",
                "code": errors[0],
                "plain": "Oracle 尚未由受保護 principal 凍結，Main 仍可寫入；依 fail-closed 不啟動宿主。",
            }], extra={"oracle": oracle, "oracle_custody": custody},
        )

    policy_precheck = _policy_precheck(
        oracle["expected_files"],
        state_path=os.environ.get("AES_EFFECT_STATE_DB"),
        mission_id=os.environ.get("AES_EFFECT_MISSION_ID", "M-AES-RUN"),
        grant_id=os.environ.get("AES_EFFECT_GRANT_ID"),
        lease_id=os.environ.get("AES_EFFECT_LEASE_ID"),
    )
    if not policy_precheck.get("ok"):
        return _finish(
            out, run_id=run_id, started_at=started_at, goal=goal_text,
            ws=ws, errors=["POLICY_PRECHECK_DENIED"],
            exception_cards=[{
                "kind": "补政策／例外卡", "code": "POLICY_PRECHECK_DENIED",
                "plain": "動作未被 pinned policy 自動允許；先停住，不向 Owner 問工程問題。",
            }], extra={"oracle": oracle, "oracle_custody": custody,
                       "policy_precheck": policy_precheck},
        )

    before = snapshot_workspace(ws, exclude=out)
    prompt = (
        "You are executing one disposable AES goal in the current workspace.\n"
        f"GOAL:\n{goal_text}\n\n"
        "Work autonomously. Do not ask the Owner questions. Use real tools. "
        "Create or update the requested deliverable file(s) in this workspace, "
        "then finish with a short report. If a tool reports a transient runtime "
        "provisioning error, retry the tool call (another shell/REPL surface "
        "may succeed); do not give up after the first transient failure. If "
        "something remains blocked, stop and state the blocker; do not "
        "fabricate success.\n"
    )
    cmd_base = host_command or _find_codex_wrapper()
    host_enforcement = "REAL_CODEX_EXEC_EVENT_LOG" if not host_command else "CUSTOM_HOST_COMMAND"
    if not cmd_base:
        errors.append("HOST_NOT_FOUND")
    elif test_mode or host_command:
        errors.append("HOST_NOT_ENFORCEABLE_FOR_CUSTOM_STUB")
    if errors:
        return _finish(
            out, run_id=run_id, started_at=started_at, goal=goal_text,
            ws=ws, errors=errors, exception_cards=[{
                "kind": "补政策／例外卡", "code": errors[0],
                "plain": "沒有可驗真的原生 Codex 宿主或使用 stub；不把 stub 當真執行。",
            }], extra={"oracle": oracle, "oracle_custody": custody,
                       "host_enforcement": "HOST_NOT_ENFORCEABLE"},
        )

    cmd = list(cmd_base) + [
        "exec", "--json", "--sandbox", "workspace-write",
        "--skip-git-repo-check", "--cd", str(ws),
        prompt,
    ]
    stdout_path = out / "host-stdout.jsonl"
    stderr_path = out / "host-stderr.txt"
    try:
        proc = subprocess.run(
            cmd, cwd=str(ws), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout_seconds,
        )
        stdout_text, stderr_text = proc.stdout, proc.stderr
        exit_code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        stdout_text = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr_text = str(exc.stderr or "") + "\nTIMEOUT"
        exit_code = 124
        errors.append("HOST_TIMEOUT")
    except Exception as exc:  # noqa: BLE001
        stdout_text, stderr_text, exit_code = "", str(exc), 127
        errors.append(f"HOST_EXEC_FAILED:{type(exc).__name__}")
    stdout_path.write_text(stdout_text, encoding="utf-8")
    stderr_path.write_text(stderr_text, encoding="utf-8")
    ended_epoch = time.time()
    ended_at = utcnow()
    events = _parse_event_stream(stdout_text)
    if exit_code != 0:
        errors.append(f"HOST_EXIT_NONZERO:{exit_code}")
    rollout_path = _find_rollout(
        started_at=started_epoch, thread_id=events.get("thread_id"),
        session_id=events.get("session_id"), workspace=ws,
    )
    rollout = _extract_rollout(rollout_path) if rollout_path else None
    if rollout is None or not rollout.get("has_native_session_meta"):
        errors.append("HOST_ROLLOUT_NOT_FOUND")
        host_enforcement = "HOST_NOT_ENFORCEABLE"
    elif rollout.get("is_reviewer_subthread") is True:
        errors.append("HOST_ROLLOUT_IS_REVIEWER_SUBTHREAD")
        host_enforcement = "HOST_NOT_ENFORCEABLE"
    elif events.get("thread_id") and events["thread_id"] != rollout.get("thread_id"):
        errors.append("HOST_ROLLOUT_THREAD_MISMATCH")
    rollout_custody_live = None
    if rollout_path is not None:
        if proot is None:
            errors.append("ROLLOUT_CUSTODY_REQUIRED")
        else:
            lease_sha = sha256_file(rollout_path) if rollout_path.is_file() else None
            rollout_custody_live = verify_rollout_custody(
                rollout_path, proot, expected_sha256=lease_sha)
            if rollout_custody_live.get("ok") is not True:
                errors.append("ROLLOUT_CUSTODY_REQUIRED")
                errors.extend(rollout_custody_live.get("errors") or [])
    if rollout and (rollout.get("tool_calls", 0) <= 0
                    and events.get("tool_calls", 0) <= 0):
        errors.append("NO_TOOL_CALLS")
    after = snapshot_workspace(ws, exclude=out)
    diff = diff_snapshots(before, after)
    if diff["changed_count"] == 0:
        errors.append("NO_ARTIFACT_DIFF")

    artifact_checks = []
    for rel, spec in sorted(oracle["expected_files"].items()):
        p = ws / rel
        if not p.is_file():
            errors.append(f"ARTIFACT_MISSING:{rel}")
            artifact_checks.append({"path": rel, "ok": False, "reason": "MISSING"})
            continue
        actual = sha256_file(p)
        bytes_len = p.stat().st_size
        ok = actual == spec["sha256"] and (
            "bytes" not in spec or bytes_len == spec["bytes"])
        if not ok:
            errors.append(f"ARTIFACT_ORACLE_MISMATCH:{rel}")
        if rel not in diff["added"] and rel not in diff["changed"]:
            errors.append(f"ARTIFACT_NOT_CHANGED:{rel}")
        artifact_checks.append({
            "path": rel, "sha256": actual, "bytes": bytes_len,
            "expected_sha256": spec["sha256"], "ok": ok,
            "changed": rel in diff["added"] or rel in diff["changed"],
        })

    # Conservative hard-cap check (marked UNCALIBRATED but still enforced).
    wall_seconds = round(ended_epoch - started_epoch, 3)
    usage = events.get("usage") or {}
    tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
    if tokens is None and isinstance(usage, dict):
        inp = usage.get("input_tokens")
        out_tokens = usage.get("output_tokens")
        if isinstance(inp, (int, float)) and isinstance(out_tokens, (int, float)):
            tokens = inp + out_tokens
    cap_hits = budget_exceeded(
        G0_CALIBRATED_HARD_CAPS, wall_seconds=wall_seconds,
        tool_calls=int(events.get("tool_calls") or 0),
        tokens=(float(tokens) if isinstance(tokens, (int, float)) else None),
    )
    if cap_hits:
        errors.append("POLICY_HARD_CAP_EXCEEDED:" + ",".join(cap_hits))

    extra = {
        "oracle": oracle,
        "oracle_custody": custody,
        "policy_precheck": policy_precheck,
        "host_command": cmd,
        "host_exit_code": exit_code,
        "host_stdout_ref": stdout_path.relative_to(out).as_posix(),
        "host_stdout_sha256": sha256_file(stdout_path),
        "host_stderr_ref": stderr_path.relative_to(out).as_posix(),
        "host_stderr_sha256": sha256_file(stderr_path),
        "host_events": events,
        "host_enforcement": host_enforcement,
        "rollout": rollout,
        "rollout_custody": rollout_custody_live,
        "workspace_before": before,
        "workspace_after": after,
        "diff": diff,
        "artifacts": artifact_checks,
        "wall_seconds": wall_seconds,
        "tokens": tokens if isinstance(tokens, (int, float)) else None,
        "usage": usage if isinstance(usage, dict) else {},
        "cost": "NOT_MEASURED",
        "budget_caps": G0_CALIBRATED_HARD_CAPS,
        "budget_calibration": G0_CALIBRATED_META,
    }
    if errors:
        exception_cards.append({
            "kind": "补政策／例外卡",
            "code": errors[0],
            "plain": "宿主執行或 oracle 驗收未通過；本地不宣稱完成。",
        })
    return _finish(
        out, run_id=run_id, started_at=started_at, ended_at=ended_at,
        goal=goal_text, ws=ws, errors=errors,
        exception_cards=exception_cards, extra=extra,
    )


def _finish(out: Path, *, run_id: str, started_at: str, goal: str,
            ws: Path, errors: list[str], exception_cards: list[dict],
            extra: dict[str, Any] | None = None,
            ended_at: str | None = None) -> dict[str, Any]:
    # WP-PEV3-05: technical pass never signs Owner acceptance.  A run can only
    # reach AWAITING_OWNER_ACCEPTANCE here; private_deliverable_accepted stays
    # false until a separate explicit Owner ACCEPT decision is recorded.
    technical_pass = not errors
    owner_acceptance = "PENDING"
    private_accepted = False
    status = "AWAITING_OWNER_ACCEPTANCE" if technical_pass else "HOLD"
    receipt = {
        "schema_version": 1,
        "kind": RUN_KIND,
        "revision": REVISION,
        "run_id": run_id,
        "goal": goal,
        "workspace": ws.as_posix(),
        "started_at": started_at,
        "ended_at": ended_at or utcnow(),
        "status": status,
        "technical_pass": technical_pass,
        "ready_for_owner_acceptance": technical_pass,
        "owner_acceptance": owner_acceptance,
        "owner_ref": None,
        "consequence_card_digest": None,
        "private_deliverable_accepted": private_accepted,
        "public_release": False,
        "public_release_allowed": False,
        "errors": sorted(set(errors)),
        "exception_cards": exception_cards,
        "claim_ceiling": CLAIM_CEILING,
        # Codex exec provides an after-the-fact native event log, not a
        # pre-tool policy hook owned by AES.  Never claim host-enforced hooks.
        "policy_hook_enforcement": "HOST_NOT_ENFORCEABLE",
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
        **(extra or {}),
    }
    # Derived columns are recomputed from the split fields; never accepted=not errors.
    try:
        from .consequence_card import derive_acceptance_state
        receipt.update(derive_acceptance_state(receipt))
    except Exception:  # pragma: no cover - import-safe fallback
        pass
    receipt["receipt_digest"] = canonical_digest(receipt)
    _write_json(out / "run.json", receipt)
    plain = [
        "# AES r23 goal run 白話報告",
        "",
        f"- 狀態：`{receipt['status']}`",
        f"- 技術通過：`{str(technical_pass).lower()}`；Owner 接受：`{receipt.get('owner_acceptance')}`；"
        f"私人成品已驗收：`{str(receipt.get('private_deliverable_accepted', False)).lower()}`；公開發布：`false`",
        f"- Run：`{run_id}`；牆鐘：`{receipt.get('wall_seconds', 'NOT_MEASURED')}` 秒",
        f"- Token：`{receipt.get('tokens', 'NOT_MEASURED')}`；成本：`{receipt.get('cost', 'NOT_MEASURED')}`",
        "",
        "## 錯誤與例外卡",
        "",
    ]
    if receipt["errors"]:
        plain.extend(f"- `{e}`" for e in receipt["errors"])
    else:
        plain.append("- 無錯誤；依 oracle 驗證產物。")
    for card in exception_cards:
        plain.append(f"- {card.get('kind')} / `{card.get('code')}`：{card.get('plain')}")
    plain.extend([
        "",
        f"宣稱上限：`{CLAIM_CEILING}`；`host_authenticity_verified=false`。",
    ])
    (out / "run-report.md").write_text("\n".join(plain) + "\n", encoding="utf-8")
    return receipt


def _verify_run_receipt_v1_disabled(run_path: str | Path) -> dict[str, Any]:
    """Independently re-verify a persisted run receipt and raw evidence."""
    p = Path(run_path)
    receipt = json.loads(p.read_text(encoding="utf-8"))
    base = p.parent
    errors = []
    if not isinstance(receipt, dict) or receipt.get("kind") != RUN_KIND:
        return {"ok": False, "errors": ["RUN_RECEIPT_KIND_INVALID"]}
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != canonical_digest(body):
        errors.append("RUN_RECEIPT_DIGEST_MISMATCH")
    if "technical_pass" in receipt:
        # WP-PEV3-05 split-state receipt: never accept from errors==[].
        if receipt.get("private_deliverable_accepted") is True:
            if (receipt.get("technical_pass") is not True
                    or receipt.get("owner_acceptance") != "ACCEPTED"
                    or not receipt.get("consequence_card_digest")):
                errors.append("RUN_ACCEPTANCE_SELF_SIGNED_OR_UNBOUND")
        if receipt.get("owner_acceptance") == "ACCEPTED" and receipt.get("technical_pass") is not True:
            errors.append("OWNER_ACCEPT_CANNOT_OVERRIDE_TECHNICAL_FAIL")
    elif receipt.get("private_deliverable_accepted") is not True:
        errors.append("RUN_NOT_ACCEPTED")
    if receipt.get("public_release") is not False:
        errors.append("PUBLIC_RELEASE_OVERCLAIM")
    if receipt.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CLAIM_CEILING_INVALID")
    out = receipt.get("host_stdout_ref")
    out_path = base / str(out) if out else None
    if not out_path or not out_path.is_file():
        errors.append("HOST_STDOUT_MISSING")
    elif sha256_file(out_path) != receipt.get("host_stdout_sha256"):
        errors.append("HOST_STDOUT_HASH_MISMATCH")
    err_ref = receipt.get("host_stderr_ref")
    err_path = base / str(err_ref) if err_ref else None
    if not err_path or not err_path.is_file():
        errors.append("HOST_STDERR_MISSING")
    elif sha256_file(err_path) != receipt.get("host_stderr_sha256"):
        errors.append("HOST_STDERR_HASH_MISMATCH")
    rollout = receipt.get("rollout")
    if not isinstance(rollout, dict) or not rollout.get("path"):
        errors.append("ROLLOUT_MISSING")
    else:
        rp = Path(rollout["path"])
        if not rp.is_file():
            errors.append("ROLLOUT_FILE_MISSING")
        else:
            if sha256_file(rp) != rollout.get("sha256"):
                errors.append("ROLLOUT_HASH_MISMATCH")
            if rollout.get("has_native_session_meta") is not True:
                errors.append("ROLLOUT_NOT_NATIVE_SESSION")
            if rollout.get("is_reviewer_subthread") is True:
                errors.append("ROLLOUT_IS_REVIEWER_SUBTHREAD")
            try:
                actual_rollout = _extract_rollout(rp)
                if actual_rollout.get("has_native_session_meta") is not True:
                    errors.append("ROLLOUT_SESSION_META_INVALID")
                if actual_rollout.get("is_reviewer_subthread") is True:
                    errors.append("ROLLOUT_IS_REVIEWER_SUBTHREAD")
                event_tid = receipt.get("host_events", {}).get("thread_id")
                if event_tid and event_tid != actual_rollout.get("thread_id"):
                    errors.append("ROLLOUT_THREAD_MISMATCH")
            except Exception:
                errors.append("ROLLOUT_UNREADABLE")
    custody = receipt.get("rollout_custody")
    if not isinstance(custody, dict):
        errors.append("ROLLOUT_CUSTODY_MISSING")
    else:
        if custody.get("ok") is not True:
            errors.append("ROLLOUT_CUSTODY_NOT_OK")
        frozen_ref = custody.get("frozen_path")
        protected_root_ref = custody.get("protected_root")
        if not frozen_ref or not protected_root_ref:
            errors.append("ROLLOUT_CUSTODY_PATHS_MISSING")
        elif isinstance(rollout, dict) and rollout.get("path"):
            try:
                if Path(str(frozen_ref)).resolve() != Path(
                        str(rollout["path"])).resolve():
                    errors.append("ROLLOUT_PATH_NOT_CUSTODY_PATH")
            except OSError:
                errors.append("ROLLOUT_CUSTODY_PATH_INVALID")
            live = verify_rollout_custody(
                rollout["path"], protected_root_ref,
                expected_sha256=rollout.get("sha256"),
            )
            errors.extend(live.get("errors") or [])
            if isinstance(custody.get("acl"), dict):
                stored_acl = custody["acl"].get("acl_sha256")
                live_acl = (live.get("acl") or {}).get("acl_sha256")
                if stored_acl and stored_acl != live_acl:
                    errors.append("ROLLOUT_CUSTODY_ACL_DRIFT")
            probe = custody.get("main_write_probe")
            if not isinstance(probe, dict):
                errors.append("ROLLOUT_CUSTODY_MAIN_WRITE_PROBE_MISSING")
            else:
                principal = str(probe.get("principal") or "").casefold()
                if (not principal.endswith("\\user")
                        or probe.get("write_allowed") is not False):
                    errors.append("ROLLOUT_CUSTODY_MAIN_WRITE_PROBE_INVALID")
    diff = receipt.get("diff") or {}
    if not diff.get("changed_count"):
        errors.append("NO_ARTIFACT_DIFF")
    oracle = receipt.get("oracle") or {}
    if oracle.get("oracle_digest") != canonical_digest({
            "goal": oracle.get("goal"),
            "expected_files": oracle.get("expected_files"),
    }):
        errors.append("ORACLE_DIGEST_MISMATCH")
    ocust = receipt.get("oracle_custody")
    if not isinstance(ocust, dict):
        errors.append("ORACLE_CUSTODY_UNVERIFIED")
    else:
        if ocust.get("ok") is not True:
            errors.append("ORACLE_CUSTODY_UNVERIFIED")
        frozen_ref = ocust.get("frozen_path")
        if not frozen_ref:
            errors.append("ORACLE_CUSTODY_PATH_MISSING")
        else:
            ocust_root = ocust.get("protected_root")
            if not ocust_root:
                rcust = receipt.get("rollout_custody")
                if isinstance(rcust, dict):
                    ocust_root = rcust.get("protected_root")
            if not ocust_root:
                ocust_root = str(Path(str(frozen_ref)).parent)
            live_oracle = verify_oracle_custody(
                frozen_ref, ocust_root,
                expected_sha256=ocust.get("frozen_sha256"),
                expected_oracle_digest=oracle.get("oracle_digest"))
            errors.extend(live_oracle.get("errors") or [])
            if ocust.get("oracle_digest") != live_oracle.get("oracle_digest"):
                errors.append("ORACLE_CUSTODY_DIGEST_MISMATCH")
            stored_acl = (ocust.get("acl") or {}).get("acl_sha256")
            live_acl = (live_oracle.get("acl") or {}).get("acl_sha256")
            if stored_acl and stored_acl != live_acl:
                errors.append("ORACLE_CUSTODY_ACL_DRIFT")
            stored_parent = (ocust.get("parent_acl") or {}).get("acl_sha256")
            live_parent = (live_oracle.get("parent_acl") or {}).get("acl_sha256")
            if stored_parent and stored_parent != live_parent:
                errors.append("ORACLE_CUSTODY_PARENT_ACL_DRIFT")
    if receipt.get("host_enforcement") == "CUSTOM_HOST_COMMAND":
        errors.append("CUSTOM_HOST_NOT_ENFORCEABLE")
    if receipt.get("host_enforcement") == "HOST_NOT_ENFORCEABLE":
        errors.append("HOST_NOT_ENFORCEABLE")
    if receipt.get("budget_caps") == G0_CALIBRATED_HARD_CAPS:
        if receipt.get("budget_calibration") != G0_CALIBRATED_META:
            errors.append("BUDGET_CALIBRATION_MISMATCH")
    elif receipt.get("budget_caps") == PEV3_CALIBRATED_HARD_CAPS:
        if receipt.get("budget_calibration") != PEV3_CALIBRATED_META:
            errors.append("BUDGET_CALIBRATION_MISMATCH")
    else:
        errors.append("BUDGET_CAPS_MISMATCH")
    for art in receipt.get("artifacts") or []:
        if not isinstance(art, dict):
            errors.append("ARTIFACT_ROW_INVALID")
            continue
        ap = Path(receipt.get("workspace", ".")) / str(art.get("path"))
        if not ap.is_file():
            errors.append(f"ARTIFACT_MISSING:{art.get('path')}")
        elif sha256_file(ap) != art.get("sha256"):
            errors.append(f"ARTIFACT_HASH_MISMATCH:{art.get('path')}")
        if art.get("ok") is not True:
            errors.append(f"ARTIFACT_ORACLE_FAIL:{art.get('path')}")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "run_id": receipt.get("run_id"),
        "status": receipt.get("status"),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _v2_hold(out: Path, *, run_id: str, goal: str, errors: list[str],
             extra: dict[str, Any] | None = None) -> dict[str, Any]:
    doc = {
        "schema_version": 2, "kind": RUN_KIND, "revision": REVISION,
        "run_id": run_id, "goal": goal, "workspace": None,
        "started_at": utcnow(), "ended_at": utcnow(), "status": "HOLD",
        "private_deliverable_accepted": False, "public_release": False,
        "errors": sorted(set(errors)), "exception_cards": [
            {"kind": "补政策／例外卡", "code": errors[0] if errors else "HOLD",
             "plain": "受保護 Custody worker 未完成本次執行；不宣稱成品已驗收。"}
        ],
        "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        "formal_qualification": False, "production_release": False,
        "policy_hook_enforcement": "HOST_NOT_ENFORCEABLE",
        **(extra or {}),
    }
    view = {
        "schema_version": 1, "kind": "AES_R23_RUN_VIEW",
        "authoritative": False, "status": "HOLD",
        "private_deliverable_accepted": False,
        "protected_run_json": None, "errors": doc["errors"],
        "receipt": doc,
    }
    try:
        out.mkdir(parents=True, exist_ok=True)
        _write_json(out / "run-view.json", view)
        (out / "run-report.md").write_text(
            "# AES r23 goal run 白話報告\n\n- 狀態：`HOLD`\n"
            f"- 錯誤：{', '.join(doc['errors'])}\n"
            f"宣稱上限：`{CLAIM_CEILING}`；`host_authenticity_verified=false`。\n",
            encoding="utf-8")
    except OSError:
        pass
    return doc


def _run_goal_v2(
    goal: str,
    *,
    workspace: str | Path,
    out_dir: str | Path,
    oracle_path: str | Path,
    protected_root: str | Path | None = None,
    timeout_seconds: float = 900.0,
    host_command: list[str] | None = None,
    test_mode: bool = False,
) -> dict[str, Any]:
    """Submit one goal to the protected SYSTEM/AESRunWriter custody worker."""
    from .custody_pipe import connect_client  # noqa: PLC0415

    ws = Path(workspace).resolve()
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    goal_text = load_goal(goal)
    run_id = ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
              + "-" + uuid.uuid4().hex[:8])
    request_id = uuid.uuid4().hex
    nonce = secrets.token_hex(16)
    if test_mode or host_command:
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["HOST_NOT_ENFORCEABLE_FOR_CUSTOM_STUB"])
    api_key = str(os.environ.get("OPENCODE_API_KEY") or "")
    if not api_key:
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["OPENCODE_API_KEY_NOT_IN_PROCESS_ENV"])
    try:
        oracle_raw = json.loads(Path(oracle_path).read_text(encoding="utf-8-sig"))
        oracle = normalize_oracle(oracle_raw)
        oracle["goal"] = oracle.get("goal") or goal_text
    except Exception as exc:  # noqa: BLE001
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=[f"ORACLE_INVALID:{type(exc).__name__}"])
    cfg_path = Path(os.environ.get(
        "AES_CUSTODY_CONFIG",
        r"C:\ProgramData\AES\rollout-custody\custody-config.json",
    ))
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["CUSTODY_CONFIG_MISSING_OR_UNREADABLE"])
    if cfg.get("kind") != "AES_R23_CUSTODY_CONFIG":
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["CUSTODY_CONFIG_KIND_INVALID"])
    custody_base = Path(str(cfg.get("custody_base") or "")).resolve()
    if protected_root is not None:
        try:
            Path(protected_root).resolve().relative_to(custody_base)
        except ValueError:
            return _v2_hold(out, run_id=run_id, goal=goal_text,
                            errors=["CUSTODY_ROOT_OVERRIDE_FORBIDDEN"])
    # WP-PEV3-03: EVENT_DRIVEN residual preflight at the existing run entry.
    try:
        from .residual_ledger import production_preflight
        rp = production_preflight(scope="AES_RUN_GOAL", mutate=True)
        if rp.get("ok") is not True:
            return _v2_hold(out, run_id=run_id, goal=goal_text,
                            errors=["RESIDUAL_PREFLIGHT_BLOCKED"],
                            extra={"residual_preflight": rp})
    except Exception as exc:  # noqa: BLE001
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=[f"RESIDUAL_PREFLIGHT_FAILED:{type(exc).__name__}"])
    # Snapshot input files into the in-memory-only job payload.
    workspace_files: dict[str, str] = {}
    total = 0
    for p in sorted(ws.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDED_DIRS for part in p.parts):
            continue
        try:
            p.relative_to(out)
            continue
        except ValueError:
            pass
        rel = p.relative_to(ws).as_posix()
        data = p.read_bytes()
        total += len(data)
        if len(data) > 5 * 1024 * 1024 or total > 20 * 1024 * 1024:
            return _v2_hold(out, run_id=run_id, goal=goal_text,
                            errors=["WORKSPACE_TOO_LARGE_FOR_PROTECTED_JOB"])
        workspace_files[rel] = base64.b64encode(data).decode("ascii")
    prompt = (
        "You are executing one disposable AES goal in the current workspace.\n"
        f"GOAL:\n{goal_text}\n\n"
        "Work autonomously. Do not ask the Owner questions. Use real tools. "
        "Create or update the requested deliverable file(s) in this workspace, "
        "then finish with a short report. If a tool reports a transient runtime "
        "provisioning error, retry the tool call (another shell/REPL surface "
        "may succeed); do not give up after the first transient failure. If "
        "something remains blocked, stop and state the blocker; do not "
        "fabricate success.\n"
    )
    job = {
        "protocol_version": 1, "request_id": request_id, "run_id": run_id,
        "nonce": nonce, "goal": goal_text, "prompt": prompt,
        "oracle": oracle, "workspace_files": workspace_files,
        "timeout_seconds": float(timeout_seconds), "api_key": api_key,
    }
    try:
        trigger = subprocess.run(
            ["schtasks.exe", "/Run", "/TN", str(cfg.get("worker_task"))],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
        if trigger.returncode != 0:
            return _v2_hold(out, run_id=run_id, goal=goal_text,
                            errors=["CUSTODY_WORKER_TRIGGER_FAILED"])
        with connect_client("AES-R23-Custody-Job", 30000) as pipe:
            pipe.send(job)
            response = pipe.recv()
    except Exception as exc:  # noqa: BLE001
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=[f"CUSTODY_WORKER_CHANNEL_FAILED:{type(exc).__name__}"])
    api_key = ""
    if not isinstance(response, dict) or response.get("ok") is not True:
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["CUSTODY_WORKER_REJECTED"],
                        extra={"worker_response": response})
    protected_path = Path(str(response.get("protected_run_json") or ""))
    if not protected_path.is_file():
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["CUSTODY_WORKER_RECEIPT_MISSING"])
    live = verify_run_receipt(protected_path)
    if live.get("ok") is not True:
        return _v2_hold(out, run_id=run_id, goal=goal_text,
                        errors=["CUSTODY_RUN_VERIFY_FAILED"] + list(live.get("errors") or []))
    receipt = json.loads(protected_path.read_text(encoding="utf-8-sig"))
    view = {
        "schema_version": 1, "kind": "AES_R23_RUN_VIEW",
        "authoritative": False, "status": receipt.get("status"),
        "private_deliverable_accepted": receipt.get("private_deliverable_accepted"),
        "protected_run_json": protected_path.as_posix(),
        "protected_run_sha256": sha256_file(protected_path),
        "receipt_digest": receipt.get("receipt_digest"),
        "errors": receipt.get("errors") or [],
        "receipt": receipt,
    }
    _write_json(out / "run-view.json", view)
    report = protected_path.parent / "run-report.md"
    if report.is_file():
        (out / "run-report.md").write_bytes(report.read_bytes())
    receipt["out_view_ref"] = (out / "run-view.json").as_posix()
    receipt["authoritative_run_json"] = protected_path.as_posix()
    return receipt


def verify_run_receipt(run_path: str | Path, *,
                       owner_public_key_pem: str | None = None) -> dict[str, Any]:
    """Fail-closed independent verification of an authoritative v2 run receipt."""
    p = Path(run_path)
    try:
        receipt = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        return {"ok": False, "errors": ["RUN_RECEIPT_UNREADABLE"]}
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("kind") != RUN_KIND:
        return {"ok": False, "errors": ["RUN_RECEIPT_KIND_INVALID"]}
    if receipt.get("schema_version") != 2:
        errors.append("RUN_SCHEMA_VERSION_UNSUPPORTED")
    if any(k in receipt for k in ("custody_lineage", "pre_custody_run", "pre-custody-run")):
        errors.append("POSTHOC_CUSTODY_REHOME_REJECTED")
    if receipt.get("execution_mode") != "PROTECTED_CUSTODY_WORKER":
        errors.append("RUN_NOT_PROTECTED_WORKER_EXECUTION")
    body = {k: v for k, v in receipt.items()
            if k not in ("receipt_digest", "out_view_ref", "authoritative_run_json")}
    if receipt.get("receipt_digest") != canonical_digest(body):
        errors.append("RUN_RECEIPT_DIGEST_MISMATCH")
    owner_verified = False
    effective_owner = str(receipt.get("owner_acceptance") or "PENDING").upper()
    if "technical_pass" in receipt:
        tech_pass = receipt.get("technical_pass") is True
        # F-05: an Owner acceptance claimed in the receipt is valid only with
        # a cryptographically verified Owner decision receipt bound to the
        # subject digest, consequence-card digest, decision, and private
        # deliverable scope.  No sender-supplied truth is trusted.
        if effective_owner in ("ACCEPTED", "REJECTED"):
            from .consequence_card import verify_owner_decision_receipt
            odr_check = verify_owner_decision_receipt(
                receipt.get("owner_decision_receipt"),
                owner_public_key_pem=owner_public_key_pem,
                expected_subject_digest=receipt.get("subject_digest"),
                expected_consequence_card_digest=receipt.get("consequence_card_digest"),
                expected_decision=("ACCEPT" if effective_owner == "ACCEPTED" else "REJECT"),
                expected_scope="PRIVATE_DELIVERABLE")
            if (odr_check["ok"]
                    and isinstance(receipt.get("subject_digest"), str)
                    and receipt.get("subject_digest")
                    and receipt.get("consequence_card_digest")):
                owner_verified = True
            else:
                errors.append("RUN_OWNER_ACCEPTANCE_UNVERIFIED")
                errors.extend("RUN_OWNER_ACCEPTANCE:" + e for e in odr_check["errors"])
                effective_owner = "PENDING"
        if receipt.get("private_deliverable_accepted") is True:
            if (tech_pass is not True or effective_owner != "ACCEPTED"
                    or not owner_verified
                    or not receipt.get("consequence_card_digest")):
                errors.append("RUN_ACCEPTANCE_SELF_SIGNED_OR_UNBOUND")
        if (receipt.get("owner_acceptance") == "ACCEPTED"
                and receipt.get("technical_pass") is not True):
            errors.append("OWNER_ACCEPT_CANNOT_OVERRIDE_TECHNICAL_FAIL")
    elif receipt.get("private_deliverable_accepted") is not True:
        errors.append("RUN_NOT_ACCEPTED")
    if receipt.get("public_release") is not False:
        errors.append("PUBLIC_RELEASE_OVERCLAIM")
    if receipt.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CLAIM_CEILING_INVALID")
    if receipt.get("errors"):
        errors.append("RUN_HAS_ERRORS")
    cfg, cfg_sha, cfg_errors = _load_pinned_custody_config()
    errors.extend(cfg_errors)
    main_sids = {
        str(x) for x in ((cfg or {}).get("main_sids")
                         or ((cfg or {}).get("main_sid"),))
        if str(x).startswith("S-")
    }
    run_id = str(receipt.get("run_id") or "")
    if not RUN_ID_RE.match(run_id):
        errors.append("RUN_ID_INVALID")
    root = Path(str(receipt.get("protected_root") or "")).resolve()
    custody_base = None
    if isinstance(cfg, dict) and cfg.get("custody_base"):
        custody_base = Path(str(cfg.get("custody_base"))).resolve()
    if custody_base is None:
        errors.append("CUSTODY_BASE_UNTRUSTED")
    else:
        try:
            if Path(str(receipt.get("custody_base") or "")).resolve() != custody_base:
                errors.append("RUN_CUSTODY_BASE_MISMATCH")
        except Exception:  # noqa: BLE001
            errors.append("RUN_CUSTODY_BASE_MISMATCH")
        if root.parent != custody_base or root.name != run_id:
            errors.append("RUN_NOT_IN_PROTECTED_CUSTODY_ROOT")
    if not root.is_dir():
        errors.append("RUN_PROTECTED_ROOT_MISSING")
    try:
        p.resolve().relative_to(root)
    except ValueError:
        errors.append("RUN_RECEIPT_OUTSIDE_CUSTODY_ROOT")
    if p.resolve().parent != root or p.name != "run.json":
        errors.append("RUN_RECEIPT_NOT_AUTHORITATIVE_RUN_JSON")
    ws = Path(str(receipt.get("workspace") or "")).resolve()
    codex_home = Path(str(receipt.get("codex_home") or "")).resolve()
    if not ws.is_dir():
        errors.append("WORKSPACE_MISSING")
    if not codex_home.is_dir():
        errors.append("CODEX_HOME_MISSING")
    if ws.parent != root or ws.name != "workspace":
        errors.append("WORKSPACE_NOT_IN_PROTECTED_RUN")
    if codex_home.parent != root or codex_home.name != "codex-home":
        errors.append("CODEX_HOME_NOT_IN_PROTECTED_RUN")
    protected_paths: list[Path] = [
        CUSTODY_CONFIG_PATH, CUSTODY_PIN_PATH, root, p, ws, codex_home,
    ]
    if custody_base is not None:
        protected_paths.append(custody_base)
    for label, path in (("workspace", ws), ("codex_home", codex_home)):
        try:
            path.relative_to(root)
        except ValueError:
            errors.append(f"{label.upper()}_OUTSIDE_CUSTODY_ROOT")
    host = receipt.get("host") if isinstance(receipt.get("host"), dict) else {}
    if host.get("runner_kind") != "APPX_CODEX_EXE":
        errors.append("HOST_EXE_NOT_PINNED_APPX")
    exe = Path(str(host.get("executable") or ""))
    if not exe.is_file():
        errors.append("HOST_EXE_MISSING")
    else:
        if sha256_file(exe) != host.get("executable_sha256"):
            errors.append("HOST_EXE_HASH_MISMATCH")
        cfg_codex = Path(str((cfg or {}).get("codex_exe") or "")).resolve()
        if exe.resolve() != cfg_codex:
            errors.append("HOST_EXE_NOT_PINNED_CONFIG")
        cfg_codex_sha = str((cfg or {}).get("codex_exe_sha256") or "")
        if not cfg_codex_sha or sha256_file(exe) != cfg_codex_sha:
            errors.append("HOST_EXE_CONFIG_HASH_MISMATCH")
        try:
            exe.resolve().relative_to(Path.home().resolve())
            errors.append("HOST_EXE_IN_MAIN_PROFILE")
        except ValueError:
            pass
    argv = host.get("argv") if isinstance(host.get("argv"), list) else []
    if not argv or Path(str(argv[0])).resolve() != exe.resolve():
        errors.append("HOST_COMMAND_EXE_MISMATCH")
    try:
        cd = argv[argv.index("--cd") + 1]
    except (ValueError, IndexError):
        cd = None
        errors.append("HOST_COMMAND_CD_MISSING")
    if cd is not None and Path(str(cd)).resolve() != ws:
        errors.append("HOST_COMMAND_CD_MISMATCH")
    if str(host.get("cwd") or "") and Path(str(host.get("cwd"))).resolve() != ws:
        errors.append("HOST_CWD_MISMATCH")
    if host.get("exit_code") != 0:
        errors.append("HOST_EXIT_NONZERO")
    # stdout / stderr protected references.
    for label, ref_key, sha_key in (
            ("host_stdout", "host_stdout_ref", "host_stdout_sha256"),
            ("host_stderr", "host_stderr_ref", "host_stderr_sha256")):
        rp = Path(str(receipt.get(ref_key) or ""))
        if not rp.is_absolute():
            rp = root / rp
        if not rp.is_file():
            errors.append(f"{label.upper()}_MISSING")
            continue
        try:
            rp.resolve().relative_to(root)
        except ValueError:
            errors.append(f"{label.upper()}_OUTSIDE_CUSTODY_ROOT")
        if sha256_file(rp) != receipt.get(sha_key):
            errors.append(f"{label.upper()}_HASH_MISMATCH")
        protected_paths.append(rp.resolve())
    # oracle frozen inside protected root.
    ocust = receipt.get("oracle_custody") if isinstance(receipt.get("oracle_custody"), dict) else {}
    oracle_path = Path(str(ocust.get("frozen_path") or ""))
    oracle = receipt.get("oracle") if isinstance(receipt.get("oracle"), dict) else {}
    oracle_expected_digest = canonical_digest(
        {k: v for k, v in oracle.items() if k != "oracle_digest"})
    if not oracle_path.is_file():
        errors.append("ORACLE_CUSTODY_FILE_MISSING")
    else:
        try:
            oracle_path.resolve().relative_to(root)
        except ValueError:
            errors.append("ORACLE_CUSTODY_NOT_IN_PROTECTED_ROOT")
        if sha256_file(oracle_path) != ocust.get("frozen_sha256"):
            errors.append("ORACLE_CUSTODY_HASH_MISMATCH")
        protected_paths.append(oracle_path.resolve())
        if oracle.get("oracle_digest") != oracle_expected_digest:
            errors.append("ORACLE_DIGEST_MISMATCH")
        if ocust.get("oracle_digest") != oracle_expected_digest:
            errors.append("ORACLE_CUSTODY_DIGEST_MISMATCH")
    freeze = receipt.get("oracle_freeze") if isinstance(receipt.get("oracle_freeze"), dict) else {}
    freeze_path = _safe_ref(root, freeze.get("ref") or "oracle/oracle-freeze.json",
                            "ORACLE_FREEZE", errors)
    if not freeze_path.is_file():
        errors.append("ORACLE_FREEZE_MISSING")
    else:
        protected_paths.append(freeze_path)
        if sha256_file(freeze_path) != freeze.get("sha256"):
            errors.append("ORACLE_FREEZE_HASH_MISMATCH")
        if freeze.get("frozen_before_host_spawn") is not True:
            errors.append("ORACLE_NOT_FROZEN_BEFORE_HOST_SPAWN")
    # rollout inside protected codex-home; session cwd binds to protected workspace.
    rollout = receipt.get("rollout") if isinstance(receipt.get("rollout"), dict) else {}
    rpath = Path(str(rollout.get("path") or ""))
    if not rpath.is_file():
        errors.append("ROLLOUT_FILE_MISSING")
    else:
        try:
            rpath.resolve().relative_to(root)
            rpath.resolve().relative_to(codex_home)
        except ValueError:
            errors.append("ROLLOUT_PATH_OUTSIDE_CODEX_HOME")
        if sha256_file(rpath) != rollout.get("sha256"):
            errors.append("ROLLOUT_HASH_MISMATCH")
        protected_paths.append(rpath.resolve())
        actual = _extract_rollout(rpath)
        if actual.get("has_native_session_meta") is not True:
            errors.append("ROLLOUT_SESSION_META_INVALID")
        if actual.get("is_reviewer_subthread"):
            errors.append("ROLLOUT_IS_REVIEWER_SUBTHREAD")
        meta = actual.get("session_meta") if isinstance(actual.get("session_meta"), dict) else {}
        if str(meta.get("cwd") or "") and Path(str(meta["cwd"])).resolve() != ws:
            errors.append("ROLLOUT_SESSION_CWD_MISMATCH")
        if not meta.get("cwd"):
            errors.append("ROLLOUT_SESSION_META_MISSING_CWD")
        if actual.get("thread_id") and actual.get("thread_id") != rollout.get("thread_id"):
            errors.append("ROLLOUT_THREAD_ID_MISMATCH")
    rcust = receipt.get("rollout_custody")
    if not isinstance(rcust, dict):
        errors.append("ROLLOUT_CUSTODY_MISSING")
        rcust = {}
    probe = rcust.get("main_write_probe") if isinstance(rcust.get("main_write_probe"), dict) else {}
    if probe.get("write_allowed") is not False:
        errors.append("ROLLOUT_CUSTODY_MAIN_WRITE_PROBE_INVALID")
    if not str(probe.get("principal_sid") or "").startswith("S-"):
        errors.append("ROLLOUT_CUSTODY_MAIN_SID_MISSING")
    if rcust.get("ok") is not True or rcust.get("main_writable") is not False:
        errors.append("ROLLOUT_CUSTODY_NOT_OK")
    # worker receipt, seal, and no API key leak.
    for label, key in (("worker_receipt", "worker_receipt"), ("seal", "seal")):
        entry = receipt.get(key) if isinstance(receipt.get(key), dict) else {}
        fp = _safe_ref(root, entry.get("ref"), label.upper(), errors)
        if not fp.is_file():
            errors.append(f"{label.upper()}_MISSING")
        elif sha256_file(fp) != entry.get("sha256"):
            errors.append(f"{label.upper()}_HASH_MISMATCH")
        protected_paths.append(fp)
    wr_entry = receipt.get("worker_receipt") if isinstance(receipt.get("worker_receipt"), dict) else {}
    wrp = _safe_ref(root, wr_entry.get("ref"), "WORKER_RECEIPT", errors)
    if wrp.is_file():
        try:
            wr = json.loads(wrp.read_text(encoding="utf-8-sig"))
        except Exception:
            wr = {}
        if (wr.get("run_id") != run_id
                or wr.get("request_id") != receipt.get("request_id")
                or wr.get("nonce") != receipt.get("nonce")):
            errors.append("WORKER_RECEIPT_RUN_BINDING_MISMATCH")
        if cfg_sha and wr.get("config_sha256") != cfg_sha:
            errors.append("WORKER_RECEIPT_CONFIG_SHA_MISMATCH")
        if str(wr.get("codex_exe_sha256") or "") != str((cfg or {}).get("codex_exe_sha256") or ""):
            errors.append("WORKER_RECEIPT_CODEX_SHA_MISMATCH")
        wr_caller = wr.get("caller") if isinstance(wr.get("caller"), dict) else {}
        wr_exec = wr.get("executor") if isinstance(wr.get("executor"), dict) else {}
        if (wr.get("kind") != "AES_R23_CUSTODY_WORKER_RECEIPT"
                or (wr.get("orchestrator") or {}).get("principal") != "NT AUTHORITY\\SYSTEM"
                or "AESRunWriter" not in str(wr_exec.get("principal") or "")
                or str(wr_caller.get("sid") or "") not in main_sids
                or str(wr_exec.get("sid") or "") != str((cfg or {}).get("writer_sid") or "")):
            errors.append("WORKER_RECEIPT_IDENTITY_INVALID")
        if (wr.get("api_key") or {}).get("written_to_disk") is not False or \
                (wr.get("api_key") or {}).get("leak_detected") is not False:
            errors.append("API_KEY_POLICY_VIOLATION")
        if (wr.get("timeline") or {}).get("oracle_frozen_at") and \
                (wr.get("timeline") or {}).get("host_spawned_at") and \
                str((wr.get("timeline") or {}).get("oracle_frozen_at")) > \
                str((wr.get("timeline") or {}).get("host_spawned_at")):
            errors.append("ORACLE_FREEZE_AFTER_HOST_SPAWN")
    seal_entry = receipt.get("seal") if isinstance(receipt.get("seal"), dict) else {}
    sp = _safe_ref(root, seal_entry.get("ref"), "SEAL", errors)
    if sp.is_file():
        try:
            seal_doc = json.loads(sp.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            seal_doc = {}
        if (seal_doc.get("kind") != "AES_R23_CUSTODY_SEAL"
                or seal_doc.get("run_id") != run_id
                or seal_doc.get("writer_write_revoked") is not True):
            errors.append("SEAL_RECEIPT_INVALID")
        seal_artifacts = seal_doc.get("artifacts")
        if not isinstance(seal_artifacts, list) or not seal_artifacts:
            errors.append("SEAL_ARTIFACTS_MISSING")
        else:
            for art in seal_artifacts:
                if not isinstance(art, dict):
                    errors.append("SEAL_ARTIFACT_ROW_INVALID")
                    continue
                ap = _safe_ref(root, art.get("ref"), "SEAL_ARTIFACT", errors)
                if not ap.is_file():
                    errors.append(f"SEAL_ARTIFACT_MISSING:{art.get('ref')}")
                elif (sha256_file(ap) != art.get("sha256")
                      or ap.stat().st_size != art.get("bytes")):
                    errors.append(f"SEAL_ARTIFACT_HASH_MISMATCH:{art.get('ref')}")
    if (receipt.get("api_key") or {}).get("leak_detected") is not False:
        errors.append("API_KEY_POLICY_VIOLATION")
    # diff + oracle artifacts.
    diff = receipt.get("diff") if isinstance(receipt.get("diff"), dict) else {}
    if not diff.get("changed_count"):
        errors.append("NO_ARTIFACT_DIFF")
    for art in receipt.get("artifacts") or []:
        if not isinstance(art, dict):
            errors.append("ARTIFACT_ROW_INVALID")
            continue
        ap = _safe_ref(ws, art.get("path"), "ARTIFACT", errors)
        if not ap.is_file():
            errors.append(f"ARTIFACT_MISSING:{art.get('path')}")
        elif sha256_file(ap) != art.get("sha256"):
            errors.append(f"ARTIFACT_HASH_MISMATCH:{art.get('path')}")
        protected_paths.append(ap)
        if art.get("ok") is not True:
            errors.append(f"ARTIFACT_ORACLE_FAIL:{art.get('path')}")
    if receipt.get("budget_caps") == G0_CALIBRATED_HARD_CAPS:
        if receipt.get("budget_calibration") != G0_CALIBRATED_META:
            errors.append("BUDGET_CALIBRATION_MISMATCH")
    elif receipt.get("budget_caps") == PEV3_CALIBRATED_HARD_CAPS:
        if receipt.get("budget_calibration") != PEV3_CALIBRATED_META:
            errors.append("BUDGET_CALIBRATION_MISMATCH")
    else:
        errors.append("BUDGET_CAPS_MISMATCH")
    for q in protected_paths:
        if _is_reparse_point(q):
            errors.append(f"PROTECTED_PATH_REPARSE_POINT:{q.name}")
    allowed_owners = {"S-1-5-18", "S-1-5-32-544"}
    writer_sid = str((cfg or {}).get("writer_sid") or "")
    if writer_sid.startswith("S-"):
        allowed_owners.add(writer_sid)
    errors.extend(_protected_acl_errors(protected_paths, main_sids, allowed_owners))
    return {
        "ok": not errors, "errors": sorted(set(errors)),
        "run_id": receipt.get("run_id"), "status": receipt.get("status"),
        "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False,
        "technical_pass": receipt.get("technical_pass"),
        "owner_acceptance": effective_owner,
        "legacy_acceptance_semantics": "technical_pass" not in receipt,
        "owner_acceptance_verified": owner_verified,
        "private_deliverable_accepted": bool(
            "technical_pass" in receipt
            and receipt.get("technical_pass") is True
            and effective_owner == "ACCEPTED" and owner_verified
            and receipt.get("private_deliverable_accepted") is True
            and receipt.get("consequence_card_digest")),
        "closure_eligible": bool("technical_pass" in receipt
                                 and receipt.get("technical_pass") is True
                                 and effective_owner == "ACCEPTED"
                                 and owner_verified
                                 and receipt.get("consequence_card_digest")),
        "public_release": False,
    }


run_goal = _run_goal_v2


__all__ = [
    "RUN_KIND",
    "canonical_digest",
    "diff_snapshots",
    "load_goal",
    "normalize_oracle",
    "run_goal",
    "snapshot_workspace",
    "verify_oracle_custody",
    "verify_run_receipt",
]
