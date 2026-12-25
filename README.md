# AES — Agentic Engineering Stack（v1.1.0 / AMBP r18，main-use release grant 2026-12-25）

**Current release:** AES `1.1.0` · AMBP `2026.12.25-r18-fullstack-construction-closure` · build `r17-20261225` · profile `aes-joint` · tag `v1.1.0`
**Release status:** `RELEASED_V1_1_0_AMBP_R18_MAIN_LOCAL_TEST_ENV_ONLY`（Owner release grant 2026-12-25 recorded；main-use promotion/publication readback in `evidence/r18/remote/readback.json`）
**Inner chain:** CKRS `0.8.0` (tree `d793fa13f4194564b182e7b8cc41d26418d9a31d992ab5e80ac2aaa94347fa52`) · PA-ASES Blueprint Compiler `0.6.0` · PA-ASES FDE Stack `0.5.0`
**Claims:** `TEST_ENV_ONLY` · `host_authenticity_verified=false` · CEE `DESCRIPTIVE_ONLY` · no J5/host-signature/formal-qualification claim.
**Scope:** 159 REQ / 238 DAG / 315 AC. r15/r16 78 product ACs and 26 construction CRs (plus 3 r17 CRs) are closed in `AMBP/r18` with owner-repo implementation/tests/receipts. r14/r16/r17 historical bytes remain immutable and pinned.

## 1. Release at a glance

| Item | Released value |
|---|---|
| AES control plane | `1.1.0` (`src/aes/`) |
| AMBP baseline | `2026.12.25-r18-fullstack-construction-closure` (`AMBP/r18/`) |
| PA Blueprint Compiler | `0.6.0` |
| PA FDE Stack | `0.5.0` |
| CKRS | `0.8.0` (tree `d793fa13…`) |
| Release ZIP | `release/aes-1.1.0-plugin.zip` (pin in `core/release-pin.json`) |
| Upgrade bundle | `gpt-upgrade-2026-12-24-v110/` with `SHA256SUMS.txt` |
| Release notes | `RELEASE-v1.1.0.md` |
| Owner authorization | `AMBP/r18/governance/OWNER-RELEASE-GRANT-2026-12-25.md`, `evidence/r18/release-grant.json` |
| Independent review | `evidence/v1/review/` (fresh FSAR reviewer, ACCEPT 0 blocking) |
| Full-scope/audit evidence | `evidence/r14/full-scope/`, `evidence/r18/`, `evidence/v1/audits,delivery,security,review/` |
| Closeout/handoff | `CLOSEOUT.md`, `HANDOFF.md` |

## 2. What v1.1.0 delivers

- **AES thin control plane:** orchestration, plan registry, full-scope gates, stages, evidence, governance, release gate, host/security and fail-closed doctor.
- **Intent fidelity:** `intent_binding_v1.py` (GoalCard/PlanRevision/ResearchRequest ledger+projection binding), `intent_handoff_v1.py` (self-contained `HandoffIntentCapsule`), `intent_governance_v1.py` (Owner/AI/reviewer/history separation), `intent_audit_v1.py` (15-class final audit, mirror sync, status honesty).
- **Inner-chain ownership:** PA-ASES owns canonical `oirp_v1`, `compiler_v1`, `sbb_v1`, `fde_v1`, `assure_v1`, `delivery_v1` and intent anchor/projection/delta/compatibility/migration modules plus append-only ledger store; CKRS owns `knowledge_v1`, production `knowledge`/`knowledge-v1` CLI, raw-byte EvidenceSpan verification and append-only evidence history. AES consumes JSON receipts/adapters only and never copies child domain implementations.
- **Release safety:** four-component release gate (substance, clean repos, evidence, closure), owner release-grant separation, installed-only E2E from the four actual release ZIPs, deterministic manifests/receipts, split-LF anchor validation and external detached trust anchor.
- **Shared harness:** CEE remains `DESCRIPTIVE_ONLY`; JIT/prefab are AES-owned shared harness capabilities (single owner `AES`, see `AMBP/governance/ADR-R16-SHARED-OWNER.md`).

## 3. Install / verify

Local canonical main worktree: `C:\Projects\Agent_Workspace\AES_Workspace\AES`

```powershell
Set-Location C:\Projects\Agent_Workspace\AES_Workspace\AES
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -q -p no:cacheprovider v1/tests tests
python -B scripts\release_gate_r16.py --root . --release-grant evidence\r18\release-grant.json --claim-release
python -B scripts\verify_release_readback.py --root . --readback evidence\r18\remote\readback.json
```

Expected local boundary: `TEST_ENV_ONLY`, `host_authenticity_verified=false`; full-scope status `FULL_SCOPE_ACCEPTED`; release gate decision `RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY` when invoked with the recorded Owner grant. SDK/plugin artifacts in `release/` and `gpt-upgrade-2026-12-24-v110/` are deterministic fixed-timestamp LF-safe ZIPs.

## 4. Evidence & release publications

- Closure receipts: `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`, `CR-CLOSURE-RECEIPTS.json`, `AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv`.
- Mirror/immutability: `AMBP/MIRROR-SYNC.json`, `AMBP/r18/MIRROR-SYNC.json`; r14/r16/r17 tree digests pinned by `AMBP/r17/validation/validate_r17.py`.
- Sealed verification: `evidence/v1/review/review.json` + `fsar-raw.md`, `evidence/v1/audits/*.json`, `evidence/v1/audits/final-gate.json`, `evidence/v1/delivery/manifest-verify.json`, `evidence/r14/full-scope/ledger.json,acceptance-result.json,fsar-review.json`, `evidence/r18/final-acceptance/summary.json`, `evidence/r18/remote/readback.json`.
- Delivery manifest: `DELIVERY-MANIFEST.json` (verified 2,781 files at release seal).

## 5. Boundaries & historical preservation

- Historical tags/ZIPs, AMBP r14/r16/r17 bytes and prior sealed evidence are read-only; new work is additive under `AMBP/r18`, new build/evidence and additive release assets.
- Single Owner/Main canonical writer; one writer per repo; no fourth runtime/plugin/scheduler/daemon or second intent ledger.
- Credentials are used only from memory/subprocess environment and never enter repo/log/argv/artifacts.
- Historical baseline: `v1.0.0` / `2026.12.23-r14` / `loop1-20261224`; PA Compiler `0.5.0`; CKRS `0.7.0`; `core/toolchains/r14-toolchain.json` (immutable history).
