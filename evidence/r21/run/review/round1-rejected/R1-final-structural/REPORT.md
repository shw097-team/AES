# R1 Final Structural Review — AMBP r21 (Fresh Context)

- **Verdict:** **REJECT**
- **Reviewed subject:** `AES/evidence/r21/AMBP/r21`
- **Reviewed revision:** `2026.12.27-r21-fullstack-convergence-owner-policy-construction`
- **Reviewed subject digest:** `370a177520cf5fc9390909c7a3f6722497425b7c6e3b1479025f57a25c5804a1`
- **Digest-scoped file count:** **89** (92 present files minus the three present excluded receipts; `R21-INDEPENDENT-REVIEW.json` is absent)
- **Self-check receipt digest:** `0f8c2eeea31ea3d215600505b484aee38c15386f9c1722f2e399f9d61ebfc934` (recomputed and matched)
- **Negative-test receipt digest:** `e572f48eb8b29d415a02ac78e6ae1286e3d878f0a1ca241a282cecf73009417e` (recomputed and matched; 109/109 rejected)
- **Bundle digest:** `ed6bfeed71a2924585ad1745787013b3c2062905ce14091de75ad682457e54bb`
- **Policy pack digest:** `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`
- **Blocking findings:** **2**
- **Non-blocking findings:** **3**

## 1. Method and limits

This review was performed from a fresh context and read-only against the repository and subject tree. I did not modify any source, subject, receipt, mirror, delivery, or prior-review file. I wrote only this report and its adjacent `verdict.json`.

I recomputed tree digests and counts independently, ran the supplied validator, ran the targeted r21 pytest file without bytecode or pytest cache writes, and inspected the raw pytest logs, receipts, policy artifacts, bundle/intent binding, negative-test catalog/receipt, source obligations, decision records, delivery manifest, and mirror.

I did **not** rerun the negative-mutation harness because it materializes and mutates a temporary copy (the task explicitly limits writes to the two review outputs). I independently imported its `MUTATIONS` catalog and matched all 109 names, expected errors, ordering, and receipt fields against `R21-NEGATIVE-TESTS.json`. I did **not** rerun the full 554-test baseline (the receipt is a 287-second run); I verified its raw verbose log, summary line, status markers, exit file, SHA-256, and metadata/receipt linkage.

## 2. Independently confirmed passing checks

### 2.1 Subject tree, mirror, and receipts

- Independent tree digest over the 89 digest-scoped files: `370a177520cf5fc9390909c7a3f6722497425b7c6e3b1479025f57a25c5804a1`.
- Present files: **92** = 89 scoped + `MIRROR-SYNC.json`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json`. `R21-INDEPENDENT-REVIEW.json` is absent, as expected before this review.
- `research/.../deliverable/AMBP/r21` has the same 92-file set and byte-identical SHA-256 for every file.
- `delivery/delivery-manifest.json` covers 135 files; all listed byte counts and SHA-256 values match. `delivery/SHA256SUMS.txt` also verifies 135/135.
- `MIRROR-SYNC.json` binds the same r21 tree digest/count, bundle digest, scope digest, oracle digest, policy digest, r20 pins, `TEST_ENV_ONLY`, and `host_authenticity_verified=false`.
- `R21-SELF-CHECK.json` recomputed receipt digest equals the stored/prompt receipt digest `0f8c...`; its `r21_tree_digest` and count match the independent recomputation.
- `R21-NEGATIVE-TESTS.json` recomputed receipt digest equals `e572...`; all three stored copies (subject receipt, research evidence copy, latest copy) are byte-identical.

### 2.2 Supplied validator

Executed from `C:\Projects\Agent_Workspace\AES_Workspace\AES` with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`:

```powershell
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
```

Result: exit **0**, `ok=true`, `status=PASS`, `errors=[]`, `receipt_digest=0f8c2eeea31ea3d215600505b484aee38c15386f9c1722f2e399f9d61ebfc934`.

Returned counts: `requirements=183`, `dag=288`, `acceptance=441`, `trace=183`, `source_wps=43`, `convergence_wps=29`, `policy_wps=14`, `new_requirements=24`, `new_dag=50`, `new_acceptance=126`, `oracle_cases=126`, `tools=234`.

