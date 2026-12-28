#!/usr/bin/env python3
"""Shared, deterministic helpers for the L1/L2 lite + L3 fleet construction ticket.

Claim ceiling: TEST_ENV_ONLY. No secret value is ever read into a receipt.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

COMMISSION_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"
GOAL_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28"
PLAN_ID = "P-SWNF-GENIE-L1L2-L3-FLEET-R2"
SEGMENT_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28"
TRACK_ID = "fleet-l1l2-l3"
ACTOR = "codex-main"

CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
STANDARD_VERSION = "PRIVATE-ENOUGH-STANDARD-v3"
STANDARD_SHA256 = "3f1abb48267978863c60d8bc82511255822b2cd17b4cc55744a7969e9941d05e"
MODEL_ID = "deepseek-v4.1-flash"
CANONICAL_MODEL_ID = "deepseek/deepseek-v4.1-flash-1214"
DISPLAY_MODEL = "DeepSeek V4.1 Flash 1214"
SAME_MODEL_BOUNDED = True

_DETECTED_AES_ROOT = Path(__file__).resolve().parents[3]
AES_ROOT = Path(os.environ.get("SWNF_AES_WORKSPACE", str(_DETECTED_AES_ROOT)))
_DETECTED_E12_ROOT = AES_ROOT.parent / "E12 & SUNF-VNMCE_Workspace"
E12_ROOT = Path(os.environ.get("SWNF_E12_WORKSPACE", str(_DETECTED_E12_ROOT)))
SWNF_WS = E12_ROOT / "SWNF_Workspace"
SHARED_LEDGER = Path(os.environ.get(
    "SWNF_SHARED_LEDGER",
    str(SWNF_WS / "SHARED-RECEIPT-ACCOUNT.jsonl"),
))
CONSTRUCTION = AES_ROOT / "construction" / COMMISSION_ID
L1L2_DIR = AES_ROOT / "fleet" / "l1l2-lite"
SEAT3_DIR = AES_ROOT / "fleet" / "seat3-opencode"
SEAT2_DIR = AES_ROOT / "fleet" / "seat2-claude-code"
STABLE_MOUNT = SEAT2_DIR / "mount" / "aes-stable-1.1.2"
STANDARD_BASIS = Path(os.environ.get(
    "SWNF_STANDARD_BASIS",
    str(
        AES_ROOT
        / "research"
        / "aes-private-enough-v2-final-ckrs-2026-12-28-01"
        / "PRIVATE-ENOUGH-STANDARD-v3.md"
    ),
))

EVIDENCE = CONSTRUCTION / "evidence"
CONTROL = CONSTRUCTION / "control"

AES_COMPONENTS = {
    "aes": {
        "version": "1.1.2",
        "files": 766,
        "tree_canonical_sha256": "ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c",
        "path": STABLE_MOUNT / "aes",
    },
    "ckrs": {
        "version": "0.9.0",
        "files": 58,
        "tree_canonical_sha256": "c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072",
        "path": STABLE_MOUNT / "ckrs",
    },
    "pa-ases-blueprint-compiler": {
        "version": "0.6.1",
        "files": 60,
        "tree_canonical_sha256": "058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119",
        "path": STABLE_MOUNT / "pa-ases-blueprint-compiler",
    },
    "pa-ases-fde-stack": {
        "version": "0.5.1",
        "files": 62,
        "tree_canonical_sha256": "00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b",
        "path": STABLE_MOUNT / "pa-ases-fde-stack",
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def digest_obj(obj: Any) -> str:
    return "sha256:" + sha256_text(canonical_json(obj))


def sha256_file(path: Path | str) -> str:
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_ref(path: Path | str, *, base: Path | None = None) -> dict[str, Any]:
    p = Path(path)
    ref: dict[str, Any] = {
        "path": str(p),
        "bytes": p.stat().st_size,
        "sha256": sha256_file(p),
    }
    if base is not None:
        try:
            ref["relpath"] = p.resolve().relative_to(base.resolve()).as_posix()
        except Exception:
            pass
    return ref


def read_json(path: Path | str) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path | str, obj: Any) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp-" + uuid.uuid4().hex[:8])
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, p)
    return p


def write_text(path: Path | str, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def append_jsonl(path: Path | str, obj: Any) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = (canonical_json(obj) + "\n").encode("utf-8")
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)


def tree_mapping(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def tree_canonical_sha256(root: Path) -> tuple[int, str]:
    mapping = tree_mapping(root)
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode()
    return len(mapping), sha256_bytes(payload)


def verify_aes_stable() -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    ok = True
    for name, expected in AES_COMPONENTS.items():
        root: Path = expected["path"]
        if not root.is_dir():
            rows.append({
                "name": name,
                "ok": False,
                "error": f"missing: {root}",
                "expected": {k: v for k, v in expected.items() if k != "path"},
            })
            ok = False
            continue
        files, digest = tree_canonical_sha256(root)
        row_ok = (
            files == expected["files"]
            and digest == expected["tree_canonical_sha256"]
        )
        ok = ok and row_ok
        rows.append({
            "name": name,
            "version": expected["version"],
            "files": files,
            "expected_files": expected["files"],
            "tree_canonical_sha256": digest,
            "expected_tree_canonical_sha256": expected["tree_canonical_sha256"],
            "match": row_ok,
            "path": str(root),
        })
    return {
        "schema": "AES_STABLE_1_1_2_PIN_VERIFY_V1",
        "created_at_utc": utc_now(),
        "ok": ok,
        "stable_only": True,
        "candidate_used": False,
        "components": rows,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
    }


def standard_ref() -> dict[str, Any]:
    exists = STANDARD_BASIS.is_file()
    observed = sha256_file(STANDARD_BASIS) if exists else None
    return {
        "version": STANDARD_VERSION,
        "sha256": STANDARD_SHA256,
        "path": str(STANDARD_BASIS),
        "exists": exists,
        "observed_sha256": observed,
        "match": exists and observed == STANDARD_SHA256,
    }


def run_process(
    argv: list[str],
    *,
    cwd: Path | str,
    evidence_dir: Path | str | None = None,
    stdout_name: str = "stdout.txt",
    stderr_name: str = "stderr.txt",
    timeout: float | None = None,
    extra_env: dict[str, str | None] | None = None,
    stdin_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Run a real child process, preserve raw bytes, never log a full env."""
    cwd_p = Path(cwd)
    env = os.environ.copy()
    if extra_env:
        for k, v in extra_env.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
    started_wall = utc_now()
    started = time.perf_counter()
    timed_out = False
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd_p),
            env=env,
            input=stdin_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        rc = proc.returncode
        out, err = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        rc = 124
        out = exc.stdout or b""
        err = exc.stderr or b""
    duration = round(time.perf_counter() - started, 3)
    rec: dict[str, Any] = {
        "argv": argv,
        "cwd": str(cwd_p),
        "exit_code": rc,
        "timed_out": timed_out,
        "duration_s": duration,
        "started_at_utc": started_wall,
        "finished_at_utc": utc_now(),
        "stdout_bytes": len(out),
        "stderr_bytes": len(err),
        "stdout_sha256": sha256_bytes(out),
        "stderr_sha256": sha256_bytes(err),
    }
    if evidence_dir is not None:
        ev = Path(evidence_dir)
        ev.mkdir(parents=True, exist_ok=True)
        (ev / stdout_name).write_bytes(out)
        (ev / stderr_name).write_bytes(err)
        rec["stdout_path"] = str(ev / stdout_name)
        rec["stderr_path"] = str(ev / stderr_name)
    rec["_stdout"] = out
    rec["_stderr"] = err
    return rec


