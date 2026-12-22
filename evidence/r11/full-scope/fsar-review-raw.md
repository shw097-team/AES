# FSAR Independent Full-Scope Review Raw (Round 4)

- Reviewer context: `fsar-r11-distinct-04`
- Maker context: `main-aes-r11`
- Mission: `AES`
- Frozen snapshot: `AES/evidence/r11/full-scope/snapshot`
- Review mode: independent, read-only inspection; the only written files were `evidence/r11/full-scope/fsar-review-raw.md` and `evidence/r11/full-scope/fsar-review.json`.
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Conclusion: **ACCEPT (no blocking finding remains; BF-05 closed)**

## 1. Snapshot, manifests, and digests

- `REVIEW-BRIEF.json` matches schema/kind/mission/revision and names 20 required outcomes, reviewer `fsar-r11-distinct-04`, maker `main-aes-r11`, repair round 4. File SHA-256: `0a8904818fb56f8e29cbc4a6a4dabb7de616221759287e3e3a9ea7d4d5c53161`.
- `snapshot/MANIFEST.json` has 775 unique rows. All 775 listed files exist; every byte size and SHA-256 matches (0 missing, 0 hash mismatch, 0 size mismatch). The snapshot has 777 physical files: the 775 manifest rows plus the two intentional harness files `MANIFEST.json` and `REVIEW-BRIEF.json`. Recomputed `snapshot_digest` = SHA-256 of canonical JSON of `MANIFEST.json` without `snapshot_digest` = `38170a79aad8559dcbac3ce4a2cd90c8a635c34a85c539a449bd9f755a6b1d14`, matching both `MANIFEST.json` and `REVIEW-BRIEF.json`.
- `DELIVERY-MANIFEST.json` verification on the snapshot root using `aes.evidence.verify_manifest`: `ok=true`, `file_count_manifest=774`, `files_verified=774`, with 0 missing, 0 unlisted, 0 hash mismatch, 0 byte mismatch, 0 unsafe paths, 0 duplicates, and `errors=[]`. The 3 excluded harness files are `DELIVERY-MANIFEST.json`, `MANIFEST.json`, and `REVIEW-BRIEF.json`.
- Recomputed candidate/build subject digest over the 176 subject files using the runner exclusion rules (`git ls-files -co --exclude-standard` from the live AES worktree, hashing the corresponding snapshot files; all 176 selected files were byte-identical): `e51e8be835872da269bfab213ed4d6c5d0c2d7d5f8faffc28172f57c74d89fd3`, matching brief, binding, ledger, run summary, and every raw record.
- Recomputed scope digest `45a8bbc7389bc7fd31a20c9705bd92049ec70a46217150dc8a2df42d8cab5012`, oracle digest `f8982854b8a15aa6e00ec4c1e67a33bd5d0ac155aa8d87633cbcb79398bd1641`, ledger digest `437446a99d7d699a7269f1ff07d72193f69c2c8c2b45b60d65847124c4b84e71`, and plan digest SHA-256(`AMBP/sources.json`) `d2f606f08150dae9210dc374e0ff7d423eafea6b787e8ff2c793e4d03c7182a6`; all match the brief, binding, ledger, and run summary. Recomputed binding digest `3c431b52b9bb169bc00038265c4f503c24174b59517d2e942c71c9d68d6d97de` matches `binding.json`.

## 2. Scope, exact case set, and raw executions

- `validate_scope_contract(scope) == []`; `validate_oracle_lock(oracle, scope) == []`.
- Scope has exactly 20 REQUIRED outcomes, exactly `OUT-REQ-AES-073` through `OUT-REQ-AES-092`, matching the brief. No optional/deferred outcome is used to mask a required one.
- Scope required cases, oracle cases, ledger rows, and raw directory each contain exactly 38 unique IDs, exactly `AC-AES-118` through `AC-AES-155`; no extras or omissions.
- Ledger flags: kind `AES_VERIFIED_EXECUTION_LEDGER`, `structural_projection=false`, `mission_id=AES`, `plan_revision=11`, `blocking_findings=[]`, `unknown_effects=[]`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- All 38 ledger rows are `PASS` with `exit=0`, kind `EXECUTION`, matching outcome/assertion/test node/argv, repo-relative `raw_ref` and `producer_receipt_ref`, matching `raw_sha256`, and bound scope/oracle/subject/build digests and plan revision 11.
- All 38 raw files exist and match their ledger SHA-256; each has kind `AES_VERIFIED_EXECUTION_RAW`, matching case/assertion/test node/argv, `exit=0`, empty `stderr`, passing pytest stdout ending in `[100%]`, matching digests, and `claim_ceiling=TEST_ENV_ONLY`. No failed, skipped, synthetic, or structural raw was substituted.

