#!/usr/bin/env python3
"""C06 slice verifier."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import subprocess
from datetime import date, timedelta
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[6]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw: Path, name: str, cmd, timeout=90):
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
            raise RuntimeError(f"C06_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/research/specialists/test_c06.py"])
    ok("pytest", p.returncode == 0, p.stderr[-300:] or p.stdout[-300:])
    live = os.environ.get("CKRS_LIVE_SPECIALISTS") == "1"
    live_checks = []
    if live:
        # Repo Issue/PR/Release
        p = run(raw, "live_repo", [
            sys.executable, str(CLI), "specialist-repo", "--repo",
            "psf/requests", "--kind", "releases", "--limit", "2",
            "--out", str(art / "live-repo")])
        b = json.loads(p.stdout) if p.returncode == 0 else {}
        r = b.get("result") or {}
        ok("live_repo",
           p.returncode == 0 and r.get("invoked") is True
           and r.get("status") == "HIT" and r.get("items")
           and r["items"][0].get("published_at")
           and r["items"][0].get("locator")
           and r.get("transport_policy", {}).get("method") == "GET"
           and r.get("transport_policy", {}).get("credentials_sent") is False,
           f"items={len(r.get('items', []))}")
        live_checks.append("repo")

        # Literature metadata/abstract
        p = run(raw, "live_papers", [
            sys.executable, str(CLI), "specialist-papers", "--query",
            "retrieval augmented generation", "--max-results", "2",
            "--out", str(art / "live-papers")])
        b = json.loads(p.stdout) if p.returncode == 0 else {}
        r = b.get("result") or {}
        ok("live_papers",
           p.returncode == 0 and r.get("invoked") is True
           and r.get("status") == "HIT" and r.get("items")
           and r["items"][0].get("published_at")
           and r["items"][0].get("abstract")
           and r["items"][0].get("locator", "").startswith("http")
           and r.get("named_tool_claimed") is False,
           f"items={len(r.get('items', []))}")
        live_checks.append("papers")

        # API version
        p = run(raw, "live_api_version", [
            sys.executable, str(CLI), "specialist-api-version", "--repo",
            "encode/httpx", "--max-releases", "3",
            "--out", str(art / "live-api-version")])
        b = json.loads(p.stdout) if p.returncode == 0 else {}
        r = b.get("result") or {}
        ok("live_api_version",
           p.returncode == 0 and r.get("invoked") is True
           and r.get("status") == "HIT" and r.get("latest_version")
           and r.get("latest_published_at") and r.get("versions")
           and r.get("named_tool_claimed") is False,
           f"latest={r.get('latest_version')}")
        live_checks.append("api-version")

        # Recent specified window, discovered from actual released date
        p = run(raw, "live_recent_probe", [
            sys.executable, str(CLI), "specialist-repo", "--repo",
            "encode/httpx", "--kind", "releases", "--limit", "5"])
        rb = json.loads(p.stdout) if p.returncode == 0 else {}
        dates = [x.get("published_at") for x in
                 (rb.get("result") or {}).get("items", [])
                 if x.get("published_at")]
        ok("live_recent_probe", bool(dates), "actual release date present")
        latest = sorted(dates)[-1][:10]
        since = (date.fromisoformat(latest) - timedelta(days=30)).isoformat()
        p = run(raw, "live_recent", [
            sys.executable, str(CLI), "specialist-recent", "--repo",
            "encode/httpx", "--kind", "releases", "--since", since,
            "--until", latest, "--limit", "5",
            "--out", str(art / "live-recent")])
        b = json.loads(p.stdout) if p.returncode == 0 else {}
        r = b.get("result") or {}
        ok("live_recent",
           p.returncode == 0 and r.get("status") == "HIT"
           and r.get("window", {}).get("since") == since
           and r.get("window", {}).get("until") == latest
           and r.get("all_items_in_window") is True
           and r.get("named_tool_claimed") is False,
           f"window={r.get('window')} items={len(r.get('items', []))}")
        live_checks.append("recent")

        # Deep multi-source actual invocation
        p = run(raw, "live_deep", [
            sys.executable, str(CLI), "specialist-deep",
            "--topic", "Production HTTP client release and RAG literature",
            "--repo", "psf/requests", "--paper-query",
            "retrieval augmented generation", "--api-repo", "encode/httpx",
            "--out", str(art / "live-deep")])
        b = json.loads(p.stdout) if p.returncode == 0 else {}
        r = b.get("result") or {}
        ok("live_deep",
           p.returncode == 0 and r.get("invoked") is True
            and p.returncode == 0
            and r.get("status") == "COMPLETE"
           and len(r.get("coverage", [])) == 3
           and len(r.get("findings", [])) >= 2
           and all(f.get("locator") for f in r.get("findings", [])),
           f"status={r.get('status')} findings={len(r.get('findings', []))}")
        live_checks.append("deep")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C06VerificationSummary",
                    "live_ran": live_checks, "checks": checks},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C06",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "live-specialists" if live_checks else "live-not-run",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": sum(
            1 for c in checks if c["ok"]), "live_checks": live_checks,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
