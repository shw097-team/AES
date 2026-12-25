# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Promotion

- Reviewer context: `fresh-fsar-reviewer-r18-08` (fresh context, read-only, no repairs)
- Maker context: `main-aes-v1`
- Review date: 2026-12-25
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`
- AES HEAD: `641afaf4f85cfcaa31f1494b7834f7f711aeb9ef` (`ambp-r17-impl-20261225`), clean at start and end
- PA-ASES worktree HEAD: `690cf85112939ffa497c9a0481d1ad0d393e4ad3`, clean
- CKRS worktree HEAD: `d67f21476e5c14e0ef04847e1c6074e135581f5e`, clean
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**REJECT — 1 blocking finding.** Candidate identity, main-r2 integration, immutable r14/r16/r17 preservation, r18 tree/mirror integrity, release metadata, plugin-dist/ZIP byte parity, Owner grant, release-gate command, declared pre-reseal test expectations, and PA/CKRS suites all verify. The five core status documents and the r18 README/GOAL/MASTER-BLUEPRINT/blueprint/bundle closure notes correctly record the Owner grant and point main/publication state to `evidence/r18/remote/readback.json`.

However, a current r18 OpenSpec document still asserts the stale no-release status: `AMBP/r18/openspec/changes/build-aes/proposal.md:8` says r18 closes its ACs/CRs with `(TEST_ENV_ONLY, HOLD_NO_RELEASE)`. The same stale assertion is packaged at `plugin-dist/aes/runtime/AMBP/r18/openspec/changes/build-aes/proposal.md:8`. This contradicts the granted/released r18 status in sources, receipts, profile, lock, grant, release pin, and the surrounding docs. See B-01.

## 1. Identity and integrity

Identity was recomputed from the worktree with `python -B -X utf8` using `full_scope._subject_from_root`, `full_scope.scope_digest`, and `full_scope.oracle_digest`.

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` | `b6f3dca3579b26b9ccdeff4e02241dac66992ea3a65523b59eaf129d3e5a31c4` | same | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` (SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |
| `AMBP/acceptance/cases.tsv` SHA-256 | `f0121e590dbea4403ae28a63d9b5e356910b33eeae1713e9b39239fbbd09ff3f` | pinned | MATCH |

Main-r2 integration and immutable trees/mirrors:

- `origin/main` is `e1b0f5642c3e38be654b698c833f970c558f44f8`; `git merge-base --is-ancestor origin/main HEAD` exited 0.
- Merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca0...` and `e1b0f564...`.
- `git diff --quiet origin/main..HEAD -- src/aes/binding_v1.py src/aes/trust_anchors.py tests/test_anchor_shipped_bytes_lf.py tests/test_binding_ckrs_archive_pin.py evidence/loop1-lf-fix-2026-12-24` exited 0; the main fix paths are byte-identical, and `evidence/loop1-lf-fix-2026-12-24` contains 108 files.
- Recomputed `validate_r17._tree_digest` values and file counts:

| Tree | Tree digest | Files | Mirror/constant result |
|---|---|---|---|
| `AMBP/r14` | `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` | 34 | matches `validate_r17.R14_TREE_DIGEST` and mirrors |
| `AMBP/r16` | `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` | 84 | matches `validate_r17.R16_TREE_DIGEST` and mirrors |
| `AMBP/r17` | `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` | 102 | matches root/r18 mirrors |
| `AMBP/r18` | `35e6c1c7940b2ca58eac24508939e38e627d6a2bd6c9c43418567bda4bba5968` | 110 | matches root `AMBP/MIRROR-SYNC.json` |

