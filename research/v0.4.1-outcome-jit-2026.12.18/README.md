# CKRS v0.4.1 Outcome-Driven JIT — Candidate Evidence

Status: **candidate implementation complete / 101 tests passed / isolated A/B NOT_RUN**.

This folder records the AMBP v3, implementation report, local-only plugin install
readback, portable delivery package metadata, LKG rollback receipt, frozen A/B
protocol/rubric/prompts, and acceptance mapping for CKRS v0.4.1.

Key facts:

- Product commit: `798b9590b83bdba050dc8dfda16a2b255c30acd8`
- Plugin tree SHA-256: `9b427456519cf275af72ead4b2195db9036e63209dae6a4aa690f1ff79b79c01`
- AMBP v3 digest: `51fafdcada09ad71e168877ed598c193c101949496fd9225e572dde7447dd340`
- Regression: 101 passed; see `evidence/full-pytest-final-receipt.json`
- Candidate package: 47 files / 200,434 bytes / SHA-256 `3ecaa0ff0366ca2e965fe1700545a12e7aa502ba834dbbb9eb665f4da73fd3ed`

Not claimed:

- v0.4.1 has not been shown to outperform Native in a fresh isolated A/B.
- The single-task SUNF-VNMCE gate, when approved and run, supports only that
  task-level claim; a broad claim needs a separate multi-task benchmark.
- v0.3.0 formal evaluation v2 remains the released baseline and is untouched.

See `IMPLEMENTATION_REPORT.md`, `assurance/acceptance.json`, and
`ab_protocol/PROTOCOL.md`.
