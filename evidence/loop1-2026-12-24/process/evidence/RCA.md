# RCA / Remediation Ledger — AES 全棧 1.0.0 LOOP

All local evidence remains `TEST_ENV_ONLY`; `host_authenticity_verified=false`. Historical tags, published ZIP bytes and r12-or-earlier evidence were not rewritten.

## 1. Lane findings and resolutions

| ID | Lane | Finding | Resolution / evidence |
|---|---|---|---|
| L1-P0-1 | requirements-sources | Canonical v1 acceptance verification still `planned:` | Updated AMBP r14 sources/blueprint/pack projections to executable test nodes; `AMBP/sources.json` and bundle rebuilt; 13 audits PASS. |
| L1-P0-2 | requirements-sources | root vs `AMBP/r14` mirror contradictory statuses | Root/mirror synchronized (`README`, `IMPLEMENTATION-ENTRY`, `sources.json`, `dag.tsv`, acceptance/blueprint/bundle/governance); mirror byte-equality checked. |
| L1-P0-3 | requirements-sources | CR closure evidence pointed only at AES adapters | `CR-REGISTER.tsv` and `CR-CLOSURE.json` now cite child canonical implementation paths + child tests for CR-V1-07..15. |
| L1-P1-4 | requirements-sources | v1 DAG write scopes omitted/mis-scoped tests; broad scopes | All T138–T208 `write_scope` rebuilt in sources/dag/bundle/r14 to existing narrow paths; `validate_v1_write_scopes` enforces path existence, exact `v1/tests/...`, no broad placeholders, no dual-child scopes, canonical owner per family and DAG mirror equality. Round-2 subject incorporates this after round-1 FSAR B03. |
| L1-P1-5 | requirements-sources | residual PLANNED in active DAG/OpenSpec | T37/T38 status and v1 tasks updated; historical/negative narrative retained only as history. No active runtime PLANNED status remains (verified by FSAR round 1 §5.4). |
| L1-P1-6 | requirements-sources | single Owner / Main / child ownership not executable | Added `AMBP/governance/OWNERSHIP-ENFORCEMENT.json` + `.md`; `v1_audit.audit_single_owner` enforces adapter boundaries, child canonical paths, CR child evidence and DAG write scopes. |
| L1-P1-7 | requirements-sources | 89 workstream rows had no per-row implementation/test/evidence | Added `AMBP/WORKSTREAMS-EVIDENCE.tsv` (89 rows) and `requirements-coverage` audit validates coverage, existing test files and evidence refs. |
| L2-P0 | inner-chain | PA plugin ZIP had no canonical runtime; legacy CLI only | PA plugin builds bundle canonical `src/pa_ases` runtime + `runtime.json`; v1 product CLIs wired (`oirp-v1`, `compiler-v1`, `sbb-v1`, `fde-v1`, `assure-v1`, `delivery-v1`); tested installed-only. |
| L2-P0 | inner-chain | CKRS knowledge v1 had no product CLI | CKRS `knowledge-v1` CLI added and tested. |
| L2-P0 | inner-chain | AES child runtime fallback could select stale/ambient child | `child_runtime.py` fail-closed pinned resolution; rejects invalid env roots, ambient site-packages and stale trees; verifies PA runtime digest/version and CKRS tree; tested. |
| L2-P0 | inner-chain | binding used non-existent legacy archive/cache paths | `binding_v1.py` resolves lock-mapped archives, actual cache/version, runtime files in ZIP; dynamic release archive path. |
| L3-P0 | fail-closed-ops | final gate skipped sealed FSAR verification | `v1_audit.final_gate` unconditionally verifies sealed FSAR review receipt, profile and digests. |
| L3-P0 | fail-closed-ops | bundle gate accepted HOLD/incomplete payloads | `paases_bridge.verify_bundle` requires exact six-payload profile, `scope_state=OPEN`, content digest and discovery. |
| L3-P1 | fail-closed-ops | verify_accept weak raw/maker/registry binding; RoundGuard legacy terminal; secret scan gaps | verify_accept validates raw sha/maker/exact case registry; RoundGuard rejects standalone ACCEPTED; secret scan adds bearer/JWT/generic-password + ZIP member scan and explicit skips. |
| L4-P0 | release-remote | stale anchor/evidence and release-pin drift | Evidence chain + anchor rebuilt by loop scripts; release ZIP resolved dynamically from release-pin during anchor verification. |
| L4-P0 | release-remote | host cache stale / lock status metadata stale | Lock/profile/status synchronized to loop1; installed-only smoke uses isolated temp home/cache; host plugin cache drift is reported honestly as host environment advisory (not silently rewritten). |
| L5-P1 ×8 | state-machine | DAG row-order dependency deadlock; expiry / lease / scope / effect attempt gaps | PA `read_dag` topological sort + trim; orchestrator expiry reaper and MISSION ACCEPTED cleanup; plan scope set normalization and revision cleanup; effect scope/attempt/round binding; tests in `v1/tests/test_state_machine_scope_lease_deadlock.py` + PA `tests/test_execution_dag_toposort.py`. |

## 2. Independent FSAR Round 1 → repairs

Round 1 fresh reviewer (`lanes/reviewer/`) returned REJECT with 3 blocking + 3 advisory findings on subject `23116c38…`:

1. **FSAR-L1-B01** — grant/lease expiry before ticket expiry stranded a `GRANTED` ticket.
   - Fix: `orchestrator._reap_expired` expires `GRANTED` tickets that have no live active grant+lease in the same transaction.
   - Regression: `test_expired_grant_before_ticket_expiry_is_reissued` (ticket expiry 1010, grant expiry 1006; issue at 1007 must succeed).
2. **FSAR-L1-B02** — CKRS ZIP bytes were not pinned to lock.
   - Fix: `binding_v1._verify_ckrs_archive_lock` checks `plugin_archive_sha256` + bytes; `build_version_matrix` also checks CKRS `plugin_tree_sha256`.
   - Regression: `tests/test_binding_ckrs_archive_pin.py`; tampered README probe now rejected.
3. **FSAR-L1-B03** — AMBP v1 DAG scopes invalid/broad and audit missed it.
   - Fix: rebuilt all T138–T208 scopes in sources + root/bundle/r14 dag; strict token validator + mirror/source consistency checks in `validate_v1_write_scopes` / `audit_single_owner`.
   - Regression: `tests/test_dag_scope_audit.py`.
4. **A01** stale checker-negative docs: AMBP README/r14 wording updated to 8 named cases + current receipt.
5. **A02** generic-password marker bypass: exemption now checks only captured credential value; both `security_v1.py` and `secret_scan.py`; regression in `tests/test_security_scan_hardening.py`.
6. **A03** missing release-pin fallback: `trust_anchors.release_zip_path` now returns nonexistent fail-closed sentinel when pin missing/invalid/unsafe.

## 3. Subject identity / claim ceiling

Final subject and evidence digests are recorded in `evidence/final-state.json` (created at closeout). No J5/host attestation or external evaluation is claimed. PA strict integration tests requiring trusted Windows ACLs may be environment-limited under the sandbox (`CodexSandboxUsers` ACL principal); this is recorded separately from product defects.
