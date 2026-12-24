import hashlib, json, os, subprocess, zipfile, io
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
REPO = WS / "AES-PA-ASES"
OUT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-ckrs-loop-rca-2026-12-24\lanes\compiler-fde-chain\evidence")
CACHE = Path(r"C:\Users\user\.codex\plugins\cache")
OLD = CACHE / "pa-ases-aes-local"
NEW = CACHE / "aes-fullstack-v100"
CLP = WS / "codex-local-plugins"
OLDCLP = CLP / "pa-ases-0.4.0-0.2.0"
NEWCLP = CLP / "fullstack-v100"
PLUGINS = {
    "compiler": {"name": "pa-ases-blueprint-compiler", "old": "0.4.0", "new": "0.5.0"},
    "fde": {"name": "pa-ases-fde-stack", "old": "0.2.0", "new": "0.4.0"},
}

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def tree_files(root: Path, skip_codex=False):
    out = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*"), key=lambda x: x.as_posix().lower()):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            if skip_codex and rel.startswith(".codex-plugin/"):
                continue
            b = p.read_bytes()
            out[rel] = {"bytes": len(b), "sha256": sha(b)}
    return out

def tree_digest(files: dict) -> str:
    h = hashlib.sha256()
    for rel in sorted(files, key=str.lower):
        h.update(rel.encode("utf-8") + b"\0")
        h.update(str(files[rel]["bytes"]).encode("ascii") + b"\0")
        h.update(files[rel]["sha256"].encode("ascii") + b"\n")
    return h.hexdigest()

def zip_entries(data: bytes):
    entries = {}
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for info in zf.infolist():
            b = zf.read(info.filename)
            entries[info.filename] = {
                "bytes": info.file_size,
                "compressed": info.compress_size,
                "crc32": f"{info.CRC:08x}",
                "zip_datetime": list(info.date_time),
                "create_system": info.create_system,
                "external_attr": info.external_attr,
                "sha256": sha(b),
            }
    return entries

def git_bytes(rel: str) -> bytes:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"HEAD:{rel}"], env=env)

def compare(a: dict, b: dict):
    keys = sorted(set(a) | set(b), key=str.lower)
    rows=[]
    for k in keys:
        av=a.get(k); bv=b.get(k)
        same = av == bv
        rows.append({"path": k, "a": av, "b": bv, "same": same})
    return rows