The validator explicitly reports `runtime_scope_validation.ok=false` with `AUTHORITY_PATH_NOT_APPROVED` and disposition `AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`. This is an honestly disclosed future WP-00D obligation, not a claimed runtime pass.

### 2.3 Source/count/status checks

- `sources.json`: 183 requirements, 288 DAG rows, 441 acceptance cases, 183 traceability rows; IDs contiguous and unique.
- r20 prefix preservation: r21's first 159 requirements, 238 DAG rows, 315 acceptance cases, and 159 traceability rows are exactly equal to r20. Added increments are 24 / 50 / 126.
- `dag.tsv`, `acceptance/cases.tsv`, `TRACEABILITY.tsv`, and `sources.json` have zero mismatch over their shared fields.
- 43/43 WP coverage and CR rows are `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED` / `owner_decision_required=false`. All 7 gate/final rows are `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`.
- 126 new ACs = 72 base-requirement ACs (`AC-AES-316..387`) + 43 dedicated WP ACs (`AC-AES-388..430`) + 11 control ACs (`AC-AES-431..441`). The oracle lock contains 126 unique IDs covering exactly `AC-AES-316..441`; every oracle `test_node` matches its AC's `verification`.
- All 43 dedicated oracles map to the owning WP task's write scope. The only shared r21 WP write-scope files are the three ordered overlaps (`gate_router.py`, `round_guard.py`, `control_ledger.py`).
- 288 DAG task IDs are unique; no unknown dependency and no cycle. `T288` depends on `T282..T287`; all 43 r21 WP tasks are ancestors of `T288`; every projected gate task is an ancestor of the corresponding `WP-PHASE-PROJECTION` mapping.
- `r20` independently recomputed to tree `988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053`, count 59, and `sources.json` SHA-256 `2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a`; unchanged from pins.
- Source manifest: 31/31 entries exist, bytes/SHA-256 match the subject copies, and every `original_ref` also resolves to a workspace file with the same SHA-256.
- Source obligations: 43/43 source summaries/scopes, raw acceptance clauses, invariants, and metrics match the two source backlogs; all effective acceptance clauses, summaries, invariants, metrics, and explicit normative obligations appear in the corresponding dedicated AC. Zero missing-obligation findings.
- Source reverse mapping: all 43 source WPs resolve to a source manifest entry; 24 new requirements have source references and at least three linked ACs each.

### 2.4 WP/CR/DAG acceptance projection

- 43/43 WP coverage acceptance sets, CR acceptance sets, WP-ACCEPTANCE-MATRIX mapped acceptance sets, and DAG task acceptance sets are equal.
- Each dedicated AC is present in its WP coverage, CR register, matrix, and DAG task acceptance.
- 126/126 new ACs appear in the `T288` acceptance union and all gate acceptance sets transitively cover their projected WP tasks.
- WP/CR/matrix phase projections all agree with `WP-PHASE-PROJECTION` (43/43), while the original source phase scope remains separately preserved. The previously noted WP-05B/WP-PP-13 projections are explicitly modeled as provenance-to-final-gate transitions rather than conflicting gate assignments.

### 2.5 Policy pack, policy bundle, and gate bindings

- Independently recomputed canonical policy digest: `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`.
- JSON Schema 2020-12 validation: 0 errors. The root and all validating object schemas are closed; the only object lacking `additionalProperties:false` is the `if` condition inside `decision_class.allOf`, whose enclosing `decision_class` object is itself closed. This is a conditional predicate schema, not an open input object.
- Counts: 14 decision classes, 14 forbid rules, 4 exception classes, 18 terminology entries; forbid categories are typed `{ACTION, SEVERITY, AMENDMENT, CLAIM}` with distribution 8/4/1/1, including the required semantic bindings for FB-01/FB-08/FB-09.
- Facts model declares every predicate-referenced field plus `egress_class` and `audit_core_bypass`; predicate fields = `{action_kind, audit_core_bypass, change_class, egress_class, evidence, sole_copy, target_scope}`, with no undeclared predicate field.
- Unmeasured tunable thresholds, rolling window, TTL, pending cap, and all hard caps are `null` with `PENDING_G0` / `NOT_MEASURED` semantics; fixed safety invariants are separately listed as `0 / 0 / 100 / 0`.
- `POLICY-BUNDLE-V1.json` is `PolicyBundleV1`, binds the same policy digest and activation-model digest/content, the same six receipt families, 14 classes, and `missing_or_stale_policy=FAIL_CLOSED`.
- `GATE-POLICY-BINDINGS.json` has 7 bindings for `T282..T288`; all bind rule `R-023-TEST-GATE-RUN`, class `DC-TEST-GATE-RUN`, default `AUTO`, pack digest, `policy_pack_ref`, `policy_bundle_ref`, and the exact check-spec policy-digest formula.

