"""Host adapters and real capability probes (S04).

Only claims what the probe actually observed on this host. Chat/Work states
come from the frozen B1 host matrix and stay LIMITED until the Owner installs
and triggers the private packages there.
"""

from __future__ import annotations

import platform
import socket
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from . import CORE_VERSION, __version__
from .util import now_iso, sha256_file, write_json


def _run(cmd, cwd=None):
    try:
        proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True,
                              text=True, timeout=20)
        return proc.returncode, (proc.stdout or proc.stderr).strip()[:300]
    except Exception as exc:
        return 127, f"{type(exc).__name__}: {exc}"


def _port_probe():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        conn = socket.create_connection(("127.0.0.1", port), timeout=3)
        conn.close()
        return {"ok": True, "port": port}
    except OSError as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    finally:
        srv.close()


def probe_codex(product_root, workdir=None):
    """Probe the construction host (Codex Local) with real operations."""
    product_root = Path(product_root)
    checks = {}
    checks["python"] = {"version": sys.version.split()[0], "ok": sys.version_info >= (3, 11)}
    checks["platform"] = {"system": platform.system(), "release": platform.release()}
    rc, out = _run(["git", "--version"])
    checks["git"] = {"ok": rc == 0, "detail": out}
    rc, out = _run(["git", "-C", str(product_root), "rev-parse", "--is-inside-work-tree"])
    head = _run(["git", "-C", str(product_root), "rev-parse", "HEAD"])[1]
    checks["git_repo"] = {"ok": rc == 0 and out.strip() == "true", "head": head}
    rc, out = _run(["git", "-C", str(product_root), "worktree", "list", "--porcelain"])
    checks["worktrees"] = {"ok": rc == 0, "count": out.count("worktree "), "detail": out[:200]}
    tmp = Path(workdir or tempfile.mkdtemp(prefix="paases-probe-"))
    tmp.mkdir(parents=True, exist_ok=True)
    db = tmp / "probe.db"
    try:
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE IF NOT EXISTS t(x TEXT)")
        con.execute("INSERT INTO t VALUES('ok')")
        con.commit()
        got = con.execute("SELECT x FROM t").fetchone()[0]
        con.close()
        checks["sqlite"] = {"ok": got == "ok", "path": str(db), "bytes": db.stat().st_size}
    except sqlite3.Error as exc:
        checks["sqlite"] = {"ok": False, "error": str(exc)}
    target = tmp / "write.txt"
    try:
        target.write_text("ok", encoding="utf-8")
        checks["filesystem_write"] = {"ok": target.read_text(encoding="utf-8") == "ok"}
    except OSError as exc:
        checks["filesystem_write"] = {"ok": False, "error": str(exc)}
    checks["loopback_http"] = _port_probe()
    checks["private_install"] = {
        "ok": (Path.home() / ".codex" / "skills" / "pa-ases-fde-stack").is_dir(),
        "path": str(Path.home() / ".codex" / "skills"),
    }
    manifest = product_root / "core" / "manifest.json"
    checks["version"] = {"product": __version__, "core": CORE_VERSION,
                         "core_manifest_sha256": sha256_file(manifest) if manifest.is_file() else None}
    required = ["python", "git", "sqlite", "filesystem_write", "loopback_http"]
    ok = all(checks[k].get("ok") for k in required)
    return {
        "schema_version": 1,
        "kind": "HOST_CAPABILITY_PROBE",
        "host": "codex-local",
        "checked_at": now_iso(),
        "checks": checks,
        "status": "VERIFIED_LOCAL" if ok else "LIMITED",
        "qualification": "TEST_ENV_ONLY",
    }


def static_hosts():
    """Frozen B1 host matrix; no execution implied."""
    return {
        "chat": {"state": "LIMITED", "install": "UNVERIFIED",
                 "limits": ["no network", "no attachment download", "release permission unverified"]},
        "work": {"state": "LIMITED", "install": "UNVERIFIED",
                 "limits": ["same OS identity as Codex local; not an independent review domain"]},
        "codex": {"state": "SEE_PROBE", "install": "VERIFIED_CODEX_LOCAL"},
    }


def write_probe(product_root, out, workdir=None):
    record = probe_codex(product_root, workdir)
    record["hosts"] = static_hosts()
    write_json(Path(out), record)
    return record
