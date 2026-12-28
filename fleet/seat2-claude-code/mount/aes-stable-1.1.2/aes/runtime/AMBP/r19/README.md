# AES AMBP r19 — Full-Stack Audit Remediation Baseline

- **Revision:** `2026.12.26-r19-fullstack-audit-remediation` (additive remediation of `AMBP/r18`)
- **Status:** `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY`
- **Release:** AES `1.1.1` · tag `v1.1.1`
- **Totals:** **159 REQ / 238 DAG / 315 AC**
- **Closure:** 78 product ACs `PASS_TESTED`; 26 R16 + 29 R17 construction CRs `CLOSED_R19_CONSTRUCTION_TESTED`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Owner authorization:** `AMBP/r19/governance/OWNER-RELEASE-GRANT-2026-12-26.md`

## Preservation

- r14/r16/r17/r18 bytes, tags and sealed evidence remain immutable.
- r19 is additive and changes only `AMBP/r19/**` plus root current pointers/evidence.
- PA owns verified intent anchors/projections/delta/migration; CKRS owns
  quote-bound evidence/history; AES is the thin control plane.

## Contents

- `sources.json`, `dag.tsv`, `acceptance/cases.tsv`, `TRACEABILITY.tsv`
- `bundle/` (six payloads bound to `AMBP/r19/evidence/INTENT-LEDGER.json`)
- `full_scope/{scope.json,oracle-lock.json}` (87 cases, 29 required outcomes, intent-bound)
- `governance/` (26 R16 + 29 R17 CRs closed; single-owner controls)
- `evidence/` (15-class/r19 closure, self-check, negative replay, source manifest, audit report)
- `validation/validate_r19.py` (r19 closure validator) and
  `validation/validate_r17.py` (portable immutable-r17 replay)

## Verification

- `python -B AMBP/r19/validation/validate_r19.py --root .`
- `python -B AMBP/r19/validation/validate_r17.py --root .` (78 expected historical planned entries)
- `python -B scripts/full_scope_gate.py run --root . --fs-dir AMBP/r19/full_scope --evidence-dir evidence/r19/full-scope --plan-revision 19`
- `python -B scripts/release_gate_r16.py --root . --release-grant evidence/r19/release-grant.json --claim-release`

All local receipts remain `TEST_ENV_ONLY`; no J5/host/formal qualification claim.
