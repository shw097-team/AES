# AMBP r21 — Final Adversarial Independent Review

## Verdict

- **Verdict:** `REJECT`
- **Reviewed subject:** `AES/evidence/r21/AMBP/r21`
- **Reviewed subject digest:** `370a177520cf5fc9390909c7a3f6722497425b7c6e3b1479025f57a25c5804a1`
- **Digest-scoped files:** `89` (excluded: `MIRROR-SYNC.json`, `R21-SELF-CHECK.json`, `R21-NEGATIVE-TESTS.json`, `R21-INDEPENDENT-REVIEW.json`)
- **Present subject files:** `92`
- **Self-check receipt digest:** `0f8c2eeea31ea3d215600505b484aee38c15386f9c1722f2e399f9d61ebfc934`
- **Negative receipt digest:** `e572f48eb8b29d415a02ac78e6ae1286e3d878f0a1ca241a282cecf73009417e` (`109/109` rejected)
- **Bundle digest:** `ed6bfeed71a2924585ad1745787013b3c2062905ce14091de75ad682457e54bb`
- **Policy digest:** `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`
- **Claim ceiling checked:** `TEST_ENV_ONLY`, `host_authenticity_verified=false`, runtime `1.1.2`, 43/43 product WPs `NOT_STARTED`

The structure, hashes, counts, validator, negative receipt, tool registry, policy schema, bundle binding, and targeted pytest are internally sound. I nevertheless found one blocking normative contradiction introduced by the source-obligation embedding. Because the acceptance text now requires mutually incompatible behavior in the same dedicated ACs, the package is not yet directly constructible as a coherent full-scope oracle.

## Scope and limitations

- I did not modify the reviewed subject or any process evidence. I wrote only this report and `verdict.json`.
- I did not read credential files.
- I did not rerun the negative harness because it creates temporary copies under the workspace; I independently inspected its source, compared all 109 mutations and expected errors with the sealed receipt, and recomputed the receipt digest.
- I did not rerun the full 557-test suite because I was instructed to rerun the targeted r21 test only. I verified the full-suite raw verbose log, exit file, and receipt metadata/hashes independently.

## Commands executed and results

All commands below were read-only with respect to the subject.

1. **Subject digest and receipt hashes**
   - Command: inline `python -B` SHA-256/tree-digest audit over `AES/evidence/r21/AMBP/r21`.
   - Result: `present=92`, `counted=89`, digest `370a177520cf5fc9390909c7a3f6722497425b7c6e3b1479025f57a25c5804a1`; `R21-SELF-CHECK.json` SHA-256 `a4cb12191053c7c525f801217aa5f4e13a11fe15acbfdfc0511b67d53f81384f`; `R21-NEGATIVE-TESTS.json` SHA-256 `c96a8d0b337d0e1df57dfdda91bf4c4c51c4de92dde346173c2d30f9c0956fca`.
2. **Read-only validator**
   - Command: `python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .` (cwd `AES`)
   - Result: exit `0`; `ok=true`, `status=PASS`, `errors=[]`; counts `183 REQ / 288 DAG / 441 AC / 183 trace / 43 source WPs / 234 tools / 126 oracle cases`; receipt digest `0f8c2eeea31ea3d215600505b484aee38c15386f9c1722f2e399f9d61ebfc934`; `runtime_scope_validation.ok=false` with disclosed disposition `AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`.
3. **Targeted pytest**
   - Command: `python -B -m pytest -v -o addopts="" -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py` (cwd `AES`, `PYTHONDONTWRITEBYTECODE=1`).
   - Result: exit `0`; `7 passed in 0.88s`.
4. **Decision records/status audit**
   - Command: inline `python -B` parse of `R21-DECISION-RECORDS.json` and `.tsv`.
   - Result: `45` JSON records and `45` TSV rows; all statuses are `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION` (inside the allowed closed set); no pending Owner decisions; all adopted WP/task/AC references resolve.
5. **Tool registry / acceptance projection audit**
   - Command: inline `python -B` comparison of r20/r21 registries and governance TSVs.
   - Result: `229/229` r20 tools preserved with no field changes; `234/234` unique r21 tools have non-empty `owner`, `acceptance`, `consumer`, `consumer_receipt`, `probe_receipt`, `rollback`, and `source_refs`; `T240` write scope includes both `AES/evidence/r21/AMBP/r21/TOOLCHAIN-REGISTRY.json` and `TOOL-COVERAGE.md`; `WP-COVERAGE` / `CR-REGISTER` / `WP-ACCEPTANCE-MATRIX` / DAG acceptance sets are equal for all `43/43` WPs; all 43 dedicated test nodes are owned by their own WP write scope.
