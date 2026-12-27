# AES — Agentic Engineering Stack (v1.1.2 / AMBP r20 / CKRS 0.9.0 promotion)

**Current release:** AES `1.1.2` · build `r20-20261226` · AMBP
`2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` · profile `aes-joint` · tag
`v1.1.2`

**Release status:** `RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY`

**Inner chain:** CKRS `0.9.0` (GPT/ChatGPT upgrade release) · PA-ASES
Blueprint Compiler `0.6.1` · PA-ASES FDE Stack `0.5.1`

**Claims:** `TEST_ENV_ONLY` · `host_authenticity_verified=false` · CEE
`DESCRIPTIVE_ONLY` · no J5, host-signature or formal-qualification claim.

## What this release delivers

- **CKRS 0.9.0 GPT/ChatGPT package:** deterministic 58-file
  `ckrs-0.9.0-skills-plugin.zip` (281,104 bytes; SHA-256
  `72b71c89099efd509ce9dae0b5df08479fba44d8a6d09b00c1661059a1a77692`),
  normalized `displayName=CKRS`, runtime/manifest `0.9.0` identity, and
  release status `RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY`. Canonical
  CKRS commit/tag `main`/`v0.9.0` is published from `AES-CKRS`; its ZIP and
  receipts are also carried in this AES upgrade bundle and GitHub release.
- **AES 1.1.2 / AMBP r20 additive baseline:** carries forward the complete
  `159 REQ / 238 DAG / 315 AC` universe as `PASS_TESTED`, binds a fresh
  Owner intent ledger (`O-R20-01`) and adds release-promotion evidence without
  rewriting `AMBP/r14`, `r16`, `r17`, `r18` or `r19`.
- **Round-aware full-stack control plane:** `full_scope.py`,
  `trust_anchors.py`, `intent_audit_v1.py`, `loop_audit.py` and
  `release_gate_r16.py` now resolve the current r20 scope, ledger, anchor,
  acceptance evidence and installed E2E instead of silently reading stale r19
  receipts. `r20-anchor.json` is a new external anchor; r14/r19 anchors remain
  intact.
- **CKRS 0.9.0 binding:** `core/AES.lock.json`, `core/profiles/aes-joint.json`,
  `child_runtime.py`, `orchestration.py`, bridges and tests pin CKRS `0.9.0`
  tree `7ed12f868107d82673d44a333c0cb4d9a499a3e1efd0271f8bdeaf365e2236aa`
  and manifest
  `c49a420bf1dea7be51af47d6e385ce03a9bd01b07db15de37ed672904573b858`.
- **Release integrity:** deterministic AES ZIP, `gpt-upgrade-2026-12-26-v112/`
  bundle (AES 1.1.2 + CKRS 0.9.0 + PA 0.6.1/0.5.1), fresh r20 full-scope
  ledger/independent FSAR/anchor, secret scan, release gate, remote readback
  and delivery manifest.
- **Documentation and hygiene:** AES/CKRS `README.md` and `AGENTS.md` rebuilt
  for current truth; stale CI pins and current-contract tests updated; local
  promotion and cleanup manifests recorded outside the immutable evidence.

## Verify from the canonical repo

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B AMBP\r20\validation\validate_r20.py --root .
python -B AMBP\r19\validation\validate_r19.py --root .   # historical r19, unchanged
python -B scripts\full_scope_gate.py run --root . --fs-dir AMBP\r20\full_scope --evidence-dir evidence\r20\full-scope --plan-revision 20
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r20\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r20\remote\readback.json
```

The r20 validator checks the 159/238/315 carried universe, r14-r19 immutable
pins, intent ledger/bundle, scope/oracle, CKRS 0.9.0 archive/tree pin and
absence of unresolved placeholders. The dedicated r20 negative harness
rejects 34 tamper mutations.

## Evidence and historical preservation

- Current baseline and receipts: `AMBP/r20/`, `evidence/r20/`,
  `release/aes-1.1.2-plugin.zip`, `core/release-pin.json`,
  `DELIVERY-MANIFEST.json`.
- Inner-chain package: `gpt-upgrade-2026-12-26-v112/` (AES, CKRS, PA ZIPs,
  `SHA256SUMS.txt`, README).
- **Immutable history:** `AMBP/r14`, `r16`, `r17`, `r18`, `r19`; historical
  `evidence/r14..r19`; prior release ZIPs/tags/notes; `core/ledger-pin.json`
  remain untouched. Local evidence is `TEST_ENV_ONLY`; the host cache is
  verified against exact release bytes rather than trusted by path alone.
- **Rollback / prior release:** `v1.1.1` (AES 1.1.1 / CKRS 0.8.1 / PA
  0.6.1/0.5.1) remains preserved as rollback LKG.
- **Historical baseline:** AES `1.0.0` / AMBP `2026.12.23-r14` / CKRS `0.7.0`
  / PA Compiler `0.5.0` / FDE `0.4.0` remains the sealed historical baseline.
- No second scheduler, daemon, writable goal/plan or fourth runtime was added.

## AMBP r22 construction closure (additive)

- **Status:** `AMBP_R22_R21_CONSTRUCTION_CLOSURE_LOCAL_TEST_ENV_ONLY`
- **Closure evidence:** `evidence/r22/AMBP/r22/` (43/43 admitted r21 WPs implemented;
  126/126 new r21 ACs PASS; carried universe remains 183 REQ / 288 DAG / 441 AC).
- **Runtime modules:** additive `src/aes/r21/` control-plane package, policy pin
  `core/OWNER_POLICY.lock.json`, PA-ASES `policy_gate.py`, and thin seam wiring in
  `effects_v2.begin_effect`, `control_ledger`, `full_scope` and `loop_audit`.
- **Enforcement defaults:** effect policy/PA gate runs before the ledger
  transaction; Dynamic Harness host enforcement and lease validity require real
  registered callbacks (otherwise `HOST_NOT_ENFORCEABLE`/fail-closed).
- **Executed evaluation evidence:** `evidence/r22/AMBP/r22/evidence/` persists the
  real private-evaluation receipt (measured attempts + executed semantic mutants)
  and the validator binds every semantic closure artifact and replay hash.
- **Verify:** `python -B evidence\r22\AMBP\r22\validation\validate_r22.py --root .`
  and `python -B -m aes r21 --help` / `python -B -m aes policy explain --facts ...`.
- **Boundary:** local `TEST_ENV_ONLY`; `host_authenticity_verified=false`; historical
  r14–r21 bytes, tags and release ZIPs remain immutable.

