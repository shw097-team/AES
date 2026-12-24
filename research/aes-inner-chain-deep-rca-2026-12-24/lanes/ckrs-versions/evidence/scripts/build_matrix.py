"""Build the curated T02 ckrs-versions matrix from read-only evidence output."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


LANE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-deep-rca-2026-12-24\lanes\ckrs-versions")
RAW = LANE / "evidence" / "raw"
COMPUTED = RAW / "versions_computed.json"
MATRIX = LANE / "matrix.json"


CLASSIFICATION = {
    "0.2.1": {
        "primary": "earlier_baseline",
        "labels": ["earlier_baseline"],
        "wired_to_actual_cli_or_capability": None,
        "reason": "Earlier formal tag retained as baseline; no conventional CKRS release ZIP/receipts under releases/ at this tag.",
    },
    "0.3.0": {
        "primary": "substantive_runtime_upgrade",
        "labels": ["substantive_runtime_upgrade", "earlier_baseline"],
        "wired_to_actual_cli_or_capability": None,
        "reason": "Earlier baseline diff adds r5_contracts.py and changes runtime/CLI/parser/evidence modules; not part of the current 0.5.0->0.7.0 claim chain.",
    },
    "0.5.0": {
        "primary": "substantive_runtime_upgrade",
        "labels": ["substantive_runtime_upgrade"],
        "wired_to_actual_cli_or_capability": True,
        "reason": "Adds artifacts/audit/jit modules and wires them through builtin.register; release carries 104 passed and exact ZIP/source tree identity, but its public-RFC pilot remains COST_FAIL.",
    },
    "0.5.1": {
        "primary": "narrow_compatibility_fix",
        "labels": ["narrow_compatibility_fix", "isolated_additive_guard"],
        "wired_to_actual_cli_or_capability": True,
        "reason": "Product runtime delta is five Python files (+320/-4), adding a read-only aes-handoff extension plus strict guard and AIKD reference pack. The raw tag diff is inflated by 837 carried history/research files; it is not a global runtime rewrite.",
    },
    "0.5.2": {
        "primary": "metadata_version_only",
        "labels": ["metadata_version_only", "version_gate_relabel"],
        "wired_to_actual_cli_or_capability": False,
        "reason": "Only two runtime Python files change: __version__ and the handoff version gate/allowlist; no new runtime logic or capability.",
    },
    "0.6.0": {
        "primary": "global_runtime_remediation",
        "labels": ["global_runtime_remediation", "substantive_runtime_upgrade"],
        "wired_to_actual_cli_or_capability": True,
        "reason": "R2-P8 remediation adds the 1,137-line AIKD runtime, registers it in builtin, hardens evidence axes, integrates strict_guard/tree_pin into handoff, and has 122 passed. This is a wired substantive runtime upgrade performed as cross-stack remediation.",
    },
    "0.6.1": {
        "primary": "deprecated_counterexample",
        "labels": ["deprecated_counterexample", "experimental_runtime_expansion"],
        "wired_to_actual_cli_or_capability": True,
        "reason": "Substantial experimental native-orchestration code exists, but release is retained only as DEPRECATED_COUNTEREXAMPLE after EVAL_INVALID_CEILING / 2-of-4 cells and cost gates failed.",
    },
    "0.6.2": {
        "primary": "deprecated_counterexample",
        "labels": ["deprecated_counterexample", "experimental_runtime_expansion"],
        "wired_to_actual_cli_or_capability": True,
        "reason": "Further orchestration micro-refactor exists, but held-out verdict was INVALID with calibration/schema/ceiling/analyzer failures; retained only as DEPRECATED_COUNTEREXAMPLE.",
    },
    "0.7.0": {
        "primary": "global_runtime_remediation",
        "labels": [
            "global_runtime_remediation",
            "substantive_runtime_library_addition_unwired",
            "version_gate_relabel",
        ],
        "wired_to_actual_cli_or_capability": False,
        "new_runtime_source_code_exists": True,
        "effective_cli_or_capability_upgrade": False,
        "reason": "Adds a real 1,284-line knowledge_v1 library plus two tests and an ownership-transfer release, and relabels the handoff gate to include 0.7.0. But the CKRS CLI/capability graph has zero runtime importers of knowledge_v1 (only its test imports it), no command/capability registration changes, and AES production src also has no importer. It is substantive code, not version-only or docs-only, but not an effective wired CLI/capability upgrade.",
    },
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tag_dates_from_raw() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in (RAW / "git_refs.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 5 and parts[0].startswith("refs/tags/v"):
            mapping[parts[0].split("/")[-1]] = parts[4]
    return mapping


def compact_artifact(a: dict[str, Any]) -> dict[str, Any]:
    if not a.get("artifact_tracked_at_tag"):
        return {
            "artifact_tracked_at_tag": False,
            "tracked_release_file_count": a.get("tracked_release_file_count", 0),
            "note": a.get("note"),
        }
    return {
        "artifact_tracked_at_tag": True,
        "zip": {
            "path": a["zip_path"],
            "bytes": a["zip_bytes"],
            "sha256": a["zip_sha256"],
            "files": a["zip_file_count"],
            "zip_member_tree_sha256": a["zip_tree_digest"],
            "matches_tag_raw_bytes": a["zip_matches_tag_raw_byte_identically"],
            "raw_difference_count": len(a["zip_vs_tag_raw_file_differences"]),
            "raw_differences": a["zip_vs_tag_raw_file_differences"],
        },
        "package_manifest": {
            "entries": a["package_manifest_entries"],
            "entries_all_match_zip": a["package_manifest_entries_all_match_zip"],
            "archive_sha256_matches_zip": a["package_manifest_archive_sha_matches_zip"],
            "archive_bytes_matches_zip": a["package_manifest_archive_bytes_matches_zip"],
            "file_count_matches_zip": a["package_manifest_file_count_matches_zip"],
            "has_tree_field": a["package_manifest_has_tree_field"],
            "declared_plugin_tree_sha256": a["package_manifest_declared_plugin_tree_sha256"],
            "declared_tree_matches_tag_raw": a["package_manifest_declared_tree_matches_tag_raw"],
            "declared_tree_matches_zip_members": a["package_manifest_declared_tree_matches_zip_members"],
        },
        "package_report": {
            "archive_sha256_matches_zip": a["package_report_archive_sha_matches_zip"],
            "archive_bytes_matches_zip": a["package_report_archive_bytes_matches_zip"],
            "file_count_matches_zip": a["package_report_file_count_matches_zip"],
            "crlf_in_zip_members": a["package_report_crlf_in_zip_members"],
        },
        "release_receipt": {
            "version": a["release_receipt_version"],
            "status": a["release_receipt_status"],
            "release_tag": a["release_receipt_tag"],
            "rollback_lkg": a["release_receipt_rollback_lkg"],
            "plugin_tree_sha256": a["release_receipt_plugin_tree_sha256"],
            "tree_matches_tag_raw": a["release_receipt_tree_matches_tag_raw"],
            "manifest_matches_tag_raw": a["release_receipt_manifest_matches_tag_raw"],
            "archive_sha256_matches_zip": a["release_receipt_archive_sha_matches_zip"],
            "archive_bytes_matches_zip": a["release_receipt_archive_bytes_matches_zip"],
            "archive_files_matches_zip": a["release_receipt_archive_files_matches_zip"],
            "install_tree_match_flag": a["release_receipt_install_tree_match_flag"],
            "extracted_zip_tree_match_flag": a["release_receipt_extracted_zip_tree_match_flag"],
        },
        "pytest_receipt": {
            "passed": a["pytest_receipt_passed"],
            "failed": a["pytest_receipt_failed"],
            "duration_seconds": a["pytest_receipt_duration_seconds"],
            "tree_matches_tag_raw": a["pytest_receipt_tree_matches_tag_raw"],
            "raw_sha_matches_log": a["pytest_receipt_raw_sha_matches_log"],
            "raw_bytes_matches_log": a["pytest_receipt_raw_bytes_matches_log"],
            "raw_log_sha256": a["pytest_raw_log_sha256"],
        },
        "install_probe": {
            "installed_version": a["install_probe_installed_version"],
            "installed_tree_sha256": a["install_probe_installed_tree_sha256"],
            "expected_tree_sha256": a["install_probe_expected_tree_sha256"],
            "tree_match_flag": a["install_probe_tree_match_flag"],
            "installed_matches_tag_raw": a["install_probe_installed_matches_tag_raw"],
            "expected_matches_tag_raw": a["install_probe_expected_matches_tag_raw"],
            "rollback_drill_ok": a["install_probe_rollback_drill_ok"],
            **({
                "raw_uses_repo_plugin_dist": a.get("install_probe_raw_uses_repo_plugin_dist"),
                "raw_mentions_zip": a.get("install_probe_raw_mentions_zip"),
                "raw_paths_are_research_probe_home": a.get("install_probe_raw_paths_are_research_probe_home"),
            } if "0.7.0" == "0.7.0" and "install_probe_raw_uses_repo_plugin_dist" in a else {}),
        },
        "all_receipts_tracked_at_tag": a["all_release_receipts_are_tracked_at_tag"],
    }


def compact_diff(d: dict[str, Any] | None) -> dict[str, Any] | None:
    if d is None:
        return None
    return {
        "from_tag": d["from_tag"],
        "to_tag": d["to_tag"],
        "total": d["total"],
        "categories": {
            k: {kk: vv for kk, vv in v.items() if kk != "paths"}
            for k, v in d["categories"].items()
        },
        "runtime_python": {
            "files": d["runtime_python"]["files"],
            "added": d["runtime_python"]["added"],
            "deleted": d["runtime_python"]["deleted"],
            "scripts_modules_added": d["runtime_python"]["scripts_modules_added"],
            "scripts_modules_deleted": d["runtime_python"]["scripts_modules_deleted"],
            "scripts_modules_modified": d["runtime_python"]["scripts_modules_modified"],
            "changed": [
                {
                    "path": x["path"],
                    "status": x["status"],
                    "added": x["added"],
                    "deleted": x["deleted"],
                }
                for x in d["runtime_python"]["changed"]
            ],
        },
        "tests_changed": [
            {
                "path": x["path"],
                "status": x["status"],
                "added": x["added"],
                "deleted": x["deleted"],
            }
            for x in d["tests_changed"]
        ],
        "release_changed_count": len(d["release_changed"]),
        "release_changed_paths": [x["path"] for x in d["release_changed"]],
        "non_test_non_release_product_paths": d["non_test_non_release_product_paths"],
    }


def main() -> int:
    computed = json.loads(COMPUTED.read_text(encoding="utf-8"))
    aes_consumption = json.loads((RAW / "aes_consumption_scan.json").read_text(encoding="utf-8"))
    dates = tag_dates_from_raw()
    versions = []
    for v in computed["versions"]:
        ver = v["version"]
        p = v["plugin"]
        c = v["commit"]
        classification = CLASSIFICATION[ver]
        versions.append({
            "version": ver,
            "tag_ref": v["tag"]["ref"],
            "role": v["role"],
            "tag": {
                "object_type": v["tag"]["object_type"],
                "object_id": v["tag"]["object_id"],
                "peeled_commit_id": v["tag"].get("peeled_object_id", c["id"]),
                "tagger_date": dates.get(f"v{ver}"),
                "message_subject": v["tag"].get("message_subject"),
                "message_sha256": v["tag"].get("message_sha256"),
            },
            "commit": {
                "id": c["id"],
                "tree_object_id": c["tree_object_id"],
                "parents": c["parents"],
                "parent_count": c["parent_count"],
                "is_merge_commit": c["is_merge_commit"],
                "author_date": c["author_date"],
                "committer_date": c["committer_date"],
                "subject": c["subject"],
            },
            "plugin_identity": {
                "subtree_object_id": p["subtree_object_id"],
                "plugin_tree_sha256": p["plugin_tree_sha256"],
                "plugin_manifest_sha256": p["plugin_manifest_sha256"],
                "plugin_json_name": p["plugin_json_name"],
                "plugin_json_version": p["plugin_json_version"],
                "runtime_init_version": p["runtime_init_version"],
                "runtime_init_version_matches_plugin_json": p["runtime_init_version_matches_manifest"],
                "file_count_total": p["file_count_total"],
                "runtime_file_count": p["runtime_file_count"],
                "test_file_count": p["test_file_count"],
                "scripts_python_files": p["scripts_python_metrics"]["python_files"],
                "scripts_python_physical_lines": p["scripts_python_metrics"]["physical_lines"],
                "scripts_python_nonblank_lines": p["scripts_python_metrics"]["nonblank_lines"],
                "static_test_function_count_plugin_tests": p["static_test_function_count_plugin_tests"],
                "runtime_modules_under_ckrs_runtime": p["runtime_modules_under_ckrs_runtime"],
            },
            "release_artifact_and_receipts": compact_artifact(v["artifact_and_receipts"]),
            "diff_from_basis": compact_diff(v["diff_from_basis"]),
            "classification": classification,
            "evidence_locators": [
                "evidence/raw/versions_computed.json",
                "evidence/raw/tag_lineage.json",
                "evidence/raw/git_refs.txt",
                "evidence/raw/git_history.txt",
                "evidence/raw/adjacent_diff_numstat.txt",
                f"evidence/raw/versions_computed.json#versions[version={ver}]",
            ],
        })

    f = computed["feature_knowledge_v1"]
    inv = f["module_inventory"]
    test_inv = f["test_inventory"]
    aes = f["aes_pre_fix_comparison"]
    imp = f["import_graph"]
    drift = computed["mount_drift"]
    cli = computed["cli_probes"]

    feature = {
        "claim_under_test": "v0.7.0 adds a real CKRS-owned canonical knowledge_v1 capability consumed by an actual CLI/capability, not a copy-only or unwired module.",
        "source_identity": {
            "path": inv["path"],
            "commit": inv["commit"],
            "sha256": inv["sha256"],
            "bytes": inv["bytes"],
            "new_in_v070": inv["new_in_v070"],
            "present_in_v060": inv["present_in_v060"],
        },
        "code_metrics": {
            "total_lines": inv["total_lines"],
            "nonblank_lines": inv["nonblank_lines"],
            "comment_only_lines": inv["comment_only_lines"],
            "code_like_lines_excluding_blank_and_comment": inv["code_like_lines_excluding_blank_and_comment"],
            "class_count": inv["class_count"],
            "classes": [
                {"name": c["name"], "lineno": c["lineno"], "end_lineno": c["end_lineno"], "methods": c["methods"]}
                for c in inv["classes"]
            ],
            "function_and_method_count": inv["function_and_method_count"],
            "function_and_method_names": [x["name"] for x in inv["functions_and_methods"]],
            "top_level_imports": inv["top_level_imports"],
            "stdlib_only": True,
            "runtime_dependency_on_pa_ases": False,
        },
        "schema_strings_retained_from_aes": {
            "SCHEMA": "aes.knowledge.v1",
            "RECEIPT_SCHEMA": "aes.knowledge.receipt.v1",
            "locator": "plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:30-31",
        },
        "test": {
            "path": test_inv["path"],
            "sha256": test_inv["sha256"],
            "bytes": test_inv["bytes"],
            "lines": test_inv["total_lines"],
            "test_functions": [x["name"] for x in test_inv["functions_and_methods"]],
            "rerun": computed["pytest_rerun"],
        },
        "wiring_and_consumption": {
            "runtime_importers": imp["knowledge_v1_runtime_importers"],
            "test_importers": imp["knowledge_v1_test_importers"],
            "runtime_importer_count": len(imp["knowledge_v1_runtime_importers"]),
            "test_importer_count": len(imp["knowledge_v1_test_importers"]),
            "ckrs_cli_capability_wired": False,
            "ckrs_cli_capabilities_count": 18,
            "ckrs_cli_commands_count": 69,
            "ckrs_cli_extensions_count": 9,
            "ckrs_cli_load_errors_count": 0,
            "no_new_command_registration_in_diff": True,
            "aes_production_src_importers": aes_consumption["production_src_scan"]["importers"],
            "aes_production_src_python_files_scanned": aes_consumption["production_src_scan"]["python_files_scanned"],
            "aes_packaged_runtime_importers": aes_consumption["production_packaged_runtime_scan"]["importers"],
            "aes_shim": (
                "AES/src/aes/knowledge_v1.py delegates via "
                "child_runtime.load_ckrs_module('knowledge_v1'), but AST scan of "
                f"{aes_consumption['production_src_scan']['python_files_scanned']} "
                "AES src/aes Python files and packaged runtime found zero importers; "
                "only tests import aes.knowledge_v1."
            ),
            "verdict": "UNWIRED_LIBRARY_IN_CKRS_AND_NO_AES_PRODUCTION_IMPORTER; test-only consumption detected",
        },
        "aes_pre_fix_comparison": {
            **aes,
            "relation": "near_verbatim_transfer_not_independent_rewrite",
            "causal_direction": {
                "commit_evidence": "AES pre-fix commit c7fdb159 is dated 2026-12-24T00:22:22+08:00; CKRS v0.7.0 commit 7104d26 is dated 2026-12-24T09:50:47+08:00, and its message says 'Move canonical knowledge_v1 ... into CKRS plugin runtime'. Body equality after line 1 confirms same implementation.",
                "session_requirement": "Explicit copy intent, original author action, and exact human/agent causal sequence require session evidence; deferred to T05 (sessions-intent). Commit timestamps alone prove chronology, not intent.",
            },
        },
        "candidate_verdict": "PARTIAL: real standalone source/test library exists; effective CLI/capability consumption contradicted; ownership transfer/body provenance is near-verbatim from AES pre-fix.",
    }

    release = {
        "tag_v0_7_0": versions[-1]["tag"],
        "commit": versions[-1]["commit"],
        "same_commit_and_tag_for_all_artifacts": True,
        "receipts_tracked_at_tag": True,
        "source_tag_raw_tree_digest": versions[-1]["plugin_identity"]["plugin_tree_sha256"],
        "tracked_zip_member_tree_digest": versions[-1]["release_artifact_and_receipts"]["zip"]["zip_member_tree_sha256"],
        "receipts_and_probe_declared_tree_digest": versions[-1]["plugin_identity"]["plugin_tree_sha256"],
        "receipts_and_probe_declared_tree_matches_source_raw": True,
        "tracked_zip_member_tree_matches_source_raw": False,
        "tracked_zip_lf_normalized_difference": {
            "changed_paths": [x["path"] for x in versions[-1]["release_artifact_and_receipts"]["zip"]["raw_differences"]],
            "count": versions[-1]["release_artifact_and_receipts"]["zip"]["raw_difference_count"],
            "cause": "scripts/build_release.py normalizes text members to LF before ZIP writing, while CKRS tree identity hashes raw source bytes (five CRLF files in the tag).",
        },
        "install_probe_source_boundary": {
            "probe_raw_uses_repo_plugin_dist": versions[-1]["release_artifact_and_receipts"]["install_probe"].get("raw_uses_repo_plugin_dist"),
            "probe_raw_mentions_zip": versions[-1]["release_artifact_and_receipts"]["install_probe"].get("raw_mentions_zip"),
            "probe_install_path_is_research_probe_home": versions[-1]["release_artifact_and_receipts"]["install_probe"].get("raw_paths_are_research_probe_home"),
            "conclusion": "The official isolated install probe installs from the live repo plugin-dist directory, not from releases/ckrs-0.7.0-skills-plugin.zip. It validates the 0b37 raw source tree, not ZIP extraction identity.",
        },
        "pytest_receipt_raw_hash_check": {
            "receipt_sha256": computed["versions"][-1]["artifact_and_receipts"]["pytest_receipt_raw_sha256"],
            "actual_log_sha256": computed["versions"][-1]["artifact_and_receipts"]["pytest_actual_raw_sha256"],
            "match": computed["versions"][-1]["artifact_and_receipts"]["pytest_receipt_raw_sha_matches_log"],
            "claim_ceiling": "TEST_ENV_ONLY",
        },
        "verdict": "SAME_COMMIT_TAG_FOR_RECEIPTS; SOURCE_TREE_IDENTITY_INTERNAL; ZIP_MEMBER_IDENTITY_DIFFERENT (da49... vs 0b37...).",
    }

    matrix = {
        "schema_version": 1,
        "task_id": "T02",
        "lane": "ckrs-versions",
        "generated_at_utc": computed["generated_at_utc"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "scope": {
            "repo": "C:\\Projects\\Agent_Workspace\\AES_Workspace\\AES-CKRS",
            "snapshot_head_commit": computed["current_repo"]["head"]["id"],
            "snapshot_branch": "main",
            "snapshot_worktree_clean_at_start": computed["current_repo"]["worktree_clean"],
            "snapshot_tag_v0_7_0_peels_to_head": computed["current_repo"]["tag_v070_peels_to_head"],
            "remote_count": len(computed["current_repo"]["remote_names"]),
            "remote_publication_readback": "NOT_AVAILABLE_LOCAL_REMOTE_COUNT_ZERO",
            "repos_mutated": False,
            "cutoff_note": "Current S1 snapshot includes v0.7.0 commit 7104d26/tag cc453... created 2026-12-24T09:50:47+08:00; earlier first-round matrix remains historical S0 candidate only.",
        },
        "classification_definitions": {
            "substantive_runtime_upgrade": "Actual runtime/CLI/library source logic added or changed beyond labels/docs and wired (or explicitly qualifed as unwired when stated).",
            "narrow_compatibility_fix": "Small isolated additive guard/protocol extension, not a global rewrite.",
            "metadata_version_only": "Only version strings, gate allowlists, release metadata/artifacts and docs/tests change.",
            "test/docs_only": "No runtime source behavior change.",
            "global_runtime_remediation": "Cross-stack remediation/ownership-migration release; substantive effect depends on actual wiring evidence, recorded separately.",
            "deprecated_counterexample": "Tag/artifact preserved only as negative evidence after eval/held-out failure; not a recommended basis for upgrade.",
        },
        "versions": versions,
        "feature_0_7_0_knowledge_v1": feature,
        "release_consistency_0_7_0": release,
        "mount_and_cache_drift": {
            "cache": drift["cache_0_7_0"],
            "lkg_cache": drift["cache_lkg_0_6_0"],
            "three_distinct_0_7_0_trees": drift["three_distinct_0_7_0_trees"],
            "cache_vs_zip_modified_paths": drift["cache_vs_zip_modified_paths"],
            "boundary": "Host cache was not modified. Existing aes-fullstack-v100 cache is old 25df (missing knowledge_v1 and stale README/plugin.json), while current tag/probe is 0b37 and LF-normalized ZIP extraction is da49. A same-version 0.7.0 cache cannot be distinguished from the new tag by version string alone; mount/pin comparison or official reinstall/versioned replacement is required.",
        },
        "cli_probes": {
            "worktree_version_exit": cli["worktree_version"]["exit_code"],
            "worktree_version_json": cli["worktree_version"]["stdout"],
            "worktree_capabilities_exit": cli["worktree_capabilities"]["exit_code"],
            "worktree_plugins_exit": cli["worktree_plugins"]["exit_code"],
            "zip070_extracted_version": cli["zip070_extracted_version"],
        },
        "tests_rerun": computed["pytest_rerun"],
        "quantitative_summary": {
            "required_primary_history_versions": ["0.5.0", "0.5.1", "0.5.2", "0.6.0", "0.7.0"],
            "required_counts": {
                "total": 5,
                "substantive_wired_runtime_upgrade_or_remediation": 2,
                "narrow_compatibility_fix": 1,
                "metadata_version_only": 1,
                "unwired_runtime_library_addition": 1,
                "test_docs_only": 0,
            },
            "version_delta_highlights": [
                {"version": "0.5.0", "runtime_python_diff": "+2229/-109 across 9 files", "new_modules": ["artifacts.py", "audit.py", "jit.py"]},
                {"version": "0.5.1", "runtime_python_diff": "+320/-4 across 5 files", "new_extension": "read-only aes-handoff + strict_guard", "tag_diff_note": "837 of 883 tag-diff files are carried history/research, not product runtime"},
                {"version": "0.5.2", "runtime_python_diff": "+4/-4 across 2 files", "semantic_runtime_change": False},
                {"version": "0.6.0", "runtime_python_diff": "+2692/-309 across 8 files", "new_modules": ["aikd.py", "tree_pin.py"]},
                {"version": "0.7.0", "runtime_python_diff": "+1286/-2 across 2 files", "new_modules": ["knowledge_v1.py"], "effective_cli_capability_change": False},
            ],
        },
        "verdicts": [
            {
                "claim": "AES-CKRS history contains multiple real runtime versions, not only version labels.",
                "verdict": "VERIFIED",
                "scope": "v0.5.0 and v0.6.0 add wired runtime modules/commands; v0.3.0 baseline also changes runtime.",
            },
            {
                "claim": "v0.5.2 is a substantive upgrade over v0.5.1.",
                "verdict": "CONTRADICTED",
                "scope": "Only 4 Python lines across 2 runtime files are version/allowlist relabels; no runtime semantics change.",
            },
            {
                "claim": "v0.6.1 and v0.6.2 are valid upgrade baselines.",
                "verdict": "CONTRADICTED_BY_RELEASE_RECORD",
                "scope": "Both are DEPRECATED_COUNTEREXAMPLE; preserved tags/artifacts only as negative evidence.",
            },
            {
                "claim": "v0.7.0 adds a real CKRS knowledge_v1 source library and tests.",
                "verdict": "VERIFIED",
                "scope": "1,284 lines, 2 classes, 28 functions/methods, 59-line test; 2 targeted tests pass.",
            },
            {
                "claim": "v0.7.0 knowledge_v1 is consumed by an actual CKRS CLI/capability.",
                "verdict": "CONTRADICTED",
                "scope": "Zero runtime importers; only test imports it; builtin/cli unchanged; 69 commands and 18 capabilities unchanged; AES production src also has zero importers.",
            },
            {
                "claim": "v0.7.0 knowledge_v1 is an independent implementation of the AES pre-fix layer.",
                "verdict": "CONTRADICTED",
                "scope": "After the first docstring line, AES pre-fix and CKRS v0.7.0 bytes agree exactly (diff is one replacement line); schema strings remain aes.knowledge.v1.",
            },
            {
                "claim": "v0.7.0 release receipts, pytest receipt, install probe, tag point to one commit/tag and the 0b37 source tree.",
                "verdict": "VERIFIED_WITH_ZIP_BOUNDARY",
                "scope": "All artifacts tracked at 7104d26/tag cc453..., source tree digest 0b37; tracked ZIP member tree is da49 due LF normalization, and install probe installs source repo dir, not ZIP.",
            },
            {
                "claim": "Current host cache matches current v0.7.0 tag.",
                "verdict": "CONTRADICTED",
                "scope": "cache tree 25df is missing knowledge_v1 and has old README/plugin.json; AES profile pins 0b37.",
            },
            {
                "claim": "A new v0.7.0 cache/mount is unambiguous after S1 release.",
                "verdict": "CONTRADICTED",
                "scope": "Same version label 0.7.0 has three trees: raw tag/probe 0b37, ZIP extract da49, existing host cache 25df; cache not modified by this lane.",
            },
        ],
        "causal_boundaries": [
            "Commit graph and byte hashes establish chronological and code-lineage facts for AES pre-fix -> CKRS v0.7.0; explicit intent/action direction requires session evidence (T05).",
            "Version numbers, tag names, and release claims are not treated as proof of effective runtime capability.",
            "Install probe proves an isolated official CLI install of the source plugin-dist directory; it does not prove the LF-normalized ZIP extracts to the same digest.",
            "Cache mtimes/creation times are corroborating boundary facts only, not causal proof; no cache/repo writes were made.",
        ],
        "limitations": [
            "Read-only local evidence only; TEST_ENV_ONLY; host_authenticity_verified=false.",
            "Remote count is zero in AES-CKRS; no remote/GitHub readback was performed for this lane.",
            "Targeted test_knowledge_v1.py rerun (2 passed) was executed; full 124-test suite was not rerun because receipt log hashes and artifact hashes were directly checked and full rerun risked long writes/time.",
            "Static AST/grep import analysis covers CKRS scripts/skills/tests and AES src/aes; no dynamic runtime instrumentation was performed.",
            "No product repo, tag, release ZIP, cache, or bytecode was modified; only this lane directory was written.",
        ],
        "evidence_locators": [
            {"path": "matrix.json", "role": "curated T02 matrix"},
            {"path": "report.md", "role": "traditional Chinese RCA report"},
            {"path": "evidence/scripts/collect_ckrs_versions.py", "role": "read-only collector"},
            {"path": "evidence/raw/versions_computed.json", "role": "full computed raw data incl. all changed files"},
            {"path": "evidence/raw/tag_lineage.json", "role": "tag/commit/tree/ancestor lineage"},
            {"path": "evidence/raw/adjacent_diff_numstat.txt", "role": "raw numstat/name-status diffs"},
            {"path": "evidence/raw/v070_import_graph.txt", "role": "knowledge_v1 import graph and grep"},
            {"path": "evidence/raw/aes_consumption_scan.json", "role": "AES production importer scan and CKRS pin readback"},
            {"path": "evidence/raw/v070_knowledge_v1_vs_aes_pre_diff.txt", "role": "AES pre-fix byte/line comparison"},
            {"path": "evidence/raw/v070_release_evidence.json", "role": "0.7.0 receipt/package/probe/pytest raw content"},
            {"path": "evidence/raw/cache_drift.json", "role": "cache vs tag vs ZIP drift"},
            {"path": "evidence/raw/pytest_knowledge_v1_rerun.txt", "role": "targeted test rerun raw log"},
            {"path": "evidence/raw/cli_worktree_version.txt", "role": "current CLI version readback"},
            {"path": "evidence/raw/cli_worktree_capabilities.txt", "role": "current capabilities readback (18)"},
            {"path": "evidence/raw/cli_worktree_plugins.txt", "role": "current command/extension registry readback (69/9)"},
            {"path": "evidence/raw/cli_zip070_extracted_version.txt", "role": "ZIP extracted CLI tree readback (da49)"},
        ],
    }
    MATRIX.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "ok": True,
        "matrix": str(MATRIX),
        "bytes": MATRIX.stat().st_size,
        "sha256": sha256_file(MATRIX),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
