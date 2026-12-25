# Fresh Independent FSAR Raw Review — AES 1.1.0 / AMBP r18 Main-Use Promotion

- Reviewer context: `fresh-fsar-reviewer-r18-07` (fresh context, read-only, no repairs)
- Maker context: `main-aes-v1`
- Review date: 2026-12-25
- AES worktree: `C:\Projects\Agent_Workspace\AES_Workspace\workstreams\r17impl\AES`
- AES HEAD: `460170b58470dbd56dcc827d212d5aa40cd83f84` (`ambp-r17-impl-20261225`), clean at start
- PA-ASES worktree HEAD: `690cf85112939ffa497c9a0481d1ad0d393e4ad3`, clean
- CKRS worktree HEAD: `d67f21476e5c14e0ef04847e1c6074e135581f5e`, clean
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## Verdict

**REJECT — 1 blocking finding.** Candidate identity, main-r2 integration, r14/r16/r17/r18 imprints, release metadata/artifacts, Owner grant, release-gate command, PA/CKRS suites, and the required expected pre-reseal test results all verify. The five core docs named in the remediation now correctly describe the recorded grant and defer publication state to `evidence/r18/remote/readback.json`.

However, a subject document still makes an explicit current publication claim after publication was not performed: `AMBP/r18/MASTER-BLUEPRINT.md:4` says the Owner release grant "promotes it to main-use and publishes AES `1.1.0` / `v1.1.0`", while `evidence/r18/remote/readback.json` records `published=false`, `release_published=false`, `status=HOLD_NO_RELEASE`, and `main_untouched=true`. This is the same publication-overclaim wording cited in the prior blocking finding and it remains unchanged in the current subject. See B-01.

## 1. Identity and candidate digests

Commands executed from the AES worktree:

```powershell
python -B -X utf8 -c "import sys, hashlib, json; from pathlib import Path; sys.path.insert(0,'src'); from aes import full_scope; ..."
```

The subject digest was recomputed with `full_scope._subject_from_root(Path.cwd())`; the plan digest is SHA-256 of `AMBP/sources.json`; the oracle digest is `full_scope.oracle_digest(json.loads(AMBP/full_scope/oracle-lock.json))`; the scope digest is `full_scope.scope_digest(json.loads(AMBP/full_scope/scope.json))`.

| Identity field | Observed | Expected | Result |
|---|---|---|---|
| `subject_digest` | `ac9506a58f364daeb55ba58369608815a89e128c844c2ae52454368e5e5b1f62` | `ac9506a58f364daeb55ba58369608815a89e128c844c2ae52454368e5e5b1f62` | MATCH |
| `subject_file_count` | `723` | `723` | MATCH |
| `plan_digest` | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| scope digest | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | pinned | MATCH |
| `AMBP/acceptance/cases.tsv` SHA-256 | `f0121e590dbea4403ae28a63d9b5e356910b33eeae1713e9b39239fbbd09ff3f` | pinned | MATCH |

## 2. Main-r2 integration and immutable tree/mirror integrity

Commands: `git rev-parse origin/main`, `git merge-base --is-ancestor origin/main HEAD`, `git diff --quiet origin/main..HEAD -- <main-fix paths>`, `git show -s --format=... d69be80...`, `validate_r17._tree_digest()` and `validate_r17.py --negative-tests`.

- `origin/main` is `e1b0f5642c3e38be654b698c833f970c558f44f8` and is an ancestor of HEAD (exit 0).
- Merge commit `d69be8073d75043e1b3d42b3fef8272ff80248eb` has parents `5c272ca0...` and `e1b0f564...`.
- `src/aes/binding_v1.py`, `src/aes/trust_anchors.py`, `tests/test_anchor_shipped_bytes_lf.py`, `tests/test_binding_ckrs_archive_pin.py`, and `evidence/loop1-lf-fix-2026-12-24/` are byte-identical between `origin/main` and HEAD (`git diff --quiet` exit 0). The `evidence/loop1-lf-fix-2026-12-24/` directory contains 108 files.
- Main's split-LF/archive tests and evidence are therefore present; the new main-fix tests are also green in the suite.
- Tree digests and file counts:

