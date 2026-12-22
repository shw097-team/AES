# r8 Drift and Coverage Audit

- Product version: AES `0.7.0`; AMBP `2026.12.21-r8`; runtime `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`.
- Plugins: Blueprint Compiler `0.4.0`, FDE Stack `0.2.0`, CKRS `0.6.0`.
- CKRS plugin tree: `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`.
- AMBP bundle digest/content digest: see `AMBP/bundle/bundle.json` and `core/AES.lock.json` (recomputed on final build).
- Sources: 21 turns / 48 REQ / 51 DAG / 77 AC; acceptance: 77 cases, zero PLANNED.
- Historical tags v0.5.0/v0.6.0/v0.6.1 and CKRS v0.5.0/v0.5.1/v0.5.2 preserved; upstream workspaces untouched.
- No fourth plugin/runtime/scheduler; no required-check/ruleset change.
- Optional non-blocking: license current status, external evaluation, J5/host signature.
