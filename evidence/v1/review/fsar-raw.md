# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Release

- Reviewer context: `fresh-fsar-reviewer-r18-11` (fresh, read-only; only the two review artifacts were written)
- Maker context: `main-aes-v1`
- Review UTC: `2026-12-25T21:35:37Z`
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES` at `bb20f97cfb4c4335d96973babc39769a8b539370` (`ambp-r17-impl-20261225`)
- PA-ASES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-PA-ASES` at `690cf85112939ffa497c9a0481d1ad0d393e4ad3`
- CKRS worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-CKRS` at `d67f21476e5c14e0ef04847e1c6074e135581f5e`
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**ACCEPT — 0 blocking findings, 3 advisories.**

The final candidate subject `20adc8551d2ae978859dfb8c28f02ba5e33dd34dd5c727b2da772b00d6413c02` (723 files), plan digest, oracle digest, main-r2 split-LF integration, immutable r14/r16/r17/r18 tree pins and mirrors, r18 closure/bundle/receipts, Owner grant, release-pin/ZIP/plugin-dist parity, README/manifest count truthfulness, documented commands, publication-state evidence, and required test suites all verify. The observed pre-reseal RED tests are exactly the declared stale review/anchor subject-mismatch failures plus the two known Windows sandbox ACL failures; `test_ambp_r11_upgrade::test_ci_workflow_and_readback_contract` now passes.

## 1. Identity, integrity, integration, and immutable pins

Identity recomputed from the AES worktree with `python -B -X utf8` using `aes.full_scope`:

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` (`_subject_from_root`) | `20adc8551d2ae978859dfb8c28f02ba5e33dd34dd5c727b2da772b00d6413c02` | same | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` (SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` (`AMBP/full_scope/oracle-lock.json`) | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| `scope_digest` (`AMBP/full_scope/scope.json`) | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |

- At the start all three review worktrees were clean at the stated heads; `main` and the canonical `C:\Projects\Agent_Workspace\AES_Workspace\AES` worktree also point at `bb20f97...`.
- Main-r2 split-LF integration: merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca0beae47155845092a812b7eff28863742` and `e1b0f5642c3e38be654b698c833f970c558f44f8`; `git merge-base --is-ancestor e1b0f56 HEAD` exited 0 (as did `origin/main` ancestry). `git diff --quiet e1b0f56..HEAD -- src/aes/binding_v1.py src/aes/trust_anchors.py tests/test_anchor_shipped_bytes_lf.py tests/test_binding_ckrs_archive_pin.py evidence/loop1-lf-fix-2026-12-24` exited 0; the LF-fix evidence directory contains 108 files.
- Root and r18 full-scope contract/oracle recomputation: `AMBP/full_scope` scope `d899f2b8...` / oracle `5acaa1a9...` validate with 0 errors (24 outcomes / 51 cases); `AMBP/r18/full_scope` scope `859250bf...` / oracle `60fc86ea...` validate with 0 errors (29 outcomes / 87 cases).
- Immutable tree digests recomputed with the validator's full-tree algorithm (`relpath + NUL + sha256(bytes) + LF`, sorted; excluding caches):

| Tree | Tree digest | Files | Result |
|---|---|---|---|
| `AMBP/r14` | `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` | 34 | matches root mirror and r18 mirror |
| `AMBP/r16` | `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` | 84 | matches root mirror and r18 mirror |
| `AMBP/r17` | `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` | 102 | matches root mirror and r18 mirror |
| `AMBP/r18` | `e8bd208cce6f471a7920a1ad044900302670b9b3f8b6f3bc16d3625dce5322b0` | 110 | matches `AMBP/MIRROR-SYNC.json` |

- `intent_audit_v1.validate_mirror_sync(root)` returned `ok=true`, `errors=[]`; `intent_audit_v1.audit_immutability(root)` returned `ok=true`, `errors=[]`. `AMBP/r18/MIRROR-SYNC.json` carries the same r14/r16/r17 digests and r18 sources SHA-256 `683a94ef...`; `AMBP/r17/R17-MIRROR-SYNC.json` has four equal pairs.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is preserved as historical pinned bytes: 2,379 bytes, SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e` (matches the r16/r17/r18 r14 baseline manifests).
- `python -B AMBP\r16\validation\validate_r16.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `3867218c544938d3c57439855d3c694d4743f624a85332abfc2f89ce8425eb92`; `validate_r17.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `ce7c7dfeebc20474588de67decae897b878760424b73e88e354887d084baf91e`.