- `AMBP/MIRROR-SYNC.json` and `AMBP/r18/MIRROR-SYNC.json` pin the above r14/r16/r17 trees and r18 sources SHA-256 `683a94ef522cdddad8ea9a6b4e1bbd3fb13fe960b2b3b6993fb8da2e3b693c64`, equal to actual `AMBP/r18/sources.json`; all mirror pairs recompute equal.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is 2,379 bytes with SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e`, matching `AMBP/r18/evidence/R14-BASELINE-MANIFEST.json`.
- `AMBP/r16/validation/validate_r16.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `3867218c544938d3c57439855d3c694d4743f624a85332abfc2f89ce8425eb92`.
- `AMBP/r17/validation/validate_r17.py --root . --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `ce7c7dfeebc20474588de67decae897b878760424b73e88e354887d084baf91e`.

Release metadata, bundle, receipts, and artifacts:

- `AMBP/r18/sources.json`: 159 requirements / 238 DAG / 315 acceptance cases; case statuses are 315 `PASS_TESTED`. `r18_closure.release_status`, `r18_construction_policy.release_status`, and `r18_release_policy.decision` are all `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; `release_grant=GRANTED`, `main_use=true`, `release_tag=v1.1.0`.
- `paases_bridge.verify_bundle(AMBP/r18/bundle)` returned `ok=true`, 6 files; bundle digest `d7f53764dfd9848b7dda2805accdc26042caf4f78370a4ad073e2d14e0b7f8cc`, content digest `c607b5f7c755cb7f6d07f6c19d60a84e46e985739859e9a1a4863e61c1863b69`.
- `R18-CLOSURE-RECEIPT.json` and `CR-CLOSURE-RECEIPTS.json` are `ok=true`, bind r18 sources SHA-256 `683a94...`, release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, tag `v1.1.0`; receipt bundle digests match the verified bundle; 29 CRs are listed closed (26 r16 + 3 r17).
- `core/release-pin.json` sha256 `78a7bd1d6839a43e3e22d90e24b6f1f97414c351dee73a22e3dbf3836d0d1a11`, bytes `4,413,823`, file count `565`, matching `release/aes-1.1.0-plugin.zip` and `gpt-upgrade-2026-12-24-v110/aes-1.1.0-plugin.zip`.
- `plugin-dist/aes` has 565 files; ZIP has 565 members; comparison found 0 missing, 0 extra, 0 byte mismatches. No `release-pin.json` or `ledger-pin.json` exists in `plugin-dist/aes` or the ZIP.
- All four `gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` entries recompute successfully.
- `evidence/r18/release-grant.json`: `status=GRANTED`, `authority=OWNER`, `release_allowed=true`, tag `v1.1.0`; authorization doc SHA-256 `2628aa336f028617883d434968f2c01fd807363e55be69912fcf4dbc455353c1` matches `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md`.
- `core/profiles/aes-joint.json`: product version `1.1.0`, AMBP r18, release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; `core/AES.lock.json` carries the same release status, `release_notes=RELEASE-v1.1.0.md`, granted owner decision, and `main_promotion` tag `v1.1.0` with `TEST_ENV_ONLY` / `host_authenticity_verified=false`.

## 2. Status honesty and forbidden-token scan

Read in full: `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RELEASE-v1.1.0.md`, `AMBP/r18/GOAL.md`, `AMBP/r18/MASTER-BLUEPRINT.md`, `AMBP/r18/README.md`, `AMBP/r18/IMPLEMENTATION-ENTRY.md`, the four r18 blueprint documents, r18 bundle packs/bundle metadata, and r18 OpenSpec proposal/design/tasks/spec.

- The five core docs and r18 README/GOAL/MASTER-BLUEPRINT now state that the Owner release grant is recorded and point main/publication state to `evidence/r18/remote/readback.json`. They no longer claim main is merged, the release is published, or remote readback is completed.
- `python -B scripts\verify_release_readback.py --root . --readback evidence\r18\remote\readback.json` exited 0 with `ok=true`, `errors=[]`, receipt digest `e46f4a74c78e41cdd1b12ffaabadf547596b3ef281a8fcfc29c223e34298e370`; the embedded readback is explicitly pre-publication: `status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `main_untouched=true`, old captured head `2c22de06...`.
- Exact scan of the 14 current-doc files used by `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (README, AGENTS, RELEASE-v1.0.0, AMBP root GOAL/README/MASTER-BLUEPRINT, profile, r14 toolchain, `evidence/r12/capability-routing-decisions.json`, and AMBP/r10 files) found 0 whole-word matches for `CANDIDATE`, `UNVERIFIED`, `PLANNED`, or `HOLD`. The `test_r10_dop_and_no_hold` failure is due to the stale pre-reseal FSOC anchor (loop status rc=1), not a forbidden token.
- Historical r16 research-run records under `AMBP/r18/evidence/research-run/` and `bundle/discovery.json` contain historical `PLANNED`/`UNVERIFIED_LEGACY` and r16 "not merged" provenance. They are explicitly historical/archived provenance, not current r18 status statements.

### Blocking status-honesty finding

