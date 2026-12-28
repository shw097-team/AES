# OWNER-AUTHORIZATION-2026-12-25-r17 — AMBP r17 audit-remediated construction baseline

- Owner anchor: `O-R17-01` in `AMBP/r17/evidence/OWNER-INTENT-ANCHORS.json` (redacted verbatim sha `09d37939e597375ed5c3c28ff60bed3d78d00f4589d22889dd861a6245e2d844`).
- Scope: additive `AMBP/r17`; r14 and r16 are immutable baselines and are pinned by tree digest in `validation/validate_r17.py`.
- Full-scope obligation: preserve 156 REQ / 235 DAG / 306 AC, 78 planned product ACs, 26 open construction CRs; add r17 audit closure only.
- Authorized delivery: local evidence/artifacts plus push/readback to `shw097-team/AES` branch `ambp-r17-20261225`; no force push, no ruleset change, no history rewrite.
- Credential use: memory/subprocess environment only; never in argv/log/artifact; secret scan must be 0.
- No release grant: `HOLD_NO_RELEASE`; all receipts `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
- Stop condition: fresh independent review ACCEPT with 0 blocking findings and verified remote readback.