## 3. Required structural and evidence checks

- Read-only snapshot pytest rerun with `python -B -m pytest -q -p no:cacheprovider` ran 9 pure tests and passed 9/9 with exit 0. Snapshot stayed at 777 files with 0 `.pyc` and no cache directories.
- AC-AES-154 (`test_fsar_finding_to_repair_validation`) passed: a well-formed FSAR finding with repair task, Main owner, affected outcome, and regression case validates cleanly, while missing regression, wrong owner, and unknown repair task are rejected with the expected error tokens.
- AC-AES-152 (`test_ci_workflow_and_readback_contract`) passed: workflow/readback contract is valid, LKG is present, install probe reports tree match, and listed non-mutable delivery manifest files exist and match their manifest hashes. Independently, `verify_manifest` verified all 774/774 delivery rows.
- Recomputed `loop_audit.audit_loop(snapshot)` matches the stored `evidence/r11/loop-audit.json` on `ok`, `status`, `authority`, `can_accept_mission`, `errors`, and all checks: `ok=true`, `status=STRUCTURAL_PASS_ONLY`, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`, `errors=[]`, and `dop/rcc/trc/jit/edl/fsoc` all true. It is not treated as mission acceptance evidence.
- Strict TRC consumption passes all 8 tools (`openspec`, `mise`, `rea`, `zizmor`, `node`, `python`, `pytest`, `git`): each strict evaluation returns `ok=true` with zero errors, `consumed_by=["T86"]`, no `T84`, and an existing consumption reference.
- All 3 SBB decision records `DSBB-R11-01..03` validate against the task DAG with no errors and their IDs are present in `AMBP/bundle/packs/03-architecture-contracts.md`.
- EDL report: `status=IMPROVED`, `same_oracle=true`, `same_oracle_basis=sha256_equal_before_after_oracle_files`, version `0.10.0`, AMBP revision `2026.12.22-r11`, 2 actual/2 repaired defects, 0 regression failures; wall time, tokens, cost, and owner interventions remain `NOT_MEASURED`.
- Install/LKG: `release/aes-0.10.0-plugin.zip` is 343,480 bytes with SHA-256 `41f2f69676bbafac6bbe9c8b51043feffa11aae1a02ae37f74cb029acd602714`, matching `install-probe.json`; its 72 archive members match `plugin-dist` by exact path set and SHA-256. `release/aes-0.9.0-plugin.zip` is present (279,990 bytes, SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`), with `tree_match=true` and `lkg_present=true`.
- Secret-scan receipt reports 755 files scanned, `findings=[]` / `findings_count=0`, `exact_token_check=CHECKED`, `ok=true`; the associated secret-scan/historical-preservation test passed, with LKG hash preserved.

## 4. BF-05 closure and blocker status

- `scripts/e2e_mission_acceptance.py` now reads the current `ledger_meta.state_revision` from the state database after the first `verify_accept` call, copies the acceptance receipt, sets `expected_state_revision` to that refreshed revision, removes and recomputes the receipt digest, writes the rebuilt receipt, and invokes the second `verify_accept`.
- In `src/aes/orchestrator.py`, the CAS check runs first against that refreshed revision, which equals the post-first-call `state_revision`; the MISSION binding id is derived from mission/scope/subject/build/plan/oracle rather than the acceptance digest. The second call therefore reaches the existing-binding lookup, finds the ACCEPTED mission binding, and returns `reused=true` without a stale-revision conflict.
- This closes the sole round-3 blocker BF-05. Prior BF-01 through BF-04 remain closed. No new concrete blocker was found across the manifest, digest, exact-set, raw execution, AC154/AC152, loop audit, 8-tool strict consumption, SBB, EDL, install/LKG, secret-scan, or idempotence code-path checks.

## 5. Verdict

All 20 required outcomes and all 38 required cases are supported by exit-0 PASS raws and a verified immutable snapshot; structural audits and packaging/secret checks pass; BF-05's stale revision reuse defect is fixed by the refreshed-revision replay logic. With no new blocker, the independent full-scope verdict is **ACCEPT**, subject to the explicit local claim ceiling `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` and `host_authenticity_verified=false`.
