"""Run one direct Claude Code read-only second-seat delta review round.

Raw stdout/stderr/exit are written directly by the harness; the verdict is
parsed from the raw stdout without human/agent retelling.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p2"
PKT = CON / "external-review-packet"
SEAT = ROOT / "fleet/seat2-claude-code"
WRAPPER = SEAT / "claude/claude-seat2.ps1"
SETTINGS = SEAT / "claude/profile-readonly/settings.json"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def next_round() -> int:
    nums = []
    for p in EV.glob("EXTERNAL-REVIEW-DELTA-ROUND*.stdout.json"):
        try:
            nums.append(int(p.name.split("ROUND", 1)[1].split(".", 1)[0]))
        except Exception:
            pass
    return max(nums or [0]) + 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=None)
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--timeout", type=int, default=3600)
    ap.add_argument("--brief", default=str(PKT / "brief.md"))
    args = ap.parse_args(argv)
    n = args.round or next_round()
    brief_path = Path(args.brief)
    if not brief_path.is_file():
        raise SystemExit(f"brief missing: {brief_path}")
    cfg = Path(tempfile.mkdtemp(prefix=f"p2_seat2_round{n}_"))
    shutil.copyfile(SETTINGS, cfg / "settings.json")
    prompt = (
        "Follow the independent review brief appended to your system prompt. "
        "Use only read-only tools. Read the packet files and return only the "
        "required JSON object with decision, summary, findings, required_actions, "
        "and the mandatory subject_digest and tuned_package_digest binding fields "
        "copied verbatim from the brief.")
    argv_run = [
        PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(WRAPPER),
        "-ReadOnly", "-ConfigDir", str(cfg),
        "--print", "--output-format", "json", "--model", "deepseek-v4.1-flash",
        "--max-turns", str(args.max_turns), "--tools", "Read,Glob,Grep",
        "--append-system-prompt-file", str(brief_path),
        "--no-session-persistence", "--strict-mcp-config", prompt,
    ]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["DO_NOT_TRACK"] = "1"
    env["ORCA_TELEMETRY_DISABLED"] = "1"
    cp = subprocess.run(
        argv_run, cwd=str(ROOT), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=args.timeout)
    EV.mkdir(parents=True, exist_ok=True)
    out_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.stdout.json"
    err_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.stderr.txt"
    exit_p = EV / f"EXTERNAL-REVIEW-DELTA-ROUND{n}.exit.txt"
    out_p.write_text(cp.stdout, encoding="utf-8", newline="\n")
    err_p.write_text(cp.stderr, encoding="utf-8", newline="\n")
    exit_p.write_text(str(cp.returncode) + "\n", encoding="ascii")
    shutil.rmtree(cfg, ignore_errors=True)
    verdict = None
    parse_error = None
    try:
        outer = json.loads(cp.stdout)
        result = outer.get("result")
        if isinstance(result, str):
            # Some harness versions wrap the JSON in markdown fences or prose;
            # only accept a direct JSON object (no repair/transcription).
            result = json.loads(result)
        if isinstance(result, dict) and result.get("decision") in ("PASS", "REJECT"):
            verdict = result
        else:
            parse_error = "NO_DECISION_OBJECT"
    except Exception as exc:
        parse_error = f"{type(exc).__name__}:{exc}"
    summary = {
        "round": n,
        "exit_code": cp.returncode,
        "decision": (verdict or {}).get("decision"),
        "parse_error": parse_error,
        "stdout_ref": str(out_p.relative_to(AES)).replace("\\", "/"),
        "stderr_ref": str(err_p.relative_to(AES)).replace("\\", "/"),
        "exit_ref": str(exit_p.relative_to(AES)).replace("\\", "/"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["decision"] == "PASS" else (3 if summary["decision"] == "REJECT" else 4)


if __name__ == "__main__":
    raise SystemExit(main())