## 2. r18 scope, bundle, receipts, Owner grant, and release artifacts

- `AMBP/r18/sources.json` SHA-256 is `683a94ef522cdddad8ea9a6b4e1bbd3fb13fe960b2b3b6993fb8da2e3b693c64`; it contains 159 requirements, 238 DAG tasks, and 315 acceptance cases. `AMBP/r18/acceptance/cases.tsv` has 315/315 `PASS_TESTED`, including all 78 product cases `AC-AES-229..306`. `r18_closure` and `r18_release_policy` both state `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY` / tag `v1.1.0` / grant `GRANTED` / `TEST_ENV_ONLY` / `host_authenticity_verified=false`.
- `paases_bridge.verify_bundle(AMBP/r18/bundle)` returned `ok=true`, 6 files, bundle digest `d7f53764dfd9848b7dda2805accdc26042caf4f78370a4ad073e2d14e0b7f8cc`, content digest `c607b5f7c755cb7f6d07f6c19d60a84e46e985739859e9a1a4863e61c1863b69`, revision `2026.12.25-r18-fullstack-construction-closure`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json` has `ok=true`, closed 78 product ACs / 26 construction CRs / 0 remaining, release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, and matching sources/bundle/tree references. `CR-CLOSURE-RECEIPTS.json` has `ok=true`, 29 closed CR ids matching `AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv` (all `CLOSED_R18_CONSTRUCTION_TESTED`), tag `v1.1.0`, and the same release status.
- `evidence/r18/release-grant.json` is `status=GRANTED`, `authority=OWNER`, `release_allowed=true`, grant id `OWNER-R18-RELEASE-2026-12-25`, tag `v1.1.0`, version `1.1.0`; authorization doc `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md` SHA-256 is `2628aa336f028617883d434968f2c01fd807363e55be69912fcf4dbc455353c1`, matching the grant record.
- `core/release-pin.json` pins `release/aes-1.1.0-plugin.zip` SHA-256 `a2a6b0f90e0a31a3e81c3dc16070785d9040c80e5afd3fddd2c105b24d15d1e1`, 4,413,879 bytes, 565 files; the actual ZIP matches exactly. `plugin-dist/aes` has 565 files; ZIP has 565 files; comparison found 0 missing, 0 extra, 0 byte mismatches. No `release-pin.json` or `ledger-pin.json` exists inside `plugin-dist/aes` or the ZIP. All four `gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` entries match, and the upgrade-bundle AES ZIP is byte-identical to `release/aes-1.1.0-plugin.zip`.
- `core/AES.lock.json`, `core/profiles/aes-joint.json`, and `core/release-pin.json` record `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, version `1.1.0`, AMBP revision `2026.12.25-r18-fullstack-construction-closure`, `TEST_ENV_ONLY`, and `host_authenticity_verified=false`. Ownership remains single-owner (`owner_count=1`, canonical writer Main/main).

## 3. Docs, README/manifest count, commands, and publication state

