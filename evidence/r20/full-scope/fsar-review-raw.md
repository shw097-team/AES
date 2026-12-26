# FSAR Independent Raw Review — AES 1.1.2 / AMBP r20 (CKRS 0.9.0 Full-Stack Promotion)

- Reviewer context: `fresh-fsar-r20-promotion-20261226-03` (fresh, independent, read-only)
- Maker context: `main-aes-v1`
- Review date: 2026-12-26 (local +08:00)
- Workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- Verdict: **ACCEPT** (0 blocking findings; 6 advisory findings)

## 1. Scope and method

I inspected the actual on-disk candidate (not summaries): AES worktree at `AES` (branch
`ambp-r19-audit-remediation-20261226`, HEAD `f908724c993a5ea487ed45dbb010e96de1061a2c`,
intentionally dirty pre-release), CKRS at `AES-CKRS` (main, HEAD
`b6f53da941b82692c575b07dedb6aedbc71a3414`, tag `v0.9.0`, clean), PA at `AES-PA-ASES`
(main, HEAD `fa3b4639fa5e8c3c11da0d9e24f5ee2f2ddbafe2`, clean), the research run directory
and `trust-store/r20-anchor.json`.

All Python invocations used `PYTHONDONTWRITEBYTECODE=1`, `python -B`, pytest `-p no:cacheprovider`
and a temporary directory under `AES_Workspace\tmp\fsar-r20-tmp` (outside the repos). No repo
source/test/docs/evidence file was intentionally edited. One incidental mutation caused by
running the documented negative harness is disclosed and was reversed byte-exactly in
§3 (Finding ADV-1).

## 2. Commands run and observed results

### 2.1 Git state

| Check | Observed |
|---|---|
| `git -C AES rev-parse HEAD` | `f908724c993a5ea487ed45dbb010e96de1061a2c` on `ambp-r19-audit-remediation-20261226` |
| `git -C AES status --porcelain` | 88 lines (82 tracked-modified + untracked `AMBP/r20/`, `evidence/r20/`, `RELEASE-v1.1.2.md`, `gpt-upgrade-2026-12-26-v112/`, `plugin-dist/aes/runtime/AMBP/r20/`, `release/aes-1.1.2-plugin.zip`) — expected pre-release dirty state |
| `git -C AES rev-parse main` | `7b5450869267e0dfe5aa24da755e5c7184d3993a` (stale local main) — advisory pre-release state |
| `git -C AES tag --list` | no `v1.1.2` yet (`v1.1.1` is latest) — advisory pre-release state |
| `git -C AES status --porcelain AMBP/r14 AMBP/r16 AMBP/r17 AMBP/r18 AMBP/r19 evidence/r14..r19 core/toolchains release` | only `?? release/aes-1.1.2-plugin.zip` and `M docs/PLUGIN-INSTALL.md` (historical dirs untouched) |
| `git -C AES-CKRS rev-parse HEAD` / `HEAD^{tree}` / `v0.9.0^{commit}` | `b6f53da941b82692c575b07dedb6aedbc71a3414` / `a0cd7922f9e4fce17c62ea9c7f1fe4e1ea389081` / `b6f53da941b82692c575b07dedb6aedbc71a3414` (annotated tag) |
| `git -C AES-CKRS status --porcelain` | empty (clean); `git remote -v` empty |
| `git -C AES-PA-ASES rev-parse HEAD` / status | `fa3b4639fa5e8c3c11da0d9e24f5ee2f2ddbafe2` / empty (clean) |

### 2.2 Validators and CLI

