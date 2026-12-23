# Blueprint Compiler R0 JIT O1b／O3b Gap Closure — Targeted Re-read

## Trigger
Report strict audit passed with 11/11 dimensions and 11/11 authorized source files covered, but four substantive BC R0 evidence gaps remain. O4 dynamically added O1b/O3b.

## Gap 1 — BC01 PA 0.5 source tree / artifact version
- Targeted re-read: `AES-PA-ASES` local HEAD `cca5fbe` tags Blueprint Compiler v0.4.0 / FDE v0.2.0; plugin-dist manifests `0.4.0/0.2.0`; ZIPs `65202dec…`/`8df9acbd…`. AES profile/lock call bindings `0.5.0/0.4.0`, and lock ZIP SHA equals the local 0.4.0/0.2.0 ZIP bytes. Mounted `created-by-me-remote/.../0.5.0` and `.../0.4.0` contain metadata/plugin.json and skills only; skills/ref files identical; no `src/scripts/tests`. Pre-existing dirty `src/pa_ases/compiler.py` (+6 lines, SHA `a17f…` vs committed `4302…`) is not approved.
- Result: **UNRESOLVED_GAP — BC01 INSUFFICIENT**. Need Owner CR/version matrix, exact 0.5.0 source commit/tree/ZIP/tests or revert labels to verified 0.4.0/0.2.0.

## Gap 2 — BC04 / BC08 / BC11 CKRS handoff, RRR/ABAR, same-digest consumer
- Targeted re-read: prior AES-CKRS R0 report says CKRS mounted 0.7.0 vs product pin 0.6.0 `BINDING_MISMATCH`, QMD models missing, AIKD default `PARTIAL_PREVIEW`, evidence-verify 2/2 `INSUFFICIENT` (1 origin), K02/K04/K05/K11 OPEN. This run `aes doctor` still shows CKRS `BINDING_MISMATCH`; no fresh RRR/ABAR or same-digest OIRP/SBB/FDE consumer receipt exists.
- Result: **UNRESOLVED_GAP**. BC04/BC08/BC11 cannot close; RRR→ABAR→FSAR remain distinct stages.

## Gap 3 — BC05 / BC06 SBB dual consumer and six-payload migration
- Targeted re-read: local HEAD compiler has four PACKs/REVISE; AES `paases_bridge.py` handles required members with optional `discovery.json` per earlier snapshot; r12 manifest/users need exact six payload and old reader tests. The pre-existing dirty diff only appends `SBB_DECISION:` name/rule strings to PACK04; it has no decision_id/digest binding, no TRC dual-consumer readback, no legacy migration tests and is uncommitted.
- Result: **UNRESOLVED_GAP**. Need versioned `consumers`/digest in PACK03/04/TRC, six-payload exact migration and negative tests; no default install without grant.

## Gap 4 — BC10 / BC12 matched CEE telemetry, fresh FSAR / install / release readback
- Targeted re-read: AES `src/aes/cee.py` is descriptive harness only; no matched Native/r12/candidate same-task/host/budget/held-out telemetry. AES r12 FSAR is old subject (`TEST_ENV_ONLY`, 14 active + 92 inherited, no host attestation); no v1 FSOC/Oracle/FSAR/install/rollback/remote readback.
- Result: **UNRESOLVED_GAP**. CEE remains `DESCRIPTIVE_ONLY`; no relative superiority or release claim.

## Synthesis
These four gaps block formal RG/ABAR/FSAR and v1 construction/release; they do not block read-only R0 research delivery. Report limitations and CR_OPEN preserve them as OPEN. Research status remains `LIMITED`.
