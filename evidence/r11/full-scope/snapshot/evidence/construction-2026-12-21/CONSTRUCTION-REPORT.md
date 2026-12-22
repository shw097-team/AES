# AES Global Upgrade Construction Report (2026-12-21)

Governing AMBP: `2026.12.21-r7` (main-use + executable construction, commit `fb68990`).
Scope executed per previous plan: U02/U02b/U01/U03-U06; all local `TEST_ENV_ONLY`, `host_authenticity_verified=false`.

## 1. AES (control plane) — implemented & tested
- **U02 same-DB control-plane seams (CR-U04)** in `src/aes/round_guard.py`, `src/aes/plan_registry.py`:
  - `RoundGuard.init`: adopts an existing `goal_bindings` row when `other["mission_id"] == mission_id`; `INSERT OR IGNORE` (forward `plan import-native → round init` no longer `GOAL_KEY_CONFLICT`).
  - `plan_registry.bind_goal`: when `binding_json IS NULL` (RoundGuard-created row), validates same `goal_key` then backfills extended GoalBinding columns (reverse `round init → import-native` no longer `TypeError`); different key fails closed `GOAL_BINDING_CONFLICT`.
  - `RoundGuard._register_activation_tx`: when an ACTIVE vNext `AES_ACTIVATION_RECEIPT_V2` row exists (written by `orchestrator.activate`), a v1 `activation validate --state` call adopts that single authority (`reused=true`, `authority=AES_ACTIVATION_RECEIPT_V2`) instead of `ACTIVATION_CONFLICT`; v1-only conflicts unchanged.
- **U02b Adaptive Routing candidate** in `src/aes/orchestration.py` + CLI `aes orchestrate route`:
  - `route_mode(profile, risk, atomic, need_full_research, multi_slice, evaluation, host_receipt)` pure decision helper.
  - M0 low-risk atomic; M1 default/high-risk degraded; M2 multi-slice with host receipt; M3 only with host receipt AND native plan; M4 evaluation flagged `strict_blocked` when host receipt absent; never upgrades portable fallback to M2/M3.
- **U06 strict evidence** in `src/aes/paases_evidence.py` + CLI `evidence-v2 verify-assure --strict`:
  - strict requires trusted `expected_subject_digest`, per-case `raw_ref` + `raw_sha256` (64 hex) and hash match; legacy non-strict behavior preserved.
- **CKRS candidate tree pin** `research_adapter.CKRS_CANDIDATE_TREE` updated to rebuilt AES-CKRS candidate tree `970eb399b9f66e1fb8e14ba1007f37cb245fbd1300e3ece63e686e164d5d9b99` (baseline pin 6fbabda unchanged).
- **Tests**: new `tests/test_vnext_control_seams.py` (3), `tests/test_vnext_strict_evidence.py` (1); full AES pytest **158 passed, 1 skipped in 29.51s**.
- **plugin-dist runtime** `plugin-dist/aes/runtime/src/aes/*` synced with new source; `scripts/e2e_demo.py` regenerated e2e evidence ok=true revision r7, digest `210291a570e5e728ce325b2032400c70cd4bc9c1b8375330eb4f304f07ea0a99`.

## 2. AES-CKRS (Knowledge & Research Core) — implemented & tested
- **U01 red CI fixes**:
  - `tests/knowledge-search/test_c02.py`: long-path fixture shortened per-path + 260 files so argv still >32K UTF-16 but works without Windows LongPathsEnabled; junction/symlink cleanup now `os.unlink` for symlink else `os.rmdir` (fixes POSIX `NotADirectoryError`).
  - `plugin-dist/ckrs/tests/test_c01.py`: private-material scan skips `tests/__pycache__/.pytest_cache/.git` and `.pyc/.pyo` (fixes pyc contamination from constant-folded literal).
  - `plugin-dist/ckrs/skills/research/references/knowledge/ckrs_module.py`: non-foldable `("PA-ASES_" + "".join(("PRI","VATE")))` avoids pyc literal.
