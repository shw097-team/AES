#!/usr/bin/env python3
"""Read-only release/ZIP/plugin-dist/lock/cache alignment audit.

No product file is modified. Outputs JSON to stdout.
"""
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

WS = Path(sys.argv[1]).resolve()  # workspace root with AES, AES-CKRS, AES-PA-ASES
AES = WS / "AES"
CKRS = WS / "AES-CKRS"
PA = WS / "AES-PA-ASES"
HOME = Path(os.environ.get("USERPROFILE", str(Path.home())))
CACHE = HOME / ".codex" / "plugins" / "cache"


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    p = Path(p)
    return sha_bytes(p.read_bytes()) if p.is_file() else None


def tree_digest(root, exclude=(".git", "__pycache__")):
    base = Path(root).resolve()
    entries = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(part in exclude for part in rel.parts):
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue
        entries.append({"path": rel.as_posix(), "sha256": sha_file(path)})
    return hashlib.sha256(
        json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def ckrs_tree_digest(root):
    base = Path(root).resolve()
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha_file(path) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def zip_info(path, prefix_filter=None):
    p = Path(path)
    if not p.is_file():
        return {"exists": False}
    out = {"exists": True, "sha256": sha_file(p), "bytes": p.stat().st_size}
    with zipfile.ZipFile(p) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        out["file_count"] = len(names)
        out["top_dirs"] = sorted({n.split("/")[0] for n in names})[:20]
        out["members_sample"] = names[:12]
        out["has_child_runtime_py"] = any(n.endswith("child_runtime.py") for n in names)
        out["has_knowledge_v1_py"] = any(n.endswith("knowledge_v1.py") for n in names)
        out["has_pa_v1_py"] = {
            nm: any(n.endswith("/pa_ases/" + nm) or n.endswith("pa_ases/" + nm) for n in names)
            for nm in ("oirp_v1.py", "compiler_v1.py", "sbb_v1.py", "fde_v1.py", "delivery_v1.py", "assure_v1.py")
        }
        out["members_matching_plugin_json"] = [n for n in names if n.endswith("plugin.json")][:6]
        out["version_manifest"] = {}
        for n in names:
            if n.endswith("/plugin.json") or n == "plugin.json":
                try:
                    obj = json.loads(zf.read(n).decode("utf-8-sig"))
                    if isinstance(obj, dict):
                        out["version_manifest"][n] = {
                            "name": obj.get("name"),
                            "version": obj.get("version"),
                        }
                except Exception:
                    pass
    return out


report = {}

# 1. AES release artifacts
report["aes_release_pin"] = json.loads((AES / "core/release-pin.json").read_text(encoding="utf-8"))
report["aes_release_zip"] = zip_info(AES / "release/aes-1.0.0-plugin.zip")
report["aes_release_zip"]["sha256_in_release_pin"] = (
    report["aes_release_zip"].get("sha256") == report["aes_release_pin"].get("sha256")
)
report["aes_release_zip"]["bytes_in_release_pin"] = (
    report["aes_release_zip"].get("bytes") == report["aes_release_pin"].get("bytes")
)
report["aes_release_zip"]["file_count_in_release_pin"] = (
    report["aes_release_zip"].get("file_count") == report["aes_release_pin"].get("file_count")
)

report["gpt_v100"] = {}
gpt = AES / "gpt-upgrade-2026-12-23-v100"
sums = {}
if (gpt / "SHA256SUMS.txt").is_file():
    for line in (gpt / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2:
            sums[parts[1].strip().lstrip("*")] = parts[0]
report["gpt_v100"]["sha256sums_listed"] = sums
for zp in sorted(gpt.glob("*.zip")):
    info = zip_info(zp)
    info["actual_sha256"] = info.get("sha256")
    info["listed_sha256"] = sums.get(zp.name)
    info["matches_sums"] = info.get("sha256") == sums.get(zp.name)
    report["gpt_v100"][zp.name] = info

# 2. AES plugin-dist runtime vs src
dist_src = AES / "plugin-dist/aes/runtime/src/aes"
src = AES / "src/aes"
names = sorted({p.name for p in dist_src.glob("*.py")} | {p.name for p in src.glob("*.py")})
mismatch, same = [], 0
for n in names:
    a, b = sha_file(dist_src / n), sha_file(src / n)
    if a == b:
        same += 1
    else:
        mismatch.append({"file": n, "src": a, "dist": b})
report["aes_src_vs_plugin_dist_runtime"] = {"same": same, "mismatch": mismatch}

# check plugin-dist/aes/runtime/core vs core (lock/profile/release-pin)
core_pairs = [
    ("core/AES.lock.json",),
    ("core/profiles/aes-joint.json",),
    ("core/contracts/aes-orchestration.schema.json",),
]
report["aes_core_vs_plugin_dist_core"] = []
for (rel,) in core_pairs:
    a = sha_file(AES / rel)
    b = sha_file(AES / "plugin-dist/aes/runtime" / rel)
    report["aes_core_vs_plugin_dist_core"].append({"file": rel, "equal": a == b, "core_sha": a, "dist_sha": b})

# zip content vs plugin-dist runtime (aes zip)
def zip_member_hashes(path, prefix):
    out = {}
    with zipfile.ZipFile(path) as zf:
        for n in zf.namelist():
            if n.endswith("/"):
                continue
            if prefix and not n.startswith(prefix):
                continue
            out[n[len(prefix):] if prefix else n] = sha_bytes(zf.read(n))
    return out

for label, zp, prefix in (
    ("release/aes-1.0.0-plugin.zip", AES / "release/aes-1.0.0-plugin.zip", ""),
    ("gpt-upgrade/aes-1.0.0-plugin.zip", gpt / "aes-1.0.0-plugin.zip", ""),
):
    if not zp.is_file():
        continue
    with zipfile.ZipFile(zp) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
    sample = [n for n in names if n.endswith("src/aes/child_runtime.py") or n.endswith("src/aes/knowledge_v1.py") or n.endswith("src/aes/oirp_v1.py")]
    vals = {}
    with zipfile.ZipFile(zp) as zf:
        for n in sample:
            vals[n] = {"zip_sha": sha_bytes(zf.read(n)), "zip_bytes": len(zf.read(n))}
    report.setdefault("aes_zip_key_members", {})[label] = vals

# 3. AES lock vs child repos actuals
lock = json.loads((AES / "core/AES.lock.json").read_text(encoding="utf-8"))
pa_lock = lock["components"]["AES-PA-ASES"]
ckrs_lock = lock["components"]["AES-CKRS"]
report["lock_vs_child_repos"] = {"AES-PA-ASES": {}, "AES-CKRS": {}}
for pid, fname in (("pa-ases-blueprint-compiler", "pa-ases-blueprint-compiler.zip"),
                   ("pa-ases-fde-stack", "pa-ases-fde-stack.zip")):
    actual = sha_file(PA / "plugin-dist" / fname)
    report["lock_vs_child_repos"]["AES-PA-ASES"][fname] = {
        "actual_sha256": actual,
        "lock_sha256": pa_lock["plugin_zip_sha256"].get(fname),
        "match": actual == pa_lock["plugin_zip_sha256"].get(fname),
    }
for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
    dist = PA / "plugin-dist" / pid
    pj = json.loads((dist / "plugin.json").read_text(encoding="utf-8-sig"))
    report["lock_vs_child_repos"]["AES-PA-ASES"].setdefault("plugin_dist", {})[pid] = {
        "plugin_json_version": pj.get("version"),
        "lock_version": pa_lock["plugins"].get(pid),
        "version_match": pj.get("version") == pa_lock["plugins"].get(pid),
        "dist_tree_sha256": tree_digest(dist),
        "file_count": sum(1 for p in dist.rglob("*") if p.is_file()),
    }
ckrs_dist = CKRS / "plugin-dist/ckrs"
report["lock_vs_child_repos"]["AES-CKRS"] = {
    "plugin_json_version": json.loads((ckrs_dist / "plugin.json").read_text(encoding="utf-8-sig")).get("version"),
    "lock_version": ckrs_lock.get("product_version"),
    "ckrs_tree_digest": ckrs_tree_digest(ckrs_dist),
    "lock_plugin_tree_sha256": ckrs_lock.get("plugin_tree_sha256"),
    "tree_match": ckrs_tree_digest(ckrs_dist) == ckrs_lock.get("plugin_tree_sha256"),
    "plugin_manifest_sha256": sha_file(ckrs_dist / "plugin.json"),
    "lock_manifest_sha256": ckrs_lock.get("plugin_manifest_sha256"),
    "manifest_match": sha_file(ckrs_dist / "plugin.json") == ckrs_lock.get("plugin_manifest_sha256"),
    "ckrs_release_zip_sha": sha_file(CKRS / "releases/ckrs-0.7.0-skills-plugin.zip"),
    "ckrs_gpt_zip_sha": sha_file(gpt / "ckrs-0.7.0-skills-plugin.zip"),
    "gpt_equals_ckrs_release_zip": sha_file(CKRS / "releases/ckrs-0.7.0-skills-plugin.zip")
    == sha_file(gpt / "ckrs-0.7.0-skills-plugin.zip"),
}

# PA child plugin zips vs gpt zips
report["pa_child_zips_vs_gpt"] = {}
for fname in ("pa-ases-blueprint-compiler.zip", "pa-ases-fde-stack.zip"):
    report["pa_child_zips_vs_gpt"][fname] = {
        "pa_repo_plugin_dist_zip_sha": sha_file(PA / "plugin-dist" / fname),
        "pa_repo_packages_zip_sha": sha_file(PA / "packages" / fname)
        if (PA / "packages" / fname).is_file() else None,
        "gpt_zip_sha": sha_file(gpt / fname),
        "equal_gpt_vs_plugin_dist": sha_file(PA / "plugin-dist" / fname) == sha_file(gpt / fname),
    }

# 4. zips' plugin versions
report["child_zips_info"] = {
    "ckrs_repo_release_zip": zip_info(CKRS / "releases/ckrs-0.7.0-skills-plugin.zip"),
    "pa_compiler_plugin_dist_zip": zip_info(PA / "plugin-dist/pa-ases-blueprint-compiler.zip"),
    "pa_fde_plugin_dist_zip": zip_info(PA / "plugin-dist/pa-ases-fde-stack.zip"),
}

# 5. Host cache inspection (read-only)
report["host_cache"] = {}
for cache_name in ("aes-fullstack-v100", "aes-current-v100-20261224"):
    root = CACHE / cache_name
    entry = {"exists": root.is_dir()}
    if root.is_dir():
        entry["aes_dir"] = {}
        aroot = root / "aes" / "1.0.0"
        if aroot.is_dir():
            entry["aes_dir"]["plugin_json"] = json.loads((aroot / "plugin.json").read_text(encoding="utf-8-sig"))
            key_files = {}
            for rel in (
                "runtime/src/aes/child_runtime.py",
                "runtime/src/aes/knowledge_v1.py",
                "runtime/src/aes/oirp_v1.py",
                "runtime/src/aes/compiler_v1.py",
                "runtime/src/aes/sbb_v1.py",
                "runtime/src/aes/fde_v1.py",
                "runtime/src/aes/delivery_v1.py",
                "runtime/src/aes/trust_anchors.py",
                "runtime/src/aes/binding_v1.py",
            ):
                p = aroot / rel
                key_files[rel] = {"exists": p.is_file(), "bytes": p.stat().st_size if p.is_file() else None,
                                  "sha256": sha_file(p)}
            entry["aes_dir"]["key_files"] = key_files
            entry["aes_dir"]["runtime_src_file_count"] = sum(
                1 for p in (aroot / "runtime/src/aes").glob("*.py")
            ) if (aroot / "runtime/src/aes").is_dir() else 0
        croot = root / "ckrs" / "0.7.0"
        if croot.is_dir():
            entry["ckrs"] = {
                "tree_digest": ckrs_tree_digest(croot),
                "has_knowledge_v1": (croot / "scripts/ckrs_runtime/knowledge_v1.py").is_file(),
                "knowledge_v1_sha": sha_file(croot / "scripts/ckrs_runtime/knowledge_v1.py"),
                "file_count": sum(1 for p in croot.rglob("*") if p.is_file()),
                "plugin_json_version": json.loads((croot / "plugin.json").read_text(encoding="utf-8-sig")).get("version"),
            }
        for pid, ver in (("pa-ases-blueprint-compiler", "0.5.0"), ("pa-ases-fde-stack", "0.4.0")):
            proot = root / pid / ver
            if proot.is_dir():
                entry[pid] = {
                    "file_count": sum(1 for p in proot.rglob("*") if p.is_file()),
                    "has_src_or_runtime_dir": (proot / "src").is_dir() or (proot / "runtime").is_dir(),
                    "has_pa_ases_py": any((proot).rglob("oirp_v1.py")) or any((proot).rglob("assure_v1.py")),
                    "plugin_json_version": json.loads((proot / "plugin.json").read_text(encoding="utf-8-sig")).get("version"),
                }
    report["host_cache"][cache_name] = entry

# 6. release zip contains which AES runtime files (count & key presence)
with zipfile.ZipFile(AES / "release/aes-1.0.0-plugin.zip") as zf:
    names = [n for n in zf.namelist() if not n.endswith("/")]
report["aes_release_zip"]["runtime_py_count"] = sum(1 for n in names if "/runtime/src/aes/" in n and n.endswith(".py"))
report["aes_release_zip"]["runtime_total_files"] = sum(1 for n in names if "/runtime/" in n)

print(json.dumps(report, ensure_ascii=False, indent=2))