- **B-01 — Stale current `HOLD_NO_RELEASE` status in r18 OpenSpec and packaged runtime.** `AMBP/r18/openspec/changes/build-aes/proposal.md:8` states: `Preserves 156/235/306 baseline counts; r18 closes the 78 product ACs and 26 CRs with owner-repo receipts (TEST_ENV_ONLY, HOLD_NO_RELEASE).` This explicitly describes r18 and is not covered by the file's historical r15/r16/r17 baseline note. The same line exists at `plugin-dist/aes/runtime/AMBP/r18/openspec/changes/build-aes/proposal.md:8` and therefore in the release ZIP. It contradicts the current `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY` status and recorded `GRANTED` Owner release grant in `sources.json`, closure receipts, profile/lock, release-pin, and the core docs. Replace the stale hold wording with the released/granted status or a grant-recorded statement pointing to `evidence/r18/remote/readback.json`, then update the packaged copy, r18 tree/mirrors, release ZIP/pin/SHA256SUMS, and reseal evidence; this is a subject change requiring re-review.

## 3. Release gate

Command executed from the clean AES worktree:

```powershell
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
```

Result: exit 0; `ok=true`; `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`; `published=true`; `errors=[]`; `claim_ceiling=TEST_ENV_ONLY`; `host_authenticity_verified=false`; receipt digest `df46fa21e233c98a33171a58a42f63234f0472b9e47873950145b90c46f19a79`. AES, PA-ASES, and CKRS component roots and git worktrees reported clean.

## 4. Tests and evidence

The Windows sandbox TEMP path caused unrelated overlong-path failures on the first run; test-rewritten tracked evidence was restored and the suites were rerun outside that TEMP-path constraint with a clean worktree.

- `python -B -m pytest v1/tests -q --tb=line`: 250 collected, 248 passed, 2 failed — exactly the declared pre-reseal failures:
  - `v1/tests/test_req_130_negative.py::test_req_130_negative` — `REVIEW_SUBJECT_MISMATCH`
  - `v1/tests/test_req_130_positive.py::test_req_130_positive` — `REVIEW_SUBJECT_MISMATCH`
- `python -B -m pytest tests -q --tb=line`: 300 collected, 287 passed, 2 skipped, 11 failed — exactly the declared pre-reseal/stale-anchor and Windows ACL set:
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold`
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
  - `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
  - `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
  - `tests/test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper`
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` — known Windows ACL `AES_VERIFY_GRANT_UNTRUSTED`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` — known Windows ACL `AES_VERIFY_GRANT_UNTRUSTED`
- All other tests passed, including main's split-LF/archive tests, `test_req_142` positive/negative, `test_ambp_r16_final_audit`, r16/r17 upgrade/validation, `test_req_109_positive`, and profile/lock/version tests.
- Test-rewritten tracked evidence (`evidence/v1/audits` and `evidence/v1/checker-negative-tests.json`) was restored with `git checkout -- evidence/v1/audits evidence/v1/checker-negative-tests.json`; the AES worktree was clean afterward.

PA-ASES targeted suite (10 files: intent anchor/projection/delta/compatibility, compile_v1, v1_cli_consumption, v1_import_graph, plugin_runtime_packaging, plugin_reproducibility, build_plugin_receipt): **25 passed**, exit 0.

CKRS suites:
- `tests/integration/test_plugin_self_sufficiency.py` + `tests/integration/test_release_identity.py`: **6 passed**, exit 0.
- `plugin-dist/ckrs/tests`: **72 passed**, exit 0.

## 5. Axes

- `identity_and_digests`: PASS
- `full_scope`: PASS
- `intent_fidelity`: PASS
- `owner_boundaries`: PASS
- `tests_and_evidence`: PASS
- `status_honesty`: FAIL

## 6. Advisories (non-blocking)

- **A-01:** Pre-reseal evidence and remote readback remain stale by design until post-ACCEPT reseal/publication: `evidence/r18/final-acceptance/summary.json` binds an older subject, delivery/LKG/reinstall receipts retain old candidate data, `evidence/r14/full-scope/binding.json` binds an older subject, and `evidence/r18/remote/readback.json` is pre-publication with old captured head `2c22de06...` and a note saying no release grant. Refresh these after ACCEPT/reseal/publication. This does not affect the observed candidate identity if only evidence is updated.
- **A-02:** `README.md`, `RELEASE-v1.1.0.md`, and `CLOSEOUT.md` describe the intended post-reseal state (fresh reviewer ACCEPT and final all-green counts other than known Windows ACL limitations), while the sealed review currently predates this review and the pre-reseal suites show the declared expected failures. Ensure post-reseal review/test status remains synchronized with the sealed evidence before publication.

## Final determination

**REJECT** with **1 blocking finding (B-01)**. Mechanical identity, scope, integrity, release-gate, test-expectation, PA/CKRS, and Owner-boundary checks pass, but the stale current `HOLD_NO_RELEASE` statement in r18 OpenSpec and its packaged runtime copy must be corrected and re-reviewed/resealed before ACCEPT/publication.