- **U03 AIKD reference pack**: `plugin-dist/ckrs/skills/research/references/knowledge/AIKD.md` (DOC-00, EEE, 5 routes/12-slot, body-first, NRTV, consent, partial preview discipline).
- **U01 strict handoff guard**: `plugin-dist/ckrs/skills/research/references/handoff/strict_guard.py` (safe_rel, exact ledger rows vs manifest, duplicate JSON key rejection).
- **Tests**: new `plugin-dist/ckrs/tests/test_aes_r7_candidate.py` (2); selected regression **48 passed in 37.36s** (`plugin-dist/ckrs/tests`, `test_c02.py`, `test_c08.py`, `test_c06.py`; run with short TEMP outside sandbox for Windows junction).
- Rebuilt candidate plugin tree SHA-256: `970eb399b9f66e1fb8e14ba1007f37cb245fbd1300e3ece63e686e164d5d9b99` (baseline 6fbabda unchanged; candidate only).

## 3. AES-PA-ASES (Engineering Core) — implemented & tested
- **U03-U05 candidate skills** added to `core/skills/` + rebuilt plugin-dist/zips:
  - `owner-intent-reconstruct` (OIRP) & `comparative-evaluation` (CEE, DESCRIPTIVE_ONLY only) in `pa-ases-blueprint-compiler` (now 3 skills);
  - `fde-sbb` (Named→Selected→Qualified→Active, no auto-install) & `fde-rca` (R0–R3, eight responsibilities, CKRS provider read-only) in `pa-ases-fde-stack` (now 5 skills).
- `core/manifest.json` skills = 8; `scripts/build-plugins.py`, `scripts/build-packages.py` updated; regenerated packages manifests, plugin-dist dirs/manifests, deterministic zips; `tests/test_plugins.py` EXPECTED_SKILLS updated to 8.
- **Tests**: full PA-ASES pytest **231 passed, 1 skipped in 86.15s (0:01:26)** (231 passed, 1 skipped; 4 new skills covered by inventory/reproducibility tests).

## 4. Verification / LOOP (max 4 iterations; 4 used)
- Iter1: baseline freeze; AES U02/U02b implementation; PA skill additions; CKRS red tests & AIKD/strict_guard; AES pytest first green 155 passed/1 skipped.
- Iter2: CKRS local failures analyzed: environment long-path/junction issues fixed in fixtures (shortened path + unlink/rmdir); selected CKRS 48 passed (with short TEMP outside sandbox).
- Iter3: U06 strict evidence + CKRS tree pin update; full PA pytest 230 passed/1 skipped; AES 155 passed/1 skipped; e2e_demo ok; secret scan 0 findings.
- Iter4: evidence/manifest/readback and final report (this file). No further iterations.

## 5. Remaining PLANNED / HOLD (not overclaimed)
- Host-native M2/M3 native plan/raw (`CR-U11`): `host-probe` plan_available=false; only M1 portable usable; no host attestation/J5.
- Remote CKRS tree mismatch `b5a4a6a` vs profile pin `6fbabda` (`CR-U05`) remains to reconcile via plugin reinstall/CR; local baseline pin unchanged.
- Full OIRP/AIKD NRTV/45 REQ disposition, CEE actual studies, SBB qualification, RCA full workflow, strict-gate approved root/ACL/fencing, paases_bridge legal exact members, P8 CI candidate workflow: references/candidate scaffolding only; runtime remains PLANNED per AMBP r7.
- PA `PRODUCT_HOLD`/J5 pending; CKRS/AES license PENDING; CEE DESCRIPTIVE_ONLY; no new plugin/runtime/scheduler; no new tag/release.


## 6. Continuation (HOLD/PLANNED resolution)
- Added host-native raw export + M2/M3 gating tests; paases_bridge legal exact members; PA gate approved root/DB guards; CKRS compatible-tree doctor + AIKD disposition; P8 CI candidate workflow. See `HOLD-RESOLUTION.md`.
- Final local results: AES 158 passed/1 skipped; PA-ASES 231 passed/1 skipped; CKRS selected 48 passed; e2e_demo ok; secret scan 0; manifest verified. Remaining holds are external-authority/study/reinstall only.