### 2.6 Intent, bundle, and decision records

- Intent ledger has one active atom `A-R21-1`, one anchor `O-R21-01`, one `PRESERVED` projection `P-R21-GOAL`, and ledger digest `023ac76a663611ea43dd0233b0d1b56390831c0d1a4ff725f1e0e53ab596a1bf`. Raw owner turn SHA-256 is `9ad70f36a43636216963082d079b93d00f2d1b6a7bc722ae81dd8f5e3d3d49b2`; stripped text hash matches the anchor.
- Strict bundle verification via the validator's PA bridge/compiler call returns `ok=true`, `intent_status=VERIFIED_INTENT_BOUND`, 6 members, 288 DAG tasks, bundle digest `ed6b...`; receipt and bundle document agree.
- Decision records: 45/45 records (D1–D6, C-01..C-16, ERR-01..12, RC-01..11) exist in JSON and TSV. All statuses are `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION`; D1–D6 topic codes are now in `resolution_code`, with non-empty reason/scope/rollback/adopted WP/task/AC fields. All referenced WP/task/AC IDs exist. The 12 errata and 11 root causes preserve source fields verbatim where checked. `pending_owner_decisions=[]`, `owner_decision_required_count=0`.
- R1-BLK-01 (D1–D6 status set conflict) is closed: all D1–D6 statuses are now in the allowed two-value set, and the negative catalog includes `decision_status_d3_topic_code` plus resolution-code/TSV status mutants.

### 2.7 Negative tests and pytest receipts

- Negative catalog: `MUTATIONS` has 109 unique names; receipt has 109 results with identical names in identical order, matching expected errors, every result `rejected=true`, and `all_rejected=true`. Receipt digest recomputes to `e572...`.
- Coverage includes the added/changed invariants for D1–D6 status, resolution code, TSV status, tool owner/acceptance fields, WP/DAG acceptance projection, policy facts (`action_kind` and category semantics), gate `policy_bundle_ref`, outcome-metric thresholds/coverage, source-obligation VM Muse/metric/red-team tokens, and activation/hard-cap constraints.
- Targeted rerun:

```powershell
python -B -m pytest -q -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py
```

Result: exit **0**, **7 passed**. No subject bytecode or pytest cache was left in the subject tree; the tree digest after the rerun remained `370a...`.

- Full baseline receipt: `pytest-aes-full.txt` is a 52,369-byte raw verbose log containing a session header, collected 557 items, 554 `PASSED` markers, 3 `SKIPPED` markers, 0 failed/error/xfail/xpass markers, and summary `554 passed, 3 skipped in 287.42s`; `pytest-aes-full.exit.txt` is `0`. SHA-256 `c33dfb...` matches `pytest-receipts.json`, `pytest-run-meta.json`, and `EVIDENCE-RECEIPTS.json`.
- `pytest-r21.txt` has 7 `PASSED`, 0 skipped/failed/error, summary `7 passed in 0.88s`; exit file `0`; SHA-256 `9abd0b...` matches receipts.
- `EVIDENCE-RECEIPTS.json` contains six entries; all listed hashes/bytes match.

### 2.8 Tool coverage and anti-degradation

- Registry has 234 unique tools = 229 r20 tools + 5 new policy tools. All 229 r20 objects retain every original field verbatim; no removal or field mutation.
- New dispositions: OPA 1.23.3, Cedar 4.16.0, cedarpy 4.12.3 = `SUPPORT_ONLY`; OpenFGA 1.23.1, OPA Gatekeeper 3.24.0 = `REJECTED`. No new tool is claimed as a runtime dependency.
- All 234 tools have non-empty `owner`, `consumer`, `acceptance`, `required_by`, `rollback`, `consumer_receipt`, `probe_receipt`, `anti_degradation_rule`, and non-empty `source_refs`. All 82 `ACTIVE_REQUIRED` rows are filled; no `ACTIVE_REQUIRED_CONSUMED` rows exist.
- `TOOL-COVERAGE.md` has 234 tool rows plus header and reflects the same disposition/meta fields. T240's write scope now names the registry and coverage file, and WP-00B's WP/CR/matrix/DAG acceptance sets now include AC-370/371/372. R2-B03's missing-column and projection gaps are closed.

