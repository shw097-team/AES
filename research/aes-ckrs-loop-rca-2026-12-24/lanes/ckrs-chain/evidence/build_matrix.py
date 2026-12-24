from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path


WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
LANE = WS / "research/aes-ckrs-loop-rca-2026-12-24/lanes/ckrs-chain"
EVID = LANE / "evidence"
REPO = WS / "AES-CKRS"


def git(*args: str) -> tuple[int, str]:
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    p = subprocess.run(
        ["git", "--no-optional-locks", "--no-pager", "-c", "core.fsmonitor=false", "-C", str(REPO), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
    )
    return p.returncode, p.stdout.strip()


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sanitize_remote(line: str) -> str:
    return re.sub(r"(?i)(https?://)[^/@\s]+@", r"\1[REDACTED]@", line)


def ckrs_tree(root: Path) -> str:
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha_file(p) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def main() -> None:
    art = json.loads((EVID / "artifact-analysis.json").read_text(encoding="utf-8"))
    lock = json.loads((EVID / "aes-binding/05_lock_profile_crosscheck.json").read_text(encoding="utf-8"))
    _, status_v2 = git("status", "--porcelain=v2", "--branch", "--untracked-files=all")
    _, head = git("rev-parse", "HEAD")
    _, branch = git("branch", "--show-current")
    _, after = git("log", "v0.6.0..HEAD", "--format=%H%x09%ad%x09%s", "--date=iso-strict")
    rc073, tag070 = git("tag", "--list", "v0.7.0")
    rc_remotes, remotes = git("remote", "-v")
    _, staged = git("diff", "--cached", "--name-status")
    _, tags_at_head = git("tag", "--points-at", "HEAD", "--format=%(refname:short)")
    _, log_head = git("log", "-1", "--date=iso-strict", "--format=%H%x09%ad%x09%s")
    status_lines = [line for line in status_v2.splitlines() if line]
    change_lines = [line for line in status_lines if not line.startswith("# ")]
    remotes_list = [sanitize_remote(x) for x in remotes.splitlines() if x.strip()]
    dist_dir = REPO / "plugin-dist/ckrs"
    suspect_path = dist_dir / "scripts/ckrs_runtime/knowledge_v1.py"
    suspect_meta = {
        "path": str(suspect_path),
        "exists": suspect_path.is_file(),
        "created_utc": (
            datetime.fromtimestamp(suspect_path.stat().st_ctime, tz=timezone.utc).isoformat()
            if suspect_path.is_file() else None
        ),
        "bytes": suspect_path.stat().st_size if suspect_path.is_file() else None,
        "sha256": sha_file(suspect_path) if suspect_path.is_file() else None,
    }
    current_dist_tree = ckrs_tree(dist_dir)
    current_dist_files = sum(1 for p in dist_dir.rglob("*") if p.is_file())
    current_dist_manifest = sha_file(dist_dir / "plugin.json")
    current_dist_version = json.loads((dist_dir / "plugin.json").read_text(encoding="utf-8-sig"))["version"]
    current_zip_sha = sha_file(REPO / "releases/ckrs-0.7.0-skills-plugin.zip")
    expected_tree = "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a"
    cache_path = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100\ckrs\0.7.0")
    current_cache_tree = ckrs_tree(cache_path) if cache_path.is_dir() else ""

    s = art["summaries"]
    c = art["comparisons"]
    raw_index = []
    for p in sorted(EVID.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(EVID).as_posix()
        if (
            rel.startswith("extracted/")
            or rel in {
                "analyze_artifacts.py",
                "build_matrix.py",
                "raw-index.json",
                "files/build_matrix_run.txt",
                "files/validation.txt",
            }
        ):
            continue
        raw_index.append({
            "path": f"research/aes-ckrs-loop-rca-2026-12-24/lanes/ckrs-chain/evidence/{rel}",
            "bytes": p.stat().st_size,
            "sha256": sha_file(p),
        })

    matrix = {
        "schema_version": 1,
        "task_id": "T04",
        "lane": "ckrs-chain",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "research_claim": (
            "AES v1.0.0 宣稱內鏈 CKRS 為 0.7.0（tree 25df…）；本 matrix 核對這是否代表 "
            "CKRS 已獨立完成實質升級、提交、測試、發布與掛載，而非僅為 AES 主體或版本字串/WIP 對齊。"
        ),
        "claimed_version": "0.7.0",
        "claimed_tree_sha256": "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a",
        "claimed_manifest_sha256": "d9a9b9ace8bd2938b7a800a2fb4ada1e3f14417bb62d8cd778a89a3bd79cf06a",
        "claimed_by_locators": [
            "AES/core/profiles/aes-joint.json:11-16",
            "AES/core/profiles/aes-joint.json:213-217",
            "AES/core/AES.lock.json:69-88",
            "AES/README.md:9-11",
            "AES/src/aes/binding_v1.py:217-225",
            "AES/src/aes/cli.py:89-144",
        ],
        "repo": {
            "path": str(REPO),
            "branch": branch,
            "head_commit": head,
            "head_log": log_head,
            "heads_tags_at_head": [x for x in tags_at_head.splitlines() if x],
            "worktree_clean": not change_lines and not staged,
            "staged_clean": not staged,
            "status_porcelain_v2": status_lines,
            "modified_tracked": [
                "plugin-dist/ckrs/plugin.json",
                "plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py",
            ],
            "initial_snapshot_untracked": ["releases/ckrs-0.7.0-skills-plugin.zip"],
            "post_contamination_untracked": [
                "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
                "releases/ckrs-0.7.0-skills-plugin.zip",
            ],
            "commits_after_v0_6_0": {
                "count": len([x for x in after.splitlines() if x.strip()]),
                "commits": [x for x in after.splitlines() if x.strip()],
            },
            "tag_v0_7_0": {
                "exists": rc073 == 0 and bool(tag070),
                "stdout": tag070,
            },
            "remote_count": len(remotes_list),
            "remotes_sanitized": remotes_list,
            "remote_publication_readback": "NOT_AVAILABLE_LOCAL_REMOTE_COUNT_ZERO",
            "historical_head_baseline_sha256": {
                "v0.6.0_plugin_json": "690efbdc68d0843956a428adc2229af239dd1b11dd10b81d3a355efd1c35c50d",
                "working_0.7.0_plugin_json": s["dist_working_tree"]["manifest_sha256"],
            },
        },
        "version_identifying_diff": {
            "command_locator": "lanes/ckrs-chain/evidence/git/10_diff_stat.txt through 14_diff_all.txt",
            "stat": {
                "files_changed": 2,
                "insertions": 3,
                "deletions": 3,
            },
            "files": [
                {
                    "path": "plugin-dist/ckrs/plugin.json",
                    "line": 4,
                    "old": "\"version\": \"0.6.0\"",
                    "new": "\"version\": \"0.7.0\"",
                    "kind": "version_label_metadata",
                },
                {
                    "path": "plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py",
                    "lines": "220,222",
                    "old": "allowed versions (0.5.2, 0.6.0); error names 0.5.2/0.6.0",
                    "new": "allowed versions (0.5.2, 0.6.0, 0.7.0); error names 0.5.2/0.6.0/0.7.0",
                    "kind": "version_allowlist_gate_only",
                },
            ],
            "semantic_scope": (
                "除 plugin.json 版本字串與 aes-handoff 版本白名單/錯誤字串外，非測試檔案 byte-identical；"
                "未新增能力、命令、模組或 runtime 邏輯。"
            ),
            "all_non_test_changed_paths": c["git_tag_v0_6_0__vs__dist_working_tree"]["changed"],
            "contamination_note": (
                "This diff is from the tracked working-tree patch and pre-contamination 25df snapshot; "
                "post-snapshot untracked scripts/ckrs_runtime/knowledge_v1.py is a contamination event, "
                "not part of this version-identifying diff or product-claim evidence."
            ),
        },
        "artifacts": {
            "v0_6_0_git_tag_tree": {
                "tag_commit": "1323841667cacc78aa30caf397e5c3415c32b1af",
                "ckrs_tree_sha256": s["git_tag_v0_6_0"]["ckrs_tree_sha256"],
                "manifest_sha256": s["git_tag_v0_6_0"]["manifest_sha256"],
                "file_count": s["git_tag_v0_6_0"]["file_count"],
            },
            "v0_7_0_working_dist_pre_contamination_snapshot": {
                "snapshot_taken_utc": "2026-12-24T01:21:05Z",
                "version": s["dist_working_tree"]["plugin_version"],
                "ckrs_tree_sha256": s["dist_working_tree"]["ckrs_tree_sha256"],
                "manifest_sha256": s["dist_working_tree"]["manifest_sha256"],
                "runtime_init_version_line": s["dist_working_tree"]["runtime_init_version_line"],
                "file_count": s["dist_working_tree"]["file_count"],
                "equals_zip_snapshot": c["dist_working_tree__vs__zip_0_7_0_extracted"]["equal"],
                "equals_cache_snapshot": c["dist_working_tree__vs__cache_v100_0_7_0"]["equal"],
            },
            "post_contamination_current_dist": {
                "readback_snapshot_utc": "2026-12-24T01:29:42Z",
                "version": current_dist_version,
                "manifest_sha256": current_dist_manifest,
                "ckrs_tree_sha256": current_dist_tree,
                "file_count": current_dist_files,
                "matches_expected_tree_25df": current_dist_tree == expected_tree,
                "delta_vs_pre_contamination": "one untracked non-test file added: scripts/ckrs_runtime/knowledge_v1.py",
            },
            "v0_7_0_release_zip": {
                "path": "AES-CKRS/releases/ckrs-0.7.0-skills-plugin.zip",
                "sha256_snapshot": art["zip_metadata"]["zip_0_7_0"]["sha256"],
                "sha256_post_contamination": current_zip_sha,
                "unchanged_post_contamination": current_zip_sha == art["zip_metadata"]["zip_0_7_0"]["sha256"],
                "bytes": art["zip_metadata"]["zip_0_7_0"]["bytes"],
                "file_count": art["zip_metadata"]["zip_0_7_0"]["files"],
                "mtime_utc": art["zip_metadata"]["zip_0_7_0"]["mtime_utc"],
                "tracked": False,
                "extracted_ckrs_tree_sha256": s["zip_0_7_0_extracted"]["ckrs_tree_sha256"],
                "extracted_equals_dist_pre_contamination_snapshot": c["dist_working_tree__vs__zip_0_7_0_extracted"]["equal"],
                "contains_tests": True,
                "vs_v0_6_0_zip_added_paths": c["zip_0_6_0_extracted__vs__zip_0_7_0_extracted"]["only_right"],
                "vs_v0_6_0_zip_changed_paths": c["zip_0_6_0_extracted__vs__zip_0_7_0_extracted"]["changed"],
                "copies": art["zip_copies"],
            },
            "v0_6_0_release_zip": {
                "path": "AES-CKRS/releases/ckrs-0.6.0-skills-plugin.zip",
                "sha256": art["zip_metadata"]["zip_0_6_0"]["sha256"],
                "bytes": art["zip_metadata"]["zip_0_6_0"]["bytes"],
                "file_count": art["zip_metadata"]["zip_0_6_0"]["files"],
                "extracted_ckrs_tree_sha256": s["zip_0_6_0_extracted"]["ckrs_tree_sha256"],
                "excludes_tests": True,
            },
            "cache_new_0_7_0": {
                "path": str(Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100\ckrs\0.7.0")),
                "version": s["cache_v100_0_7_0"]["plugin_version"],
                "ckrs_tree_sha256": s["cache_v100_0_7_0"]["ckrs_tree_sha256"],
                "post_contamination_tree_sha256": current_cache_tree,
                "unchanged_post_contamination": current_cache_tree == s["cache_v100_0_7_0"]["ckrs_tree_sha256"],
                "manifest_sha256": s["cache_v100_0_7_0"]["manifest_sha256"],
                "runtime_init_version_line": s["cache_v100_0_7_0"]["runtime_init_version_line"],
                "bytes_equal_to_dist": c["dist_working_tree__vs__cache_v100_0_7_0"]["equal"],
                "bytes_equal_to_zip": c["zip_0_7_0_extracted__vs__cache_v100_0_7_0"]["equal"],
                "directory_created_utc": "2026-12-24T01:14:25.4491879Z",
                "source_mount_timestamp_evidence": "lanes/ckrs-chain/evidence/files/mount-timestamps.txt",
            },
            "cache_old_0_6_0": {
                "path": str(Path(r"C:\Users\user\.codex\plugins\cache\ckrs-local\ckrs\0.6.0")),
                "version": s["cache_ckrslocal_0_6_0"]["plugin_version"],
                "ckrs_tree_sha256": s["cache_ckrslocal_0_6_0"]["ckrs_tree_sha256"],
                "manifest_sha256": s["cache_ckrslocal_0_6_0"]["manifest_sha256"],
                "bytes_equal_to_v0_6_0_git": c["git_tag_v0_6_0__vs__cache_ckrslocal_0_6_0"]["equal"],
                "directory_created_utc": "2026-12-21T11:57:08.0450829Z",
            },
            "cli_semantic_comparison": {
                "source": "lanes/ckrs-chain/evidence/cli/normalized-diff.json",
                "capabilities_equal_except_version": True,
                "capability_count_old": 18,
                "capability_count_new": 18,
                "plugins_commands_equal_after_path_norm": True,
                "commands_old": 69,
                "commands_new": 69,
                "extensions_old": 9,
                "extensions_new": 9,
            },
        },
        "release_test_mount": {
            "independent_ckrs_release": {
                "verdict": "CONTRADICTED",
                "facts": [
                    "no v0.7.0 tag, no commit after v0.6.0, no tracked 0.7.0 release files",
                    "releases/ has no 0.7.0 package manifest/report/release notes/receipt/pytest/install probe/push readback",
                    "0.7.0 ZIP is untracked and was rebuilt in AES build_release_v1.py:113-124",
                    "AES GPT upgrade copy and SHA256SUMS carry same hash but are AES delivery evidence, not CKRS release evidence",
                ],
            },
            "ckrs_tests_on_0_7_0": {
                "verdict": "CONTRADICTED",
                "targeted_tests_run": 3,
                "failed": 3,
                "evidence": [
                    "lanes/ckrs-chain/evidence/tests/zip-070-c01-layout-tests.txt",
                    "lanes/ckrs-chain/evidence/tests/zip-070-stale-tests.txt",
                ],
                "facts": [
                    "extracted 0.7.0 ZIP test_c01 expects 0.6.0 at lines 34 and 120; both fail",
                    "extracted 0.7.0 ZIP handoff test returns ok/0.7.0 then fails old expectation at test_r2p8_strict_handoff.py:259",
                ],
            },
            "ckrs_owned_mount": {
                "verdict": "PARTIAL",
                "facts": [
                    "official cache aes-fullstack-v100/ckrs/0.7.0 exists and is byte-identical to dist/zip",
                    "old ckrs-local/ckrs/0.6.0 remains and is byte-identical to v0.6.0 git tree",
                    "new cache dir and local marketplace source were created 2026-12-24T01:14Z during T01, not from an upstream release",
                    "mounted version/tree alignment is real; an independent CKRS-owned release/mount provenance is absent",
                ],
            },
        },
        "aes_pin_alignment": {
            "profile_version_0_7_0": True,
            "profile_tree_25df": True,
            "pre_contamination_snapshot": {
                "dist_tree_25df": s["dist_working_tree"]["ckrs_tree_sha256"] == expected_tree,
                "zip_extracted_tree_25df": s["zip_0_7_0_extracted"]["ckrs_tree_sha256"] == expected_tree,
                "mounted_cache_tree_25df": s["cache_v100_0_7_0"]["ckrs_tree_sha256"] == expected_tree,
                "aes_doctor_dist_readback": "VERIFIED_READBACK (exit 0)",
                "aes_doctor_mounted_cache_readback": "VERIFIED_READBACK (exit 0)",
                "aes_binding_v1_live_binding": "PASS (ok=true, errors=[])",
                "alignment_verdict": "VERIFIED",
            },
            "post_contamination_current": {
                "current_dist_file_count": current_dist_files,
                "current_dist_tree_sha256": current_dist_tree,
                "current_dist_tree_25df": current_dist_tree == expected_tree,
                "zip_extracted_tree_25df": s["zip_0_7_0_extracted"]["ckrs_tree_sha256"] == expected_tree,
                "mounted_cache_tree_25df": current_cache_tree == expected_tree,
                "aes_doctor_dist_readback": "BINDING_MISMATCH (exit 1; observed 8f1a… vs expected 25df…)",
                "aes_doctor_mounted_cache_readback": "VERIFIED_READBACK (exit 0)",
                "aes_binding_v1_live_binding": "PASS (ok=true, errors=[]; did not catch current dist tree drift)",
                "alignment_verdict": "PARTIAL",
            },
            "zip_extracted_tree_25df": True,
            "mounted_cache_tree_25df": current_cache_tree == expected_tree,
            "aes_doctor_dist_readback": "VERIFIED_READBACK before contamination; BINDING_MISMATCH after contamination",
            "aes_doctor_mounted_cache_readback": "VERIFIED_READBACK (exit 0)",
            "aes_binding_v1_live_binding": "PASS before and after contamination (blind to tree drift)",
            "aes_doctor_default_repo_root_v1_live_bindings": "PASS",
            "aes_t01_baseline_doctor_runtime_root_v1_live_bindings": "NOT_IN_SPLIT_WORKSPACE (expected because --root was plugin-dist/aes/runtime)",
            "alignment_verdict": "PARTIAL (pre-contamination VERIFIED; post-contamination dist drift CONTRADICTED; ZIP/cache still 25df)",
            "provenance_verdict": "CONTRADICTED",
            "verification_gaps": {
                "aes_lock_issues": {
                    "release_tag_v0_7_0_exists": lock["checks"]["release_tag_v070_exists"],
                    "source_commit_equals_head": lock["checks"]["lock_source_commit_equals_head"],
                    "source_commit_equals_baseline_tag": lock["checks"]["lock_source_commit_equals_baseline_tag"],
                    "manifest_sha_matches_actual_0_7_0": lock["checks"]["lock_manifest_sha_matches_actual_070"],
                    "manifest_sha_is_v0_6_0": lock["checks"]["lock_manifest_sha_is_v060_manifest"],
                    "previous_main_equals_head_parent": lock["checks"]["lock_previous_main_equals_head_parent"],
                },
                "binding_v1_tree_check": (
                    "dist_tree_sha256=720c… is AES binding_v1.tree_digest (JSON list; includes tests); "
                    "ckrs_tree_digest=25df… is CKRS path-NUL-sha-newline (excludes tests/.pytest_cache). "
                    "verify_version_matrix does not compare dist_tree_sha256 to profile pin; in-memory zero/bogus "
                    "digest/source_version probes return no error."
                ),
                "binding_v1_source_version": "hard-coded '0.7.0' while actual scripts/ckrs_runtime/__init__.py says 0.6.0",
                "binding_v1_cache_dir": (
                    "hard-coded ~/.codex/plugins/cache/ckrs-local/ckrs/0.7.0 (nonexistent); actual new mount is "
                    "aes-fullstack-v100/ckrs/0.7.0, so binding matrix cache_version is empty and "
                    "cache_is_metadata_only=false"
                ),
                "tree_pin_registry": "25df… not in PIN_REGISTRY; tree-pin-verify passes only as caller_supplied_full_pin, registry_known=false",
                "version_self_report": (
                    "ckrs.py version reads plugin.json version and hashes current mutable tree at runtime; "
                    "release_class/foundation_level are code constants. Not a circular hash, but self-reported "
                    "from the same mutable workload; AES _check_live_ckrs trusts this readback (NOT_ATTESTATION)."
                ),
                "review_cache_metadata_claim": (
                    "AES/evidence/v1/review/review.json:117 says cache marked metadata-only; current matrix "
                    "shows cache_dir nonexistent, cache_version empty, cache_is_metadata_only=false."
                ),
            },
            "version_self_report": (
                "ckrs.py version reads plugin.json version and hashes current mutable tree at runtime; "
                "release_class/foundation_level are code constants. Not a circular hash, but self-reported "
                "from the same mutable workload; AES _check_live_ckrs trusts this readback (NOT_ATTESTATION)."
            ),
            "digest_explanation": {
                "aes_binding_dist_tree_sha256": "720c6736f30250cfd2b0584b3a3d0fe36da3c4f5e39a11696af50352240d51b7",
                "ckrs_cli_plugin_tree_sha256": "25df2984125a6f44b1acd0c569fd29b9d84ce276bb901ff2dc119f47c79e8a7a",
                "reason": (
                    "Different algorithms and inclusion rules over same bytes: AES tree_digest hashes canonical JSON "
                    "[{path,sha256}] sorted, excludes only .git/__pycache__ and .pyc/.pyo (includes tests); "
                    "CKRS _plugin_tree_sha256 hashes sorted 'path\\0file_sha256\\n', excludes tests, "
                    "__pycache__, .pytest_cache, .git. Matching the two values is not expected nor required."
                ),
            },
        },
        "contamination_event": {
            "status": "PROBE_CONTAMINATED_AFTER_2026-12-24T01:26:02Z",
            "observed_event_utc": "2026-12-24T01:26:02.3230359Z",
            "path": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py",
            "facts": {
                "absent_from_initial_git_status_and_T01_baseline": True,
                "absent_from_pre_contamination_artifact_snapshot": True,
                "present_in_post_contamination_status": suspect_meta["exists"],
                "bytes": suspect_meta["bytes"],
                "sha256": suspect_meta["sha256"],
                "current_dist_tree_changed_from_25df_to": current_dist_tree,
                "zip_and_cache_unchanged_at_25df": current_zip_sha == "0c52b3312022dfd8a12c04194352534a7bea8afb93710d1786439daa636b234c" and current_cache_tree == expected_tree,
            },
            "attribution": "UNVERIFIED: no recorded this-lane command targeted or wrote that path",
            "last_external_readonly_command_before_event_utc": "2026-12-24T01:25:03Z",
            "recorded_writes_to_that_path": [],
            "removal": "NOT_REMOVED: cannot verify it was this lane's accidental creation; no write outside lane attempted",
            "probe_handling": "Pre-contamination 25df evidence treated as snapshot only; post-contamination dist probe marked contaminated and excluded from pre-clean product-alignment claim; post snapshot raw preserved separately.",
            "raw_evidence": [
                "lanes/ckrs-chain/evidence/files/contamination-readback.txt",
                "lanes/ckrs-chain/evidence/aes-binding/07_post_contamination_doctor_dist.txt",
                "lanes/ckrs-chain/evidence/git/32_final_status.txt",
                "lanes/ckrs-chain/evidence/files/repo-hygiene.txt",
            ],
        },
        "verdicts": [
            {
                "claim": "污染前快照（2026-12-24T01:21Z）中，本地 dist、0.7.0 ZIP、新 mounted cache 均報 0.7.0 且 tree=25df…，bytes 對齊",
                "verdict": "VERIFIED",
                "scope": "pre-contamination snapshot only; see contamination_event",
            },
            {
                "claim": "污染後目前 dist 仍與 AES pin 25df… 對齊",
                "verdict": "CONTRADICTED",
                "scope": "post-01:26:02Z: dist 64 files tree 8f1a…, doctor BINDING_MISMATCH exit 1; ZIP/cache still 25df",
            },
            {
                "claim": "CKRS repo 已完成 0.7.0 commit/獨立版本化",
                "verdict": "CONTRADICTED",
                "scope": "HEAD/tag/status/log/refs",
            },
            {
                "claim": "0.7.0 是超越版本字串/相容白名單的實質功能升級",
                "verdict": "CONTRADICTED",
                "scope": "git diff vs v0.6.0; CLI capabilities/commands normalized comparison",
            },
            {
                "claim": "CKRS 0.7.0 已獨立 release 與通過對應測試",
                "verdict": "CONTRADICTED",
                "scope": "release artifacts/receipts; targeted extracted-ZIP tests",
            },
            {
                "claim": "CKRS 0.7.0 已由獨立 CKRS 流程掛載",
                "verdict": "PARTIAL",
                "scope": "cache exists + bytes match, but fullstack marketplace/cache created during T01; no independent CKRS release origin",
            },
            {
                "claim": "AES profile/doctor/binding_v1 的 PASS 足以證明 CKRS 發布血緣與實質升級",
                "verdict": "CONTRADICTED",
                "scope": "binding_v1 code/probes; self-reported CLI tree; lock fields and registry gaps",
            },
            {
                "claim": "AES profile 0.7.0/tree 25df 與污染前快照之 dist/ZIP/cache 對齊，且 ZIP/cache 迄今仍為 25df",
                "verdict": "VERIFIED",
                "scope": "pre-contamination profile/CLI/ZIP/cache; post-contamination ZIP/cache only (current dist excluded)",
            },
        ],
        "overall": {
            "verdict": "PARTIAL",
            "artifact_pre_contamination_alignment": "VERIFIED",
            "current_dist_alignment": "CONTRADICTED",
            "zip_and_cache_alignment_current": "VERIFIED",
            "substantive_independent_ckrs_upgrade": "CONTRADICTED",
            "rationale": (
                "污染前快照中，0.7.0 版本字串、tree 25df、ZIP 與掛載 cache bytes 確實一致；但其後研究期間出現未歸因的 "
                "knowledge_v1.py，使目前 dist 漂移到 8f1a…、AES doctor 對 dist 失敗，ZIP/cache 仍 25df。"
                "無論污染事件，0.7.0 仍不是來自已提交/已獨立發布的 CKRS：它是一個兩檔三行替換的未提交 WIP"
                "（版本字串＋handoff 版本白名單），由 AES release build 腳本直接重打包，且未更新測試、release receipt、tag。"
            ),
            "final_authority": "Main T06 alone performs cross-lane global verdict; this lane does not decide overall AES-CKRS loop RCA.",
        },
        "prior_candidate_claim_recheck": {
            "report": "research/aes-ckrs-microrefactor-2026-12-23/research-report.md",
            "report_locators": [
                "research/aes-ckrs-microrefactor-2026-12-23/research-report.md:18-19",
                "research/aes-ckrs-microrefactor-2026-12-23/research-report.md:93-95",
                "research/aes-ckrs-microrefactor-2026-12-23/research-report.md:144-145",
                "research/aes-ckrs-microrefactor-2026-12-23/research-report.md:163",
                "research/aes-ckrs-microrefactor-2026-12-23/research-report.md:170",
            ],
            "finding": (
                "該報告為 2026-12-23 早於本次修補的歷史快照：其原件 ckrs-version.json 與 "
                "aes-doctor-ckrs-0.7.0.json 顯示當時 mounted 0.7.0 為 tree 5419…、expected 0.6/tree 6ec…、"
                "doctor BINDING_MISMATCH、repo clean。現況已被 25df… 的 local marketplace/WIP patch 取代；"
                "舊報告『無來源 commit／同 tree 回歸／release receipt』的缺口仍存在，但不可把 5419… 當現值。"
            ),
        },
        "limitations": [
            "唯讀本地證據；claim ceiling TEST_ENV_ONLY；host_authenticity_verified=false。",
            "研究期間污染：01:26:02Z 出現之未追蹤 knowledge_v1.py 不在 T01/初始快照；25df 對齊僅代表污染前 snapshot，污染後 dist tree=8f1a…、doctor dist 失敗。無法驗證為本 lane 命令建立，故未移除該檔；後續 25df dist probe 不可當目前常態。",
            "AES-CKRS 無 remote configured，未做 GitHub 遠端/Release API 查詢；不能證明遠端是否存在其他 0.7.0 發布。",
            "未修改 repo、tag、ZIP、cache；未跑全量 pytest（長測試且會增加不必要風險），僅在 lane 內 extracted ZIP/layout 跑 3 個直接相關 node。",
            "mtime/creation time 僅作時序佐證，不單獨當因果證明；主要因果證據為 build_release_v1.py 原始碼、git diff/status/tag、AES.lock 欄位與測試實跑。",
            "未驗證產品意圖是否允許極小相容 patch；只能判定目前沒有獨立實質升級之可追溯證據，不能推論未來的 Owner 決策。",
        ],
        "locators": [
            {"path": "AES-CKRS/plugin-dist/ckrs/plugin.json", "lines": "4", "fact": "declares 0.7.0 in dirty worktree"},
            {"path": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py", "lines": "3", "fact": "__version__ remains 0.6.0"},
            {"path": "AES-CKRS/plugin-dist/ckrs/skills/research/references/handoff/ckrs_module.py", "lines": "220-223", "fact": "allowlist now accepts 0.7.0; tree hash computed immediately after"},
            {"path": "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py", "lines": "51-64,67-99", "fact": "CKRS tree hash/version output algorithm and constant release_class/foundation_level"},
            {"path": "AES-CKRS/plugin-dist/ckrs/skills/research/references/handoff/tree_pin.py", "lines": "30-112,187-240", "fact": "PIN_REGISTRY lacks 25df; registry_known=false for caller full pin"},
            {"path": "AES-CKRS/plugin-dist/ckrs/tests/test_c01.py", "lines": "34,120", "fact": "tests still assert 0.6.0"},
            {"path": "AES-CKRS/plugin-dist/ckrs/tests/test_r2p8_strict_handoff.py", "lines": "259", "fact": "handoff test still asserts 0.6.0"},
            {"path": "AES-CKRS/VERSION.json", "lines": "7,400-410", "fact": "tracked current release remains 0.6.0"},
            {"path": "AES-CKRS/AGENTS.md", "lines": "1,14", "fact": "repository guidance declares v0.6.0 primary"},
            {"path": "AES/core/profiles/aes-joint.json", "lines": "11-16,213-217", "fact": "AES expects CKRS 0.7.0/tree 25df"},
            {"path": "AES/core/AES.lock.json", "lines": "69-88", "fact": "mixed stale/new CKRS fields; v0.7.0 tag and manifest sha mismatch"},
            {"path": "AES/src/aes/binding_v1.py", "lines": "32-63,112-163,217-225,249-280", "fact": "two tree algorithms; generic tree reported not verified; hardcoded source_version/cache_dir"},
            {"path": "AES/src/aes/cli.py", "lines": "89-144,579-636", "fact": "doctor CLI readback verifies self-reported version/tree; v1 bindings require workspace sibling dirs"},
            {"path": "AES/src/aes/orchestration.py", "lines": "30,281-286,733-748", "fact": "profile/constant pin and handoff receipt tree checks"},
            {"path": "AES/src/aes/research_adapter.py", "lines": "19-21,38-70", "fact": "identity via CKRS version JSON; basis explicitly not attestation"},
            {"path": "AES/evidence/v1/process/scripts/build_release_v1.py", "lines": "113-124", "fact": "AES release script rebuilds CKRS 0.7 ZIP from live dist and copies to AES upgrade bundle"},
            {"path": "AES/README.md", "lines": "9-11", "fact": "claims local plugin-dist/archive/live tree alignment and GPT upgrade bundle"},
            {"path": "AES/evidence/v1/review/review.json", "lines": "114-123", "fact": "binding PASS review text includes cache metadata-only claim not reproduced"},
            {"path": "AES/evidence/v1/review/fsar-raw.md", "lines": "68-70", "fact": "release/GPT alignment and binding pass narrative"},
            {"path": "research/aes-ckrs-microrefactor-2026-12-23/research-report.md", "lines": "18-19,93-95,144-145,163,170", "fact": "prior snapshot: clean 0.6 repo, old mounted 5419 tree, HOLD/K01"},
            {"path": "research/aes-ckrs-loop-rca-2026-12-24/evidence/mount-and-baseline.json", "lines": "195,201,210,285,291", "fact": "T01 baseline records CKRS dist_tree_sha256 720c, cache_dir nonexistent, mounted 25df"},
        ],
        "raw_evidence": raw_index,
    }
    (LANE / "matrix.json").write_text(
        json.dumps(matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (EVID / "raw-index.json").write_text(
        json.dumps({"generated_at_utc": datetime.now(timezone.utc).isoformat(), "files": raw_index},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "matrix": str(LANE / "matrix.json"),
        "overall": matrix["overall"],
        "verdicts": matrix["verdicts"],
        "raw_evidence_count": len(raw_index),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
