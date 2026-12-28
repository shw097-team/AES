# IMPLEMENTATION-ENTRY — AMBP r20

- **Revision:** `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`
- **Release:** AES `1.1.2`, tag `v1.1.2`; CKRS `0.9.0`; PA Compiler `0.6.1`; FDE `0.5.1`
- **Intent binding:** `AMBP/r20/evidence/INTENT-LEDGER.json`
- **Bundle:** `AMBP/r20/bundle/` (six exact payloads)
- **Full scope:** `AMBP/r20/full_scope/{scope.json,oracle-lock.json}`
- **Validation:** `python -B AMBP/r20/validation/validate_r20.py --root .`
- **Release gate:** `python -B scripts/release_gate_r16.py --root . --release-grant evidence/r20/release-grant.json --claim-release`
