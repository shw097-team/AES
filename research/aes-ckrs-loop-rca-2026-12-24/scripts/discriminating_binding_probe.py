"""Single-variable probe: vary only host cache visibility for AES binding_v1.

The workspace repo, dist trees, ZIP bytes, and profile are unchanged. If the
same pass result appears with an empty synthetic home directory, the receipt
cannot be evidence of a live host plugin mount.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = ROOT / "AES"
OUT = ROOT / "research" / "aes-ckrs-loop-rca-2026-12-24" / "evidence"


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="aes-empty-home-") as td:
        env = os.environ.copy()
        env["HOME"] = td
        env["USERPROFILE"] = td
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        code = (
            "import json,sys;"
            f"sys.path.insert(0,{str(AES / 'src')!r});"
            "from aes import binding_v1;"
            f"m=binding_v1.build_version_matrix({str(AES)!r},{str(ROOT)!r});"
            "e=binding_v1.verify_version_matrix(m,require_release_zip=True);"
            "print(json.dumps({'ok':not e,'errors':e,'matrix_digest':m['matrix_digest'],"
            "'cache_observation':{k:{'cache_version':v['cache_version'],"
            "'cache_dir':v['cache_dir'],'cache_is_metadata_only':v['cache_is_metadata_only']} "
            "for k,v in m['plugins'].items()}},ensure_ascii=False))"
        )
        proc = subprocess.run(
            [sys.executable, "-B", "-c", code],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        payload = {
            "schema_version": 1,
            "kind": "AES_DISCRIMINATING_BINDING_PROBE",
            "variable_changed": "HOME/USERPROFILE points to empty temporary dir; no other variable changed",
            "synthetic_home": td,
            "argv": [sys.executable, "-B", "-c", "<binding_v1 probe>"],
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "discriminating-binding-empty-home.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(proc.stdout)
        return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
