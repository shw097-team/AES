# AMBP r21 — Final Adversarial Independent Review (Round 2)

## Verdict

- **Verdict:** `ACCEPT`
- **Reviewed subject:** `AES/evidence/r21/AMBP/r21`
- **Reviewed subject digest:** `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a`
- **Digest-scoped files:** `89` (92 present; excluded `MIRROR-SYNC.json`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json`, `R21-INDEPENDENT-REVIEW.json`)
- **Self-check receipt digest:** `e543bf2d8f6094532ff477a6b9ab8148c0ef3418abd8119f5fd85adedbc2136f` (independently recomputed and matched)
- **Negative receipt digest:** `d4c0e561daefe5d68b33aa66030079bc4d0b82581ec1ceec0854fceb2d54e1dd` (independently recomputed and matched; `113/113` rejected)
- **Bundle digest:** `117e39b2b7912ef2600a054373d01665c271b4c44024e11d465f2e8f81739159`
- **Policy digest:** `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`
- **Claim boundary checked:** `TEST_ENV_ONLY`, `host_authenticity_verified=false`, runtime carried `1.1.2`, all `43/43` product WPs `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`
- **Blocking findings:** `0`
- **Non-blocking findings:** `1` (stale pre-final delivery-manifest rows; see below)

The sealed subject tree satisfies the requested admission criteria with no blocking contradiction. It preserves r20, adds the required policy-aligned construction baseline, embeds the prior source-obligation detail as active acceptance text without retaining superseded clauses as normative, and has consistent digests, counts, projections, policy facts/categories, gate bindings, tool coverage, and receipts.

One delivery-packaging issue remains outside the sealed subject digest: `delivery/delivery-manifest.json` and `delivery/SHA256SUMS.txt` still contain four entries for the current final-review paths, with hashes matching the preserved `review/round1-rejected` files rather than existing current-review files. Since finalization (`finalize_session.py`) and packaging (`package_delivery.py`) are scheduled after the final ACCEPT and must rebuild these files anyway, this is reported as non-blocking for subject acceptance, but it must be regenerated and re-verified before push.

## Scope and limitations

- I did not modify the subject or any existing process/sealed file. Only this report and `verdict.json` were written.
- I did not read credential files.
- I reran the requested targeted r21 pytest and read-only validator/digest/receipt audits.
- I did not rerun the full 557-test baseline or the negative harness: the full suite has a preserved raw log, exit file, and receipts; rerunning the negative harness writes temporary skeleton copies outside the two review files. I independently verified the negative harness AST/catalog against all 113 receipt rows and recomputed its receipt digest.
- `host_authenticity_verified=false` remains the applicable boundary; this review makes no host-qualification or production-release claim.

## Commands run and results

1. **Independent tree/receipt digest audit**
   - Command: inline `python -B` SHA-256 tree/receipt audit over `AES/evidence/r21/AMBP/r21`.
   - Result: `present=92`, `digest_scoped=89`, tree digest `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a`; self-check digest `e543bf2d8f6094532ff477a6b9ab8148c0ef3418abd8119f5fd85adedbc2136f`; negative digest `d4c0e561daefe5d68b33aa66030079bc4d0b82581ec1ceec0854fceb2d54e1dd`; both recomputed digests matched.
2. **Read-only validator**
   - Command (cwd `AES`, `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`): `python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .`
   - Result: exit `0`; `ok=true`, `status=PASS`, `errors=[]`; `183 REQ / 288 DAG / 441 AC / 183 trace / 43 source WPs / 234 tools / 126 oracle cases`; receipt digest matched above; `runtime_scope_validation.ok=false` with disclosed disposition `AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`.
3. **Targeted r21 pytest**
   - Command (cwd `AES`, `PYTHONPATH=src`, `PYTHONDONTWRITEBYTECODE=1`): `python -B -m pytest -v -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py`
   - Result: exit `0`; `7 passed in 1.00s`.
4. **Source-obligation/provenance audit**
   - Command: inline `python -B` checks over `R21-SOURCE-OBLIGATIONS.json`, `sources.json`, acceptance cases, and the 43 raw source records.
   - Result: all 43 WPs present; raw fields match source snapshots; exactly the five affected WPs (`WP-01C`, `WP-01E2`, `WP-07A`, `WP-PP-06`, `WP-PP-10`) carry `NON_NORMATIVE_PROVENANCE` superseded clauses; no superseded pattern appears in active titles/summaries/invariants/effective acceptance/dedicated AC expected text.
5. **Dedicated acceptance and title/projection audit**
   - Command: inline `python -B` audits over `sources.json`, `acceptance/cases.tsv`, `dag.tsv`, `WP-COVERAGE.tsv`, `CR-REGISTER.tsv`, `WP-ACCEPTANCE-MATRIX.tsv`, `POLICY-CROSSWALK.tsv`, and `WP-PHASE-PROJECTION.tsv`.
   - Result: `0` projection/title/status discrepancies across all 43 WPs; DAG `T274` uses the corrected `rolling window〔未量測值 null，待 G0 校準〕` title; crosswalk titles match WP/CR titles; all acceptance sets are equal across WP/CR/matrix/DAG.
6. **Policy, facts, categories, metrics, tools, and gate-binding audit**
   - Command: inline `python -B` checks over the policy pack/schema/bundle, `TOOLCHAIN-REGISTRY.json`, `CONVERGENCE-OUTCOME-METRICS.json`, `GATE-POLICY-BINDINGS.json`, and `GATE-TASKS.tsv`.
   - Result: `14/14` forbid rules match the exact category mapping (`ACTION 8 / SEVERITY 4 / AMENDMENT 1 / CLAIM 1`); all predicate-referenced fact fields are declared in the `11` required / `2` optional facts model; `14` decision classes and `4` Owner exception classes; `234/234` tools have non-empty `owner`, `acceptance`, `consumer`, `consumer_receipt`, `probe_receipt`, `rollback`, and `source_refs`; all `229` r20 tools preserve every original field (`0` mutations); `7/7` gate bindings match policy pack/bundle refs, digests, class/rule/default verdict, and gate acceptance unions; all five outcome metrics have the required thresholds/formulas/`FAIL_HOLD` policy and are covered by their dedicated ACs.
7. **Full-suite receipt and raw-log audit**
   - Command: inline `python -B` parse of the full/raw pytest logs, exit files, `pytest-receipts.json`, `pytest-run-meta.json`, `EVIDENCE-RECEIPTS.json`, and `EVIDENCE`/`SUBJECT` hashes.
   - Result: full raw verbose log has `557` unique node lines: `554 PASSED`, `3 SKIPPED`, `0 FAILED`, `0 ERROR`; final summary `554 passed, 3 skipped in 287.42s`; exit file `0`; log SHA-256 `c33dfb1d98c86eecf69738b2c26917e01bc6f85652c7e73cd81df39fb695591a` matches receipts; targeted raw log has `7 PASSED` and exit `0`.
8. **Negative-harness receipt/catalog audit**
   - Command: inline `python -B` AST extraction of `MUTATIONS` in `validate_r21_negative.py` and comparison with `R21-NEGATIVE-TESTS.json`.
   - Result: `113` AST mutations and `113` receipt rows match in order and expected-error values; all `113` rows have `rejected=true` with no validator exception; `receipt_digest` recomputed and matched.
9. **Source manifest, mirror, and delivery-manifest audit**
   - Command: inline `python -B` hash checks over the source manifest/original refs, canonical deliverable mirror, delivery manifest, `SHA256SUMS.txt`, and `EVIDENCE-RECEIPTS.json`.
   - Result: `31/31` source copies and `original_ref` targets match bytes/hashes; `EVIDENCE-RECEIPTS` hashes match actual files; deliverable mirror is byte-identical to the subject (`92/92`); `delivery-manifest.json` has `139` listed files, of which `135` exist and match bytes/hashes and `4` are stale/missing entries (detailed below); `SHA256SUMS.txt` mirrors those `139` manifest rows.
10. **Stale-latest scan**
    - Command: inline `python -B` scan for prior subject/receipt digests (`370a...`, `0f8c...`, `e572...`, `c6...`, `109`-mutant references) outside archived/rejected historical material.
    - Result: `build-r21-latest.json`, `r21-build-summary.json`, `r21-self-check-latest.json`, `R21-SELF-CHECK.json`, `r21-negative-latest.json`, and `R21-NEGATIVE-TESTS.json` all carry the final `cfe... / 441 / 89-file / 113-mutant` state; no stale `latest` artifact is active outside archival/history paths.

## Detailed verification

### 1. Dedicated expected text, raw provenance, titles, and DAG

- **`AC-AES-394` (`WP-01C`)**: active text uses the policy-aligned shadow description and explicitly labels the source summary substitution `NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY`; it contains no `2 release cycles`, `30 change samples`, or Owner-approval threshold. `WP-01C` retains the raw summary only under `source_summary_raw` plus `superseded_source_clauses[field=summary]` with disposition `NON_NORMATIVE_PROVENANCE_SUPERSEDED_BY_ADMITTED_POLICY`.
- **`AC-AES-397` (`WP-01E2`)**: active acceptance requires the sealed per-class activation predicate, null/PENDING_G0 thresholds, shadow/HOLD, and states promotion is not an Owner engineering question. The superseded `30 samples/2 release cycles`, `Owner approval receipt`, and `Activation beyond shadow is a separate Owner decision` clauses exist only in `source_summary_raw`/`source_invariants_raw`/`acceptance_raw` and the four `superseded_source_clauses` entries with non-normative disposition. No raw superseded phrase is present in the active AC expected text.
- **`AC-AES-416` (`WP-07A`)**: active summary applies C-02/D5 hygiene only to non-tracked, regenerable, non-evidence copies after dry-run/active-writer=0, and expressly says no item-by-item Owner authorization. The pre-admission `Owner 逐項授權` sentence is preserved only in `source_summary_raw` and a non-normative superseded clause.
- **`WP-PP-06` / `T274`**: active WP/CR/crosswalk titles and `dag.tsv#T274` use `rolling window〔未量測值 null，待 G0 校準〕`; `rolling 24h` remains only in `source_title_raw` / `source_provenance_disposition` provenance columns and the non-normative `superseded_source_clauses[field=title]`.
- **`WP-PP-10`**: `AC-AES-427` active acceptance uses `activation_model` null thresholds, HOLD, and owner-visible report without `>=30 samples or 2 release cycles`; the source acceptance is preserved only as `source_acceptance_raw` / a non-normative superseded clause.
- **WP/CR/matrix/crosswalk titles**: all 43 WP-COVERAGE titles, CR-REGISTER titles, and the 43 corresponding DAG expected-title prefixes agree; the 14 policy crosswalk titles match their WP rows; matrix rows keep the raw title only in `source_title_raw` and carry the corrected effective acceptance. No active title or DAG title contains a superseded threshold.
- **Policy/decisions/AC-433**: `policy_pack.v1.0.admitted.json` has `activation_model.tunable_thresholds.{sample_count,release_cycles,unexplained_shadow_disagreements}=null`, `budget_model.scope.rolling_window_hours=null`, `approval_ttl_seconds_max=null`, and `max_pending_per_mission=null`; `D3`/`C-03` state activation uses sealed evidence predicate/policy model, not a separate Owner decision; `C-02`/`D5` restrict hygiene to non-tracked regenerable non-evidence copies; `AC-AES-433` prohibits hard-coding `30/2-cycles/900/3/24h`. No active policy/decision/AC contradiction was found.

### 2. Source obligations required for the four highlighted WPs

- **`WP-05A` (`AC-AES-413`)**: enumerates all six legacy-defect matrix members (`scope 大小寫`, `route M1/M2`, `bind-goal/import-native`, `binding_v1 LF`, `loop anchor equals shipped bytes`, `task_id binding`), requires VM Muse reachability/version/LKG rollback rehearsal before upgrade, requires site receipts identifying host/commit/tree/version/date with `NOT_VERIFIED` for unreachable sites, and names both metrics (`matrix_pass_rate_by_site`, `legacy_defects_with_dedicated_receipt`).
- **`WP-06A` (`AC-AES-415`)**: requires `20–50` real failed tasks including the `2026-12-26` incident, freezes the oracle, measures `pass^k`, separate false-completion, regression capture, wall time, call counts, semantic and frozen critical mutants, confidence intervals, and forbids relative-advantage CEE gates.
- **`WP-00D` (`AC-AES-391`)**: requires `≥557` test collection or an exact pinned-collection check over both `tests/` and `v1/tests`, identifies the known `300/557` collection with `257` `v1/tests` omitted as the defect to close, requires the mutated-subject-without-fresh-FSAR `DENY` negative gate, keeps v1.1.2 evidence reproducible, and schedules the full-scope/trust-anchor allowlist extension without rewriting r14–r20.
- **`WP-PP-13` (`AC-AES-430`)**: requires all 12 named red-team categories (budget split, classification manipulation, evidence forgery, TOCTOU, subagent laundering/encoding, approval bombing, intent injection, policy interpretation holes, rollback illusion, slow drift, parser call loss, hook fail-open) with cases/verdicts, independent review 0-blocking, and optional CI/shadow differential with no runtime dependency.

### 3. Outcome metrics, tools, projections, gates, and overclaim checks

- **Outcome metrics**: `M-RESEAL-WALL-DELTA-PCT` (G1, `>=`, 50), `M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT` (G1, `>=`, 50), `M-FSAR-BLOCKING-CAPTURE-NO-DECREASE` (G1, `>=`, 0), `M-BLOCKING-TRAJECTORY-MONOTONIC` (G2, `==`, `true`), and `M-CONVERGENCE-ROUNDS-MAX` (G2, `<=`, 6) all include explicit formulas, `on_fail=FAIL_HOLD`, `unmeasured_policy=NULL_NOT_MEASURED_FAIL_HOLD`, `unmeasured_verdict=NOT_MEASURED_FAIL_HOLD`, WP bindings, and dedicated AC coverage.
- **Tools**: `TOOLCHAIN-REGISTRY.json` has `234` unique tools (`229` r20 + `policy-opa`, `policy-cedar`, `policy-cedarpy`, `policy-openfga`, `policy-gatekeeper`); all `234` have complete owner/acceptance/receipt/rollback/source-reference fields, and all 229 inherited rows preserve every original field.
- **Projections**: WP-COVERAGE, CR-REGISTER, WP-ACCEPTANCE-MATRIX, and DAG acceptance sets match for all `43/43` WPs; the `43` phase mappings project to `G0..G5` and gate task IDs consistently; all 126 new oracle test nodes are within WP write scopes.
- **Gate bindings**: `7/7` bindings (`T282..T288`) use `R-023-TEST-GATE-RUN` / `DC-TEST-GATE-RUN` / `AUTO`, bind both admitted policy artifacts, match `policy_pack_digest`, and match their gate acceptance unions.
- **Master blueprint and boundaries**: `MASTER-BLUEPRINT.md` claims match the actual `183/288/441` counts, `43` WPs, `29+14` split, `234` tools, and policy counts; `full_quantity_required=true`, `scope_reduction_allowed=false`, `partial_acceptance_allowed=false`, no pending Owner decisions, `owner_count=1`, `Main` unique canonical writer, `new_runtimes=0`, `new_schedulers=0`, `new_daemons=0`, `new_registries=0`. All new product acceptance nodes remain `ADMITTED_FOR_CONSTRUCTION` / `PLANNED_FOR_CONSTRUCTION`; inherited r20 nodes remain historical `PASS_TESTED`/`IMPLEMENTED_LOCAL_TESTED`; no product WP is claimed implemented.

## Non-blocking finding

### `R4-NB-01` — Delivery manifest and SHA256SUMS contain four stale pre-review rows

**Severity:** `NON_BLOCKING` (pre-push packaging artifact; not part of the sealed subject digest)

- `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/delivery/delivery-manifest.json` reports `file_count=139`; only `135/139` listed paths currently exist and match. The four missing entries are:
  - `review/R1-final-structural/REPORT.md` (recorded `25239` bytes, `25e1c65e...`)
  - `review/R1-final-structural/verdict.json` (recorded `11844` bytes, `16e9ec6d...`)
  - `review/R2-final-adversarial/REPORT.md` (recorded `13296` bytes, `1efefc0f...`)
  - `review/R2-final-adversarial/verdict.json` (recorded `7361` bytes, `50024591...`)
- Those recorded sizes/SHA-256 values are byte-for-byte identical to the four files now preserved under `review/round1-rejected/R1-final-structural/` and `review/round1-rejected/R2-final-adversarial/`; the current-round review files do not yet exist and must not reuse those rejected bytes. The four actual `round1-rejected` files are not listed under their real paths. `delivery/SHA256SUMS.txt` has the same 139 rows and therefore the same four unresolved entries.
- The sealed subject digest and all subject evidence remain unaffected. `finalize_session.py`/`package_delivery.py` are scheduled after the final reviews (and cannot finalize the manifest before current review outputs exist). **Required pre-push action:** after the final reviews and closeout/finalization artifacts exist, rerun `package_delivery.py` (or equivalent packaging) to rebuild `delivery-manifest.json`, `SHA256SUMS.txt`, and associated evidence receipts from the actual tree, then verify all entries resolve and match before push/readback.

## Conclusion

The sealed AMBP r21 subject at digest `cfe3464897bee77bbf07ea894baf4f30dfc0f0152fda12c13f5b81002bfd5f2a` passes all requested substantive checks with **zero blocking findings**. The prior round-1 source-provenance/policy contradictions are closed, the dedicated expected text is policy-aligned, raw superseded clauses are clearly non-normative provenance, and the mechanical/admission evidence is coherent. The only remaining issue is the stale pre-final delivery manifest listed above; it must be regenerated before push but does not block subject acceptance.
