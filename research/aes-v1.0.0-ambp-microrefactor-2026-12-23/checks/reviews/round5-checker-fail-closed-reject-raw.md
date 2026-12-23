# FRESH_INDEPENDENT Final Review — AES v1.0.0 AMBP r13

- **Reviewer context**: `FRESH_INDEPENDENT`（唯讀；未修補交付物、未寫 terminal、未 push）
- **Subject**: `research/aes-v1.0.0-ambp-microrefactor-2026-12-23/deliverable/AMBP`
- **Revision**: `2026.12.23-r13`；scope_state `OPEN`
- **Bundle digest recomputed**: `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`（matches bundle.json）
- **Verdict**: **`REJECT`**
- **Blocking findings**: **1** (`IR-BLOCK-002`)

## Blocking

### IR-BLOCK-002 — `run_checks.py` still fail-open for empty `required_by` tokens (and unguarded duplicate/coverage drift)

The **data** repair for `IR-BLOCK-001` is clean, but the **checker closure criterion** is not fully met.

- Working registry: **229/229** entries, **683** `required_by` tokens, **0** noncanonical, **0** bare numeric, **0** empty tokens, **0** empty entries, **0** duplicates within an entry, **0** unknown; all tokens exist in the 130-REQ set.
- `TOOL-COVERAGE.md`: **229** rows, **0** missing/extra/field mismatches vs registry.
- Actual temp-copy execution of `scripts/run_checks.py`:
  - `required_by = "REQ-AES-108,114,122"` → exit 2, tool check `FAIL_CLOSED` with non-canonical `'114'`, `'122'` findings.
  - `required_by = "REQ-AES-108,REQ-AES-999"` → exit 2, tool check `FAIL_CLOSED` unknown requirement.
  - `required_by = "REQ-AES-108,"` (trailing empty token) with review slot present → **exit 0, summary.all_ok=true, blocking=0, tool=PASS, final-gate=PASS**.
  - `required_by = "REQ-AES-108,,REQ-AES-109"` (embedded empty token) → **exit 0, tool=PASS, final-gate=PASS, blocking=0**.
  - `required_by = "REQ-AES-108,REQ-AES-108"` (duplicate) → **exit 0, tool=PASS, final-gate=PASS, blocking=0**.
  - only `TOOL-COVERAGE.md` tampered → **exit 0, tool=PASS, final-gate=PASS, blocking=0**.

Root cause: `scripts/run_checks.py:377` uses `[x.strip() for x in ...split(",") if x.strip()]`, so empty comma-separated components are discarded before `re.fullmatch`; there is no duplicate-token check and no comparison of `TOOL-COVERAGE.md` against the registry. This contradicts `TASKS-LATE-REVIEW-CLOSURE.md` L2 ("checker 拒絕裸數字/未知/空 token") and the plan stopping condition requiring noncanonical-token fail-closed behavior.

**Required repair direction**: preserve all comma-separated components; reject empty/whitespace, non-fullmatch, unknown, and duplicate tokens; parse and assert exact `TOOL-COVERAGE.md` sync; add executable negative cases for trailing/leading/double comma, duplicate token, and coverage-only drift; rerun full checks and fresh review.

## Verified PASS results (independent Python recomputation)

