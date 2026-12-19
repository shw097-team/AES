# AES v0.3.0 Engineering LOOP Log (max 5 iterations)

## Iteration 1 — Baseline Delivery

- **Execute**: P-1 froze/copied `AES-PA-ASES` at PA `main@8a9493e` and `AES-CKRS` at CKRS `main@2ec7090`/v0.5.0; tree/plugin tree matched; both clones have no origin remote. AMBP sources r3 compiled with PA-ASES Blueprint Compiler to bundle digest `27c84dfe…`.
- **Review / Check / Test**: implemented/checked v0.5 bridge (`bind-ckrs-v050`), profile/doctor live readback, `goal_key`, ACCEPTED evidence binding, `--ckrs-full`, single-lane reason, CEE provenance gate. Initial pytest output: `upgrade-2026.12.20-v03/evidence/pytest-l1d-v0.3.txt`; E2E raw: `AES/evidence/e2e/e2e-summary.json`.
- **Research**: CKRS research lane A and B audited v0.5 run artifacts, state/CEE weaknesses, doctor and fail-closed negatives.
- **RCA**: identified old 0.6.1 pin, stale doctor, mission-id reset, self-asserted ACCEPTED, missing full binding requirement, and self-asserted CEE provenance.
- **Repair**: added v0.5 bridge, goal_bindings, acceptance digest/evidence, `--ckrs-full`, `single_lane_reason`, provenance types/gates, AMBP r3 delta.
- **Regression**: existing tests updated to 0.3.0/r3; old v0.2 evidence retained; new v0.3 tests added; full pytest exit 0.
- **Acceptance**: iteration 1 baseline accepted for review; no Final acceptance before fresh review and delivery verification.

