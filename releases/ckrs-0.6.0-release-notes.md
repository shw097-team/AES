# CKRS v0.6.0 — Release Notes (2026-12-21)

- **Version**: `0.6.0` (formal release; R2-P8 remediation)
- **Release tag**: `v0.6.0`; previous primary/rollback LKG: `v0.5.2`
- **Release artifact**: `releases/ckrs-0.6.0-skills-plugin.zip`
- Size: 255,955 bytes; 56 files
- SHA-256: `47cdbbcc9ab1209690413b49c67e9b317f78e7ed163964ea66909ff475051cce`
- Plugin tree SHA-256: `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`

## Contents

- AIKD bounded deterministic runtime (`aikd-preview` / `aikd-evaluate` / `aikd-replacement-check`):
  DOC-00, EEE, five routes/12-slot, source/semantic/body coverage, capsule+prose, consent/EEE gates,
  partial preview vs replacement threshold, optional NRTV verdict/signature contract.
- Evidence verification hardening: material `VERIFIED` requires semantic alignment, independent origins
  and executed challenge when required; fake independence collapses.
- `strict_guard.py` integrated into handoff exporter; exact ledger rows, pre-resolve symlink checks,
  duplicate JSON, manifest/hash/extension allowlists.
- Tree pin registry/reconciliation and CLI `tree-pin-verify`.
- Contract family remains `ckrs-v0.5.0`; runtime dependency on PA-ASES remains `false`.

## Verification

- Full regression: **122 passed, 0 failed**
  (`releases/ckrs-0.6.0-pytest.txt`, receipt `releases/ckrs-0.6.0-pytest-receipt.json`).
- Official isolated Codex install probe: version `0.6.0`, tree matches source ZIP.
- LKG rollback drill: `v0.5.2` installed tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`; restore passed.

## Boundaries

- `TEST_ENV_ONLY`, `host_authenticity_verified=false`; no host attestation or formal external qualification.
- Workspace license remains current/all rights reserved; external evaluation/J5/host signature optional non-blocking.
- Prior public-RFC pilot `COST_FAIL` and historical frozen evidence unchanged; no superiority/cost claim.
