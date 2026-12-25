# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Promotion

- Reviewer context: `fresh-fsar-reviewer-r18-10` (new context, read-only; only the two review artifacts were written)
- Maker context: `main-aes-v1`
- Review date: 2026-12-25 (UTC)
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`
- AES HEAD: `fa141c15826f096e09d7de027ff298acd3887d75` (`ambp-r17-impl-20261225`)
- PA-ASES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-PA-ASES`, HEAD `690cf85112939ffa497c9a0481d1ad0d393e4ad3`
- CKRS worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES-CKRS`, HEAD `d67f21476e5c14e0ef04847e1c6074e135581f5e`
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**ACCEPT — 0 blocking findings, 2 advisories.**

The candidate subject, plan, oracle, main-r2 integration, immutable r14/r16/r17/r18 tree pins, r18 closure/bundle/CR receipts, Owner release grants, release ZIP/plugin-dist parity, documented local commands, release gate, and required test suites all verify for subject `706717c15af13bae6c9be3c3da76b5c20b552f92b8907f8e00ab15397980c01c`. No current-status HOLD/candidate or false pre-publication merged/published claim was found in the reviewed current documents.

The only remaining stale bindings are pre-reseal evidence that by instruction must be refreshed after this ACCEPT, reseal, merge, and actual publication (it is evidence-only and does not change the subject digest). The two documented test-suite red sets are exactly the declared pre-reseal/stale-anchor failures and the two known Windows sandbox ACL failures.

## 1. Identity, main-r2 integration, and immutable pins

Identity was recomputed from the AES worktree with `python -B -X utf8` using `aes.full_scope._subject_from_root`, `scope_digest`, and `oracle_digest`.

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` | `706717c15af13bae6c9be3c3da76b5c20b552f92b8907f8e00ab15397980c01c` | same | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` (SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` (`full_scope.oracle_digest(AMBP/full_scope/oracle-lock.json)`) | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| `scope_digest` (`AMBP/full_scope/scope.json`) | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |

Main-r2 integration:

- `origin/main` is `e1b0f5642c3e38be654b698c833f970c558f44f8`; `git merge-base --is-ancestor origin/main HEAD` exited 0.
- Merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca0beae47155845092a812b7eff28863742` and `e1b0f5642c3e38be654b698c833f970c558f44f8`.
- `git diff --quiet origin/main..HEAD -- src/aes/binding_v1.py src/aes/trust_anchors.py tests/test_anchor_shipped_bytes_lf.py tests/test_binding_ckrs_archive_pin.py evidence/loop1-lf-fix-2026-12-24` exited 0; `evidence/loop1-lf-fix-2026-12-24` contains 108 files.

Immutable tree pins and mirrors, recomputed with `validate_r17._tree_digest`:

| Tree | Tree digest | Files | Mirror/pin result |
|---|---|---|---|
| `AMBP/r14` | `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` | 34 | matches `R14_TREE_DIGEST`, root mirror, and r18 mirror |
| `AMBP/r16` | `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` | 84 | matches `R16_TREE_DIGEST`, root mirror, and r18 mirror |
| `AMBP/r17` | `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` | 102 | matches root mirror and r18 mirror |
| `AMBP/r18` | `e8bd208cce6f471a7920a1ad044900302670b9b3f8b6f3bc16d3625dce5322b0` | 110 | matches root `AMBP/MIRROR-SYNC.json` |

- `intent_audit_v1.validate_mirror_sync(root)` returned `ok=true`, `errors=[]`.
- `AMBP/MIRROR-SYNC.json` and `AMBP/r18/MIRROR-SYNC.json` include the r14/r16/r17 tree digests and r18 sources SHA-256 `683a94ef522cdddad8ea9a6b4e1bbd3fb13fe960b2b3b6993fb8da2e3b693c64`; all mirror pairs report `equal=true`.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is 2,379 bytes with SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e` (historical pinned bytes preserved).
- `python -B AMBP\r16\validation\validate_r16.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `3867218c544938d3c57439855d3c694d4743f624a85332abfc2f89ce8425eb92`.
- `python -B AMBP\r17\validation\validate_r17.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `ce7c7dfeebc20474588de67decae897b878760424b73e88e354887d084baf91e`.

## 2. r18 scope, bundle, receipts, Owner grant, and release artifacts

