# AES — Agentic Engineering Stack（v1.1.0 / AMBP r18 construction closure）

**Current local construction closure:** AES `1.1.0` | AMBP `2026.12.25-r18-fullstack-construction-closure` | build `r17-20261225` | profile `aes-joint`  
**Inner chain:** CKRS `0.8.0` (tree `d793fa13f4194564b182e7b8cc41d26418d9a31d992ab5e80ac2aaa94347fa52`) | PA-ASES Blueprint Compiler `0.6.0` | PA-ASES FDE Stack `0.5.0`  
**Claims:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; CEE `DESCRIPTIVE_ONLY`; `HOLD_NO_RELEASE` (no Owner release grant).  
**Current scope:** 159 REQ / 238 DAG / 315 AC; r15/r16 78 product ACs and 26 construction CRs closed in `AMBP/r18` with owner-repo implementation/tests/receipts. r14/r16/r17 historical bytes remain immutable.

## 1. What is implemented

- **AES control plane:** `src/aes/` thin orchestrator, plan registry, scope/full_scope gates, stages, evidence, governance, release gate, host/security.
- **Intent fidelity:** `intent_binding_v1.py` (Goal/Plan/ResearchRequest ledger binding), `intent_handoff_v1.py` (self-contained `HandoffIntentCapsule`), `intent_governance_v1.py` (Owner/AI/reviewer/history separation), `intent_audit_v1.py` (15-class final audit, mirror sync).
- **Inner-chain ownership:** PA-ASES owns canonical `oirp_v1`, `compiler_v1`, `sbb_v1`, `fde_v1`, `assure_v1`, `delivery_v1` and intent anchor/projection/delta/compatibility modules. CKRS owns `knowledge_v1`, production `knowledge`/`knowledge-v1` CLI, raw-byte EvidenceSpan verification and append-only evidence store. AES only consumes JSON receipts/adapters and never copies child domain implementations.
- **Shared harness:** `cee_v1` remains `DESCRIPTIVE_ONLY`; `jit_v1` and `prefab_v1` are shared AES control-plane harness capabilities with single owner `AES` (see `AMBP/governance/ADR-R16-SHARED-OWNER.md`).
- **Packaging:** four local artifacts: AES `1.1.0`, CKRS `0.8.0`, PA Compiler `0.6.0`, PA FDE `0.5.0`; deterministic fixed-timestamp LF ZIPs with manifests/receipts.

## 2. Verification

```powershell
$ws='C:\Projects\Agent_Workspace\AES_Workspace'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH="$ws\workstreams\r17impl\AES\src"
Set-Location "$ws\workstreams\r17impl\AES"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B scripts\release_gate_r16.py --root .
python -B scripts\verify_release_readback.py --root .
```

- Additive AMBP r18 closure receipt: `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`.
- Gateway evidence: `AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json`, `AMBP/r18/MIRROR-SYNC.json`, `AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv`.
- Release candidate: `release/aes-1.1.0-plugin.zip`, `gpt-upgrade-2026-12-24-v110/`, `core/release-pin.json`, `RELEASE-v1.1.0.md`.

## 3. Immutability & boundary

Historical tags, r14/r16/r17 AMBP bytes, released ZIPs and prior evidence are read-only. New work is additive under `AMBP/r18`, new build revision, new tests/evidence and new release candidate. Local receipts never claim J5, host signature, external certification or a released main promotion.

## Historical baseline

- `v1.0.0` / `2026.12.23-r14` / `loop1-20261224`; PA Compiler `0.5.0`; CKRS `0.7.0`; `core/toolchains/r14-toolchain.json` (immutable history).
