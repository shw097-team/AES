"""Read-only baseline capture for executable remediation plan."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
RCA = WS / "research" / "aes-inner-chain-remediation-plan-2026-12-24"
OUT = RCA / "evidence" / "baseline.json"


def run(argv: list[str]) -> dict:
    p = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return {"argv": argv, "returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    repos = {}
    for name in ("AES", "AES-CKRS", "AES-PA-ASES"):
        repo = WS / name
        status = run(["git", "-C", str(repo), "status", "--porcelain=v1", "--untracked-files=all"])
        repos[name] = {
            "head": run(["git", "-C", str(repo), "rev-parse", "HEAD"])["stdout"].strip(),
            "tag_deref": {
                ref: run(["git", "-C", str(repo), "rev-parse", f"{ref}^{{commit}}"])["stdout"].strip()
                for ref in (
                    (["v1.0.0", "v0.11.0"] if name == "AES" else [])
                    + (["v0.6.0", "v0.7.0"] if name == "AES-CKRS" else [])
                    + (
                        [
                            "pa-ases-blueprint-compiler-v0.4.0",
                            "pa-ases-blueprint-compiler-v0.5.0",
                            "pa-ases-fde-stack-v0.2.0",
                            "pa-ases-fde-stack-v0.4.0",
                        ]
                        if name == "AES-PA-ASES"
                        else []
                    )
                )
            },
            "dirty_lines": len([x for x in status["stdout"].splitlines() if x.strip()]),
            "dirty": status["stdout"].splitlines(),
        }

    ambp = WS / "AES/AMBP"
    src = json.loads((ambp / "sources.json").read_text(encoding="utf-8"))
    bundle = json.loads((ambp / "bundle/bundle.json").read_text(encoding="utf-8"))
    inventory = {
        "sources_sha256": sha(ambp / "sources.json"),
        "bundle_sha256": sha(ambp / "bundle/bundle.json"),
        "revision": src.get("revision"),
        "requirements": len(src.get("requirements", [])),
        "dag": len(src.get("dag", [])),
        "acceptance_cases": len(src.get("acceptance_cases", [])),
        "components": len(src.get("components", [])),
        "contracts": len(src.get("contracts", [])),
        "bundle_digest": bundle.get("bundle_digest"),
        "content_digest": bundle.get("content_digest"),
        "members": [f.get("path") for f in bundle.get("files", [])],
    }

    out = {
        "schema_version": 1,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "repos": repos,
        "ambp_r14": inventory,
        "previous_rounds": {
            "round1": "research/aes-ckrs-loop-rca-2026-12-24",
            "round2": "research/aes-inner-chain-deep-rca-2026-12-24",
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "r14": inventory, "dirty": {k: v["dirty_lines"] for k, v in repos.items()}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