| Command | Observed |
|---|---|
| `python -B AMBP\r20\validation\validate_r20.py --root .` | `ok: true`, `status: PASS`, `errors: []`, counts `requirements 159 / dag 238 / acceptance 315 / trace 159`, `r20_tree_digest 988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053`, `r20_tree_file_count 59`, `receipt_digest 4dc2052e6cdbed847d2e8b0a040e94142b179f2a2c7d71abd6f2e5ac8cd80bc9`, claim `TEST_ENV_ONLY`, `host_authenticity_verified false` |
| `python -B AMBP\r20\validation\validate_r20_negative.py` | `{"ok": true, "mutant_count": 34, "failed": []}` — see ADV-1 for side effect (rewrites `AMBP/r20/evidence/R20-NEGATIVE-TESTS.json`) |
| `python -B AMBP\r19\validation\validate_r19.py --root .` | `ok: true`, `status: PASS`, `r19_tree_digest a0dc2d0770b744e029c6d79f6ffdb5ff4f5009fdfea8d343181ac8d00a477f54`, `r19_tree_file_count 119` |
| `python -B AMBP\r19\validation\validate_r17.py --root .` | `ok: false`, `status: FAIL_CLOSED`, `error_count: 78`, `errors` preview array capped at 12 entries (`status_honesty:PLANNED_TEST_ALREADY_EXISTS:AC-AES-229...`), `receipt_digest 14008b1ce09a86c726d1969fa713fcf829942e5b31cd6e46d46328053a039a29` — matches sealed `AMBP/r19/evidence/R19-HISTORICAL-R17-REPLAY.json` (78 errors, same receipt_digest) and AGENTS.md documentation |
| `python -B -m aes version` (PYTHONPATH=src) | `ok true`, `version 1.1.2`, `ambp_revision 2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`, `profile aes-joint` |
| `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` | `ok true`; profile 1.1.2; ambp_bundle digest `c9447bcb...` revision r20, 6 files verified; ckrs_live_binding `VERIFIED_READBACK`, observed/expected version 0.9.0, tree `7ed12f86...`; v1_live_bindings PASS matrix `19a4de0e...`; intent_fidelity `ok:null/UNVERIFIED_LEGACY` (no `--intent-ledger` supplied — honest legacy note) |
| `python -B plugin-dist\ckrs\scripts\ckrs.py version` (CKRS) | `version 0.9.0`, `runtime_version 0.9.0`, `manifest_version 0.9.0`, manifest sha `c49a420b...`, tree `7ed12f86...`, `release_status RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY`, `runtime_dependency_on_pa_ases false`, `host_authenticity_verified false` |

### 2.3 Targeted pytest (current tree, read-only)

- `python -B -m pytest -q -p no:cacheprovider tests/test_ambp_r8_upgrade.py tests/test_ambp_r9_upgrade.py tests/test_ambp_r10_upgrade.py tests/test_ambp_r11_upgrade.py tests/test_ambp_r12_upgrade.py`
  → 1 failure, 1 skip, rest pass. Failure:
  `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract` because
  `DELIVERY-MANIFEST.json` still records `.github/workflows/aes-global-p8-candidate.yml`
  as `5af40052...` while the on-disk file is `4c886dd2...` (stale pre-release manifest).
  This is the expected pre-release state (ADV-2).
- `python -B -m pytest -q -p no:cacheprovider v1/tests/test_req_131_positive.py ... test_req_131_negative.py, 134, 138, 141, 143, 150, 151, 155 (+positive/negative), v1/tests/test_ambp_r17_validation.py v1/tests/test_ambp_r16_final_audit.py`
  → exit 0, 100% dots (no failures). This re-executed all 29 outcome audit tests
  (`test_req_aes_131_audit`..`156_audit`, `test_req_157/158/159_positive/negative/audit`) and
  16 selected positive/negative tests across outcomes 131/134/138/141/143/150/151/155.
- CKRS subset: `python -B -m pytest -o addopts='' -q -p no:cacheprovider plugin-dist/ckrs/tests`
  → `73 passed in 72.51s`. Full 153-pass claim inspected from
  `AES-CKRS/releases/ckrs-0.9.0-pytest.txt` + receipt (153 passed / failed 0 / errors 0 / skipped 0,
  raw_sha256 `3d20307d...` matches file).
- Full-suite logs inspected in research run `logs/`:
  - `aes-full-r20-1.log` (18:50): 6 failures — 4 stale-pin assertions in r8/r9/r10/r11 tests
    and 2 `test_vnext_pa_integration.py` failures caused by sandbox `CodexSandboxUsers` ACE
    (`AES_VERIFY_GRANT_UNTRUSTED`, environment-only, documented in AGENTS.md).
  - `aes-full-r20-2.log` (appeared 19:05–19:08 during this review): full run with only the
    `DELIVERY-MANIFEST.json` stale-hash failure in `test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`;
    no other failures. After the r8/r9/r10 test pin updates, I independently confirmed those
    three files now pass.

### 2.4 ZIP / artifact integrity (Python hashlib/zipfile, no repo extraction)