6. **Policy and bundle audit**
   - Command: inline `python -B` JSON Schema and canonical digest check, plus bundle verification receipt/log inspection.
   - Result: schema validation `0` errors; policy canonical digest `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`; `PolicyBundleV1` pack and activation-model digests match; all `7/7` gate bindings point to both the admitted policy pack and `POLICY-BUNDLE-V1.json`; bundle `6` members and digest match `ed6bfeed71a2924585ad1745787013b3c2062905ce14091de75ad682457e54bb`; compiler intent status `VERIFIED_INTENT_BOUND`.
7. **Facts model and negative harness audit**
   - Command: inline `python -B` predicate walk plus negative receipt/source comparison.
   - Result: all predicate-referenced root fields (`action_kind`, `target_scope`, `change_class`, `sole_copy`, `evidence`, `egress_class`, `audit_core_bypass`) are declared; schema required-field enum equals the pack declaration; typed forbid distribution is `ACTION 8 / SEVERITY 4 / AMENDMENT 1 / CLAIM 1`; negative receipt has `109` unique mutations, `109` rejected, and receipt digest `e572f48eb8b29d415a02ac78e6ae1286e3d878f0a1ca241a282cecf73009417e`; the receipt's mutation names/expected errors match `validate_r21_negative.py` in order.
8. **Source/manifest/delivery audit**
   - Command: inline `python -B` membership/hash audit.
   - Result: `31/31` source copies match bytes/SHA-256 and all `original_ref` targets exist with the same hash; `EVIDENCE-RECEIPTS.json` lists `6/6` valid hashes; `delivery-manifest.json` has `135/135` matching paths/bytes/hashes; `SHA256SUMS.txt` matches the manifest; the deliverable mirror is `92/92` byte-identical to the subject.
9. **Full pytest evidence audit**
   - Result: `pytest-aes-full.txt` is a raw verbose log with `557` collected, `554 PASSED`, `3 SKIPPED`, `0 FAILED`, `0 ERROR`, final line `554 passed, 3 skipped in 287.42s`; `pytest-aes-full.exit.txt` contains `0`; log SHA-256 `c33dfb1d98c86eecf69738b2c26917e01bc6f85652c7e73cd81df39fb695591a` matches receipts. The 3 skips are pre-existing legacy/environment tests, not new r21 acceptance nodes.
10. **Stale-file/latest audit**
    - Result: current `build-r21-latest.json`, `r21-self-check-latest.json`, and `r21-negative-latest.json` all carry the final `441 AC / 89-file / 370a... / 109-mutant` state; older snapshots are confined to `archive/superseded-evidence-round0/` and are not named as current evidence.

## Independent verification of prior blocking findings

| Prior finding | Result | Evidence |
|---|---|---|
| `R1-BLK-01` — decision statuses must be in the closed set | **Fixed** | JSON and TSV `45/45` statuses are `ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION`; validator enforces `ADOPTED_STATUSES` and negative mutants cover D2/D3/D4 invalid statuses. |
| `R2-B01` — source summary/invariants/metrics/acceptance in dedicated AC/oracle | **Substantively added, but not clean** | Four specifically called-out WPs now have the required tokens: `AC-AES-413` (six legacy items + VM Muse + metrics), `AC-AES-415` (20–50 real failed tasks + 2026-12-26 + pass^k/false-completion/wall/calls/critical mutants), `AC-AES-391` (≥557/pinned collection + tests/ + v1/tests + DENY), `AC-AES-430` (all 12 red-team categories). All 43 dedicated ACs contain source summary/invariants/metrics and an effective acceptance layer; WP-01E2 and WP-PP-10 use documented `R21_OWNER_AUTHORIZED_POLICY_ALIGNMENT`. However, the newly embedded source summaries/invariants create the blocking contradiction in `R3-B01` below. |
| `R2-B02` — convergence outcome thresholds | **Fixed** | `CONVERGENCE-OUTCOME-METRICS.json` defines all five metrics with thresholds and formulas, `FAIL_HOLD`, null/unmeasured policy, receipt schema, and WP bindings; thresholds appear in `AC-AES-336`, `AC-AES-341`, `AC-AES-389`, `AC-AES-394`, `AC-AES-399`/other relevant ACs and in the contract completion predicate. |
| `R2-B03` — tool fields and T240 ownership/projection | **Fixed** | `234/234` tools have complete fields; `T240` owns registry/coverage paths; all 43 WP/CR/matrix/DAG acceptance sets match; validator has a negative mutant for projection drop. |

## Blocking finding

### `R3-B01` — Normative source-summary/invariant obligations contradict the admitted Owner-policy model and decision records

**Severity:** `BLOCKING`

**Evidence:**

