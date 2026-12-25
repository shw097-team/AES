# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Promotion

- Reviewer context: `fresh-fsar-reviewer-r18-06` (fresh context, read-only, no repairs)
- Maker context: `main-aes-v1`
- Review date: 2026-12-25
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`
- AES HEAD: `fc221bceee407f727e09ef46fc3cba293a2e0046` (`ambp-r17-impl-20261225`), clean
- PA-ASES worktree HEAD: `690cf85112939ffa497c9a0481d1ad0d393e4ad3`, clean
- CKRS worktree HEAD: `d67f21476e5c14e0ef04847e1c6074e135581f5e`, clean
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**REJECT** — 4 blocking findings and 2 advisories. The candidate identity itself matches the requested digests and the r14/r16/r17/r18 mirror pins are coherent, but current documentation makes false published/main-merged claims before publication, current authoritative state metadata still contains stale `HOLD_NO_RELEASE` values, the documented release-gate command returns `BLOCK`, and one non-reseal-dependent legacy test fails.

## 1. Identity and candidate digests

Commands: `python -B -X utf8` with `sys.path.insert(0, 'src')`, `from aes import full_scope`, `full_scope._subject_from_root(Path.cwd())`; SHA-256 of `AMBP/sources.json`; `full_scope.oracle_digest()` on `AMBP/full_scope/oracle-lock.json`.

Observed:

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` | `d42c51bc343b0e1d900ad1e9475776f003b8d51d444afe626703b9eb462e6f1a` | `d42c51bc343b0e1d900ad1e9475776f003b8d51d444afe626703b9eb462e6f1a` | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` (`AMBP/sources.json` SHA-256) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` (`AMBP/full_scope/oracle-lock.json`) | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| scope digest (`AMBP/full_scope/scope.json`) | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |
| `AMBP/acceptance/cases.tsv` SHA-256 | `f0121e590dbea4403ae28a63d9b5e356910b33eeae1713e9b39239fbbd09ff3f` | pinned | MATCH |

## 2. Merge integrity (item 1)

Commands: `git rev-parse origin/main`, `git merge-base --is-ancestor origin/main HEAD`, `git diff --quiet origin/main..HEAD -- <main-fix paths>`, and `validate_r17._tree_digest()` on `AMBP/r14`, `AMBP/r16`, `AMBP/r17`, `AMBP/r18`.

Observed:

