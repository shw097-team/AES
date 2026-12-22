# FSAR Independent Full-Scope Review Raw (Round 3)

- Reviewer context: `fsar-r11-distinct-03`
- Mission: `AES`
- Frozen snapshot: `AES/evidence/r11/full-scope/snapshot`
- Review mode: independent, read-only inspection; only `evidence/r11/full-scope/fsar-review-raw.md` and `evidence/r11/full-scope/fsar-review.json` were written.
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Conclusion: **FAIL (one remaining E2E idempotence blocker: BF-05)**

## 1. Snapshot, manifests, and digests

- `REVIEW-BRIEF.json` parsed successfully; schema/kind/mission/revision match (`schema_version=1`, `kind=AES_FSAR_REVIEW_BRIEF`, `mission_id=AES`, `plan_revision=11`, `repair_round=3`, reviewer `fsar-r11-distinct-03`, maker `main-aes-r11`, 20 required outcomes). File SHA-256: `b738f5fbfa5a92f306e83a218dd73e402d1c43fcee8720498cad64b9a9e69151`.
- `MANIFEST.json` contains 773 unique rows. All 773 listed files exist; byte sizes and SHA-256 values match exactly (0 missing, 0 hash mismatch, 0 byte mismatch). Snapshot root has 775 physical files; the two intentional harness files outside the manifest are `MANIFEST.json` and `REVIEW-BRIEF.json`. Recomputed `snapshot_digest` = SHA-256 of canonical JSON of `MANIFEST.json` without `snapshot_digest` = `b54a80cc0f8d853fe848d6b7be7ee8a52d8f77b0b0b838f95b1111e5e99de081`, matching `MANIFEST.snapshot_digest` and `REVIEW-BRIEF.snapshot_digest`.
- Delivery manifest verification on snapshot root using `aes.evidence.verify_manifest`: `ok=true`, `file_count_manifest=772`, `files_verified=772`, 0 missing, 0 unlisted, 0 hash mismatch, 0 byte mismatch, no unsafe paths/duplicates/errors. `DELIVERY-MANIFEST.json` excludes itself, `MANIFEST.json`, and `REVIEW-BRIEF.json`.
- Recomputed `candidate_digest`/`build_digest` over the 176 subject files using the runner exclusion rules: `73d2947fc27ce8456b2910a67cba3dac8026895bdbd3ea77f3b489d24e11ca48`; matches brief, binding, ledger, run summary, and all 38 raw records.
- Recomputed scope digest: `45a8bbc7389bc7fd31a20c9705bd92049ec70a46217150dc8a2df42d8cab5012` (matches scope contract field, brief, oracle scope, binding, ledger, and all raw records).
- Recomputed oracle digest: `f8982854b8a15aa6e00ec4c1e67a33bd5d0ac155aa8d87633cbcb79398bd1641` (matches oracle contract field, brief, binding, ledger, and all raw records).
- Recomputed ledger digest: `9bb9117205609aca3eefbf71b2342b12ec0d65dc00a2eae5ba794ef4fb6826fe` (matches ledger field, brief, binding, run summary).
- Recomputed binding digest: `ade8b35090daad800b03295fcc06fad4f2d38c3ad35108a68e48dba218f8acaa` (matches `binding_digest`); `subject_files=176`, `plan_revision=11`.
- `plan_digest` = SHA-256(`AMBP/sources.json`) = `d2f606f08150dae9210dc374e0ff7d423eafea6b787e8ff2c793e4d03c7182a6`; matches brief, binding, and ledger.

## 2. Scope, oracle, ledger, and 38 raw executions

- `validate_scope_contract(scope) == []`; `validate_oracle_lock(oracle, scope) == []`.
- Scope contains exactly 20 `REQUIRED` outcomes, exactly `OUT-REQ-AES-073` through `OUT-REQ-AES-092`, matching `REVIEW-BRIEF.required_outcomes`.
- Scope required cases, oracle case set, and ledger case set each contain exactly 38 unique IDs, exactly `AC-AES-118` through `AC-AES-155`; no extras or omissions.
- Ledger flags: `kind=AES_VERIFIED_EXECUTION_LEDGER`, `structural_projection=false`, `blocking_findings=[]`, `unknown_effects=[]`, `mission_id=AES`, `plan_revision=11`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- All 38 ledger rows are `PASS`, `exit=0`, `kind=EXECUTION`, with matching assertion/outcome IDs, repo-relative `raw_ref` and `producer_receipt_ref`, matching `raw_sha256`, matching scope/oracle/subject/build digests, and `plan_revision=11`.
- All 38 raw files exist, match ledger hashes, have `kind=AES_VERIFIED_EXECUTION_RAW`, matching case/assertion/test node/argv, `exit=0`, empty `stderr`, passing pytest stdout (`.` plus `[100%]`), matching digests and `claim_ceiling=TEST_ENV_ONLY`. `AC-AES-154` raw maps to `test_fsar_finding_to_repair_validation` and is `exit=0` PASS.
- Read-only pytest rerun in the snapshot for 14 pure checks (including `test_fsar_finding_to_repair_validation`, loop audit, EDL, toolchain strict consumption, SBB, manifest/release, lineage, boundaries) passed 14/14. No cache/bytecode files were created; snapshot remained at 775 files with 0 `.pyc`.
- Read-only in-memory `full_scope.evaluate_execution` using actual scope/oracle/ledger/binding and a structurally valid in-memory review returned `ok=true`, `status=FULL_SCOPE_ACCEPTED`, `errors=[]`, `remaining_outcomes=[]`, 20 required outcomes and 38 required cases.

