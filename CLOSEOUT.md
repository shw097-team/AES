# CLOSEOUT — AES v1.1.1 / AMBP r19 audit remediation

## Release identity

- **AES:** `1.1.1`; **AMBP:** `2026.12.26-r19-fullstack-audit-remediation`; **build:** `r19-20261226`
- **Inner chain:** CKRS `0.8.1`; PA Blueprint Compiler `0.6.1`; PA FDE Stack `0.5.1`
- **Status:** `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Historical boundary:** r14/r16/r17/r18 bytes, tags and sealed evidence remain untouched.

## What changed (substance, not version-only)

- **Intent fidelity:** PA/AES reject forged locator-only explicit anchors, require
  verified external evidence fields and Owner authority for every lossy projection,
  make bundle PACK01/02 semantic checks real, bind handoff capsules to a ledger,
  and downgrade unbound artifacts to `UNVERIFIED_LEGACY`.
- **Inner-chain contract:** CKRS consumes the PA `owner_intent_anchors` schema,
  labels declared-only semantic reviews honestly, and preserves `semantic_pass=false`.
- **Runtime/CLI:** PA plugins ship a self-contained CLI bootstrap; canonical
  unversioned PA plugin ZIP pointers are current; AES doctor validates the
  current r19 bundle and installed-cache child runtimes.
- **Release/evidence:** path-independent matrix digest, explicit release grant
  schema checks, stricter installed-E2E/CR/acceptance evidence validation,
  readback revision/tag/asset binding, portable r17 historical replay, and a
  dedicated r19 validator.
- **Baseline:** additive `AMBP/r19` closes 159 REQ / 238 DAG / 315 AC with
  78 product ACs and 26 R16 + 29 R17 CRs; full-scope contract/oracle are bound
  to the r19 sources and intent ledger rather than only r14.

## Evidence

- `AMBP/r19/evidence/R19-CLOSURE-RECEIPT.json`
- `AMBP/r19/evidence/R19-SELF-CHECK.json`
- `AMBP/r19/evidence/R19-NEGATIVE-TESTS.json`
- `AMBP/r19/evidence/R19-AUDIT-REPORT.md`, `R19-GAP-REGISTER.json`
- `evidence/r19/` full-scope, installed E2E, delivery, remote readback, security,
  and acceptance receipts.
- Independent r19 FSAR review evidence is sealed after the frozen-subject review at
  `evidence/r19/full-scope/fsar-review.json` and `evidence/r19/review/review.json`
  (historical r18 review remains read-only under `evidence/v1/review/`).

## Honest limitations

- Local receipts are `TEST_ENV_ONLY`; no host/J5/formal-qualification claim.
- Windows sandbox ACL artifacts (`CodexSandboxUsers`) can cause the known
  strict trust-root tests to fail even on correct fail-closed code; never lower
  the trust policy to hide this.
- External evaluation and host signing remain separate optional Owner decisions.
