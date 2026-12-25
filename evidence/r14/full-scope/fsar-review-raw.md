# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Promotion

- Reviewer context: `fresh-fsar-reviewer-r18-09` (fresh context, read-only, no repairs)
- Maker context: `main-aes-v1`
- Review date: 2026-12-25 (UTC)
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`
- AES HEAD: `14ab89030ab98f00ba3f9d81adbd249eb1c6c982` (`ambp-r17-impl-20261225`)
- PA-ASES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-PA-ASES`, HEAD `690cf85112939ffa497c9a0481d1ad0d393e4ad3`
- CKRS worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-CKRS`, HEAD `d67f21476e5c14e0ef04847e1c6074e135581f5e`
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**ACCEPT — 0 blocking findings, 2 advisories.**

The candidate subject, plan, oracle, immutable tree pins, main-r2 integration, r18 sources/bundle/closure receipts, Owner grant, release metadata, ZIP/plugin-dist byte parity, and release gate all verify. The previously blocking stale r18 `HOLD_NO_RELEASE` statement in `AMBP/r18/openspec/changes/build-aes/proposal.md:8` is fixed in the root tree, packaged `plugin-dist` runtime copy, and release ZIP. Current status documents consistently record the Owner grant and local released status while pointing main/publication state to the pre-publication readback file; they do not claim the main merge or GitHub publication is already complete.

Pre-reseal delivery, full-scope, delivery-manifest, and remote-readback evidence remain stale by design and must be refreshed after this ACCEPT and reseal/publication. This is evidence-only for the subject digest and is not a blocking defect.

## 1. Identity, main-r2 integration, and immutable pins

Identity was recomputed in the AES worktree with `python -B -X utf8` using `full_scope._subject_from_root`, `full_scope.scope_digest`, and `full_scope.oracle_digest`.

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` | `d15bf2b3a6d85589541d4a96d058d3d9f23f477dcd781d6308869e58059b3d94` | same | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` (SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` (`AMBP/full_scope/oracle-lock.json`) | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |
| `AMBP/acceptance/cases.tsv` SHA-256 | `f0121e590dbea4403ae28a63d9b5e356910b33eeae1713e9b39239fbbd09ff3f` | pinned | MATCH |

Main-r2 integration:

- `origin/main` is `e1b0f5642c3e38be654b698c833f970c558f44f8`; `git merge-base --is-ancestor origin/main HEAD` exited 0.
- Merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca0beae47155845092a812b7eff28863742` and `e1b0f5642c3e38be654b698c833f970c558f44f8`.
- `git diff --quiet origin/main..HEAD -- src/aes/binding_v1.py src/aes/trust_anchors.py tests/test_anchor_shipped_bytes_lf.py tests/test_binding_ckrs_archive_pin.py evidence/loop1-lf-fix-2026-12-24` exited 0. The main fix paths are byte-identical, and `evidence/loop1-lf-fix-2026-12-24` contains 108 files.

Immutable tree pins and mirrors, recomputed with `validate_r17._tree_digest`:

| Tree | Tree digest | Files | Mirror/pin result |
|---|---|---|---|
| `AMBP/r14` | `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` | 34 | matches `R14_TREE_DIGEST`, root mirror, and r18 mirror |
| `AMBP/r16` | `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` | 84 | matches `R16_TREE_DIGEST`, root mirror, and r18 mirror |
| `AMBP/r17` | `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` | 102 | matches root mirror and r18 mirror |
| `AMBP/r18` | `e8bd208cce6f471a7920a1ad044900302670b9b3f8b6f3bc16d3625dce5322b0` | 110 | matches root `AMBP/MIRROR-SYNC.json` |

- `intent_audit_v1.validate_mirror_sync(root)` returned `ok=true`, `errors=[]`.
- `AMBP/MIRROR-SYNC.json` and `AMBP/r18/MIRROR-SYNC.json` include the r14/r16/r17 tree digests and r18 sources SHA-256 `683a94ef522cdddad8ea9a6b4e1bbd3fb13fe960b2b3b6993fb8da2e3b693c64`; mirror pair hashes recompute equal.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is 2,379 bytes with SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e`, matching the r14/r16/r18 baseline manifests. Its Git blob is `9985f465e9afb316fe000a9c75236a54dc63a499`, unchanged from prior baseline commit `b20b3f5`.
- `AMBP/r16/validation/validate_r16.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `3867218c544938d3c57439855d3c694d4743f624a85332abfc2f89ce8425eb92`.
- `AMBP/r17/validation/validate_r17.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `ce7c7dfeebc20474588de67decae897b878760424b73e88e354887d084baf91e`.

## 2. r18 scope, bundle, receipts, and release metadata

