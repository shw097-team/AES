# CKRS Formal Evaluation v2 (Plan C) — Evidence Package

This directory contains the self-contained, reviewable evidence for the CKRS v2 formal evaluation (Plan C).

## Result

- Official `research_eval.py compare` verdict: **`UPGRADE_EFFECTIVE`**
- v2 decision: **`UPGRADE_EFFECTIVE`**
- Candidate evaluation digest: `bb4c819dd095250783e6b2dbc448979655db4864c352ca38881941910edd5961`
- Comparison digest: `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`
- Target digest: `d39af11cbdb7b5950da8bcde6ad00fe8595de59898302075ea72fa1ade09d111`
- Baseline digest: `56e1bddffd5b11c9c116cffd3befc583f618b1728c2710940ad26c0718b9b722`
- Pre-registration freeze digest: `07b81cb2aac7931382dad73a0758ef826b64f0005f3ca6f3fa3f84bbcd602576`

## What is here

- `report/EVALUATION_V2_REPORT.md` — full final report (Traditional Chinese).
- `PREREGISTRATION.md`, `judge-protocol-v2.md`, `FREEZE.json` — protocol frozen before any v2 judge output.
- `target-v2/` — frozen baseline target, baseline inputs, source hashes, and verification-ready target JSON.
- `result-bundle-v2.json`, `candidate-evaluation-v2.json`, `comparison-v2.json`, `v2-decision.json` — final v2 artifacts.
- `judging/results/` — all 21 judge output files (18 formal + 3 dev), raw; `judging/aggregated/` — 3-judge aggregation audit; `judging/bundle-map-*.json` — blind label maps.
- `protocol/` — traceable upgrade telemetry, ledgers, suite.json, validation summaries.
- `answers/` — all 288 answer files (native/current baseline re-judged + formal upgrade candidate).
- `corpus/` — the four authorized RFC text snapshots.
- `dev/` — dev split answers, evaluations, and sanitized dev prompt.
- `prompts-sanitized/` and `scripts-sanitized/` — reading copies with local machine paths replaced by placeholders; `FREEZE.json` hashes refer to the original local files, not these sanitized reading copies.

## Verification notes

- 288/288 answer files pass citation validation (JSON schema/task_id, bounds, whitespace-normalized verbatim quote in range).
- 21/21 judge files pass structural validation; each bundle has 3 independent blind judges and pre-registered median/majority aggregation.
- `research_eval.py verify` on `target-v2/frozen/upgrade_target.json` passes with `baseline_rechecked=true`.
- The term `Authorization: Bearer` appears in some RFC excerpts/answers as RFC protocol text; a naive secret scanner may flag it. No credentials, tokens, or local secrets are included.
- Local absolute paths in raw judge prompts were machine-specific; they are replaced with placeholders only in the `*-sanitized/` reading copies and `dev/dev-prompt.txt`. Raw hashes for audit remain in the local workspace evidence and `FREEZE.json`.
