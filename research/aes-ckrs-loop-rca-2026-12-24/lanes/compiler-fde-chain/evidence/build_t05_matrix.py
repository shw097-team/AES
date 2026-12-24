import json, hashlib
from pathlib import Path

LANE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-ckrs-loop-rca-2026-12-24\lanes\compiler-fde-chain")
EV = LANE / "evidence"
art = json.loads((EV/"plugin_artifacts.json").read_text(encoding="utf-8"))
line = json.loads((EV/"plugin-json-line-endings.json").read_text(encoding="utf-8"))
hashes = json.loads((EV/"git-head-vs-worktree-sha256.json").read_text(encoding="utf-8"))
bind = json.loads((EV/"aes-binding-v1-live-readback.json").read_text(encoding="utf-8"))
neg = json.loads((EV/"aes-binding-v1-negative-probe.json").read_text(encoding="utf-8"))

def file_list(d):
    return [{"path": k, "bytes": v["bytes"], "sha256": v["sha256"]} for k, v in sorted(d.items())]

def zip_list(v):
    return [{"member": k, "bytes": x["bytes"], "sha256": x["sha256"], "crc32": x["crc32"], "zip_datetime": x["zip_datetime"]} for k, x in sorted(v["zip"]["entries"].items())]

common_tests = {
    "targeted_local_pa_tests": {
        "command": "python -B -m pytest -o addopts= -q -p no:cacheprovider --basetemp <lane>/evidence/tmp/pytest-basetemp tests/test_plugins.py tests/test_plugin_reproducibility.py tests/test_sbb.py tests/test_rca.py tests/test_core.py::test_compile_creates_four_packs_and_valid_bundle",
        "cwd": "AES-PA-ASES",
        "env": "PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONPATH=AES-PA-ASES/src TEMP/TMP=<lane>/evidence/tmp",
        "exit": 1,
        "result": "1 failed, 42 passed in 1.14s",
        "failure": "tests/test_plugins.py::test_plugin_payload_is_lf_normalized rejects CRLF in pa-ases-blueprint-compiler.zip member pa-ases-blueprint-compiler/plugin.json",
        "applies_to_both_zips": True,
        "note": "Both current ZIPs embed CRLF plugin.json (22 CRLF pairs each); the test stops at the first failing archive (blueprint compiler). Existing SBB/RCA/compiler and builder reproducibility tests pass; this is not a 0.5.0/0.4.0 feature acceptance suite.",
        "raw": "evidence/pytest-targeted-compiler-fde-raw.txt",
    },
    "aes_v1_targeted_binding_compiler_fde_tests": {
        "command": "python -B -m pytest -o addopts= -q -p no:cacheprovider --basetemp <lane>/evidence/tmp/aes-pytest-basetemp v1/tests/test_req_107_positive.py v1/tests/test_req_107_negative.py v1/tests/test_req_112_positive.py v1/tests/test_req_112_negative.py v1/tests/test_req_118_positive.py v1/tests/test_req_118_negative.py",
        "cwd": "AES",
        "exit": 0,
        "result": "6 passed in 1.17s",
        "raw": "evidence/pytest-aes-binding-compiler-fde-targeted-raw.txt",
        "note": "These test AES-side binding_v1/compiler_v1/fde_v1 modules only; they do not validate an independent PA plugin source commit, release, or packaged runtime.",
    },
    "historical_committed_release_receipt": {
        "applies_to": "AES-PA-ASES HEAD cca5fbe (plugins 0.4.0/0.2.0), not to 0.5.0/0.4.0",
        "result": "750 passed, 1 skipped in 107.01s (0:01:47)",
        "files": ["delivery/RELEASE-2026-12-21-R2P8.md:6", "delivery/evidence/pytest-r2p8-0.4.0-0.2.0-2026-12-21.txt", "delivery/evidence/r2p8-remediation-receipt-2026-12-21.json:13-28"],
        "note": "Historical test raw is preserved and valid for old subject only; no fresh 0.5.0/0.4.0 full-suite raw or new commit exists.",
    },
}