result = {"plugins": {}}
for key, spec in PLUGINS.items():
    name=spec["name"]
    dist_dir = REPO/"plugin-dist"/name
    dist = tree_files(dist_dir)
    dist_skip = tree_files(dist_dir, skip_codex=True)
    new_cache_dir = NEW/name/spec["new"]
    old_cache_dir = OLD/name/spec["old"]
    new_clp_dir = NEWCLP/name
    old_clp_dir = OLDCLP/name
    new_cache = tree_files(new_cache_dir)
    new_cache_nocodex = tree_files(new_cache_dir, skip_codex=True)
    old_cache = tree_files(old_cache_dir)
    new_clp = tree_files(new_clp_dir)
    old_clp = tree_files(old_clp_dir)

    cur_zip_path = REPO/"plugin-dist"/f"{name}.zip"
    cur_zip_bytes = cur_zip_path.read_bytes()
    head_zip_bytes = git_bytes(f"plugin-dist/{name}.zip")
    old_host_zip = (OLDCLP/".agents"/"plugins"/"marketplace.json")
    cur_entries = zip_entries(cur_zip_bytes)
    head_entries = zip_entries(head_zip_bytes)

    # compare zip member payloads to plugin-dist current (prefix name/)
    cur_zip_vs_dist=[]
    for member, info in sorted(cur_entries.items()):
        prefix=name+"/"
        assert member.startswith(prefix), member
        rel=member[len(prefix):]
        local=dist.get(rel)
        cur_zip_vs_dist.append({"member": member, "rel": rel, "same_bytes": bool(local and info["bytes"]==local["bytes"] and info["sha256"]==local["sha256"]), "zip": info, "dist": local})
    head_zip_vs_cur_zip=compare(head_entries, cur_entries)

    # old cache vs current dist
    old_cache_vs_dist=compare(old_cache, dist)
    # new cache vs current dist (full and removing .codex-plugin)
    new_cache_vs_dist=compare(new_cache, dist)
    new_cache_vs_dist_nocodex=compare(new_cache_nocodex, dist)
    # new cache vs new clp source
    new_cache_vs_clp=compare(new_cache, new_clp)
    # new cache vs old cache
    new_vs_old_cache=compare(old_cache, new_cache_nocodex)

    # HEAD blob/version info for plugin.json
    head_plugin_json_bytes = git_bytes(f"plugin-dist/{name}/plugin.json")
    cur_plugin_json_bytes = (dist_dir/"plugin.json").read_bytes()

    result["plugins"][key]={
        "name": name,
        "dist_dir": str(dist_dir),
        "dist_files": dist,
        "dist_tree_sha256": tree_digest(dist),
        "dist_tree_sha256_excluding_dot_codex_plugin": tree_digest(dist_skip),
        "dist_file_count": len(dist),
        "dist_plugin_json": json.loads(cur_plugin_json_bytes),
        "head_plugin_json": json.loads(head_plugin_json_bytes),
        "head_plugin_json_sha256": sha(head_plugin_json_bytes),
        "head_plugin_json_bytes": len(head_plugin_json_bytes),
        "worktree_plugin_json_sha256": sha(cur_plugin_json_bytes),
        "worktree_plugin_json_bytes": len(cur_plugin_json_bytes),
        "plugin_json_diff_only_version": None,
        "zip": {
            "path": str(cur_zip_path),
            "bytes": len(cur_zip_bytes),
            "sha256": sha(cur_zip_bytes),
            "entries": cur_entries,
            "member_count": len(cur_entries),
            "matches_dist_all_members": all(x["same_bytes"] for x in cur_zip_vs_dist),
            "vs_dist": cur_zip_vs_dist,
            "head_zip": {
                "git_blob": subprocess.check_output(["git","-C",str(REPO),"rev-parse",f"HEAD:plugin-dist/{name}.zip"], env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), text=True).strip(),
                "bytes": len(head_zip_bytes),
                "sha256": sha(head_zip_bytes),
                "entries": head_entries,
                "member_count": len(head_entries),
            },
            "head_vs_current_zip": head_zip_vs_cur_zip,
        },
        "old_cache": {
            "dir": str(old_cache_dir),
            "exists": old_cache_dir.exists(),
            "file_count": len(old_cache),
            "tree_sha256": tree_digest(old_cache),
            "files": old_cache,
            "vs_current_dist": old_cache_vs_dist,
        },
        "new_cache": {
            "dir": str(new_cache_dir),
            "exists": new_cache_dir.exists(),
            "file_count": len(new_cache),
            "tree_sha256": tree_digest(new_cache),
            "tree_sha256_excluding_dot_codex_plugin": tree_digest(new_cache_nocodex),
            "files": new_cache,
            "vs_current_dist": new_cache_vs_dist,
            "vs_current_dist_excluding_dot_codex_plugin": new_cache_vs_dist_nocodex,
            "vs_old_cache": new_vs_old_cache,
        },
        "new_clp": {
            "dir": str(new_clp_dir),
            "file_count": len(new_clp),
            "tree_sha256": tree_digest(new_clp),
            "vs_new_cache": new_cache_vs_clp,
        },
        "old_clp": {
            "dir": str(old_clp_dir),
            "file_count": len(old_clp),
            "tree_sha256": tree_digest(old_clp),
            "vs_old_cache": compare(old_clp, old_cache),
        },
    }
    # exact old/new cache comparison
    p=result["plugins"][key]
    p["new_vs_old_cache"] = compare(old_cache, new_cache_nocodex)
    p["new_cache_vs_dist_summary"] = {
        "files_all_same_excluding_dot_codex_plugin": all(x["same"] for x in new_cache_vs_dist_nocodex),
        "different_paths": [x["path"] for x in new_cache_vs_dist_nocodex if not x["same"]],
    }
    p["old_cache_vs_dist_summary"] = {
        "all_same": all(x["same"] for x in old_cache_vs_dist),
        "different_paths": [x["path"] for x in old_cache_vs_dist if not x["same"]],
    }
    p["zip_old_vs_new_payload_diff"] = [
        {"member": x["path"], "same": x["same"], "head": x["a"], "worktree": x["b"]}
        for x in head_zip_vs_cur_zip if not x["same"]
    ]

result["cache_overview"]={
    "old_root": str(OLD),
    "new_root": str(NEW),
    "old_plugin_dirs": sorted(str(p.relative_to(OLD)) for p in OLD.glob("*/*") if p.is_dir()),
    "new_plugin_dirs": sorted(str(p.relative_to(NEW)) for p in NEW.glob("*/*") if p.is_dir()),
    "new_cache_contains_pa_ases_python": any(p.name in ("pa_ases","pa-ases") for p in NEW.rglob("*")),
    "new_cache_tree_all_files_count": sum(1 for p in NEW.rglob("*") if p.is_file()),
}
(OUT/"plugin_artifacts.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "cache_overview": result["cache_overview"],
    "plugins": {k: {
        "dist_tree_sha256": v["dist_tree_sha256"],
        "dist_file_count": v["dist_file_count"],
        "zip_bytes": v["zip"]["bytes"],
        "zip_sha256": v["zip"]["sha256"],
        "zip_members": v["zip"]["member_count"],
        "zip_matches_dist_all_members": v["zip"]["matches_dist_all_members"],
        "head_zip_bytes": v["zip"]["head_zip"]["bytes"],
        "head_zip_sha256": v["zip"]["head_zip"]["sha256"],
        "zip_changed_members": [x["member"] for x in v["zip_old_vs_new_payload_diff"]],
        "old_cache_tree_sha256": v["old_cache"]["tree_sha256"],
        "new_cache_tree_sha256": v["new_cache"]["tree_sha256"],
        "new_cache_tree_sha256_excluding_dot_codex_plugin": v["new_cache"]["tree_sha256_excluding_dot_codex_plugin"],
        "new_cache_vs_dist": v["new_cache_vs_dist_summary"],
        "old_cache_vs_dist": v["old_cache_vs_dist_summary"],
        "new_cache_file_count": v["new_cache"]["file_count"],
        "new_cache_vs_old_diff": [x["path"] for x in v["new_vs_old_cache"] if not x["same"]],
        "new_clp_vs_new_cache_diff": [x["path"] for x in v["new_clp"]["vs_new_cache"] if not x["same"]],
    } for k,v in result["plugins"].items()}
}, ensure_ascii=False, indent=2))
