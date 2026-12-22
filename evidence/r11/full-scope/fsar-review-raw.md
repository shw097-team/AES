# FSAR Independent Full-Scope Review Raw (Round 5)

- Reviewer context: `fsar-r11-distinct-05`
- Maker context: `main-aes-r11`
- Mission: `AES`
- Frozen snapshot: `AES/evidence/r11/full-scope/snapshot`
- Review mode: independent, read-only inspection; the only written files were `evidence/r11/full-scope/fsar-review-raw.md` and `evidence/r11/full-scope/fsar-review.json`.
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Conclusion: **ACCEPT (no blocking finding)**

## 1. Snapshot, manifests, and digests

- `REVIEW-BRIEF.json` matches schema/kind/mission/revision and names the 20 required outcomes, reviewer `fsar-r11-distinct-05`, maker `main-aes-r11`, repair round 5. File SHA-256: `84f3a768713fe7ac71ad292862228fff1f993ad3f6ef7db2a11ccfb715f00ffb`.
- `snapshot/MANIFEST.json` has 779 unique rows and 0 missing files, 0 byte-size mismatches, and 0 SHA-256 mismatches. The snapshot has 781 physical files: the 779 manifest rows plus intentional harness files `MANIFEST.json` and `REVIEW-BRIEF.json` (no extra physical files). Recomputed `snapshot_digest` = SHA-256 of canonical JSON of `MANIFEST.json` without `snapshot_digest` = `b4ad1ff493992fe8d5ceeceff081de8c321fe7e82f7e88692ff6b0f8f25eb361`, matching `MANIFEST.json` and `REVIEW-BRIEF.json`. The snapshot remained read-only with 781 files, 0 `.pyc` files, and 0 cache directories.
- `snapshot/DELIVERY-MANIFEST.json` was verified with `aes.evidence.verify_manifest`: `ok=true`, `file_count_manifest=778`, `files_verified=778`; 0 missing, 0 unlisted, 0 hash mismatches, 0 byte mismatches, 0 unsafe paths, 0 duplicates, `errors=[]`. The three excluded harness files are `DELIVERY-MANIFEST.json`, `MANIFEST.json`, and `REVIEW-BRIEF.json`.
- Recomputed subject digest over all 176 eligible snapshot files using the runner exclusion rules: `1e204974726f6abf9d3e1ca96ea3b7099fd73d68831dc2d4fc797e08c5ac1750`, matching `candidate_digest`, `build_digest`, binding, ledger, run summary, and all raw files.
- Recomputed scope digest `45a8bbc7389bc7fd31a20c9705bd92049ec70a46217150dc8a2df42d8cab5012`, oracle digest `f8982854b8a15aa6e00ec4c1e67a33bd5d0ac155aa8d87633cbcb79398bd1641`, ledger digest `f342e9265afcffa4768748616b17e8bdd0c1d686f0c02a4d33fb4836be184997`, binding digest `002f9c973d426109d4e2eeb93d72b2c78fd1199b9bee86a8d8e220fa0f4c7ade`, and plan digest SHA-256(`AMBP/sources.json`) `d2f606f08150dae9210dc374e0ff7d423eafea6b787e8ff2c793e4d03c7182a6`; all match the brief and binding/ledger links. `plan_revision=11` matches brief, binding, ledger, and every case. The snapshot-embedded ledger and binding are byte-identical to the current full-scope ledger and binding.

## 2. Scope, exact case set, and raw executions

- `validate_scope_contract(scope) == []`; `validate_oracle_lock(oracle, scope) == []`.
- Scope contains exactly 20 outcomes, all REQUIRED, exactly `OUT-REQ-AES-073` through `OUT-REQ-AES-092`, matching the brief. No optional/deferred outcome masks a required one.
- Scope required cases, oracle cases, ledger rows, outer raw directory, and snapshot raw directory each contain exactly 38 unique IDs, exactly `AC-AES-118` through `AC-AES-155`; no extras or omissions.
- Ledger flags: kind `AES_VERIFIED_EXECUTION_LEDGER`, `structural_projection=false`, `mission_id=AES`, `plan_revision=11`, `blocking_findings=[]`, `unknown_effects=[]`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- All 38 ledger rows are PASS with exit 0 and EXECUTION kind; every row matches its outcome, assertion/test node, argv, repo-relative `raw_ref`/`producer_receipt_ref`, `raw_sha256`, scope/oracle/subject/build digests, and plan revision. Ledger check errors: 0.
- All 38 outer raw files exist, mirror the snapshot raw files byte-for-byte, and match ledger SHA-256. Each raw has kind `AES_VERIFIED_EXECUTION_RAW`, matching case/assertion/test node/argv, `exit=0`, empty stderr, matching digests, and `claim_ceiling=TEST_ENV_ONLY`; stdout is exactly the passing double-quiet pytest output `.<spaces>[100%]` with no failed/skipped/error marker. No synthetic, failed, or structural raw was substituted.
- The supplied aggregate pytest raw `evidence/r11/pytest-aes.txt` records `250 passed, 2 skipped in 55.59s`.

