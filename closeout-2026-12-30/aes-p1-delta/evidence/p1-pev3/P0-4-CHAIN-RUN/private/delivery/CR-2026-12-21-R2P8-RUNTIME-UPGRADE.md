# CR-PA-ASES-2026-12-21-R2P8 — R2-P8 runtime remediation

- Owner authorization: 2026-12-21 AES full-stack LOOP / R2-P8 remediation.
- Plugin versions: `pa-ases-blueprint-compiler 0.3.5 → 0.4.0`、`pa-ases-fde-stack 0.1.1 → 0.2.0`.
- Product version/core: `0.1.0`／`core/2026.12.07-r1` unchanged.
- Runtime:
  - OIRP strict role projection, AI suggestion cannot become explicit, source→atom→body→REQ→case closure.
  - SBB Named→Selected→Qualified→Active, per-tool pin/license/smoke/exit/grant, no auto-install.
  - RCA Specialist R0–R3 / RCA-01..08 / minimal fix handoff / `rca_investigator.toml`.
  - strict gate: approved AES root/state DB ACL/ownership/fencing, every phase verify-grant; strict assure/deliver hardening.
- Verification: `python -B -m pytest -o addopts='' -q -p no:cacheprovider` → **750 passed, 1 skipped**;
  plugin install probe: both plugins installed=true/enabled=true at 0.4.0/0.2.0.
- Artifacts: `plugin-dist/pa-ases-blueprint-compiler.zip` SHA-256 `65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02`;
  `plugin-dist/pa-ases-fde-stack.zip` SHA-256 `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4`.
- Boundaries: `TEST_ENV_ONLY`, `host_authenticity_verified=false`; license/external evaluation/J5 optional non-blocking;
  old plugin ZIP bytes preserved in `archive/plugin-zips-v0.3.5-v0.1.1/`.
