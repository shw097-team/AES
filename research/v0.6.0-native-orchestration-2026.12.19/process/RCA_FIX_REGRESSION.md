# Fresh Review, RCA, Fix and Regression Record

## Review round 1 (two fresh-context read-only subagents)

- Reviewer A (`01a28c2f-5bdc-7cd0-bfbc-f1a30c6e004d`): NOT ACCEPT — 4 P1 / 4 P2.
- Reviewer B (`01a28c2f-5c42-7481-82d8-6bdc2131531c`): REJECT — 3 P0 / 6 P1 / P2.
- Report snapshot reproduced with 111 tests before fixes (104 legacy + 7 initial v0.6 tests).

### Findings and RCA → fixes → regression

| Severity | Finding | Root cause | Fix | Regression evidence |
|---|---|---|---|---|
| P0-1 | Host receipt verifier accepted unsigned arbitrary shape without run binding/events | Receipt checked only a few nonempty fields | Require `--run-dir`, `run_binding` hashes, actual `execplan.json` digest, allowed goal states/tool role, min lanes 2..4, spawn/wait/close event linkage; default returns `UNVERIFIED_HOST_RECEIPT`; `--local-test-env-only` only gives explicit `LOCAL_TEST_ENV_ONLY` structural gate and `host_authenticity_verified=false` | `test_v06_host_receipt_verify_binds_run_and_fails_closed` + closeout negative gates |
| P0-2 | `research-closeout` wrote receipt after manifest verify, immediately invalidating manifest | Manifest scan did not exclude closeout control file | `artifacts.py` excludes `closeout-receipt.json` as manifest control; manifest records `control_files_excluded`; test reruns `manifest-verify` immediately after closeout | `test_v06_research_closeout_gates_manifest_stability_and_path_safety` |
| P0-3 | NEEDS_SCOPE / zero query ledger could still close out PASS | Closeout did not gate on brief status or ledger count | Add scope gate and >=1 query-ledger gate; non-zero `NO_QUERY_LEDGER` / `BRIEF_SCOPE_NOT_RESOLVED` | `test_v06_needs_scope_cannot_closeout`; closeout zero-ledger case |
| P1-1 | Bootstrap hid NEEDS_SCOPE in compact receipt | No status propagation / gate before JIT/lane creation | Write brief only and return non-zero `NEEDS_SCOPE` with no executable actions/lanes | `test_v06_bootstrap_missing_scope_is_nonzero_and_non_executable` |
| P1-2 | `search-batch` hit/no-match wrong; 1..8 weakened 2..8 contract; dedupe truncation hidden; failed run left output | Counted operation_status instead of hits; created out before validation; ignored locator truncation | Count hits by findings_total; no-match by success+0; enforce 2..8; atomic temp dir + rename/cleanup; explicit `dedupe_source_truncated`/`dedupe_complete` and `null` count when truncated | `test_v06_search_batch_writes_ledgers_dedupes_and_reports_no_match` |
| P1-3 | Mandatory native orchestration not enforced in closeout | Closeout accepted no orchestration receipt | Closeout requires run-bound receipt; default rejects unsigned as `HOST_AUTHENTICITY_UNVERIFIED`; local TEST_ENV_ONLY must be explicit | closeout missing receipt / unsigned receipt negative tests |
| P1-4 | Docs/VERSION contradicted runtime version | Historical v0.5 text left unqualified | Add branch notes; update AGENTS/README/STATUS/RELEASE-STATUS/RESUME/CLOSEOUT/HANDOFF/VERSION current_checkout; keep v0.5 history labeled | `rg` contradiction audit; `version` reports 0.6.0 candidate_release |
| P1-5 | OpenSpec tasks checked before evidence existed | Premature checkbox update | T05-T07 remain unchecked until verification/evidence/push readback exists | final evidence files and readback commit |
| P1-6 | First full run hit two environment-only Windows failures | Long temp path / sandbox denied junction creation | Use short `CKRS_Workspace\ptmp` and approved elevated execution for the existing junction test; no security test weakened | final full suite 114 passed in 152.95s |
| P2 | Manifest-out could overwrite custom receipt/control files | Only reserved basenames checked | Restrict `--manifest-out` to `delivery-manifest.json` inside run dir and reject report/brief/receipt collision | manifest-out path-safety test cases |
| P2 | Short-fast O5 could sit READY while state COMPLETE | No explicit material-claim trigger state | Auto `NOT_TRIGGERED` when not triggered; `material_claims=true` re-requires O5 and prevents skip; monotonic trigger | `test_v06_short_fast_o5_completion_and_material_trigger` |
| P2 | Lane prompts lacked scope/claim slice | ExecPlan lanes did not carry slice data | Add `scope_slice`/`claim_slice` to ExecPlan lanes and lane prompts/hash | `test_v06_research_bootstrap_creates_goal_execplan_lanes_and_jit` |
| P2 | CI did not run new test file | Workflow list unchanged | Add `tests/integration/test_v060_native_orchestration.py` to workflow regression step | `.github/workflows/validate.yml` |

## Review round 2

- Reviewer `01a28c3e-21a1-7752-bc66-0c63b1f0e643`: NEEDS_FIX — manifest-out could target custom receipt; unsigned receipt still returned local PASS; residual version wording.
- Fixed: only `delivery-manifest.json` allowed and collision checks; default host receipt/closeout fail closed `UNVERIFIED_HOST_RECEIPT`; explicit `--local-test-env-only` produces `LOCAL_TEST_ENV_ONLY_*` scope only; docs updated.

## Review round 3

- Reviewer `01a28c44-4201-7682-bb54-93689bef9a5f`: NEEDS_FIX — CLOSEOUT/HANDOFF historical lines still appeared unqualified.
- Fixed with branch notes and explicit v0.5 historical qualification; contradiction scan clean.
- No open P0/P1 after final patch; remaining limitations are documented below and in V0.6-CANDIDATE.md.

## Final verification

- `pytest-v060.txt`: 10 passed in 20.59s.
- `pytest-final.txt`: 114 passed in 152.95s (104 legacy + 10 new v0.6 tests).
- AMBP self-check: 0 errors; AMBP compile digest `deb3490e11728962f6805c69b3cd2b28792e4382d9d53cbf29acfb5fa14885a8`.
- No `main`, tag, v0.5 artifact, or frozen evidence modified.