### 2.9 Honest boundary and audit

- `TEST_ENV_ONLY`; `host_authenticity_verified=false`; runtime remains AES `1.1.2`; AMBP revision remains the r20 revision; 43/43 product WPs remain `NOT_STARTED`. No `host_authenticity_verified=true`, `formal_qualification=true`, `production_release=true`, runtime `1.2.0` claim, or product WP `IMPLEMENTED_TESTED` claim was found in the active subject text.
- `R21-GAP-REGISTER.json` has `blocking_for_ambp=[]` and explicitly records `NOT_STARTED` WPs, `HOST_NOT_ENFORCEABLE`, null unmeasured values, and runtime whitelist work scheduled in WP-00D.
- `R21-AUDIT-REPORT.md` has 15 explicit axis rows with evidence references; the report describes itself as an AMBP admission self-audit, not product implementation evidence.
- Policy/contract/ownership statements agree on one Owner, Main as canonical writer, no new runtime/scheduler/daemon/registry, and the six gate progression to T288.

## 3. Prior-round blocking findings closure

| Prior finding | Final status | Independent check |
|---|---|---|
| R1-BLK-01 D1–D6 status set | **Closed** | All D1–D6 and all 45 decision records use `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION`; topic codes are in `resolution_code`; negative mutants cover status/resolution/TSV rules. |
| R1-NB-01 stale latest | **Closed** | `build-r21-latest.json` and `r21-self-check-latest.json` now match final 89/441/`370a...`; `r21-negative-latest.json` matches final 109/109 receipt. |
| R1-NB-02 `policy_bundle_ref` | **Closed** | Gate bindings now contain both `policy_pack_ref` and `policy_bundle_ref`; every row points to the actual policy bundle and the validator checks it. |
| R2-B01 source summary/invariants/metrics in dedicated AC | **Presence fixed** | All 43/43 obligations are present in the dedicated ACs (zero missing summary/invariant/metric/acceptance findings), but the literal embedding creates a normative conflict for WP-01E2; see **R1-FINAL-BLK-01**. |
| R2-B02 convergence outcome metrics | **Closed** | Five explicit metrics, formulas, thresholds, fail-hold rules, receipt schema, contract digest binding, and AC bindings exist and pass validator checks. |
| R2-B03 tool owner/acceptance and T240 scope/projection | **Closed for data/projection** | 234/234 tools have non-empty owner/acceptance; T240 write scope includes registry/coverage; WP/DAG acceptance projections match. Residual wording tension is listed as NB-03. |
| R2-N01 facts/category mutants | **Closed** | All predicate fields are declared; category distribution is 8/4/1/1 with semantic checks; negative mutants cover `action_kind`, all-ACTION collapse, and FB-08 semantics. |
| R2-N02 stale latest artifacts | **Closed** | Final latest files match final receipts; old compiler output is only retained as an explicitly labeled pre-intent-bind note, not as current evidence. |
| R2-N03 MASTER-BLUEPRINT tool wording | **Closed** | MASTER now says 3 `SUPPORT_ONLY` + 2 `REJECTED`, matching the registry and AC-368. |
| R2-N04 raw pytest log wording | **Closed** | Full and targeted logs are raw verbose logs with headers/summary lines, exit files, and run metadata. |

## 4. Blocking findings

### R1-FINAL-BLK-01 — AC-AES-397 makes superseded source thresholds and Owner-decision semantics normative alongside the overriding policy clause

**Severity: BLOCKING**

`sources.json#acceptance_cases[AC-AES-397]`, `acceptance/cases.tsv#AC-AES-397`, and `bundle/packs/04-implementation-verification.md` all make the same AC expected text normative. It contains:

- Effective WP acceptance: `promotion from shadow to non-full/enforcement requires the sealed per-class activation predicate; uncalibrated activation_model thresholds keep shadow/HOLD; not an Owner engineering question`.
- `source summary obligation: ...達至少 30 samples 或 2 release cycles、high-severity false negative=0、歷史高風險 replay 100% 才能提 Owner 啟用。`
- `source invariant obligation: Activation beyond shadow is a separate Owner decision`.
- `source invariant obligation: Owner approval receipt exists before any non-full skip` (and the corresponding raw source acceptance is retained in `R21-SOURCE-OBLIGATIONS.json` / `WP-ACCEPTANCE-MATRIX.tsv`).

The conflict is explicit, not merely a provenance label:

1. `evidence/R21-SOURCE-OBLIGATIONS.json.rule` states: `Every source WP summary/scope, invariant, metric and acceptance clause is normative and must be verified by its dedicated AC expected text and oracle; neither the obligation list nor the expected text may be reduced.`
2. `sources.json#requirements[REQ-AES-167]` requires uncalibrated thresholds to remain `shadow/HOLD` and says not to ask the Owner for engineering thresholds.
3. `governance/R21-DECISION-RECORDS.json#d1_d6.D3` records `not a separate Owner decision; uncalibrated stays shadow/HOLD`.
4. `policy/policy_pack.v1.0.admitted.json.activation_model` has tunable thresholds `null`, fixed safety invariants separate, and `values_adopted=false`.
5. The supplied validator only checks that the old source strings are present in the dedicated AC; it does not reject the coexistence of the overriding effective clause and the superseded `30/2` or `Owner decision` clauses.

**Impact:** The oracle for `WP-01E2` (`tests/test_shadow_router.py::test_wp_wp_01e2`, `AC-AES-397`) cannot simultaneously verify “not an Owner engineering question / uncalibrated thresholds keep shadow/HOLD” and the still-normative “30 samples or 2 release cycles before Owner enablement / activation beyond shadow is a separate Owner decision.” Because AC-397 is one of the 126 required new ACs and the completion predicate requires all 126 to pass, the blueprint is not internally executable as a single consistent oracle.

**Required fix:** Keep the superseded WP-01E2 source facts as clearly non-normative provenance (for example in `source_acceptance_raw` / `source_summary_raw` with a `SUPERSEDED_BY_POLICY` marker), remove the superseded 30/2/Owner-decision clauses from the normative `expected` text of AC-397 (and from any other normative effective-acceptance projection), and change `R21-SOURCE-OBLIGATIONS.rule` and the validator so that raw source clauses are preserved for audit without being required as active obligations when an explicit policy alignment is recorded. Add a negative mutant that fails closed if superseded `30/2` or `Owner decision` language is placed in an active dedicated AC expected text. Reseal the affected subjects, bundle, mirrors, receipts, and delivery digests.

### R1-FINAL-BLK-02 — T274 and the WP-PP-06 active title still prescribe a hard-coded `rolling 24h` window while policy, AC-366, and AC-433 forbid it pending G0 calibration

**Severity: BLOCKING**

`dag.tsv#T274.expected`, `bundle/dag.tsv#T274.expected`, `bundle/packs/04-implementation-verification.md`, `governance/WP-COVERAGE.tsv#WP-PP-06.title`, `governance/CR-REGISTER.tsv#CR-R21-036.title`, and `policy/POLICY-CROSSWALK.tsv#WP-PP-06.title` carry the source title:

`預算帳本（單次/累計/rolling 24h、多單位/防拆單、先預留後結算）`

At the same time:

- `policy/policy_pack.v1.0.admitted.json.budget_model.scope.rolling_window_hours` is `null`.
- `sources.json#acceptance_cases[AC-AES-366]` requires the rolling-window value to remain `null until G0`.
- `sources.json#acceptance_cases[AC-AES-433]` says `生成規範中不得硬編 30/2-cycles/900/3/24h`.
- T274's own acceptance includes AC-366 and AC-433.

**Impact:** T274's expected construction instruction calls for a `rolling 24h` budget ledger, while its acceptance and the admitted policy require the window to be unmeasured/null and prohibit hard-coding 24h. A downstream implementer cannot satisfy both literal instructions; this is exactly the kind of active DAG/policy contradiction that can silently reintroduce an unmeasured threshold.

