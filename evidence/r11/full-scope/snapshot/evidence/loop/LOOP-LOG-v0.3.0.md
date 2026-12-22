# AES v0.3.0 Engineering LOOP Log (max 5 iterations)

## Iteration 1 — Baseline Delivery

- **Execute**: P-1 froze/copied `AES-PA-ASES` at PA `main@8a9493e` and `AES-CKRS` at CKRS `main@2ec7090`/v0.5.0; tree/plugin tree matched; both clones have no origin remote. AMBP sources r3 compiled with PA-ASES Blueprint Compiler to bundle digest `27c84dfe…`.
- **Review / Check / Test**: implemented/checked v0.5 bridge (`bind-ckrs-v050`), profile/doctor live readback, `goal_key`, ACCEPTED evidence binding, `--ckrs-full`, single-lane reason, CEE provenance gate. Initial pytest output: `upgrade-2026.12.20-v03/evidence/pytest-l1d-v0.3.txt`; E2E raw: `AES/evidence/e2e/e2e-summary.json`.
- **Research**: CKRS research lane A and B audited v0.5 run artifacts, state/CEE weaknesses, doctor and fail-closed negatives.
- **RCA**: identified old 0.6.1 pin, stale doctor, mission-id reset, self-asserted ACCEPTED, missing full binding requirement, and self-asserted CEE provenance.
- **Repair**: added v0.5 bridge, goal_bindings, acceptance digest/evidence, `--ckrs-full`, `single_lane_reason`, provenance types/gates, AMBP r3 delta.
- **Regression**: existing tests updated to 0.3.0/r3; old v0.2 evidence retained; new v0.3 tests added; full pytest exit 0.
- **Acceptance**: iteration 1 baseline accepted for review; no Final acceptance before fresh review and delivery verification.

## Iteration 2 — Review, RCA, Repair, Regression

- **Review / Test**: fresh-context code and AMBP reviewers reported P1/P2 findings on the initial candidate; reports preserved under `evidence/review/fresh-review-v03-{code,ambp}-1.md`.
- **Research / RCA**: root causes were fail-open `goal_key` derivation, doctor status inconsistency, M1 error-code drift, synthetic provenance mislabeled verified, loose v0.5 manifest rules, stale acceptance/version text, and unreconciled delivery claims.
- **Repair**: made `goal_key` a required 64-hex value (normally GoalCard digest), unified doctor fail-closed predicate, aligned `SINGLE_LANE_JUSTIFIED_REQUIRED`, separated synthetic gate from provenance verification, tightened v0.5 bridge manifest/JIT/schema checks and activation receipt checks, rewrote current docs/OpenSpec/acceptance, rebuilt AMBP r3 bundle.
- **Regression**: full pytest raw `evidence/tests/pytest-v03.txt` → `121 passed, 1 skipped`, exit 0; E2E `evidence/e2e/e2e-summary.json` ok; real v0.5 run binding and doctor `VERIFIED_READBACK`.
- **Acceptance**: iteration 2 repairs passed fresh code re-review (P0=0/P1=0); AMBP doc/status residuals handled before controlled delivery.

## Iteration 3 — Local Assurance and Delivery Preparation

- **Execute / Check**: built `aes_stack-0.3.0-py3-none-any.whl`, isolated install A/B, detached B and restored LKG copy; restored entrypoint version/doctor `VERIFIED_READBACK`.
- **Test**: secret scan 0 findings; repo delivery manifest checked, then rebuilt after generated build/egg-info artifacts were removed; final AMBP bundle digest `32b35490…`.
- **Research / RCA / Repair**: recommendation, design, tasks, OpenSpec requirements and acceptance nodes aligned; AC-26/AC-35 held until final delivery/re-review; non-blocking P2 residuals recorded.
- **Regression / Acceptance**: local candidate evidence accepted for controlled push; no `1+1>2`, J5, formal release or host authenticity claim.

## Iteration 4 — Controlled Delivery

- **Execute**: pushed AES v0.3.0 upgrades to `shw097-team/AES` main (`4635ebc`, manifest hygiene `243196a`); follow-up evidence/bookkeeping commit recorded in workspace readback.
- **Check / Test**: remote `main` readback equals local commit/tree; fresh clean clone verified version `0.3.0`, AMBP `2026.12.20-r3`, doctor ok, manifest 153/153, pytest `121 passed, 1 skipped` exit 0.
- **Review / Acceptance**: fresh code re-review ACCEPT (0 P0/P1); final AMBP re-review and post-review bookkeeping recorded with final delivery readback; success stops the L3 engineering LOOP without using Iteration 5.

