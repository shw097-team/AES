# Fresh Independent FSAR Review — AES v1.0.0 / AMBP 2026.12.23-r14 (Round 2)

## 1. Review identity and scope

- Reviewer context: `fresh-fsar-r14-v1-round2` (independent, fresh, read-only FSAR)
- Maker context: `main-aes-v1`
- Repository: `C:\Projects\Agent_Workspace\AES_Workspace\AES`
- Branch: `research/aes-v1.0.0-fullstack-2026-12-23`
- Target HEAD: `5f5e933f5705c94b60fd7de1495334ceb0cef7ae`
- Working tree at review start: `M evidence/v1/delivery/remote-readback.json` only (pre-existing, not modified by reviewer)
- Write scope used by reviewer: only `evidence/v1/review/fsar-raw.md` and `evidence/v1/review/reviewer-output.json`
- Claim boundary: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; CEE `DESCRIPTIVE_ONLY`; external independent evaluation / J5 host signature / license selection are non-blocking optional and were not treated as blocking.

Expected vs recomputed digests at target HEAD:

| Digest | Expected | Recomputed | Match |
|---|---|---|---|
| subject_digest | `cc956bc82cc2d358e7ab83fb23dd169506b5d60f693671c5ced3682e49f722c7` | `cc956bc82cc2d358e7ab83fb23dd169506b5d60f693671c5ced3682e49f722c7` | YES |
| plan_digest | `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96` | `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96` | YES |
| oracle_digest | `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` | `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` | YES |

## 2. Commands and results

Environment for Python/pytest: `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`.