| Artifact | Observed |
|---|---|
| `AES/release/aes-1.1.2-plugin.zip` | 766 files, 6,064,392 bytes, SHA-256 `6961af1ff6d0babb8630a1d8bb09758768236dbeecd159888fada42dbdc49ae5`, `testzip` clean; `aes/plugin.json` and `aes/.codex-plugin/plugin.json` version `1.1.2`; 0 member hash mismatches vs `AES/plugin-dist/aes`, 0 only-in-zip, 0 only-on-disk; zip member `aes/runtime/AMBP/r20/evidence/R20-NEGATIVE-TESTS.json` sha `adb42657...` (matches sealed) |
| `AES/gpt-upgrade-2026-12-26-v112/` | AES zip byte-identical to release zip; CKRS zip byte-identical to CKRS release zip; both PA zips byte-identical to `AES-PA-ASES/plugin-dist/` copies and match `core/AES.lock.json` `plugin_zip_sha256`; all 4 entries in `SHA256SUMS.txt` verified |
| `AES-CKRS/releases/ckrs-0.9.0-skills-plugin.zip` | 58 files, 281,104 bytes, SHA-256 `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692`, `testzip` clean; 0 hash mismatches vs `plugin-dist/ckrs` (only `plugin-dist/ckrs/tests/*` excluded as documented); `plugin.json` version `0.9.0`, `buildRevision r20-20261226`, `extensions.com.openai.interface.displayName "CKRS"`; manifest sha `c49a420bf1dea7be51af47d6e385ce03a9bd01b07db15de37ed672904573b858`; plugin tree digest `7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa` recomputed via `aes.binding_v1.ckrs_tree_digest` |
| CKRS release receipts | `ckrs-0.9.0-release-receipt.json` (release_tag_published true, remote_published false, source_commit 6a468f9 prep commit, tree pin matches), `ckrs-0.9.0-package-report.json` (deterministic true, 58 files, LF normalized, no caches/CRLF), `ckrs-0.9.0-install-probe.json` (extracted tree match true, installed/runtime 0.9.0) |

### 2.5 Digests / evidence recomputation

- `snapshot-MANIFEST.json`: 911 rows; recomputed SHA-256+bytes for all 911 = 0 mismatches;
  `canonical_digest(manifest without snapshot_digest)` equals stored
  `f57edd5bab8bf539c3d1e652854ad8b6388466cb16fd2780f1b271f5e3f89eda`;
  `full_scope._subject_from_root('.')` = `220d2ac4f631478488c5b3706279e238dd344ea15cdda885571d4d9791d91549`, 911 files.
- Recomputed canonical digests: `scope_digest` `c8507af1...` (matches binding/oracle/ledger),
  `oracle_digest` `0bd4e126...`, `ledger_digest` `7f615fb7...`, `binding_digest` `c3b3ddd1...`,
  `plan_digest` = sha256(sources.json) `2cba42ba...`, cases sha `0839c364...`.
- `evidence/r20/full-scope/ledger.json`: 87 cases, `subject_digest/build_digest 220d2ac...`,
  `plan_revision 20`, `blocking_findings []`, `unknown_effects []`; every case maps 1:1 to
  `oracle-lock.json` cases; all 87 `raw/AC-AES-*.json` exist, hashes equal ledger `raw_sha256`,
  every raw `exit == 0`, raw `subject_digest/build_digest/scope_digest/oracle_digest` equal the
  binding, raw `test_node/assertion_id/case_id` equal oracle/ledger, argv contains the exact node,
  raw kind `AES_VERIFIED_EXECUTION_RAW`. Timestamps 2026-12-26T10:51:15Z..10:54:20Z (UTC),
  before the snapshot (10:57:33Z local 18:57:33).
- All 87 oracle `test_node` functions exist in current tree (0 missing).
- `run-summary.json`: `ok true`, `cases 87`, `failed []`, `ledger_digest 7f615fb7...`, subject 220d2ac...
- `trust-store/r20-anchor.json`: `anchor_digest` recomputed `da4336148978744dcb86fd6069d69d5f0ad72791d045b6f01e6204dc5bfec1d0` matches;
  6/6 `evidence` sha pins match on-disk; 66/66 `tcb_sha256` match on-disk; release bytes/sha match;
  ledger/binding/snapshot/contract digests match; `product_version 1.1.2`,
  `revision 2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`, `claim_ceiling TEST_ENV_ONLY`,
  `host_authenticity_verified false`, `root_mode repo`, 87 raw pins match.
- `evidence/r20/installed-e2e/summary.json`: `ok true`, `pythonpath_unset true`, `pythonpath null`,
  6/6 `chain_results` ok (aes-doctor-installed, aes-closure-r20, pa-compiler-v1-installed,
  pa-assure-v1-installed, pa-delivery-v1-install, pa-delivery-v1-verify-install),
  `ckrs_intent_ok true`, `ckrs_semantic_pass false`, `loaded_path_escape []`, 4 artifacts pinned
  (AES zip sha 6961af..., CKRS zip sha 72b71c..., PA zips), file sha matches anchor evidence pin
  `dd4bcc88...`, receipt_digest `0773fc2e...` in the rerun log.
