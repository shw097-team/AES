> **v0.6.1 promotion（2026-12-21）：** AES `0.6.1`／tag `v0.6.1`／`MAIN_PRIMARY_RELEASED_V0_6_1`（CR-AES-024、Owner r9）；AMBP 維持 `2026.12.21-r7`；AES-CKRS `0.5.2`（tree `1ba016ff…`）；PA plugins `0.3.5`／`0.1.1` 不變（test-only main promotion）。v0.6.0/v0.5.0 舊 tags／bytes／歷史段落保留。

# AES v0.5.0 — CLOSEOUT

## 1. Identity and release state

- Product: AES — Agentic Engineering Stack `0.5.0`
- AMBP baseline revision: `2026.12.20-r6`
- Governance / release status: `MAIN_PRIMARY_RELEASED_V0_5_0` (`AMBP_MAIN_PRIMARY_RELEASED`)
- Release tag: `v0.5.0`
- Release URL: https://github.com/shw097-team/AES/releases/tag/v0.5.0
- Release commit: `fcff6fd2fec0ae2b9625133dd9c8c408d26da652`
- Release tree: `41beaf0b8c8f5e8c87914a4d76b662fa334bc03c`
- Owner authorization: `AMBP/OWNER-AUTHORIZATION-2026-12-20-v07.md`
- Change record: `CR-AES-021`; release notes: `RELEASE-v0.5.0.md`
- Runtime status: `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`
- Qualification boundary: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; PA-ASES `PRODUCT_HOLD`／J5 pending; CKRS/AES license `PENDING`; CEE `DESCRIPTIVE_ONLY`; R2-P8 `PLANNED`.

## 2. Completed and promoted

- R2-P0..R2-P7 runtime implemented and locally tested: vNext contracts/migration, host adapter, PlanRevision CAS, orchestrator/grant/lease, delegation/worktree, bounded effect/recovery, CKRS v0.5 handoff, PA evidence adapter, VNext CLI.
- AMBP r6 docs, sources, bundle (`016fd307d4ebb302077d9fde4861b75dc77d8d7e137cc6341ac9f93e6dee179b`), acceptance, review, LOOP and delivery evidence are in `main`.
- Installable release artifacts:
  - `release/aes-0.5.0-plugin.zip` (inside repo)
  - `aes-0.5.0-full.zip` (GitHub Release asset)
  - `aes_stack-0.5.0-py3-none-any.whl` (GitHub Release asset)
- `plugin-dist/aes/` provides portable `plugin.json`, `.codex-plugin/plugin.json`, `skills/aes-workflow/SKILL.md`, self-contained `runtime/`, and `scripts/aes_cli.py`.
- AES series targets are centralized in `shw097-team/AES`:
  - `aes-series/aes-pa-ases/baseline` and `aes-series/aes-pa-ases/candidate-aes-v050-strict-gate`
  - `aes-series/aes-ckrs/baseline` and `aes-series/aes-ckrs/candidate-aes-v050-handoff`
- Upstream `PA-ASES` and `CKRS` repos are frozen with README no-longer-updated notices (PR #17 / PR #1); future updates concentrate in AES and AES series.

## 3. Candidate-vs-main audit

- Approved v0.5.0 release content is merged into AES `main`, tagged `v0.5.0`, and published in GitHub Release. No approved release artifact remains only in a discard/candidate layer.
- AES-PA-ASES/AES-CKRS additive candidate changes are intentionally kept on their series refs in AES repo because upstream CKRS/PA-ASES repos are frozen; baseline tags remain untouched and are not discardable.
- R2-P8 remains `PLANNED` by policy and is not represented as completed. R2-P7-PG promotion was explicitly authorized by Owner v07 and is recorded in CR-AES-021.

## 4. Verification evidence

- Local pytest: `145 passed, 1 skipped` — `evidence/tests/pytest-v07.txt`, `evidence/tests/pytest-v07-receipt.json`.
- Prior r6 runtime suite: `143 passed, 1 skipped` (`pytest-v06*`) retained as history.
- Clean clone at tag `v0.5.0`: version ok, doctor ok, manifest verify ok.
- Secret scan: `evidence/security/secret-scan-v07.json` (0 findings).
- Manifest: `DELIVERY-MANIFEST.json` verified with 0 missing/unlisted/mismatch at release commit.
- Release readbacks: `upgrade-2026.12.20-release-v05/RELEASE-ARTIFACTS.json`, `FINAL-RELEASE-READBACK.json`, workspace `FINAL-REMOTE-READBACK.json`.
- Fresh review: `evidence/review/fresh-review-v06-code.md`; known structural limitations documented.

## 5. Engineering hygiene

- `C:\Projects\Agent_Workspace\AES_Workspace\upgrade-2026.12.20-release-v05` is the canonical v0.5.0 release handoff directory (artifacts, hashes, readback, report).
- `upgrade-2026.12.20-runtime-v05` is the historical implementation/LOOP work directory; temporary bundles, freeze clones, clean-clone directories, install trees, caches and obsolete replacement scripts were removed after preserving reports/JSON evidence.
- Workspace cleanup inventory: `C:\Projects\Agent_Workspace\AES_Workspace\CLEANUP-MANIFEST.json`.
- Older `upgrade-2026.12.20-v03/v04/v05` and prior evidence remain as historical audit records, not current release inputs.

## 6. Rollback

- Product rollback target: previous main commit `2169618fc16c82fa0317e877ffe8a1c564b63f76` or baseline `009bf89be447af50240e22fbbbff6a9341a5a9f1` for full v0.4 rollback; preserve tags/evidence.
- Plugin/install rollback: remove installed `aes` plugin and use prior package; never edit SQLite state manually; reconcile effects; do not revert CKRS 0.6.x.
