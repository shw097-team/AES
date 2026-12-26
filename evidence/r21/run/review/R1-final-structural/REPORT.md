# R1 Final Structural Review — AMBP r21 (Round 2 Final, Fresh Context)

- **Verdict:** **ACCEPT**
- **Reviewed subject:** `AES/evidence/r21/AMBP/r21`
- **Reviewed revision:** `2026.12.27-r21-fullstack-convergence-owner-policy-construction`
- **Reviewed subject digest:** `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a`
- **Digest-scoped files:** **89** (92 present files minus `MIRROR-SYNC.json`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json`; `R21-INDEPENDENT-REVIEW.json` is absent)
- **Self-check receipt digest:** `e543bf2d8f6094532ff477a6b9ab8148c0ef3418abd8119f5fd85adedbc2136f` (recomputed and matched)
- **Negative-test receipt digest:** `d4c0e561daefe5d68b33aa66030079bc4d0b82581ec1ceec0854fceb2d54e1dd` (recomputed and matched; 113/113 rejected)
- **Bundle digest:** `117e39b2b7912ef2600a054373d01665c271b4c44024e11d465f2e8f81739159`
- **Policy digest:** `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`
- **Blocking findings:** **0**
- **Non-blocking findings:** **3**

## 1. Method and limits

This was a fresh-context, read-only structural review. I did not modify the subject tree, repository files, receipts, mirrors, or prior round records. I wrote only this report and the adjacent `verdict.json`. I did not read credential files.

I recomputed the subject and r20 tree digests, recomputed receipt digests, ran the supplied read-only validator and r20 validator, ran the targeted r21 pytest file without bytecode or pytest cache writes, verified the strict bundle and intent ledger through the PA bridge/compiler, and ran independent inline Python audits over counts, parity, policy schema/digest/facts, source obligations, outcome metrics, decisions, tools, claims, receipts, mirror, delivery manifest, and raw logs.

I did **not** rerun the 113-mutant negative harness; it materializes a temporary skeleton under `AES_Workspace/tmp` and the task limited writes to the two review outputs. I independently loaded its mutation catalog, matched every name/order/expected error against the sealed receipt, confirmed every result was rejected, and recomputed the receipt digest. I also did not rerun the 554-test baseline; I verified its raw verbose log, summary line, exit file, SHA-256, metadata, and receipt linkage.

## 2. Independent verification results

### 2.1 Subject tree, r20 pins, mirror, receipts

- Recomputed 89-file subject digest: `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a`; present files `92`; no `__pycache__`, `.pytest_cache`, or `.pyc` files remained after verification.
- The subject tree digest recomputed again after all commands was unchanged.
- `R21-SELF-CHECK.json` canonical recomputed `receipt_digest` equals `e543bf2d8f6094532ff477a6b9ab8148c0ef3418abd8119f5fd85adedbc2136f`. The fresh validator result is byte-for-byte object-equal to the stored self-check.
- `R21-NEGATIVE-TESTS.json` canonical recomputed `receipt_digest` equals `d4c0e561daefe5d68b33aa66030079bc4d0b82581ec1ceec0854fceb2d54e1dd`.
- r20 independently recomputed: tree `988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053`, 59 files; `sources.json` SHA-256 `2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a`; bundle pin `c9447bcb4943ce7139f943f8ab351e102b9de14b12c1f692ab04662f2a8b2f30`; scope pin `c8507af1d6b7c14a52ae51612c1bb2c3b615334932589f7da54e83b0c396687c`; r20 validator returned `ok=true`, `errors=[]`.
- `research/.../deliverable/AMBP/r21` has the same 92 files and is byte-identical to the subject tree for every file.
- `MIRROR-SYNC.json` binds the same subject digest/count, bundle digest, policy digest, r20 pins, `TEST_ENV_ONLY`, and `host_authenticity_verified=false`.

### 2.2 Validator and structural counts

Command executed from `AES` with `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`:

```powershell
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
```

Result: exit `0`; `ok=true`; `status=PASS`; `errors=[]`; receipt digest `e543...`. Counts: **183 REQ / 288 DAG / 441 AC / 183 trace / 43 source WPs / 29 convergence WPs / 14 policy WPs / 24 new REQ / 50 new DAG / 126 new AC / 126 oracle cases / 234 tools**.

Independent checks:

- r20 prefix preservation: all 159 prior requirements, 238 prior DAG rows, 315 prior ACs, and 159 prior traceability rows are exactly equal; increments are 24 / 50 / 126.
- `sources.json` vs `dag.tsv`, `acceptance/cases.tsv`, `TRACEABILITY.tsv`: 0 parity mismatches.
- Requirements ARE contiguous `REQ-AES-001..183`; ACs are contiguous `AC-AES-01..441`; all new ACs `AC-AES-316..441` are `ADMITTED_FOR_CONSTRUCTION`; oracle has 126 unique IDs covering exactly that set and every oracle `test_node` matches its AC `verification`.
- New AC split: **72** base requirement ACs (24 new REQ × 3) + **43** dedicated WP ACs + **11** control ACs = **126**.
- All 24 new requirements have non-empty source refs; base-requirement AC distribution is exactly three per new REQ.
- 288 DAG task IDs are unique; zero unknown dependencies; no cycle; `T288` depends on `T282..T287` and all 43 r21 WP tasks are ancestors of `T288`.
- 43/43 `WP-COVERAGE.tsv` and `CR-REGISTER.tsv` rows are `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED` / `owner_decision_required=false`; all 7 gate/final rows are `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`.
- WP/CR/matrix/DAG acceptance sets are equal for 43/43 WPs; phase projections agree for 43/43; 7 gate bindings match gate DAG acceptance sets; `T288` includes all 126 new ACs.

The validator reports `runtime_scope_validation.ok=false` with `AUTHORITY_PATH_NOT_APPROVED` and disclosed disposition `AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`. This is an honest scheduled future WP-00D obligation, not a runtime pass claim.

### 2.3 Policy, schema, forbid categories, facts, bundle, and intent

- Canonical policy digest independently recomputed: `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`.
- JSON Schema Draft 2020-12 validation: 0 errors.
- Recursive schema audit: 35 object schemas; every input object is closed with `additionalProperties:false`. The only object lacking that keyword is the conditional `if` predicate inside `decision_class.allOf`, which is not an input object.
- Counts: 14 decision classes, 14 forbid rules, 4 exception classes, 18 terminology mappings.
- Full typed forbid-category mapping verified in both artifact and validator: `FB-01 AMENDMENT`, `FB-02 SEVERITY`, `FB-03 ACTION`, `FB-04 SEVERITY`, `FB-05 ACTION`, `FB-06 SEVERITY`, `FB-07 ACTION`, `FB-08 SEVERITY`, `FB-09 CLAIM`, `FB-10 ACTION`, `FB-11 ACTION`, `FB-12 ACTION`, `FB-13 ACTION`, `FB-14 ACTION`; distribution `8 ACTION / 4 SEVERITY / 1 AMENDMENT / 1 CLAIM`.
- `facts_model`: all predicate-referenced root fields (`action_kind`, `audit_core_bypass`, `change_class`, `egress_class`, `evidence`, `sole_copy`, `target_scope`) are declared; undeclared predicate fields = 0.
- Unmeasured tunable activation thresholds, rolling window, TTL, max-pending, and hard caps are `null` with `PENDING_G0` / `NOT_MEASURED` semantics; fixed safety invariants are separately `0 / 0 / 100 / 0`.
- `POLICY-BUNDLE-V1.json`: activation-model canonical digest recomputed as `e21a48021907e8f3e7ac10e29c12530d62528ccebb3c1ac30258fac235ab6732`; binds the same policy digest, six receipt families, and 14 classes; `missing_or_stale_policy=FAIL_CLOSED`.
- 7/7 gate bindings (`T282..T288`) use `R-023-TEST-GATE-RUN`, `DC-TEST-GATE-RUN`, default `AUTO`, both policy pack and bundle refs, and the exact check-spec digest formula.
- Intent ledger digest independently returned as `023ac76a663611ea43dd0233b0d1b56390831c0d1a4ff725f1e0e53ab596a1bf`, with one active atom `A-R21-1` and one Owner anchor `O-R21-01`. Raw owner turn SHA-256 is `9ad70f36a43636216963082d079b93d00f2d1b6a7bc722ae81dd8f5e3d3d49b2`; stripped text SHA-256 matches the anchor `84ebeb...`; trusted pin matches.
- Strict bundle verification: `verify_bundle(ok=true)`, 6 exact members, 6 files verified; compiler validation `ok=true`, `intent_status=VERIFIED_INTENT_BOUND`, `dag_tasks=288`, `member_count=6`, bundle digest `117e...`.

### 2.4 Source obligations and prior contradiction fixes

`evidence/R21-SOURCE-OBLIGATIONS.json` now states that only policy-aligned active fields are normative and raw clauses are `NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY`.

Independent audit over all 43 WPs against source files `26-UPGRADE_BACKLOG.json` and `15-UPGRADE_BACKLOG.json`:

- all raw titles/summaries/acceptance/invariants/metrics are preserved verbatim in `source_*_raw` fields;
- every active summary, effective acceptance, invariant, metric, normative obligation, and bound outcome-metric ID appears in the dedicated AC expected text;
- 5 WPs are explicitly partially superseded: `WP-01C`, `WP-01E2`, `WP-07A`, `WP-PP-06`, `WP-PP-10`; 8 raw clauses are recorded with non-normative dispositions and reasons;
- **zero** superseded raw clause texts reappear in active dedicated AC expected text, active titles, active acceptance columns, or active obligations;
- 43/43 governance active/provenance projections agree with the obligations file.

Specific verification of the two previously blocking areas:

- **AC-AES-394 / AC-AES-397:** active acceptance requires the sealed per-class evidence predicate and keeps uncalibrated `activation_model` thresholds at `null` / `PENDING_G0` / `shadow/HOLD`, explicitly not another Owner engineering question. The old 30-sample / 2-release-cycle / separate-Owner-decision wording exists only as labelled provenance; the `WP-01C`/`WP-01E2` raw summary and invariant fields are labelled non-normative, and the superseded clauses carry dispositions and reasons.
- **WP-PP-06 / T274 / AC-366:** active WP title, DAG `T274.expected`, CR/matrix/crosswalk title, and `AC-AES-366` use a neutral `rolling window` with value `null` until G0 calibration. `rolling 24h` appears only as `source_title_raw` provenance or as a negative-test/prohibition example; active specs do not prescribe it. `AC-AES-433` prohibits hard-coding `30/2-cycles/900/3/24h`.
- `WP-07A` active summary/AC replaces item-by-item Owner authorization with C-02/D5 hygiene limits (non-tracked, regenerable, non-evidence copies only after dry-run and quiescence; tracked/history/sole copies untouched).
- `WP-PP-10` active acceptance keeps tunable thresholds `null`/PENDING_G0, requires the owner-visible report, and makes uncalibrated predicates return HOLD.

### 2.5 Outcome metrics, audit, decisions, tools, and boundaries

- `CONVERGENCE-OUTCOME-METRICS.json` contract digest recomputed `14161be9de35062d26d62a5854abfe44bca75a9fbfb1efe4ba4a6d0a58bdff22`; matches its own payload and the full implementation contract binding.
- Five metrics present with explicit formulas/thresholds: reseal-wall ≥50% lower, zero-change reseal count ≥50% lower, FSAR blocking capture no-decrease, blocking trajectory monotonic, and convergence rounds ≤6; all missing/null outcomes fail closed (`FAIL_HOLD` / `NOT_MEASURED`), and WP/AC coverage is present.
- `R21-AUDIT-REPORT.md`: 15 distinct audit axes; coverage arithmetic is corrected to **72 + 43 + 11 = 126**; no overclaim of product implementation or runtime qualification.
- Decision records: 45/45 records in JSON and TSV (16 conflicts, D1–D6, 12 errata, 11 root causes), all statuses `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION`, all referenced WP/task/AC IDs resolve, `pending_owner_decisions=[]`, `owner_decision_required_count=0`; D1–D6 resolution codes and details present.
- Tool registry: 234 unique tools. All 229 r20 tool IDs remain with unchanged original fields (only additive `owner`/`acceptance` fields added); 5 new tools are `policy-opa`/`policy-cedar`/`policy-cedarpy` `SUPPORT_ONLY` and `policy-openfga`/`policy-gatekeeper` `REJECTED`; 82 `ACTIVE_REQUIRED` tools have non-empty required fields; zero runtime dependencies are claimed; `TOOL-COVERAGE.md` has 234 data rows.
- Boundary/overclaim audit: all JSON occurrences of `host_authenticity_verified` are `false` (15/15), `runtime_version_bumped=false`, `production_release=false`, `formal_qualification` is not claimed; runtime version remains `1.1.2`; all 43 product WPs and all 126 product AC test nodes remain `NOT_STARTED` / `NOT_RUN`; no `1.2.0` or product implementation claim is active.
- Scope audit: `full_quantity_required=true`, `scope_reduction_allowed=false`, `partial_acceptance_allowed=false`; no MVP/sample/P0-only/optional scope reduction in the contract; optional entries are only explicitly non-required external/license/CI differential items, not any of the 43 required WPs.
- Conflict/link/over-governance audit: `blocking_for_ambp=[]`, all 16 conflicts and D1–D6 resolved, 29 convergence + 14 policy WPs mapped, link/over-governance audit axes present, no fourth runtime/scheduler/daemon/registry, single Owner, Main canonical writer.

### 2.6 Tests and evidence receipts

Fresh targeted command from `AES`:

```powershell
$env:PYTHONPATH="C:\Projects\Agent_Workspace\AES_Workspace\AES\src"
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B -m pytest -q -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py
```

Result: exit `0`, **7 passed** (`1.03s` fresh run). No cache or bytecode was left in the subject tree.

Stored receipts verified:

- `pytest-r21.txt`: 7 `PASSED`, 0 failed/error/skipped, summary `7 passed in 0.90s`, exit file `0`, SHA-256 `cc6e423b3dbedd48263cf3d8b075aef8399567d04d78637c56a94e2de4d85942`, matching `pytest-receipts.json` and `EVIDENCE-RECEIPTS.json`.
- `pytest-aes-full.txt`: raw verbose log with 557 collected, 554 `PASSED`, 3 `SKIPPED`, 0 failed/errors, summary `554 passed, 3 skipped in 287.42s`, exit file `0`, SHA-256 `c33dfb1d98c86eecf69738b2c26917e01bc6f85652c7e73cd81df39fb695591a`, matching receipts and run metadata.
- `pytest-run-meta.json` records command, cwd, start/finish, clean short temp policy, and exit `0`; `EVIDENCE-RECEIPTS.json` lists 6/6 hashes that match the actual files.

### 2.7 Negative harness receipt

- `R21-NEGATIVE-TESTS.json`: 113 unique mutation names, 113 `rejected=true`, `all_rejected=true`, `ok=true`, `status=PASS`, `mutant_count=113`, `rejected_count=113`; canonical receipt digest recomputed as `d4c0...`.
- Independent comparison of the in-script `MUTATIONS` catalog to the receipt: identical names, order, and expected errors; every detail contains the expected error. New mutations cover forbid-category swap, reactivation of superseded source wording, missing superseded provenance, and the 24h title regression.

## 3. Prior-round blocking findings

| Prior finding | Final status | Independent evidence |
|---|---|---|
| `R1-FINAL-BLK-01` — superseded 30/2-cycle, Owner approval, separate-Owner-decision, and item-by-item Owner wording remained normative in active AC text | **Closed** | Active policy-aligned acceptance/summaries in AC-394/397/416/427 and related rows; all 5 affected WPs have non-normative provenance labels; zero raw superseded clause leakage into active expected text; validator plus independent 43-WP obligation audit pass. |
| `R1-FINAL-BLK-02` — T274 and WP-PP-06 active title prescribed rolling 24h | **Closed** | WP-PP-06 active title, CR/matrix/crosswalk title, T274 expected, and AC-366 use neutral rolling-window/null language; `rolling 24h` is only labelled raw provenance or negative/prohibition text; AC-433 prohibits hard-coded 24h/30/2-cycles/900 and validators pass. |

## 4. Blocking findings

**None.**

## 5. Non-blocking findings

1. **NB-R2-01 — Delivery manifest contains stale pre-review references outside the subject tree.**  
   `research/.../delivery/delivery-manifest.json` and `SHA256SUMS.txt` list `139` files. Of these, `135` exist and match their listed hashes. The remaining four entries are the current `review/R1-final-structural/{REPORT.md,verdict.json}` and `review/R2-final-adversarial/{REPORT.md,verdict.json}` paths, which are currently absent and whose listed hashes/bytes exactly equal the rejected round-1 review files preserved under `review/round1-rejected/`. The subject mirror, subtree digest, bundle, and subject receipts are unaffected; the manifest should be regenerated/excluded for live review paths after fresh review outputs are written.

2. **NB-R2-02 — T240 write scope still names sealed r21 artifacts.**  
   `dag.tsv#T240.write_scope` includes `AES/evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json` and `TOOL-COVERAGE.md`, while `IMPLEMENTATION-ENTRY.md` says not to edit the sealed r21 baseline. AC-370/371/372 only require validation/readback of these already-complete artifacts; no subject defect is present, but the scope wording remains potentially confusing.

3. **NB-R2-03 — Negative harness hardening gap for the literal `900` pattern.**  
   The validator contains a `hardcoded_30_or_900` active-spec pattern and the current subject cleanly passes it, but the 113-mutant catalog does not include a separate mutant that inserts a literal active `900` in a title/spec. Existing mutants cover the 24h title, 30-sample/2-cycle reactivation, provenance removal, and category swap. This is a test-hardening suggestion only; it does not create a present contradiction or acceptance failure.

## 6. Commands and evidence references

Key commands executed (read-only except writing the two review files):

```powershell
# from AES, with PYTHONPATH=src, PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1
python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .
python -B AMBP\r20\validation\validate_r20.py --root .
python -B -m pytest -q -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py

# independent read-only inline Python audits:
# tree/count/digest and receipt digest recomputation; r20 pins/prefix/parity;
# policy Schema 2020-12/digest/closed-object/facts/forbid-category audit;
# strict bundle + intent ledger bridge/compiler validation;
# source-obligation active-vs-provenance and superseded-clause leakage audit;
# outcome-metric contract binding and AC coverage audit;
# decision/tool/claim/boundary audit; raw pytest log and receipt audit;
# delivery manifest and mirror audit.
```

Evidence references:

- `AES/evidence/r21/AMBP/r21/R21-SELF-CHECK.json`
- `AES/evidence/r21/AMBP/r21/R21-NEGATIVE-TESTS.json`
- `AES/evidence/r21/AMBP/r21/MIRROR-SYNC.json`
- `AES/evidence/r21/AMBP/r21/sources.json`
- `AES/evidence/r21/AMBP/r21/acceptance/cases.tsv`
- `AES/evidence/r21/AMBP/r21/dag.tsv`
- `AES/evidence/r21/AMBP/r21/governance/WP-COVERAGE.tsv`
- `AES/evidence/r21/AMBP/r21/governance/CR-REGISTER.tsv`
- `AES/evidence/r21/AMBP/r21/governance/WP-ACCEPTANCE-MATRIX.tsv`
- `AES/evidence/r21/AMBP/r21/governance/WP-PHASE-PROJECTION.json`
- `AES/evidence/r21/AMBP/r21/governance/GATE-TASKS.tsv`
- `AES/evidence/r21/AMBP/r21/governance/R21-DECISION-RECORDS.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-MANIFEST.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-CLOSURE-RECEIPT.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-GAP-REGISTER.json`
- `AES/evidence/r21/AMBP/r21/evidence/R21-AUDIT-REPORT.md`
- `AES/evidence/r21/AMBP/r21/evidence/INTENT-LEDGER.json`
- `AES/evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json`
- `AES/evidence/r21/AMBP/r21/policy/policy_pack.schema.json`
- `AES/evidence/r21/AMBP/r21/policy/POLICY-BUNDLE-V1.json`
- `AES/evidence/r21/AMBP/r21/policy/GATE-POLICY-BINDINGS.json`
- `AES/evidence/r21/AMBP/r21/full_scope/CONVERGENCE-OUTCOME-METRICS.json`
- `AES/evidence/r21/AMBP/r21/full_scope/FULL-IMPLEMENTATION-CONTRACT.json`
- `AES/evidence/r21/AMBP/r21/full_scope/oracle-lock.json`
- `AES/evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-receipts.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-run-meta.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/EVIDENCE-RECEIPTS.json`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-aes-full.txt`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-r21.txt`
- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/delivery/delivery-manifest.json`

## 7. Final ruling

The two prior blocking contradictions are closed, and no remaining blocking contradiction or untestable acceptance claim was found. The subject is internally consistent with the admitted policy and decision records, all required construction scope remains present, all honest claim boundaries are preserved, and all independently run checks pass. The non-blocking packaging notes do not alter the subject digest, strict bundle, policy admission, or acceptance contract. **Verdict: ACCEPT.**