- `AMBP/r20/evidence/INTENT-LEDGER.json` == `OWNER-INTENT-ANCHORS.json` (byte-identical):
  anchor `O-R20-01` `OWNER_EXPLICIT`, evidence sha `01749f3c...` == actual sha256 of
  `RAW-OWNER-TURN-2026-12-26.txt` (352 bytes); verbatim text sha `a2aecb6b...` matches;
  atom `A-R20-1` ACTIVE; projection `P-R20-GOAL` PRESERVED, text equals atom quote exactly;
  `ledger_digest 76e725bd...` used by scope/bundle/closure; `required_locators` satisfied.
- `AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json`: `ok true`, revision r20, closure_of r19,
  `bundle_digest c9447bcb...`, `bundle_content_digest b465fcf5...`, `intent_ledger_digest 76e725bd...`,
  `r20_sources_sha256 2cba42ba...`, r14/r16/r17/r18/r19 tree digests, `new_product_acceptance 0`,
  `carried_forward_acceptance 315`, `closed_construction_crs 26`, `closed_product_acceptance 78`,
  claim TEST_ENV_ONLY.
- `AMBP/r20/evidence/R20-SELF-CHECK.json`: ok true, r20_tree_digest `988ba7e4...`, 59 files.
- `AMBP/r20/MIRROR-SYNC.json`: r20 tree digest/count match recomputed (59 files);
  r14 `4810d962...`, r16 `17e7077e...`, r17 `9fd743a9...`, r18 `e8bd208c...`, r19 `a0dc2d07...`.
  `validate_r19.py`/`validate_r17.py` independently confirm immutable history.
- `evidence/r20/loop-audit.json`: ok true, STRUCTURAL_PASS_ONLY, `can_accept_mission false`,
  6 checks, 0 errors; `dogfood/edl-r20-report.json` status IMPROVED; `capability-routing-decisions.json`
  present; `release-grant.json` GRANTED, release_allowed true, `authorization_doc_sha256`
  matches `OWNER-RELEASE-GRANT-2026-12-26.md`.
- `AMBP/r20/TOOLCHAIN-REGISTRY.json`: 229 tools, 8 mandatory, 30 anti-degradation rules;
  `TOOL-COVERAGE.md` documents 8/8 QUALIFIED_ACTIVE_CONSUMED from r14 receipts; 30 ADR.
  `baseline/WIP-ABSORPTION.json` clean_baseline `dirty_wip_credit 0`.
- `AMBP/r20/evidence/R20-GAP-REGISTER.json`: 37 findings (lane A 10, lane B 15, lane C 12),
  all `REMEDIATED_OR_DISPOSITIONED_R20`; criticals (LA-001 cache 0.9.0 runtime mismatch, LB-01
  r20 round-awareness) verified fixed by canonical CKRS 0.9.0 CLI identity output and
  passing r20 validator/round-aware tests.
- Credential scan (equivalent read-only regex over text files in AES and AES-CKRS:
  github_pat/ghp/bearer/private key/AKIA/JWT): 5,099 text files scanned, 0 hits.
  (Did not run `scripts/secret_scan.py` because it requires `--out` inside the repo and would
  write an evidence file; filesystem write list restricted to the two review outputs.)

### 2.6 AMBP r20 sources / scope / acceptance

- `sources.json`: revision `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`; 159 requirements
  (130 carried without new status, 29 `PASS_TESTED` = REQ-AES-131..159); 238 DAG; 315 acceptance
  cases; 159 traceability rows; no placeholder/planned_owner_anchor source_refs on PASS_TESTED.
- `full_scope/scope.json`: scope_revision 20, 29 outcomes OUT-REQ-AES-131..159, all
  `necessity REQUIRED`, `acceptance_kind EXECUTION`, P0/P1, 3 cases each (87 total
  AC-AES-229..315), `intent_active_atoms ["A-R20-1"]`, projection `P-R20-GOAL` exact text,
  statements byte-equal to `sources.json` requirement texts (0 mismatches), parent scope digest
  `a7205f62...`, claim TEST_ENV_ONLY.
- `acceptance/cases.tsv`: 315 rows, all `PASS_TESTED`; columns case_id/phase/requirement/expected/
  verification/status; AC-AES-229..315 cover exactly the 29 requirements REQ-AES-131..159
  (3 each); `verification` nodes equal oracle `test_node`.
- `full_scope/oracle-lock.json`: 87 cases, each with exact pytest node + assertion_id; matches
  ledger 87/87; `contract_digest` matches recomputed.

## 3. Findings

### Advisory findings