- `AMBP/r18/sources.json` has 159 requirements, 238 DAG tasks, and 315 acceptance cases; `AMBP/r18/acceptance/cases.tsv` has 315/315 `PASS_TESTED`, including all 78 product ACs `AC-AES-229..306` `PASS_TESTED`.
- `paases_bridge.verify_bundle(AMBP/r18/bundle)` returned `ok=true`, 6 files, bundle digest `d7f53764dfd9848b7dda2805accdc26042caf4f78370a4ad073e2d14e0b7f8cc`, content digest `c607b5f7c755cb7f6d07f6c19d60a84e46e985739859e9a1a4863e61c1863b69`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json` and `CR-CLOSURE-RECEIPTS.json` are `ok=true`; release status is `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, release tag `v1.1.0`, r18 sources SHA-256 `683a94ef...`, closure bundle digests match the verified bundle, and 29 CRs are closed (26 r16 + 3 r17).
- r18 full-scope contract/oracle validate with no errors: scope digest `859250bff51a743a55b00b5f5c3e612fc9b81cd9aca56a364fc73ab0233a1bfd`, oracle digest `60fc86eaf25b0fd340acdc8c5631e41aca2c88c3845acd0384702c09f88b5b6f`, 29 committed outcomes / 87 oracle cases. Root full-scope contract/oracle also validate with no errors (`d899f2b8...` / `5acaa1a9...`).
- `evidence/r18/release-grant.json` has `status=GRANTED`, `authority=OWNER`, `release_allowed=true`, grant id `OWNER-R18-RELEASE-2026-12-25`, tag `v1.1.0`; `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md` SHA-256 is `2628aa336f028617883d434968f2c01fd807363e55be69912fcf4dbc455353c1`, matching the grant record.
- `core/release-pin.json` pins SHA-256 `a2a6b0f90e0a31a3e81c3dc16070785d9040c80e5afd3fddd2c105b24d15d1e1`, 4,413,879 bytes, 565 files, matching `release/aes-1.1.0-plugin.zip` exactly.
- `plugin-dist/aes` has 565 files; the release ZIP has 565 members; comparison found 0 missing, 0 extra, 0 byte mismatches. No `release-pin.json` or `ledger-pin.json` exists inside `plugin-dist/aes` or the ZIP. All four `gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` entries match their files, and the upgrade-bundle AES ZIP is byte-identical to `release/aes-1.1.0-plugin.zip`.
- `core/AES.lock.json` and `core/profiles/aes-joint.json` record release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, tag `v1.1.0`, `TEST_ENV_ONLY`, and `host_authenticity_verified=false`.

## 3. Docs/status honesty and executable commands

- The corrected line in `AMBP/r18/openspec/changes/build-aes/proposal.md:8` is present in root, `plugin-dist/aes/runtime/AMBP/...`, and the release ZIP, with no stale r18 `HOLD_NO_RELEASE` assertion.
- Reviewed current status documents `README.md`, `AGENTS.md`, `HANDOFF.md`, `CLOSEOUT.md`, `RELEASE-v1.1.0.md`, and r18 README/GOAL/IMPLEMENTATION-ENTRY/MASTER-BLUEPRINT plus the r18 OpenSpec proposal/design/tasks and governance/receipts. They point main/publication state to `evidence/r18/remote/readback.json` and do not claim the final main merge or GitHub publication is already complete.
- Exact scan of the 14 files used by `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` for whole-word `CANDIDATE`, `UNVERIFIED`, `PLANNED`, or `HOLD` found 0 matches.
- The documented PowerShell environment and commands were executed from the AES repo root and also from the documented canonical path `C:\Projects\Agent_Workspace\AES_Workspace\AES`, with `$env:PYTHONPATH="$PWD\src"`:
  - `python -B -m aes version` exited 0 with `ok=true`, product `AES`, version `1.1.0`, AMBP revision `2026.12.25-r18-fullstack-construction-closure`.
  - `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` exited 0 with `ok=true`; profile/version, CKRS tree binding, and `v1_live_bindings` were `ok=true`.
  - `python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release` exited 0.
  - `python -B scripts\verify_release_readback.py --root . --readback evidence\r18\remote\readback.json` exited 0 with `ok=true`, `errors=[]`, receipt digest `c568e0934cfc4e32f442e01349be4a804038a4dbb92eb0da1c78fc8d6d3534b5`.

## 4. Release gate and pre-publication readback

Command executed from the clean AES worktree:

```powershell
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
```

Result: exit 0; `ok=true`; `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`; `published=true`; `errors=[]`; `claim_ceiling=TEST_ENV_ONLY`; `host_authenticity_verified=false`; current receipt digest `7476ccddf80260069651ae28107badb02964bcc7b01982f957189c76578d8b8c`. AES, PA-ASES, and CKRS roots/worktrees reported clean.

The embedded readback in `evidence/r18/remote/readback.json` remains explicitly pre-publication/pre-grant by design: `status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `main_untouched=true`, local/remote head `2c22de06ff4ab741f8e405ab59536336845ddc61`, tree match true. It is not presented as already published; the verifier reports `release_status=RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY` from the current release metadata and keeps the readback itself pre-publication.

## 5. Tests and evidence

Test commands were run from the AES worktree with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=$PWD\src`, and `TEMP`/`TMP` directed to a short temporary directory outside the three worktrees (removed afterward) to avoid the known Windows sandbox path-length issue.

