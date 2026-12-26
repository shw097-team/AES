# HANDOFF — AES v1.1.1 / AMBP r19

## Current state

- **Release train:** AES `1.1.1`, AMBP `2026.12.26-r19-fullstack-audit-remediation`,
  CKRS `0.8.1`, PA Compiler `0.6.1`, PA FDE `0.5.1`.
- **Release status:** `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY`;
  local evidence `TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- **Read first:** `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `AMBP/r19/README.md`,
  `AMBP/r19/evidence/R19-SELF-CHECK.json`, `AMBP/r19/evidence/R19-GAP-REGISTER.json`.
- **Canonical paths:** repo root contains `AMBP/r19`, `evidence/r19`,
  `gpt-upgrade-2026-12-26-v111`, and `release/aes-1.1.1-plugin.zip`.

## Verification entry

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B AMBP\r19\validation\validate_r19.py --root .
python -B AMBP\r19\validation\validate_r17.py --root .
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r19\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r19\remote\readback.json
```

Expected historical replay: `validate_r17.py` reports exactly 78
`status_honesty:PLANNED_TEST_ALREADY_EXISTS` entries and all other checks green.
`validate_r19.py` must report `ok=true`, 159/238/315, intent ledger/bundle/scope
bound, closure and mirror valid.

## Next-session rules

1. Keep the single Owner/Main canonical writer per repo and disjoint write scopes.
2. Never edit r14/r16/r17/r18 historical bytes or earlier tags/ZIPs.
3. Any source/test/docs/profile change requires a fresh independent FSAR review,
   new full-scope ledger/anchor/manifests/secret scan, and new remote readback.
4. Local evidence stays `TEST_ENV_ONLY`; credentials never enter artifacts.
5. Optional non-blocking decisions remain Owner-only: license selection,
   external independent evaluation, J5/host signature.
