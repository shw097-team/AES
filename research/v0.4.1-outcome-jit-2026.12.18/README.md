# CKRS v0.4.1 Outcome-Driven JIT — Candidate Evidence

Status: **candidate implementation complete / 101 tests passed / isolated A/B NOT_RUN**.

This folder records the AMBP v3, implementation report, local-only plugin install
readback, portable delivery package metadata, LKG rollback receipt, frozen A/B
protocol/rubric/prompts, and acceptance mapping for CKRS v0.4.1.

Key facts:

- Product commit: `a640ed49a3b926ef5805e17599408ac38d97b931`
- Plugin tree SHA-256: `97eb080f9944b217902ba238ec3bee5f19a7580d4edfa4cfe18ca998a10ff982`
- AMBP v3 digest: `51fafdcada09ad71e168877ed598c193c101949496fd9225e572dde7447dd340`
- Regression: 101 passed; see `evidence/full-pytest-final-receipt.json`
- Candidate package: 47 files / 200,520 bytes / SHA-256 `782926706d1e8510507e4ac179f95340e56e7fbc98806f7c1099c8bfa24a7189`
- A/B runner: `ab_protocol/run_fair_ab.py` (self-test + credential-free preflight PASS; model execution NOT_RUN)

Not claimed:

- v0.4.1 has not been shown to outperform Native in a fresh isolated A/B.
- The single-task SUNF-VNMCE gate, when approved and run, supports only that
  task-level claim; a broad claim needs a separate multi-task benchmark.
- v0.3.0 formal evaluation v2 remains the released baseline and is untouched.

See `IMPLEMENTATION_REPORT.md`, `assurance/acceptance.json`, and
`ab_protocol/PROTOCOL.md`.
