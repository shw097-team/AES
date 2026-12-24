import json
from pathlib import Path
LANE = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\research\aes-inner-chain-deep-rca-2026-12-24\lanes\compiler-fde-versions")
EV = LANE / "evidence"
gv = json.loads((EV/"git_versions.json").read_text(encoding="utf-8"))
av = json.loads((EV/"artifact_verification.json").read_text(encoding="utf-8"))

def ms(name):
    m = gv["milestones"][name]
    return {"commit": m["commit"], "tree": m["tree"], "date": m["date"], "parents": m["parents"], "subject": m["subject"]}

matrix = {
 "schema_version": 1,
 "kind": "T03_COMPILER_FDE_VERSIONS_MATRIX",
 "task": "T03",
 "lane": "compiler-fde-versions",
 "research_date": "2026-12-24",
 "claim_ceiling": "TEST_ENV_ONLY; host_authenticity_verified=false; local workspace/filesystem readback only; no repo writes",
 "snapshot": {
   "aes_pa_ases_repo": "C:/Projects/Agent_Workspace/AES_Workspace/AES-PA-ASES",
   "head_commit": "633358414f4d98318646799dda250a323e9d4008",
   "head_tree": "625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62",
   "branch": "main",
   "worktree_clean": True,
   "tags_at_head": ["pa-ases-blueprint-compiler-v0.5.0", "pa-ases-fde-stack-v0.4.0"],
   "pyproject_version": "0.1.0",
   "core_version": "core/2026.12.07-r1",
   "remotes": [],
   "note": "Current snapshot is S1 post-ownership-remediation; prior round snapshot was HEAD cca5fbe with uncommitted WIP relabel (S0). This lane re-verifies from current git objects."
 },
 "lineage": {
   "baseline_command": "git show --stat / rev-parse HEAD^{tree} / git for-each-ref refs/tags",
   "stages": [
     {**ms("baseline_8a9493e"), "milestone": "0.3.4/0.1.0 baseline", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.4", "pa-ases-fde-stack": "0.1.0"}, "tags": ["aes/baseline", "baseline-aes-pa-ases-8a9493e", "release/2026-12-12"], "note": "No 0.3.4/0.1.0 annotated tag; baseline tags point at 8a9493e. Old 0.3.4/0.1.0 ZIP bytes were archived later in e03fc83 under archive/plugin-zips-v0.1.0-v0.3.4/ (sha256 0d360c82.../7f6500d6...)."},
     {**ms("cand_strict_gate_10135b6"), "milestone": "candidate strict gate", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.4", "pa-ases-fde-stack": "0.1.0"}, "tags": []},
     {**ms("cand_skills_6903a0e"), "milestone": "candidate skills rebuild", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.4", "pa-ases-fde-stack": "0.1.0"}, "tags": []},
     {**ms("cand_gate_guard_97840fd"), "milestone": "candidate gate guard", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.4", "pa-ases-fde-stack": "0.1.0"}, "tags": []},
     {**ms("release_0.3.5_0.1.1_e03fc83"), "milestone": "release version bump 0.3.5/0.1.1", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.5", "pa-ases-fde-stack": "0.1.1"}, "tags": []},
     {**ms("tag_0.3.5_0.1.1_5b8d819"), "milestone": "tagged 0.3.5/0.1.1", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.5", "pa-ases-fde-stack": "0.1.1"}, "tags": ["pa-ases-blueprint-compiler-v0.3.5", "pa-ases-fde-stack-v0.1.1"], "note": "Annotated tag objects peel to 5b8d819; tag commit is the evidence-receipt commit after the version bump commit e03fc83."},
     {**ms("test_clockfix_50b837e"), "milestone": "test-only clock fix", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.5", "pa-ases-fde-stack": "0.1.1"}, "tags": []},
     {**ms("promote_test_only_b891ff4"), "milestone": "test-only main promotion", "plugin_versions": {"pa-ases-blueprint-compiler": "0.3.5", "pa-ases-fde-stack": "0.1.1"}, "tags": ["aes-pa-ases-main-2026-12-21"], "note": "Promotion is explicitly test-only; plugin versions remain 0.3.5/0.1.1."},
     {**ms("tag_0.4.0_0.2.0_cca5fbe"), "milestone": "tagged 0.4.0/0.2.0", "plugin_versions": {"pa-ases-blueprint-compiler": "0.4.0", "pa-ases-fde-stack": "0.2.0"}, "tags": ["pa-ases-blueprint-compiler-v0.4.0", "pa-ases-fde-stack-v0.2.0"]},
     {**ms("tag_0.5.0_0.4.0_6333584"), "milestone": "tagged 0.5.0/0.4.0", "plugin_versions": {"pa-ases-blueprint-compiler": "0.5.0", "pa-ases-fde-stack": "0.4.0"}, "tags": ["pa-ases-blueprint-compiler-v0.5.0", "pa-ases-fde-stack-v0.4.0"]}
   ],
   "tag_objects": gv["tags"],
   "shared_commit_explanation": "Each release stage tags both plugins on the same commit because the repo is a shared release train (single src/pa_ases package + one plugin-dist build script + two plugin.json manifests). Per-suite attribution below is capability/file attribution, not separate commit lineage."
 },
 "transitions": {
   "0.3.4/0.1.0 -> 0.3.5/0.1.1": {
     "from": "8a9493e3491a76996825a6f9940ac4b7a7eb4cb8", "to": "5b8d819ff05d7b665bf9e940ce848de1e00fcd4a", "to_tree": "198f13e44fe142774515a8bc7963fb03734f412c",
     "shortstat": "34 files changed, 777 insertions(+), 55 deletions(-)",
     "quantified_by_category": {
       "runtime_src_pa_ases": {"files": 6, "insertions": 436, "deletions": 18, "paths": ["assure.py +22/-3", "cli.py +39/-6", "deliver.py +48/-6", "execution.py +117/-3", "gate.py +207/0 (new)", "recovery.py +3/0"]},
       "tests": {"files": 2, "insertions": 36, "deletions": 1, "paths": ["tests/test_gate_trust_root.py +35 (new)", "tests/test_plugins.py +1/-1"]},
       "skills_core_and_plugin_dist": {"files": 8, "insertions": 162, "deletions": 0, "paths": ["comparative-evaluation/SKILL.md +21 x2", "owner-intent-reconstruct/SKILL.md +22 x2", "fde-rca/SKILL.md +20 x2", "fde-sbb/SKILL.md +18 x2"]},
       "manifests_build_plugin_json": {"files": 9, "insertions": 88, "deletions": 29},
       "docs_receipts": {"files": 5, "insertions": 55, "deletions": 7},
       "binary_archives_zips": {"files": 4}
     },
     "commit_breakdown": {
       "10135b6": "src runtime strict gate: gate.py new 194 lines + execution/assure/deliver/cli/recovery; +423/-18 total",
       "6903a0e": "skills + manifests + rebuilt ZIPs only (no src runtime); +247/-26",
       "97840fd": "gate.py +15 trust-root guard + tests/test_gate_trust_root.py +35; +49/-1",
       "e03fc83": "version bump 0.3.5/0.1.1, archive old ZIP bytes, CR docs, build scripts, test_plugins expected skills; +148/-11",
       "5b8d819": "replace pytest raw 124-line with 11-line summary + receipt JSON; +33/-122"
     },
     "classification": "FDE-side substantive runtime upgrade (strict AES verify-grant gate + execution/assure/deliver hardening, 436 insertions, new gate.py) AND Compiler-side skill-text-only additions (owner-intent-reconstruct/comparative-evaluation SKILL.md) + both packages version bump/ZIP rebuild. No Compiler runtime change in this transition."
   },
   "0.3.5/0.1.1 -> 0.4.0/0.2.0": {
     "from": "5b8d819ff05d7b665bf9e940ce848de1e00fcd4a", "to": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7", "to_tree": "d33b8ba5b28b947fdf6693e4c3676ef367776d10",
     "shortstat": "45 files changed, 3756 insertions(+), 120 deletions(-)",
     "note": "Includes two test/infra commits after 0.3.5 tag and before 0.4.0: 50b837e (+15/-5 delivery/tools/tests/test_adjudication_merge.py) and b891ff4 (+76/-3 test-only promotion receipts/docs, plugin versions unchanged).",
     "quantified_by_category": {
       "runtime_src_pa_ases": {"files": 8, "insertions": 2289, "deletions": 54, "paths": ["oirp.py +764 (new)", "sbb.py +442 (new)", "rca.py +551 (new)", "gate.py +297/-24", "assure.py +68/-22", "deliver.py +99/-2", "cli.py +62/-1", "compiler.py +6/-5"]},
       "tests": {"files": 6, "insertions": 1170, "deletions": 14, "paths": ["tests/test_oirp.py +193", "tests/test_sbb.py +211", "tests/test_rca.py +330", "tests/test_r2_p8_strict_gate_assure_deliver.py +370", "tests/test_gate_trust_root.py +51/-9", "delivery/tools/tests/test_adjudication_merge.py +15/-5"]},
       "skills_core_and_plugin_dist": {"files": 10, "insertions": 30, "deletions": 22},
       "agent_toml": {"files": 1, "insertions": 23, "deletions": 0},
       "manifests_build_plugin_json": {"files": 5, "insertions": 16, "deletions": 16},
       "docs_receipts": {"files": 11, "insertions": 228, "deletions": 14},
       "binary_archives_zips": {"files": 4}
     },
     "per_suite_runtime_attribution": {
       "blueprint_compiler": {"owned_insertions": 770, "owned_deletions": 5, "paths": ["oirp.py +764", "compiler.py +6/-5"], "tests_owned": ["tests/test_oirp.py +193"]},
       "fde_stack": {"owned_insertions": 1015, "owned_deletions": 48, "paths": ["rca.py +551", "gate.py +297/-24", "assure.py +68/-22", "deliver.py +99/-2"], "tests_owned": ["tests/test_rca.py +330", "tests/test_r2_p8_strict_gate_assure_deliver.py +370", "tests/test_gate_trust_root.py +51/-9"]},
       "shared_compiler_fde": {"insertions": 504, "deletions": 1, "paths": ["sbb.py +442", "cli.py +62/-1"], "tests_shared": ["tests/test_sbb.py +211"]}
     },
     "classification": "SUBSTANTIVE runtime upgrade for BOTH suites: Compiler gains real OIRP engine (764 lines) + shared SBB state machine (442 lines) + tests; FDE gains bounded RCA runtime (551 lines), gate trust-root/ACL hardening (+297), assure/deliver strict receipts (+167), rca_investigator agent, +testing (+751 lines FDE-owned tests). Skills are only small reference edits; ZIPs/plugin.json version bumps are packaging only."
   },
   "0.4.0/0.2.0 -> 0.5.0/0.4.0": {
     "from": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7", "to": "633358414f4d98318646799dda250a323e9d4008", "to_tree": "625c1f6a5092f4e1eaa655deddb0d3e18fbf2a62",
     "shortstat": "35 files changed, 1833 insertions(+), 27 deletions(-)",
     "quantified_by_category": {
       "runtime_src_pa_ases": {"files": 9, "insertions": 1555, "deletions": 0, "paths": ["oirp_v1.py +237 (new)", "compiler_v1.py +244 (new)", "sbb_v1.py +630 (new)", "fde_v1.py +78 (new)", "delivery_v1.py +282 (new)", "assure_v1.py +60 (new)", "v1_common.py +8 (new)", "compiler.py +6", "assure.py +10"]},
       "tests": {"files": 1, "insertions": 103, "deletions": 0, "paths": ["tests/test_v1_ownership_modules.py +103 (6 test functions)"]},
       "skills_core_and_plugin_dist": {"files": 12, "insertions": 44, "deletions": 0, "paths": ["blueprint-compile +6 x2", "owner-intent-reconstruct +5 x2", "fde-assure +2 x2", "fde-deliver +2 x2", "fde-rca +3 x2", "fde-sbb +4 x2"]},
       "manifests_build_plugin_json": {"files": 5, "insertions": 18, "deletions": 16},
       "docs_receipts": {"files": 6, "insertions": 113, "deletions": 9, "paths": ["AGENTS.md +2/-2", "README.md +14/-7", "delivery/RELEASE-2026-12-24-V1.md +12", "delivery/evidence/v1-owner-runtime-2026-12-24/{pytest-receipt.json +19,pytest.txt +12,release-receipt.json +54}"]},
       "binary_archives_zips": {"files": 2}
     },
     "per_suite_runtime_attribution": {
       "blueprint_compiler": {"owned_insertions": 487, "paths": ["oirp_v1.py +237", "compiler_v1.py +244", "compiler.py +6 (SBB contract text projection only)"], "classification": "relocated code: oirp_v1/compiler_v1 copied from AES S0 with only docstring+digest-import line changes; compiler.py +6 is a narrow PACK04 SBB text projection, not SBB runtime wiring"},
       "fde_stack": {"owned_insertions": 430, "paths": ["fde_v1.py +78", "delivery_v1.py +282", "assure_v1.py +60", "assure.py +10 (re-export import)"], "classification": "fde_v1/delivery_v1 copied from AES S0 (2-line diff each); assure_v1 extracted from AES S0 trust_anchors.py A1/A2 parser; assure.py only re-exports"},
       "shared_compiler_fde": {"insertions": 638, "paths": ["sbb_v1.py +630 (byte-identical to AES S0)", "v1_common.py +8 (new canonical_digest helper)"], "tests_shared": ["tests/test_v1_ownership_modules.py +103"]}
     },
     "classification": "OWNERSHIP RELOCATION / COPY, NOT NEW INDEPENDENT CAPABILITY: 1,539 new module lines are near-verbatim relocation of AES S0 pre-fix modules (sbb_v1 byte-identical; oirp_v1/compiler_v1/fde_v1/delivery_v1 differ only line 1 docstring and canonical_digest import line; assure_v1 = extraction from AES trust_anchors A1/A2 parser); plus 8-line v1_common helper, 103-line test file. Real delta in child repo and AES now delegates to it, but no child-native integration (only assure.py imports a v1 module; other v1 modules are imported only by tests/peer modules, not CLI/old modules). Packaged ZIP/cache still skills-only."
   }
 },
 "per_suite_version_matrix": {
   "pa-ases-blueprint-compiler": [
     {"version": "0.3.4", "state": "baseline 8a9493e (no dedicated tag)", "runtime_delta": "baseline", "classification": "BASELINE", "zip_sha256": "0935b16bc42d5bbb8df55cf1dae3f03f72bcfb2c31b51d2592e2d319b5ee69a6", "zip_bytes": 5480},
     {"version": "0.3.5", "state": "tag 5b8d819/tree 198f13e4", "runtime_delta": "0 runtime LOC; +86 lines new skill texts (comparative-evaluation, owner-intent-reconstruct) in core+dist; manifest/ZIP/version bump", "classification": "SKILL_DOCS_ONLY + VERSION/ZIP REBUILD (not substantive runtime upgrade)", "zip_sha256": "5da4ad6f25d1683a4ecdb6acb0d504a47f73f0870e9ed5b5e561e2672529f77d", "zip_bytes": 8080},
     {"version": "0.4.0", "state": "tag cca5fbe/tree d33b8ba5", "runtime_delta": "owned +770/-5 runtime (oirp.py 764, compiler.py 6/-5) + shared sbb.py 442 + test_oirp 193 + shared test_sbb 211", "classification": "SUBSTANTIVE_RUNTIME_UPGRADE", "zip_sha256": "65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02", "zip_bytes": 8092},
     {"version": "0.5.0", "state": "tag 6333584/tree 625c1f6a", "runtime_delta": "owned +487 (oirp_v1 237 + compiler_v1 244 copied from AES S0, compiler.py +6 text projection) + shared sbb_v1 630 + v1_common 8 + test +103; skills +22 core/+22 dist", "classification": "OWNERSHIP_RELOCATION_COPY (substantive LOC but no new domain capability; partial integration; packaging still skills-only)", "zip_sha256": "4fa8e6adff674cd91f176144d37e80b1f7fe0ef2ff337f7365d177e75a0e319b", "zip_bytes": 8483}
   ],
   "pa-ases-fde-stack": [
     {"version": "0.1.0", "state": "baseline 8a9493e (no dedicated tag)", "runtime_delta": "baseline", "classification": "BASELINE", "zip_sha256": "a1dd0146d19027a6524eca1d7a29e94f7e4a2eec0dcee69006b3e2e0158e07a9", "zip_bytes": 7583},
     {"version": "0.1.1", "state": "tag 5b8d819/tree 198f13e4", "runtime_delta": "+436/-18 runtime (new gate.py 207; execution/assure/deliver/cli/recovery strict gate) + test_gate_trust_root 35 + skills fde-rca/fde-sbb 76 lines core+dist", "classification": "SUBSTANTIVE_RUNTIME_UPGRADE (gate/assure/deliver strict execution path)", "zip_sha256": "7320aedd4d4aadb7849ec7bf9135dfaeeffe508fdb45b1894e480bd0764f4d71", "zip_bytes": 10074},
     {"version": "0.2.0", "state": "tag cca5fbe/tree d33b8ba5", "runtime_delta": "+1015/-48 owned runtime (rca.py 551, gate +297, assure +68, deliver +99) + shared sbb.py 442 + cli 62; FDE tests 751 lines + shared sbb test 211; agent toml +23", "classification": "SUBSTANTIVE_RUNTIME_UPGRADE", "zip_sha256": "8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4", "zip_bytes": 10290},
     {"version": "0.4.0", "state": "tag 6333584/tree 625c1f6a", "runtime_delta": "+430 owned runtime (fde_v1 78, delivery_v1 282, assure_v1 60, assure.py re-export 10) + shared sbb_v1 630 + v1_common 8; test +103 shared; skills +22 core/+22 dist", "classification": "OWNERSHIP_RELOCATION_COPY (substantive LOC copied from AES S0; only assure_v1 new extraction; partial integration; packaging still skills-only)", "zip_sha256": "1b744e2876bd6bd8df3c63ff34b68ea42e655493b6750c4578764511a2251ee3", "zip_bytes": 10830}
   ]
 },
 "v1_ownership_remediation": {
   "commit": "633358414f4d98318646799dda250a323e9d4008",
   "new_files": {"oirp_v1.py": 237, "compiler_v1.py": 244, "sbb_v1.py": 630, "fde_v1.py": 78, "delivery_v1.py": 282, "assure_v1.py": 60, "v1_common.py": 8},
   "modified": {"compiler.py": 6, "assure.py": 10},
   "aes_s0_comparison": av["v1_vs_aes"],
   "assure_v1_provenance": {"source": "AES 328e0e7 src/aes/trust_anchors.py lines 24-81 (SUMMARY_RE, ANSI_RE, SUMMARYISH_RE, _undecorate, pytest_summary_allowed)", "sha256_claims": "Receipt runtime_sha256 values all match committed PA HEAD blobs (artifact_verification.json receipts.0.5.0/0.4.0.runtime_sha_checks)."},
   "integration_evidence": {
     "assure_py_imports_assure_v1": "src/pa_ases/assure.py:429-435 re-exports ANSI_RE/SUMMARYISH_RE/SUMMARY_RE/_undecorate/pytest_summary_allowed",
     "other_v1_modules_imported_in_src": "only by peer v1 modules (compiler_v1 imports oirp_v1/v1_common; others import v1_common) — no child CLI or legacy module imports them",
     "tests": "tests/test_v1_ownership_modules.py imports all six modules directly; 6 test functions / 103 lines / 19 asserts; targeted run passed",
     "compiler_py_delta": "+6 lines in _pack04 for contracts named SBB_DECISION:* appended to PACK04 text; does not call sbb_v1 or validate digest/consumer receipts",
     "child_cli": "git grep HEAD src/pa_ases shows no cli.py references to oirp_v1/compiler_v1/sbb_v1/fde_v1/delivery_v1; no new subcommands added"
   },
   "verdict": "Real committed relocation of code ownership and real AES thin-adapter delegation at AES HEAD a02ddca, but child code is copied from AES S0 rather than independently authored; child integration partial/dormant outside assure_v1; packaging does not ship runtime."
 },
 "artifacts_and_reproducibility": {
   "git_evidence": "evidence/git_versions.json",
   "artifact_verification": "evidence/artifact_verification.json",
   "head_dist_vs_zip_vs_cache": {
     "repo_dist_tdigest": {"pa-ases-blueprint-compiler": av["head_dist"]["pa-ases-blueprint-compiler"]["tdigest"], "pa-ases-fde-stack": av["head_dist"]["pa-ases-fde-stack"]["tdigest"]},
     "cache_aes-current-v100-20261224": {k: {"tdigest": v["tdigest"], "equals_repo_dist": v["equals_repo_dist"], "has_runtime_py": v["has_runtime_py"]} for k,v in av["cache"]["aes-current-v100-20261224"].items()},
     "cache_codex-local-plugins_current-v100-20261224": {k: {"tdigest": v["tdigest"], "equals_repo_dist": v["equals_repo_dist"], "has_runtime_py": v["has_runtime_py"]} for k,v in av["cache"]["codex-local-plugins/current-v100-20261224"].items()},
     "cache_aes-fullstack-v100": {k: {"tdigest": v["tdigest"], "equals_repo_dist": v["equals_repo_dist"], "diff_vs_repo_dist": v["diff_vs_repo_dist"], "plugin_json_sha256": (v["plugin_json"] or {}).get("sha256"), "plugin_json_bytes": (v["plugin_json"] or {}).get("bytes"), "has_runtime_py": v["has_runtime_py"]} for k,v in av["cache"]["aes-fullstack-v100"].items()},
     "cache_pa-ases-aes-local": {k: {"tdigest": v["tdigest"], "equals_repo_dist": v["equals_repo_dist"], "plugin_json_sha256": (v["plugin_json"] or {}).get("sha256"), "has_runtime_py": v["has_runtime_py"]} for k,v in av["cache"]["pa-ases-aes-local"].items()}
   },
   "zip_reproducibility": {"verified": True, "method": "copied working tree to lane evidence/tmp/pa-rebuild (since removed), ran scripts/build-plugins.py and scripts/build-packages.py with bytecode disabled; rebuilt ZIPs matched committed HEAD ZIPs byte-identically: compiler 4fa8e6ad... 8483B, fde 1b744e28... 10830B; package_digest matched manifests a063ff3f.../1a55513d...; rebuild stdout evidence/rebuild-plugins-stdout.txt, rebuild-packages-stdout.txt"},
   "zip_payload_facts": "All four stages' ZIP payload == plugin-dist tree; ZIPs are LF, fixed 1980 timestamp, sorted; each ZIP contains only plugin.json + skills + references, 8/10 files, ZERO Python runtime files. Release receipt's runtime_under=src/pa_ases refers to repo source outside the ZIP."
 },
 "release_receipts": {
   "0.3.5/0.1.1": {"receipt": "delivery/evidence/pytest-v0.3.5-v0.1.1-2026-12-21-receipt.json", "commit": "5b8d819", "claimed": "674 passed, 1 skipped, 1 deselected in 94.85s", "raw_lf_sha256": "de7ff53f433e80a8e1e970b9c3cbf14496dbc0eb93aa9e5cdb0320abed4e01ef", "raw_claimed_sha256": "13fa3c942ef8d39d9712a6d2b4ccf7bf54d043be3edd9d8a2813f343b32c1c09", "raw_claim_matches_crlf_bytes": True, "raw_bytes_lf": 856, "raw_bytes_crlf_claimed": 867, "note": "Receipt hash is over CRLF working copy; committed blob is LF-normalized; no falsification, but hash is line-ending dependent."},
   "0.4.0/0.2.0": {"receipt": "delivery/evidence/r2p8-remediation-receipt-2026-12-21.json", "commit": "cca5fbe", "claimed": "750 passed, 1 skipped in 107.01s", "raw_lf_sha256": "38dc91dfe941056c4fa207173478654f461cd7db2741bc6f56f09ec4f9ca1670", "raw_claimed_sha256": "de1837f769b8bbec77c99a465f1ea1630e409c0c0ee6ecd1192eeedf5c50ea9b", "raw_claim_matches_crlf_bytes": True, "raw_bytes_lf": 923, "raw_bytes_crlf_claimed": 935, "zip_claims_match_actual": True},
   "0.5.0/0.4.0": {"receipt": "delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json", "pytest_receipt": "delivery/evidence/v1-owner-runtime-2026-12-24/pytest-receipt.json", "commit": "6333584", "claimed": "756 passed, 1 skipped in 110.73s", "raw_lf_sha256": "d5b72ea0dadbabb452a607ca0ef7d0cc300489ff042cd819263d816f0a2c83aa", "raw_claimed_sha256": "89656817a51278ae98584299f5e36c7847bd6fdd9c8e53949bad0d035aee1cdb", "raw_claim_matches_crlf_bytes": True, "raw_bytes_lf": 923, "raw_bytes_crlf_claimed": 935, "zip_sha256_and_bytes_match_actual": True, "runtime_sha256_all_match_actual": True, "same_commit": "release receipt, pytest receipt/raw, source modules, plugin.json and ZIPs are all in commit 6333584; test was run before commit on working tree, evidence committed with release (no post-hoc separate commit)."}
 },
 "tests": {
   "full_suite_rerun": {"command": "python -B -m pytest -o addopts='' -q -p no:cacheprovider --basetemp=<lane>/evidence/tmp/pytest-basetemp", "result": "12 failed, 744 passed, 1 skipped in 123.73s", "expected_from_receipt": "756 passed, 1 skipped in 110.73s", "failures_cause": "11 Windows ACL/gate trust-root tests: AES_VERIFY_GRANT_UNTRUSTED because sandbox user CodexSandboxUsers has write ACL on temp root; 1 delivery/tools test_authority_probe_hashes_every_listed_file: FileNotFoundError external path PA-ASES_Workspace/PA-ASES_AMBP/ACTIVE-TARGET.json. Not source logic failures.", "raw": "evidence/pytest-v1-full-rerun.txt"},
   "targeted_relevant_rerun": {"tests": ["tests/test_v1_ownership_modules.py", "tests/test_plugin_reproducibility.py", "tests/test_plugins.py", "tests/test_oirp.py", "tests/test_sbb.py", "tests/test_rca.py"], "result": "69 passed in 1.05s", "exit_code": 0, "raw": "evidence/pytest-v1-ownership-targeted.txt"},
   "repo_clean_after_tests": True
 },
 "rca_ownership_claim_check": [
   {"claim": "RCA-OWNERSHIP F2: at S0 PA 0.5.0/0.4.0 ZIPs CRLF and unreproducible; builder still hardcoded 0.4.0/0.2.0", "original_now": "TRUE at S0 snapshot 328e0e7, NOW FIXED at S1 6333584: builder versions 0.5.0/0.4.0, ZIPs LF, byte-identical rebuild reproduces committed ZIPs", "status": "HISTORICAL_TRUE_CURRENTLY_FIXED"},
   {"claim": "F3: six HIGH-confidence modules were implemented only in AES; child had parallel implementations", "original_now": "Partially confirmed: AES S0 c7fdb15 did have *v1 modules; child 0.4.0 had different-domain oirp/sbb/rca transports. At S1, child v1 files exist and AES adapters delegate, BUT child v1 files are copies of AES S0 code (sbb_v1 byte-identical; 4 others differ only docstring+import; assure_v1 extracted from trust_anchors), not independently authored child runtime.", "status": "CLAIM_CONFIRMED_FOR_REMEDIATION_FORM_BUT_CODE_IS_RELOCATED_COPY"},
   {"claim": "AES only thin adapters, no implementation copy", "original_now": "TRUE for AES HEAD a02ddca: 5 adapter files 522-526 B each delegate via child_runtime.load_pa_module; trust_anchors 12083 B delegates parser to pa_ases.assure_v1; cache aes-current-v100-20261224 matches these adapters.", "status": "CONFIRMED"},
   {"claim": "New child-owner tests and AES facade ownership regression", "original_now": "Child test exists: tests/test_v1_ownership_modules.py 6 tests/103 lines, targeted pass. It is smoke/contract-level vs prior AES v1 suite 55 test functions; child test directly imports modules, not via child CLI. Not independently re-verified AES suite in this lane.", "status": "CONFIRMED_NARROW_TEST_SCOPE"},
   {"claim": "Residual gap: plugin-dist ZIP/cache carry runtime", "original_now": "FALSE: both plugin ZIPs 8/10 files only plugin.json/skills/references, zero .py; cache aes-current-v100-20261224 PA plugin dirs identical to repo dist, zero .py; cache AES runtime has adapters but no pa_ases package; so host-cache execution of v1 modules depends on external AES-PA-ASES/src/env.", "status": "RESIDUAL_GAP"}
 ],
 "limitations": [
   "No network/remote verification (PA repo has no remotes); only local git refs/filesystem snapshot.",
   "Full suite rerun not fully green in sandbox due 12 environment-dependent failures (Windows ACL tests and missing external PA-ASES_AMBP path); receipt 756 passed not independently reproduced; targeted 69 relevant tests passed.",
   "Did not re-run historical 0.3.5/0.4.0 test suites; verified their receipts/hashes/metadata against committed blobs only.",
   "Suite attribution for shared modules (sbb.py/sbb_v1.py, cli.py, v1_common.py) is analytical split; totals documented.",
   "Host cache inventory is a point-in-time filesystem read; no live Codex loader/session mount test.",
   "Release receipt raw_sha256 values are over CRLF working copies (verified by CRLF re-hash), not committed LF blobs; hash verification must normalize EOL."
 ],
 "evidence_index": [
   "evidence/git_versions.json", "evidence/collect_git.py", "evidence/artifact_verification.json", "evidence/verify_artifacts.py",
   "evidence/diff_0.3.4_to_0.3.5.patch", "evidence/diff_0.3.5_to_0.4.0.patch", "evidence/diff_0.4.0_to_0.5.0.patch",
   "evidence/pytest-v1-full-rerun.txt", "evidence/pytest-v1-ownership-targeted.txt",
   "evidence/rebuild-plugins-stdout.txt", "evidence/rebuild-packages-stdout.txt"
 ]
}
(LANE/"matrix.json").write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")
print("matrix written", (LANE/"matrix.json").stat().st_size)