| Tree | Recomputed tree digest | Files | Constant/mirror result |
|---|---|---|---|
| `AMBP/r14` | `4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f` | 34 | matches `validate_r17.R14_TREE_DIGEST` and mirrors |
| `AMBP/r16` | `17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1` | 84 | matches `validate_r17.R16_TREE_DIGEST` and mirrors |
| `AMBP/r17` | `9fd743a9fe70f315600f38926fe0f748b6b63a617be2bc5f935e213db5c023af` | 102 | matches root/r18 mirrors |
| `AMBP/r18` | `63a9afb721922b090a1009c5186f7301acf2a1904d4a729ce49e8fbac2afcdd4` | 110 | matches `AMBP/MIRROR-SYNC.json` |

- `AMBP/MIRROR-SYNC.json` pins r14/r16/r17/r18 tree digests and r18 sources SHA-256 `cd4484ce58d48f69b1f632a6a0627741bce060e6fa7d22209cf3626fb64b3a31`; `AMBP/r18/MIRROR-SYNC.json` pins r14/r16/r17 and the same r18 sources SHA-256.
- `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is 2,379 bytes, SHA-256 `d8112b95fc781a18d9d329f036775ceac26e8cc29b08dec9c8c8fe70bb22d37e`, matching the entry in `AMBP/r18/evidence/R14-BASELINE-MANIFEST.json`.
- `AMBP/r16/validation/validate_r16.py --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `3867218c544938d3c57439855d3c694d4743f624a85332abfc2f89ce8425eb92`.
- `AMBP/r17/validation/validate_r17.py --negative-tests` returned `ok=true`, `status=PASS`, receipt digest `ce7c7dfeebc20474588de67decae897b878760424b73e88e354887d084baf91e`.

## 3. Release state, r18 metadata, bundle/receipts and artifacts

Verified by read-only JSON inspection, SHA-256/byte comparison, ZIP member extraction in memory, and `aes.paases_bridge.verify_bundle`.

- `core/profiles/aes-joint.json`: version `1.1.0`, AMBP `2026.12.25-r18-fullstack-construction-closure`, `release_status=RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, `claim_status.formal_release` same.
- `core/AES.lock.json`: status and `components.AES.release_status` are `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; `owner_decision` now records the Owner release grant/main-use promotion and no longer contains `no release grant`/`HOLD_NO_RELEASE`; `components.AES.release_notes` is `RELEASE-v1.1.0.md`; `main_promotion` records tag `v1.1.0` and TEST-ONLY boundary; `host_authenticity_verified=false`.
- `AMBP/r18/sources.json`: `r18_closure.release_status` and `r18_construction_policy.release_status` are both `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`; `r18_release_policy` has decision `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`, release tag `v1.1.0`, `release_grant=GRANTED`, `main_use=true`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- `AMBP/r18/bundle/bundle.json` verifies via PA bridge (`ok=true`, 6 files); its `bundle_digest` is `26559ef61acdb3d030f533b43946fa3ced955f3c87099005b136d6dc904932d3` and `content_digest` is `cb5ca5382d408109d6c0096d66af82126ed1228a79aa69b971749b0b16051049`.
- `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json` and `CR-CLOSURE-RECEIPTS.json` have `ok=true`, both sources SHA-256 values equal current `AMBP/r18/sources.json` SHA-256 `cd4484ce...`, and both bundle digests match the bundle above; both report release status `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY` and tag `v1.1.0`. CR receipt records 29 closed CRs (26 r16 + 3 r17).
- `core/release-pin.json`: version `1.1.0`, `release_zip=release/aes-1.1.0-plugin.zip`, SHA-256 `d6efce532a8498cadf620cd199b045ba95405aba8800647c173ea845ffc65196`, bytes `4,413,347`, `file_count=565`.
- `release/aes-1.1.0-plugin.zip` and `gpt-upgrade-2026-12-24-v110/aes-1.1.0-plugin.zip` both have SHA-256 `d6efce...`, size `4,413,347`, and `gpt-upgrade-2026-12-24-v110/SHA256SUMS.txt` verifies all four entries.
- `plugin-dist/aes` contains 565 files; the ZIP contains 565 `aes/...` files; comparison found 0 missing, 0 extra, and 0 byte mismatches. No `release-pin.json` or `ledger-pin.json` exists in `plugin-dist/aes` or in the ZIP under `core/`.
- Key packaged runtime metadata matches repo bytes: `core/AES.lock.json`, `AMBP/r18/sources.json`, both r18 receipts, `AMBP/MIRROR-SYNC.json`, `AMBP/r18/MIRROR-SYNC.json`, and `README.md` are identical to their `plugin-dist/aes` counterparts.
- Owner grant: `evidence/r18/release-grant.json` has `kind=AES_R18_RELEASE_GRANT`, `status=GRANTED`, `authority=OWNER`, `release_allowed=true`, grant id `OWNER-R18-RELEASE-2026-12-25`, tag `v1.1.0`, version `1.1.0`, claim ceiling `TEST_ENV_ONLY`, host authenticity false. `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md` exists and its SHA-256 `2628aa336f028617883d434968f2c01fd807363e55be69912fcf4dbc455353c1` matches `authorization_doc_sha256`.

