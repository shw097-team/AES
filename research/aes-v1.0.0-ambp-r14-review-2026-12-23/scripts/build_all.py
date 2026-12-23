#!/usr/bin/env python3
"""Single staged rebuild entry for r14 AMBP deliverable.

Runs: build_ambp.py -> pa_ases compile -> build_docs.py.
NOTE: Blueprint Compiler stamps bundle.created_at=now(), so bundle_digest changes on every
rebuild; content_digest/members are stable. Any rebuild invalidates the previous fresh review.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]


def run(cmd, cwd=None):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(WS / "AES-PA-ASES" / "src") + os.pathsep + env.get("PYTHONPATH", "")
    print("+", " ".join(map(str, cmd)), flush=True)
    p = subprocess.run(cmd, cwd=str(cwd or ROOT), env=env)
    if p.returncode != 0:
        raise SystemExit(p.returncode)


def main() -> int:
    run([sys.executable, "-B", str(ROOT / "scripts/build_ambp.py")])
    run([sys.executable, "-B", "-m", "pa_ases", "compile",
         "--sources", str(ROOT / "deliverable/AMBP/sources.json"),
         "--out", str(ROOT / "deliverable/AMBP/bundle")])
    run([sys.executable, "-B", str(ROOT / "scripts/postprocess_bundle.py")])
    run([sys.executable, "-B", str(ROOT / "scripts/build_docs.py")])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
