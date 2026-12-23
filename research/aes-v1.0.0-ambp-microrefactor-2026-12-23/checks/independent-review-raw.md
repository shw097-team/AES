# Independent Final Re-Review (FRESH_INDEPENDENT) - AES v1.0.0 AMBP r13

- Verdict: **ACCEPT** (blocking_findings: 0)
- Kind: `AES_V1_INDEPENDENT_REVIEW`; reviewer_context: `FRESH_INDEPENDENT`
- Reviewed subject: `research/aes-v1.0.0-ambp-microrefactor-2026-12-23/deliverable/AMBP` (revision `2026.12.23-r13`)
- Reviewed at (UTC): 2026-12-23T13:45:31.623302+00:00
- bundle_digest_recomputed: `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69` (matches declared bundle.json digest)
- Mode: read-only; no deliverable/script/check modified; no terminal, no commit, no push. Only `checks/independent-review.json` and `checks/independent-review-raw.md` written.

## 1. Round5 blocking re-check (IR-BLOCK-002 / IR-BLOCK-001)

All four required negatives were independently reproduced on a temporary mirror of the suite (suite copy + 354 indexed source files + AES/AMBP/sources.json + AES-PA-ASES/src/pa_ases) using the on-disk `scripts/run_checks.py` (Python 3.11.9, -B):

| Case | Mutation | With a valid ACCEPT review slot (stronger) | Without review slot |
|---|---|---|---|
| trailing_comma | codex-native required_by += ',' | exit=2; tool FAIL_CLOSED blocking=2 (empty required_by + coverage row mismatch); final-gate FAIL_CLOSED blocking=1; checks_passed=16/17 | exit=2; tool FAIL_CLOSED blocking=2; final-gate FAIL_CLOSED blocking=2 |
| double_comma | required_by='REQ-AES-108,,REQ-AES-109' | exit=2; tool FAIL_CLOSED blocking=2; final-gate FAIL_CLOSED blocking=1; checks_passed=16/17 | exit=2; tool FAIL_CLOSED blocking=2; final-gate FAIL_CLOSED blocking=2 |
| duplicate_token | required_by='REQ-AES-108,REQ-AES-108' | exit=2; tool FAIL_CLOSED blocking=2 (duplicate required_by tokens + coverage row mismatch); final-gate FAIL_CLOSED blocking=1; checks_passed=16/17 | exit=2; tool FAIL_CLOSED blocking=2; final-gate FAIL_CLOSED blocking=2 |
| TOOL-COVERAGE tamper | codex-native row id changed only (registry unchanged) | exit=2; tool FAIL_CLOSED blocking=1 (row mismatch); final-gate FAIL_CLOSED blocking=1; checks_passed=16/17 | exit=2; tool FAIL_CLOSED blocking=1; final-gate FAIL_CLOSED blocking=2 |

Additional negatives, all rejected (exit=2, tool FAIL_CLOSED, final-gate FAIL_CLOSED, checks_passed=16/17, no other check failing): leading_comma; whitespace_token ('REQ-AES-108, REQ-AES-109'); unknown_token ('REQ-AES-199'); bare_numeric ('109'); empty required_by; TOOL-COVERAGE disposition-field tamper; TOOL-COVERAGE row dropped (row count 228 != 229 + row mismatch).

The committed `checks/checker-negative-tests.json` (4 cases: trailing_comma, double_comma, duplicate_token, coverage_tamper; ok_rejected=true; returncode=2; tool FAIL_CLOSED blocking 2/2/2/1; final_gate FAIL_CLOSED blocking 2/2/2/2) is matched exactly by the no-review-slot runs above. Its final_gate.blocking=2 values count the tool blocker plus the awaited independent-review slot (PENDING).

Conclusion: round5 IR-BLOCK-002 is RESOLVED. `run_checks.py` now preserves every comma-separated required_by component and rejects empty/whitespace, non-fullmatch tokens, unknown requirement IDs, duplicates within an entry, and any TOOL-COVERAGE.md drift from the 229-row registry projection. Provenance note in IR-ADV-009.

## 2. Registry and TOOL-COVERAGE data (independent recomputation)

