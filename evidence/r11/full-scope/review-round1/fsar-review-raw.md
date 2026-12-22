# FSAR Independent Full-Scope Review Raw

- Reviewer context: `fsar-r11-distinct-01`
- Mission: `AES`
- Snapshot: `C:\Projects\Agent_Workspace\AES_Workspace\AES\evidence\r11\full-scope\snapshot`
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Review mode: independent, read-only inspection; no repair, no Oracle/scope/ledger/terminal-state edits.
- Conclusion: **FAIL**

## 1. Snapshot and digest verification

Read `REVIEW-BRIEF.json`, `MANIFEST.json`, scope, oracle lock, binding, ledger, run summary, all 38 raw files, AMBP sources/acceptance, SBB decisions, toolchain, loop audit, EDL report/red-after artifacts, secret scan, FSAR role TOML, and the snapshot source/tests.

Verified with canonical JSON (UTF-8, `ensure_ascii=False`, sorted keys, separators `(',', ':')`, SHA-256):

- `snapshot_digest` = `98b0b3c3628593b2e279afe1207cca955788f28136a50006e9cc122d03f7e151`; equals `REVIEW-BRIEF.json` and recomputed `digest_without(MANIFEST, "snapshot_digest")`.
- MANIFEST lists 61 files; all 61 exist in the snapshot, byte sizes match, and every file SHA-256 matches. No unlisted source/evidence file exists in the snapshot except `MANIFEST.json` and `REVIEW-BRIEF.json`.
- Recomputed scope digest `45a8bbc7389bc7fd31a20c9705bd92049ec70a46217150dc8a2df42d8cab5012` matches scope `contract_digest`, brief `frozen_scope_digest`, oracle `scope_digest`, binding `scope_digest`, and ledger `scope_digest`.
- Recomputed oracle digest `56e761e708e8c1b0b8ae5f3003419e1f301cebbe9da34f9042c5e2af9e487971` matches oracle `contract_digest`, brief `oracle_digest`, binding, and every ledger/raw oracle binding.
- Recomputed ledger digest `cb74a27b16e95d44bbd9911efe8c407e4ea3bcea49611ee743b5feadef710f7a` matches ledger `ledger_digest`, brief, binding, and run summary.
- Recomputed binding digest `1e8f9daf21c4596b33612fab88c0ae3fe4118ecf6daacdbf80b04261fab69338` matches `binding_digest`.
- `plan_digest` = SHA-256 of `AMBP/sources.json` = `49d803988faac8888326162803b3f1c4e6c42ad9f320c601df217c55dfb9b685`; `plan_revision` = `11`.
- Brief `candidate_digest` / `build_digest` = `f7c32667e0cbf3894e747d2ba32b4abae323a879db4d9078cacb37ceee887c06`; matches binding and ledger subject/build fields and run summary subject digest.
- Main `full-scope/{binding,ledger,run-summary}.json` byte-hash-equal their snapshot copies.

## 2. Scope / Oracle / ledger / raw exact-set and per-case checks

- `scope.json`: 20 outcomes, all `necessity=REQUIRED`; IDs exactly equal the 20 IDs in `REVIEW-BRIEF.required_outcomes`.
- Required case union from scope: 38 unique cases, exactly `AC-AES-118` through `AC-AES-155`; exactly equal to oracle case set and ledger case set; no duplicates, extras, or omissions.
- Oracle: 38 cases, all `kind=EXECUTION`, each with outcome, assertion ID, and test node; oracle digest and binding valid.
- Ledger: 38 unique case rows, all `status=PASS`, all `exit=0`, all `kind=EXECUTION`, no `structural_projection` or `synthetic`, `blocking_findings=[]`, `unknown_effects=[]`, `claim_ceiling=TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- Every ledger row has non-empty `outcome_id`, `assertion_id`, `subject_digest`, `build_digest`, `oracle_digest`, `scope_digest`, `plan_revision`, `producer_receipt_ref`, `raw_ref`, `raw_sha256`; all bindings equal oracle/binding values.
- All 38 raw files exist in snapshot and main evidence dir; snapshot/main raw copies are byte-identical. Each raw SHA-256 equals the corresponding ledger `raw_sha256`. Each raw has `kind=AES_VERIFIED_EXECUTION_RAW`, matching case/assertion/test node, `exit=0`, empty stderr, matching scope/oracle/subject digests, and stdout with a passing `.` progress mark.
- Raw/ledger argv is `["python","-B","-m","pytest","-q","-p","no:cacheprovider", <test_node>]`, with a real existing pytest node. Note: this literal is normalized (`python`) by `scripts/full_scope_gate.py`; the subprocess was invoked with `sys.executable`, so it is semantically executable but not a verbatim capture of the OS argv.
- `loop_audit.json`: `status=STRUCTURAL_PASS_ONLY`, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`, 8 active tools, 20 required outcomes, no errors.
- Toolchain: 8 qualified obligations/realizations (`openspec`, `mise`, `rea`, `zizmor`, `node`, `python`, `pytest`, `git`), all ACTIVE with T86 downstream consumer receipts and T84 excluded from `consumed_by`.
- SBB: 3 `SBB_DECISION_RECORD` entries (`DSBB-R11-01..03`) with required fit-gap/authority/consumer/rollback/output-digest fields.
- EDL: report status `IMPROVED`, D3/D4 red and after raw text present, same-oracle SHA-256 fields equal, null measurements are `NOT_MEASURED`.
- Secret scan: 0 findings; pytest outputs: AES 249 passed/2 skipped, CKRS 45 passed, PA green.
- Governance: Owner authorization r13 present; `.codex/agents/aes_scope_reviewer.toml` requires fresh context/read-only/no repair; loop audit remains structural only; profile/lock assert single Owner/Main and zero new runtimes/schedulers.