- `README.md` line 55 says `DELIVERY-MANIFEST.json (verified 2,781 files at release seal)`. `DELIVERY-MANIFEST.json` has `file_count=2781`, `len(files)=2781`, `ok=true`, `issues=[]`, 0 missing rows, and 0 hash/byte mismatches against the current tree; its file list excludes only the four declared generated files and contains no `.git` row. Manifest SHA-256 is `b13843b72b34cdc3f15ef102461e873ee68d5e3772de004cf921fa8a5951cd35`; `evidence/v1/delivery/manifest-verify.json` reports `ok=true`, `files_verified=2781`, and the same manifest SHA-256.
- The scanned current-doc set used by `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` contains 14 files; whole-word scan for `CANDIDATE`, `UNVERIFIED`, `PLANNED`, and `HOLD` found 0 hits. `test_r10_dop_and_no_hold` fails later on the stale FSOC/anchor subject binding, not token drift.
- Documented commands execute from the canonical path `C:\Projects\Agent_Workspace\AES_Workspace\AES` with `PYTHONPATH=$PWD\src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`:
  - `python -B -m aes version` exited 0 with `ok=true`, product `AES`, version `1.1.0`, AMBP revision `2026.12.25-r18-fullstack-construction-closure`.
  - `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` exited 0 with `ok=true`; profile/version, bundle, CKRS live binding, `v1_live_bindings`, and version checks were `ok=true`.
  - `python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release` exited 0 from both the canonical root and the review worktree.
  - `python -B scripts\verify_release_readback.py --root . --readback evidence\r18\remote\readback.json` exited 0 with `ok=true`, `errors=[]`, release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, and `PUBLISHED_READBACK_MATCH`.
- Publication evidence is no longer pre-publication: `evidence/r18/remote/readback.json` reports `ok=true`, `status=PUBLISHED_READBACK_MATCH`, `published=true`, `pushed=true`, `release_published=true`, `main_merged=true`, tag `v1.1.0`, tag object `a766c3fe700cb80ba597b20fc05aad01786bf7b1` targeting `389f71fc2de3eb018cb7a48e283251d486af28b5`, GitHub release id `497721437`, 25 assets, `main_untouched=false`, and matching local/remote tree `fde1b5522f5095e3672c91324c7b0ee3d58c9eac`. Its note correctly says an evidence-only follow-up commit may advance main without changing the subject digest.
- `evidence/r18/delivery/release-gate.json` (stored) reports `ok=true`, `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`, `published=true`, `errors=[]`, receipt digest `7476ccddf80260069651ae28107badb02964bcc7b01982f957189c76578d8b8c`. A fresh gate run on the clean worktree returns the same `ok/decision/published` fields with receipt digest `0bb3962ac12a9298ed1957c91046815e98ef442f1c253211b724c896dbc85063`; the stored receipt's installed-e2e summary row is pre-reseal stale (see advisory A-02).
- Current root/AGENTS/CLOSEOUT/HANDOFF/RELEASE/r18 docs reference the readback state and do not claim a pre-publication HOLD as the release status. The `AMBP/r18/openspec/changes/build-aes/proposal.md:8` supersession line is identical in root, `plugin-dist`, and the release ZIP and has no stale `HOLD_NO_RELEASE` assertion.
- The sandbox has no DNS/network access (`git ls-remote https://github.com/shw097-team/AES.git` could not resolve `github.com`); publication was therefore verified from the committed local/remote readback evidence, release gate, repo refs, and local release artifacts, not a fresh live remote query. Tag `v1.1.0` correctly targets publication commit `389f71f`; `main` contains later evidence-only commits plus the README count correction.

## 4. Tests and evidence hygiene