- TOOLCHAIN-REGISTRY.json: 229 tools (229 unique ids, 229 unique names); 683 required_by tokens; 0 empty tokens/lists, 0 whitespace tokens, 0 duplicate entries, 0 noncanonical, 0 unknown; all tokens exist in the 130-REQ set (REQ-AES-001..130 contiguous).
- TOOL-COVERAGE.md: 229 rows, 229 unique ids, 0 duplicate rows, 0 missing, 0 extra, 0 field mismatches across id/name/category/disposition/consumer/required_by/anti_degradation_rule.
- Dispositions: ACTIVE_REQUIRED 88, JIT_ON_DEMAND 59, CANDIDATE_EVAL 44, SUPPORT_ONLY 18, REJECTED 17, NOT_APPLICABLE 3.
- Mandatory toolchain: 8/8 ACTIVE_REQUIRED (OpenSpec 2.4.1, mise 2026.12.14, REA 7.2.0, zizmor 1.33.1, Node.js 24.24.0, Python 3.11.9, pytest 9.1.1, Git 2.53.0).
- ADR: 30 definitions ADR-01..ADR-30 closed; 0 undefined references; 0 unreferenced definitions; 11 structured fields nonempty for all 229 tools; 8 anti-patterns all REJECTED; 10 not-covered rows.

## 3. Bundle, counts, DAG, traceability, workstreams

- Bundle: canonical JSON (sort_keys, separators ',' ':') excluding bundle_digest -> sha256 = dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69; revision 2026.12.23-r13; scope_state OPEN; content_digest 53179397f97214863359ecd15a918ae292c5e0ebc52dc6839a09067ec2078c0a; 6/6 members sha256 and bytes match; bundle dir has exact 6 members + bundle.json; bundle dag.tsv identical to root dag.tsv; pa_ases validate_bundle PASS.
- Counts: 130 REQ (130 unique), 208 DAG (208 unique), 228 AC (228 unique); acceptance/cases.tsv 228 rows, dag.tsv 208 rows, TRACEABILITY.tsv 130 rows all match sources.json (0 mismatches).
- DAG: 0 unknown deps; topological order visits 208/208; co-reachable to FINAL T208 = 208/208; reachable from roots = 208/208; roots T01,T13,T19,T28,T120,T121,T122; T208 not root, outdegree 0.
- Acceptance: every REQ has >=1 AC; 24 new REQ (107..130) each have >=2 AC; 0 AC missing requirement/verification.
- Traceability: 130 rows, 130 unique requirements, 0 incomplete, 0 bad task refs, 0 bad AC refs; 814 source_ref components (790 path components resolved on disk, 24 'sources.json U31/U32' refs, 9 unique paths); 24 rows carry workstreams.
- r12 regression: 106/106 requirements verbatim; 119/119 DAG verbatim; 177/177 AC core fields preserved.
- Workstreams (no shrink): WORKSTREAMS.tsv 89 rows / 89 unique ids; R0 18, E 12, K 12, BC 12, FDE 12, CORE 12, GATE 11; 78 named workstreams exact expected id set; gates exact T198..T208; 89 workstream task_ids all in DAG, 119 inherited r12 tasks = 208; workstream depends_on vs DAG mismatches 0; workstream required_reqs bad refs 0; new REQ covered by workstreams 24/24.

## 4. Final-gate review binding (requirement 5)

Current on-disk `scripts/run_checks.py` final-gate requires: `verdict == 'ACCEPT'`, `len(blocking_findings) == 0`, `kind == 'AES_V1_INDEPENDENT_REVIEW'`, `reviewer_context == 'FRESH_INDEPENDENT'`, and `bundle_digest_recomputed == bundle['bundle_digest']`.

Temp-mirror measurements:

- Clean, no review file: exit=2; tool PASS; final-gate FAIL_CLOSED (independent_review=PENDING), blocking=1; checks_passed=17/17; summary all_ok=false, structural_all_ok=true.
- Clean + minimal two-field review {verdict:'ACCEPT', blocking_findings:[]}: exit=2; final-gate FAIL_CLOSED, blocking=1 (rejected for missing kind/reviewer_context/digest; IR-ADV-004 partial residual resolved).
- Clean + valid review slot: exit=0; tool PASS; final-gate PASS, blocking=0; checks_passed=17/17; summary all_ok=true, structural_all_ok=true, blocking_findings=0.
- This review JSON carries the required kind, reviewer_context, bundle_digest_recomputed (dc3d83e0...), verdict ACCEPT and empty blocking_findings, so it satisfies the gate. The active checks/summary.json and checks/final-gate.json on disk were generated 2026-12-23T13:38:49Z before this file existed and therefore still show final-gate FAIL_CLOSED_PENDING_INDEPENDENT_REVIEW; Main should rerun run_checks.py to consume this ACCEPT.

