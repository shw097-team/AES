"""Execute one real read-only lane call through the pinned direct harness and
save the raw provider stdout (usage + compact lane return) as evidence."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p2"
SEAT = ROOT / "fleet/seat2-claude-code"
WRAPPER = SEAT / "claude/claude-seat2.ps1"
SETTINGS = SEAT / "claude/profile-readonly/settings.json"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    src_rel = "AES/AMBP/governance/FOUR-TRANSITION-POINTS.json"
    src = ROOT / src_rel
    src_sha = sha(src)
    slice_input = {
        "objective": "P2 lane: read-only compact check of a pinned governance manifest",
        "scope": [src_rel],
        "known_sources": [{"path": src_rel, "sha256": src_sha}],
        "acceptance_digest": hashlib.sha256(b"p2-lane-provider-acceptance").hexdigest(),
        "intent": "read the listed source and return a compact lane-return JSON only",
        "constraints": [
            "read-only tools only",
            "compact JSON return only",
            "never include full source text",
            "TEST_ENV_ONLY",
        ],
        "output_schema": {
            "verdict": "PASS|FAIL|PARTIAL|BLOCKED",
            "evidence_refs": "list of known source path strings",
        },
        "required_schemas": ["tool", "security"],
        "allowed_tools": ["read", "glob", "grep"],
        "role": "read_only",
        "full_context": "FULL-CONTEXT-SHOULD-NOT-BE-SENT-" * 200,
    }
    (CON / "evidence/T05").mkdir(parents=True, exist_ok=True)
    (CON / "evidence/T05/LANE-SLICE-INPUT.json").write_text(
        json.dumps(slice_input, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    brief = (
        "# P2 read-only lane task\n\n"
        "Read only the listed known source file. Return ONLY one compact JSON object, "
        "no markdown, no prose.\n\n"
        f"- objective: {slice_input['objective']}\n"
        f"- scope: {src_rel}\n"
        f"- known source sha256: {src_sha}\n"
        "- constraints: read-only; compact; never include file text; TEST_ENV_ONLY\n"
        "- output JSON schema exactly:\n"
        f'  {{"verdict":"PASS","evidence_refs":["{src_rel}"],"artifacts":[],'
        '"unresolved":[],"limitations":["TEST_ENV_ONLY"]}\n'
        "Use verdict PASS if the file exists and is readable; otherwise FAIL/PARTIAL/BLOCKED. "
        "evidence_refs must contain the exact path string above.\n"
    )
    brief_p = CON / "evidence/T05/LANE-BRIEF.md"
    brief_p.write_text(brief, encoding="utf-8", newline="\n")
    cfg = Path(tempfile.mkdtemp(prefix="p2_lane_cfg_"))
    shutil.copyfile(SETTINGS, cfg / "settings.json")
    prompt = (
        "Follow the lane brief appended to your system prompt. Use only read-only "
        "tools to inspect the listed source and return ONLY the compact JSON object.")
    argv = [
        PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(WRAPPER),
        "-ReadOnly", "-ConfigDir", str(cfg),
        "--print", "--output-format", "json", "--model", "deepseek-v4.1-flash",
        "--max-turns", "12", "--tools", "Read,Glob,Grep",
        "--append-system-prompt-file", str(brief_p),
        "--no-session-persistence", "--strict-mcp-config", prompt,
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["DO_NOT_TRACK"] = "1"
    env["ORCA_TELEMETRY_DISABLED"] = "1"
    cp = subprocess.run(argv, cwd=str(ROOT), env=env, capture_output=True,
                        text=True, encoding="utf-8", errors="replace", timeout=1800)
    shutil.rmtree(cfg, ignore_errors=True)
    EV.mkdir(parents=True, exist_ok=True)
    raw_p = EV / "LANE-PROVIDER-RAW.stdout.json"
    err_p = EV / "LANE-PROVIDER-RAW.stderr.txt"
    exit_p = EV / "LANE-PROVIDER-RAW.exit.txt"
    raw_p.write_text(cp.stdout, encoding="utf-8", newline="\n")
    err_p.write_text(cp.stderr, encoding="utf-8", newline="\n")
    exit_p.write_text(str(cp.returncode) + "\n", encoding="ascii")
    invocation = {
        "schema_version": 1,
        "kind": "AES_P2_LANE_PROVIDER_INVOCATION",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "harness": "Claude Code 2.1.314 read-only direct CLI via OpenCode Go",
        "model": "deepseek-v4.1-flash",
        "argv": argv,
        "brief_ref": str(brief_p.relative_to(ROOT)).replace("\\", "/"),
        "brief_sha256": sha(brief_p),
        "settings_sha256": sha(SETTINGS),
        "raw_stdout_ref": "evidence/p2/LANE-PROVIDER-RAW.stdout.json",
        "raw_stdout_sha256": sha(raw_p),
        "exit_code": cp.returncode,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    (CON / "evidence/T05/LANE-PROVIDER-INVOCATION.json").write_text(
        json.dumps(invocation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "exit_code": cp.returncode,
        "raw_stdout_bytes": len(cp.stdout),
        "raw_stdout_ref": "AES/evidence/p2/LANE-PROVIDER-RAW.stdout.json",
    }, ensure_ascii=False, indent=2))
    return 0 if cp.returncode == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
