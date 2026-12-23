# Fresh Independent Review — AES v1.0.0 AMBP r13

- **Reviewer context**: `FRESH_INDEPENDENT` (not the author; read-only review; no repairs to deliverables; no terminal/release state written; no push).
- **Subject root**: `C:/Projects/Agent_Workspace/AES_Workspace/research/aes-v1.0.0-ambp-microrefactor-2026-12-23`
- **Verdict**: `REJECT`
- **Blocking findings**: **3**
- **Claim boundary**: `TEST_ENV_ONLY; LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED; no host attestation`

## Scope and method

Reviewed every file in the subject package: `GOAL.md`, `PLAN.md`, `TASKS.md`; the complete `deliverable/AMBP` tree (MASTER-BLUEPRINT, sources.json, all four blueprint PACKs, all bundle payloads/metadata, OpenSpec, acceptance/cases.tsv, dag.tsv, WORKSTREAMS.tsv, TOOLCHAIN-REGISTRY.json, TOOL-COVERAGE.md, governance CR register, traceability/ownership/readme files); all three lane JSON reports and lane prose/INTEGRATION.md; every check report and last-run/remediation output; all four scripts (`build_ambp.py`, `build_docs.py`, `run_checks.py`, `build_delivery.py`); `inputs/source-index.json`; evidence files and `goal-plan-tasks.json`. The two files in `checks/` named by this review were created only after the read-only inspection; no other file was changed.

Independent recomputation was performed with read-only Python/hash/count/graph checks against the actual bytes and the immutable r12 baseline. Author summaries and self-check PASS statuses were not treated as proof.

## Independently verified facts

- **Bundle control manifest**: `bundle_digest` recomputed as `b79f3bd97bc327c9addeb85bd1d77ee41057a385eaea5871ff4bf509de587bd6`; `content_digest` recomputed as `4c7fcdd9d0a6d6063b2e7a9230949edaede5c7cb24755c3a16cebff6f96582f8`. Exact member set is 6 payloads (`packs/01..04`, `dag.tsv`, `discovery.json`); every member SHA matches; compiler `validate_bundle` passes; `scope_state=OPEN`, revision `2026.12.23-r13`.
- **Core counts**: 130 requirements (130 unique), 208 DAG tasks (208 unique), 228 acceptance cases (228 unique), 89 workstream rows = 78 workstreams + 11 gates.
- **r12 preservation**: 106 requirements, 119 DAG rows and 177 acceptance rows are exact deep-equal prefixes of the v1 canonical `sources.json`. Prefix hashes match independently (`requirements dd5ff859…`, `dag a6bacf6c…`, `acceptance 5d29b435…`). This proves binary/full-object retention in `sources.json`; it does not cure the projection loss in finding IR-B-03.
- **Source index**: 354/354 files exist and match their SHA-256; total bytes 10,753,261. The 21 core documents are 11 blueprint/research-plan documents plus 10 tutorial volumes, and 6 prior research-pack directories are referenced. The 10 tutorial volumes independently recompute to 4,683,839 bytes, 137,106 lines, 242 `[SRC` markers, and matching hashes; this is mechanical inventory only and is not treated as semantic PASS.
- **Tool registry counts**: 229 tools, 229 unique ids/names; 8 mandatory toolchain entries all `ACTIVE_REQUIRED`; all 189 lane tools are present with matching name/disposition. These counts do not establish the missing qualification fields in IR-B-02.
- **Checks**: 17 structural reports are PASS; `checks/final-gate.json` is `FAIL_CLOSED` pending independent review. The structural PASSes do not cover the defects below.

## Blocking findings

### IR-B-01 — P0 — DAG is not a full-scope closure graph

**Locations**: `deliverable/AMBP/dag.tsv` (T120–T137, T138–T149, T198–T201, T208), `deliverable/AMBP/sources.json#dag`, `scripts/build_ambp.py:78-96,234-259`.