- `AMBP/r18/sources.json` has 159 requirements, 238 DAG tasks, 315 acceptance cases; `cases.tsv` has 315/315 `PASS_TESTED`, including all 78 product ACs `AC-AES-229..306`.
- `r18_closure.release_status`, `r18_construction_policy.release_status`, and `r18_release_policy.decision` are `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; `release_grant=GRANTED`, `main_use=true`, `release_tag=v1.1.0`.
- `paases_bridge.verify_bundle(AMBP/r18/bundle)` returned `ok=true`, 6 files; bundle digest `d7f53764dfd9848b7dda2805accdc26042caf4f78370a4ad073e2d14e0b7f8cc`; content digest `c607b5f7c755cb7f6d07f6c19d60a84e46e985739859e9a1a4863e61c1863b69`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json` and `CR-CLOSURE-RECEIPTS.json` are `ok=true`, bind r18 sources SHA-256 `683a94ef...`, release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, tag `v1.1.0`; 29 CRs are closed (26 r16 + 3 r17). Closure receipt bundle digests match the verified bundle.
- r18 full-scope contract/oracle validate with no errors: scope `859250bff51a743a55b00b5f5c3e612fc9b81cd9aca56a364fc73ab0233a1bfd`, oracle `60fc86eaf25b0fd340acdc8c5631e41aca2c88c3845acd0384702c09f88b5b6f`, 29 outcomes / 87 cases. Root `AMBP/full_scope` scope/oracle also validate with pinned digests `d899f2b8...` / `5acaa1a9...`.
- `evidence/r18/release-grant.json`: `status=GRANTED`, `authority=OWNER`, `release_allowed=true`, grant id `OWNER-R18-RELEASE-2026-12-25`, tag `v1.1.0`; authorization doc SHA-256 `2628aa336f028617883d434968f2c01fd807363e55be69912fcf4dbc455353c1` matches `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md`.
- `core/release-pin.json` pins SHA-256 `a2a6b0f90e0a31a3e81c3dc16070785d9040c80e5afd3fddd2c105b24d15d1e1`, 4,413,879 bytes, 565 files, matching `release/aes-1.1.0-plugin.zip`.
- `plugin-dist/aes` has 565 files; the release ZIP has 565 members; comparison found 0 missing, 0 extra, 0 byte mismatches. No `release-pin.json` or `ledger-pin.json` exists in `plugin-dist/aes` or the ZIP.
- All four `gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` entries match their local files; the upgrade-bundle AES ZIP is byte-identical to `release/aes-1.1.0-plugin.zip`.
- `core/AES.lock.json` records formal release `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, main-use promotion, tag `v1.1.0`, `TEST_ENV_ONLY`, `host_authenticity_verified=false`. Profile metadata carries the same release status and tag.

## 3. Status honesty

- `AMBP/r18/openspec/changes/build-aes/proposal.md:8` now states: `Preserves 156/235/306 baseline counts; r18 closes the 78 product ACs and 26 CRs with owner-repo receipts; Owner release grant 2026-12-25 is recorded for main-use / v1.1.0 publication (TEST_ENV_ONLY; readback in evidence/r18/remote/readback.json).`
- The packaged copy `plugin-dist/aes/runtime/AMBP/r18/openspec/changes/build-aes/proposal.md:8` and the ZIP copy match the corrected line. No stale r18 `HOLD_NO_RELEASE` assertion remains in the proposal.
- Read in full: `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RELEASE-v1.1.0.md`, r18 README/GOAL/IMPLEMENTATION-ENTRY/MASTER-BLUEPRINT, r18 blueprint/bundle packs, r18 OpenSpec proposal/design/tasks/spec, closure/governance docs, and delivery/readback summaries. Current status statements point to `evidence/r18/remote/readback.json`; they do not assert that the final main merge or GitHub release/readback has already completed.
- `python -B scripts/verify_release_readback.py --root . --readback evidence\r18\remote\readback.json` exited 0 with `ok=true`, `errors=[]`, receipt digest `c568e0934cfc4e32f442e01349be4a804038a4dbb92eb0da1c78fc8d6d3534b5`. The embedded readback is explicitly pre-publication/pre-grant: `status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `main_untouched=true`, captured head `2c22de06ff4ab741f8e405ab59536336845ddc61`.
- Exact scan of the 14 current-doc files used by `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (README, AGENTS, RELEASE-v1.0.0, AMBP root GOAL/README/MASTER-BLUEPRINT, profile, r14 toolchain, `evidence/r12/capability-routing-decisions.json`, and AMBP/r10 files) found 0 whole-word matches for `CANDIDATE`, `UNVERIFIED`, `PLANNED`, or `HOLD`.
- Historical r16/r17 requirement, task, acceptance, authorization, and research-run records containing `HOLD`, `PLANNED`, or `CANDIDATE` remain explicitly historical baseline/superseded records, not current r18 status statements.

## 4. Release gate

Command executed from the clean AES worktree:

```powershell
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
```

Result: exit 0; `ok=true`; `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`; `published=true`; `errors=[]`; `claim_ceiling=TEST_ENV_ONLY`; `host_authenticity_verified=false`; receipt digest `09f7ba9b258afa3046c689453063eabe6089489fc8e52e3a19b3722100b11135`. AES, PA-ASES, and CKRS component roots and git worktrees reported clean. The gate's `published=true` field is its local granted-release decision output; remote publication remains false in the explicit pre-publication readback.

## 5. Tests and evidence

The Windows sandbox default TEMP path caused unrelated overlong-path failures on the first invocation; tracked test-rewritten evidence was restored and the suites were rerun with `TEMP/TMP` directed to a short temporary path outside the three worktrees (removed afterward), keeping the exact requested commands.

- `python -B -m pytest v1/tests -q --tb=line`: 250 collected; 248 passed, 2 failed — exactly the declared pre-reseal failures:
  - `v1/tests/test_req_130_negative.py::test_req_130_negative` — `REVIEW_SUBJECT_MISMATCH`
  - `v1/tests/test_req_130_positive.py::test_req_130_positive` — `REVIEW_SUBJECT_MISMATCH`
- `python -B -m pytest tests -q --tb=line`: 300 collected; 287 passed, 2 skipped, 11 failed — exactly the declared pre-reseal/stale-anchor and Windows ACL failures:
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (stale FSOC anchor, not forbidden-token drift)
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
  - `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
  - `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
  - `tests/test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper`
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` — known Windows ACL `AES_VERIFY_GRANT_UNTRUSTED`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` — known Windows ACL `AES_VERIFY_GRANT_UNTRUSTED`
- All other tests passed, including main split-LF/archive tests (`test_anchor_shipped_bytes_lf.py`, `test_binding_ckrs_archive_pin.py`), `test_req_142_positive/negative`, `test_ambp_r16_final_audit`, r16/r17 upgrade/validation, `test_req_109_positive`, and profile/lock/version tests. A separate targeted invocation of those named tests exited 0.
- Test-rewritten tracked evidence (`evidence/v1/audits` and `evidence/v1/checker-negative-tests.json`) was restored with `git checkout -- evidence/v1/audits evidence/v1/checker-negative-tests.json`; all three worktrees were clean after testing.

Targeted child suites:

- PA-ASES targeted suite (10 files: `test_intent_anchor_v1.py`, `test_intent_projection_v1.py`, `test_intent_delta_v1.py`, `test_intent_compatibility_v1.py`, `test_compile_v1.py`, `test_v1_cli_consumption.py`, `test_v1_import_graph.py`, `test_plugin_runtime_packaging.py`, `test_plugin_reproducibility.py`, `test_build_plugin_receipt.py`): **25 passed**, exit 0.
- CKRS `plugin-dist\ckrs\tests` plus `tests\integration\test_release_identity.py`: **75 passed** (72 plugin + 3 release identity), exit 0, 57.11s.

## 6. Axes

- `identity_and_digests`: PASS
- `full_scope`: PASS
- `intent_fidelity`: PASS
- `owner_boundaries`: PASS
- `tests_and_evidence`: PASS
- `status_honesty`: PASS

## 7. Advisories (non-blocking)

- **A-01:** Pre-reseal evidence remains stale by design until post-ACCEPT reseal/publication: `DELIVERY-MANIFEST.json` still records 118/2,671 file hash/byte mismatches against the current tree (including the corrected proposal, mirrors, release ZIP/pin, docs, and receipts); `evidence/r18/final-acceptance/summary.json` and `evidence/r14/full-scope/binding.json` bind the older `d1c4...` subject; `evidence/r18/delivery/lkg.json`, `reinstall-readback.json`, and `delivery/release-gate.json` retain the old candidate ZIP SHA `78d8...` and `HOLD_NO_RELEASE`; `evidence/r18/remote/readback.json` remains the pre-publication/pre-grant capture with old head `2c22de06...` and `published=false`. Rebuild/seal these receipts, the manifest, full-scope ledger/anchor/review, and remote readback after this ACCEPT and publication/merge. These are evidence-only updates and do not change the observed subject digest.
- **A-02:** `README.md`, `RELEASE-v1.1.0.md`, and `CLOSEOUT.md` describe the intended post-reseal state (fresh reviewer ACCEPT, final green counts excluding known Windows ACL limitations, and verified manifest/receipts) while the sealed `evidence/v1/review/review.json` still identifies the prior subject/review and the pre-reseal suites show the declared expected failures. Synchronize sealed review/acceptance/audit/manifest evidence and documentation claims after reseal before final publication.

## Final determination

**ACCEPT** with **0 blocking findings** and **2 advisories**. The corrected r18 proposal and packaged/ZIP copy resolve the last blocking status-honesty defect; independent identity, scope, integrity, Owner-grant, release-gate, status, and child-suite verification pass under the stated pre-reseal/pre-publication boundary.