## 5. Honest boundary and promotion status

- AMBP_ADMITTED_READY_FOR_IMPLEMENTATION is admission-only in MASTER/README/IMPLEMENTATION-ENTRY and consistently paired with runtime v1.0.0/Release not executed; markers TEST_ENV_ONLY, host_authenticity_verified=false, LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED, CEE DESCRIPTIVE_ONLY present; Native E2E is blueprint/drill only (runtime_native_e2e_executed=false); unattended/resume is contract-structural only (no live resume run). No contradiction with the honest boundary.
- Snapshot/ledger drift relative to the active PENDING final-gate is recorded as advisory IR-ADV-008 (not blocking).

## 6. Advisory findings (non-blocking)

### IR-ADV-008 (P2, receipt_and_ledger_drift_pending_refresh)

Deliverable and ledger snapshots still cite the round4 review sha256 9cd10a53dab87d87bc0c03e5a1d7cfc13565fd747937dee4d4a666cae29af0f9 and claim 'final gate PASS / 18/18', while active checks/summary.json is 17/18 with all_ok=false and final-gate FAIL_CLOSED_PENDING_INDEPENDENT_REVIEW (blocking=1), and TASKS-LATE-REVIEW-CLOSURE.md is IN_PROGRESS with L4 IN_PROGRESS and L5-L7 PENDING.

Evidence: README.md, MASTER-BLUEPRINT.md, IMPLEMENTATION-ENTRY.md, checks/SELF-CHECK-REPORT.md, checks/task-ledger.json, goal-plan-tasks.json, HANDOFF.md, CLOSEOUT.md, delivery/delivery-manifest.json, delivery/SHA256SUMS.txt embed 9cd10a53... or 18/18; checks/final-gate.json metrics.independent_review=PENDING; checks/summary.json blocking_findings=1; TASKS-LATE-REVIEW-CLOSURE.md lines 3 and 12-15.

Recommendation: After depositing this fresh ACCEPT review, Main should rerun scripts/run_checks.py so final-gate flips to PASS (verified in temp mirror: exit=0, final-gate PASS, all_ok=true, blocking=0), then refresh README/MASTER/ENTRY/SELF-CHECK-REPORT/task-ledger/goal-plan-tasks/TASKS-LATE/CLEANUP-MANIFEST/delivery manifest/SHA256SUMS/remote readback with the new review sha256 and synchronized status. This snapshot drift is non-blocking because the active final-gate receipt honestly reports PENDING and this review is the fresh independent ACCEPT slot it awaits.

### IR-ADV-009 (P3, negative_receipt_provenance)

checks/checker-negative-tests.json generated_at 2026-12-23T13:38:21.966802+00:00 predates the on-disk scripts/run_checks.py mtime (2026-12-23 13:38:42 UTC) by about 20 seconds, and no generator script is persisted in scripts/. Its final_gate.blocking values (2,2,2,2) correspond to a run without an ACCEPT review slot (tool blocker + independent-review PENDING).

Evidence: file mtimes checker-negative-tests.json 13:38:21Z vs run_checks.py 13:38:42Z; independent temp-copy reruns without review slot match the committed receipt exactly (trailing/double/duplicate -> rc=2 tool blocking=2 final-gate blocking=2; coverage tamper -> rc=2 tool blocking=1 final-gate blocking=2); independent reruns with a valid ACCEPT review slot present still reject all four (tool FAIL_CLOSED blocking 2/2/2/1; final-gate FAIL_CLOSED blocking=1; exit=2; checks_passed=16/17).

Recommendation: Persist the negative-test generator and regenerate the receipt after final run_checks.py bytes; also record the with-ACCEPT-review variant since it is the stronger proof. Substance is independently confirmed.

### IR-ADV-010 (P3, carried_round5_advisories)

Previously reported non-blocking advisory items remain open: destructive-gap-tests keeps three synthetic Python list assertions (drop-new-req, duplicate-task, dangling-dep) instead of validator calls; legacy AC TSV phase/status columns are not carried while TRACEABILITY wording says full-text inheritance; the 354-file source-index claim must stay scoped to its 8 declared roots; final-gate review binding checks five core conditions (verdict, empty blocking_findings, kind, reviewer_context, bundle_digest_recomputed) but not full report schema fields such as schema_version/axes/evidence/claim_boundary.