def pkg(key, declared, old_ver, new_ver, status):
    a = art["plugins"][key]
    l = line[key]
    is_compiler = key == "compiler"
    v = {
        "plugin_id": a["name"],
        "declared_version": declared,
        "declared_sources": [
            ("AES/core/profiles/aes-joint.json:" + ("12" if is_compiler else "13")),
            ("AES/core/AES.lock.json:" + ("57" if is_compiler else "58")),
            "AES/AGENTS.md:13",
            "AES/gpt-upgrade-2026-12-23-v100/README.md:4-5",
            ("AES-PA-ASES/plugin-dist/" + a["name"] + "/plugin.json:4"),
            ("AES-PA-ASES/plugin-dist/" + a["name"] + ".zip member " + a["name"] + "/plugin.json:4"),
        ],
        "repo_head": {
            "repo": "C:/Projects/Agent_Workspace/AES_Workspace/AES-PA-ASES",
            "branch": "main",
            "head": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
            "tree": "d33b8ba5b28b947fdf6693e4c3676ef367776d10",
            "head_plugin_version": old_ver,
            "tags_at_head": ["pa-ases-blueprint-compiler-v0.4.0", "pa-ases-fde-stack-v0.2.0"],
            "head_zip_sha256": a["zip"]["head_zip"]["sha256"],
            "head_zip_bytes": a["zip"]["head_zip"]["bytes"],
            "remotes": [],
        },
        "commits_after_old_tags": {
            "count": 0,
            "basis": "HEAD and both old plugin tags resolve to cca5fbe; no ref commit newer than 2026-12-21T19:39:01+08:00; 107 unreachable commits are all <= 2026-12-12T15:37:31+08:00; no 0.5.0/0.4.0 plugin tags or commits exist.",
            "latest_ref_object_timestamp": "2026-12-21T19:39:09+08:00",
            "unreachable_commit_count": 107,
            "unreachable_max_commit_date": "2026-12-12T15:37:31+08:00",
            "grep_0.5.0_unrelated_old_hit": "aa78b6a802d652ac79f2cf55162a988ad42c02f5 (2026-12-09 product-era R25 commit, not plugin 0.5.0)",
            "raw": ["evidence/git-provenance-search.txt", "evidence/git-provenance-search-2.txt", "evidence/git-unreachable-commits-summary.txt"],
        },
        "working_diff_substance": {
            "uncommitted": True,
            "staged": False,
            "changed_files": [
                ("plugin-dist/" + a["name"] + ".zip"),
                ("plugin-dist/" + a["name"] + "/plugin.json"),
            ] + (["src/pa_ases/compiler.py"] if is_compiler else []),
            "plugin_json_semantic_change": "version " + old_ver + " -> " + declared + " only",
            "plugin_json_line_endings": {
                "dist_file": l["dist_file"],
                "zip_member": l["zip_member"],
                "new_cache_file": l["new_cache_file"],
                "old_cache_file": l["old_cache_file"],
                "dist_json_equals_new_cache_json": l["dist_json_equals_new_cache_json"],
            },
            "plugin_dist_head_vs_worktree": {
                "path": "plugin-dist/" + a["name"] + "/plugin.json",
                "head_sha256": hashes["plugin-dist/" + a["name"] + "/plugin.json"]["head_sha256"],
                "worktree_sha256": hashes["plugin-dist/" + a["name"] + "/plugin.json"]["worktree_sha256"],
                "same": hashes["plugin-dist/" + a["name"] + "/plugin.json"]["same"],
            },
        },
        "zip": {
            "path": "AES-PA-ASES/plugin-dist/" + a["name"] + ".zip",
            "bytes": a["zip"]["bytes"],
            "sha256": a["zip"]["sha256"],
            "member_count": a["zip"]["member_count"],
            "file_list": zip_list(a),
            "head_zip": {
                "sha256": a["zip"]["head_zip"]["sha256"],
                "bytes": a["zip"]["head_zip"]["bytes"],
                "member_count": a["zip"]["head_zip"]["member_count"],
            },
            "head_vs_worktree_payload_changed_members": [x["member"] for x in a["zip_old_vs_new_payload_diff"]],
            "worktree_zip_vs_plugin_dist_mismatch": [{"path": x["rel"], "zip_bytes": x["zip"]["bytes"], "zip_sha256": x["zip"]["sha256"], "dist_bytes": x["dist"]["bytes"], "dist_sha256": x["dist"]["sha256"]} for x in a["zip"]["vs_dist"] if not x["same_bytes"]],
            "all_non_plugin_json_members_match_dist": True,
            "zip_member_timestamp": a["zip"]["entries"][list(a["zip"]["entries"].keys())[0]]["zip_datetime"],
            "repo_builder": {
                "path": "AES-PA-ASES/scripts/build-plugins.py",
                "version_constant_compiler": "0.4.0",
                "version_constant_fde": "0.2.0",
                "fixed_zip_time": [1980, 1, 1, 0, 0, 0],
                "current_zip_built_by_this_builder": False,
                "current_zip_lf_normalized": False,
                "note": "Builder still declares old versions and fixed 1980 timestamps; rebuilding from HEAD would not produce the current 0.5.0/0.4.0 ZIP bytes, and current ZIPs contain CRLF plugin.json.",
            },
            "raw": "evidence/plugin_artifacts.json; evidence/plugin-artifact-analysis-stdout.txt; evidence/plugin-json-line-endings.json",
        },
        "tests": common_tests,
        "release": {
            "independent_release_receipt_for_declared_version": False,
            "release_commit_after_old_tag": False,
            "tag_for_declared_version": False,
            "existing_release_receipt": {
                "path": "AES-PA-ASES/delivery/RELEASE-2026-12-21-R2P8.md",
                "versions": "compiler 0.4.0 / FDE 0.2.0",
                "compiler_zip_sha256": "65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02",
                "fde_zip_sha256": "8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4",
                "applies_to": "HEAD cca5fbe old release only; not the current declared 0.5.0/0.4.0 worktree bytes",
            },
            "repo_docs_still_declare_old": ["AES-PA-ASES/AGENTS.md:36", "AES-PA-ASES/README.md:29-30", "AES-PA-ASES/QUALIFICATION-STATUS.md"],
            "aes_gpt_upgrade_copy": {
                "path": "AES/gpt-upgrade-2026-12-23-v100/" + (a["name"] + "-" + declared + ".zip"),
                "sha256_matches_worktree_zip": True,
                "sha256": a["zip"]["sha256"],
                "note": "AES-side build_release_v1.py copies PA worktree ZIP unchanged; this is AES packaging, not an independent PA release receipt/commit.",
            },
        },
        "mount": {
            "old_host_cache": {
                "dir": a["old_cache"]["dir"],
                "version": old_ver,
                "file_count": a["old_cache"]["file_count"],
                "tree_sha256": a["old_cache"]["tree_sha256"],
                "file_list": file_list(a["old_cache"]["files"]),
                "head_zip_plugin_json_member_equal": a["old_cache"]["files"]["plugin.json"]["sha256"] == a["zip"]["head_zip"]["entries"][a["name"] + "/plugin.json"]["sha256"],
                "skills_references_same_as_head": True,
                "has_src_scripts_tests_runtime": False,
            },
            "new_host_cache": {
                "dir": a["new_cache"]["dir"],
                "version": declared,
                "file_count": a["new_cache"]["file_count"],
                "tree_sha256": a["new_cache"]["tree_sha256"],
                "file_list": file_list(a["new_cache"]["files"]),
                "diff_vs_plugin_dist": a["new_cache_vs_dist_summary"]["different_paths"],
                "diff_vs_plugin_dist_detail": "only plugin.json bytes differ (dist LF vs cache CRLF; semantic JSON equal)",
                "diff_vs_old_cache": [x["path"] for x in a["new_vs_old_cache"] if not x["same"]],
                "diff_vs_old_cache_detail": "only plugin.json (version and LF->CRLF); all skills/references byte-identical",
                "equals_codex_local_plugins_fullstack_v100": all(x["same"] for x in a["new_clp"]["vs_new_cache"]),
                "codex_local_plugins_source": a["new_clp"]["dir"],
                "has_src_scripts_tests_runtime": False,
                "contains_pa_ases_python_files": False,
                "zip_plugin_json_member_equal": a["new_cache"]["files"]["plugin.json"]["sha256"] == a["zip"]["entries"][a["name"] + "/plugin.json"]["sha256"],
            },
            "binding_v1_hardcoded_cache": {
                "dir": bind["matrix"]["plugins"][a["name"]]["cache_dir"],
                "exists": False,
                "cache_version_readback": bind["matrix"]["plugins"][a["name"]]["cache_version"],
                "cache_tree_sha256": bind["matrix"]["plugins"][a["name"]]["cache_tree_sha256"],
            },
            "mount_kind": "METADATA_ONLY_CACHE_SKILLS_REFERENCES",
        },
        "runtime_path": {
            "selected_by_binding_v1": bind["matrix"]["plugins"][a["name"]]["runtime_source"],
            "selected_sha256": bind["matrix"]["plugins"][a["name"]]["runtime_source_sha256"],
            "source_package_version": "0.1.0",
            "core_version": "core/2026.12.07-r1",
            "cli_version_with_source_pythonpath": "pa-ases 0.1.0",
            "default_python_import": "FAIL: importlib.util.find_spec('pa_ases') is None; no pa-ases distribution metadata",
            "default_python_module_exit": 1,
            "python_module_with_source_pythonpath_exit": 0,
            "host_console_entrypoint_present": False,
            "plugin_package_contains_runtime": False,
            "audit_requires_manual_source_path": True,
            "note": "The mounted plugin contains only plugin.json, skills/, references/. The skill text invokes python -m pa_ases commands (and pa_ases.rca/pa_ases.sbb APIs), but default Python cannot import pa_ases; PYTHONPATH must be manually pointed at AES-PA-ASES/src (or an editable install must be made).",
            "raw": ["evidence/runtime-probe-raw.txt", "evidence/runtime-probe-from-repo-root-no-pythonpath.txt"],
        },
        "aes_pin": {
            "profile": {
                "path": "AES/core/profiles/aes-joint.json:" + ("12" if is_compiler else "13"),
                "binding": declared,
            },
            "lock": {
                "path": "AES/core/AES.lock.json:" + ("57-61" if is_compiler else "58-62"),
                "declared_plugin_version": declared,
                "plugin_zip_sha256": bind["matrix"]["plugins"][a["name"]]["archive_sha256"],
                "matches_worktree_zip": True,
                "matches_committed_head_zip": False,
                "lock_source_commit": "8a9493e3491a76996825a6f9940ac4b7a7eb4cb8",
                "lock_source_tree": "54b886d660e1b492dedab09e69aae42ee5c0755f",
                "actual_pa_head": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
                "actual_pa_head_tree": "d33b8ba5b28b947fdf6693e4c3676ef367776d10",
                "lock_source_commit_equals_actual_pa_head": False,
            },
            "binding_v1": {
                "path": "AES/src/aes/binding_v1.py:102-163,196-226,249-280",
                "live_readback": bind["receipt_plain"],
                "readback_with_release_zip": bind["receipt_require_release_zip"],
                "actual_dist_vs_archive_plugin_json_byte_mismatch_but_pass": True,
                "checks_observed": [
                    "reads dist plugin.json version",
                    "reads archive member plugin.json version",
                    "computes dist tree digest, archive SHA, runtime_source SHA",
                    "checks one hardcoded runtime source file exists under AES-PA-ASES/src/pa_ases",
                    "hardcodes created-by-me-remote cache path (currently absent)",
                ],
                "not_checked": [
                    "PA repo git commit/tag/tree provenance",
                    "independent release receipt/build or test evidence for 0.5.0/0.4.0",
                    "archive bytes vs dist tree bytes or lock plugin_zip_sha256",
                    "runtime source inside packaged plugin or host-importable runtime",
                    "source_version field equality (always hardcoded 0.1.0 and not compared)",
                    "cache_version when hardcoded cache directory does not exist",
                ],
                "in_memory_negative_probe": {
                    "changed_hashes_runtime_path_source_version_cache_version_errors": neg["mutated_errors"],
                    "version_label_mismatch_errors": neg["version_mismatch_errors"],
                    "raw": "evidence/aes-binding-v1-negative-probe.json",
                },
            },
            "aes_side_modules_not_plugin_source": [
                "AES/src/aes/compiler_v1.py (imports aes.control_ledger/oirp_v1 only; no pa_ases import)",
                "AES/src/aes/fde_v1.py (imports aes.control_ledger only; no pa_ases import)",
                "AES/src/aes/binding_v1.py",
            ],
        },
        "determination": status,
        "locators": [
            "AES-PA-ASES/plugin-dist/" + a["name"] + "/plugin.json:4",
            "AES-PA-ASES/src/pa_ases/compiler.py:118-123",
            "AES-PA-ASES/scripts/build-plugins.py:25-42",
            "AES-PA-ASES/delivery/RELEASE-2026-12-21-R2P8.md:3-6",
            "AES/core/profiles/aes-joint.json:11-14",
            "AES/core/AES.lock.json:50-65",
            "AES/src/aes/binding_v1.py:102-163,196-226,249-280",
            "AES/gpt-upgrade-2026-12-23-v100/SHA256SUMS.txt:3-4",
            "evidence/git-diff-full.patch",
            "evidence/plugin_artifacts.json",
            "evidence/pytest-targeted-compiler-fde-raw.txt",
        ],
    }
    return v

