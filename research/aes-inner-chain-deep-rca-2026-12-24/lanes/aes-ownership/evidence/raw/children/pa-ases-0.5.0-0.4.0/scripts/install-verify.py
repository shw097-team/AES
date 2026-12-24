"""B7: prove the installed distribution is usable without the repo tree."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.deliver import build_dist, install, rollback  # noqa: E402
from pa_ases.util import write_json  # noqa: E402


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.bind(("127.0.0.1", 0))
        return srv.getsockname()[1]


def main(product: Path, out: Path) -> int:
    product = Path(product)
    work = Path(tempfile.mkdtemp(prefix="install-verify-"))
    checks = {}
    dist = work / "dist"
    home = work / "home"
    manifest = build_dist(product, dist)
    receipt = install(dist, home)
    checks["install"] = all(x["ok"] for x in receipt["readback"])
    checks["dist_digest"] = len(manifest["dist_digest"]) == 64

    env = {**os.environ, "PYTHONPATH": str(home / "src"), "PYTHONUTF8": "1"}
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-m", "pa_ases", "poc0", "serve",
                             "--db", str(work / "data.db"), "--port", str(port)],
                            cwd=str(home), env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    started = False
    try:
        for _ in range(50):
            try:
                with urllib.request.urlopen(base + "/", timeout=3) as resp:
                    started = resp.status == 200
                if started:
                    break
            except Exception:
                time.sleep(0.2)
        checks["ui_start"] = started
        if started:
            boundary = "----iv"
            body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.txt\"\r\n"
                    f"Content-Type: text/plain\r\n\r\n").encode() + "臺北".encode() + b"\r\n" + \
                   f"--{boundary}--\r\n".encode()
            req = urllib.request.Request(base + "/ui/upload", data=body, method="POST",
                                         headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                page = resp.read().decode("utf-8")
            checks["upload"] = "臺北" in page
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    bk = work / "bk"
    r1 = subprocess.run([sys.executable, "-m", "pa_ases", "poc0", "backup",
                         "--db", str(work / "data.db"), "--out", str(bk)],
                        env=env, cwd=str(home), capture_output=True, text=True)
    checks["backup"] = r1.returncode == 0 and (bk / "manifest.json").is_file()
    r2 = subprocess.run([sys.executable, "-m", "pa_ases", "poc0", "restore",
                         "--backup", str(bk), "--db", str(work / "restored.db")],
                        env=env, cwd=str(home), capture_output=True, text=True)
    checks["restore"] = r2.returncode == 0 and (work / "restored.db").is_file()
    receipt2 = install(dist, home)
    back = rollback(home)
    checks["rollback"] = back["restored_version"] == receipt2["version"]
    checks["version"] = receipt["version"] == receipt2["version"]
    verdict = "PASS" if all(checks.values()) else "FAIL"
    record = {"schema_version": 1, "kind": "INSTALL_VERIFY", "checks": checks,
              "version": receipt["version"], "dist_digest": manifest["dist_digest"],
              "verdict": verdict}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "INSTALL-VERIFY.json", record)
    print(json.dumps({"verdict": verdict, "checks": checks}, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