**Required fix:** Normalize the active WP-PP-06 title and T274 expected text to a neutral description (e.g. “rolling-window budget ledger; rolling window value null pending G0”), preserve the original source title only in an explicitly labeled provenance field, and add a negative mutant that rejects hard-coded `24h`/`30`/`2-cycles`/`900` in active generated specifications while still allowing them in raw source provenance. Reseal affected digests.

## 5. Non-blocking findings

### NB-R1-01 — Audit report's AC decomposition arithmetic is incomplete

`evidence/R21-AUDIT-REPORT.md` row “需求覆蓋” says `24 base req ACs + 43 dedicated WP ACs + 11 control ACs`, but the actual breakdown is **72** base-requirement ACs (`AC-AES-316..387`, three per each of 24 new requirements) + 43 dedicated + 11 control = 126. The authoritative `R21-CLOSURE-RECEIPT.json` correctly records `base_requirement_acceptance=72` and `new_acceptance=126`, and all machine artifacts are correct. Fix the audit wording to avoid a reader concluding only 78 new ACs exist.

### NB-R1-02 — Policy admission Markdown uses `WP-09` instead of `WP-PP-09`

`policy/POLICY-PACK-ADMITTED.md` refers to host pre-tool gate ownership as ``WP-09`/`WP-JH-01``. The registry of WPs has `WP-PP-09`, not `WP-09`; the policy crosswalk and AC-426/dedicated matrix use `WP-PP-09`. This is a documentation typo only; no machine binding is dangling.

### NB-R1-03 — T240 write scope names sealed r21 artifacts while the runbook forbids editing the sealed r21 baseline

`dag.tsv#T240.write_scope` includes `AES/evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json` and `AES/evidence/r21/AMBP/r21/TOOL-COVERAGE.md`, both inside the sealed subject tree. `IMPLEMENTATION-ENTRY.md` step 5 says not to edit the sealed r21 baseline and instead add a new additive evidence revision. The current AC-370/371/372 implementation only needs to read and validate those already-complete artifacts, so this is not blocking, but the scope grant is misleading. Prefer marking these as read-only validation inputs or granting an additive destination.

## 6. Evidence and commands

Key commands actually run (all read-only except writing the two review files):

```powershell
# from AES with PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .

# independent tree/count, receipt digest, policy/schema, parity, obligations,
# negative-catalog, delivery-manifest, and raw-log checks were run with
# python -B inline read-only scripts.

# targeted r21 pytest
python -B -m pytest -q -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py
```

Evidence references:

- `AES/evidence/r21/AMBP/r21/R21-SELF-CHECK.json`
- `AES/evidence/r21/AMBP/r21/R21-NEGATIVE-TESTS.json`
- `AES/evidence/r21/AMBP/r21/sources.json`
- `AES/evidence/r21/AMBP/r21/acceptance/cases.tsv`
- `AES/evidence/r21/AMBP/r21/dag.tsv`
- `AES/evidence/r21/AMBP/r21/governance/WP-ACCEPTANCE-MATRIX.tsv`
- `AES/evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv`
- `AES/evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv`
- `AES/evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json`
- `AES/evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json`
- `AES/evidence/r21/AMBP/r21/policy/POLICY-BUNDLE-V1.json`
- `AES/evidence/r21/AMBP/r21/policy/GATE-POLICY-BINDINGS.json`
- `AES/evidence/r21/AMBP/r21/full_scope/CONVERGENCE-OUTCOME-METRICS.json`
- `AES/evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-aes-full.txt`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-r21.txt`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-receipts.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-run-meta.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/EVIDENCE-RECEIPTS.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/delivery/delivery-manifest.json`

## 7. Final ruling

The final revision closes the previously rejected structural, provenance, projection, policy-schema, tool, negative-test, and test-evidence findings. However, the two active normative contradictions above remain in `AC-AES-397` and `T274`/WP-PP-06. They are not cosmetic: they put mutually exclusive instructions inside required acceptance/DAG artifacts, and AC-397 is one of the mandatory 126 new ACs. Under the stated rule that **ACCEPT requires zero blocking findings**, this review returns **REJECT**. After the two fixes and a full reseal, a fresh review should re-run the validator, negative catalog, raw receipts, and source-obligation consistency checks.
