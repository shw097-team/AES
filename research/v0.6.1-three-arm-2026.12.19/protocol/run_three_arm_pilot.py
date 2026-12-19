#!/usr/bin/env python3
"""Protocol verification, loopback router, runtime probe and runner dispatch."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import run_three_arm as harness


PROTOCOL = Path(__file__).resolve().parent
RUN_ROOT = PROTOCOL.parent
WORKSPACE = RUN_ROOT.parents[1]
CORPUS = WORKSPACE / "work" / "research-capability-formal-v2-2026.12.18" / "corpus"
ROUTER = RUN_ROOT / "router-runtime"
BUN = Path(
    r"C:\Users\user\AppData\Roaming\npm\node_modules"
    r"\@bitkyc08\opencodex\node_modules\@oven\bun-windows-x64-baseline"
    r"\bin\bun.exe"
)
OPENCODE_KEY = Path(
    r"C:\Projects\Agent_Workspace\API KEY\shw097_OPENCODEGO_KEY.txt"
)
MAIN_AUTH = Path(r"C:\Users\user\.codex\auth.json")
CATALOG = ROUTER / "catalog.json"
MODEL = "opencode-go/deepseek-v4.1-flash"
MODEL_PROVIDER = "desktop_router"
REASONING = "high"
HEALTH_URL = "http://127.0.0.1:10103/healthz"
ROUTER_HEALTH = "http://127.0.0.1:10103/router/health"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def health_ready(timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def router_health(timeout: float = 3.0) -> dict | None:
    try:
        with urllib.request.urlopen(ROUTER_HEALTH, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def verify_manifest() -> dict:
    manifest_path = PROTOCOL / "protocol-manifest.json"
    manifest = read_json(manifest_path)
    files = manifest.get("files") or {}
    if not files:
        raise SystemExit("protocol manifest has no files")
    for rel, expected in files.items():
        path = PROTOCOL / rel
        if not path.is_file():
            raise SystemExit(f"protocol file missing: {rel}")
        actual = harness.sha256_file(path)
        if actual != expected:
            raise SystemExit(f"protocol hash mismatch for {rel}: {actual}")
    return manifest


def verify_corpus(tasks_doc: dict) -> None:
    for row in tasks_doc.get("corpus_files", []):
        path = CORPUS / row["file"]
        if not path.is_file():
            raise SystemExit(f"corpus file missing: {path}")
        if harness.sha256_file(path) != row["sha256"]:
            raise SystemExit(f"corpus hash mismatch: {path}")


def run_runtime_probe(base: Path, codex_cmd: str) -> dict:
    base.mkdir(parents=True, exist_ok=False)
    home = base / "home"
    work = base / "work"
    tmp = base / "tmp"
    for d in (home, work, tmp):
        d.mkdir(parents=True)
    (home / "config.toml").write_text(
        harness.minimal_config(
            model=MODEL, provider=MODEL_PROVIDER, reasoning=REASONING,
            catalog=str(CATALOG),
        ),
        encoding="utf-8", newline="\n",
    )
    shutil.copyfile(MAIN_AUTH, home / "auth.json")
    env = {
        **os.environ,
        "CODEX_HOME": str(home),
        "TEMP": str(tmp),
        "TMP": str(tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    prompt = "請執行 shell 指令 `Write-Output RUNTIME_READY`，只回覆輸出內容。"
    args = [
        "exec", "-C", str(work), "--skip-git-repo-check",
        "--json", "--color", "never", "--approve-for-me",
        "-o", str(base / "last.txt"), "-",
    ]
    try:
        result = harness.run_codex(
            codex_cmd, args, env=env, cwd=work,
            stdin_text=prompt, timeout=240,
        )
        stdout = result["stdout"]
        stderr = result["stderr"]
        (base / "stdout.jsonl").write_text(stdout, encoding="utf-8")
        (base / "stderr.txt").write_text(stderr, encoding="utf-8")
        last_path = base / "last.txt"
        last = last_path.read_text(
            encoding="utf-8", errors="replace") if last_path.is_file() else ""
        provisioning = stdout.count("provisioning service is unavailable")
        package_identity = stdout.count(
            "registered Core process has no package identity")
        ok = bool(
            result["returncode"] == 0 and not result["timed_out"]
            and provisioning == 0 and package_identity == 0
            and "RUNTIME_READY" in last
        )
        probe = {
            "schema_version": 1,
            "kind": "ThreeArmRuntimeProbe",
            "codex_cmd": codex_cmd,
            "returncode": result["returncode"],
            "timed_out": result["timed_out"],
            "provisioning_failures": provisioning,
            "package_identity_failures": package_identity,
            "last_message": last[:500],
            "ok": ok,
        }
        write_json(base / "runtime-probe.json", probe)
        return probe
    finally:
        try:
            (home / "auth.json").unlink()
        except OSError:
            pass


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path, required=True)
    parser.add_argument("--task-ids", required=True)
    parser.add_argument("--phase", choices=["preflight", "measurement"],
                        required=True)
    parser.add_argument("--timeout", type=int, default=2400)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--max-parallel", type=int, default=3)
    args = parser.parse_args(argv)
    args.out_root = args.out_root.resolve()
    if args.out_root.exists():
        raise SystemExit(f"out-root already exists: {args.out_root}")
    if not MAIN_AUTH.is_file():
        raise SystemExit("Codex auth missing")
    manifest = verify_manifest()
    tasks_doc = read_json(PROTOCOL / "tasks.json")
    verify_corpus(tasks_doc)
    codex_cmd = harness.resolve_codex_command("codex")

    pilot_tmp = args.out_root.parent / f"_pilot_{args.out_root.name}"
    if pilot_tmp.exists():
        raise SystemExit(f"pilot temp already exists: {pilot_tmp}")
    pilot_tmp.mkdir(parents=True)
    router_log = pilot_tmp / "router.log"
    router_proc = None
    rc = 1
    meta = {
        "schema_version": 1,
        "kind": "ThreeArmPilotExecution",
        "phase": args.phase,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "protocol_manifest_sha256": harness.sha256_file(
            PROTOCOL / "protocol-manifest.json"),
        "model": MODEL,
        "model_provider": MODEL_PROVIDER,
        "reasoning_effort": REASONING,
        "task_ids": [t.strip() for t in args.task_ids.split(",") if t.strip()],
        "repeats": args.repeats,
        "out_root_ref": args.out_root.name,
        "router_ready": False,
        "runtime_probe_ok": False,
        "credentials_removed": False,
    }
    try:
        existing_health = router_health() if health_ready() else None
        reuse_existing = bool(
            existing_health
            and existing_health.get("ready") is True
            and MODEL in (existing_health.get("goModels") or [])
        )
        if health_ready() and not reuse_existing:
            raise SystemExit("port 10103 serves an unexpected router")
        if not reuse_existing:
            if not OPENCODE_KEY.is_file() or not BUN.is_file():
                raise SystemExit("router key or bun executable missing")
            router_env = {
                **os.environ,
                "CODEX_HOME": str(ROUTER / "runtime-codex"),
                "OPENCODEX_HOME": str(ROUTER),
                "ROUTER_CATALOG_PATH": str(CATALOG),
                "ROUTER_PORT": "10103",
                "OPENCODE_GO_API_KEY": OPENCODE_KEY.read_text(
                    encoding="utf-8").strip().lstrip("\ufeff"),
            }
            with router_log.open("ab") as log_fh:
                router_proc = subprocess.Popen(
                    [str(BUN), str(ROUTER / "router.ts")],
                    cwd=str(WORKSPACE), env=router_env,
                    stdout=log_fh, stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            ready = False
            for _ in range(160):
                if router_proc.poll() is not None:
                    break
                if health_ready():
                    ready = True
                    break
                time.sleep(0.25)
            if not ready:
                tail = router_log.read_text(
                    encoding="utf-8", errors="replace")[-1200:] \
                    if router_log.is_file() else ""
                raise SystemExit(f"router not ready; log tail: {tail}")
            meta["router_mode"] = "started_child_router"
        else:
            meta["router_mode"] = "reused_authorized_loopback"
            meta["existing_router_health"] = existing_health
        meta["router_ready"] = True

        probe = run_runtime_probe(pilot_tmp / "runtime_probe", codex_cmd)
        meta["runtime_probe_ok"] = bool(probe.get("ok"))
        if not probe.get("ok"):
            raise SystemExit("runtime probe failed; refusing measured cells")

        cmd = [
            sys.executable, "-B", str(PROTOCOL / "run_three_arm.py"),
            "--out-root", str(args.out_root),
            "--protocol", str(PROTOCOL),
            "--arms-config", str(PROTOCOL / "arms-config.json"),
            "--workspace-root", str(WORKSPACE),
            "--corpus", str(CORPUS),
            "--auth-source", str(MAIN_AUTH),
            "--task-ids", args.task_ids,
            "--repeats", str(args.repeats),
            "--codex-cmd", codex_cmd,
            "--timeout", str(args.timeout),
            "--max-parallel", str(args.max_parallel),
            "--catalog", str(CATALOG),
            "--model", MODEL,
            "--model-provider", MODEL_PROVIDER,
            "--reasoning", REASONING,
            "--phase", args.phase,
        ]
        started = datetime.now(timezone.utc).isoformat()
        proc = subprocess.run(
            cmd, cwd=str(WORKSPACE), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=args.timeout * 12,
            check=False,
        )
        finished = datetime.now(timezone.utc).isoformat()
        meta["runner_started_at"] = started
        meta["runner_finished_at"] = finished
        meta["runner_returncode"] = proc.returncode
        meta["runner_stdout_sha256"] = hashlib.sha256(
            (proc.stdout or "").encode("utf-8", "replace")).hexdigest()
        meta["runner_stderr_sha256"] = hashlib.sha256(
            (proc.stderr or "").encode("utf-8", "replace")).hexdigest()
        if args.out_root.exists():
            (args.out_root / "logs").mkdir(exist_ok=True)
            (args.out_root / "logs" / "runner.stdout.txt").write_text(
                proc.stdout or "", encoding="utf-8")
            (args.out_root / "logs" / "runner.stderr.txt").write_text(
                proc.stderr or "", encoding="utf-8")
            (args.out_root / "preflight").mkdir(exist_ok=True)
            write_json(
                args.out_root / "preflight" / "runtime_probe.json", probe)
            if router_log.is_file():
                shutil.copyfile(
                    router_log, args.out_root / "logs" / "router.log")
        if proc.returncode != 0:
            print((proc.stderr or "")[-3000:], file=sys.stderr)
        rc = proc.returncode
    finally:
        if router_proc is not None:
            router_proc.terminate()
            try:
                router_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                router_proc.kill()
        meta["finished_at"] = datetime.now(timezone.utc).isoformat()
        if args.out_root.exists():
            write_json(args.out_root / "run-meta.json", meta)
            probe_copy = args.out_root / "preflight" / "runtime_probe.json"
            meta["runtime_probe_recorded"] = probe_copy.is_file()
            write_json(args.out_root / "run-meta.json", meta)
            # Check no copied credentials were left in homes/probe.
            leftover = [
                str(p.relative_to(args.out_root))
                for p in args.out_root.rglob("auth.json")
            ]
            meta["credentials_removed"] = not leftover
            meta["credential_leftovers"] = leftover
            write_json(args.out_root / "run-meta.json", meta)
        if meta.get("runtime_probe_ok"):
            shutil.rmtree(pilot_tmp, ignore_errors=True)
        else:
            print(f"preserved failed pilot artifacts: {pilot_tmp}", file=sys.stderr)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
