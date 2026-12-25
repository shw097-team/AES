# Fresh Independent FSAR Review — AMBP r17 -> r18 Full-Stack Construction Closure

Reviewer context: `fresh-fsar-reviewer-r18-04`
Maker context: `main-aes-v1`
Mode: read-only independent review; no product code, test, documentation, or evidence edits except the two review artifacts.
Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`.

## Candidate and worktrees

- AES: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`, branch `ambp-r17-impl-20261225`, HEAD `e25be8d149af476b55cd2542457013e5ddd94085`, clean at review start.
- PA-ASES: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-PA-ASES`, HEAD `690cf85112939ffa497c9a0481d1ad0d393e4ad3`, clean.
- CKRS: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-CKRS`, HEAD `d67f21476e5c14e0ef04847e1c6074e135581f5e`, clean.

## Identity and digests

Command (AES root, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`, `python -B -X utf8`):

- `full_scope._subject_from_root('.')`:
  - `subject_digest = 47027fa4b17b92a6694c748c6e5c4b903589bd78a0b98dcc1cdc46aaefaa6a67`
  - `subject_file_count = 721`
- `full_scope.R12_SOURCES_SHA256` and SHA-256 of `AMBP/sources.json`:
  - `plan_digest = 4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- `full_scope.oracle_digest(AMBP/full_scope/oracle-lock.json)` and stored `contract_digest`:
  - `oracle_digest = 5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- `AMBP/full_scope/scope.json` + oracle lock: `validate_scope_contract` errors `[]`, `validate_oracle_lock` errors `[]`; scope revision 13, 51 oracle cases.
- Inherited `AMBP/r18/full_scope/scope.json` + oracle lock: `validate_scope_contract` errors `[]`, `validate_oracle_lock` errors `[]`; byte-identical to r17, scope revision 17, 29 required outcomes / 87 oracle cases.

After all tests and restoration, `full_scope._subject_from_root('.')` recomputed to the same `47027fa4...` over 721 files.

## Verification item 1 — BF round 3 / REQ-AES-109 / AC-AES-182

- Inspected `v1/tests/test_req_109_positive.py`. It now supplies a verbatim Owner turn (`full scope`), text SHA-256, `session_id`, `turn_index`, `timestamp_utc`, external evidence object, host trusted pin map, and `evidence_root` raw bytes, with `speaker=Owner`, `role=explicit`, `authority=OWNER_EXPLICIT`, `source_kind=VERIFIED_OWNER_TURN`, while retaining OIRP role/supersedes assertions, Native Direct / Contract Projection / Delta Revision routes, all five compile paths, and canonical `AMBP/sources.json` requirement/trace/delta assertions.
- `test_req_109_negative.py` still rejects assistant promotion and missing attachment member.
- `AMBP/r18/acceptance/cases.tsv` AC-AES-182 row and `AMBP/r18/sources.json` acceptance case both keep `verification = v1/tests/test_req_109_positive.py::test_req_109_positive` and status `PASS_TESTED`.
- Targeted command:
  - `python -B -m pytest -p no:cacheprovider -q v1\tests\test_req_109_positive.py v1\tests\test_req_109_negative.py v1\tests\test_req_137_positive.py v1\tests\test_req_137_negative.py`
  - Result: `6 passed`.
- Full v1 suite (below): `test_req_109_positive` passed; only `test_req_130_positive/negative` failed as expected pre-reseal.

## Verification item 2 — B-07 PA trusted-pin intent ledger and store

Inspected:
- `AES-PA-ASES/src/pa_ases/intent_anchor_v1.py`
- `AES-PA-ASES/src/pa_ases/intent_ledger_store_v1.py`
- `AES-PA-ASES/src/pa_ases/oirp_v1.py`
- `AES-PA-ASES/src/pa_ases/cli.py` (`oirp-v1` delegate with trusted evidence, evidence root, required locators, ledger store)
- `AES-PA-ASES/tests/test_intent_anchor_v1.py`

Targeted PA command (`PYTHONPATH=src`, `python -B`):

`python -B -m pytest -p no:cacheprovider -q tests\test_intent_anchor_v1.py tests\test_intent_projection_v1.py tests\test_intent_delta_v1.py tests\test_intent_compatibility_v1.py tests\test_compile_v1.py tests\test_v1_cli_consumption.py tests\test_v1_import_graph.py tests\test_plugin_runtime_packaging.py tests\test_plugin_reproducibility.py tests\test_build_plugin_receipt.py`

Result: `25 passed`.

Independent API + CLI exercise (temp root only):

- Forged locator-only `role=explicit` turn:
  - API: `ok=false`, `owner_explicit_count=0`, `errors=["INTENT_QUOTE_NOT_VERBATIM:U1"]`
  - CLI `oirp-v1`: exit `1`, `ok=false`, `owner_explicit_count=0`, errors non-empty.
- Legacy no-locator explicit turn:
  - API: `ok=true`, `owner_explicit_count=0`, `errors=[]`, normalized turn role `inferred`; no raw evidence/pin credit.
  - CLI: exit `0`, `ok=true`, `owner_explicit_count=0`, `errors=[]`.
- Properly evidenced turn with full verbatim text, SHA-256, session/turn/timestamp, external evidence, host trusted pins and raw `evidence_root`:
  - API: `ok=true`, `owner_explicit_count=1`, `errors=[]`, persistence `appended=true`, `seq=1`.
  - CLI: exit `0`, `ok=true`, `owner_explicit_count=1`, persistence `appended=true`, `seq=1`; second CLI run `reused=true`, `appended=false`.
- Idempotent replay of the ledger object returned by `oirp_v1.ingest_sources(..., store_dir=...)` through `intent_ledger_store_v1.append_ledger(store, returned_ledger)`:
  - `{"ok": true, "appended": false, "reused": true, "seq": 1}` — no conflict.
- Conflicting payload reuse of an existing ledger digest:
  - rejected: `{"ok": false, "appended": false, "error": "INTENT_LEDGER_DIGEST_INVALID"}`.
- Tamper/truncation:
  - Edited JSONL line: `verify_ledger_store` `ok=false`, includes `INTENT_LEDGER_STORE_TAMPER:1:LINE_DIGEST_MISMATCH` and `INTENT_LEDGER_STORE_LINE_INVALID:1:LEDGER_DIGEST`.
  - Removed JSONL line with head retained: `ok=false`, includes `INTENT_LEDGER_STORE_TRUNCATED_OR_EXTRA_LINES` and head mismatch.
- `intent_ledger_store_v1.verify_ledger_store(cli_store)` returned `ok=true`.

## Verification item 3 — B-01 r18 full-tree digest and mirror validation

- Recomputed `validate_r17._tree_digest(Path('AMBP/r18'))`:
  - `21743ff2fbb1941a36cf2ec7239680aac148578f4183f804105c75d9b57ba314`, 109 files.
- `AMBP/MIRROR-SYNC.json` pins `r18_tree_digest` to the same `21743ff...`; `r14`, `r16`, `r17` pins match recomputation.
- Recursive JSON-key and digest-value scan under `AMBP/r18`:
  - no exact `r18_tree_digest` key anywhere under `AMBP/r18`;
  - no occurrence of the `21743ff...` full-tree digest value anywhere under `AMBP/r18`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`: no `r18_tree_digest` key/value; only `r18_tree_digest_ref = AMBP/MIRROR-SYNC.json`.
- `AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json`: no `r18_tree_digest` key/value or digest value.
- `AMBP/r18/MIRROR-SYNC.json`: no `r18_tree_digest` key/value; only `r18_tree_digest_ref`.
- `intent_audit_v1.validate_mirror_sync(ROOT, mirror)` returned `ok=true`, `errors=[]`, and `actual.r18_tree_digest = 21743ff...`.
- `test_ambp_r16_final_audit.py::test_req_aes_137_audit` and `test_req_137_positive/negative` passed.
- Mutating the root mirror `r18_tree_digest` to `0*64` is rejected by `test_req_137_negative` (`MIRROR_IMMUTABLE_DIGEST_MISMATCH:r18`).

## Verification item 4 — B-02 through B-06 and documentation

### B-02 — r18 sources/bundle metadata alignment

`AMBP/r18/sources.json` and `AMBP/r18/bundle/bundle.json` agree on:
- `mission_id = AES`
- `revision = 2026.12.25-r18-fullstack-construction-closure`
- `base_ref = bundle-digest:b4a59d9a30fbee5350e31cd1520eb36202068e0f693c3e6b8582017bd5a55235`
- `target_ref = refs/heads/ambp-r17-impl-20261225`
- `acceptance_ref = AMBP/r18/acceptance/cases.tsv`
- `scope_ref = scope:aes-fullstack-r18-construction-closure`
- Bundle `scope_state = OPEN`; sources omit `scope_state` consistently with r16/r17 schema.

`paases_bridge.verify_bundle(AMBP/r18/bundle)` returned `ok=true`, `files_verified=6`, exact canonical six members, `bundle_digest=abbf2d39...`, `content_digest=bd2695c3...`. Root `dag.tsv` equals `bundle/dag.tsv`; all four `blueprint/*.md` equal `bundle/packs/*.md`. Source counts: 159 requirements, 238 DAG rows, 315 acceptance cases, 159 traces.

### B-03 — 29 CR closure rows

Parsed `AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv`:
- 29 rows total: owner split `AES=21`, `AES-PA-ASES=6`, `AES-CKRS=2`.
- Every `canonical_module` path exists under its declared `owner_repo` base.
- Child-owned rows do not cite `src/aes/...` facade paths.
- Every `test_node` file exists under its declared owner repo.
- Every row has `receipt_ref = AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json`.
- `CR-CLOSURE-RECEIPTS.json` has `closed_cr_count=29` and its ordered `closed_cr_ids` exactly equal the 29 amendment row IDs.
- `test_req_136_positive/negative` passed in the full v1 suite.

### B-04 — Installed-only E2E

Inspected `v1/tests/intent_fidelity_e2e_support.py` and `scripts/r16_installed_only_e2e.py`:
- `_artifact_zips` resolves the four actual release ZIP artifacts.
- `prepare_installed_root` / `install_artifacts` invoke `_safe_extract` on all four ZIPs into the temp installed root; no live `src/` or `plugin-dist/` tree is copied or used as an overlay.
- Runtime `PYTHONPATH` is limited to installed roots and clean HOME/non-workspace cwd.

Independent run in temp:
- installed manifests: AES 1.1.0, PA Compiler 0.6.0, PA FDE 0.5.0, CKRS 0.8.0.
- 8 loaded modules, all under the installed root; `loaded_path_escape=[]`.
- `intent_trace.ok=true`, 64-hex capsule digest, `claim_ceiling=TEST_ENV_ONLY`, `release_status=HOLD_NO_RELEASE`, `host_authenticity_verified=false`.
- `tests/test_installed_only_e2e.py`, `test_req_139_positive/negative`, `test_req_154_positive/negative` all passed in the suite runs.

### B-05 — plugin-dist and release ZIP identity

- No `release-pin.json` or `ledger-pin.json` anywhere under `plugin-dist/aes` (forbidden list `[]`).
- `plugin-dist/aes` has 564 files and no `__pycache__`/`.pyc`/`.pyo`.
- `release/aes-1.1.0-plugin.zip` SHA-256 `78d8fa5553f2266f0b5da7d3fcace39185745ad1dfbccd1b9c6dcb880bd18a2e`, 4,409,315 bytes, matches `core/release-pin.json`.
- ZIP has exactly 564 `aes/...` members; member set and every member's bytes exactly equal `plugin-dist/aes` (set-equal and byte-equal).

Four release artifacts verified:
- AES: `78d8fa...`, 4,409,315 bytes
- PA Compiler: `6b5ed022...`, 165,597 bytes
- PA FDE: `71823ba9...`, 167,021 bytes
- CKRS: `fcbd38f1...`, 280,814 bytes

### B-06 — r18 delivery receipts and release gate

- `evidence/r18/delivery/lkg.json` and `reinstall-readback.json` bind:
  - `candidate_zip = release/aes-1.1.0-plugin.zip`
  - `candidate_sha256 = 78d8fa5553f2266f0b5da7d3fcace39185745ad1dfbccd1b9c6dcb880bd18a2e`
  - matches `core/release-pin.json` and the actual ZIP SHA-256; lkg bytes 4,409,315 match.
  - `release_status = HOLD_NO_RELEASE`.
- `evidence/r18/installed-e2e/summary.json` AES artifact also binds the same SHA-256/bytes; all four artifact hashes match actual ZIPs.
- Stored `evidence/r18/delivery/release-gate.json`: `ok=true`, `decision=HOLD_NO_RELEASE`, `published=false`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- Fresh `release_gate_r16.evaluate_release_gate(ROOT, ROOT.parent, require_closure=True)` after test restoration and clean-worktree verification: `ok=true`, `decision=HOLD_NO_RELEASE`, `published=false`, `errors=[]`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`: `ok=true`, 78 product ACs, 26 construction CRs, `release_status=HOLD_NO_RELEASE`.

### Documentation and round-3 advisories

- Supersession banner present in all 12 r18 docs: openspec `design.md`, `proposal.md`, `tasks.md`, `specs/aes/spec.md`; blueprint `01..04`; bundle packs `01..04`.
- Inherited files `full_scope/scope.json`, `full_scope/oracle-lock.json`, `validation/validate_r17.py`, and `bundle/discovery.json` are byte-identical to r17.
- `AMBP/r18/README.md` and `IMPLEMENTATION-ENTRY.md` mention all four inherited paths and state `validate_r17.py` is the immutable r17-baseline validator whose 78 historical `PLANNED_FOR_CONSTRUCTION` checks are expected on r18.
- Advisory A-01: both README/IMPLEMENTATION-ENTRY say the inherited r17 full-scope universe is `51-case`, but byte-identical r17/r18 `full_scope/oracle-lock.json` contains 87 cases (29 required outcomes). This is documentation count drift only; the actual r17/r18 scope/oracle files validate cleanly. (Root `AMBP/full_scope` is the 51-case universe.)

## Test execution results

Environment: `PYTHONDONTWRITEBYTECODE=1`, `python -B`, `TEMP/TMP=C:\Projects\Agent_Workspace\AES_Workspace\tmp\rev4tests`, `-p no:cacheprovider`.

### AES

1. `v1/tests`:
   - `python -B -m pytest -p no:cacheprovider -q v1\tests --tb=short`
   - 250 collected: **248 passed, 2 failed**, 0 skipped.
   - Failures only:
     - `v1/tests/test_req_130_positive.py::test_req_130_positive` — `REVIEW_SUBJECT_MISMATCH` / `REVIEW_RECEIPT_INVALID:REVIEW_SUBJECT_MISMATCH` (pre-reseal fresh review receipt binding).
     - `v1/tests/test_req_130_negative.py::test_req_130_negative` — valid-receipt assertion fails for the same stale review subject binding.
   - All other v1 tests, including `test_req_109_positive`, `test_req_137_positive/negative`, `test_req_139_*`, `test_req_154_*`, and `test_ambp_r16_final_audit`, passed.

2. `tests`:
   - `python -B -m pytest -p no:cacheprovider -q tests --tb=short`
   - 296 collected: **283 passed, 11 failed, 2 skipped**.
   - Expected pre-reseal/evidence failures (9):
     - `test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
     - `test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
     - `test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold`
     - `test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
     - `test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
     - `test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
     - `test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper`
     - `test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
     - `test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
   - Environment-only failures (2), both `tests/test_vnext_pa_integration.py`:
     - `test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint`
     - `test_pa_strict_gate_deny_has_zero_effect_and_no_state`
     - Both fail with `AES_VERIFY_GRANT_UNTRUSTED`: approved AES root has untrusted write subject `DESKTOP-57EO414\CodexSandboxUsers` (Windows sandbox ACL).
   - Skips (2), host symlink privilege limitation:
     - `tests/test_manifest_bundle.py::test_manifest_symlink_not_followed` — symlink creation not permitted on this host.
     - `tests/test_p8_core_runtime.py::test_host_raw_root_remains_fail_closed_for_symlink` — symlink creation not permitted on this host.
   - The AES test run rewrote 15 tracked audit artifacts (`evidence/v1/audits/*.json`, `evidence/v1/checker-negative-tests.json`). They were restored with `git checkout -- <paths>`; all three worktrees were clean afterward before writing these two review deliverables.

### PA-ASES

- Targeted 10-file suite listed above: **25 passed** in 5.11s.
- B-07 independent API/CLI matrix: all expected outcomes passed (details above).

### CKRS

- `python -B -m pytest -p no:cacheprovider -q tests\integration\test_release_identity.py plugin-dist\ckrs\tests --tb=short`
- Result: **75 passed** in 81.98s.
- Separately probed the known Windows environment limitation:
  - `tests/knowledge-search/test_c02.py::test_unauthorized_root_traversal_and_reparse_are_rejected`
  - Failed with `OSError: [WinError 1314]` creating a symlink fallback after `mklink /J` was unavailable; environment permission limitation, not a release identity/plugin product defect.

## Axes

- `identity_and_digests`: **PASS** — exact subject/plan/oracle digests and 721-file count independently recomputed; worktrees clean after restore.
- `full_scope`: **PASS** — root and inherited r18 full-scope contracts/oracles validate cleanly; r18 inherited r17 scope is structurally valid. Advisory A-01 notes a prose case-count error in README/IMPLEMENTATION-ENTRY only.
- `intent_fidelity`: **PASS** — verified-owner-turn contract in test_req_109_positive passes; PA B-07 forged/legacy/verified/idempotent/tamper/truncation/conflict behaviors independently verified.
- `owner_boundaries`: **PASS** — all 29 CR amendment rows resolve to owner-specific existing modules/tests with no child facade substitution.
- `tests_and_evidence`: **PASS** — all expected critical tests pass; only expected pre-reseal evidence failures and clearly isolated host/environment limitations remain.
- `status_honesty`: **PASS** — TEST_ENV_ONLY, HOLD_NO_RELEASE, host_authenticity_verified=false, no release grant/published claim, pending final reseal explicitly recorded.

## Verdict

**ACCEPT** — 0 blocking findings. One non-blocking documentation advisory (A-01: inherited full-scope case count stated as 51 instead of 87).
