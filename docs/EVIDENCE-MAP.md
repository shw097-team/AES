# AES v0.3.0 Evidence Map

| Claim / gate | Evidence | Status / limit |
|---|---|---|
| CKRS v0.5.0 baseline + 0.6.x counterexamples | `core/AES.lock.json`, `AMBP/OWNER-AUTHORIZATION-2026-12-20-v03.md`, root research report | local/owner decision; structural |
| P-1 freeze / import | `evidence/freeze/BASELINE-FREEZE.json`, `evidence/freeze/*.sha256`, `AES_Workspace/upgrade-2026.12.20-v03/evidence/p1-*.json` | tree/plugin tree matched, no origin, private snapshot |
| AMBP r3 compiled bundle | `AMBP/sources.json`, `AMBP/bundle/bundle.json`, `AMBP/bundle/discovery.json` | PA-ASES Blueprint Compiler; bundle digest verified |
| v0.5 run binding | `evidence/e2e/ckrs-v050-binding-receipt.json`, `evidence/external/ckrs-v050-run-2026-12-20/` | `LOCAL_TEST_ENV_ONLY_STRUCTURAL`, host_auth=false |
| Legacy 0.6.1 isolation | `src/aes/ckrs_bridge.py`, tests/test_ckrs_bridge.py | legacy only; activation rejects |
| Unit/integration tests | `evidence/tests/pytest-v03.txt`, `evidence/tests/pytest-v03-receipt.json` | TEST_ENV_ONLY; named skip if host lacks symlink privilege |
| E2E | `evidence/e2e/e2e-summary.json`, `evidence/e2e/*json` | host probe caller list; no host attestation |
| CEE provenance | `src/aes/cee.py`, `tests/test_cee.py`, synthetic demo | synthetic only/NOT_PROVEN; no real study |
| Fresh reviews | `evidence/review/fresh-review-v03-*.md` | new-context read-only reviews; final re-review appended |
| Secret scan | `evidence/security/secret-scan-v03.json` | repo files only; token compared in memory |
| Delivery / push | `evidence/delivery/`, `AES_Workspace/upgrade-2026.12.20-v03/delivery-final/`, workspace `FINAL-REMOTE-READBACK.json` | reviewed subject + final bookkeeping commit remote readback/clean-clone verified |

## Explicit limitations

- Native Plan E2E `LIMITED`; no `plan/update_plan` tool on this host.
- `1+1>2`, quality/cost superiority `NOT_PROVEN`.
- PA-ASES `PRODUCT_HOLD`/J5 pending; CKRS/AES license `PENDING`; formal release `NOT_AUTHORIZED`.
- Historical v0.1.0/v0.2.0 evidence remains in git history; not current baseline.