## 4. Documentation, forbidden-token scan and status honesty

Read in full: `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RELEASE-v1.1.0.md`, `AMBP/r18/README.md`, `AMBP/r18/GOAL.md`, `AMBP/r18/IMPLEMENTATION-ENTRY.md`, `AMBP/r18/MASTER-BLUEPRINT.md` (top section), plus active root AMBP docs and profile/lock.

- The five remediation docs (`README.md`, `AGENTS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RELEASE-v1.1.0.md`) now state the Owner release grant is recorded and point to `evidence/r18/remote/readback.json` for main/publication readback state. They no longer contain the previous explicit `main merged/published`, `merged to main`, `published/main merged`, or pushed/read-back completed claims.
- Versions and lineage are consistent: AES `1.1.0`, AMBP `2026.12.25-r18-fullstack-construction-closure`, build `r17-20261225`, PA Compiler `0.6.0`, PA FDE `0.5.0`, CKRS `0.8.0` (tree `d793fa13...`), 159 REQ / 238 DAG / 315 AC. The docs state `TEST_ENV_ONLY`, `host_authenticity_verified=false`, CEE `DESCRIPTIVE_ONLY`, r14/r16/r17 immutability, owner/repo boundaries, and intent-fidelity binding.
- `AGENTS.md` rule 5 now ends `fail-closed BLOCK` and no longer contains the literal token `HOLD`.
- Exact scan of the 14 current-doc files used by `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` (README, AGENTS, RELEASE-v1.0.0, AMBP root GOAL/README/MASTER-BLUEPRINT, profile, r14 toolchain, capability routing decisions, AMBP/r10 files) found 0 matches for whole-word `CANDIDATE`, `UNVERIFIED`, `PLANNED`, or `HOLD`. The failure of `test_r10_dop_and_no_hold` in the tests suite is caused by the stale pre-reseal FSOC anchor through `aes loop status` (rc=1), not by a forbidden token.
- Readback check command `python -B scripts/verify_release_readback.py --root . --readback evidence\r18\remote\readback.json` returned exit 0, `ok=true`, `errors=[]`, receipt digest `832ee69a2fc18f958f4d8acd927ead9b6be02e7926d0d4111750fa4f1a92b086`. Its embedded readback is explicitly pre-publication: `status=HOLD_NO_RELEASE`, `published=false`, `release_published=false`, `pushed=true`, `code_pushed=true`, `main_untouched=true`, `remote_main=e1b0f564...`, `remote_branch_sha=2c22de06...`, `local_head=2c22de06...`, `tree_match=true`, `observed_at_utc=2026-12-25T18:40:17Z`.

### Blocking status-honesty finding

- **B-01 — Remaining false publication claim in a subject document.** `AMBP/r18/MASTER-BLUEPRINT.md:4` states: “Owner release grant 2026-12-25 promotes it to main-use and publishes AES `1.1.0` / `v1.1.0`.” At this pre-publication point, `evidence/r18/remote/readback.json` and `tree-verify.json` record `published=false`, `release_published=false`, `status=HOLD_NO_RELEASE`, `main_untouched=true`. The statement uses active present-tense publication wording rather than grant authorization/recorded scope, and it is unchanged from the prior rejected subject. It must be corrected to say the grant is recorded/authorizes promotion and publication, with current publication state in `evidence/r18/remote/readback.json`, before the subject can be accepted.

`AMBP/r18/GOAL.md:6` currently uses the grant-scope phrasing “promote to main-use/main and publish `v1.1.0`”; it is less explicit than MASTER-BLUEPRINT and is treated as a consistency advisory rather than a separate blocking publication claim.

## 5. Tests and evidence verification

### AES v1 suite