- `origin/main` is `e1b0f5642c3e38be654b698c833f970c558f44f8` (contains `bc10e00`/`e1b0f56`); it is an ancestor of HEAD. Merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca...` and `e1b0f56...`.
- `src/aes/binding_v1.py`, `src/aes/trust_anchors.py`, `tests/test_anchor_shipped_bytes_lf.py`, `tests/test_binding_ckrs_archive_pin.py`, and `evidence/loop1-lf-fix-2026-12-24/` are byte-identical between `origin/main` and HEAD (`git diff --quiet ...` exit 0). The main LF/archive fixes and tests are present (108 files under the loop1-lf-fix evidence dir).
- Tree digests: r14 `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` (34 files), matching `validate_r17.R14_TREE_DIGEST`; r16 `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` (84); r17 `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` (102); r18 `42f2d4a56ed4e0483d901d2e833173860df159057ea4e13b8005c7db4d15115b` (110).
- `AMBP/MIRROR-SYNC.json` and `AMBP/r18/MIRROR-SYNC.json` both pin r14/r16/r17 digests and r18 sources SHA-256 `e8ac87a72b17de340711701844f6e449eca3fd8fd14822abae3efb363f6ab848`; root manifest additionally pins r18 tree digest `42f2d4a5...`.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is 2379 bytes, SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e`, matching `AMBP/r18/evidence/R14-BASELINE-MANIFEST.json` entry. (It differs from current `origin/main` because main's later r14 file is not the pinned baseline; HEAD correctly preserves the pinned historical bytes.)

## 3. Release state and artifact coherence (item 2)

Commands: JSON inspection of profile/lock/release-pin/grant/closures/mirrors; SHA-256 and ZIP membership comparison; `scripts/release_gate_r16.py`; `scripts/verify_release_readback.py`.

Observed:

- PASS — `core/profiles/aes-joint.json`: `release_status` and `claim_status.formal_release` are both `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; version `1.1.0`, AMBP r18.
- PASS — `core/AES.lock.json`: `status`, `components.AES.release_status`, and `claim_boundaries.formal_release` are the required REL value; `host_authenticity_verified=false`.
- FAIL — `core/AES.lock.json` still has stale `owner_decision`: `Owner authorized full AMBP r17/r18 construction closure; local TEST_ENV_ONLY; no release grant; HOLD_NO_RELEASE; historical bytes immutable.` This directly contradicts the recorded Owner grant and REL status. See B-02.
- PASS — `core/release-pin.json`: version 1.1.0, bytes 4,413,221, SHA-256 `4c99a334e61b1b047680c8de4dcd89a5a981a99cd11075a61774fdb3488958c3`, matching `release/aes-1.1.0-plugin.zip` and `gpt-upgrade-2026-12-24-v110/aes-1.1.0-plugin.zip`; `SHA256SUMS.txt` matches.
- PASS — `plugin-dist/aes`: 565 files; ZIP contains 565 files under `aes/`; 0 missing, 0 extra, 0 byte mismatches; no `runtime/core/release-pin.json`, `core/release-pin.json`, `runtime/core/ledger-pin.json`, or `core/ledger-pin.json` present.
- PASS in part — `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json` and `CR-CLOSURE-RECEIPTS.json` have `release_status=RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, `ok=true`, matching r18 sources bundle/content digests (`26559ef6...` / `cb5ca538...`). r18 mirrors updated.
- FAIL — `AMBP/r18/sources.json` contains conflicting current release state: `r18_closure.release_status` is still `HOLD_NO_RELEASE` (lines 7432-7439), while `r18_construction_policy.release_status` is REL (lines 7441-7452). See B-02.
- PASS — Owner grant: `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md` exists (SHA-256 `2628aa33...`), matches `evidence/r18/release-grant.json.authorization_doc_sha256`; grant JSON has `status=GRANTED`, `authority=OWNER`, `release_allowed=true`.
- FAIL (current evidence/docs) — `evidence/r18/delivery/release-gate.json` records `decision=HOLD_NO_RELEASE`, `published=false`; `evidence/r18/final-acceptance/summary.json` records old subject `d1c4ad62...`, 721 files, `release_gate_ok=true` but `release_decision=HOLD_NO_RELEASE`, `release_status=HOLD_NO_RELEASE`, `release_grant=ABSENT`. These are pre-reseal artifacts but directly contradict docs claiming release already published.
- FAIL — documented release-gate command (`python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json`, in README/AGENTS/HANDOFF) returned exit 1, `decision=BLOCK`, `ok=false`, `errors=[]`; `claim_release` is not set, so the code cannot return `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`. See B-04.
- `scripts/verify_release_readback.py` returned `ok=true` (`receipt_digest=89f8dde9...`) while its embedded readback explicitly says `status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `remote_branch_sha=2c22de06ff4ab741f8e405ab59536336845ddc61`, `remote_main=e1b0f564...`, `main_untouched=true`. Current HEAD is `fc221bc`, so even the branch bytes are pre-publication.

## 4. Documentation and status honesty (item 3)

Verified: README.md, AGENTS.md, CLOSEOUT.md, HANDOFF.md, RELEASE-v1.1.0.md, AMBP/r18 README/GOAL/IMPLEMENTATION-ENTRY/MASTER-BLUEPRINT.

- Versions, ownership, scope totals (159 REQ/238 DAG/315 AC), claim ceiling (`TEST_ENV_ONLY`), `host_authenticity_verified=false`, and historical immutability are stated consistently in the core docs.
- However, current-state publication claims are false at review time:
  - `README.md` lines 1 and 4: `main-use 已發布`, `main merged/published`.
  - `AGENTS.md` line 9: `merged to main`.
  - `CLOSEOUT.md` lines 8-9: named GitHub release, `main` and release branch pushed and read back, main fast-forward merged.
  - `HANDOFF.md` lines 4 and 6: merged into main, pushed and remote readback, working branch pushed.
  - `RELEASE-v1.1.0.md` line 28: `published/main merged`.
  - `AMBP/r18/MASTER-BLUEPRINT.md` line 4 and `AMBP/r18/GOAL.md` present main-use publication as completed.
- Current `evidence/r18/remote/readback.json` and `tree-verify.json` show publication/main-merge has not happened: `published=false`, `release_published=false`, `status=HOLD_NO_RELEASE`, `main_untouched=true`, remote main `e1b0f56`, remote branch `2c22de0`, local HEAD `fc221bc`. No remote tag/release readback exists for v1.1.0.
- Stale HOLD wording also exists in current state metadata (`AMBP/r18/sources.json` `r18_closure`, `core/AES.lock.json` `owner_decision`), beyond acceptable historical r17 quote text.

## 5. Tests and evidence (items 4-5)

### AES v1 suite

Command executed: `python -B -m pytest v1/tests -q --tb=line`.

- First run used the session temp path (120 chars; Windows `LongPathsEnabled=0`) and hit 14 environment path-length failures (`WinError 206` / missing extracted files) in `test_inner_chain_runtime_resolution.py`, `test_req_139_*`, `test_req_154_*`, plus the two expected req130 failures. Rerun of those affected files with a short temp directory passed all 11 path-affected tests, confirming this was a host temp-path-length artifact.
- Rerun of full `v1/tests` with short `TEMP/TMP` (same pytest command): **250 collected, 248 passed, 2 failed**. Failures are exactly the expected pre-reseal review-subject-binding failures:
  - `v1/tests/test_req_130_positive.py::test_req_130_positive`
  - `v1/tests/test_req_130_negative.py::test_req_130_negative`
- Test-rewritten evidence JSONs (`evidence/v1/audits/*`, `evidence/v1/checker-negative-tests.json`) were restored with `git checkout -- <paths>`; worktree was clean afterward.

### AES tests suite

Command executed: `python -B -m pytest tests -q --tb=line` (short `TEMP/TMP`).

Result: **300 collected, 287 passed, 2 skipped, 11 failed**.

Expected pre-reseal / environment failures present:
- `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated`
- `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed`
- `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only`
- `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract`
- `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e`
- `tests/test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper`
- `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback`
- `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows`
- `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` (known Windows ACL `AES_VERIFY_GRANT_UNTRUSTED`)
- `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` (same env)

Unexpected non-reseal failure (blocking):
- `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` fails at line 390: `HOLD found in ...\AGENTS.md`. The word is in the generic rule `Unresolved conflicts/unknown owners -> fail-closed BLOCK/HOLD` (AGENTS.md line 22). This test performs a static `\bHOLD\b` scan and is not fixed by resealing evidence; it requires a docs wording correction (or other Maker fix) before the required suite is green. See B-03.
- Main's new LF/archive tests (`tests/test_anchor_shipped_bytes_lf.py`, `tests/test_binding_ckrs_archive_pin.py`), `test_req_142_*`, `test_ambp_r16_final_audit.py`, r16/r17 upgrade/validation, and `test_req_109_positive.py` all passed in this run.

### PA-ASES targeted suite

Command: `python -B -m pytest tests/test_intent_anchor_v1.py tests/test_intent_projection_v1.py tests/test_intent_delta_v1.py tests/test_intent_compatibility_v1.py tests/test_compile_v1.py tests/test_v1_cli_consumption.py tests/test_v1_import_graph.py tests/test_plugin_runtime_packaging.py tests/test_plugin_reproducibility.py tests/test_build_plugin_receipt.py -q --tb=line`

Result: **25 passed** (exit 0).

### CKRS plugin tests

Commands:
- `python -B -m pytest tests/integration/test_plugin_self_sufficiency.py plugin-dist/ckrs/tests -q --tb=line` → **75 passed** (exit 0).
- `python -B -m pytest tests/integration/test_release_identity.py -q --tb=line` → **3 passed** (exit 0).

## 6. Pre-publication readback check (item 6)

- No remote publication readback exists yet: `evidence/r18/remote/readback.json` is explicitly pre-publication (`status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `pushed=true`, `main_untouched=true`, `remote_main=e1b0f56`, `remote_branch_sha=2c22de0`, `observed_at_utc=2026-12-25T18:40:17Z`).
- This pre-publication evidence is acceptable as pending refresh after review/reseal, **but the current docs falsely assert the post-publication state already**. That is the primary status-honesty rejection.

## 7. Blocking findings

- **B-01 (status_honesty):** README/AGENTS/CLOSEOUT/HANDOFF/RELEASE/AMBP r18 docs claim the v1.1.0 release is published, main-merged, pushed, and remote-read-back, while the only remote readback evidence records `HOLD_NO_RELEASE` / `published=false` / `main_untouched=true` and the current HEAD branch has not been pushed. These are false current-state publication claims and violate the explicit “check no false published claim exists now” requirement. Remove/qualify post-publication claims until publication and refreshed readback evidence actually exist.
- **B-02 (status_honesty / owner_boundaries):** Current authoritative state still carries stale current HOLD values: `core/AES.lock.json.owner_decision` says “no release grant; HOLD_NO_RELEASE”, and `AMBP/r18/sources.json.r18_closure.release_status` is `HOLD_NO_RELEASE` while the adjacent `r18_construction_policy.release_status` is REL. Reconcile all current-state fields to the granted/REL state (while preserving historical r17 HOLD quotes).
- **B-03 (tests_and_evidence):** `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` fails on the literal `HOLD` in `AGENTS.md` line 22. This is not a pre-reseal evidence failure and is outside the allowed expected-RED set; it must be fixed so the only remaining non-env failures are the declared pre-reseal subject-binding/evidence failures.
- **B-04 (tests_and_evidence / status_honesty):** The documented release-gate verification command in README/AGENTS/HANDOFF omits `--claim-release`; running it as documented returns exit 1 with `decision=BLOCK` (`errors=[]`) rather than the documented `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`. Either correct the documented command (if release claim invocation is intended) or stop claiming that documented invocation yields RELEASE_GRANTED.

## 8. Advisory findings

- **A-01:** Pre-reseal evidence artifacts (`evidence/r18/final-acceptance/summary.json` binding old subject `d1c4ad62...` / 721 files with `release_grant=ABSENT`; `evidence/r18/delivery/release-gate.json` with `HOLD_NO_RELEASE`; remote readback branch `2c22de0` vs HEAD `fc221bc`) must be regenerated after ACCEPT/reseal/publication. Their current staleness is expected for the pending reseal flow but should be refreshed consistently.
- **A-02:** `core/AES.lock.json` `components.AES.release_notes` still points to `RELEASE-v1.0.0.md` rather than `RELEASE-v1.1.0.md`; update the pointer when reconciling state.

## 9. Six-axis disposition

| Axis | Status | Reason |
|---|---|---|
| identity_and_digests | PASS | Exact subject, plan, oracle, scope, and file count match. |
| full_scope | PASS | r14/r16/r17/r18 tree pins, mirror pairs, scope/oracle digests and closure counts consistent. |
| intent_fidelity | PASS | Scope/claim ceiling preserved; no intent-fidelity regression observed in exercised tests; historical bytes preserved. |
| owner_boundaries | PASS | Owner grant recorded (OWNER/GRANTED), hash matches authorization doc; no credential leakage observed; stale lock narrative noted under B-02. |
| tests_and_evidence | FAIL | `test_r10_dop_and_no_hold` unexpected failure; documented release-gate command returns BLOCK; current acceptance/remote evidence contradicts claimed published state. |
| status_honesty | FAIL | False published/main-merged/pushed claims in current docs; stale `HOLD_NO_RELEASE` values remain in lock and r18 sources metadata. |

## Final decision

**REJECT** with **4 blocking findings**. Candidate digests and merge/mirror integrity are good, but publication/status honesty defects and the additional non-reseal test failure must be corrected and a fresh subject reviewed before ACCEPT/reseal/publication.
