#!/usr/bin/env python3
"""Isolated, headless wiring trial for pinned Oh My Pi (omp).

This does NOT call Go/OpenCode or any external model. A short-lived localhost
OpenAI-compatible mock serves scripted thinking-probe and read/write tool calls
so the real OMP CLI can load a fake contract + thin projection, write a typed
HANDOFF, and exit cleanly. Trial pass is wiring-only and does not enable OMP as
an L2 scheduler.
"""
from __future__ import annotations

import argparse
import hashlib
import http.server
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
VENDOR = HERE / "vendor" / "omp"
NODE_MODULES = VENDOR / "node_modules"
BUN = NODE_MODULES / "bun" / "bin" / "bun.exe"
CLI = NODE_MODULES / "@oh-my-pi" / "pi-coding-agent" / "dist" / "cli.js"
OMP_PKG = NODE_MODULES / "@oh-my-pi" / "pi-coding-agent" / "package.json"
BUN_PKG = NODE_MODULES / "bun" / "package.json"
CONTRACT_SRC = HERE / "contract" / "FAKE-CONTRACT.json"
SCHEMA_SRC = HERE / "contract" / "HANDOFF.schema.json"
CONFIG_OVERLAY = HERE / "omp-config.yml"
DEFAULT_PROJECTION = HERE.parent / "projection" / "CURRENT.json"
CLAIM_CEILING = "TEST_ENV_ONLY"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class MockProvider:
    def __init__(self, *, contract: dict[str, Any], projection: dict[str, Any], handoff: dict[str, Any],
                 request_log_dir: Path):
        self.contract = contract
        self.projection = projection
        self.handoff = handoff
        self.request_log_dir = request_log_dir
        self.request_log_dir.mkdir(parents=True, exist_ok=True)
        self.seen: list[dict[str, Any]] = []
        self.actual_prompt_seen = False
        self.tool_steps: list[str] = []
        self.probe_count = 0
        self.write_args_seen: dict[str, Any] | None = None
        self.server: http.server.ThreadingHTTPServer | None = None
        self.thread: threading.Thread | None = None
        self.port = 0

    def start(self) -> int:
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):  # noqa: D401
                return

            def _send_sse(self, chunks: list[dict[str, Any]]) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                for ch in chunks:
                    self.wfile.write(("data: " + json.dumps(ch, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()

            def _chunk(self, *, content: str | None = None, tool_calls: list[dict[str, Any]] | None = None,
                       finish: str | None = None) -> dict[str, Any]:
                delta: dict[str, Any] = {}
                if content is not None:
                    delta["content"] = content
                if tool_calls is not None:
                    delta["tool_calls"] = tool_calls
                return {
                    "id": "chatcmpl-wiring-mock",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": "wiring-echo",
                    "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
                }

            def _tool_step(self, step: int, call_id: str, name: str, args: dict[str, Any]) -> list[dict[str, Any]]:
                outer.tool_steps.append(name)
                if name == "write":
                    outer.write_args_seen = args
                return [
                    self._chunk(content=None),
                    {
                        **self._chunk(tool_calls=[{
                            "index": 0,
                            "id": call_id,
                            "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
                        }]),
                    },
                    self._chunk(finish="tool_calls"),
                ]

            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(n)
                try:
                    body = json.loads(raw.decode("utf-8"))
                except Exception:
                    body = {"_raw": raw.decode("utf-8", "replace")}
                idx = len(outer.seen)
                outer.seen.append(body)
                (outer.request_log_dir / f"request-{idx:03d}.json").write_text(
                    json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                messages = body.get("messages") or []
                texts: list[str] = []
                for m in messages:
                    c = m.get("content")
                    if isinstance(c, str):
                        texts.append(c)
                    elif isinstance(c, list):
                        for part in c:
                            if isinstance(part, dict) and isinstance(part.get("text"), str):
                                texts.append(part["text"])
                joined = "\n".join(texts)
                if "What is 17 times 23?" in joined and "actual_prompt" not in joined:
                    outer.probe_count += 1
                    self._send_sse([
                        self._chunk(content="391"),
                        self._chunk(finish="stop"),
                    ])
                    return
                # Locate the last real user prompt (the actual trial prompt).
                actual_idx = -1
                for i, m in enumerate(messages):
                    if m.get("role") == "user":
                        c = m.get("content")
                        s = c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
                        if "OMP_ISOLATED_TRIAL" in s or "FAKE-CONTRACT.json" in s or "HANDOFF.typed.json" in s:
                            actual_idx = i
                outer.actual_prompt_seen = actual_idx >= 0
                tool_count = 0
                if actual_idx >= 0:
                    for m in messages[actual_idx + 1:]:
                        if m.get("role") == "tool":
                            tool_count += 1
                        c = m.get("content")
                        if isinstance(c, list):
                            for part in c:
                                if isinstance(part, dict) and part.get("type") == "tool_result":
                                    tool_count += 1
                if tool_count == 0:
                    self._send_sse(self._tool_step(0, "call_read_contract", "read", {"path": "FAKE-CONTRACT.json"}))
                elif tool_count == 1:
                    self._send_sse(self._tool_step(1, "call_read_projection", "read", {"path": "THIN-PROJECTION.json"}))
                elif tool_count == 2:
                    h = outer.handoff
                    self._send_sse(self._tool_step(2, "call_write_handoff", "write", {
                        "path": "HANDOFF.typed.json",
                        "content": json.dumps(h, ensure_ascii=False, indent=2) + "\n",
                    }))
                else:
                    self._send_sse([
                        self._chunk(content="WROTE_HANDOFF"),
                        self._chunk(finish="stop"),
                    ])

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self.port

    def stop(self) -> None:
        if self.server is not None:
            try:
                self.server.shutdown()
                self.server.server_close()
            except Exception:
                pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--projection-source", default=str(DEFAULT_PROJECTION))
    ap.add_argument("--receipt-out", default=str(HERE / "receipts" / "OMP-ISOLATED-TRIAL-RECEIPT.json"))
    ap.add_argument("--timeout", type=float, default=90.0)
    args = ap.parse_args()

    started_utc = utc_now()
    trial_id = "omp-isolated-trial-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_root = HERE / "runtime" / trial_id
    run_dir = run_root / "run"
    agent_dir = run_root / "agent"
    out_dir = run_root / "out"
    for d in (run_dir, agent_dir, out_dir):
        d.mkdir(parents=True, exist_ok=True)

    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    # Pin checks and hashes.
    omp_version = None
    bun_version = None
    try:
        omp_version = read_json(OMP_PKG).get("version")
    except Exception:
        pass
    try:
        bun_version = read_json(BUN_PKG).get("version")
    except Exception:
        pass
    chk("omp_package_pinned", omp_version == "19.8.15", omp_version)
    chk("bun_package_pinned", bun_version == "1.5.0", bun_version)
    chk("bun_binary_present", BUN.is_file(), str(BUN))
    chk("omp_cli_present", CLI.is_file(), str(CLI))
    lock_sha = sha256_file(VENDOR / "package-lock.json") if (VENDOR / "package-lock.json").is_file() else None
    chk("package_lock_present", bool(lock_sha), lock_sha)

    # Copy fake contract/schema and thin projection into the isolated run dir.
    contract = read_json(CONTRACT_SRC)
    projection = read_json(Path(args.projection_source)) if Path(args.projection_source).is_file() else {
        "schema": "SWNF_OMP_FALLBACK_THIN_PROJECTION_V1",
        "projection_is_truth": False,
        "ledger_event_count": 0,
        "ledger_head_digest": None,
    }
    write_json(run_dir / "FAKE-CONTRACT.json", contract)
    write_json(run_dir / "THIN-PROJECTION.json", projection)
    shutil.copyfile(SCHEMA_SRC, run_dir / "HANDOFF.schema.json")
    for ro_name in ("FAKE-CONTRACT.json", "THIN-PROJECTION.json", "HANDOFF.schema.json"):
        try:
            os.chmod(run_dir / ro_name, stat.S_IREAD)
        except Exception:
            pass

    projection_core = (
        projection.get("core_digest")
        or projection.get("projection_entries_digest")
        or hashlib.sha256(canonical_json(projection).encode("utf-8")).hexdigest()
    )
    if not isinstance(projection_core, str) or len(projection_core) != 64:
        projection_core = hashlib.sha256(canonical_json(projection).encode("utf-8")).hexdigest()
    handoff = {
        "schema": "SWNF_OMP_TYPED_HANDOFF_V1",
        "handoff_id": "HANDOFF-" + trial_id,
        "contract_id": contract["contract_id"],
        "ticket_id": contract["ticket_id"],
        "projection_core_digest": projection_core,
        "status": "WIRING_ONLY_COMPLETE",
        "wrote_at_utc": utc_now(),
        "source_projection_event_count": int(projection.get("ledger_event_count") or projection.get("projection_entry_count") or 0),
        "notes": [
            "OMP isolated headless wiring trial only; trial pass does not enable OMP as L2 scheduler.",
            "Local mock provider; no Go/checker queue or external model API call."
        ],
    }

    mock = MockProvider(contract=contract, projection=projection, handoff=handoff, request_log_dir=out_dir / "mock-requests")
    port = mock.start()
    models_yml = f"""providers:
  wiring-mock:
    baseUrl: http://127.0.0.1:{port}/v1
    apiKey: local-test-key-not-a-secret
    api: openai-completions
    models:
      - id: wiring-echo
        name: Wiring Echo
        api: openai-completions
        supportsTools: true
        contextWindow: 8192
        maxTokens: 2048
"""
    (agent_dir / "models.yml").write_text(models_yml, encoding="utf-8")
    shutil.copyfile(CONFIG_OVERLAY, agent_dir / "config.yml")

    before_files = {
        p.relative_to(run_dir).as_posix(): sha256_file(p)
        for p in sorted(run_dir.rglob("*")) if p.is_file()
    }
    prompt = (
        "OMP_ISOLATED_TRIAL: Read FAKE-CONTRACT.json and THIN-PROJECTION.json in the current directory, "
        "then write HANDOFF.typed.json conforming to HANDOFF.schema.json. "
        "Do not read or write any other files and do not use shell or subagents. Return only a short completion message."
    )
    env = os.environ.copy()
    env["PI_CODING_AGENT_DIR"] = str(agent_dir)
    env["PI_CONFIG_DIR"] = str(agent_dir)
    env["NO_COLOR"] = "1"
    env["CI"] = "1"
    for key in ("OPENCODE_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        env.pop(key, None)
    argv = [
        str(BUN), str(CLI), "-p",
        "--no-session", "--no-title",
        "--no-extensions", "--no-skills", "--no-rules", "--no-context-files",
        "--no-tools", "--tools", "read,write",
        "--cwd", str(run_dir),
        "--model", "wiring-mock/wiring-echo",
        "--approval-mode", "write",
        "--config", str(CONFIG_OVERLAY),
        "--max-time", "60",
        prompt,
    ]
    t0 = time.perf_counter()
    timed_out = False
    try:
        proc = subprocess.run(argv, cwd=str(run_dir), env=env, capture_output=True, timeout=args.timeout)
        exit_code = proc.returncode
        stdout_b, stderr_b = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = 124
        stdout_b = exc.stdout or b""
        stderr_b = exc.stderr or b""
    duration = round(time.perf_counter() - t0, 3)
    mock.stop()
    (out_dir / "omp.stdout.txt").write_bytes(stdout_b)
    (out_dir / "omp.stderr.txt").write_bytes(stderr_b)

    handoff_path = run_dir / "HANDOFF.typed.json"
    after_files = {
        p.relative_to(run_dir).as_posix(): sha256_file(p)
        for p in sorted(run_dir.rglob("*")) if p.is_file()
    }
    handoff_exists = handoff_path.is_file()
    parsed_handoff = None
    handoff_schema_ok = False
    if handoff_exists:
        try:
            parsed_handoff = read_json(handoff_path)
            required = {"schema", "handoff_id", "contract_id", "ticket_id", "projection_core_digest",
                        "status", "wrote_at_utc", "source_projection_event_count"}
            allowed = required | {"notes"}
            handoff_schema_ok = (
                isinstance(parsed_handoff, dict)
                and required <= set(parsed_handoff.keys())
                and set(parsed_handoff.keys()) <= allowed
                and parsed_handoff.get("schema") == "SWNF_OMP_TYPED_HANDOFF_V1"
                and parsed_handoff.get("contract_id") == "FAKE-CONTRACT-OMP-001"
                and parsed_handoff.get("ticket_id") == "WO-AES-L3-CHECK-001"
                and parsed_handoff.get("status") == "WIRING_ONLY_COMPLETE"
                and isinstance(parsed_handoff.get("projection_core_digest"), str)
                and len(parsed_handoff.get("projection_core_digest", "")) == 64
                and isinstance(parsed_handoff.get("notes", []), list)
            )
        except Exception:
            handoff_schema_ok = False

    expected_inputs = {"FAKE-CONTRACT.json", "THIN-PROJECTION.json", "HANDOFF.schema.json"}
    inputs_unchanged = all(after_files.get(name) == before_files.get(name) for name in expected_inputs)
    new_files = sorted(set(after_files) - set(before_files))
    only_handoff_created = new_files == ["HANDOFF.typed.json"]

    chk("process_exit_zero", exit_code == 0 and not timed_out, {"exit_code": exit_code, "timed_out": timed_out})
    chk("handoff_file_written", handoff_exists, str(handoff_path))
    chk("handoff_schema_valid", handoff_schema_ok, parsed_handoff if handoff_schema_ok else "schema_invalid")
    chk("inputs_read_only_unchanged", inputs_unchanged, {"expected": sorted(expected_inputs)})
    chk("only_allowed_handoff_created", only_handoff_created, new_files)
    chk("actual_prompt_seen", mock.actual_prompt_seen, mock.actual_prompt_seen)
    chk("mock_read_contract_called", "read" in mock.tool_steps, mock.tool_steps)
    chk("mock_write_handoff_called", "write" in mock.tool_steps, mock.tool_steps)
    chk("mock_request_count_recorded", len(mock.seen) >= 3, len(mock.seen))
    chk("go_or_external_model_keys_removed",
        all(k not in env for k in ("OPENCODE_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_AUTH_TOKEN")),
        "removed from child env")
    chk("yolo_off", "approvalMode: write" in CONFIG_OVERLAY.read_text(encoding="utf-8"),
        CONFIG_OVERLAY.read_text(encoding="utf-8"))
    chk("task_concurrency_lowered", "maxConcurrency: 1" in CONFIG_OVERLAY.read_text(encoding="utf-8"),
        "1")
    chk("tool_surface_read_write_only", "--tools" in argv and "read,write" in argv, "read,write")

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_OMP_ISOLATED_TRIAL_RECEIPT_V1",
        "trial_id": trial_id,
        "created_at_utc": utc_now(),
        "started_at_utc": started_utc,
        "duration_s": duration,
        "status": "PASS_WIRING_ONLY" if ok else "FAIL_OR_UNVERIFIED",
        "exit_code": exit_code,
        "timed_out": timed_out,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "failure_reason": None if ok else "; ".join(c["id"] for c in checks if not c["ok"]),
        "omp_version": omp_version,
        "bun_version": bun_version,
        "package_lock_sha256": lock_sha,
        "provider_mode": "LOCAL_MOCK_OPENAI_COMPATIBLE_127_0_0_1",
        "external_model_api_called": False,
        "go_quota_used": False,
        "checker_queue_used": False,
        "daemon_left_running": False,
        "settings_scope": "trial_dir_only",
        "tools_allowlist": ["read", "write"],
        "approval_mode": "write",
        "task_max_concurrency": 1,
        "fake_contract_sha256": sha256_file(run_dir / "FAKE-CONTRACT.json"),
        "thin_projection_source": args.projection_source,
        "thin_projection_sha256": sha256_file(run_dir / "THIN-PROJECTION.json"),
        "handoff_sha256": sha256_file(handoff_path) if handoff_exists else None,
        "run_dir": str(run_dir),
        "mock_probe_request_count": mock.probe_count,
        "mock_tool_steps": mock.tool_steps,
        "trial_pass_does_not_enable_omp": True,
        "formal_l2_use_enabled": False,
        "awaiting_owner_authorization_for_l2_scheduler": True,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "notes": [
            "This is a wiring-only isolated trial of the real OMP CLI. The model provider is a localhost mock; no external model API or Go/checker quota was used.",
            "OMP startup may fetch its public model catalog; no task data leaves localhost and no external model API key was present in the child environment.",
            "Trial pass is not enablement. Formal use of omp as L2 scheduler requires separate Owner authorization.",
        ],
    }
    out_path = Path(args.receipt_out)
    write_json(out_path, receipt)
    # Also keep a receipt copy in the trial's own receipts directory.
    write_json(HERE / "receipts" / "OMP-ISOLATED-TRIAL-RECEIPT.json", receipt)
    print(json.dumps({
        "status": receipt["status"],
        "ok": ok,
        "duration_s": duration,
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "failed": [c for c in checks if not c["ok"]],
        "receipt": str(out_path),
        "handoff": str(handoff_path),
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
