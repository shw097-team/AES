# Native Read-Only Lane Results (Main synthesis input)

## Lane 1 — Authoritative plan (agent 01a2a25a-e58d-7821-8eaa-ec7696b06551)

- Read all 1500 lines; confirmed plan metadata `AES-R0-Core plan.1`, FAIL-CLOSED, no construction authorization.
- Extracted CORE-01..12 dependencies/artifacts/consumers/negatives; 6 research gates; 24 event/degrade rows; 18 gates; 36 TT nodes; 22 CRs; 8 change paths; 12 check contracts; 40 CJ obligations.
- Noted internal inconsistencies: missing 2.1/4.3-4.5 numbering, duplicate Appendix A, 28 input rows only 20 unique SHA (8 duplicates), Core plan covers 9/18 global R0 packages, CR table has no P0/P1 labels, CKRS CLI not executed at authoring.

## Lane 2 — Blueprints, discussion, prior R0 (agent 01a2a25a-e7d3-7042-8636-251babe28cf5)

- Original Owner intent: thin Commander dispatch/supervise only; no self-close; branches may not announce completion; Native-first/no reinvent wheel.
- Design: thin contract adapter, one Native ACTIVE Plan, one shared Reviewer capability (RRR/ABAR/TASK-PHASE/FSAR), prior r12 valid only for old scope, new ABAR applies v1 changes via CR.
- Conflicts captured: zero-contact vs control state writes; two LOOP phrasing vs single Goal/Plan/terminal; PASS vs ACCEPT enum; JIT seven names mismatch; legacy metadata/version and dirty agent repo drift.
- External 2026-11+ support/counterevidence mapped to SUPPORT only; no local telemetry.

## Lane 3 — Repo/runtime audit (agent 01a2a25a-e932-7960-ab82-87c8b2fe1c10)

- Source-observed: single ACTIVE plan/CAS exists; however RoundGuard.finish(ACCEPTED) writes own `missions.state=ACCEPTED` on any matching accepted binding without terminal/scope guard; dual mission/effect state families; global plan revision revocation; no persisted reviewer/acceptance invalidation.
- RRR/ABAR missing (`ABAR|RRR` no match in src/tests/scripts/.codex/core); only FSAR TOML; `test_core_lane_admission.py` absent; `research_adapter.py:443` NOT_ASSESSED.
- Isolation/host: reviewer receipt self-declared booleans; host_adapter TEST_ENV_ONLY; AES_HOST_RAW_ROOT unset; no true host raw.
- Version/cache mismatches and PA dirty confirmed; `pytest --collect-only` 279 tests/27 files collected; pytest not run; `validate` workflow observed, ruleset contexts not read back.

## Main disposition

Main reran critical read-only receipts (version/doctor/loop/manifest/hash/pytest collect-only/paths), wrote all canonical artifacts, kept unresolved gaps OPEN, and did not modify any source repo.
