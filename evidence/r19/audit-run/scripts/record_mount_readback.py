#!/usr/bin/env python3
from __future__ import annotations
import hashlib
import json
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
SRC = WS / "codex-local-plugins/fullstack-v111-20261226"
CACHE = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v111-20261226")
OUT = WS / "AES/evidence/r19/mounted-plugin-readback.json"


def tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


def main() -> int:
    rows = []
    for name, cache_sub in (
        ("aes", "aes/1.1.1"),
        ("ckrs", "ckrs/0.8.1"),
        ("pa-ases-blueprint-compiler", "pa-ases-blueprint-compiler/0.6.1"),
        ("pa-ases-fde-stack", "pa-ases-fde-stack/0.5.1"),
    ):
        sroot = SRC / name
        croot = CACHE / cache_sub
        st, ct = tree(sroot), tree(croot)
        manifest = json.loads((croot / "plugin.json").read_text(encoding="utf-8"))
        rows.append({
            "plugin": name,
            "source_root": str(sroot),
            "cache_root": str(croot),
            "source_files": len(st),
            "cache_files": len(ct),
            "tree_match": st == ct,
            "version": manifest.get("version"),
            "buildRevision": manifest.get("buildRevision"),
        })
    ok = all(r["tree_match"] for r in rows)
    doc = {
        "schema_version": 1,
        "kind": "AES_R19_OFFICIAL_PLUGIN_MOUNT_READBACK",
        "ok": ok,
        "marketplace": "aes-fullstack-v111-20261226",
        "installed_with": "official codex plugin marketplace add + four codex plugin add calls",
        "plugins": rows,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print(json.dumps(doc, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
