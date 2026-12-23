# FSAR Raw Review — AES v1.0.0 / AMBP 2026.12.23-r14

- Reviewer context: `fresh-fsar-r14-v1`
- Maker context: `main-aes-v1`
- Repository: `C:\Projects\Agent_Workspace\AES_Workspace\AES`
- Branch: `research/aes-v1.0.0-fullstack-2026-12-23`
- Commit: `c7fdb159299a0e5be133b3e7e1e8635987691799`
- Working-tree exception: untracked `evidence/v1/delivery/remote-readback.json`, excluded from subject digest as stated in the brief.
- Review mode: independent, read-only source review. Only the two requested review artifacts were written.
- Claim boundary: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; CEE is `DESCRIPTIVE_ONLY`.
- Verdict: **REJECT**

## 1. Independent digest and repository checks

Recomputed with `scripts/full_scope_gate.subject_digest`, `hashlib` over `AMBP/sources.json`, and `aes.full_scope.oracle_digest` over `AMBP/full_scope/oracle-lock.json`:

| Identity | Expected | Recomputed | Result |
|---|---|---|---|
| subject_digest | `86d4fc0672674c8a89ecc3d73cb9364be8467dde5e4dfcbfb8818e4d0eea54c0` | `86d4fc0672674c8a89ecc3d73cb9364be8467dde5e4dfcbfb8818e4d0eea54c0` (323 files) | MATCH |
| plan_digest | `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96` | `4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96` | MATCH |
| oracle_digest | `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` | `45ddf0b75f57eada7da5201ee2daeff3bef3e4e6ba48739cbe23861a7f57ad3f` | MATCH |

`git status --short` showed only the expected untracked delivery readback. No source, test, AMBP, core, script, manifest, release, or plugin-dist file was modified.

## 2. Evidence and implementation scope inspected

Read/inspected:

