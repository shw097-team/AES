# IMPLEMENTATION-ENTRY — AMBP r21

## Admission

- Revision: `2026.12.27-r21-fullstack-convergence-owner-policy-construction`; status: `AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY`
- Owner authorization: `OWNER-AUTHORIZATION-2026-12-27.md`
- Manifest/coverage: `governance/WP-COVERAGE.tsv`, `governance/CR-REGISTER.tsv`, `governance/GATE-TASKS.tsv`
- DAG: `dag.tsv` (288 tasks, gate chain G0→G5→Final); acceptance: `acceptance/cases.tsv` (441 cases)

## Read-first order

1. `MASTER-BLUEPRINT.md` and `FULL-IMPLEMENTATION-CONTRACT.md`.
2. `governance/R21-DECISION-RECORDS.json` (D1–D6 / C-01..16) and `CONFLICTS-AND-BLOCKERS.md`.
3. `policy/POLICY-PACK-ADMITTED.md`, `policy/POLICY-CROSSWALK.tsv`, `policy/GATE-POLICY-BINDINGS.json`.
4. `governance/WP-COVERAGE.tsv`, `governance/WP-PHASE-PROJECTION.json`, `governance/WP-ACCEPTANCE-MATRIX.tsv`, and `dag.tsv`; all 43 WPs are mandatory.
5. `full_scope/scope.json`, `full_scope/oracle-lock.json`, `full_scope/FULL-IMPLEMENTATION-CONTRACT.json`, `full_scope/CONVERGENCE-OUTCOME-METRICS.json`, and `evidence/R21-SOURCE-OBLIGATIONS.json`.

## Mandatory construction order (inside one full LOOP)

| Gate | Prev gate | Required WP tasks | Gate task | Exit |
|---|---|---|---|---|
| G0 | — | T239, T240, T241, T242, T264, T267, T268, T269, T270, T271, T279 | T282 | G0 foundation: current truth, telemetry, read-only validation, CI/release gate, policy pin/PDP/telemetry and safe hygiene all pass |
| G1 | T282 | T243, T244, T245, T246, T247, T248, T278 | T283 | G1 evidence economy and shadow calibration: graph/cache/manifest/router plus policy shadow and replay corpus satisfy sealed activation predicate |
| G2 | T283 | T249, T250, T251, T252, T261, T262, T263, T274, T275, T277 | T284 | G2 convergence: closed schemas, family breaker, protected severity floor, fuzz curation, Dynamic Harness, Runtime Feedback and Stopping Rules pass |
| G3 | T284 | T253, T254, T255, T273, T276 | T285 | G3 claim/registry/amendment: gate-emitted claims, finding registry reconciliation, chore lane and policy amendment controls pass |
| G4 | T285 | T256, T257, T258, T259, T260, T272, T280 | T286 | G4 link/execution: model/CLI/evidence/lane links, loop-step governance and policy runtime integration pass |
| G5 | T286 | T265, T266, T281 | T287 | G5 value/host/policy review: private eval, host-neutral adapter, safe hygiene and full policy red-team pass |
| Final | T282, T283, T284, T285, T286, T287 | all 43 WP tasks (transitively) | T288 | 43/43 WPs implemented/tested, all gates PASS, fresh evidence + independent review |

## Per-WP implementation loop

1. Read the CR row/WP coverage row, its `primary_requirement` base ACs, the WP's **dedicated acceptance AC** (which contains all CR acceptance clauses), and the exact CR acceptance text. Do not rely on the shared requirement triplet alone.
2. Write a failing test first (RED) in the owning WP test file/node listed in `WP-ACCEPTANCE-MATRIX.tsv` and `oracle-lock.json`; every clause must be covered.
3. Implement only in assigned write scope; no child-owner logic copied into AES.
4. Run real command/tests, preserve raw stdout/stderr/exit/digest.
5. Update CR/task status only with receipt-backed evidence; do not edit sealed r21 baseline. Add a new additive evidence revision/commit.
6. Run affected regressions and the relevant gate; verify gate policy binding (rule/class/default verdict/policy digest) and never downgrade protected tools/classes/acceptance.
7. Keep checkpoint/resume/rollback; UNKNOWN effect requires reconciliation, never blind retry.

## AMBP self-verification (read-only)

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
python -B evidence\r21\AMBP\r21\validation\validate_r21_negative.py
python -B -m pytest -q -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py
python -B -m pytest -q -p no:cacheprovider v1/tests tests
```

## Sealed baseline and T240 readback boundary

- The sealed r21 baseline files under `evidence/r21/AMBP/r21/` (including `TOOLCHAIN-REGISTRY.json` and `TOOL-COVERAGE.md`) are read-only verification inputs. T240/WP-00B owns their readback verification and the additive receipt `AES/evidence/r21/tool-coverage-readback.json`; never mutate sealed r21 files in place. Any required change is a new additive evidence revision/commit.
- Policy-superseded pre-admission source wording (for WP-01C, WP-01E2, WP-07A, WP-PP-06, WP-PP-10) is preserved only as `source_*_raw` / `superseded_source_clauses` NON_NORMATIVE_PROVENANCE in `evidence/R21-SOURCE-OBLIGATIONS.json`; active acceptance, titles and DAG expectations use only policy-aligned clauses (no rolling 24h, 30 samples/2 release cycles, separate Owner activation decision or item-by-item Owner authorization).

## Claim boundary

All local evidence is `TEST_ENV_ONLY`; `host_authenticity_verified=false`. No J5/formal qualification/production release. Runtime remains AES 1.1.2 / CKRS 0.9.0 / PA Compiler 0.6.1 / FDE 0.5.1. AMBP r21 is published under `AES/evidence/r21/AMBP/r21` so it is additive to the r20 subject/trust-anchor without rewriting r20 or adding subject files that would invalidate the sealed anchor; canonical workspace copy is under `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21`.
