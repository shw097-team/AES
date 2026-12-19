# CKRS v0.6.0 Native Orchestration Research Evidence

This directory records the local FDE execution package for the candidate
native-orchestration upgrade. It does not rewrite v0.5.0 release evidence.

- `GOAL.md` / `EXEC_PLAN.md`: lightweight outcome/plan split; Goal owns
  acceptance/stopping, ExecPlan owns DAG/write scopes/verification.
- `sources.json` + `ambp/`: Blueprint Compiler input and compiled candidate
  AMBP bundle; bundle digest is recorded in `AMBP_SELFCHECK.json`.
- `process/`: FDE task/AMBP import checkpoints, fresh review, RCA/fix/review
  regression, final verification and push readback (added as runs complete).
- `pytest-final.txt`: final full product regression log.
- `pytest-v060.txt`: new v0.6 feature test log.

Local result: new v0.6 tests **10 passed**; full regression **114 passed in
152.95s**; fresh-context review findings P0/P1 closed with RCA/fix/regression
record under `process/`. This is `TEST_ENV_ONLY` implementation evidence, not
a formal release or held-out Native superiority/cost claim.
