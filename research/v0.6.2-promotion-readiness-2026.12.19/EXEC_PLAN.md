# Exec Plan — CKRS v0.6.2 Promotion Readiness + Independent Review + Held-Out Eval

Status: COMPLETE (FDE P01–P08 APPLIED; local TEST_ENV_ONLY evidence; candidate only)

## DAG

| ID | Task | Depends | Main verification |
|---|---|---|---|
| P00 | Recon: candidate truth, release workflow, eval infrastructure, corpus/ARM availability | - | local commands + file facts |
| P01 | AMBP compile/self-check/import (CKRS + Blueprint Compiler) | P00 | bundle digest, selfcheck ok, FDE import |
| P02 | Fresh-context independent review R3 (+repair/re-review if needed) | P00 | reviewer raw, findings closure, ACCEPT |
| P03 | Held-out protocol design & freeze (new corpus, 4 tasks/strata, checklist v2, rubric, anchors, prompts, arms) | P00 | pre-registration manifest hashes before any measured cell |
| P04 | Harness adaptation + runtime/activation preflight (old dev tasks, unscored) | P03 | probe ok, ckrs062 full activation, norm check, no creds |
| P05 | Held-out measurement: 4 tasks × 3 arms × 1 repeat = 12 cells | P04 | all cells valid, install/tree checks, raw telemetry |
| P06 | Blind audit + 2 fresh judges (anchors calibration then cases) + quality/cost verdict | P05 | instrument v2 validation, ceiling gate, pairwise, cost ratios |
| P07 | Promotion prerequisites: candidate release package/install/rollback rehearsal, final regression, promotion dossier | P02,P06 | build/install/rollback receipts, tests, readiness verdict |
| P08 | Evidence manifest, hygiene/secret scan, feature-branch push/readback, final report/closeout/handoff | P07 | manifest 0 mismatch, remote match, main/tags unchanged |

## Loop policy

- Loop 1: plan/AMBP, fresh review, protocol/harness/preflight.
- Loop 2: review repairs, held-out measurement, judging/verdict, promotion rehearsal.
- Loop 3: final regression/hygiene/push; if any gate fails, stop and report HOLD/unproven honestly.
