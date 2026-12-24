#!/usr/bin/env python3
"""C04 slice verifier."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[6]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
KB_SERVER = PRODUCT / "tests" / "knowledge-search" / "connectors" / "fixtures" / "kb_server.py"
POLICY = PRODUCT / "config" / "ckrs" / "knowledge" / "connectors" / "u1-policy.json"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw: Path, name: str, cmd, timeout=120):
    proc = subprocess.run(cmd, cwd=str(PRODUCT), env=ENV, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=False)
    (raw / f"{name}.stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
    (raw / f"{name}.stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
    (raw / f"{name}.exit.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
    return proc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--formal-root", required=True)
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--artifact-rel-dir", required=True)
    a = ap.parse_args()
    art = Path(a.artifact_dir)
    raw = art / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "ok": bool(cond), "detail": str(detail)})
        if not cond:
            raise RuntimeError(f"C04_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/knowledge-search/connectors/test_c04.py"])
    ok("pytest", p.returncode == 0, p.stderr[-300:] or p.stdout[-300:])

    live_url = os.environ.get("CKRS_LIVE_WEB_URL", "").strip()
    if live_url:
        live_out = art / "live-u1"
        p = run(raw, "live_u1_fetch", [
            sys.executable, str(CLI), "web-fetch", "--url", live_url,
            "--config", str(POLICY), "--out", str(live_out)], timeout=45)
        body = json.loads(p.stdout) if p.returncode == 0 else {}
        ok("live_u1_hit",
           p.returncode == 0 and body.get("status") == "HIT"
           and body.get("bytes", 0) > 0
           and body.get("transport_policy", {}).get("method") == "GET"
           and body.get("transport_policy", {}).get("credentials_sent") is False
           and body.get("retrieved_at") and body.get("original_url") == live_url,
           f"status={body.get('status')} bytes={body.get('bytes')}")
        ok("live_u1_raw", (live_out / "web-fetch.json").is_file(),
           "raw web-fetch.json")
    else:
        checks.append({"name": "live_u1_hit", "ok": False,
                       "detail": "CKRS_LIVE_WEB_URL not supplied in this verifier invocation"})

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C04VerificationSummary",
                    "live_web_url_supplied": bool(live_url),
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C04",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            ({"kind": "live-u1",
              "raw": f"{a.artifact_rel_dir}/raw/live_u1_fetch.stdout.txt"}
             if live_url else
             {"kind": "live-u1-not-run",
              "raw": f"{a.artifact_rel_dir}/verification-summary.json"}),
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": sum(
            1 for c in checks if c["ok"]), "live_web_url_supplied": bool(live_url),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