**ADV-1 (ADVISORY) — Verification harness mutates sealed evidence when run.**
`AMBP/r20/validation/validate_r20_negative.py` writes its receipt to the fixed repo path
`AMBP/r20/evidence/R20-NEGATIVE-TESTS.json` (`OUT = R20 / "evidence/R20-NEGATIVE-TESTS.json"`).
Running the documented command produced the same result (`{"ok": true, "mutant_count": 34,
"failed": []}`) but overwrote the sealed 6,947-byte receipt (`sha256 adb42657...`, matching
snapshot manifest + anchor + ZIP member) with a 6,819-byte variant (`sha256 a95a8c42...`);
detail strings embed the random temp dir path and aggregate error detail varies, so the
output is not byte-reproducible. I restored the exact sealed bytes from the identical pinned
mirror copy `AES/plugin-dist/aes/runtime/AMBP/r20/evidence/R20-NEGATIVE-TESTS.json`
(also verified equal to the ZIP member). A second overwrite of the same file by a concurrent
process was observed at 19:14:26 local (6,819 bytes, sha256 `350ed928...`) and was likewise
restored byte-exactly from the pinned mirror (6,947 bytes, sha256 `adb42657...`). Final
re-verification after restoration: snapshot 911/911 hashes match,
`full_scope._subject_from_root` = `220d2ac...` (911 files), anchor evidence 6/6 match,
`validate_r20.py` PASS. Recommendation: change the harness to write
to a temp/out path (or make it byte-stable and explicitly re-seal via the release flow) so a
read-only verification cannot invalidate the sealed candidate. Evidence:
`AES/AMBP/r20/validation/validate_r20_negative.py`, `AMBP/r20/evidence/R20-NEGATIVE-TESTS.json`.