**Finding**: Independent traversal finds 208 unique acyclic nodes, but only 59/208 are ancestors of FINAL `T208`; 149/208 are not. The non-ancestors include all 12 E tasks `T138–T149`, all 119 inherited r12 tasks `T01–T119`, `G00 T198`, `G01 T199`, and `G02 T200`. The chain reaches T208 through `T201(G03) -> T202(G04) -> ... -> T208` without E01–E12 or G00–G02. All 18 R0 tasks `T120–T137` have empty `depends_on`, producing 23 roots. Root cause is visible in `scripts/build_ambp.py`: R0 dependency declarations use workstream labels (e.g. `R0-04 -> R0-01/R0-02/R0-03`) and lines 256–259 drop every dependency that is not a task ID; the `dep_override` at line 251 removes G04's dependencies on G00–G03. The self-check only tests acyclicity/reachability from roots and does not test co-reachability to FINAL.

**Impact**: FINAL can be reached without R0 dependency work, without any E engineering task, without inherited 106-outcome closure, and without baseline/source/architecture gates. This violates no-shrink, dynamic-DAG integrity, r12 lineage closure, and full-scope audit/compile prerequisites.

**Repair direction**: Map R0 deps to `T120–T137`; wire G00→G01→G02→G03→G04→…→FINAL; make G03 depend on E12 (`T149`) and G02; make every required node and inherited closure an ancestor of FINAL (or explicit closure task). Add a 208/208 co-reachability/no-unintended-roots negative check, regenerate sources/dag/OpenSpec/bundle, and rerun regression.

### IR-B-02 — P0 — Tool registry lacks required enforcement/qualification fields and canonical ADR definitions

**Locations**: `deliverable/AMBP/TOOLCHAIN-REGISTRY.json#tools`, `deliverable/AMBP/TOOL-COVERAGE.md`, `deliverable/AMBP/MASTER-BLUEPRINT.md#6.8`, `deliverable/AMBP/sources.json` (REQ-AES-120), `scripts/run_checks.py:330-353`.

**Finding**: Recomputed registry counts pass (229 unique entries, 8 mandatory `ACTIVE_REQUIRED`, 189 lane tools preserved). But the union of tool-object keys contains only `id`, `name`, `category`, `disposition`, `purpose`, `consumer`, `required_by`, `anti_degradation_rule`, `source_refs`. Across all 229 entries, missing-field counts are: `probe` 229, `authorization` 229, `rollback` 229, `version` 229, `sha256` 229, `consumer_receipt` 229, `probe_receipt` 229, `license` 229; 40 also lack `source_refs`. ADR-01..ADR-30 appear as ID strings but their rule definitions are not embedded in the registry (they exist only in the research lane report). REQ-AES-120 explicitly requires consumer, required_by, probe/consumer receipt, authorization, rollback and version/SHA; MASTER 6.8 claims those fields are present. The self-check passes by checking dispositions and keyword presence only.

**Impact**: The canonical single registry is a selection catalogue rather than the specified enforceable TRC/anti-degradation record. Mandatory and conditional tools cannot be audited for qualification, authorization, rollback, pin/hash or actual consumption, and 30 anti-degradation rules have no canonical definitions in the registry artifact.

**Repair direction**: Add structured fields for probe/probe receipt, authorization/grant, rollback, version/pin, SHA/tree digest, license, consumer receipt/status and expiry/trigger where applicable; embed or canonically hash-link all ADR-01..ADR-30 definitions; add negative checks for missing fields, mandatory downgrade and JIT/CANDIDATE preinstall/consume; regenerate registry/coverage/bundle.

### IR-B-03 — P1 — Bidirectional requirement↔DAG↔acceptance traceability is not zero-orphan, and legacy acceptance metadata is dropped

**Locations**: `deliverable/AMBP/sources.json#acceptance_cases`, `deliverable/AMBP/acceptance/cases.tsv`, `deliverable/AMBP/WORKSTREAMS.tsv`, `deliverable/AMBP/TRACEABILITY.md`, `scripts/run_checks.py:87-135`, compared with `AES/AMBP/acceptance/cases.tsv`.