compiler_status = {
    "lane_determination": "NARROW_WIP_TEXT_PROJECTION__NOT_VERIFIED_AS_INDEPENDENT_0.5.0_UPGRADE",
    "independent_upgrade_verified": False,
    "substantive_delta_found": "LIMITED_AND_UNCOMMITTED",
    "version_relabel_only": False,
    "rationale": [
        "The only uncommitted code delta is +6 lines in src/pa_ases/compiler.py:118-123 that prefix-filter SBB_DECISION:* from sources.contracts and append name/rule text to PACK04; it is real behavior but narrow text projection.",
        "It adds no SBB decision schema/digest/consumer validation, no TRC linkage, no negative test, no commit/tag/release, and no change to 0.4.0/0.2.0 docs or builder script.",
        "Mounted 0.5.0 cache has 8 files and differs from old 0.4.0 cache only in plugin.json version/line-endings; all three skills and three references are byte-identical and there is no runtime.",
        "AES binding_v1 PASS is based on version labels plus a single repo source path; it does not verify an independent commit/release/runtime and even passes when plugin-dist and archive plugin.json bytes differ.",
    ],
    "not_claimed": [
        "Not claiming no prior substantive Compiler work: committed 0.4.0 release cca5fbe includes real OIRP/SBB/CEE/gate code and tests.",
        "Not making a Main-wide final verdict about AES v1.0.0; this is a local T05 readback and may miss unlisted external artifacts (PA repo has no remotes configured).",
    ],
}

