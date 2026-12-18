#!/usr/bin/env python3
"""Run the pre-registered v0.5.0 vs Native public-RFC dev pilot.

The driver starts a loopback model router, prepares fresh isolated CODEX_HOME
directories, runs one pre-registered task at a time (both arms in parallel),
and removes copied auth files after all cells finish. It never prints or logs
credential contents. Public RFC corpus files are copied into each cell work
directory and excluded from delivered artifacts when unchanged.
"""

from __future__ import annotations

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


ROOT = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\ckrs-v05-upgrade-2026.12.19"
)
PRODUCT = ROOT / "product"
RESEARCH = PRODUCT / "research" / "v0.5.0-outcome-closure-2026.12.19"
PROTOCOL = RESEARCH / "ab_rfc_pilot_2026-12-19"
RUN_ID = os.environ.get("CKRS_RFC_RUN_ID", "r3")
RUN_ROOT = ROOT / f"ab_rfc_pilot_2026-12-19_{RUN_ID}"
RUNNER = PROTOCOL / "run_fair_ab.py"
TASKS_PATH = PROTOCOL / "tasks.json"
PROMPTS_PATH = PROTOCOL / "prompts.json"
MANIFEST_PATH = PROTOCOL / "protocol-manifest.json"

CORPUS = Path(
    r"C:\Projects\Agent_Workspace\CKRS_Workspace\work"
    r"\research-capability-formal-v2-2026.12.18\corpus"
)
ROUTER = Path(r"C:\Users\user\.codex\desktop-model-router")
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
PLUGIN_VERSION = "0.5.0"
MODEL = "opencode-go/deepseek-v4.1-flash"
MODEL_PROVIDER = "desktop_router"
REASONING_EFFORT = "high"
HEALTH_URL = "http://127.0.0.1:10102/healthz"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def minimal_config() -> str:
    catalog = str(CATALOG).replace("\\", "\\\\")
    return f'''model = "{MODEL}"
model_provider = "{MODEL_PROVIDER}"
model_reasoning_effort = "{REASONING_EFFORT}"
service_tier = "default"
model_catalog_json = "{catalog}"

[model_providers.desktop_router]
name = "Desktop Model Router"
base_url = "http://127.0.0.1:10102/v1"
wire_api = "responses"
requires_openai_auth = true
supports_websockets = false

[features]
apps = false
js_repl = false
prefer_mxc = true
windows_sandbox_service = true

[windows]
sandbox = "elevated"
'''


def verify_protocol() -> dict:
    manifest = read_json(MANIFEST_PATH)
    files = manifest.get("files") or {}
    if not files:
        raise SystemExit("protocol manifest has no files")
    for rel, expected in files.items():
        path = PROTOCOL / rel
        if not path.is_file():
            raise SystemExit(f"protocol file missing: {rel}")
        actual = sha256_file(path)
        if actual != expected:
            raise SystemExit(
                f"protocol hash mismatch for {rel}: {actual} != {expected}")
    return manifest


def verify_corpus(tasks_doc: dict) -> None:
    expected = {
        row["file"]: row["sha256"]
        for row in tasks_doc.get("corpus_files", [])
    }
    if not expected:
        raise SystemExit("tasks.json has no corpus manifest")
    for name, digest in expected.items():
        path = CORPUS / name
        if not path.is_file():
            raise SystemExit(f"corpus file missing: {path}")
        actual = sha256_file(path)
        if actual != digest:
            raise SystemExit(
                f"corpus hash mismatch for {name}: {actual} != {digest}")


def health_ready() -> bool:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=1) as resp:
            return resp.status == 200
    except Exception:
        return False


def router_health() -> dict | None:
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:10102/router/health", timeout=2) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def prepare_homes(task_ids: list[str]) -> list[Path]:
    homes: list[Path] = []
    for task_id in task_ids:
        for prefix in ("native", "ckrs"):
            home = RUN_ROOT / "tasks" / task_id / "homes" / f"{prefix}-01"
            home.mkdir(parents=True, exist_ok=False)
            (home / "config.toml").write_text(
                minimal_config(), encoding="utf-8", newline="\n")
            shutil.copyfile(MAIN_AUTH, home / "auth.json")
            homes.append(home)
    return homes


def resolve_codex_command() -> str:
    if os.name == "nt":
        return shutil.which("codex.cmd") or shutil.which("codex") or "codex"
    return shutil.which("codex") or "codex"


def command_argv(codex_cmd: str, args: list[str]) -> list[str]:
    if codex_cmd.lower().endswith(".py"):
        return [sys.executable, "-B", codex_cmd, *args]
    if os.name == "nt" and codex_cmd.lower().endswith((".cmd", ".bat")):
        cmdline = subprocess.list2cmdline([codex_cmd, *args])
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", cmdline]
    return [codex_cmd, *args]