## 3. Blocking findings

### BF-01 — OUT-REQ-AES-084 / AC-AES-154 has no supporting acceptance assertion
- Oracle maps `AC-AES-154` to `tests/test_ambp_r11_upgrade.py::test_fsar_role_and_r11_scope_evidence_exists`, the same test node already used for `AC-AES-146`.
- That test (lines 557-565) only checks that the agent TOML exists and contains `Full-Scope`/`read-only`/`Never`, and that scope/oracle files exist and validate. It does not exercise finding-to-repair outputs (`covered_outcomes`, `missing_outcomes`, `unsupported_acceptances`, `blocking_findings`, affected outcomes, repair tasks, regression), Main-only writing, self-signed Mission rejection, or fail-closed behavior when a finding lacks affected outcome/repair/regression.
- Source `full_scope.py` has no repair-task/affected-outcome/regression validation path; it only rejects truthy `blocking_findings`/`unsupported_acceptances`/`missing_outcomes`.
- Therefore the ledger `PASS` for AC-AES-154 does not support acceptance of OUT-REQ-AES-084, and `unsupported_acceptances` includes `AC-AES-154`.

### BF-02 — OUT-REQ-AES-088 / OUT-REQ-AES-090 (AC-AES-150, AC-AES-152) release and readback evidence is incomplete
- `evidence/r11/RELEASE-RECEIPT.json` (present in the repo but omitted from the frozen snapshot manifest) states `install_probe: PENDING_FINALIZATION` and `manifest_verification: PENDING_FINALIZATION`.
- `test_release_version_profile_lock_and_manifest` only checks version/profile/lock, ZIP existence, and that `DELIVERY-MANIFEST.json` has relative paths and two named entries; it does not verify all manifest SHA-256 values, install-probe tree match, or LKG rollback.
- `test_ci_workflow_and_readback_contract` only checks workflow text and two receipt fields; it does not evidence actual commit/push, annotated tag, GitHub Release/assets, remote main/tag/CI readback, or historical protection for r11.
- No r11 remote readback artifact is present in the frozen snapshot/evidence set. Therefore AC-AES-150 and AC-AES-152 are unsupported acceptance cases for these required outcomes.

### BF-03 — OUT-REQ-AES-082 positive Mission Gate/DF coverage is synthetic and omits Deliver
- `_bundle` / `_mission_receipt` in the test file construct synthetic bytes (`raw content {"ok": true}`) and synthetic subject/oracle/plan digests; `_mission_receipt` forces binding identities to fixtures.
- `test_mission_gate_accepts_verified_full_scope_and_idempotent`, `test_dogfood_positive_full_scope_and_regression`, and related positive tests validate gate logic against those synthetic fixtures, not a full-scope bundle built from real verified execution raws.
- No test/evidence demonstrates the required “一次性 MISSION_ACCEPTED 與 Deliver” on real full-scope evidence. Thus AC-AES-145's PASS does not support OUT-REQ-AES-082's positive real-evidence/Deliver claim.

### BF-04 — Frozen snapshot is not self-contained for several acceptance assertions
- The manifest's 61-file snapshot omits files directly read by the mapped tests and required by the scope, including `.codex/agents/aes_scope_reviewer.toml`, `AMBP/blueprint/*`, `AMBP/bundle/*`, `AMBP/r11/TOOLCHAIN-COVERAGE.tsv`, `core/AES.lock.json`, `release/aes-0.10.0-plugin.zip`, `DELIVERY-MANIFEST.json`, `RELEASE-RECEIPT.json`, and EDL dogfood red/after files.
- Raw records show `cwd` pointing to the live AES workspace, and `test_*` nodes depend on files outside the snapshot. Those assertions cannot be independently reproduced solely from the immutable snapshot, weakening the required read-only snapshot isolation.
- Repair: include every referenced acceptance input/evidence artifact in the frozen manifest (or re-run and bind tests entirely inside the snapshot), then recompute snapshot/candidate/ledger/binding digests.

## 4. Verification conclusion

The mechanical exact-set, digest, ledger-to-raw binding, and structural governance checks are internally consistent. However, the acceptance package has concrete unsupported required outcomes (notably OUT-REQ-AES-084, OUT-REQ-AES-088, OUT-REQ-AES-090, and the real-evidence/Deliver portion of OUT-REQ-AES-082) and a non-self-contained frozen snapshot. Under the FSAR rule, any blocking finding requires non-ACCEPT. **Verdict: FAIL.**
