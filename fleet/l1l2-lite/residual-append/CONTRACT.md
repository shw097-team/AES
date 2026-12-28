# Residual append package contract

1. **Single ledger**: only `AES/AMBP/governance/RESIDUAL-LEDGER.jsonl` via
   `aes.r23.residual_ledger`; no second ledger, no direct line editing.
2. **Preflight is read-only**: never calls `preflight(mutate=True)`, never
   opens the AES ledger for write, and never creates AES `__pycache__`
   (`sys.dont_write_bytecode=True` + `python -B`).
3. **Clean handoff gate**: requires closure subject/file-count match, freeze
   self-check binding, fresh reconciliation, all-five + technical_pass,
   Gate A pass, clean external verdict, no open holds/HOLD tokens, clean AES
   worktree, and two stable reads.
4. **Idempotence**: an existing residual ID in `state()` is skipped; partial
   runs can be resumed; shared-ledger events use idempotency keys.
5. **No self-accept**: only `PROPOSED` events are appended; acceptance is
   pending an independent preauthorized acceptor.
6. **Boundary**: only the existing AES residual ledger may be appended on a
   clean-handoff execution; no P1, Seat 2, three-track, or other AES file is
   written.
7. **Claim ceiling**: `TEST_ENV_ONLY`; `host_authenticity_verified=false`;
   no PASS/CLOSED or Owner acceptance claim.
