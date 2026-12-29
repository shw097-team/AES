# AES P1 Delta — Read-Only External Review Request (unsigned cross-harness)

- Label: 未簽章外審/異 harness 複核
- Reviewer: seat-2 Claude Code 2.1.314 via OpenCode Go anthropic endpoint; model deepseek-v4.1-flash (1214); read-only (`--tools Read`, isolated config).
- Claim ceiling: TEST_ENV_ONLY; host_authenticity_verified=false; NOT a host-attested/signed verdict.
- Owner authority: 2026-12-28 P1 instruction (full WP-PEV3-01..08 + P0-6 AIKD + R-01..R-14 + seat2/review + trust-root slice + budget + AMBP r23 + closeout).
- P0 not reopened; P0 subject e087072e... not refrozen; historical bytes preserved.

## What to review (read these under code/ and evidence/)
1. code/src/aes/r23/touch_surface.py + residual_ledger.py: canonical touch-surface fail-up (unknown/symlink/caller-fake-diff -> S), dual countersign downgrade, sampling commitment, append-only hash-chain residual ledger, preauth acceptor, EVENT_DRIVEN reopen.
2. code/src/aes/r23/four_gates.py: Gate R/A/I/V anti-ritual checks; dedicated gate policy bindings; CV columns; terminal full suite; maker/checker and technical_pass/owner split.
3. code/src/aes/r23/release_gate_pev3.py: objective facts; UNKNOWN -> HOLD; Owner grant + signed readback; private acceptance has zero release authority; StoryForge UNVERIFIED_CLAIM vs POST_BOUNDARY_EVENT.
4. code/src/aes/r23/consequence_card.py + run_facade.py + cli.py: removed accepted=not errors; Owner decision explicit only; 8-field card; CLI exit from derived state.
5. code/src/aes/r23/ambp_r23.py + evidence/AMBP__r23__manifest.json: Gate A package; frozen denominator; verbatim Owner projections; bootstrap mandatory; four transition points (OPA shadow only, Cedar not installed, AIKD facts M/decision S, Hermes proposal only).
6. code/src/aes/r23/trust_root_slice.py + budget_calibration.py: deterministic preflight/drift/pyc/freeze-before-review/write-probe; 8 calibrated caps derived from DEFECT-TREND + history; incremental default, terminal full.
7. code/ckrs/scripts/ckrs_runtime/aikd.py + test_r23_aikd_near_template.py + fixture: duplicate-degree/near-template denominators; historical 56-capsule/10-content regression now FAIL_REPLACEMENT; facts-only only (never semantic_pass/PASS/decision authority).
8. evidence/P0-6-RECLASSIFICATION.json, R2 countersign, P1-BACKLOG, ledger summary, budget calibration, StoryForge qualification.
9. code/tests/test_pev3_*.py: check negative mutants truly fail closed rather than passing on existence.

## Required output
Return JSON:
{"decision":"PASS"|"REJECT","summary":"...","findings":[{"id":"F1","severity":"blocking|major|minor","claim":"...","evidence":"file:line"}],"required_actions":["..."]}
Rules: REJECT if any blocking fake-completion, fail-open, forged/self-accepted Owner, unverified overclaim, bypass, or missing negative proof. Minor documentation issues are non-blocking. Do not modify files (Read-only). Do not ask questions.
