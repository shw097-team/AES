"""Read-only CKRS version/RCA evidence collector.

All repository access is through git plumbing (no checkout, no writes).
Derived artifacts and temporary files are written only inside this lane.
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


WORKSPACE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
REPO = WORKSPACE / "AES-CKRS"
AES_REPO = WORKSPACE / "AES"
LANE = WORKSPACE / "research" / "aes-inner-chain-deep-rca-2026-12-24" / "lanes" / "ckrs-versions"
EVIDENCE = LANE / "evidence"
RAW = EVIDENCE / "raw"
TMP = EVIDENCE / "tmp"
CACHE_070 = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100\ckrs\0.7.0")
CACHE_060_LKG = Path(r"C:\Users\user\.codex\plugins\cache\ckrs-local\ckrs\0.6.0")

SKIP_TREE_PARTS = {"tests", "__pycache__", ".pytest_cache", ".git"}
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"}

ENV = os.environ.copy()
ENV.update({
    "GIT_OPTIONAL_LOCKS": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONUTF8": "1",
    "TEMP": str(TMP),
    "TMP": str(TMP),
    "TMPDIR": str(TMP),
})

VERSIONS = [
    ("v0.2.1", "baseline", None),
    ("v0.3.0", "baseline", "v0.2.1"),
    ("v0.5.0", "required_primary_history", "v0.3.0"),
    ("v0.5.1", "required_primary_history", "v0.5.0"),
    ("v0.5.2", "required_primary_history", "v0.5.1"),
    ("v0.6.0", "required_primary_history", "v0.5.2"),
    ("v0.6.1", "deprecated_counterexample", "v0.5.0"),
    ("v0.6.2", "deprecated_counterexample", "v0.6.1"),
    ("v0.7.0", "required_primary_history", "v0.6.0"),
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(args: list[str], *, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    proc = subprocess.run(
        args,
        cwd=str(cwd or REPO),
        env=ENV,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"command failed ({proc.returncode}): {args!r}\n"
            f"stdout={proc.stdout[:2000]!r}\nstderr={proc.stderr[:2000]!r}"
        )
    return proc


def git_bytes(args: list[str], repo: Path = REPO) -> bytes:
    return run(["git", "-C", str(repo), *args]).stdout


def git_text(args: list[str], repo: Path = REPO) -> str:
    return git_bytes(args, repo=repo).decode("utf-8", errors="replace")


def git_text_allow_nonzero(args: list[str], repo: Path = REPO) -> str:
    proc = run(["git", "-C", str(repo), *args], check=False)
    if proc.returncode not in (0, 1):
        raise RuntimeError(
            f"git command failed ({proc.returncode}): {args!r}\n"
            f"stderr={proc.stderr[:2000]!r}"
        )
    return proc.stdout.decode("utf-8", errors="replace")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, obj: Any) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def blob_batch(repo: Path, oids: list[str]) -> dict[str, bytes]:
    unique = sorted(set(oids))
    if not unique:
        return {}
    proc = subprocess.Popen(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=ENV,
    )
    payload = "".join(oid + "\n" for oid in unique).encode("ascii")
    out, err = proc.communicate(payload)
    if proc.returncode != 0:
        raise RuntimeError(f"cat-file --batch failed: {err[:1000]!r}")
    pos = 0
    blobs: dict[str, bytes] = {}
    for expected_oid in unique:
        nl = out.index(b"\n", pos)
        header = out[pos:nl].decode("ascii")
        pos = nl + 1
        header_parts = header.split()
        if len(header_parts) < 3 or header_parts[1] != "blob":
            raise RuntimeError(f"unexpected cat-file header: {header!r}")
        if header_parts[0] != expected_oid:
            raise RuntimeError(f"cat-file order mismatch: {header_parts[0]} != {expected_oid}")
        size = int(header_parts[2])
        blobs[expected_oid] = out[pos:pos + size]
        pos += size
        if out[pos:pos + 1] == b"\n":
            pos += 1
    return blobs


def ls_tree(repo: Path, rev: str, path_prefix: str | None = None) -> dict[str, dict[str, Any]]:
    args = ["ls-tree", "-r", "-z", rev]
    if path_prefix:
        args.extend(["--", path_prefix])
    raw = git_bytes(args, repo=repo)
    entries: dict[str, dict[str, Any]] = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        meta_b, path_b = item.split(b"\t", 1)
        mode, typ, oid = meta_b.decode("ascii").split()
        path = path_b.decode("utf-8", errors="replace")
        entries[path] = {"mode": mode, "type": typ, "oid": oid}
    return entries


def blob_map(repo: Path, entries: dict[str, dict[str, Any]]) -> dict[str, bytes]:
    fetched = blob_batch(repo, [e["oid"] for e in entries.values() if e["type"] == "blob"])
    return {
        path: fetched[e["oid"]]
        for path, e in entries.items()
        if e["type"] == "blob"
    }


def tree_digest_from_map(files: dict[str, bytes], prefix: str = "") -> str:
    rows: list[str] = []
    for path, data in files.items():
        rel = path[len(prefix):] if prefix and path.startswith(prefix) else path
        if any(part in SKIP_TREE_PARTS for part in rel.split("/")):
            continue
        rows.append(rel + "\0" + sha256(data) + "\n")
    return sha256("".join(sorted(rows)).encode("utf-8"))


def parse_tag_object(tag_name: str) -> dict[str, Any]:
    ref = f"refs/tags/{tag_name}"
    info = git_text(["cat-file", "-t", ref]).strip()
    obj_id = git_text(["rev-parse", ref]).strip()
    result: dict[str, Any] = {"ref": ref, "object_id": obj_id, "object_type": info}
    if info == "tag":
        raw = git_bytes(["cat-file", "tag", obj_id]).decode("utf-8", errors="replace")
        headers, _, message = raw.partition("\n\n")
        for line in headers.splitlines():
            if line.startswith("tagger "):
                # Keep only timestamp/timezone; omit identity fields.
                parts = line.rsplit(" ", 2)
                if len(parts) == 3:
                    result["tagger_timezone"] = parts[2]
            elif line.startswith("object "):
                result["peeled_object_id"] = line.split(" ", 1)[1].strip()
        result["message_subject"] = message.splitlines()[0].strip() if message else ""
        result["message_sha256"] = sha256(message.encode("utf-8"))
    return result


def parse_commit(rev: str, repo: Path = REPO) -> dict[str, Any]:
    fmt = "%H%x00%T%x00%P%x00%aI%x00%cI%x00%s%x00%b"
    raw = git_text(["show", "-s", f"--format={fmt}", rev], repo=repo)
    parts = raw.split("\x00")
    if len(parts) < 7:
        raise RuntimeError(f"unexpected commit format for {rev}")
    parent_ids = parts[2].split()
    parents = []
    for pid in parent_ids:
        msg = git_text(["show", "-s", "--format=%s", pid], repo=repo).strip()
        parents.append({"id": pid, "subject": msg})
    return {
        "id": parts[0].strip(),
        "tree_object_id": parts[1].strip(),
        "parents": parents,
        "parent_ids": parent_ids,
        "parent_count": len(parent_ids),
        "is_merge_commit": len(parent_ids) > 1,
        "author_date": parts[3].strip(),
        "committer_date": parts[4].strip(),
        "subject": parts[5].strip(),
        "body": parts[6].strip(),
    }


def regex_version(init_text: str) -> str | None:
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init_text, re.M)
    return m.group(1) if m else None


def py_metrics(files: dict[str, bytes], prefix: str) -> dict[str, Any]:
    total = nonblank = comment = 0
    for path, data in sorted(files.items()):
        if not path.startswith(prefix) or not path.endswith(".py"):
            continue
        lines = data.decode("utf-8", errors="replace").splitlines()
        total += len(lines)
        for line in lines:
            if line.strip():
                nonblank += 1
                if line.lstrip().startswith("#"):
                    comment += 1
    return {
        "python_files": sum(1 for p in files if p.startswith(prefix) and p.endswith(".py")),
        "physical_lines": total,
        "nonblank_lines": nonblank,
        "comment_only_lines": comment,
    }


def count_test_defs(files: dict[str, bytes], prefix: str) -> int:
    count = 0
    pat = re.compile(r"^\s*def\s+test_[A-Za-z0-9_]+\s*\(", re.M)
    for path, data in files.items():
        if path.startswith(prefix) and path.endswith(".py"):
            count += len(pat.findall(data.decode("utf-8", errors="replace")))
    return count


def json_from_git(rev: str, path: str) -> dict[str, Any] | None:
    try:
        raw = git_bytes(["show", f"{rev}:{path}"])
    except RuntimeError:
        return None
    return json.loads(raw)


def parse_numstat(raw: bytes) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for chunk in raw.split(b"\0"):
        if not chunk:
            continue
        parts = chunk.split(b"\t", 2)
        if len(parts) != 3:
            continue
        a, d, path_b = parts
        path = path_b.decode("utf-8", errors="replace")
        out[path] = {
            "added": None if a == b"-" else int(a),
            "deleted": None if d == b"-" else int(d),
            "binary": a == b"-",
        }
    return out


def parse_name_status(raw: bytes) -> dict[str, str]:
    chunks = raw.split(b"\0")
    out: dict[str, str] = {}
    i = 0
    while i + 1 < len(chunks):
        status_b = chunks[i]
        if not status_b:
            i += 1
            continue
        path_b = chunks[i + 1]
        status = status_b.decode("ascii", errors="replace")
        path = path_b.decode("utf-8", errors="replace")
        out[path] = status
        i += 2
    return out


def categorize_path(path: str, suffix: str = "") -> str:
    if path.startswith("plugin-dist/ckrs/scripts/"):
        return "runtime_python" if path.endswith(".py") else "runtime_script_assets"
    if path.startswith("plugin-dist/ckrs/skills/"):
        if suffix == ".py" or path.endswith(".py"):
            return "runtime_python"
        return "skill_docs"
    if path.startswith("plugin-dist/ckrs/tests/") or path.startswith("tests/"):
        return "tests"
    if path.startswith("releases/"):
        return "release_artifacts"
    if path.startswith("plugin-dist/ckrs/"):
        return "plugin_metadata_docs"
    return "repo_docs_research_other"


def diff_stats(prev: str | None, rev: str) -> dict[str, Any] | None:
    if not prev:
        return None
    numstat = parse_numstat(git_bytes(["diff", "--no-renames", "--numstat", "-z", prev, rev]))
    statuses = parse_name_status(git_bytes(["diff", "--no-renames", "--name-status", "-z", prev, rev]))
    categories: dict[str, dict[str, Any]] = OrderedDict()
    changed_files = []
    for path in sorted(numstat):
        ns = numstat[path]
        st = statuses.get(path, "?")
        cat = categorize_path(path, statuses.get(path, ""))
        bucket = categories.setdefault(cat, {
            "files": 0, "added": 0, "deleted": 0, "binary_files": 0, "paths": []
        })
        bucket["files"] += 1
        bucket["added"] += ns["added"] or 0
        bucket["deleted"] += ns["deleted"] or 0
        bucket["binary_files"] += 1 if ns["binary"] else 0
        bucket["paths"].append(path)
        changed_files.append({
            "path": path,
            "status": st,
            "added": ns["added"],
            "deleted": ns["deleted"],
            "binary": ns["binary"],
            "category": cat,
        })
    runtime_python_files = [x for x in changed_files if x["category"] == "runtime_python"]
    modules_added = []
    modules_deleted = []
    modules_modified = []
    for x in runtime_python_files:
        p = x["path"]
        if p.startswith("plugin-dist/ckrs/scripts/"):
            mod = p[len("plugin-dist/ckrs/scripts/"):]
            if x["status"].startswith("A"):
                modules_added.append(mod)
            elif x["status"].startswith("D"):
                modules_deleted.append(mod)
            else:
                modules_modified.append(mod)
    total_added = sum((x["added"] or 0) for x in changed_files)
    total_deleted = sum((x["deleted"] or 0) for x in changed_files)
    return {
        "from_tag": prev,
        "to_tag": rev,
        "total": {
            "files": len(changed_files),
            "added": total_added,
            "deleted": total_deleted,
            "binary_files": sum(1 for x in changed_files if x["binary"]),
        },
        "categories": categories,
        "runtime_python": {
            "files": len(runtime_python_files),
            "added": sum((x["added"] or 0) for x in runtime_python_files),
            "deleted": sum((x["deleted"] or 0) for x in runtime_python_files),
            "changed": runtime_python_files,
            "scripts_modules_added": sorted(modules_added),
            "scripts_modules_deleted": sorted(modules_deleted),
            "scripts_modules_modified": sorted(modules_modified),
        },
        "tests_changed": [x for x in changed_files if x["category"] == "tests"],
        "release_changed": [x for x in changed_files if x["category"] == "release_artifacts"],
        "non_test_non_release_product_paths": [
            x["path"] for x in changed_files
            if x["category"] in {"runtime_python", "runtime_script_assets", "skill_docs", "plugin_metadata_docs"}
        ],
        "changed_files": changed_files,
    }


def zip_summary(zip_bytes: bytes) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        members = OrderedDict()
        for n0 in names:
            n = n0[5:] if n0.startswith("ckrs/") else n0
            members[n] = zf.read(n0)
    tree = tree_digest_from_map(members)
    return {"members": members, "names": names, "tree_digest": tree}


def artifact_checks(ver: str, rev: str, plugin_files: dict[str, bytes], computed_tree: str, computed_manifest: str) -> dict[str, Any]:
    zip_path = f"releases/ckrs-{ver}-skills-plugin.zip"
    zip_probe = run(["git", "-C", str(REPO), "cat-file", "-e", f"{rev}:{zip_path}"], check=False)
    if zip_probe.returncode != 0:
        release_entries = ls_tree(REPO, rev, "releases")
        return {
            "zip_path": zip_path,
            "artifact_tracked_at_tag": False,
            "tracked_release_file_count": len(release_entries),
            "tracked_release_paths": sorted(release_entries)[:20],
            "note": "No conventional CKRS skills-plugin ZIP/receipts were tracked at this early baseline tag.",
        }
    zip_bytes = git_bytes(["show", f"{rev}:{zip_path}"])
    zs = zip_summary(zip_bytes)
    members = zs["members"]
    runtime_files = {
        p[len("plugin-dist/ckrs/"):]: b
        for p, b in plugin_files.items()
        if p.startswith("plugin-dist/ckrs/")
        and not any(part in SKIP_TREE_PARTS for part in p[len("plugin-dist/ckrs/"):].split("/"))
    }
    raw_mismatches = []
    for rel in sorted(set(members) & set(runtime_files)):
        if members[rel] != runtime_files[rel]:
            raw_mismatches.append({
                "path": rel,
                "zip_bytes": len(members[rel]),
                "tag_bytes": len(runtime_files[rel]),
                "zip_sha256": sha256(members[rel]),
                "tag_sha256": sha256(runtime_files[rel]),
                "zip_crlf_lines": members[rel].count(b"\r\n"),
                "tag_crlf_lines": runtime_files[rel].count(b"\r\n"),
            })
    manifest = json_from_git(rev, f"releases/ckrs-{ver}-package-manifest.json")
    report = json_from_git(rev, f"releases/ckrs-{ver}-package-report.json")
    receipt = json_from_git(rev, f"releases/ckrs-{ver}-release-receipt.json")
    pytest_receipt = json_from_git(rev, f"releases/ckrs-{ver}-pytest-receipt.json")
    install_probe = json_from_git(rev, f"releases/ckrs-{ver}-install-probe.json")
    pytest_log = git_bytes(["show", f"{rev}:releases/ckrs-{ver}-pytest.txt"])

    manifest_entries = (manifest or {}).get("files") or []
    manifest_mismatch = []
    for e in manifest_entries:
        rel = e.get("path")
        b = members.get(rel)
        if b is None or sha256(b) != e.get("sha256") or len(b) != e.get("bytes"):
            manifest_mismatch.append(rel)
    m_archive_sha = (manifest or {}).get("archive_sha256") or (manifest or {}).get("zip_sha256")
    m_archive_bytes = (manifest or {}).get("archive_bytes")
    if m_archive_bytes is None:
        m_archive_bytes = (manifest or {}).get("bytes")
    m_file_count = (manifest or {}).get("file_count")
    r_archive_sha = (report or {}).get("archive_sha256") or (report or {}).get("zip_sha256")
    r_archive_bytes = (report or {}).get("archive_bytes")
    if r_archive_bytes is None:
        r_archive_bytes = (report or {}).get("bytes")
    r_file_count = (report or {}).get("file_count", (report or {}).get("files"))

    artifact_fields = (receipt or {}).get("release_artifact") or {}
    declared_manifest_tree = (
        (manifest or {}).get("plugin_tree_sha256")
        or (manifest or {}).get("source_plugin_tree_sha256")
    )
    checks: dict[str, Any] = {
        "zip_path": zip_path,
        "artifact_tracked_at_tag": True,
        "zip_tracked_at_tag": True,
        "zip_bytes": len(zip_bytes),
        "zip_sha256": sha256(zip_bytes),
        "zip_file_count": len(members),
        "zip_tree_digest": zs["tree_digest"],
        "zip_vs_tag_raw_file_differences": raw_mismatches,
        "zip_matches_tag_raw_byte_identically": not raw_mismatches,
        "package_manifest_present": manifest is not None,
        "package_manifest_entries": len(manifest_entries),
        "package_manifest_entries_all_match_zip": not manifest_mismatch,
        "package_manifest_mismatches": manifest_mismatch,
        "package_manifest_archive_sha_matches_zip": m_archive_sha == sha256(zip_bytes),
        "package_manifest_archive_bytes_matches_zip": m_archive_bytes == len(zip_bytes),
        "package_manifest_file_count_matches_zip": m_file_count == len(members),
        "package_manifest_has_tree_field": declared_manifest_tree is not None,
        "package_manifest_declared_plugin_tree_sha256": declared_manifest_tree,
        "package_manifest_declared_tree_matches_tag_raw": (
            declared_manifest_tree == computed_tree if declared_manifest_tree is not None else None
        ),
        "package_manifest_declared_tree_matches_zip_members": (
            declared_manifest_tree == zs["tree_digest"] if declared_manifest_tree is not None else None
        ),
        "package_report_present": report is not None,
        "package_report_archive_sha_matches_zip": r_archive_sha == sha256(zip_bytes),
        "package_report_archive_bytes_matches_zip": r_archive_bytes == len(zip_bytes),
        "package_report_file_count_matches_zip": r_file_count == len(members),
        "package_report_crlf_in_zip_members": (report or {}).get("crlf_in_zip_members"),
        "release_receipt_present": receipt is not None,
        "release_receipt_version": (receipt or {}).get("version"),
        "release_receipt_status": (receipt or {}).get("release_status"),
        "release_receipt_tag": (receipt or {}).get("release_tag"),
        "release_receipt_rollback_lkg": (receipt or {}).get("rollback_lkg"),
        "release_receipt_plugin_tree_sha256": (receipt or {}).get("plugin_tree_sha256"),
        "release_receipt_tree_matches_tag_raw": (receipt or {}).get("plugin_tree_sha256") == computed_tree,
        "release_receipt_manifest_matches_tag_raw": (receipt or {}).get("plugin_manifest_sha256") == computed_manifest,
        "release_receipt_archive_sha_matches_zip": artifact_fields.get("sha256") == sha256(zip_bytes),
        "release_receipt_archive_bytes_matches_zip": artifact_fields.get("bytes") == len(zip_bytes),
        "release_receipt_archive_files_matches_zip": artifact_fields.get("files") == len(members),
        "release_receipt_install_tree_match_flag": ((receipt or {}).get("verification") or {}).get("install_tree_match"),
        "release_receipt_extracted_zip_tree_match_flag": ((receipt or {}).get("verification") or {}).get("extracted_zip_tree_match"),
        "pytest_receipt_present": pytest_receipt is not None,
        "pytest_receipt_passed": (pytest_receipt or {}).get("passed"),
        "pytest_receipt_failed": (pytest_receipt or {}).get("failed"),
        "pytest_receipt_duration_seconds": (pytest_receipt or {}).get("duration_seconds"),
        "pytest_receipt_tree_matches_tag_raw": (pytest_receipt or {}).get("plugin_tree_sha256") == computed_tree,
        "pytest_receipt_raw_sha256": (pytest_receipt or {}).get("raw_sha256"),
        "pytest_actual_raw_sha256": sha256(pytest_log),
        "pytest_receipt_raw_sha_matches_log": (pytest_receipt or {}).get("raw_sha256") == sha256(pytest_log),
        "pytest_receipt_raw_bytes_matches_log": (pytest_receipt or {}).get("raw_bytes") == len(pytest_log),
        "pytest_raw_log_bytes": len(pytest_log),
        "pytest_raw_log_sha256": sha256(pytest_log),
        "install_probe_present": install_probe is not None,
        "install_probe_installed_version": (install_probe or {}).get("installed_version"),
        "install_probe_installed_tree_sha256": (install_probe or {}).get("installed_tree_sha256"),
        "install_probe_expected_tree_sha256": (install_probe or {}).get("expected_tree_sha256"),
        "install_probe_tree_match_flag": (install_probe or {}).get("tree_match"),
        "install_probe_installed_matches_tag_raw": (install_probe or {}).get("installed_tree_sha256") == computed_tree,
        "install_probe_expected_matches_tag_raw": (install_probe or {}).get("expected_tree_sha256") == computed_tree,
        "install_probe_rollback_drill_ok": ((install_probe or {}).get("rollback_drill") or {}).get("ok"),
        "all_release_receipts_are_tracked_at_tag": all(
            git_text(["cat-file", "-e", f"{rev}:releases/ckrs-{ver}-{suffix}"]) == ""
            for suffix in [
                "release-receipt.json",
                "pytest-receipt.json",
                "pytest.txt",
                "install-probe.json",
                "package-manifest.json",
                "package-report.json",
                "skills-plugin.zip",
            ]
        ),
    }
    if ver == "0.7.0":
        raw_probe = git_bytes(["show", f"{rev}:releases/ckrs-0.7.0-install-probe-raw.txt"]).decode(
            "utf-8", errors="replace"
        )
        checks["install_probe_raw_uses_repo_plugin_dist"] = "plugin-dist\\\\ckrs" in raw_probe or "plugin-dist/ckrs" in raw_probe
        checks["install_probe_raw_mentions_zip"] = ".zip" in raw_probe.lower()
        checks["install_probe_raw_paths_are_research_probe_home"] = "ckrs-probe-home" in raw_probe
    return checks


def build_version(ver: str) -> dict[str, Any]:
    rev = f"v{ver}"
    tag_info = parse_tag_object(rev)
    commit = parse_commit(f"{rev}^{{commit}}")
    plugin_entries = ls_tree(REPO, f"{rev}^{{commit}}", "plugin-dist/ckrs")
    plugin_files = blob_map(REPO, plugin_entries)
    plugin_tree_sha = tree_digest_from_map(plugin_files, "plugin-dist/ckrs/")
    manifest_bytes = plugin_files["plugin-dist/ckrs/plugin.json"]
    manifest_sha = sha256(manifest_bytes)
    manifest = json.loads(manifest_bytes.decode("utf-8-sig"))
    init_bytes = plugin_files.get("plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py", b"")
    init_version = regex_version(init_bytes.decode("utf-8", errors="replace"))
    runtime_py = py_metrics(plugin_files, "plugin-dist/ckrs/scripts/")
    tests_py = py_metrics(plugin_files, "plugin-dist/ckrs/tests/")
    test_defs = count_test_defs(plugin_files, "plugin-dist/ckrs/tests/")
    test_files = sorted(
        p[len("plugin-dist/ckrs/"):] for p in plugin_files
        if p.startswith("plugin-dist/ckrs/tests/")
    )
    runtime_modules = sorted(
        p[len("plugin-dist/ckrs/scripts/ckrs_runtime/"):]
        for p in plugin_files
        if p.startswith("plugin-dist/ckrs/scripts/ckrs_runtime/")
        and p.endswith(".py")
    )
    plugin_subtree = git_text(["rev-parse", f"{rev}^{{commit}}:plugin-dist/ckrs"]).strip()
    artifact = artifact_checks(ver, f"{rev}^{{commit}}", plugin_files, plugin_tree_sha, manifest_sha)
    return {
        "version": ver,
        "tag": tag_info,
        "commit": commit,
        "plugin": {
            "subtree_object_id": plugin_subtree,
            "file_count_total": len(plugin_files),
            "runtime_file_count": sum(
                1 for p in plugin_files
                if not any(part in SKIP_TREE_PARTS for part in p[len("plugin-dist/ckrs/"):].split("/"))
            ),
            "test_file_count": len(test_files),
            "test_files": test_files,
            "runtime_modules_under_ckrs_runtime": runtime_modules,
            "scripts_python_metrics": runtime_py,
            "tests_python_metrics": tests_py,
            "static_test_function_count_plugin_tests": test_defs,
            "plugin_tree_sha256": plugin_tree_sha,
            "plugin_manifest_sha256": manifest_sha,
            "plugin_json_name": manifest.get("name"),
            "plugin_json_version": manifest.get("version"),
            "runtime_init_version": init_version,
            "runtime_init_version_matches_manifest": init_version == manifest.get("version"),
        },
        "artifact_and_receipts": artifact,
    }


def ast_inventory(source: str) -> dict[str, Any]:
    tree = ast.parse(source)
    classes = []
    functions = []
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append({
                "name": node.name,
                "lineno": node.lineno,
                "end_lineno": getattr(node, "end_lineno", None),
                "methods": [
                    n.name for n in node.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                ],
            })
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({
                "name": node.name,
                "lineno": node.lineno,
                "end_lineno": getattr(node, "end_lineno", None),
            })
        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = ("." * node.level) + (node.module or "")
            imports.append(base)
            imports.extend(f"{base}.{alias.name}" for alias in node.names)
    lines = source.splitlines()
    total = len(lines)
    nonblank = sum(1 for line in lines if line.strip())
    comment = sum(1 for line in lines if line.strip() and line.lstrip().startswith("#"))
    return {
        "total_lines": total,
        "nonblank_lines": nonblank,
        "comment_only_lines": comment,
        "code_like_lines_excluding_blank_and_comment": nonblank - comment,
        "class_count": len(classes),
        "classes": classes,
        "function_and_method_count": len(functions),
        "functions_and_methods": functions,
        "top_level_imports": sorted(set(imports)),
    }


def extract_final_import_graph(rev: str) -> dict[str, Any]:
    entries: dict[str, dict[str, Any]] = {}
    for prefix in [
        "plugin-dist/ckrs/scripts",
        "plugin-dist/ckrs/skills",
        "plugin-dist/ckrs/tests",
    ]:
        entries.update(ls_tree(REPO, rev, prefix))
    files = blob_map(REPO, entries)
    path_to_imports: dict[str, list[str]] = {}
    knowledge_importers = []
    for path, data in sorted(files.items()):
        if not path.endswith(".py"):
            continue
        if not (path.startswith("plugin-dist/ckrs/scripts/") or path.startswith("plugin-dist/ckrs/skills/") or path.startswith("plugin-dist/ckrs/tests/")):
            continue
        text = data.decode("utf-8", errors="replace")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        mods = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = ("." * node.level) + (node.module or "")
                mods.append(base)
                mods.extend(f"{base}.{alias.name}" for alias in node.names)
        mods = sorted(set(mods))
        path_to_imports[path] = mods
        if "knowledge_v1" in text and any("knowledge_v1" in m for m in mods):
            knowledge_importers.append({
                "path": path,
                "is_test": "/tests/" in path,
                "imports": [m for m in mods if "knowledge_v1" in m],
            })
    runtime_importers = [x for x in knowledge_importers if not x["is_test"] and "/tests/" not in x["path"]]
    test_importers = [x for x in knowledge_importers if x["is_test"] or "/tests/" in x["path"]]
    return {
        "python_files_scanned": len(path_to_imports),
        "knowledge_v1_importers_all": knowledge_importers,
        "knowledge_v1_runtime_importers": runtime_importers,
        "knowledge_v1_test_importers": test_importers,
        "git_grep_knowledge_v1_runtime_non_docs": git_text_allow_nonzero([
            "grep", "-n", "-I", "knowledge_v1", rev, "--",
            "plugin-dist/ckrs/scripts", "plugin-dist/ckrs/skills",
            ":!plugin-dist/ckrs/skills/**/*.md",
        ]),
        "git_grep_knowledge_v1_all_plugin_code": git_text_allow_nonzero([
            "grep", "-n", "-I", "knowledge_v1", rev, "--",
            "plugin-dist/ckrs/scripts", "plugin-dist/ckrs/skills", "plugin-dist/ckrs/tests",
        ]),
    }


def aes_pre_fix_comparison() -> dict[str, Any]:
    aes_pre_rev = "c7fdb159299a0e5be133b3e7e1e8635987691799"
    aes_pre_path = "src/aes/knowledge_v1.py"
    aes_pre = git_bytes(["show", f"{aes_pre_rev}:{aes_pre_path}"], repo=AES_REPO)
    aes_commit = parse_commit(aes_pre_rev, repo=AES_REPO)
    ckrs_rev = "v0.7.0"
    ckrs_path = "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"
    ckrs = git_bytes(["show", f"{ckrs_rev}:{ckrs_path}"])
    ckrs_commit = parse_commit("7104d26814309ac4635366db44775df5d9710447")
    aes_lines = aes_pre.decode("utf-8").splitlines()
    ckrs_lines = ckrs.decode("utf-8").splitlines()
    header_removed_aes = "\n".join(aes_lines[1:]) + "\n"
    header_removed_ckrs = "\n".join(ckrs_lines[1:]) + "\n"
    diff_lines = list(difflib.unified_diff(
        aes_lines, ckrs_lines,
        fromfile=f"AES@{aes_pre_rev}:{aes_pre_path}",
        tofile=f"AES-CKRS@v0.7.0:{ckrs_path}",
        lineterm="",
    ))
    return {
        "aes_pre_fix": {
            "commit": aes_commit,
            "path": aes_pre_path,
            "git_blob_oid": git_text(["rev-parse", f"{aes_pre_rev}:{aes_pre_path}"], repo=AES_REPO).strip(),
            "bytes": len(aes_pre),
            "sha256": sha256(aes_pre),
            "lines": len(aes_lines),
        },
        "ckrs_v070": {
            "commit": ckrs_commit,
            "path": ckrs_path,
            "git_blob_oid": git_text(["rev-parse", f"{ckrs_rev}:{ckrs_path}"]).strip(),
            "bytes": len(ckrs),
            "sha256": sha256(ckrs),
            "lines": len(ckrs_lines),
        },
        "byte_identical": aes_pre == ckrs,
        "unified_diff_line_count": len(diff_lines),
        "unified_diff": diff_lines,
        "changed_line_count": sum(1 for l in diff_lines if (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---"))),
        "identical_after_first_docstring_line": header_removed_aes == header_removed_ckrs,
        "sha256_after_first_docstring_line_aes": sha256(header_removed_aes.encode("utf-8")),
        "sha256_after_first_docstring_line_ckrs": sha256(header_removed_ckrs.encode("utf-8")),
        "sequence_match_ratio_text": round(difflib.SequenceMatcher(None, aes_pre.decode("utf-8"), ckrs.decode("utf-8")).ratio(), 9),
        "commit_time_order_utc": {
            "aes_pre_fix": aes_commit["committer_date"],
            "ckrs_v070": ckrs_commit["committer_date"],
        },
        "causal_limit": (
            "Commit objects establish that AES pre-fix bytes existed earlier and that only "
            "the first docstring line differs. Hash/line evidence establishes near-verbatim "
            "body relationship, not independent rewrite. Explicit copy/transfer intent or "
            "human/agent causal direction requires session evidence."
        ),
    }


def directory_tree_info(root: Path) -> dict[str, Any]:
    if not root.exists():
        return {"exists": False}
    files = {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    st = root.stat()
    return {
        "exists": True,
        "path": str(root),
        "file_count_total": len(files),
        "tree_digest": tree_digest_from_map(files),
        "runtime_file_count": sum(
            1 for p in files
            if not any(part in SKIP_TREE_PARTS for part in p.split("/"))
        ),
        "created_time_utc": datetime.fromtimestamp(st.st_ctime, timezone.utc).isoformat(),
        "modified_time_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
        "files": files,
    }


def cache_drift(tag_plugin_files: dict[str, bytes], tag_tree: str) -> dict[str, Any]:
    cache = directory_tree_info(CACHE_070)
    lkg = directory_tree_info(CACHE_060_LKG)
    if not cache.get("exists"):
        return {"cache_exists": False}
    cache_files = cache.pop("files")
    tag_rel = {p[len("plugin-dist/ckrs/"):]: b for p, b in tag_plugin_files.items()}
    missing = sorted(set(tag_rel) - set(cache_files))
    extra = sorted(set(cache_files) - set(tag_rel))
    modified = []
    for rel in sorted(set(cache_files) & set(tag_rel)):
        if cache_files[rel] != tag_rel[rel]:
            modified.append({
                "path": rel,
                "is_test": rel.startswith("tests/") or "/tests/" in rel,
                "cache_bytes": len(cache_files[rel]),
                "tag_bytes": len(tag_rel[rel]),
                "cache_sha256": sha256(cache_files[rel]),
                "tag_sha256": sha256(tag_rel[rel]),
            })
    # Compare cache to the LF-normalized tracked ZIP members too.
    zip_bytes = git_bytes(["show", "v0.7.0:releases/ckrs-0.7.0-skills-plugin.zip"])
    zs = zip_summary(zip_bytes)
    zip_members = zs["members"]
    zip_diff = []
    for rel in sorted(set(cache_files) & set(zip_members)):
        if cache_files[rel] != zip_members[rel]:
            zip_diff.append(rel)
    return {
        "cache_0_7_0": {
            "exists": True,
            "path": cache["path"],
            "tree_digest": cache["tree_digest"],
            "file_count_total": cache["file_count_total"],
            "runtime_file_count": cache["runtime_file_count"],
            "created_time_utc": cache["created_time_utc"],
            "modified_time_utc": cache["modified_time_utc"],
            "matches_tag_v070_raw_tree": cache["tree_digest"] == tag_tree,
            "matches_tracked_zip_member_tree": cache["tree_digest"] == zs["tree_digest"],
            "missing_vs_tag": missing,
            "extra_vs_tag": extra,
            "modified_vs_tag_count": len(modified),
            "modified_vs_tag": modified,
            "runtime_missing_vs_tag": [p for p in missing if not p.startswith("tests/")],
            "runtime_modified_vs_tag": [m for m in modified if not m["is_test"]],
            "tests_missing_vs_tag": [p for p in missing if p.startswith("tests/")],
            "tests_modified_vs_tag": [m for m in modified if m["is_test"]],
        },
        "cache_lkg_0_6_0": {
            "exists": lkg.get("exists"),
            "path": lkg.get("path"),
            "tree_digest": lkg.get("tree_digest"),
            "matches_v060_tag_tree": lkg.get("tree_digest") == "6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1",
        },
        "three_distinct_0_7_0_trees": {
            "tag_and_worktree_raw": tag_tree,
            "tracked_zip_extracted_lf_normalized": zs["tree_digest"],
            "host_cache_aes_fullstack_v100_existing": cache["tree_digest"],
            "pairwise_equal": {
                "tag_equals_zip": tag_tree == zs["tree_digest"],
                "tag_equals_cache": tag_tree == cache["tree_digest"],
                "zip_equals_cache": zs["tree_digest"] == cache["tree_digest"],
            },
        },
        "cache_vs_zip_modified_paths": zip_diff,
    }


def run_cli_probe(script: Path, label: str, args: list[str]) -> dict[str, Any]:
    proc = run([sys.executable, "-B", str(script), *args], cwd=LANE)
    payload = {
        "label": label,
        "command": [sys.executable, "-B", str(script), *args],
        "exit_code": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", errors="replace"),
        "stderr": proc.stderr.decode("utf-8", errors="replace"),
    }
    write_text(RAW / f"cli_{label}.txt", (
        f"$ {label}\n"
        f"exit_code={proc.returncode}\n"
        f"--- stdout ---\n{payload['stdout']}\n"
        f"--- stderr ---\n{payload['stderr']}\n"
    ))
    return payload


def run_zip_extract_cli_probe() -> dict[str, Any]:
    extract_root = TMP / "zip070_extract"
    if extract_root.exists():
        shutil.rmtree(extract_root)
    extract_root.mkdir(parents=True, exist_ok=True)
    zip_bytes = git_bytes(["show", "v0.7.0:releases/ckrs-0.7.0-skills-plugin.zip"])
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            # Zip-slip guard for lane-local extraction.
            target = (extract_root / info.filename).resolve()
            if not str(target).startswith(str(extract_root.resolve())):
                raise RuntimeError(f"unsafe zip member path: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info.filename))
    script = extract_root / "scripts" / "ckrs.py"
    version_res = run_cli_probe(script, "zip070_extracted_version", ["version"])
    files = {
        p.relative_to(extract_root).as_posix(): p.read_bytes()
        for p in extract_root.rglob("*")
        if p.is_file()
    }
    out = {
        "extract_root_within_lane": str(extract_root),
        "extracted_tree_digest": tree_digest_from_map(files),
        "cli_version_exit_code": version_res["exit_code"],
        "cli_version_json": json.loads(version_res["stdout"]) if version_res["stdout"].strip().startswith("{") else None,
        "cli_version_stdout_raw": version_res["stdout"],
    }
    shutil.rmtree(extract_root)
    return out


def run_targeted_pytest() -> dict[str, Any]:
    test_path = REPO / "plugin-dist" / "ckrs" / "tests" / "test_knowledge_v1.py"
    args = [
        sys.executable, "-B", "-m", "pytest", "-o", "addopts=", "-q",
        "-p", "no:cacheprovider", str(test_path),
    ]
    proc = run(args, cwd=LANE, check=False)
    text = (
        f"$ {' '.join(args)}\n"
        f"exit_code={proc.returncode}\n"
        f"--- stdout ---\n{proc.stdout.decode('utf-8', errors='replace')}\n"
        f"--- stderr ---\n{proc.stderr.decode('utf-8', errors='replace')}\n"
    )
    write_text(RAW / "pytest_knowledge_v1_rerun.txt", text)
    return {
        "command": args,
        "cwd": str(LANE),
        "exit_code": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", errors="replace"),
        "stderr": proc.stderr.decode("utf-8", errors="replace"),
        "raw_evidence": "evidence/raw/pytest_knowledge_v1_rerun.txt",
    }


def main() -> int:
    for d in [RAW, TMP]:
        d.mkdir(parents=True, exist_ok=True)

    # Top-level raw snapshots (read-only git calls).
    write_text(
        RAW / "git_refs.txt",
        git_text([
            "for-each-ref", "--sort=creatordate",
            "--format=%(refname)%09%(objecttype)%09%(objectname)%09%(*objectname)%09%(creatordate:iso-strict)%09%(subject)",
            "refs/tags", "refs/heads", "refs/remotes",
        ]),
    )
    write_text(
        RAW / "git_history.txt",
        git_text([
            "log", "--all", "--date=iso-strict",
            "--pretty=format:%H%x09%P%x09%ad%x09%cd%x09%s",
            "--reverse",
        ]) + "\n",
    )
    current_status = git_text(["status", "--porcelain=v2", "--branch"])
    head = parse_commit("HEAD")
    write_text(RAW / "repo_status.txt", current_status)

    versions_out = []
    tag_data = {}
    diff_outputs = {}
    for tag_name, role, predecessor in VERSIONS:
        ver = tag_name[1:]
        info = build_version(ver)
        info["role"] = role
        info["diff_basis"] = predecessor
        info["diff_from_basis"] = diff_stats(predecessor, tag_name) if predecessor else None
        versions_out.append(info)
        tag_data[tag_name] = info
        if predecessor:
            diff_outputs[f"{predecessor}..{tag_name}"] = {
                "total": info["diff_from_basis"]["total"],
                "categories": {
                    k: {kk: vv for kk, vv in v.items() if kk != "paths"}
                    for k, v in info["diff_from_basis"]["categories"].items()
                },
                "runtime_python": {
                    k: v for k, v in info["diff_from_basis"]["runtime_python"].items()
                    if k != "changed"
                },
            }

    # Raw numstat/name-status for required adjacent comparisons.
    diff_text_parts = []
    for prev, cur in [
        ("v0.3.0", "v0.5.0"), ("v0.5.0", "v0.5.1"), ("v0.5.1", "v0.5.2"),
        ("v0.5.2", "v0.6.0"), ("v0.6.0", "v0.7.0"),
        ("v0.5.0", "v0.6.1"), ("v0.6.1", "v0.6.2"),
    ]:
        diff_text_parts.append(f"===== {prev}..{cur} : numstat =====\n")
        diff_text_parts.append(git_text(["diff", "--no-renames", "--numstat", prev, cur]))
        diff_text_parts.append(f"\n===== {prev}..{cur} : name-status =====\n")
        diff_text_parts.append(git_text(["diff", "--no-renames", "--name-status", prev, cur]))
    write_text(RAW / "adjacent_diff_numstat.txt", "".join(diff_text_parts))
    write_json(RAW / "adjacent_diff_summary.json", diff_outputs)

    # Detailed 0.7.0 knowledge_v1 feature evidence.
    kv_path = "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"
    kv_bytes = git_bytes(["show", f"v0.7.0:{kv_path}"])
    kv_source = kv_bytes.decode("utf-8")
    kv_inventory = ast_inventory(kv_source)
    kv_inventory.update({
        "path": kv_path,
        "commit": "7104d26814309ac4635366db44775df5d9710447",
        "sha256": sha256(kv_bytes),
        "bytes": len(kv_bytes),
        "new_in_v070": True,
        "present_in_v060": run(["git", "-C", str(REPO), "cat-file", "-e", f"v0.6.0:{kv_path}"], check=False).returncode == 0,
    })
    kv_test_path = "plugin-dist/ckrs/tests/test_knowledge_v1.py"
    kv_test_bytes = git_bytes(["show", f"v0.7.0:{kv_test_path}"])
    kv_test_inventory = ast_inventory(kv_test_bytes.decode("utf-8"))
    kv_test_inventory.update({"path": kv_test_path, "sha256": sha256(kv_test_bytes), "bytes": len(kv_test_bytes)})
    import_graph = extract_final_import_graph("v0.7.0")
    write_text(
        RAW / "v070_import_graph.txt",
        "===== AST importers of knowledge_v1 =====\n"
        + json.dumps(import_graph, ensure_ascii=False, indent=2)
        + "\n===== git grep runtime code/skills (non-md) =====\n"
        + import_graph["git_grep_knowledge_v1_runtime_non_docs"]
        + "\n===== git grep all plugin code/tests =====\n"
        + import_graph["git_grep_knowledge_v1_all_plugin_code"]
        + "\n",
    )
    aes_compare = aes_pre_fix_comparison()
    write_text(RAW / "v070_knowledge_v1_vs_aes_pre_diff.txt", "\n".join(aes_compare["unified_diff"]) + "\n")

    # 0.7.0 selected raw release evidence in one sanitized/structured artifact.
    v070_files = {}
    for name in [
        "releases/ckrs-0.7.0-release-receipt.json",
        "releases/ckrs-0.7.0-pytest-receipt.json",
        "releases/ckrs-0.7.0-pytest.txt",
        "releases/ckrs-0.7.0-install-probe.json",
        "releases/ckrs-0.7.0-install-probe-raw.txt",
        "releases/ckrs-0.7.0-package-report.json",
        "releases/ckrs-0.7.0-package-manifest.json",
        "releases/ckrs-0.7.0-release-notes.md",
    ]:
        v070_files[name] = git_bytes(["show", f"v0.7.0:{name}"]).decode("utf-8", errors="replace")
    write_json(RAW / "v070_release_evidence.json", v070_files)

    # Current worktree/tag CLI evidence and direct tests.
    live_script = REPO / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
    cli_version = run_cli_probe(live_script, "worktree_version", ["version"])
    cli_capabilities = run_cli_probe(live_script, "worktree_capabilities", ["capabilities"])
    cli_plugins = run_cli_probe(live_script, "worktree_plugins", ["plugins"])
    zip_probe = run_zip_extract_cli_probe()
    pytest_rerun = run_targeted_pytest()

    # Cache/mount drift and all 0.7.0 signing identities.
    v070 = tag_data["v0.7.0"]
    v070_entries = ls_tree(REPO, "v0.7.0", "plugin-dist/ckrs")
    v070_plugin_files = blob_map(REPO, v070_entries)
    drift = cache_drift(v070_plugin_files, v070["plugin"]["plugin_tree_sha256"])
    write_json(RAW / "cache_drift.json", drift)

    # Cross-check whether 0.7.0 tag/HEAD/worktree artifacts are identical.
    worktree_artifacts = {}
    for rel in [
        "releases/ckrs-0.7.0-release-receipt.json",
        "releases/ckrs-0.7.0-pytest-receipt.json",
        "releases/ckrs-0.7.0-pytest.txt",
        "releases/ckrs-0.7.0-install-probe.json",
        "releases/ckrs-0.7.0-package-manifest.json",
        "releases/ckrs-0.7.0-package-report.json",
        "releases/ckrs-0.7.0-skills-plugin.zip",
        "releases/ckrs-0.7.0-install-probe-raw.txt",
        "releases/ckrs-0.7.0-release-notes.md",
    ]:
        tag_bytes = git_bytes(["show", f"v0.7.0:{rel}"])
        wt_path = REPO / rel
        wt_bytes = wt_path.read_bytes() if wt_path.exists() else None
        worktree_artifacts[rel] = {
            "tag_sha256": sha256(tag_bytes),
            "tag_bytes": len(tag_bytes),
            "worktree_exists": wt_bytes is not None,
            "worktree_equal_to_tag": wt_bytes == tag_bytes if wt_bytes is not None else False,
        }

    # Worktree/tag equal and status.
    current = {
        "head": head,
        "branch": "main",
        "status_porcelain_v2": current_status,
        "worktree_clean": len([l for l in current_status.splitlines() if l and not l.startswith("#")]) == 0,
        "tag_v070_peels_to_head": parse_commit("v0.7.0^{commit}")["id"] == head["id"],
        "v070_release_artifacts_worktree_vs_tag": worktree_artifacts,
        "remote_names": [x for x in git_text(["remote"]).splitlines() if x.strip()],
    }

    # Tag/commit/tree lineage summary.
    lineage_rows = []
    for tag_name, role, predecessor in VERSIONS:
        commit = tag_data[tag_name]["commit"]
        if predecessor:
            anc = run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", predecessor, tag_name], check=False).returncode == 0
            mb = git_text(["merge-base", predecessor, tag_name]).strip()
        else:
            anc, mb = None, None
        lineage_rows.append({
            "tag": tag_name,
            "role": role,
            "peeled_commit": commit["id"],
            "commit_tree": commit["tree_object_id"],
            "parents": commit["parents"],
            "is_merge_commit": commit["is_merge_commit"],
            "committer_date": commit["committer_date"],
            "diff_basis": predecessor,
            "diff_basis_is_ancestor": anc,
            "merge_base_with_diff_basis": mb,
        })
    write_json(RAW / "tag_lineage.json", lineage_rows)

    # Final computed bundle used by report/matrix writer.
    computed = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "current_repo": current,
        "lineage": lineage_rows,
        "versions": versions_out,
        "feature_knowledge_v1": {
            "module_inventory": kv_inventory,
            "test_inventory": kv_test_inventory,
            "import_graph": import_graph,
            "aes_pre_fix_comparison": aes_compare,
        },
        "mount_drift": drift,
        "cli_probes": {
            "worktree_version": cli_version,
            "worktree_capabilities": cli_capabilities,
            "worktree_plugins": cli_plugins,
            "zip070_extracted_version": zip_probe,
        },
        "pytest_rerun": pytest_rerun,
    }
    write_json(RAW / "versions_computed.json", computed)

    print(json.dumps({
        "ok": True,
        "generated_at_utc": computed["generated_at_utc"],
        "versions": [
            {
                "version": v["version"],
                "role": v["role"],
                "tag": v["tag"]["object_id"],
                "commit": v["commit"]["id"],
                "plugin_tree": v["plugin"]["plugin_tree_sha256"],
                "zip_sha": v["artifact_and_receipts"].get("zip_sha256"),
                "zip_tree": v["artifact_and_receipts"].get("zip_tree_digest"),
                "diff_basis": v["diff_basis"],
                "diff_total_files": (v["diff_from_basis"] or {}).get("total", {}).get("files"),
                "diff_runtime_python": (v["diff_from_basis"] or {}).get("runtime_python", {}).get("files"),
            }
            for v in versions_out
        ],
        "knowledge_v1": {
            "lines": kv_inventory["total_lines"],
            "functions": kv_inventory["function_and_method_count"],
            "classes": kv_inventory["class_count"],
            "runtime_importers": len(import_graph["knowledge_v1_runtime_importers"]),
            "test_importers": len(import_graph["knowledge_v1_test_importers"]),
            "aes_identical_after_first_line": aes_compare["identical_after_first_docstring_line"],
        },
        "cache_drift": drift.get("three_distinct_0_7_0_trees"),
        "pytest_exit": pytest_rerun["exit_code"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
