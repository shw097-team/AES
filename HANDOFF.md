# HANDOFF — AES v1.1.2 / AMBP r20

## Current state

- **Release train:** AES `1.1.2`, build `r20-20261226`, AMBP
  `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`, CKRS `0.9.0`, PA Compiler
  `0.6.1`, PA FDE `0.5.1`.
- **Status:** `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`;
  `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
- **Read first:** `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `AMBP/r20/README.md`,
  `AMBP/r20/evidence/R20-SELF-CHECK.json`,
  `evidence/r20/full-scope/acceptance-result.json`.
- **Intent fidelity:** the current goal is bound to
  `AMBP/r20/evidence/INTENT-LEDGER.json` (Owner anchor `O-R20-01`,
  `intent_fidelity` axis required in FSAR review).
- **Canonical artifacts:** `AMBP/r20`, `evidence/r20`,
  `release/aes-1.1.2-plugin.zip`, `gpt-upgrade-2026-12-26-v112`,
  `core/release-pin.json`, `DELIVERY-MANIFEST.json`.

## Verification

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B AMBP\r20\validation\validate_r20.py --root .
python -B scripts\full_scope_gate.py run --root . --fs-dir AMBP\r20\full_scope --evidence-dir evidence\r20\full-scope --plan-revision 20
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r20\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r20\remote\readback.json
```

## Next-session rules

1. Keep Main as the single canonical writer and use read-only/disjoint lanes.
2. Treat r14/r16/r17/r18/r19 and CKRS <0.9.0 bytes/tags as immutable; never
   force-push or rewrite published ZIPs/evidence.
3. Any source/test/profile/docs change after r20 seal requires fresh
   full-scope execution, independent FSAR review, r20 anchor, manifests,
   secret scan, release gate and remote readback.
4. Remaining optional Owner decisions: license selection, external
   independent evaluation, J5/host signature. Local evidence remains
   `TEST_ENV_ONLY`.