Command executed (short `TEMP`/`TMP`, no cache/bytecode writes):

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:TEMP='C:\Temp'; $env:TMP='C:\Temp'
python -B -m pytest v1/tests -q --tb=line -p no:cacheprovider
```

- Result: **250 collected, 248 passed, 2 failed**.
- The only failures are the expected pre-reseal review-subject-binding tests:
  - `v1/tests/test_req_130_positive.py::test_req_130_positive` — `REVIEW_SUBJECT_MISMATCH`
  - `v1/tests/test_req_130_negative.py::test_req_130_negative` — `REVIEW_SUBJECT_MISMATCH`
- Test-rewritten tracked evidence (`evidence/v1/audits/*.json` and `evidence/v1/checker-negative-tests.json`) was restored with `git checkout -- evidence/v1/audits evidence/v1/checker-negative-tests.json`; worktree was clean afterward.

### AES tests suite

Command executed:

```powershell
python -B -m pytest tests -q --tb=line -p no:cacheprovider
```

- Result: **300 collected, 287 passed, 2 skipped, 11 failed**.
- All 11 failures are in the declared expected pre-reseal/environment set:
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_integrated` — stale FSOC anchor
  - `tests/test_ambp_r10_upgrade.py::test_r10_loop_audit_fail_closed` — stale FSOC anchor at `base["ok"]`
  - `tests/test_ambp_r10_upgrade.py::test_r10_dop_and_no_hold` — stale FSOC anchor through `aes loop status` CLI (forbidden-token scan itself passed with 0 matches)
  - `tests/test_ambp_r11_upgrade.py::test_loop_audit_is_structural_only` — stale anchor / `FSOC`
  - `tests/test_ambp_r11_upgrade.py::test_ci_workflow_and_readback_contract` — stale anchor / `FSOC`
  - `tests/test_ambp_r12_upgrade.py::test_r12_full_scope_acceptance_and_mission_e2e` — stale full-scope/anchor state
  - `tests/test_ambp_r12_upgrade.py::test_r12_external_trust_anchor_rejects_reseal_tamper` — stale anchor
  - `tests/test_ambp_r12_upgrade.py::test_r12_anchor_root_mode_explicit_and_no_marker_fallback` — stale anchor
  - `tests/test_ambp_r12_upgrade.py::test_r12_loop_audit_recomputes_subject_and_snapshot_rows` — stale anchor
  - `tests/test_vnext_pa_integration.py::test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint` — known Windows sandbox ACL `AES_VERIFY_GRANT_UNTRUSTED`
  - `tests/test_vnext_pa_integration.py::test_pa_strict_gate_deny_has_zero_effect_and_no_state` — known Windows sandbox ACL `AES_VERIFY_GRANT_UNTRUSTED`
- All other tests passed, including main's new `test_anchor_shipped_bytes_lf.py`, `tests/test_binding_ckrs_archive_pin.py`, `v1/tests/test_req_109_positive.py`, `v1/tests/test_req_142_positive.py`, `v1/tests/test_req_142_negative.py`, `v1/tests/test_ambp_r16_final_audit.py`, `v1/tests/test_ambp_r16_upgrade.py`, `v1/tests/test_ambp_r17_validation.py`, and the profile/CLI/lock/version checks. A targeted rerun of those files returned exit 0 (no failures).
- `git status --short` was clean after the suite and after all subsequent read-only checks.

### PA-ASES targeted suite

Command executed in `AES-PA-ASES`:

```powershell
python -B -m pytest tests/test_intent_anchor_v1.py tests/test_intent_projection_v1.py tests/test_intent_delta_v1.py tests/test_intent_compatibility_v1.py tests/test_compile_v1.py tests/test_v1_cli_consumption.py tests/test_v1_import_graph.py tests/test_plugin_runtime_packaging.py tests/test_plugin_reproducibility.py tests/test_build_plugin_receipt.py -q --tb=line -p no:cacheprovider
```

- Result: **25 passed** (exit 0).

### CKRS plugin and release identity suites

Commands executed in `AES-CKRS`:

```powershell
python -B -m pytest tests/integration/test_plugin_self_sufficiency.py plugin-dist/ckrs/tests -q --tb=line -p no:cacheprovider
python -B -m pytest tests/integration/test_release_identity.py -q --tb=line -p no:cacheprovider
```

- Plugin suite: **75 passed** (exit 0).
- Release identity suite: **3 passed** (exit 0).

### Release gate and CLI/doctor verification

- Documented release-gate command executed from clean restored worktree:

```powershell
python -B -X utf8 scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
```

Result: exit 0, `ok=true`, `decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY`, `published=true`, `errors=[]`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`, receipt digest `68c6092d3a0b813e3e978f52d69d9e9c995131d983b6f2269bb108c2ecb4389f`. All four component roots and Git worktrees reported clean.

- With `PYTHONPATH=src` (worktree source layout), `python -B -m aes version` returned `ok=true`, version `1.1.0`, correct AMBP revision; `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` returned `ok=true`, CKRS `0.8.0` `VERIFIED_READBACK`, v1 live bindings `PASS`, and explicitly reported `intent_fidelity` as `UNVERIFIED_LEGACY` because no intent ledger was supplied (read-only legacy classification, not a current candidate claim).

## 6. Pre-publication state and evidence staleness

The current readback is pre-publication (`published=false`, `release_published=false`, `status=HOLD_NO_RELEASE`, `main_untouched=true`). This is allowed until post-ACCEPT reseal/publication, but the B-01 MASTER-BLUEPRINT statement is inconsistent with it.

Pre-reseal evidence artifacts are stale by design and are recorded as advisories rather than blockers:

- `evidence/r18/final-acceptance/summary.json` binds old subject `d1c4ad62...` (721 files), `release_decision=HOLD_NO_RELEASE`, `release_status=HOLD_NO_RELEASE`, `release_grant=ABSENT`.
- `evidence/r18/delivery/lkg.json` and `reinstall-readback.json` retain old candidate SHA `78d8fa55...` / 4,409,315 bytes and `HOLD_NO_RELEASE`; `evidence/r18/delivery/release-gate.json` records `decision=HOLD_NO_RELEASE`, `published=false`.
- `evidence/r14/full-scope/binding.json` binds old subject `d1c4ad62...`; `acceptance-result.json` remains `FULL_SCOPE_ACCEPTED` with `TEST_ENV_ONLY`.
- `evidence/r18/remote/readback.json` references branch commit `2c22de06...` while current local HEAD is `460170b5...`; post-ACCEPT publication must refresh readback to `PUBLISHED_READBACK_MATCH` and update branch evidence as documented.

These stale evidence values are expected for the pre-reseal cycle and must be refreshed after ACCEPT/reseal/publication; they do not change the subject digest.

## 7. Advisory findings

- **A-01:** Pre-reseal evidence and remote readback remain stale as listed in section 6; refresh final acceptance, full-scope binding/anchor, delivery/LKG/install receipts, audits, manifest, and remote readback after ACCEPT and publication.
- **A-02:** Align `AMBP/r18/GOAL.md:6` wording with the five core docs by stating the grant is recorded/authorizes promotion/publication and pointing to `evidence/r18/remote/readback.json`, so the r18 docs do not use active publication verbs pre-publication.

## 8. Six-axis disposition

| Axis | Status | Reason |
|---|---|---|
| identity_and_digests | PASS | Subject `ac9506a5...` / 723 files, plan, oracle, scope, and cases digests match exactly. |
| full_scope | PASS | r14/r16/r17/r18 tree digests, mirror pins, r18 sources/bundle/receipts and r14 pinned bytes are coherent; r16/r17 negative validators PASS. |
| intent_fidelity | PASS | Historical tree/byte preservation, scope counts, intent-fidelity bindings and TEST_ENV_ONLY boundary are preserved; no exercised intent-fidelity regression. |
| owner_boundaries | PASS | Owner grant is valid (`GRANTED`/`OWNER`/`release_allowed=true`), authorization doc hash matches, single-writer/child ownership and immutability boundaries documented and tested. |
| tests_and_evidence | PASS | Required suites show only declared pre-reseal stale-evidence failures plus the two known Windows ACL failures; PA/CKRS suites, validators, and release-gate command pass. Stale evidence is an expected pre-reseal advisory. |
| status_honesty | FAIL | One remaining subject-document publication claim (`AMBP/r18/MASTER-BLUEPRINT.md:4`) contradicts the pre-publication readback. |

## Final decision

**REJECT** with **1 blocking finding** (B-01). All mechanical candidate identity, artifact, metadata, boundary, test, and release-gate checks pass under the declared pre-reseal expectations, but the remaining false publication wording in a subject document must be corrected and re-reviewed before ACCEPT/reseal/publication.