def public_run_record(rec: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in rec.items() if not k.startswith("_")}


def _read_shared_lines(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception as exc:  # keep parse failure visible to verifier
            rows.append({"_parse_error": str(exc), "_line": i})
    return rows


def own_segment_events(path: Path | str = SHARED_LEDGER) -> list[dict[str, Any]]:
    return [
        ev for ev in _read_shared_lines(Path(path))
        if ev.get("segment_id") == SEGMENT_ID
    ]


def append_shared_event(
    event_type: str,
    payload: dict[str, Any],
    *,
    task_id: str | None = None,
    path: Path | str = SHARED_LEDGER,
) -> dict[str, Any]:
    """Append one event to this ticket's own segment of the shared receipt account.

    Existing lines are never rewritten. Each segment event chains only to the
    previous event of the same segment, so other tracks can append freely.
    """
    ledger = Path(path)
    prior = own_segment_events(ledger)
    seq = len(prior) + 1
    prev = prior[-1].get("event_digest") if prior else "sha256:" + "0" * 64
    body: dict[str, Any] = {
        "schema": "SWNF_SHARED_RECEIPT_EVENT_V1",
        "ts_utc": utc_now(),
        "ts_local": local_now(),
        "track_id": TRACK_ID,
        "segment_id": SEGMENT_ID,
        "ticket_id": COMMISSION_ID,
        "task_id": task_id,
        "actor": ACTOR,
        "event_type": event_type,
        "segment_seq": seq,
        "segment_prev_digest": prev,
        "payload": payload,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
    }
    event = dict(body)
    event["event_digest"] = digest_obj(body)
    line = (canonical_json(event) + "\n").encode("utf-8")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(ledger), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
    try:
        os.write(fd, line)
    finally:
        os.close(fd)
    return event


def verify_shared_segment(path: Path | str = SHARED_LEDGER) -> dict[str, Any]:
    ledger = Path(path)
    rows = _read_shared_lines(ledger)
    errors: list[str] = []
    seg: list[dict[str, Any]] = []
    other = 0
    prev = "sha256:" + "0" * 64
    for idx, ev in enumerate(rows, start=1):
        if ev.get("segment_id") != SEGMENT_ID:
            other += 1
            continue
        seg.append(ev)
        expected_seq = len(seg)
        if ev.get("segment_seq") != expected_seq:
            errors.append(f"segment_seq mismatch at own event {expected_seq}: {ev.get('segment_seq')}")
        if ev.get("segment_prev_digest") != prev:
            errors.append(f"prev digest mismatch at own event {expected_seq}")
        body = {k: v for k, v in ev.items() if k != "event_digest"}
        if digest_obj(body) != ev.get("event_digest"):
            errors.append(f"event digest mismatch at own event {expected_seq}")
        prev = ev.get("event_digest")
    return {
        "schema": "SWNF_SHARED_SEGMENT_VERIFY_V1",
        "verified_at_utc": utc_now(),
        "path": str(ledger),
        "segment_id": SEGMENT_ID,
        "segment_event_count": len(seg),
        "other_segment_line_count": other,
        "head_digest": prev if seg else None,
        "ok": not errors,
        "errors": errors,
        "claim_ceiling": CLAIM_CEILING,
    }


def stable_snapshot_of_paths(paths: Iterable[Path]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in paths:
        if p.is_file():
            out[str(p)] = sha256_file(p)
        elif p.is_dir():
            files, digest = tree_canonical_sha256(p)
            out[str(p)] = f"tree:{files}:{digest}"
    return out


def mask_secret_shapes(text: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for pat_name, pat in {
        "oc_sk": r"oc_sk_[A-Za-z0-9_\-]{12,}",
        "sk_ant": r"sk-ant-[A-Za-z0-9_\-]{12,}",
        "sk_generic": r"\bsk-[A-Za-z0-9_\-]{20,}",
    }.items():
        for m in re.finditer(pat, text):
            hits.append({"pattern": pat_name, "start": m.start(), "end": m.end()})
    return hits
