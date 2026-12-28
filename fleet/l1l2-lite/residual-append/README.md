# Residual append package (T08)

This package stages the six four-column fleet residuals and appends them through
AES's own `aes.r23.residual_ledger` only after a clean P1 sealed handoff.
It never self-accepts a residual, never creates a second ledger, and never writes
P1 files or any AES file other than the existing residual ledger on an explicitly
authorized clean-handoff execution.

## Files

- `PACKET.json` — six staged records (`R-FLEET-01` … `R-FLEET-06`) with four-column data
- `PACKET.sha256` — external SHA-256 pin for `PACKET.json`
- `scripts/p1_gate.py` — read-only P1 clean-handoff and AES-subject gate
- `scripts/preflight.py` — read-only preflight; writes receipts only to the caller's own evidence dir
- `scripts/append_residuals.py` — explicit `--execute` path; requires P1 gate clean and pinned event signer
- `scripts/shared_event.py` — idempotent append to this ticket's own shared-ledger segment

## Commands

```powershell
# Read-only preflight (expected while P1 is still HOLD: exit 2 BLOCKED_P1_NOT_CLEAN)
python -B fleet\l1l2-lite\residual-append\scripts\preflight.py `
  --workspace-root <AES_WORKSPACE> `
  --receipt-dir <TICKET_ROOT>\evidence\T08\preflight

# Executable path only after P1 is clean
$env:AES_RESIDUAL_EVENT_PRIVATE_KEY_FILE = "<out-of-band signer key path>"
python -B fleet\l1l2-lite\residual-append\scripts\append_residuals.py --execute `
  --workspace-root <AES_WORKSPACE> `
  --receipt-dir <TICKET_ROOT>\evidence\T08\execute `
  --append-shared-event --rebuild-projection
```

## Exit codes

- `0` — `READY_TO_EXECUTE` (when only preflight runs) or executed/PROPOSED pending acceptor
- `2` — `BLOCKED_P1_NOT_CLEAN` (loop input; no AES write)
- `3` — `BLOCKED_SIGNER_UNAVAILABLE` (no pinned event-signing private key; no write)
- `4` — packet/schema/preauth/chain error (no write)

## Handling of `R-FLEET-01`

`R-FLEET-01` is an S-level open blocker (`P1 clean handoff not confirmed`).
If a clean P1 handoff occurs, it is recorded as
`RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED` and is **not** submitted as a
residual. Only `R-FLEET-02` … `R-FLEET-06` are proposed as M-level residuals.

## Credential / signer discipline

The signer key is read only from an explicit external environment pointer or
CLI path into memory; it is never printed, written to receipts/logs, or placed
in the packet. If the key does not verify against the preauth-pinned public
key, execution stops with exit 3.

## Claim ceiling

`TEST_ENV_ONLY`; `host_authenticity_verified=false`. Acceptance remains with
the independent preauthorized acceptor; this package never self-accepts.