fde_status = {
    "lane_determination": "VERSION_RELABEL_WIP_ONLY__NOT_VERIFIED_AS_INDEPENDENT_0.4.0_UPGRADE",
    "independent_upgrade_verified": False,
    "substantive_delta_found": False,
    "version_relabel_only": True,
    "rationale": [
        "Worktree diff for FDE is plugin.json version 0.2.0->0.4.0 plus plugin-dist ZIP repackaging only; no src/pa_ases, skill, reference, or test file changed relative to cca5fbe.",
        "Mounted 0.4.0 cache has 10 files and differs from old 0.2.0 cache only in plugin.json version/line-endings; all five skills and four references are byte-identical and there is no runtime.",
        "AES binding_v1 chooses src/pa_ases/deliver.py as runtime_source, but that file is unchanged and not shipped in the FDE plugin package; its existence cannot prove a 0.4.0 implementation.",
        "AES repo fde_v1.py adds an AES-side RCA/nine-gate helper, not an update to the FDE Stack plugin or its ZIP; no independent FDE 0.4.0 commit/tag/release exists.",
    ],
    "not_claimed": [
        "Not claiming FDE has no historical substantive runtime: committed 0.2.0 release cca5fbe includes RCA/SBB/gate/assure/deliver modules and tests.",
        "Not making a Main-wide final verdict about AES v1.0.0; this is a local T05 readback and may miss unlisted external artifacts.",
    ],
}