- `python -B -m pytest v1/tests -q --tb=line`: exit 1; 250 collected, 248 passed, 2 failed. The only failures were the declared pre-reseal review-subject failures:
  - `v1/tests/test_req_130_negative.py::test_req_130_negative` (`REVIEW_SUBJECT_MISMATCH`)
  - `v1/tests/test_req_130_positive.py::test_req_130_positive` (`REVIEW_SUBJECT_MISMATCH`)
- `python -B -m pytest tests -q --tb=line`: exit 1; 300 collected, 288 passed, 2 skipped, 10 failed. All failures were the declared stale-evidence/ACL set:
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (stale FSOC/anchor subject mismatch, not forbidden-token drift)
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
  - `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
  - `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` (known Windows sandbox ACL `AES_VERIFY_GRANT_UNTRUSTED`)
  - `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` (known Windows sandbox ACL `AES_VERIFY_GRANT_UNTRUSTED`)
- Everything else passed, including the main-r2 split-LF/archive tests (`test_anchor_shipped_bytes_lf.py`, `test_binding_ckrs_archive_pin.py`), `test_req_142` positive/negative, `test_ambp_r16_final_audit`, r16/r17 upgrade/validation tests, `test_req_109_positive`, and profile/lock/version tests.
- Test-rewritten tracked evidence (`evidence/v1/audits` and `evidence/v1/checker-negative-tests.json`) was restored with `git checkout -- evidence/v1/audits evidence/v1/checker-negative-tests.json`; all three worktrees were clean afterward (apart from the two review artifacts written by this review).

Targeted child suites:

- PA-ASES targeted suite (`test_intent_anchor_v1.py`, `test_intent_projection_v1.py`, `test_intent_delta_v1.py`, `test_intent_compatibility_v1.py`, `test_compile_v1.py`, `test_v1_cli_consumption.py`, `test_v1_import_graph.py`, `test_plugin_runtime_packaging.py`, `test_plugin_reproducibility.py`, `test_build_plugin_receipt.py`): **25 passed**, exit 0.
- CKRS `plugin-dist\ckrs\tests` plus `tests\integration\test_release_identity.py`: **75 passed** (72 plugin + 3 release identity), exit 0, 53.38s.

## 6. Manifest and pre-reseal evidence observations (non-blocking)

- `DELIVERY-MANIFEST.json` contains 2,782 entries. Against the current tree it has 0 missing entries but 4 hash/byte mismatches: `README.md`, `AGENTS.md`, `HANDOFF.md`, and `CLOSEOUT.md`, exactly the four files changed by commit `fa141c1` after the manifest was generated. `evidence/v1/delivery/manifest-verify.json` still reports the prior manifest digest.
- `evidence/v1/review/review.json` and `evidence/r18/final-acceptance/summary.json` still bind the previous subject `d15bf2b3...`; final-acceptance also retains `release_status=HOLD_NO_RELEASE` while its `release_grant=GRANTED`, `release_gate_ok=true`, and `release_decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`.
- The stored `evidence/r18/delivery/release-gate.json` receipt binds an older installed-e2e summary SHA (`a75d7264...`) and receipt digest `09f7ba...`; the current gate output binds the current installed-e2e summary SHA `d59ac320...` and digest `7476ccdd...`.
- Remote readback remains the pre-publication/pre-grant capture (`2c22de06...`, `published=false`). These evidence-only items are to be refreshed after ACCEPT, reseal, merge, and actual publication; the subject digest is unaffected by those evidence updates.

## 7. Axes

- `identity_and_digests`: PASS
- `full_scope`: PASS
- `intent_fidelity`: PASS
- `owner_boundaries`: PASS
- `tests_and_evidence`: PASS
- `status_honesty`: PASS

## 8. Advisories (non-blocking)

- **A-01:** Refresh pre-reseal evidence after this ACCEPT and before final publication: reseal `evidence/v1/review`, `evidence/v1/audits`, full-scope ledger/binding/anchor/review, `DELIVERY-MANIFEST.json` (4 doc mismatches) and `evidence/v1/delivery/manifest-verify.json`, `evidence/r18/final-acceptance/summary.json` (old subject / HOLD status), `evidence/r18/delivery/release-gate.json` (stale installed-e2e SHA/receipt digest), and merged/main remote readback. These are evidence-only updates and do not change subject `706717c1...`.
- **A-02:** `README.md`, `RELEASE-v1.1.0.md`, and `CLOSEOUT.md` describe the intended post-reseal final counts (250 passed v1; 296 passed / 2 skipped tests with only 2 Windows ACL failures) while the current pre-reseal runs show the declared 2 v1 + 10 tests failures above. Sync the documentation/evidence state after reseal and before claiming final publication; do not present the pre-publication readback as already published.

## Final determination

**ACCEPT** with **0 blocking findings** and **2 advisories**. The candidate identity and all immutable pins/mirrors, r18 closure/receipts, Owner grant, release artifacts, documented local commands, release gate, required suites, and current status statements verify within the stated `TEST_ENV_ONLY` / pre-publication boundary. Refresh the explicitly pre-reseal evidence and remote readback after ACCEPT/reseal/publication as instructed.