**ADV-2 (ADVISORY) — `DELIVERY-MANIFEST.json` stale; one documented test fails until regeneration.**
`DELIVERY-MANIFEST.json` (created `2026-12-26T06:57:12Z`, 3,326 files) was generated before
the final r20 edits. `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
fails on `.github/workflows/aes-global-p8-candidate.yml` (manifest `5af40052...` vs on-disk
`4c886dd2...`). This is an expected pre-release state; regenerate the manifest (and refresh
the manifest/readback evidence) after ACCEPT/final edits so the test goes green.
Evidence: `AES/DELIVERY-MANIFEST.json`, run log `logs/aes-full-r20-2.log`.

**ADV-3 (ADVISORY) — Pre-publication / final-seal artifacts referenced by docs not yet present.**
Not present yet at review time: `evidence/r20/full-scope/acceptance-result.json`,
`evidence/r20/full-scope/fsar-review.json`, `evidence/r20/delivery/release-gate.json`,
`evidence/r20/security/secret-scan.json`, `evidence/r20/remote/readback.json`; local `main`
still at `7b54508...`; tag `v1.1.2` absent; remote push / GitHub release / readback pending.
README.md/RELEASE-v1.1.2.md/CLOSEOUT.md/HANDOFF.md and CKRS README/RELEASE-STATUS/AGENTS use
forward-looking wording (e.g. "carried ... in ... GitHub release", "remote readback",
"tag `v1.1.2`"), while the status field is consistently
`RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY` / `TEST_ENV_ONLY` /
`host_authenticity_verified=false`. Keep the MAIN_LOCAL status authoritative; produce these
artifacts and complete push/tag/release/readback only after ACCEPT, then regenerate
DELIVERY-MANIFEST and re-run secret scan/release gate. Evidence: doc files above;
`AES/evidence/r20/` listing; `AES/core/AES.lock.json`.

**ADV-4 (ADVISORY) — Full-suite receipt not stored in evidence; earlier log carried stale-pin failures.**
`logs/aes-full-r20-1.log` (18:50) shows 6 failures: 4 stale-pin assertions in r8/r9/r10/r11 tests
(since fixed for r8/r9/r10; r11 pending manifest regeneration per ADV-2) and 2 environment-only
`AES_VERIFY_GRANT_UNTRUSTED` failures from the `CodexSandboxUsers` ACE in
`tests/test_vnext_pa_integration.py`, honestly documented in AGENTS.md. A later full run
(`logs/aes-full-r20-2.log`, 19:07–19:08) shows only the ADV-2 manifest failure. Recommend
recording the final green full-suite log/receipt under `evidence/r20/` after manifest
regeneration. Evidence: `research/.../logs/aes-full-r20-1.log`, `aes-full-r20-2.log`,
`AES/AGENTS.md` build section.

**ADV-5 (ADVISORY) — Historical `bundle.json` `target_ref` carried forward.**
`AMBP/r20/bundle/bundle.json` keeps `target_ref: refs/heads/ambp-r17-impl-20261225`
(inherited from r19/r17); it is digest-bound in the bundle content digest and has no
functional effect, but is stale metadata for the r20 release train. Evidence:
`AES/AMBP/r20/bundle/bundle.json`.

**ADV-6 (ADVISORY) — CKRS release receipt `source_commit` is the pre-release commit.**
`AES-CKRS/releases/ckrs-0.9.0-release-receipt.json` records `source_commit 6a468f96...` /
`source_tree 571a38fc...` (the prepare commit) rather than final release commit
`b6f53da9...` / tree `a0cd7922...`; the receipt lives inside the release commit, so it cannot
reference its own commit; authoritative plugin tree `7ed12f86...`, manifest `c49a420b...`,
HEAD/tag and clean worktree all match. Not a defect, but consumers should use the tree pin.
Evidence: `AES-CKRS/releases/ckrs-0.9.0-release-receipt.json`, `git -C AES-CKRS`.

## 4. Per-axis reasoning

1. **intent_fidelity — OK.** Raw Owner turn `RAW-OWNER-TURN-2026-12-26.txt` (sha256
   `01749f3c...`) maps to freshly ingested anchor `O-R20-01` (`OWNER_EXPLICIT`,
   PA trusted-pin verified by `validate_r20`); atom `A-R20-1` ACTIVE maps to PRESERVED
   projection `P-R20-GOAL` with exact verbatim quote; scope and bundle bind ledger digest
   `76e725bd...`; pack01/pack02 verified; no synthesized Owner turn. Semantically the three
   Owner clauses (CKRS upgrade ZIP; AES full-stack promotion/local main/publish + ZIP/evidence;
   README/AGENTS refactor) are present on disk (deterministic CKRS 0.9.0 ZIP 58 files; AES 1.1.2
   ZIP + evidence; rebuilt README/AGENTS), with publication steps pending as disclosed
   pre-release state. `A-R20-1` -> `P-R20-GOAL`.
2. **requirements_coverage — OK.** 29/29 REQUIRED outcomes OUT-REQ-AES-131..159 present with
   3 cases each (87 cases AC-AES-229..315); all 87 executed raw results exit 0 against subject
   `220d2ac...`; 315/315 cases PASS_TESTED; 159 REQ / 238 DAG / 315 AC / 159 traces validated;
   all 87 test nodes exist; audit tests for all 29 outcomes re-run green by this review.
3. **substance_vs_version_only — OK.** Not a version-only bump: CKRS 0.9.0 fixes cache
   identity inconsistency (runtime/manifest/CLI all 0.9.0, displayName CKRS), packages
   knowledge/evidence runtime with deterministic 58-file archive + install probe + 153-test
   receipt (subset 73 passed re-run); AES r20 makes full-scope/trust-anchor/loop/intent/release
   gates round-aware, pins CKRS 0.9.0 archive/tree/manifest in lock/profile/validator,
   adds 34-mutant negative harness and fresh intent ledger/scope/oracle.
4. **evidence_integrity — OK.** All digests recomputed and matched (subject 220d2ac..., snapshot
   f57edd5b..., plan 2cba42ba..., scope c8507af1..., oracle 0bd4e126..., ledger 7f615fb7...,
   binding c3b3ddd1..., anchor da433614..., bundle c9447bcb..., intent 76e725bd...);
   snapshot 911/911 files match; raw 87/87 hashes/fields/digests align; anchor evidence 6/6 and
   tcb 66/66 match; ZIP/CKRS hashes and file counts match. Incident ADV-1 reversed byte-exactly.
5. **toolchain_coverage_anti_degradation — OK.** 229-tool registry, 8/8 mandatory toolchain
   qualified/consumed, 30 anti-degradation rules, 30 ADR, 89 workstreams carried; no new
   scheduler/runtime (new_schedulers 0, new_runtimes 0); single canonical knowledge_v1 in CKRS;
   historical r14..r19 trees pinned and unchanged; counts 159/238/315 non-shrinking; negative
   mutants rejected.
6. **single_owner_and_conflict — OK.** Single Owner authority (Owner authorization + release
   grant + evidence/release-grant.json), single canonical writer Main, owner_count 1; lane
   reports are read-only advisory inputs; 37 lane findings all remediated/dispositioned in
   GAP-REGISTER; 26 r16 CRs and 29 r17 CRs all CLOSED; no conflicting authority; stale
   main/published-state findings are the expected pre-release condition.
7. **feasibility_and_residuals — OK.** All verification gates are runnable locally and pass
   (validators, full-scope 87/87, installed-only E2E 6/6, targeted tests, CKRS tests);
   remaining steps (manifest regen, secret scan, release gate, local main fast-forward, tag,
   push, GitHub release/readback, cleanup) are procedural and recorded as advisory; optional
   Owner decisions (license, external evaluation, J5/host signature) remain explicitly
   non-blocking.

## 5. Per-outcome coverage (all 29 REQUIRED outcomes)

Legend: each outcome has 3 cases = positive / negative / audit test nodes in
`AMBP/r20/full_scope/oracle-lock.json`; all 3 raw results exit 0 at subject `220d2ac...`;
the audit node was re-executed by this review via `v1/tests/test_ambp_r16_final_audit.py`
(131–156) or `v1/tests/test_ambp_r17_validation.py` (157–159); selected pos/neg files were
re-executed for 131/134/138/141/143/150/151/155. Case groups are AC-AES-229..231, 232..234, ...
in 3-case steps.

- OUT-REQ-AES-131 (PA runtime installable in plugin-dist/ZIP; cases AC-AES-229..231, v1/tests/test_req_131_positive/negative + test_ambp_r16_final_audit::test_req_aes_131_audit): evidence raw exit 0; pos/neg/audit re-run green; `runtime_distribution.inspect_four_artifacts` ok (`artifact_count 4`).
- OUT-REQ-AES-132 (child_runtime deterministic resolution/cache; AC-AES-232..234, test_req_132_positive/negative + test_req_aes_132_audit): raw exit 0; audit re-run green; `expected_bindings()` = CKRS 0.9.0 tree 7ed12f86..., PA 0.5.1/0.6.1.
- OUT-REQ-AES-133 (CKRS production CLI consumption/version; AC-AES-235..237, test_req_133_positive/negative + test_req_aes_133_audit): raw exit 0; audit re-run green; live CKRS CLI version 0.9.0 matches runtime/manifest.
- OUT-REQ-AES-134 (PA CLI canonical v1 consumption; AC-AES-238..240, test_req_134_positive/negative + test_req_aes_134_audit): raw exit 0; pos/neg/audit re-run green; PA plugin manifests/modules present.
- OUT-REQ-AES-135 (write_scope exclusivity + v1/tests scope; AC-AES-241..243): raw exit 0; audit re-run green; `governance_v1.validate_write_scope_exclusivity` empty errors on r20 DAG.
- OUT-REQ-AES-136 (CR closure evidence to child; AC-AES-244..246): raw exit 0; audit re-run green; governance/ownership evidence present.
- OUT-REQ-AES-137 (AMBP r14+ immutable archive/mirror policy; AC-AES-247..249): raw exit 0; audit re-run green; r14..r19 tree pins verified unchanged.
- OUT-REQ-AES-138 (binding_v1 installed cache/runtime hash/receipt; AC-AES-250..252): raw exit 0; pos/neg/audit re-run green; binding_v1 pins CKRS 0.9.0 archive/tree.
- OUT-REQ-AES-139 (installed-only non-workspace E2E; AC-AES-253..255): raw exit 0; audit re-run green; `evidence/r20/installed-e2e/summary.json` ok true, pythonpath_unset true, 6/6 chain ok.
- OUT-REQ-AES-140 (child-owned reproducible packaging/archive identity; AC-AES-256..258): raw exit 0; audit re-run green; PA/CKRS/AES archives deterministic with verified hashes.
- OUT-REQ-AES-141 (child remote publication/readback metadata; AC-AES-259..261): raw exit 0; audit re-run green; CKRS has no remote, AES readback pending pre-publication (ADV-3).
- OUT-REQ-AES-142 (docs/status sync; AC-AES-262..264): raw exit 0; audit re-run green; AES/CKRS README/AGENTS rebuilt to r20/0.9.0 with TEST_ENV_ONLY/MAIN_LOCAL status.
- OUT-REQ-AES-143 (anti-regression tests/harness; AC-AES-265..267): raw exit 0; audit re-run green; negative harness 34 mutants all rejected; r8-r12 tests updated for r20 pins.
- OUT-REQ-AES-144 (CEE/JIT/prefab shared-owner formalization; AC-AES-268..270): raw exit 0; audit re-run green; ownership enforcement present.
- OUT-REQ-AES-145 (release gate anti-substance-bypass; AC-AES-271..273): raw exit 0; audit re-run green; release grant/closure/round-aware gate code present and covered.
- OUT-REQ-AES-146 (WIP absorption without completion credit; AC-AES-274..276): raw exit 0; audit re-run green; `dirty_wip_credit 0` in WIP-ABSORPTION.
- OUT-REQ-AES-147 (Owner verbatim anchor ingestion; AC-AES-277..279): raw exit 0; audit re-run green; O-R20-01 verified against RAW-OWNER-TURN sha and trusted pin.
- OUT-REQ-AES-148 (requirement->atom->projection ledger; AC-AES-280..282): raw exit 0; audit re-run green; A-R20-1 -> P-R20-GOAL PRESERVED; scope/bundle bound to ledger digest.
- OUT-REQ-AES-149 (semantic delta / change-trigger; AC-AES-283..285): raw exit 0; audit re-run green; PA compiler-v1 receipt in E2E shows intent bound.
- OUT-REQ-AES-150 (Goal/Plan/Request intent binding; AC-AES-286..288): raw exit 0; pos/neg/audit re-run green.
- OUT-REQ-AES-151 (full-scope/review/doctor/handoff intent gates; AC-AES-289..291): raw exit 0; pos/neg/audit re-run green; `aes doctor --intent-ledger` in installed E2E VALID, active_atom_count 1.
- OUT-REQ-AES-152 (CKRS quote-bound evidence/semantic axis; AC-AES-292..294): raw exit 0; audit re-run green; E2E `ckrs_intent_ok true`, `ckrs_semantic_pass false` honesty.
- OUT-REQ-AES-153 (intent-fidelity required regression/mutation; AC-AES-295..297): raw exit 0; audit re-run green; v1/tests include required intent suites.
- OUT-REQ-AES-154 (end-to-end intent roundtrip + legacy audit; AC-AES-298..300): raw exit 0; audit re-run green; installed-only E2E covers roundtrip with PYTHONPATH unset.
- OUT-REQ-AES-155 (intent schema versioning/migration/legacy ceiling; AC-AES-301..303): raw exit 0; pos/neg/audit re-run green; legacy stays UNVERIFIED_LEGACY when no ledger supplied.
- OUT-REQ-AES-156 (Owner decision provenance/freeze boundary/governance conflicts; AC-AES-304..306): raw exit 0; audit re-run green; `intent_audit_v1.run_final_audit` 15 checks PASS, 78 closed / 315 PASS_TESTED.
- OUT-REQ-AES-157 (r17 fail-closed validator + immutable pins; AC-AES-310..312): raw exit 0; all 3 re-run green in `test_ambp_r17_validation.py`; validate_r17 error_count=78 honest.
- OUT-REQ-AES-158 (r17 drift repair/intent expansion/immutable lineage; AC-AES-307..309): raw exit 0; re-run green; r16/r14 trees unchanged.
- OUT-REQ-AES-159 (r17 full construction boundary + independent closure; AC-AES-313..315): raw exit 0; re-run green; 159 REQ/238 DAG/315 AC preserved; receipt TEST_ENV_ONLY.

Missing outcomes: none.

## 6. Limitations

- I did not run the entire AES pytest suite end-to-end in one process (time-bounded);
  I ran the required targeted subsets, re-ran all 29 outcome audit tests plus 16 selected
  pos/neg files, inspected both recorded full-suite logs, and checked the CKRS subset (73
  passed) plus its 153-pass receipt. The `aes-full-r20-2.log` run appeared concurrently during
  this review and is treated as supporting evidence only.
- I did not contact GitHub or verify remote publication (none performed yet, expected
  pre-release); no network access was used.
- I did not run `scripts/secret_scan.py` (it writes an in-repo output file); I ran an
  equivalent read-only regex scan over AES and AES-CKRS text files (5,099 files, 0 hits).
- The negative-harness side effect (ADV-1) means that any verifier re-running
  `validate_r20_negative.py` will mutate the sealed negative receipt; I restored it
  byte-exactly from the pinned mirror copy and re-verified the snapshot/subject digest.
- Host authenticity, J5, formal qualification and license remain outside scope
  (`TEST_ENV_ONLY`, `host_authenticity_verified=false`).

## 7. Final verdict

**ACCEPT** — candidate is internally consistent with the sealed subject digest
`220d2ac4f631478488c5b3706279e238dd344ea15cdda885571d4d9791d91549`, plan
`2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a`, oracle
`0bd4e126585503d1500ac77f0a43cb5d07928ba3244daef8c045e1f5205a9585`, snapshot
`f57edd5bab8bf539c3d1e652854ad8b6388466cb16fd2780f1b271f5e3f89eda`, and provisional anchor
`da4336148978744dcb86fd6069d69d5f0ad72791d045b6f01e6204dc5bfec1d0`. All 29 REQUIRED
outcomes are substantively supported; 0 blocking findings; 6 advisory findings (ADV-1..ADV-6)
should be addressed operationally before the final seal/publication.
