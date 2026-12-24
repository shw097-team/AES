#!/usr/bin/env python3
"""Operational smoke: all four plugins installed in a temp cache, no workspace."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
TMP_ROOT = Path(tempfile.mkdtemp(
    prefix="aes-io-", dir=r"C:\Users\user\AppData\Local\Temp"))
HOME = TMP_ROOT / "home"
CACHE = HOME / ".codex" / "plugins" / "cache" / "aes-loop1"


def extract_zip(zip_path: Path, dest: Path, strip_prefix: str | None = None) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            rel = name
            if strip_prefix and rel.startswith(strip_prefix + "/"):
                rel = rel[len(strip_prefix) + 1:]
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(name))


def main() -> int:
    extract_zip(AES / "release/aes-1.0.0-loop1-20261224-plugin.zip",
                CACHE / "aes/1.0.0", "aes")
    extract_zip(WS / "AES-CKRS/releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip",
                CACHE / "ckrs/0.7.0")
    extract_zip(
        WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.5.0-loop1-20261224.zip",
        CACHE / "pa-ases-blueprint-compiler/0.5.0",
        "pa-ases-blueprint-compiler",
    )
    extract_zip(
        WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.4.0-loop1-20261224.zip",
        CACHE / "pa-ases-fde-stack/0.4.0",
        "pa-ases-fde-stack",
    )
    # Add an old 0.6.0 CKRS cache that also lacks knowledge_v1; resolver must
    # ignore it rather than falling back to an older version.
    old = CACHE.parent / "ckrs-local/ckrs/0.6.0"
    (old / "scripts/ckrs_runtime").mkdir(parents=True, exist_ok=True)
    (old / "plugin.json").write_text('{"name":"ckrs","version":"0.6.0"}\n',
                                     encoding="utf-8")
    (old / "scripts/ckrs_runtime/__init__.py").write_text("# old\n", encoding="utf-8")

    env = {
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONPATH": str(CACHE / "aes/1.0.0/runtime/src"),
        "USERPROFILE": str(HOME),
        "HOME": str(HOME),
        "PATH": os.environ.get("PATH", ""),
    }
    cwd = TMP_ROOT / "cwd"
    cwd.mkdir()
    code = r'''
import json
from pathlib import Path
from aes import child_runtime, knowledge_v1, oirp_v1, compiler_v1, fde_v1, delivery_v1, trust_anchors

ckrs = child_runtime.resolve_ckrs_root()
pa = child_runtime.resolve_pa_root()
assert ckrs and "aes-loop1" in str(ckrs) and str(ckrs).endswith("0.7.0"), ckrs
assert pa and "aes-loop1" in str(pa) and "pa-ases-" in str(pa), pa
store = knowledge_v1.KnowledgeStore("installed-smoke")
raw = store.add_raw("S1", "installed canonical smoke content", locator="fixture:1",
                    version="v1", acl=["*"], consumer="aes.installed")
assert raw["decision"] == "ALLOW"
assert oirp_v1.route_request("CONTRACT_PROJECTION", "CREATE")["route"] == "CONTRACT_PROJECTION"
assert fde_v1.validate_rca({"depth":"R2","classification":"CODE","evidence_refs":["r"],
                           "counterevidence":["c"],"hypotheses":["h"]})["ok"] is True
assert trust_anchors.pytest_summary_allowed("1 passed in 0.1s\n", ["1 passed"])
for mod in (knowledge_v1, oirp_v1, compiler_v1, fde_v1, delivery_v1):
    impl = Path(mod._impl.__file__).resolve()
    assert "aes-loop1" in str(impl), (mod.__name__, impl)
print(json.dumps({
    "ok": True,
    "ckrs_root": str(ckrs),
    "pa_root": str(pa),
    "knowledge_impl": knowledge_v1._impl.__file__,
    "oirp_impl": oirp_v1._impl.__file__,
    "fde_impl": fde_v1._impl.__file__,
}, ensure_ascii=False))
'''
    cp = subprocess.run([sys.executable, "-B", "-c", code], cwd=cwd, env=env,
                        capture_output=True, text=True, encoding="utf-8",
                        timeout=60)
    result = {"exit": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr,
              "temp_root": str(TMP_ROOT)}
    out = WS / "research/aes-fullstack-1.0.0-operational-loop-2026-12-24/evidence/baseline/installed-only-smoke.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if cp.returncode == 0:
        shutil.rmtree(TMP_ROOT, ignore_errors=True)
    return cp.returncode


if __name__ == "__main__":
    raise SystemExit(main())
