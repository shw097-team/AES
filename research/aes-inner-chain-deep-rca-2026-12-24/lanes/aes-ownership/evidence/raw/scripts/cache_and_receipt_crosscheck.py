#!/usr/bin/env python3
"""Cross-check child receipt hashes and host cache copies against repo files (read-only)."""
import hashlib
import json
import os
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
RAW = Path(__file__).resolve().parent.parent
HOME = Path(os.environ.get("USERPROFILE", str(Path.home())))
CACHE = HOME / ".codex" / "plugins" / "cache"


def sha(p):
    p = Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


out = {}
# PA receipt manifest hashes vs actual files
pa = WS / "AES-PA-ASES"
out["pa_receipt_manifest_hashes"] = {}
for pid, ver in (("pa-ases-blueprint-compiler", "0.5.0"), ("pa-ases-fde-stack", "0.4.0")):
    out["pa_receipt_manifest_hashes"][pid] = {
        "plugin_json_sha": sha(pa / "plugin-dist" / pid / "plugin.json"),
        "packages_manifest_sha": sha(pa / "packages" / ("blueprint-compiler" if "blueprint" in pid else "fde-stack") / "manifest.json"),
    }

# CKRS receipt hashes
ck = WS / "AES-CKRS"
out["ckrs_receipt_hashes"] = {
    "plugin_json_sha": sha(ck / "plugin-dist/ckrs/plugin.json"),
    "knowledge_v1_sha": sha(ck / "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"),
    "release_zip_sha": sha(ck / "releases/ckrs-0.7.0-skills-plugin.zip"),
}

# new cache vs repo
new_cache = CACHE / "aes-current-v100-20261224"
old_cache = CACHE / "aes-fullstack-v100"
out["new_cache_vs_repo"] = {}
aes_repo = WS / "AES" / "src" / "aes"
aes_cache = new_cache / "aes" / "1.0.0" / "runtime" / "src" / "aes"
same, diff = 0, []
for p in sorted(aes_repo.glob("*.py")):
    c = aes_cache / p.name
    if sha(p) == sha(c):
        same += 1
    else:
        diff.append({"file": p.name, "repo": sha(p), "cache": sha(c)})
out["new_cache_vs_repo"]["aes_runtime_src"] = {
    "same": same, "mismatch": diff,
    "repo_file_count": len(list(aes_repo.glob("*.py"))),
    "cache_file_count": len(list(aes_cache.glob("*.py"))) if aes_cache.is_dir() else 0,
}
ck_repo = WS / "AES-CKRS" / "plugin-dist" / "ckrs"
ck_cache = new_cache / "ckrs" / "0.7.0"
same, diff = 0, []
for p in sorted(ck_repo.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(ck_repo)
    if "tests" in rel.parts or "__pycache__" in rel.parts:
        continue
    c = ck_cache / rel
    if sha(p) == sha(c):
        same += 1
    else:
        diff.append({"file": rel.as_posix(), "repo": sha(p), "cache": sha(c)})
out["new_cache_vs_repo"]["ckrs_dist_non_test_files"] = {"same": same, "mismatch": diff}

# old cache vs S0 repo (using cache only + note)
out["old_cache_files"] = {
    "aes_runtime_src_count": len(list((old_cache / "aes/1.0.0/runtime/src/aes").glob("*.py")))
    if (old_cache / "aes/1.0.0/runtime/src/aes").is_dir() else 0,
    "ckrs_file_count": sum(1 for p in (old_cache / "ckrs/0.7.0").rglob("*") if p.is_file())
    if (old_cache / "ckrs/0.7.0").is_dir() else 0,
}

# workspace marketplace vs cache copy
mkt = WS / "codex-local-plugins" / "current-v100-20261224"
out["marketplace_vs_cache"] = {}
for rel in (
    "aes/runtime/src/aes/child_runtime.py",
    "aes/runtime/src/aes/knowledge_v1.py",
    "ckrs/scripts/ckrs_runtime/knowledge_v1.py",
    "ckrs/plugin.json",
    "pa-ases-blueprint-compiler/plugin.json",
    "pa-ases-fde-stack/plugin.json",
):
    m = mkt / rel
    if rel.startswith("ckrs/"):
        c = new_cache / "ckrs" / "0.7.0" / rel[len("ckrs/"):]
    elif rel.startswith("pa-ases-"):
        pid = rel.split("/")[0]
        ver = "0.5.0" if "blueprint" in pid else "0.4.0"
        c = new_cache / pid / ver / rel[len(pid) + 1:]
    else:
        c = new_cache / "aes" / "1.0.0" / rel[len("aes/"):]
    out["marketplace_vs_cache"][rel] = {"marketplace_sha": sha(m), "cache_sha": sha(c),
                                        "equal": sha(m) == sha(c)}

# repo plugin-dist/aes vs src
print(json.dumps(out, ensure_ascii=False, indent=2))