## 3. AC154/AC152 and repaired CI shallow-tag test

- Independent read-only snapshot pytest rerun of AC-AES-152 (`test_ci_workflow_and_readback_contract`) and AC-AES-154 (`test_fsar_finding_to_repair_validation`) completed with `2 passed in 0.44s`.
- AC-AES-154 validates a complete FSAR finding with repair task, Main owner, affected outcome and regression case while rejecting missing regression, wrong owner, and unknown repair task.
- AC-AES-152 validates the CI workflow/readback contract, release receipt, install probe tree match/LKG presence, and manifest-listed files; the independent full 778/778 delivery-manifest verification also passed.
- The repaired v0.9.0 CI test executes `git rev-parse v0.9.0^{}` in the snapshot; because the read-only snapshot has no `.git`/tag, it exercised the intended fallback path and verified the immutable r9 receipt (`evidence/r9/SELF-CHECK.json`, revision `2026.12.21-r9`, status `PASS`). When a tag is present, the test asserts commit `1dcf9df897e71265e1d617abe6e864dea91162a2`. The repair therefore addresses shallow CI checkouts without weakening tag-present verification.

## 4. Structural, tool, SBB, EDL, install, and secret checks

- Recomputed `loop_audit.audit_loop(snapshot)` matches the stored `evidence/r11/loop-audit.json`: `ok=true`, `status=STRUCTURAL_PASS_ONLY`, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`, `errors=[]`, version `0.10.0`, revision `2026.12.22-r11`; `dop/rcc/trc/jit/edl/fsoc` all true. This structural receipt is not used as mission acceptance.
- Strict TRC consumption passes all 8 tools (`git`, `mise`, `node`, `openspec`, `pytest`, `python`, `rea`, `zizmor`): each is ACTIVE with `ok=true`, `errors=[]`, `consumed_by=["T86"]`, no self-consumption by T84, an existing `consumption_ref`, and one consumer receipt.
- SBB decision records `DSBB-R11-01`, `DSBB-R11-02`, `DSBB-R11-03` all validate with `errors=[]` against the task DAG and are present in `AMBP/bundle/packs/03-architecture-contracts.md`; none selects AUTO_INSTALL.
- EDL report is `IMPROVED`, `same_oracle=true`, version `0.10.0`, AMBP revision `2026.12.22-r11`, 2 actual/2 repaired defects, 0 regression failures; wall seconds, tokens, cost, and owner interventions are `NOT_MEASURED`. The before, after, and canonical r11 oracle files all hash to `9600c4d0222848553388f34edbb0a3db9fb1a7bc89192ed36fc67af4a8d78b47`, raw refs exist, and the required D3/D4 error tokens are present.
- Install/LKG: `release/aes-0.10.0-plugin.zip` is 343,480 bytes with SHA-256 `41f2f69676bbafac6bbe9c8b51043feffa11aae1a02ae37f74cb029acd602714`, matching the probe. Its 72 file members match the 72 files under `plugin-dist/aes` by exact path and SHA-256 after stripping the archive's `aes/` root prefix; mismatches are empty and `tree_match=true`. Its LKG `release/aes-0.9.0-plugin.zip` exists at 279,990 bytes with SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`, matching the preserved historical hash; `lkg_present=true`.
- Secret-scan receipt reports 759 files scanned, `findings=[]`, `findings_count=0`, `exact_token_check=CHECKED`, and `ok=true`. An independent in-memory scan checked the exact local token without printing it and found 0 findings across 762 snapshot text files; those are the receipt's 759 plus the three scan-ignored harness/receipt files (`MANIFEST.json`, `REVIEW-BRIEF.json`, and `evidence/r11/secret-scan.json`).

## 5. Verdict

No blocking finding was found in the immutable snapshot, manifests, digests, exact outcome/case set, 38 PASS raws, AC154/AC152, repaired shallow-tag test, loop audit, 8-tool strict consumption, SBB, EDL, install/LKG, or secret scan. The independent full-scope verdict is **ACCEPT**, under `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` and `host_authenticity_verified=false`. Remote Deliver remains a post-ACCEPT stage and was not performed.