1. Requested v1 test command (from `AES/`, with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`):
   ```
   python -B -m pytest -q -p no:cacheprovider v1/tests --ignore=v1/tests/test_req_130_positive.py --ignore=v1/tests/test_ambp_v1_final_audit.py
   ```
   Result: exit code 0; 51 tests passed (55 collected in `v1/tests`, minus 1 `test_req_130_positive` and 3 `test_ambp_v1_final_audit` tests that depend on the final review receipt). Output: 51 dots, `[100%]`.

2. Test node existence:
   `python -B -m pytest -o addopts='' --collect-only -q -p no:cacheprovider v1/tests`
   Result: 55 tests collected. All 51 `AC-AES-178..228` oracle test nodes from `AMBP/full_scope/oracle-lock.json` exist as real file::function nodes (51 cases, 51 unique, 0 missing).

3. Targeted legacy/regression tests:
   `python -B -m pytest -o addopts='' -q -p no:cacheprovider tests/test_ambp_r12_upgrade.py::test_r12_revise_plan_revokes_stale_execution tests/test_vnext_runtime.py::test_plan_binding_cas_invalidation_and_tamper v1/tests/test_req_112_positive.py v1/tests/test_req_112_negative.py`
   Result: 4 passed in 1.09s.

4. Manifest / CLI:
   - `python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .` -> `ok: true`, `files_verified: 1256`, `missing: []`, `hash_mismatch: []`, `errors: []`.
   - `python -B -m aes version` -> product AES, version 1.0.0, AMBP 2026.12.23-r14, profile aes-joint.
   - `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs` -> `ok: true`; bundle digest `3bfb9bf...` files_verified 6; v1_live_bindings PASS with matrix_digest `224369154bf1c6402e3e2467565b09de9af22ddd3e0523ed259a50e69f853295`.

5. In-memory audit/binding recomputation (no repo writes):
   - `v1_audit.audit_subject_binding(ROOT)` returned expected subject/plan/oracle digests.
   - `binding_v1.check_live_bindings(ROOT, ROOT.parent, require_release_zip=True)` -> ok true, errors [], matrix_digest `224369154bf1c6402e3e2467565b09de9af22ddd3e0523ed259a50e69f853295`, matching `evidence/v1/audits/drift.json` metrics.matrix_digest and binding.
   - Recomputed all 13 audit functions in memory with current binding and `canonical_digest`: **13/13 receipts are byte-identical to committed `evidence/v1/audits/*.json`**.
   - `summary.json` digest valid; summary binding matches; `ok: true`.
   - `final_gate(ROOT)` before final review artifacts: `ok: false`, errors `['FRESH_REVIEW_MISSING']` only (expected pre-review; no stale/binding/blocker errors).
   - `checker_negative_tests` rerun in a temporary root: `ok: true`; baseline pass true and missing_audit / stale_binding / blocking_audit / reject_review / self_review all rejected.
   - Matrix stability simulation: removing/altering `aes.commit` and `aes.tree` leaves `matrix_digest` unchanged; recomputing canonical digest over matrix excluding commit/tree equals committed `matrix_digest`.

6. Security scan in memory:
   `security_v1.scan_files(ROOT)` -> `ok: true`, `files_scanned: 1231`, `findings: []`.

7. Count / bundle checks:
   - `scope_v1.validate_scope_counts(AMBP)` -> `ok: true`; counts requirements 130, dag 208, acceptance 228, workstream_rows 89, named_workstreams 78, gates 11, tools 229, cr 20, adr 30.
   - `compiler_v1.validate_bundle_v1(AMBP/bundle)` -> ok true; bundle_digest `3bfb9bf05124b225904afa37799c16b7329733fbdec2563c053c5d0099d4dde4`; content_digest `911fe03d0b23c23d9cd2c82988c2a55271b7d5ebfa61f7045c88b5c665407b39`.
   - All 228 acceptance rows status `PASS_TESTED`; AMBP/full_scope scope outcomes: 24 REQUIRED + 106 inherited = 130; oracle 51 cases (all EXECUTION).

## 3. Prior blocking findings remediation verification

| Prior BF | Verdict | Verification at source/evidence level |
|---|---|---|
| BF-01 stale/unbound audit state | FIXED | `v1_audit.audit_subject_binding`; `run_audits` embeds binding in every receipt and summary; `final_gate` rejects `AUDIT_SUMMARY_STALE_OR_FAILED`/`AUDIT_STALE_BINDING` and validates receipt + summary digests. Recomputed all 13 audits at HEAD: no mismatches; drift matrix_digest `224369154bf1c6402e3e2467565b09de9af22ddd3e0523ed259a50e69f853295` matches recomputation; `binding_v1.build_version_matrix` excludes git commit/tree from stable digest. Probe confirmed commit/tree change does not change digest. |
| BF-02 CR gates open / blocker audit fail-open | FIXED | `AMBP/governance/CR-REGISTER.tsv` all 20 rows `CLOSED_V1_LOCAL_TESTED`, owner ref `AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md`, owner decision `OWNER_DECISION_RECORDED`, closure evidence refs all exist; `evidence/v1/cr-closure/CR-CLOSURE.json` status `ALL_20_CR_CLOSED_LOCAL_TESTED`, 20 rows consistent with register. In-memory negative probes on `audit_blocker_linkage`: status OPEN -> fails `CR_NOT_CLOSED`; owner decision pending -> fails `CR_OWNER_DECISION_NOT_RECORDED`; missing evidence ref -> fails `CR_CLOSURE_EVIDENCE_REF_MISSING`; missing owner ref -> fails `CR_OWNER_DECISION_MISSING`. `evidence/v1/governance/owner-decision-inputs.json` 20/20 decision_value CLOSED, status OWNER_DECISION_RECORDED, owner ref present. |
| BF-03 plan invalidation global wipe | FIXED | `plan_registry.revise_plan` computes `_invalidated_tasks` (changed + dependency descendants over old/new edges); only affected task_results become REVISION_INVALIDATED; unaffected rows are inserted into new revision with `CARRIED_FORWARD` and raw lineage fields (`carried_forward_from_revision`, original status/digest); policy `EARLIEST_AFFECTED_STAGE_CLOSURE`; applied effects preserved. Probe: change only t2 -> invalidated `['t2']`, unaffected `['t1']`, carried 1, old t1 remains DONE, new t1 CARRIED_FORWARD; add-only repair task -> invalidated `['repair-1']`, unaffected `['t1','t2']`, carried 2, invalidated_results 0. `v1/tests/test_req_116_positive.py`, negative and old `tests/test_ambp_r12_upgrade.py::test_r12_revise_plan_revokes_stale_execution` pass. |
| BF-04 prefab lifecycle forged proof | **STILL BLOCKING (partial)** | Real workload/replay execution and output verification ARE fixed: `_validate_replays` executes `execute_workload` on input_text and compares expected_output/negative rejection, ignores caller `passed`, checks supplied digests; `_validate_consumer` executes workload for consumer input_text and compares output_text/digests; qualification/lifecycle/rollback receipts reproduce byte-identically from current code; fabricated flags, wrong expected_output, arbitrary replay/consumer digests and forged consumer output are rejected. **Remaining defect**: consumer receipt provenance is still freely forgeable. `_validate_consumer` (src/aes/prefab_v1.py:315-357) never requires `invocation.executed` to be true and never binds the receipt to a real consumer invocation/record; a hand-built receipt for `consumer="unrelated_consumer"`, `task_id="T-FAKE"`, `effect="claimed"` with `executed: false` (or omitted) and regex-consistent output passes `qualify_prefab` with `ok=True` / `QUALIFIED` even when the prefab has no embedded consumer receipt. This violates REQ-AES-119 ("實際 consumer 的 verified prefab") and the round-2 criterion "consumer receipt cannot be freely forged". |
| BF-05 additive Delta requires_recompile | FIXED | `oirp_v1.delta_impact` adds every changed/added/removed id to `affected_reqs`, reports `unmapped_added_requirements`, and `requires_recompile` true if any affected/added/removed. Probe base without REQ-AES-131 + `added_requirements: ['REQ-AES-131']` -> `affected_requirements: ['REQ-AES-131']`, `unmapped_added_requirements: ['REQ-AES-131']`, `requires_recompile: true`. `v1/tests/test_req_109_positive.py` updated and passes. |
| BF-06 canonical full-scope spec | FIXED | `AMBP/full_scope_spec.json` now schema v2, scope_revision 13, source_manifest_sha256 matches `AMBP/sources.json` (4c43ee...), owner authority sha matches r14 construction doc, outcomes 24 (all REQUIRED) + inherited 106 = committed 130, cases 51. In-memory build reproduces committed `AMBP/full_scope/scope.json` and `oracle-lock.json` **exactly** (deep equality), validation errors [], scope digest `b5c7b5894be9470d624d41e133d5c66302dba5b6b86b0cfce6b64adef8bccc1a`, oracle digest `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f`. `scripts/full_scope_gate.py` defaults `--plan-revision 14`, `--maker-context-id main-aes-v1`. |

## 4. Review axes

1. **source_authority — PASS**: Authority order and Owner v1-loop/r14 authorization present; sources treat external research as data. Evidence: `AGENTS.md`, `AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md`, `AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`.
2. **scope_no_shrink — PASS**: Counts preserved: 130 REQ / 208 DAG / 228 AC / 89 workstream rows (78 named + 11 gates) / 229 tools / 30 ADR / 20 CR; 228/228 AC PASS_TESTED; no exclusion. Evidence: `scope_v1.validate_scope_counts`, `AMBP/WORKSTREAMS.tsv`, `AMBP/acceptance/cases.tsv`.
3. **requirements_traceability — PASS**: 130 trace rows; source-reverse audit recomputes PASS; 51 AC-AES-178..228 oracle nodes all exist. Evidence: `evidence/v1/audits/source-reverse.json`, `AMBP/full_scope/oracle-lock.json`.
4. **dag_and_tests — PASS**: Requested subset 51 passed (exit 0); 55 collected; 51/51 oracle nodes exist; targeted legacy/vnext/112 tests 4 passed. Evidence: command outputs section 2.
5. **binding_freshness — PASS**: 13/13 audit receipts + summary recomputed identical at HEAD; drift matrix digest matches live check; stable across commit/tree metadata; final gate rejects stale binding and receipt digest tamper. Evidence: `evidence/v1/audits/drift.json`, `src/aes/v1_audit.py:48,479,632,648`, `src/aes/binding_v1.py:237-245`.
6. **architecture_contracts — PARTIAL**: Plan invalidation and Delta impact contract breaks fixed; prefab consumer provenance contract still broken (freely forgeable consumer receipt). Evidence: `src/aes/plan_registry.py`, `src/aes/oirp_v1.py`, `src/aes/prefab_v1.py:315-357`.
7. **governance_cr — PASS**: 20/20 CR closed with Owner decision ref and existing closure evidence; CR-CLOSURE receipt consistent; blocker-linkage audit now fails on open/pending/missing refs; governance evidence reflects recorded decisions. Evidence: `AMBP/governance/CR-REGISTER.tsv`, `evidence/v1/cr-closure/CR-CLOSURE.json`, `evidence/v1/governance/owner-decision-inputs.json`, `src/aes/v1_audit.py:397-441`.
8. **plan_invalidation_recovery — PASS**: Scoped invalidation + carried-forward unaffected results verified by probe and tests; applied effects preserved; global unapproved wipe removed. Evidence: `src/aes/plan_registry.py:300-470`, `v1/tests/test_req_116_positive.py`.
9. **prefab_lifecycle — FAIL**: Workload/replay execution and output/digest verification fixed and evidence regenerated, but a hand-built consumer receipt with `executed:false`, arbitrary consumer/task/effect and consistent regex output yields `QUALIFIED`; actual consumer provenance is not enforced. Evidence: `src/aes/prefab_v1.py:315-357`, `evidence/v1/prefab/*.json`, `v1/tests/test_req_119_negative.py:365-381`.
10. **delta_impact — PASS**: Added requirement absent from base is marked affected and forces recompile. Evidence: `src/aes/oirp_v1.py:159-210`, `v1/tests/test_req_109_positive.py`.
11. **canonical_full_scope_input — PASS**: `full_scope_spec.json` r14 data reproduces committed scope/oracle digests exactly; defaults plan-revision 14 / maker main-aes-v1. Evidence: `AMBP/full_scope_spec.json`, `AMBP/full_scope/scope.json`, `AMBP/full_scope/oracle-lock.json`, `scripts/full_scope_gate.py:250-251`.
12. **tools_anti_degradation — PARTIAL**: 229-tool registry, 30 ADR, 15 negatives and audit pass; `core/toolchains/r14-toolchain.json` has 8 obligations and 8 ACTIVE realizations with existing probe/consumption files, but `evidence/v1/tools/tool-coverage-receipt.json` and `build-summary.json` still report mandatory 0/8 PENDING_V1_TRC_EXECUTION with 820 pending placeholders. Evidence split remains. Evidence: `evidence/v1/tools/tool-coverage-receipt.json`, `core/toolchains/r14-toolchain.json`.
13. **knowledge_semantics_honesty — PASS**: 242-row ledger mechanical LIMITED, `semantic_pass:false`; AIKD obligations OPEN_TRACKED / NOT_ESTABLISHED; ACL assertions all true; no semantic PASS overclaim. Evidence: `evidence/v1/knowledge/semantic-ledger-242.json`, `aikd-obligations.json`, `retrieval-acl.json`.
14. **jit_cee_honesty — PASS**: JIT seven-duty exact-set routing and CEE DESCRIPTIVE_ONLY with null missing metrics; CEE origin label corrected to `LOCAL_DESCRIPTIVE_FIXTURE_EPISODE_NOT_PROVIDER_TELEMETRY` (no V1_ACTUAL_RUN left); no superiority gate. Evidence: `src/aes/cee_v1.py:31`, `evidence/v1/cee/descriptive-ledger.json`, `evidence/v1/jit/routing-receipt.json`.
15. **security_secrets — PASS**: In-memory scan 0 findings across 1231 files; argv check and secret-pattern tests pass; no credential leakage found. Evidence: `src/aes/security_v1.py`, command result section 2.6.
16. **no_second_runtime_writer_terminal_unknown — PASS**: RoundGuard ACCEPTED only terminalizes when orchestrator-issued MISSION acceptance binding is terminal; `verify_accept` requires full-scope result, trusted runner registration and reviewer receipt; single canonical writer main; UNKNOWN blocks progress until reconcile. Evidence: `src/aes/round_guard.py`, `src/aes/orchestrator.py:978-1210`, `src/aes/effects_v2.py:125-131`, tests 115/117/122 pass.
17. **delivery_install_readback_lkg — PARTIAL**: Manifest verify 1256 ok; install/readback/LKG rollback receipts present; release zip sha matches release-pin; committed remote-readback at HEAD still cites c7fdb15/1250 while worktree has uncommitted update to 5f5e933/1256; remote cannot be independently verified in restricted network. Evidence: `evidence/v1/delivery/*.json`, `core/release-pin.json`.
18. **claims_boundaries — PARTIAL**: TEST_ENV_ONLY / host_authenticity_verified=false / DESCRIPTIVE_ONLY / nonblocking optional boundaries are stated and enforced, but AMBP docs claim completed fresh review & full-scope acceptance/Mission E2E at HEAD while evidence is pending/prior-REJECT, and some CR-open prose remains stale. Evidence: `AMBP/README.md:4`, `AMBP/MASTER-BLUEPRINT.md:4,125`, `AMBP/IMPLEMENTATION-ENTRY.md:11`, `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json`.
19. **reproducibility_artifacts — PASS**: Subject/plan/oracle digests match expected; spec rebuild exact; bundle digest matches; manifest 1256 verified; release zip sha matches pin. Evidence: section 2 and 3.
20. **audit_gate_negative_integrity — PASS**: 13 audits bound, summary digest valid, checker negative rerun PASS, final_gate pre-review fails only FRESH_REVIEW_MISSING. Evidence: `evidence/v1/audits/*.json`, `evidence/v1/checker-negative-tests.json`, `src/aes/v1_audit.py`.

## 5. Advisory findings

- **AF-01 (documentation overclaim / stale prose)**: `AMBP/README.md:4` states AES v1.0.0 already passed fresh independent review, r14 full-scope acceptance and Mission E2E; `AMBP/MASTER-BLUEPRINT.md:4` similarly cites those receipts. At HEAD 5f5e933 the committed review artifacts are prior-round REJECT (`evidence/v1/review/reviewer-output.json` verdict REJECT at that commit), `evidence/v1/review/review.json` is absent, `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is `PENDING_FSAR_FINALIZATION`, and `evidence/r14/full-scope/ledger.json` is `{}`. Also `AMBP/IMPLEMENTATION-ENTRY.md:11` still lists 20 open execution CRs and `AMBP/MASTER-BLUEPRINT.md:125` still says CR-V1-01/02 remain open P0 although CR register is all CLOSED. Align docs after finalization or state pending explicitly.
- **AF-02 (tool evidence split)**: `evidence/v1/tools/tool-coverage-receipt.json` reports `mandatory_qualified_consumed: 0`, `mandatory_qualified_consumed_display: "0/8"`, `mandatory_status_note: "PENDING_V1_TRC_EXECUTION..."` and 820 pending placeholders, while `core/toolchains/r14-toolchain.json` has 8 ACTIVE realizations with existing probe/consumption files and README/AGENTS claim 8/8 qualified+consumed. The two evidence views are not reconciled.
- **AF-03 (remote readback stale in commit / dirty worktree)**: Committed `evidence/v1/delivery/remote-readback.json` at HEAD cites commit `c7fdb159...` and `files_verified: 1250`; working tree has an uncommitted edit to `5f5e933f...`/1256. Network remote readback could not be independently verified in this restricted review; file is excluded from subject digest.
- **AF-04 (secret-scan receipt counts / nested duplicate)**: `evidence/v1/security/secret-scan.json` records `files_scanned: 1223` while in-memory current scan reports 1231 files (0 findings both). There is also a nested duplicate artifact `AES/evidence/v1/security/secret-scan.json` (files_scanned 1230, different schema, 0 findings). Hygiene/count staleness only; no secret leakage found.
- **AF-05 (post-review artifacts expected)**: `evidence/v1/review/review.json`, `evidence/v1/audits/final-gate.json`, `evidence/r14/full-scope/*` final ledger/review and `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` remain to be finalized by Main after the final review verdict; excluded from defect per brief.

## 6. Conclusion

**Verdict: REJECT.**

Five of the six prior blocking findings (BF-01, BF-02, BF-03, BF-05, BF-06) are fixed at source and evidence level and verified by independent recomputation/probes. BF-04 is only partially remediated: real workload/replay execution and output/digest verification are fixed and the prefab evidence reproduces exactly, but the prefab consumer receipt remains freely forgeable (a hand-built receipt with `executed:false`, arbitrary consumer/task/effect and consistent workload output is accepted as `QUALIFIED`). This leaves the REQ-AES-119 "actual consumer" requirement and the round-2 criterion "consumer receipt cannot be freely forged" unsatisfied. Required remediation: bind the consumer receipt to an actual consumer invocation (at minimum reject non-executed receipts and require trusted consumer execution provenance/binding such as orchestrator/task/consumer record or verified consumer receipt digest), add negative tests for hand-built consistent receipts with `executed:false`/arbitrary consumer, regenerate evidence, and re-review.

Claim boundary: TEST_ENV_ONLY; host_authenticity_verified=false; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; independent local read-only FSAR; CEE DESCRIPTIVE_ONLY; external evaluation/J5/license remain non-blocking optional and were not treated as blocking.