Commands run from the AES worktree with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=$PWD\src`, and a short temp directory outside the worktrees:

- `python -B -m pytest v1/tests -q --tb=line`: exit 1; 250 collected, 248 passed, 2 failed. The only failures were the declared pre-reseal review-subject mismatches:
  - `v1/tests/test_req_130_negative.py::test_req_130_negative` (`REVIEW_SUBJECT_MISMATCH`)
  - `v1/tests/test_req_130_positive.py::test_req_130_positive` (`REVIEW_SUBJECT_MISMATCH`)
- `python -B -m pytest tests -q --tb=line`: exit 1; 300 collected, 289 passed, 2 skipped, 9 failed. The only failures were the declared pre-reseal stale-evidence/anchor set and the two known Windows sandbox ACL failures:
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (FSOC anchor/subject mismatch, not forbidden-token drift)
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
  - `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` (`AES_VERIFY_GRANT_UNTRUSTED`, sandbox `CodexSandboxUsers` ACL)
  - `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` (`AES_VERIFY_GRANT_UNTRUSTED`, sandbox `CodexSandboxUsers` ACL)
- `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract` passed, including manifest hash checks for every non-mutable row (manifest rows all match, including README).
- Test-rewritten tracked evidence (`evidence/v1/audits` and `evidence/v1/checker-negative-tests.json`) was restored with `git checkout -- evidence/v1/audits evidence/v1/checker-negative-tests.json`. All worktrees were clean after restoration and before writing these two review artifacts.
- PA targeted suite (`intent_anchor_v1`, `intent_projection_v1`, `intent_delta_v1`, `intent_compatibility_v1`, `compile_v1`, `v1_cli_consumption`, `v1_import_graph`, `plugin_runtime_packaging`, `plugin_reproducibility`, `build_plugin_receipt`): **25 passed**, exit 0.
- CKRS `plugin-dist\ckrs\tests` plus `tests\integration\test_release_identity.py`: **75 passed**, exit 0.
- Read-only intent/immutability audits: `audit_requirement_mapping` `ok=true` with 10 requirements checked and no errors; `audit_immutability` `ok=true` with r14/r16 digests matching; `audit_status_honesty` `ok=true`; r18 intent anchor evidence hash matches the r17 anchor file SHA-256 `e9f21354f6e752d64009791067cc17676bdceaa9eae4883fa470dae27f12fed0`.

## 5. Axes

- `identity_and_digests`: **PASS**
- `full_scope`: **PASS**
- `intent_fidelity`: **PASS**
- `owner_boundaries`: **PASS**
- `tests_and_evidence`: **PASS**
- `status_honesty`: **PASS**

## 6. Advisories (non-blocking)

- **A-01 (post-ACCEPT reseal required):** Pre-reseal sealed evidence still binds prior subject `706717c1...` or stale summary bytes: `evidence/v1/review/review.json`, `evidence/v1/audits/*`, `evidence/v1/checker-negative-tests.json`, `evidence/r14/full-scope/*`, `evidence/r18/final-acceptance/summary.json`, and the installed-e2e/release-gate linkage noted in A-02. Writing these two review artifacts also changes two manifest-covered bytes. As instructed, Main must re-seal review/audits/full-scope/anchor/manifest/delivery evidence after this ACCEPT and rerun the suites to confirm green; these are evidence-only updates and do not change subject `20adc855...`.
- **A-02 (stale stored gate linkage):** Stored `release-gate.json` records installed-e2e summary SHA `d59ac320...` while the current committed summary is `552b406f...`, so a fresh gate receipt digest is `0bb3962a...` rather than stored `7476ccdd...` (decision/published/ok match). Refresh this stored receipt during the post-ACCEPT reseal.
- **A-03 (frozen/historical pre-grant wording):** `plugin-dist/aes/README.md` and the packaged copy inside the pinned release ZIP retain the earlier `verified 2,671 files` sentence (package/PIN bytes are consistent with each other; root README/manifest correctly say 2,781), and `AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md` / its r18 mirror retain construction-time `HOLD_NO_RELEASE` wording while current release status is `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`. Preserve frozen historical bytes; correct in any future additive release subject if desired.

## 7. Final determination

**ACCEPT** with **0 blocking findings** and **3 advisories**. The candidate subject identity, immutable integration/pins, r18 closure and release artifacts, Owner grant, current status/readback truthfulness, manifest count, documented commands, and required test suites meet the stated `TEST_ENV_ONLY` acceptance boundary. The only test failures are the declared pre-reseal stale-binding failures and the two known Windows sandbox ACL environment failures; the prior manifest contract failure is resolved.
