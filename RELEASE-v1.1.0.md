# RELEASE-v1.1.0 — AES 全棧主用升級發布（AMBP r18 / 2026-12-25）

- **Product:** AES `1.1.0`
- **AMBP:** `2026.12.25-r18-fullstack-construction-closure`（additive closure of r17；r14/r16/r17 immutable）
- **Release status:** `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`
- **Release tag:** `v1.1.0`
- **Inner chain:** PA Blueprint Compiler `0.6.0` · PA FDE Stack `0.5.0` · CKRS `0.8.0`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Owner authorization:** `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md` / `evidence/r18/release-grant.json`

## Scope closed
- 78 product ACs `AC-AES-229..306` → `PASS_TESTED` via owner-repo implementation, positive/negative/audit tests and receipts.
- 26 construction CRs (+3 r17 CRs) → `CLOSED_R18_CONSTRUCTION_TESTED` with owner-aligned canonical modules/tests (`AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv`, `AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json`).
- Core upgrades: PA trusted-pin intent anchors/projections/delta/compatibility/migration + append-only hash-chained ledger store; CKRS quote-bound raw-byte EvidenceSpan + append-only evidence store; AES intent binding/handoff/governance/15-class audit, four-component release gate, real four-ZIP installed-only E2E, split-LF anchor pins from merged main r2 fix.

## Artifacts
- `release/aes-1.1.0-plugin.zip` (SHA-256/bytes in `core/release-pin.json`)
- `gpt-upgrade-2026-12-24-v110/` (AES + CKRS + PA Compiler + PA FDE zips + `SHA256SUMS.txt`)
- Evidence: `evidence/r18/` (closure, anti-regression, delivery, installed-e2e, remote, final-acceptance), `evidence/v1/` (sealed independent review, audits, final gate, manifest verify, secret scan), `DELIVERY-MANIFEST.json`
- Independent review: `evidence/v1/review/` (fresh reviewer ACCEPT, 0 blocking)
- Full-scope acceptance: `evidence/r14/full-scope/acceptance-result.json` (`FULL_SCOPE_ACCEPTED`)

## Verification
- AES `v1/tests`: 250 passed (final seal)
- AES `tests`: 296 passed, 2 skipped; only 2 Windows sandbox ACL failures (`AES_VERIFY_GRANT_UNTRUSTED` in `test_vnext_pa_integration.py`)
- PA targeted tests 25 passed; CKRS plugin 72 passed + release identity 3 passed; r16/r17 validator negative-tests PASS
- Installed-only E2E: four release ZIPs extracted to clean temp root, all loaded modules under installed root, no path escape
- Release gate with Owner grant: `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY` (claim ceiling TEST_ENV_ONLY); main/publication readback in `evidence/r18/remote/readback.json`

## Upgrade / rollback
- Preserve historical r14/r16/r17 bytes and prior release ZIP/tag; deploy additive `release/aes-1.1.0-plugin.zip` or the upgrade bundle. Rollback target remains AES `1.0.0` LKG (`release/aes-1.0.0-loop1-20261224-plugin.zip`) per `evidence/r18/delivery/lkg.json`.
- Claim boundaries remain `TEST_ENV_ONLY` / `host_authenticity_verified=false`; no J5/host signature claim.