matrix = {
    "schema_version": 1,
    "kind": "T05_COMPILER_FDE_CHAIN_MATRIX",
    "task": "T05",
    "lane": "compiler-fde-chain",
    "research_date": "2026-12-24",
    "claim_ceiling": "TEST_ENV_ONLY; host_authenticity_verified=false; local workspace read-only readback",
    "scope": "AES-PA-ASES HEAD/worktree/plugin-dist/ZIP/tests/release/build script vs old host cache, new aes-fullstack-v100 cache, AES core binding/profile/lock, and historical candidate claims; no repo writes, no network/remote verification (PA repo has no remotes).",
    "baseline": {
        "workspace_root": "C:/Projects/Agent_Workspace/AES_Workspace",
        "aes_pa_ases": {
            "branch": "main",
            "head": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
            "tree": "d33b8ba5b28b947fdf6693e4c3676ef367776d10",
            "tags_at_head": ["pa-ases-blueprint-compiler-v0.4.0", "pa-ases-fde-stack-v0.2.0"],
            "staged_changes": [],
            "working_tree_changes": [
                "M plugin-dist/pa-ases-blueprint-compiler.zip",
                "M plugin-dist/pa-ases-blueprint-compiler/plugin.json",
                "M plugin-dist/pa-ases-fde-stack.zip",
                "M plugin-dist/pa-ases-fde-stack/plugin.json",
                "M src/pa_ases/compiler.py",
            ],
            "pyproject_version": "0.1.0",
            "package_dunder_version": "0.1.0",
            "core_version": "core/2026.12.07-r1",
            "remotes": [],
            "raw": ["evidence/git-status.txt", "evidence/git-head.txt", "evidence/git-diff-full.patch", "evidence/git-provenance-search-2.txt"],
        },
        "aes_v1": {
            "repo": "AES",
            "branch": "research/aes-v1.0.0-fullstack-2026-12-23",
            "head": "328e0e740a8ac20703828b97663ed23c6776b180",
            "tree": "5810d563f548fd02e2c089f499f4747a1d496886",
            "version": "1.0.0",
            "ambp_revision": "2026.12.23-r14",
            "clean_working_tree": True,
            "v1_0_0_tag_present_in_local_refs": False,
            "raw": "evidence/aes-repo-git-overview.txt",
        },
        "old_host_cache_root": "C:/Users/user/.codex/plugins/cache/pa-ases-aes-local",
        "new_host_cache_root": "C:/Users/user/.codex/plugins/cache/aes-fullstack-v100",
        "new_cache_contains_pa_ases_python": False,
        "new_cache_total_files": 228,
        "binding_v1_hardcoded_legacy_cache_root": "C:/Users/user/.codex/plugins/cache/created-by-me-remote",
        "created_by_me_remote_pa_ases_exists": False,
    },
    "historical_candidate_claims_crosscheck": [
        {
            "claim_source": "source/歷史原始意圖／原意／討論／方案／報告／藍圖/原意／討論／報告/PA-ASES Blueprint Compiler｜通用比較評測能力升級研究與工程鑑定報告.md:310-346,1204,1290-1298",
            "candidate_claim": "Recommended comparative-evaluation/CEE upgrade for Blueprint Compiler; explicitly marked new skill construction/testing NOT_RUN and new compiler benefit NOT_RUN.",
            "original_readback": "Worktree 0.5.0 has no new CEE skill/code beyond pre-existing comparative-evaluation skill; only +6-line SBB text projection. CEE exists in AES src/aes/cee.py and skill text references it, not a new independent 0.5.0 plugin implementation.",
            "status": "CANDIDATE_RESEARCH_NOT_IMPLEMENTED_AS_NEW_0.5.0_UPGRADE",
        },
        {
            "claim_source": "research/aes-paases-blueprint-compiler-microrefactor-2026-12-23/research-report.md:17-20,95-102,155-160,279",
            "candidate_claim": "At 2026-12-23 R0: PA repo HEAD cca5fbe/plugin-dist 0.4.0/0.2.0; only compiler.py dirty; AES labels 0.5.0/0.4.0; created-by-me-remote metadata-only; no 0.5.0/0.4.0 source/tests/ZIP.",
            "original_readback": "Confirms HEAD, labels, old committed ZIPs, and absence of independent commit/tag/release. Current state has evolved: plugin.json x2 + ZIP x2 are now also uncommitted (mtime 2026-12-23T15:29Z/2026-12-24T00:41Z), AES.lock now pins new WIP ZIP SHAs 44b57950/a51a2566, and created-by-me-remote pa-ases cache is absent; aes-fullstack-v100 0.5.0/0.4.0 is present and equals codex-local-plugins/fullstack-v100.",
            "status": "PARTIALLY_CONFIRMED_WITH_LATER_WIP_DRIFT",
        },
        {
            "claim_source": "research/aes-paases-fde-stack-microrefactor-2026-12-23/research-report.md:16-19,136-149,233,279,342",
            "candidate_claim": "At 2026-12-23 R0: FDE local 0.2.0, AES binding 0.4.0, mounted 0.4.0 metadata-only; exact FDE 0.4.0 source/tree/tests missing; dirty only compiler.py.",
            "original_readback": "FDE HEAD/tag remains 0.2.0 at cca5fbe; no FDE source/tree/tests for 0.4.0 found. Current worktree adds only plugin.json 0.2.0->0.4.0 and ZIP bytes; new cache 0.4.0 differs from old 0.2.0 only plugin.json/line-endings. AES binding now PASS but via unchanged deliver.py existence only.",
            "status": "CONFIRMED_AND_EXTENDED_WITH_CURRENT_WIP_RELABEL",
        },
        {
            "claim_source": "AES/evidence/v1/review/fsar-raw.md:70; AES/src/aes/binding_v1.py; AES/evidence/v1/delivery/install-probe.json",
            "candidate_claim": "Live binding PASS with require_release_zip=True; three plugin bindings consistent; install/LKG probe passes.",
            "original_readback": "Live readback indeed returns PASS with errors=[]; however binding checks only manifest/archive version fields + existence of one PA source file, not independent commit/release/runtime or archive-vs-dist bytes. AES install probe covers AES plugin only (1.0.0 vs 0.11.0), not Compiler/FDE packages.",
            "status": "CLAIM_CONFIRMED_AS_IMPLEMENTED_BUT_SCOPE_NARROWER_THAN_DOCSTRING",
        },
        {
            "claim_source": "source/AES v1.0.0 全棧全域面微重構升級/AES v1.0.0 全棧全域面微重構升級_討論.md:243-244,3197; .../AES-PA-ASES FDE Stack_微重構升級藍圖.md:86,648",
            "candidate_claim": "AES 0.11.0 baseline labels Compiler 0.5.0 / FDE 0.4.0, but full upstream source/tree/host E2E for those versions was explicitly not obtained/MISSING-PARTIAL.",
            "original_readback": "Workspace confirms the labels and confirms source/tree/host E2E absence; new AES v1.0.0 changes are mostly AES side plus uncommitted PA plugin relabel/small compiler projection.",
            "status": "HISTORICAL_UNCERTAINTY_PERSISTS",
        },
    ],
    "aes_binding_v1_cross_check": {
        "live_readback_plain_status": bind["receipt_plain"]["status"],
        "live_readback_plain_errors": bind["receipt_plain"]["errors"],
        "live_readback_require_release_zip_status": bind["receipt_require_release_zip"]["status"],
        "live_readback_require_release_zip_errors": bind["receipt_require_release_zip"]["errors"],
        "compiler_entry": bind["matrix"]["plugins"]["pa-ases-blueprint-compiler"],
        "fde_entry": bind["matrix"]["plugins"]["pa-ases-fde-stack"],
        "negative_probe": {
            "base_errors": neg["base_errors"],
            "mutated_errors": neg["mutated_errors"],
            "version_mismatch_errors": neg["version_mismatch_errors"],
            "interpretation": "verify_version_matrix only catches version-label/errors fields; changing stored tree/archive/runtime SHA, runtime path, source_version and cache_version in memory still returns PASS.",
        },
        "raw": ["evidence/aes-binding-v1-live-readback.json", "evidence/aes-binding-v1-live-readback-stdout.txt", "evidence/aes-binding-v1-negative-probe.json"],
    },
    "Compiler": pkg("compiler", "0.5.0", "0.4.0", "0.5.0", compiler_status),
    "FDE": pkg("fde", "0.4.0", "0.2.0", "0.4.0", fde_status),
}