1. **IR-BLOCK-001 data**: 229 tools / 229 unique ids+names; 683 canonical tokens; 0 bare, empty, duplicate, noncanonical, unknown; all tokens in REQ-AES-001..130. `TOOL-COVERAGE.md` 229 rows, 0 field mismatches.
2. **Bundle**: canonical-JSON recomputation matches `dc3d83e0...`; exactly `bundle.json` + 6 declared members; all 6 SHA-256 and byte lengths match; `pa_ases.validate_bundle` accepts; content scope_state `OPEN`; revision r13.
3. **Counts/DAG**: 130/130 unique REQ, 208/208 unique DAG, 228/228 unique AC, 0 AC field omissions, sources vs acceptance TSV 0 mismatches; 0 unknown deps; topological 208/208; co-reach to FINAL T208 208/208; reachable from roots 208/208; roots exact; 0 workstream/DAG dependency mismatches.
4. **r12 regression**: 106/106 requirements exact; 119/119 DAG exact; 177/177 AC id/expected exact and requirement/expected/verification TSV text exact 177/177. (Legacy phase/status columns absent from new 4-column schema — advisory.)
5. **Traceability**: 130 rows/130 unique requirements; all 130 have tasks+AC; 24 new have workstreams; all 814 source-ref components resolve (790 paths + 24 `sources.json` U31/U32 refs, 10 unique paths); 0 invalid task/AC/workstream refs; 130/130 requirements have >=1 AC; new 24 have >=2 AC; min workstream mappings 12.
6. **Source index**: exactly all 354 files under the 8 declared roots are indexed; 354/354 SHA-256 + bytes verified, 10,753,261 bytes; 0 missing/extra under roots; 21 core docs + 333 prior research files; all 21 core docs and 6 prior research pack dirs referenced; tutorial 242 remains mechanically indexed, not semantic PASS.
7. **Tools/ADR/fields**: 8/8 mandatory `ACTIVE_REQUIRED`; 30 unique `ADR-01..30` definitions with nonempty fields, 0 undefined/unreferenced ADR refs; all 229 tools have all 11 structured fields nonempty; 8 anti-patterns `REJECTED`; 10 not-covered rows; all 189 lane tools present with same names; 0 missing named keywords. Dispositions: ACTIVE_REQUIRED 88, CANDIDATE_EVAL 44, SUPPORT_ONLY 18, JIT_ON_DEMAND 59, NOT_APPLICABLE 3, REJECTED 17.
8. **Scope/non-shrink**: 89 workstream rows, 78 named workstreams in six families (R0 18; E 12; K 12; BC 12; FDE 12; CORE 12) + 11 gates (G00-G09/FINAL = T198..T208); 119 inherited r12 tasks = 208 DAG; exact workstream ID set complete; no MVP/slice substitution.
9. **Governance/CR**: 20 unique CR rows (17 P0, 3 P1); all fields/REQ/gate links valid; 0 invalid; overhead ratio (130+20)/89 = 1.685 < 3.0; new runtime/scheduler/planner/daemon 0; shared reviewer 1.
10. **Boundary/status**: `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` is explicitly admission-to-implementation only and consistently paired with v1 runtime/Release not executed; boundary markers `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, CEE `DESCRIPTIVE_ONLY`; Native E2E and unattended checks are blueprint/contract only (`runtime_native_e2e_executed=false`, no live resume run). No contradiction with runtime/Release not executed.

## Advisory findings

- **IR-ADV-003 (P2)** — `TASKS-LATE-REVIEW-CLOSURE.md` still says `IN_PROGRESS`, L4 IN_PROGRESS/waiting and L5 PENDING, while deliverable README/MASTER/entry already say `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`; at review start `checks/independent-review.json` was absent while `summary/final-gate` already claimed PASS/ACCEPT referencing it (round4 sha `9cd10a53...`). A fresh temp run without the active review gives exit=2, `all_ok=true`, blocking=1, final-gate FAIL_CLOSED/PENDING.
- **IR-ADV-004 (P2)** — `run_checks.py` final-gate only checks `verdict=='ACCEPT'` and empty blocking list; a minimal two-field synthetic review JSON makes final-gate PASS without schema, subject or bundle-digest binding. Also `summary.all_ok` excludes final-gate (`all_ok=true` while blocking=1). `run_checks.py` also does not enforce TOOL-COVERAGE sync (separate from blocking empty-token defect).
- **IR-ADV-005 (P2)** — `checks/destructive-gap-tests.json` calls 8 cases "negative_cases"; 3 (`drop-new-req`, `duplicate-task`, `dangling-dep`) are tautological self-assertions over mutated Python lists, not validator calls. Explicit negative checks for orphan/cycle/scope-shrink/optional-downgrade/self-auth/second-terminal/stale-review listed in MASTER §8 are not present in that report.
- **IR-ADV-006 (P3)** — Legacy 177 AC TSV phase/status columns (`phase`, `status`) are not carried into the new 4-column `acceptance/cases.tsv` (0/177 exact), although requirement/expected/verification are preserved 177/177; `TRACEABILITY.md` "全文繼承" is imprecise.
- **IR-ADV-007 (P3)** — The 354-file source index is exact for its 8 declared roots, but 339 other historical files under workspace `source/` are outside those roots; keep the 354-file claim scoped.

## Claim boundary

`TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; host_authenticity_verified=false`

All checks were structural/local only. No v1 runtime or Release execution, no host attestation, and no remote push/terminal operation was performed by this reviewer.