Evidence: scripts/run_checks.py:300-313; acceptance/cases.tsv columns id,requirement,expected,verification vs baseline phase/status; inputs/source-index.json roots 8 and 354 files; scripts/run_checks.py:567-574.

Recommendation: Optional hardening: replace synthetic labels with real validator calls, qualify legacy inheritance wording, keep source-index scope note, and optionally bind schema_version/evidence/claim_boundary in final-gate.

## 7. Axes (23/23: 18 PASS, 5 PASS_WITH_ADVISORY; 0 FAIL)

| Axis | Status | Finding | Evidence |
|---|---|---|---|
| 01_required_by_data | PASS | 229 tools canonical REQ-AES-NNN existing in 130-REQ set; no empty/whitespace/duplicate/unknown | 229/683 tokens; 0 empty/whitespace/dup/noncanonical/unknown |
| 02_tool_coverage_sync | PASS | TOOL-COVERAGE.md exact 229-row 7-field sync | 229 rows, 229 unique, 0 missing/extra/field mismatches |
| 03_checker_rejection_behavior | PASS | All required negatives rejected; minimal review rejected; clean+valid review passes | 13 temp-mirror scenarios; negatives exit=2 tool+final-gate FAIL_CLOSED |
| 04_bundle_digest_and_members | PASS | Digest recompute matches; 6 members sha/bytes match; validate_bundle PASS | dc3d83e0...; r13; OPEN |
| 05_counts_dag_co_reach | PASS | 130/208/228 unique; topo 208; co-reach T208 208; reach 208 | roots T01,T13,T19,T28,T120,T121,T122 |
| 06_r12_regression | PASS | r12 preserved verbatim | 106/106, 119/119, 177/177 core fields |
| 07_traceability_and_sources | PASS | 130 rows cover 130 REQ; refs valid; 354 source files PASS | 814 refs, 790 path comps resolved, 24 composite |
| 08_mandatory_adr_structured_fields | PASS | 8 mandatory ACTIVE_REQUIRED; 30 ADR; 11 fields; anti-patterns rejected | 0 missing fields, 0 undefined ADR refs |
| 09_requirements_coverage | PASS | All 130 REQ traced and accepted; 24 new REQ covered | AC min 2 for new REQ; ws 24/24 |
| 10_destructive_gap | PASS_WITH_ADVISORY | 5 real mutations rejected; 3 synthetic labels | IR-ADV-010 |
| 11_source_reverse | PASS_WITH_ADVISORY | 354 files under 8 roots verified; scope note | IR-ADV-010 |
| 12_integration_regression | PASS | r12 lineage retained; counts/revision synced | 106/119/177 + 130/208/228 r13 |
| 13_drift | PASS_WITH_ADVISORY | Core docs on r13/digest; ledger snapshot drift | IR-ADV-008 |
| 14_tools_named_anti_degradation | PASS | 229 named; mandatory not downgraded; 30 ADR; 8 rejected | dispositions 88/59/44/18/17/3 |
| 15_feasibility | PASS | DAG acyclic, reachable, co-reachable; workstream deps match | mismatches 0 |
| 16_single_owner | PASS | Main only canonical writer; reviewer read-only; no fourth runtime | checks/single-owner.json PASS |
| 17_native_e2e_blueprint_autonomy | PASS | Blueprint-only E2E contract; runtime not executed | BLUEPRINT_FEASIBILITY_ONLY / DRILL_ONLY |
| 18_unattended_resume | PASS | Contract structural-only; no live resume | CONTRACT_STRUCTURAL_ONLY |
| 19_internal_conflict | PASS_WITH_ADVISORY | No core ID/count conflict; ledger drift | IR-ADV-008 |
| 20_blocker_linkage | PASS | 20 CRs linked; 17 P0 + 3 P1 | checks/blocker-linkage.json PASS |
| 21_governance_weight | PASS | No new runtime roles; 1 shared reviewer; ratio 1.685 < 3.0 | checks/governance-weight.json PASS |
| 22_non_shrink_full_scope | PASS | 78 named workstreams (18/12/12/12/12/12) + 11 gates; 119 inherited = 208 | 89 rows, 89 unique task_ids in DAG |
| 23_honest_boundary_and_status | PASS_WITH_ADVISORY | Admission-only status paired with not-executed runtime boundary; receipt refresh pending | IR-ADV-008 |

## 8. Claim boundary

TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; host_authenticity_verified=false; AMBP admission review only, not a v1 runtime/release or host-attestation claim.
