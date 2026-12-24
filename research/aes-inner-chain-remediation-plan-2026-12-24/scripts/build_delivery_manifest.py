"""Build deterministic manifest and SHA256SUMS for the RCA research package."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(
    r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-remediation-plan-2026-12-24"
)
DELIVERY = ROOT / "delivery"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    DELIVERY.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("delivery/"):
            continue
        if ".git/" in rel or "__pycache__/" in rel or p.suffix in {".pyc", ".pyo"}:
            continue
        rows.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha256(p)})
    manifest = {
        "schema_version": 1,
        "kind": "AES_CKRS_LOOP_RCA_RESEARCH_MANIFEST",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "file_count": len(rows),
        "total_bytes": sum(r["bytes"] for r in rows),
        "files": rows,
    }
    manifest_path = DELIVERY / "research-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sums_path = DELIVERY / "SHA256SUMS.txt"
    sums_path.write_text(
        "".join(f"{r['sha256']}  {r['path']}\n" for r in rows),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "manifest": str(manifest_path),
                "sha256sums": str(sums_path),
                "files": len(rows),
                "bytes": manifest["total_bytes"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


