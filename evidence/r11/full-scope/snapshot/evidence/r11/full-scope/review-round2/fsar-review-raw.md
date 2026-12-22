# FSAR Independent Full-Scope Review Raw (Round 2)

- Reviewer context: `fsar-r11-distinct-02`
- Mission: `AES`
- Frozen snapshot: `C:\Projects\Agent_Workspace\AES_Workspace\AES\evidence\r11\full-scope\snapshot`
- Review mode: independent, read-only inspection; only `fsar-review-raw.md` and `fsar-review.json` were written.
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Conclusion: **FAIL**

## 1. Frozen snapshot and digest verification

Read `REVIEW-BRIEF.json`, `MANIFEST.json`, `AMBP/full_scope/scope.json`, `AMBP/full_scope/oracle-lock.json`, `evidence/r11/full-scope/ledger.json`, `binding.json`, `run-summary.json`, all 38 raw records, `AMBP/sources.json`, toolchain/SBB/EDL/loop/install/release artifacts, and the full-scope runtime/tests.

- Recomputed `snapshot_digest` as SHA-256 of canonical JSON (`ensure_ascii=False`, sorted keys, compact separators) of `MANIFEST.json` without `snapshot_digest`: `71288d596faa8bf2d82d28be259a8f34badd9f71ebfad928da598f4a40b4ed97`. It equals `MANIFEST.snapshot_digest` and `REVIEW-BRIEF.snapshot_digest`.
- `MANIFEST.json` lists 769 unique files. All 769 exist in the snapshot; all byte sizes and SHA-256 values match (0 missing, 0 bad). The only extra files in the snapshot root are the review harness files `MANIFEST.json` and `REVIEW-BRIEF.json`.
- Recomputed `candidate_digest`/`build_digest` over the 176 subject files using the runner's exclusion rules: `d96c5d6030b6235f0c10b3c4debf0f396c3e2906c688682ed935e9786859e6e9`; matched `REVIEW-BRIEF`, `binding`, `ledger`, and `run-summary`.
- Recomputed scope digest: `45a8bbc7389bc7fd31a20c9705bd92049ec70a46217150dc8a2df42d8cab5012` (equals scope contract digest, brief, oracle scope digest, binding, ledger, and every raw record).
- Recomputed oracle digest: `f8982854b8a15aa6e00ec4c1e67a33bd5d0ac155aa8d87633cbcb79398bd1641` (equals oracle contract digest, brief, binding, ledger, every raw).
- Recomputed ledger digest: `4185184854885fa4621f0602ffb4ba4fee373f32a59a7414d46b6d719fd573dd` (equals ledger field, brief, binding, run summary).
- Recomputed binding digest: `4d2e5f62dd539c8770fe5423bbed5a7b6615798bd1ba34447b2e82f2084668ae` (equals `binding_digest`).
- `plan_digest` = SHA-256(`AMBP/sources.json`) = `d2f606f08150dae9210dc374e0ff7d423eafea6b787e8ff2c793e4d03c7182a6`; `plan_revision` = `11`; all match brief, binding, and ledger.

## 2. Scope / Oracle / ledger / raw exact-set verification

- `validate_scope_contract(scope)` and `validate_oracle_lock(oracle, scope)` both return `[]`.
- Scope contains 20 outcomes, all `REQUIRED`, exactly equal to the 20 `REVIEW-BRIEF.required_outcomes` (`OUT-REQ-AES-073` through `OUT-REQ-AES-092`).
- Required-case union from scope, oracle case set, and ledger case set each contain exactly 38 unique IDs: `AC-AES-118` through `AC-AES-155`; no duplicates, extras, or omissions.
- Ledger: `kind=AES_VERIFIED_EXECUTION_LEDGER`, `structural_projection=false`, `blocking_findings=[]`, `unknown_effects=[]`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- All 38 raw files exist in both snapshot and live evidence, are byte-identical, and match the ledger `raw_sha256`. Every raw has `kind=AES_VERIFIED_EXECUTION_RAW`, matching case/assertion/test node, `exit=0`, empty `stderr`, passing stdout, matching scope/oracle/subject digests, and `claim_ceiling=TEST_ENV_ONLY`.
- Every ledger row is `status=PASS`, `exit=0`, `kind=EXECUTION`, with matching `assertion_id`, `producer_receipt_ref`, `raw_ref`, `raw_sha256`, `outcome_id`, subject/build/scope/oracle digests, and `plan_revision=11`.
- New `AC-AES-154` maps to `tests/test_ambp_r11_upgrade.py::test_fsar_finding_to_repair_validation#AC-AES-154`; its raw exists and is `exit=0` PASS.
- Read-only evaluation of actual scope/oracle/ledger/binding against the snapshot root using a structurally valid in-memory review returned `ok=true`, `status=FULL_SCOPE_ACCEPTED`, `errors=[]`, `remaining_outcomes=[]`, 20 required outcomes / 38 required cases.

## 3. Prior findings and other required checks

### BF-01 — closed for AC-AES-154
- `src/aes/full_scope.py` now defines `validate_fsar_findings` and `plugin-dist/aes/runtime/src/aes/full_scope.py` is byte-identical.
- `test_fsar_finding_to_repair_validation` exercises a valid finding record and rejects missing/empty regression, wrong repair owner, and unknown repair task; `AC-AES-154` raw is PASS. The validator is standalone rather than called by `evaluate_execution`, but the mapped acceptance assertion now has real supporting behavior and raw evidence.