**Finding**: 25 requirements `REQ-AES-001..REQ-AES-025` have no acceptance row explicitly naming them (105/130 have an explicit reference). 36/228 acceptance rows have no `requirement` field; 117/228 lack `verification`; 36 lack both; AC-AES-69 has the compound value `REQ-AES-037,REQ-AES-047`. All 106 legacy requirements have zero explicit `required_reqs` coverage in `WORKSTREAMS.tsv` and zero `[REQ:...]` tags in new DAG rows; only the 24 new requirements are mapped. The r12 canonical `sources.json` objects are preserved, but the baseline `AES/AMBP/acceptance/cases.tsv` contains populated requirement and verification columns for those legacy cases, while the new AMBP `acceptance/cases.tsv` projection drops them. MASTER 6.4 / REQ-AES-112 claim zero-orphan bidirectional traceability, while the self-check checks only the 24 new requirements.

**Impact**: The AMBP cannot prove every one of 130 requirements maps to DAG tasks, acceptance cases and sources, nor that every one of 228 cases maps back to a requirement. Orphan detection and upgrade regression are incomplete.

**Repair direction**: Restore legacy requirement/verification/phase metadata from the r12 acceptance table into `sources.json`/`acceptance/cases.tsv` (or provide an explicit mapped trace table with dispositions for legacy outcome-level rows); map all 130 requirements and all 228 cases bidirectionally; add full-universe orphan checks (130/208/228), then regenerate OpenSpec/PACK04/bundle.

## Advisory findings (non-blocking)

1. **IR-A-01 (P2)**: `MASTER-BLUEPRINT.md` section 7 step 4 says to compile with Blueprint Compiler `0.5.0` canonical, while local plugin-dist is `0.4.0` and `pyproject.toml` / `evidence/paases-version.txt` report `0.1.0`; CR-V1-01/02 already tracks the mismatch, so qualify this wording as target-only and require matching commit/tree/tests/ZIP before claiming canonical 0.5.0.
2. **IR-A-02 (P2)**: Several self-checks are phrase/count checks rather than semantic negative tests (`source-reverse` filename/substring, feasibility/owner/E2E keywords, three semantic destructive outcomes validated by hard-coded predicates in `run_checks.py`). `summary.json`/`last-run.txt` show `all_ok=true` while `blocking_findings=1` because final-gate is excluded from `all_ok`; label the pending-review state clearly or separate structural and final status.
3. **IR-A-03 (P3)**: `README.md` status wording (`CANDIDATE_COMPLETE_PENDING_INDEPENDENT_REVIEW`, “待 self-check/review 後更新”) is stale relative to MASTER/task-ledger/checks; align on the next recompile.
4. **IR-A-04 (P3)**: `TOOL-COVERAGE.md` can be read as claiming current 8/8 qualified+consumed although only selections are evidenced; mark the target state and pending receipts explicitly until IR-B-02 is fixed.

## ABAR/FSAR axes and required review dimensions

The JSON receipt records all 12 ABAR axes plus the Owner-required review dimensions: destructive gaps, source reverse, integration/upgrade regression, drift, requirements coverage, named tool/technology/selection/workflow/OSS anti-degradation, implementation feasibility, single Owner, Native E2E autonomy/unattended operation, internal conflict, blocker linkage, governance weight, full-scope no-shrink and honest boundaries. Results: source/authority, Owner intent, current-state RCA, architecture sovereignty, security boundary, r12 binary preservation, governance weight and honest boundary pass (some with advisories); scope non-shrink, requirements↔acceptance bidirectional trace, tools/SBB/TRC and construction feasibility fail due to IR-B-01/02/03.

## Review completion statement

This is a fresh, local, read-only independent review. It does not claim host attestation, live runtime E2E, release completion, or host-signed independence. No deliverable repair was performed; Owner/Main rework must follow the repair directions, regenerate the subject, and obtain a new independent review on the new digest.