- `AES/evidence/r21/AMBP/r21/evidence/R21-SOURCE-OBLIGATIONS.json:5` states the governing rule: every source WP summary/scope, invariant, metric, and acceptance clause is **normative** and must be verified by its dedicated AC expected text and oracle.
- `sources.json#acceptance_cases[AC-AES-394]` (also `acceptance/cases.tsv#AC-AES-394`) contains as a normative obligation:
  - `source summary obligation: ... 至少完成 2 個 release cycles 或 30 個 change samples ... 才可 Owner 批准啟用 AFFECTED/LIGHT 非封存通道。`
- `sources.json#acceptance_cases[AC-AES-397]` contains, in the same expected text:
  - effective acceptance: `uncalibrated activation_model thresholds keep shadow/HOLD; not an Owner engineering question`;
  - `source summary obligation: ... 達至少 30 samples 或 2 release cycles ... 才能提 Owner 啟用`;
  - `source invariant obligation: Activation beyond shadow is a separate Owner decision`.
- `sources.json#acceptance_cases[AC-AES-416]` additionally embeds `僅在 Owner 逐項授權後清理...` as a normative source summary obligation.
- `policy/policy_pack.v1.0.admitted.json` (lines 15–17 and 1113–1125 region) sets `activation_model.tunable_thresholds.release_cycles=null` and `sample_count=null`, states `AI decides engineering/operational matters ... Owner is not asked engineering questions`, and restricts Owner contact to `INTENT_CONFLICT`, `IRREVERSIBLE_ACTION`, `BUDGET_OVERRUN`, and `POLICY_NOT_COVERED`.
- `governance/R21-DECISION-RECORDS.json#D3` (lines 935–936) states: `promotion to enforcement ... not a separate Owner decision; uncalibrated stays shadow/HOLD`; C-03 (lines 157–158) states `Tier activation uses sealed evidence predicate, not an Owner question`; C-02/D5 says only non-tracked regenerable non-evidence copies may auto-hygiene after dry-run/quiescence.
- `AC-AES-339` also requires rejecting a policy that hardcodes unmeasured activation parameters such as `30/2`.

**Impact:** There is no single consistent oracle behavior that satisfies these clauses simultaneously. A future `WP-01C`/`WP-01E2`/`WP-07A` implementation that enforces Owner approval or item-by-item Owner authorization contradicts the admitted policy, Owner model, C-03, and D3; an implementation that follows the policy and omits the Owner requirement contradicts the normative source obligations embedded in the dedicated ACs and `R21-SOURCE-OBLIGATIONS.json`. This makes the full acceptance claim untestable as written and leaves a real blocking contradiction in the allegedly directly constructible baseline.

**Required fix:** Preserve the raw source text only in a clearly non-operative provenance field, or mark it explicitly `SUPERSEDED_BY_POLICY` / `NON_NORMATIVE_PROVENANCE` in the machine-readable obligations and in the dedicated expected text; remove superseded clauses from the operative `WP acceptance`/oracle requirements, or amend the policy/decision record to match (which would require re-admission and re-sealing). Add a validator/negative mutant that rejects normative source obligations conflicting with the admitted Owner authority, then regenerate all scope/oracle/bundle/mirror/self-check/negative/delivery digests and receipts.

## Non-blocking findings

1. **`N-R3-01` — Process task ledger is stale.** `research/aes-ambp-r21-fullstack-upgrade-2026-12-27/TASKS.md` still shows `M02=IN_PROGRESS` and `M03..M11=PENDING`, while the delivery and evidence receipts are complete. This is process documentation drift outside the subject digest; it should be finalized before closeout.
2. **`N-R3-02` — Forbid-category validator can be stricter.** The validator now checks allowed category membership, exact category distribution, and exact mappings for `FB-01`/`FB-08`/`FB-09`, with all-ACTION and FB-08 negative mutants. It does not pin exact categories for every other rule (for example, exchanging categories among `FB-02`/`FB-04`/`FB-06` while preserving the four-category distribution would not be detected). The current policy pack is correct (`8 ACTION / 4 SEVERITY / 1 AMENDMENT / 1 CLAIM`), so this is a hardening item, not a present-subject defect.

## Conclusion

All mechanical digests, counts, ownership projections, policy/bundle bindings, tool preservation, receipt hashes, and the requested `7`-test rerun pass. The prior `R1-BLK-01` and `R2-B02`/`R2-B03` findings are closed, and the four specifically named `R2-B01` WPs now contain the requested source detail. Nevertheless, `R3-B01` is a direct, unresolved normative contradiction in the final acceptance text, so the delivery must remain `REJECT` until the source-obligation/policy precedence is made unambiguous and all sealed artifacts are regenerated.