## 3. Loop audit, tools, SBB, DF/FSAR, EDL, install/LKG, secret scan

- Recomputed `loop_audit.audit_loop(snapshot)` matches stored `evidence/r11/loop-audit.json`: `ok=true`, `status=STRUCTURAL_PASS_ONLY`, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`, `errors=[]`; checks `dop`, `rcc`, `trc`, `jit`, `edl`, `fsoc` all true.
- Strict TRC consumption passes 8/8 tools (`openspec`, `mise`, `rea`, `zizmor`, `node`, `python`, `pytest`, `git`): all `ACTIVE`, declared pins match, `consumed_by=["T86"]`, `T84` excluded, consumption refs exist, one downstream consumer receipt each, zero strict errors. Capability routing passes T86: 14 considered, 9 INVOKED, 5 NOT_TRIGGERED, 0 BLOCKED/SKIPPED, 9 consumed.
- All 3 SBB decision records (`DSBB-R11-01..03`) validate against tasks/root with no errors; IDs and output digests are present in `AMBP/bundle/packs/03-architecture-contracts.md`.
- `AMBP/r11/DESTRUCTIVE-GAP-TESTS.json` has 42 `PASS_TESTED` cases (20 DF, 12 FS, 10 SBB); all referenced pytest nodes exist in the source and oracle; `open_blocking=0`.
- EDL report: `status=IMPROVED`, `same_oracle=true`, `same_oracle_basis=sha256_equal_before_after_oracle_files`, version/revision match. Before, after, and r11 oracle files all hash to `9600c4d0222848553388f34edbb0a3db9fb1a7bc89192ed36fc67af4a8d78b47`. D3/D4 red/after raws exist; after logs contain `EVIDENCE_REF_MISSING` and `TOOL_SELF_CONSUMPTION_NOT_CONSUMER`; cost/time/token/owner metrics are `NOT_MEASURED`.
- `release/aes-0.10.0-plugin.zip` is 343,290 bytes with SHA-256 `cddff56267a7fe20cca0f85e19dc811d1033ce3f46dee59d963861a4da0f7c8e`, matching `install-probe.json`; all 72 archive members match `plugin-dist` by exact path set and SHA-256 (0 missing/extra/mismatch). LKG `release/aes-0.9.0-plugin.zip` is present, 279,990 bytes, SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`.
- Stored secret scan receipt reports 0 findings and `exact_token_check=CHECKED`. Independent read-only in-memory scan of snapshot text files (756 scanned, token comparison available) found 0 pattern/exact-token findings.
- `RELEASE-RECEIPT.json` is `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `remote_delivery_state=PENDING_AFTER_MISSION_ACCEPTANCE`; remote Deliver remains post-ACCEPT and is not treated as a precondition.

## 4. Remaining blocker — BF-05 (E2E Mission Gate idempotence)

- Prior BF-02 manifest issue and the path/root portions of BF-03 are fixed: `evaluate_execution` uses `root=ROOT`; the repo-relative review raw resolves; bundle and acceptance temp files are placed at repo root; `verify_accept` therefore resolves all 38 ledger raws and the review raw.
- However, `scripts/e2e_mission_acceptance.py` cannot complete its own two-call idempotence check. Its setup inserts the plan/activation and calls `ledger.bump_revision(con)`, making `state_revision=1`. The acceptance receipt is built with hard-coded `expected_state_revision=1`. The first `orchestrator.verify_accept(state, acc_path)` passes CAS and then bumps `state_revision` to 2 while accepting the mission. The script then calls `orchestrator.verify_accept(state, acc_path)` again with the same receipt (`expected_state_revision=1`). In `src/aes/orchestrator.py` lines 1048-1051, the CAS check runs before the existing-binding reuse lookup (lines 1091-1097), so the second call raises `AESError("STATE_REVISION_CONFLICT")`.
- Read-only in-memory SQLite CAS reproduction confirmed: initial 0, setup bump 1, first CAS passes, after first acceptance bump 2, second call returns `STATE_REVISION_CONFLICT`.
- Consequently the `try/finally` block aborts on `out2`, `mission-acceptance-e2e.json` is never written, and the runner cannot report `ok=true` / `idempotent_reuse=true` for the real-evidence Mission ACCEPTED E2E path.
- Repair requirement: update `scripts/e2e_mission_acceptance.py` so the idempotent second call either omits `expected_state_revision` or uses the post-first-call revision appropriate to test reuse without a stale CAS; add a regression check that executes both calls and asserts first `MISSION_ACCEPTED` plus second `reused=true`; rerun after FSAR ACCEPT and record `mission-acceptance-e2e.json`.

## 5. Verdict

One concrete blocker remains: BF-05, the real-evidence Mission ACCEPTED E2E runner's idempotent second verification fails with `STATE_REVISION_CONFLICT`. All manifest, digest, exact-set, raw execution, structural audit, tool, SBB, EDL, install/LKG, and secret-scan checks pass, but AC-AES-145 / OUT-REQ-AES-082's real-evidence E2E path is not executable as written. **Verdict: FAIL.**