# Package-specific extra fields
matrix["Compiler"]["working_diff_substance"].update({
    "code_files_changed": ["src/pa_ases/compiler.py"],
    "diff_stat": "plugin.json: version 0.4.0->0.5.0; src/pa_ases/compiler.py: +6 lines (0 deletions); ZIP binary changed; total 5 files across both plugins",
    "semantic_summary": "在 _pack04() 中從 sources['contracts'] 過濾 name 以 'SBB_DECISION:' 開頭的項目，若有則在 PACK04 追加「SBB decision consumption（PACK03→PACK04 投影）」小節並逐行輸出 `- name：rule`。PACK03 原本已列出所有 contracts；此次只增加 PACK04 的重複文字投影，不建立 decision_id/digest/state/consumer 契約，不驗證 SBB 已 qualify，也不寫入 FDE TRC 讀回。",
    "source_lines": "AES-PA-ASES/src/pa_ases/compiler.py:118-123",
    "head_compiler_sha256": hashes["src/pa_ases/compiler.py"]["head_sha256"],
    "worktree_compiler_sha256": hashes["src/pa_ases/compiler.py"]["worktree_sha256"],
    "tests_for_added_branch": {"matching_test_lines_in_tests_dir": 0, "pattern": "SBB_DECISION|_pack04|compile_bundle in tests: no SBB_DECISION test", "ad_hoc_probe": {"exit": 0, "finding": "PACK04 contains heading/name/rule for SBB_DECISION:tool-alpha, excludes non-prefixed OTHER_CONTRACT; PACK03 still lists both", "raw": "evidence/compiler-dirty-sbb-projection-probe.txt"}},
    "pre_existing_wip_since": "compiler.py mtime 2026-12-22T10:37:33Z (existing R0 reports already saw it); plugin manifest/ZIP WIP mtime 2026-12-23T15:29Z / 2026-12-24T00:41Z",
    "assessment": "REAL_BUT_NARROW_UNCOMMITTED_TEXT_PROJECTION; not a complete 0.5.0 independent upgrade",
})
matrix["FDE"]["working_diff_substance"].update({
    "code_files_changed": [],
    "diff_stat": "plugin.json: version 0.2.0->0.4.0; ZIP binary changed; no code/skill/reference/test diff",
    "semantic_summary": "無新增程式碼、無新增/修改 SKILL.md 或 references；只有 plugin.json 版本字串與重新封裝 ZIP。ZIP 內 plugin.json 為 CRLF，與 plugin-dist 目錄 LF bytes 不一致。",
    "tests_for_added_branch": {"matching_test_lines_in_tests_dir": 0, "finding": "no FDE 0.4.0 source change or dedicated test exists", "raw": "evidence/git-diff-name-status.txt"},
    "assessment": "VERSION_RELABEL_AND_REPACK_ONLY; no substantive 0.4.0 delta found",
})

(LANE/"matrix.json").write_text(json.dumps(matrix, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print("wrote", LANE/"matrix.json", "bytes", (LANE/"matrix.json").stat().st_size)
