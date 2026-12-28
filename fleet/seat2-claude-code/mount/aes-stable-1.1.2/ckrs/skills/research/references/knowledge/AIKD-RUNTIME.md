# AIKD runtime input/output contract (R2-P8 runtime, implemented local-tested)

> Deterministic, bounded structural runtime in `scripts/ckrs_runtime/aikd.py`.
> It does **not** qualify semantic truth, train models, or verify external
> signatures cryptographically.  It reports what the caller supplied and
> fails closed on missing structural gates.

## Commands

| Command | Purpose | Exit code |
|---|---|---|
| `aikd-preview` | Full structural preview/result; safe for partial corpora | 0 (input valid) |
| `aikd-evaluate` | Same engine + optional external NRTV verdict/signature files | 0 (input valid) |
| `aikd-replacement-check` | Replacement gate decision (`allowed` / `ok`) | 0 allowed, 1 not allowed |

Common args: `--input <corpus.json>` required; `--nrtv-verdict <json>`;
`--nrtv-signature <json>`; `--out <dir>` (writes `AIKD-RESULT.json`,
`AIKD-COVERAGE.json`, `AIKD-OPEN.md`).

## Status semantics

- `PARTIAL_PREVIEW`: at least one structural gate is unmet; replacement claim
  is forbidden (`replacement_claim_allowed=false`, `allowed=false`).
- `FAIL_REPLACEMENT`: hard boundary violation (model/persona consent boundary
  missing/invalid or EEE flattening/demotion/component violation).  Still
  returns the bounded report with reasons; replacement is refused.
- `PASS_REPLACEMENT`: all structural gates met, including source/semantic/body
  coverage, DOC-00 complete, EEE protected, routes/capsules/prose/evidence
  complete, consent valid when applicable, and external NRTV verdict bound to
  a supplied signature with threshold >= 0.9 and zero critical omissions.
  `claim_ceiling` remains `LOCAL_CONTRACT_ONLY_NOT_FORMAL_RELEASE_QUALIFICATION`.

## Gate names (`result.replacement.gates`)

`sources_complete`, `semantic_coverage_complete`, `body_coverage_complete`,
`doc00_complete`, `eee_boundary_protected`, `routes_valid`,
`capsules_and_prose_complete`, `evidence_bound`,
`model_persona_boundary_ok`, `nrtv_signed_threshold_met`.

## Coverage denominators (`result.coverage`)

- `source`: complete parsed/authorized source rows / declared source rows.
- `semantic`: adopted clusters with complete capsule + valid evidence /
  adopted clusters.
- `body`: 12-slot present count across adopted clusters /
  12 × adopted cluster count.

They are never merged into a single percentage.  Missing slots render as
`來源中未提及` with a `missing_reason`; missing content is never invented.

## NRTV interface

Optional verdict fields: `evaluator`, `blinded`, `closed_book`,
`frozen_target`, `closed_book_correct_rate` (or `score`), `critical_omissions`.
Optional signature object: `signer`, `signature`, `subject_sha256` where
`subject_sha256` must equal the SHA-256 of canonical JSON of the verdict
(excluding `signature`/`signature_status`).  With no signature:
`signature_status=ABSENT_LOCAL_UNVERIFIED`, `local_unverified=true`,
`blocks_runtime=false`, `gate_pass=false`.  With a structurally bound
signature: `signature_status=EXTERNAL_SIGNATURE_BOUND_UNVERIFIED_LOCALLY`,
`cryptographic_verification=NOT_PERFORMED_LOCAL_NO_TRUST_ROOT`.

## Reproducibility / bounds

- No timestamps; `input_digest` is SHA-256 of canonical JSON of corpus +
  optional verdict/signature.
- Input file cap 4 MiB; sources ≤256, terminology ≤256, EEE ≤128, clusters
  ≤256; output text fields capped; issues list capped at 200 with
  `issues_truncated`.