- `README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `AMBP/GOAL.md`, `AMBP/MASTER-BLUEPRINT.md`, `AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md`.
- `AMBP/sources.json` structure/counts (130 REQ, 208 DAG, 228 AC, 20 CR), `core/AES.lock.json`, `core/profiles/aes-joint.json`, `AMBP/acceptance/cases.tsv`, `AMBP/governance/CR-REGISTER.tsv`, `AMBP/full_scope/scope.json`, `AMBP/full_scope/oracle-lock.json`, `AMBP/full_scope_spec.json`.
- All 13 audit receipts and `evidence/v1/audits/summary.json`; recomputed audit functions in memory without writing receipts.
- Knowledge evidence: 242-row semantic ledger, AIKD obligations, retrieval/ACL evidence, plus `knowledge_v1.py` validators/retrieval implementation.
- Tools: 229-tool registry validation, coverage receipt, anti-degradation negatives; r14 toolchain probe/consumer evidence.
- Shared SBB registry, three consumer receipts, grant, install-gate check; validated with `sbb_v1` against workspace root.
- Governance CR crosswalk, owner-decision inputs, ABAR/grant inputs, CEE policy, nonblocking optional check, governance weight and 27 negative cases.
- JIT 7-duty routing evidence, prefab lifecycle/qualification/consumption/rollback evidence, CEE descriptive/null-metrics/judge evidence.
- Delivery manifest verification, install/readback/LKG probe, rollback receipt, remote readback, security scan receipt.
- v1 modules under `src/aes/*_v1.py`, especially `binding_v1.py`, `stages_v1.py`, `oirp_v1.py`, `compiler_v1.py`, `plan_registry.py`, `round_guard.py`, `orchestrator.py`, `effects_v2.py`, `trust_anchors.py`, `full_scope.py`, `knowledge_v1.py`, `tools_v1.py`, `sbb_v1.py`, `governance_v1.py`, `jit_v1.py`, `prefab_v1.py`, `cee_v1.py`, `security_v1.py`, `delivery_v1.py`, `v1_audit.py`.
- All 51 V1 rows in `AMBP/acceptance/cases.tsv`; AST-verified 51 unique verification nodes exist as files and top-level test functions.

## 3. Commands and observed results

1. Requested v1 test subset:
   `python -B -m pytest -q -p no:cacheprovider v1/tests --ignore=v1/tests/test_req_130_positive.py --ignore=v1/tests/test_req_130_negative.py --ignore=v1/tests/test_ambp_v1_final_audit.py`
   → exit 0, 50 dots / 50 passed.
2. 51 AC node existence via AST:
   → `AC_V1 51 unique_nodes 51 missing []`.
3. Digest recomputation: all three match expected values exactly.
4. In-memory recomputation of 13 audit functions:
   → 12 receipt digests match committed receipts; `drift` does not match (see BF-01).
5. Validators:
   → semantic ledger `ALLOW`; AIKD `ALLOW`; 229-tool registry 0 errors; SBB dual consumption `[]` errors with workspace root; governance CR register structurally valid; prefab qualification `QUALIFIED`.
   → 20/20 CRs remain `ADDRESSED_BY_V1_SCOPE; MUST_CLOSE_BEFORE_GATE`; 20/20 owner decision inputs remain `OWNER_DECISION_PENDING_INPUT`.
   → tool coverage reports 229 tools, 0/8 mandatory qualified+consumed in registry evidence, 820 pending placeholder fields, `verified_claim=false`.
6. Delta-impact probe with `added_requirements=['REQ-AES-131']`:
   → affected requirements `[]`, affected tasks `0`, affected cases `0`, `requires_recompile=false`.

## 4. Blocking findings

### BF-01 — Audit summary is not bound to current state; committed drift receipt is stale

`evidence/v1/audits/drift.json:9` records `matrix_digest=9a2afd2ba7cb7cb17bd0fb81dc64466685f73259d98aa6d693d28774b1b3df4e`, but recomputing `binding_v1.check_live_bindings` at HEAD yields `e878904b74054e49d9a8470e54da71aeb241a3685f5a4505cad4b6a8dca7cd80`. Its self-digest also fails to match the recomputed receipt. This is because the matrix pins HEAD commit/tree and other live state, yet the committed receipt was produced against different state. `evidence/v1/audits/summary.json` still marks `drift` PASS.

`v1_audit.py:178-187` only calls live binding and emits a self-digest; other audit receipts contain no subject/plan/oracle binding. `final_gate` checks only `ok` and `blocking_findings`, not whether receipts bind to the current subject. Thus the required 13-audit PASS set cannot substantiate the current commit. This violates REQ-AES-126/130 current-evidence binding and is blocking.

### BF-02 — All 20 CR gates remain open/pending, and blocker-linkage audit fails open

`AMBP/OWNER-AUTHORIZATION-2026-12-23-r14-construction.md:21` explicitly requires formal ABAR/Mission Grant/Lease/Effect receipts and P0 CR-gate closure evidence and forbids skipping CR-V1-01..20. However `AMBP/governance/CR-REGISTER.tsv:2-21` has all 20 rows in status `ADDRESSED_BY_V1_SCOPE; MUST_CLOSE_BEFORE_GATE`; no closure receipts exist. `evidence/v1/governance/owner-decision-inputs.json:14` (and all 20 decision rows) is `OWNER_DECISION_PENDING_INPUT` with `decision_value: null`.

`v1_audit.py:369-388` (`audit_blocker_linkage`) checks only register structure, linked requirement numbers, count=20, and presence of owner/closure_gate fields; it never requires closed status or closure evidence. It emits PASS and feeds `final_gate`. The blocker-linkage audit therefore passes with 20 unresolved MUST_CLOSE_BEFORE_GATE CRs. This is a blocking governance/delivery gate failure.

### BF-03 — Plan revision uses global invalidation without explicit CR authority and destroys unaffected-task lineage

REQ-AES-116 (`AMBP/blueprint/02-domain-requirements.md:119`) requires earliest-affected-stage closure **or** an explicit CR-approved global fail-closed rule, and requires unaffected results to retain lineage. `plan_registry.py:368-410` unconditionally revokes all older tickets/grants/leases and marks every older-revision `task_results` row `REVISION_INVALIDATED` (`plan_registry.py:379-380`), returning `policy: GLOBAL_FAIL_CLOSED_ON_PLAN_REVISION` (`:408`). CR-V1-05 (`CR-REGISTER.tsv:6`) only states that one of those alternatives must be implemented; no CR explicitly authorizes the global rule. The dependency closure computed in `invalidated_tasks` is not used to limit invalidation. This fails REQ-AES-116 and is blocking.

### BF-04 — Prefab qualification treats self-asserted replay flags as verified replay/consumer proof

`prefab_v1.py:126-175` validates positive/negative replay records only by caller-supplied `passed: true`, arbitrary 64-hex input/output digests, and `observed/expected == REJECT`; it does not execute a prefab workload or verify a replay receipt/raw artifact. `_validate_consumer` (`:210-235`) checks a freely constructed consumption receipt against the prefab digest but does not bind to an actual downstream invocation. `evidence/v1/prefab/prefab.json` and `qualification-receipt.json` are exactly such caller-declared cases (`passed: true`) and are marked `QUALIFIED`/`PASS_TESTED`. A fabricated two-positive/two-negative JSON object would qualify. This is a placeholder/self-reported receipt counted as verified prefab replay under REQ-AES-119 and is blocking.

### BF-05 — Delta impact returns “no recompile” for newly added requirements

In `oirp_v1.py:154-174`, `delta_impact` adds `added_requirements` to `changed_ids`, then only adds IDs that already exist in `base["requirements"]` (`if rid in reqs: affected_reqs.add(rid)`). A requirement added in a Delta that is absent from the base therefore affects nothing. Direct probe with `{"added_requirements": ["REQ-AES-131"]}` returned empty affected requirements/tasks/cases and `requires_recompile=false`. This breaks REQ-AES-112 Delta impact analysis and can silently skip recompilation for additive changes; blocking.

### BF-06 — Canonical full-scope build input is stale r12 data

`AMBP/full_scope_spec.json` still declares `scope_revision: 12`, `committed_outcome_count: 106`, 14 outcomes + 92 inherited, 22 cases, old source sha `2aa449...`, and `AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md`. The actual current scope is `AMBP/full_scope/scope.json` revision 13, 24 outcomes + 106 inherited, 130 committed, and `AMBP/full_scope/oracle-lock.json` has 51 cases. Thus the named full-scope spec does not reproduce the committed scope/oracle. Additionally `scripts/full_scope_gate.py` defaults `--plan-revision` to `12` and maker context to `main-aes-r12`. This leaves current r14 full-scope artifacts disconnected from their canonical build input and is blocking for reproducible evidence.

## 5. Advisory findings

- **AF-01 (expected finalization dependency):** `AMBP/r14/FULL-SCOPE-ACCEPTANCE.json` is `PENDING_FSAR_FINALIZATION`, `evidence/r14/full-scope/ledger.json` is `{}`, and `evidence/v1/review/review.json` / `evidence/v1/audits/final-gate.json` are absent. Per the brief, dependence on this fresh review receipt is not treated as a defect; Main must still run final full-scope finalize/acceptance and regenerate final gate after review.
- **AF-02 (CEE labeling):** `evidence/v1/cee/descriptive-study.json` labels records `origin: V1_ACTUAL_RUN` and model `deepseek-v4.1-flash`, while its own limitations (descriptive-ledger lines 498-500) state they are representative local/deterministic fixture episodes and not production telemetry. CEE remains honestly `DESCRIPTIVE_ONLY` with null absent metrics and no superiority gate, but the `V1_ACTUAL_RUN` origin label is misleading and should be relabeled.
- **AF-03 (tool evidence split/staleness):** `evidence/v1/tools/tool-coverage-receipt.json` honestly says registry receipts are 0/8 qualified+consumed and pending, while `core/toolchains/r14-toolchain.json` has 8 probe/consumer records; `evidence/v1/tools/build-summary.json` still says `mandatory_qualified_consumed: 0`. The dual representation should be reconciled explicitly.
- **AF-04 (security scan state):** `evidence/v1/security/secret-scan.json` records 1223 files; an in-memory current `security_v1.scan_files` reports 1226 files and 0 findings. It still passes, but is not byte-for-byte current and is the generic repo scanner rather than the exact-local-token push scanner in `scripts/secret_scan.py`.
- **AF-05 (review raw verification):** `stages_v1.verify_review_receipt` verifies receipt digest/bindings but does not re-open `raw_ref` or compare raw content to `raw_digest`; `issue_review_receipt` accepts an arbitrary 64-hex `raw_digest` if `raw_ref` does not exist. Requiring existing raw evidence at verification time would strengthen fake-review resistance.
- **AF-06 (remote readback):** `evidence/v1/delivery/remote-readback.json` is untracked and claims the expected commit/branch; local `origin` ref could not be used as a substitute for independent network readback in this restricted review. Its guard passes, and it is explicitly excluded from subject digest.

## 6. Review axes

| Axis | Status | Finding / evidence |
|---|---|---|
| Source authority | PASS | Owner construction authorization, AMBP sources/OpenSpec, profile/lock inspected; no authority inversion found in reviewed surfaces. |
| Scope / no-shrink | FAIL | Counts are 130/208/228/78+11/229/30/20 and preserve r12 text, but canonical `AMBP/full_scope_spec.json` is stale r12 (BF-06). |
| Requirements trace | PASS | 51/51 V1 AC nodes map to existing test files/functions; 228 AC trace coverage 130 REQ / 208 DAG in source-reverse audit. |
| DAG / v1 tests | PASS | Requested subset 50 passed; 51 AST nodes exist; excluded final review/audit tests are expected downstream. |
| Binding / freshness | FAIL | Live matrix digest and drift receipt digest are stale vs HEAD; summary unbound (BF-01). |
| Architecture / contracts | PARTIAL | Single registry/writer/no fourth runtime checks exist; prefab/plan invalidation and delta add-path break required contracts (BF-03/04/05). |
| Governance / CR gates | FAIL | 20/20 CRs remain MUST_CLOSE_BEFORE_GATE and owner inputs pending; blocker audit fails open (BF-02). |
| Plan invalidation & recovery | FAIL | Global invalidation lacks explicit CR authorization and invalidates unaffected results (BF-03). |
| Tools / anti-degradation | PASS with advisory | 229 registry, 30 ADR, 15 negatives, disclosed PENDING placeholders; toolchain 8/8 evidence exists but split/stale summary (AF-03). |
| Knowledge semantics honesty | PASS | 242 rows structurally valid, `LIMITED`, mechanical-only, `semantic_pass=false`; AIKD 45/32 stays OPEN_TRACKED, `NOT_ESTABLISHED`; ACL/retrieval tests pass. |
| JIT / prefab / CEE | FAIL | JIT 7-duty exact-set passes; prefab qualification trusts self-declared passed flags (BF-04); CEE descriptive/null rules pass with origin-label advisory. |
| Security / secrets | PASS with advisory | Current in-memory scan 0 findings; no secrets printed; push scanner receipt binding is stale/separate (AF-04). |
| Delivery / install / readback / LKG | PARTIAL | Install/readback/rollback/LKG evidence and archive pin present; remote readback untracked and current full-scope acceptance remains pending final review. |
| Claims / boundaries | PARTIAL | `TEST_ENV_ONLY`, host false, CEE descriptive, nonblocking optional correctly declared; README/audit claims of completed gates exceed current evidence (BF-01/02). |

## 7. Conclusion

**REJECT.** The expected digests match and the requested v1 test subset is green, but current-state audit binding is stale, 20 CR closure gates remain open while blocker-linkage falsely passes, plan invalidation violates REQ-AES-116, prefab qualification trusts self-reported replay data, additive Delta impact is broken, and the canonical full-scope spec is stale r12. These are blocking for a v1.0.0 / r14 FSAR ACCEPT.