def run_runtime_probe() -> dict:
    """Prewarm/verify the per-run sandbox helper without counting as a cell."""
    base = RUN_ROOT / "preflight" / "runtime_probe"
    home = base / "home"
    work = base / "work"
    tmp = base / "tmp"
    for d in (home, work, tmp):
        d.mkdir(parents=True, exist_ok=False)
    (home / "config.toml").write_text(
        minimal_config(), encoding="utf-8", newline="\n")
    shutil.copyfile(MAIN_AUTH, home / "auth.json")
    env = os.environ.copy()
    env.update({
        "CODEX_HOME": str(home),
        "TEMP": str(tmp),
        "TMP": str(tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    })
    prompt = "請執行 shell 指令 `Write-Output RUNTIME_READY`，只回覆輸出內容。"
    codex_cmd = resolve_codex_command()
    args = [
        "exec", "-C", str(work), "--skip-git-repo-check",
        "--json", "--color", "never", "--approve-for-me",
        "-o", str(base / "last.txt"), "-",
    ]
    try:
        proc = subprocess.run(
            command_argv(codex_cmd, args), cwd=str(work), env=env,
            input=prompt, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=240, check=False,
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        (base / "stdout.jsonl").write_text(stdout, encoding="utf-8")
        (base / "stderr.txt").write_text(stderr, encoding="utf-8")
        last_path = base / "last.txt"
        last = last_path.read_text(
            encoding="utf-8", errors="replace") if last_path.is_file() else ""
        provisioning = stdout.count("provisioning service is unavailable")
        package_identity = stdout.count(
            "registered Core process has no package identity")
        ok = bool(
            proc.returncode == 0 and provisioning == 0
            and package_identity == 0 and "RUNTIME_READY" in last
        )
        result = {
            "schema_version": 1,
            "kind": "RFCDevPilotRuntimeProbe",
            "codex_cmd": codex_cmd,
            "returncode": proc.returncode,
            "provisioning_failures": provisioning,
            "package_identity_failures": package_identity,
            "last_message": last[:500],
            "ok": ok,
        }
        write_json(base / "runtime-probe.json", result)
        return result
    finally:
        try:
            (home / "auth.json").unlink()
        except OSError:
            pass


def main() -> int:
    if RUN_ROOT.exists():
        raise SystemExit(f"run root already exists: {RUN_ROOT}")
    if not RUNNER.is_file():
        raise SystemExit(f"runner missing: {RUNNER}")
    if not MAIN_AUTH.is_file():
        raise SystemExit(f"Codex auth missing: {MAIN_AUTH}")
    existing_health = router_health() if health_ready() else None
    reuse_existing = bool(
        existing_health
        and existing_health.get("ready") is True
        and MODEL in (existing_health.get("goModels") or [])
    )
    if health_ready() and not reuse_existing:
        raise SystemExit(
            "port 10102 serves an unexpected/unknown router; refusing to "
            "reuse it")
    if not reuse_existing and (
            not OPENCODE_KEY.is_file() or not BUN.is_file()):
        raise SystemExit("required router/key prerequisite file missing")

    manifest = verify_protocol()
    tasks_doc = read_json(TASKS_PATH)
    prompts_doc = read_json(PROMPTS_PATH)
    verify_corpus(tasks_doc)
    task_ids = [t["task_id"] for t in tasks_doc["tasks"]]
    prompts_by_task = prompts_doc["tasks"]
    if sorted(prompts_by_task) != sorted(task_ids):
        raise SystemExit("prompts/tasks mismatch")

    logs = RUN_ROOT / "logs"
    tmp = logs / "tmp"
    control = RUN_ROOT / "control"
    for d in (logs, tmp, control):
        d.mkdir(parents=True, exist_ok=True)

    homes: list[Path] = []
    meta = {
        "schema_version": 1,
        "kind": "RFCDevPilotExecution",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "product_commit": subprocess.run(
            ["git", "-C", str(PRODUCT), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True).stdout.strip(),
        "product_version": PLUGIN_VERSION,
        "model": MODEL,
        "model_provider": MODEL_PROVIDER,
        "reasoning_effort": REASONING_EFFORT,
        "task_ids": task_ids,
        "protocol_manifest_sha256": sha256_file(MANIFEST_PATH),
        "run_root_ref": RUN_ROOT.name,
        "credentials_removed_after_run": False,
        "router_ready": False,
        "task_results": {},
    }

    router_log = logs / "router.log"

    router = None
    try:
        homes = prepare_homes(task_ids)
        if reuse_existing:
            meta["router_mode"] = "reused_authorized_loopback"
            meta["existing_router_health"] = existing_health
            meta["router_ready"] = True
        else:
            meta["router_mode"] = "started_child_router"
            router_env = os.environ.copy()
            router_env["CODEX_HOME"] = str(ROUTER / "runtime-codex")
            router_env["OPENCODEX_HOME"] = str(ROUTER)
            router_env["ROUTER_CATALOG_PATH"] = str(CATALOG)
            router_env["ROUTER_PORT"] = "10102"
            router_env["OPENCODE_GO_API_KEY"] = OPENCODE_KEY.read_text(
                encoding="utf-8").strip().lstrip("\ufeff")
            router = subprocess.Popen(
                [str(BUN), str(ROUTER / "router.ts")],
                cwd=str(ROUTER), env=router_env,
                stdout=router_log.open("ab"), stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            ready = False
            for _ in range(120):
                if router.poll() is not None:
                    break
                if health_ready():
                    ready = True
                    break
                time.sleep(0.25)
            meta["router_ready"] = ready
            if not ready:
                tail = router_log.read_text(
                    encoding="utf-8", errors="replace")[-1200:] \
                    if router_log.is_file() else ""
                raise SystemExit(f"router not ready; log tail: {tail}")

        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        env["TEMP"] = str(tmp)
        env["TMP"] = str(tmp)

        probe = run_runtime_probe()
        meta["runtime_probe"] = probe
        if not probe.get("ok"):
            raise SystemExit("runtime probe failed; refusing measured cells")

        for task_id in task_ids:
            if (not reuse_existing and router is not None
                    and router.poll() is not None):
                meta["task_results"][task_id] = {
                    "runner_exit": None,
                    "error": "router exited before task",
                }
                break
            task_prompts = prompts_by_task[task_id]
            prompt_path = control / f"prompts_{task_id}.json"
            write_json(prompt_path, {
                "schema_version": 1,
                "task_id": task_id,
                "plugin_version": PLUGIN_VERSION,
                "arms": {
                    "native": task_prompts["native"],
                    "ckrs": task_prompts["ckrs"],
                },
                "repeats_per_arm": 1,
                "judges": 2,
            })
            homes_root = RUN_ROOT / "tasks" / task_id / "homes"
            preflight_out = RUN_ROOT / "preflight" / task_id
            preflight_cmd = [
                sys.executable, "-B", str(RUNNER),
                "--homes-root", str(homes_root),
                "--out-root", str(preflight_out),
                "--product", str(PRODUCT),
                "--prompts", str(prompt_path),
                "--seed-dir", str(CORPUS),
                "--repeats", "1",
                "--install-ckrs",
                "--check-only",
            ]
            pf = subprocess.run(
                preflight_cmd, cwd=str(PRODUCT), env=env,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=600, check=False)
            (logs / f"preflight_{task_id}.stdout.txt").write_text(
                pf.stdout or "", encoding="utf-8")
            (logs / f"preflight_{task_id}.stderr.txt").write_text(
                pf.stderr or "", encoding="utf-8")
            if pf.returncode != 0:
                meta["task_results"][task_id] = {
                    "preflight_exit": pf.returncode,
                    "runner_exit": None,
                    "error": "preflight failed",
                }
                continue

            out_root = RUN_ROOT / "tasks" / task_id / "out"
            cmd = [
                sys.executable, "-B", str(RUNNER),
                "--homes-root", str(homes_root),
                "--out-root", str(out_root),
                "--product", str(PRODUCT),
                "--prompts", str(prompt_path),
                "--seed-dir", str(CORPUS),
                "--repeats", "1",
                "--max-parallel", "2",
                "--timeout", "2400",
                "--install-ckrs",
            ]
            started = datetime.now(timezone.utc).isoformat()
            proc = subprocess.run(
                cmd, cwd=str(PRODUCT), env=env,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=7200, check=False)
            finished = datetime.now(timezone.utc).isoformat()
            (logs / f"runner_{task_id}.stdout.txt").write_text(
                proc.stdout or "", encoding="utf-8")
            (logs / f"runner_{task_id}.stderr.txt").write_text(
                proc.stderr or "", encoding="utf-8")
            meta["task_results"][task_id] = {
                "preflight_exit": 0,
                "runner_exit": proc.returncode,
                "started_at": started,
                "finished_at": finished,
                "out_root_ref": out_root.relative_to(RUN_ROOT).as_posix(),
                "summary_present": (out_root / "summary.json").is_file(),
            }
    finally:
        if router is not None:
            router.terminate()
            try:
                router.wait(timeout=5)
            except subprocess.TimeoutExpired:
                router.kill()
        for home in homes:
            auth = home / "auth.json"
            try:
                auth.unlink()
            except OSError:
                pass
        meta["credentials_removed_after_run"] = all(
            not (h / "auth.json").exists() for h in homes)
        meta["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(RUN_ROOT / "run-meta.json", meta)

    exits = [
        meta["task_results"].get(t, {}).get("runner_exit")
        for t in task_ids
    ]
    ok = all(rc == 0 for rc in exits)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