### BF-04 — closed for working-tree snapshot completeness
- All 769 listed repo working-tree files are present and hash-verified, including `.codex/agents/aes_scope_reviewer.toml`, scope/oracle, toolchain, release ZIP, delivery manifest, release receipt, EDL raw files, and all 38 execution raws. (Git metadata `.git` is not part of the manifest.)

### Loop audit / toolchain / SBB / EDL / secret / install probe
- Read-only `loop_audit.audit_loop(snapshot)` returns `ok=true`, `status=STRUCTURAL_PASS_ONLY`, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`, `errors=[]`; checks `dop`, `rcc`, `trc`, `jit`, `edl`, `fsoc` are all true, matching stored `evidence/r11/loop-audit.json`.
- Strict TRC validation passes 8/8 tools (`openspec`, `mise`, `rea`, `zizmor`, `node`, `python`, `pytest`, `git`), all ACTIVE with the declared pins, downstream `consumed_by=["T86"]`, and `T84` excluded from consumption. Strict capability routing passes T86: 14 considered, 9 INVOKED, 5 NOT_TRIGGERED, 9 consumed.
- All 3 `SBB_DECISION_RECORD` entries (`DSBB-R11-01..03`) validate with no errors against tasks/root, and their IDs/output digests appear in `AMBP/bundle/packs/03-architecture-contracts.md`.
- EDL report is `IMPROVED`, `same_oracle=true`; before/after/r11 oracle files all hash to `9600c4d0222848553388f34edbb0a3db9fb1a7bc89192ed36fc67af4a8d78b47`; D3/D4 red/after raws exist; missing cost/time/token fields are `NOT_MEASURED`. Secret scan reports 0 findings.
- `release/aes-0.10.0-plugin.zip` is 343248 bytes with SHA-256 `e2865e6311e1603e6b7c0fec5da4c4bc277f9b556bf8f85518c0a95f5d56f713`; all 72 archive members match `plugin-dist/aes` by path and SHA-256 (0 missing/extra/mismatch). `install-probe.json` matches the archive and reports `tree_match=true`, `mismatches=[]`. LKG `release/aes-0.9.0-plugin.zip` is present (279990 bytes, SHA-256 `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224`), matching r10 evidence.
- `RELEASE-RECEIPT.json` has `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`, `remote_delivery_state=PENDING_AFTER_MISSION_ACCEPTANCE`. Per the requested staging, missing remote push/tag/Release/readback is **not** treated as an FSAR precondition.

## 4. Blocking findings

### BF-02 (manifest portion remains open)
- Frozen-snapshot CLI `verify-manifest` result: `ok=false`, `file_count_manifest=833`, `files_verified=768`, `missing=65`, `unlisted=2`, `hash_mismatch=0`, `bytes_mismatch=0`. The 65 missing entries are 2 prior `evidence/r11/full-scope/fsar-review*` files plus 63 files under `evidence/r11/full-scope/snapshot/...`; the 2 unlisted entries are the snapshot harness `MANIFEST.json` and `REVIEW-BRIEF.json`.
- Live workspace CLI `verify-manifest` also fails: `ok=false`, `files_verified=777/833`, `missing=2`, `unlisted=710`, `hash_mismatch=54`, `bytes_mismatch=12`.
- AC-AES-152's test loop verifies only 725 entries and skips 108 entries. Its skip condition is the entire prefix `evidence/r11/full-scope/` (63 old snapshot entries, 38 raw, binding, ledger, run-summary, review entries) plus `evidence/r11/loop-audit.json` and `evidence/r11/pytest-aes.txt`. It does not call `verify-manifest`, does not detect the 65 missing entries, and therefore cannot support the claimed CLI verification `833/833`.
- Install-probe, ZIP tree match, and LKG evidence pass; the manifest verification portion of OUT-REQ-AES-088/OUT-REQ-AES-090 does not.

### BF-03 (E2E Mission Gate runner not functional)
- `scripts/e2e_mission_acceptance.py` performs a precheck with `full_scope.evaluate_execution(..., root=ROOT)`. With the required `review.raw_ref="fsar-review-raw.md"`, `_safe_raw` resolves `ROOT/fsar-review-raw.md`, while the review raw is required to be at `ROOT/evidence/r11/full-scope/fsar-review-raw.md`; therefore the precheck produces `FSAR:RAW_REF_MISSING` and exits before `verify_accept`.
- Even if that path issue were corrected, the script's temporary directory receives only a copy of `fsar-review-raw.md` (`scripts/e2e_mission_acceptance.py` lines 40-44). `orchestrator.verify_accept` sets `base_dir` to the acceptance file's parent directory (`src/aes/orchestrator.py` line 984) and evaluates the full-scope bundle with `root=base_dir` (lines 1041-1043). The ledger's 38 raw refs are `evidence/r11/full-scope/raw/AC-*.json`, none of which exist in the temporary directory, so evaluation yields 38 `AC-AES-*:RAW_REF_MISSING` errors and cannot raise a Mission acceptance to `MISSION_ACCEPTED`.
- A read-only in-memory simulation against a root lacking the raw tree returned 39 errors (38 case `RAW_REF_MISSING` plus review raw missing); the actual temp directory copies only the review raw, leaving the 38 ledger raw errors. Thus `AC-AES-145`/OUT-REQ-AES-082 still lacks a working real-evidence Mission Gate E2E path.

## 5. Verdict

Two concrete blockers remain: BF-02 manifest verification does not pass and is not actually verified by AC152, and BF-03 E2E Mission Gate script cannot resolve the actual ledger raws (and initially the review raw) under its chosen root. **Verdict: FAIL.**
