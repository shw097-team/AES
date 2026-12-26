# RELEASE-v1.1.2 — AES 全棧全內鏈 CKRS 0.9.0 升格發布（AMBP r20 / 2026-12-26）

- **Product:** AES `1.1.2` (build `r20-20261226`)
- **AMBP:** `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` (additive release
  promotion; r14/r16/r17/r18/r19 bytes remain immutable)
- **Release status:** `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`
- **Release tag:** `v1.1.2`
- **Inner chain:** CKRS `0.9.0` · PA Blueprint Compiler `0.6.1` · PA FDE
  Stack `0.5.1`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Owner authorization:** `AMBP/r20/OWNER-AUTHORIZATION-2026-12-26.md`,
  `AMBP/r20/governance/OWNER-RELEASE-GRANT-2026-12-26.md`,
  `evidence/r20/release-grant.json`

## Scope

- **CKRS 0.9.0 GPT/ChatGPT upgrade:** canonical `AES-CKRS` release on local
  `main`/tag `v0.9.0`; deterministic 58-file
  `ckrs-0.9.0-skills-plugin.zip` (281,104 bytes; SHA-256
  `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692`);
  runtime/manifest identity `0.9.0`, `displayName=CKRS`; ZIP, receipts,
  notes, probe and test evidence carried in this release.
- **AES 1.1.2 / AMBP r20:** additive baseline carrying forward
  `159 REQ / 238 DAG / 315 AC` as `PASS_TESTED`, with fresh Owner intent
  ledger (`O-R20-01`), bundle, scope/oracle, dedicated validator and
  34-mutant negative harness.
- **Round-aware full stack:** r20-aware full-scope/trust-anchor/audit/release
  gates preserve r19/r14 verification paths; AES pins CKRS 0.9.0 tree/manifest/
  archive in lock, profile, runtime distribution checks and installed E2E.
- **Documentation / CI:** AES and CKRS README/AGENTS rebuilt for current truth;
  stale current-sounding docs marked historical; CI dependency step now uses
  the pinned CKRS 0.9.0 release asset checksum, not the old v0.6.0 commit.

## Artifacts

- `release/aes-1.1.2-plugin.zip` (SHA-256/bytes in `core/release-pin.json`)
- `gpt-upgrade-2026-12-26-v112/` (AES + CKRS + PA ZIPs + `SHA256SUMS.txt`)
- `AMBP/r20/`, `evidence/r20/`, `evidence/r20/full-scope/` and
  `trust-store/r20-anchor.json`
- `DELIVERY-MANIFEST.json`

## Verification and boundaries

Local full-stack gates, independent FSAR review, full-scope ledger, secret
scan, release gate and remote readback are recorded under `evidence/r20/` and
the workspace closeout. All evidence is `TEST_ENV_ONLY`;
`host_authenticity_verified=false`; no J5/host-signature, external formal
qualification or license decision is claimed. Historical tags, ZIPs and sealed
evidence remain untouched.
