# T07 Fresh Adversarial Review — AES Inner-Chain Remediation Plan

## Verdict: REJECT

The package contains substantial artifacts (additive r15 tables, compiled bundle evidence, 16 change units, 25 Oracle cases, and a synthetic harness), but it is not yet a contradiction-free execution contract that a new session can follow unchanged to a passing post-acceptance result.

Review basis: static inspection of the delivered plan/handoff/scripts/raw evidence and read-only checks of the current repos. This review did not rerun the full harness or compile the bundle; it rejects on contract, traceability, scope, and oracle contradictions independent of those reruns. Claim ceiling remains `TEST_ENV_ONLY` / `host_authenticity_verified=false`.

## Blocking findings

### B01 — Runbook clean-worktree sequence cannot reach preflight READY as written
- Runbook §2 first copies the r15 candidate and signed authorization into the clean AES worktree; §3 then runs `refresh_baseline_lock.py`, which explicitly aborts on any dirty/untracked file; §4 requires clean preflight.
- No commit step is specified between copy and refresh. The refresh step will stop with `DIRTY_WORKTREE`, and the active lock was never intended to pin the copied files.
- Locators: `handoff/RUNBOOK.md` §0–§4; `handoff/validation/scripts/refresh_baseline_lock.py` (`DIRTY_WORKTREE`); `handoff/validation/scripts/preflight.py` (clean-tree STOP).

### B02 — Owner authorization template cannot satisfy the preflight authorization-token gate
- The provided draft is `DRAFT_PENDING_OWNER_SIGNATURE`; its only approval mechanism is a checkbox plus signature fields.
- Preflight requires one of the exact case-sensitive strings `OWNER_AUTHORIZED`, `AMBP_AUTHORIZED_FOR_CONSTRUCTION`, `OWNER_DECISION_RECORDED`, or `Owner authorization`. The draft contains none of those after signing the checkbox as instructed, so a correctly signed draft still yields `OWNER_AUTH_TOKEN_MISSING`.
- Locators: `handoff/ambp-r15/OWNER-AUTHORIZATION-DRAFT.md`; `handoff/validation/scripts/preflight.py` owner-authorization block; `handoff/RUNBOOK.md` §0/§2.

### B03 — Release train versions contradict the Oracle, fixture, and required post assertions
- Deliverable and CU-01/03/05/06 specify target AES `1.1.0`, CKRS `0.8.0`, Compiler `0.6.0`, FDE `0.5.0`.
- Oracle R-05/R-16/R-24 text expects CKRS `0.7.0`, Compiler `0.5.0`, FDE `0.4.0`; the synthetic fixture builds only those old-version artifacts and tags. R-15 hardcodes AES `1.0.0`, `v1.0.0`, and `release/aes-1.0.0-plugin.zip`.
- Therefore post 25/25 can pass only against the old release train or by retaining old artifacts, while the new `1.1.0/0.8.0/0.6.0/0.5.0` train has no matching Oracle/fixture/remote-readback validation. REQ-AES-131/133 also retain old 0.5.x/0.7.x wording, creating a further source-of-truth conflict.
- Locators: `deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md` §§1,5,7; `handoff/remediation-plan.json` change_units CU-01/03/05/06; `handoff/validation/oracle-remediation.json` R-05/R-15/R-16/R-24; `handoff/validation/scripts/fixture_builder.py`; `handoff/validation/scripts/verify_remediation.py` `r15_aes_remote_readback`.

### B04 — Required acceptance outputs have no owning task in T209–T225 write scopes
- The DAG write scopes do not cover files that the Oracle requires: `AES/AMBP/governance/OWNERSHIP-BOUNDARY.json` (R-13), `AES/AMBP/governance/capability-placement.json` (R-23), substance dashboard (R-24), `AES/core/AES.lock.json` and `AES/core/profiles/aes-joint.json` (R-09/R-14/R-25), `AES/evidence/v1/delivery/remote-readback.json` (R-15/R-21), `AES/evidence/remediation/receipt.json` (R-21), and `AES/DELIVERY-MANIFEST.json` (R-22).
- CU-03 lists `DELIVERY-MANIFEST.json` and the 1.1.0 release archive, but no T task owns those paths; T225 owns `DELIVERY-MANIFEST-r15.json`, which is not what R-22 reads. CU-14 writes an r15 TSV while R-13 reads a different root JSON. CU-04 references `runtime-bindings.json`, not the lock/profile files the harness validates.
- This leaves required acceptance evidence orphaned from task ownership and makes R-09/R-13/R-15/R-21/R-22/R-23/R-24/R-25 unsatisfiable within declared scopes.
- Locators: `handoff/ambp-r15/dag-additive.tsv` T209–T225; `handoff/remediation-plan.json` change_units and tasks; `handoff/validation/oracle-remediation.json` R-09/R-13/R-14/R-15/R-21/R-22/R-23/R-24/R-25; `handoff/validation/scripts/verify_remediation.py` corresponding checks.

### B05 — AMBP mirror/CR requirements are mutually inconsistent with task scopes and historical immutability
- At pinned HEAD, `AMBP/README.md`, `acceptance/cases.tsv`, `governance/CR-REGISTER.tsv`, and `governance/CR-REGISTER.md` differ from `AMBP/r14/` counterparts.
- R-12 requires 17 listed root/mirror files to be byte-identical. T219 owns only root `AMBP/README.md`, root `AMBP/governance/CR-REGISTER.tsv`, and r14 README; it does not own r14 CR-register files, root/r14 acceptance cases, or CR-REGISTER.md. No other task owns them.
- CU-12 says to update root AMBP README without mutating r14 README, directly contradicting R-12 byte identity; R-11 also reads root `CR-REGISTER.tsv` for child closure evidence while REQ-AES-136 forbids rewriting historical CR rows. The contract gives no consistent compliant mutation.
- Locators: pinned `AES` HEAD files under `AMBP/` vs `AMBP/r14/`; `handoff/ambp-r15/additive-requirements.tsv` REQ-AES-136/137; `handoff/ambp-r15/dag-additive.tsv` T219; `handoff/remediation-plan.json` CU-12; `handoff/validation/scripts/verify_remediation.py` `r11_cr_child_closure`, `r12_ambp_mirror`.

### B06 — Harness discrimination is insufficient for installed-only E2E, remote provenance, receipts, and exclusivity
- R-03 inserts workspace `AES/src` onto `sys.path` and passes an explicit `AES_PA_ASES_ROOT` cache path; it does not prove the REQ-AES-139 condition of official installed four-artifact execution with no workspace sibling or PYTHONPATH/workspace fallback.
- R-17 discovers tests by regex on function/file text, checks category words in concatenated text, and executes pytest with `PYTHONPATH` pointing at workspace `src`, `src`, and plugin-dist—not from installed cache/clean HOME.
- R-15 trusts local JSON booleans/fields (`main_matches_local_head`, `tag_matches_local_head`, status 200/201) and compares local hashes only when optional fields are present; it performs no `git ls-remote` or GitHub asset readback and can pass a hand-authored JSON. R-14 accepts any directory as origin (including a local bare repo) and does not verify a release grant or immutable/namespaced remote semantics. R-21 only verifies a self-computable `receipt_digest` and case raw JSON hashes; it does not bind to an independently observed post run or trusted signer, so a fabricated PASS receipt/raw set passes.
- R-10 checks broad scopes only for T138–T149 plus a global `v1/tests` string; it does not reject overlapping scopes or AES/child mixing across T209–T225. R-11 only regex-matches child path strings, not that referenced child modules/receipts exist. R-16 reads only four AES docs and misses AMBP/child status files required by REQ-AES-142. R-19 tests a one-case dummy assurance record, not the 25-case exact-set receipt promised by the goal.
- Locators: `handoff/validation/scripts/verify_remediation.py` `r03_installed_cache_probe`, `r10_ambp_exclusive_scopes`, `r11_cr_child_closure`, `r14_child_remote_bloodline`, `r15_aes_remote_readback`, `r16_release_docs`, `r17_release_tests`, `r19_pa_assure_binding`, `r21_receipt_seals`.

### B07 — Remote-grant/HOLD boundary conflicts with mandatory 25/25 post gate
- R-14 and R-15 are `required=true`; the runbook’s post gate requires 25/25, zero skipped, and final gate lists remote readback “if grant.” Without a release grant, the plan permits only `HOLD_NO_RELEASE` and no child push/tag/remote proof, yet the exact-set Oracle has no HOLD/conditional representation for R-14/R-15.
- Thus the no-grant path can never meet the stated 25/25 PASS gate, and the with-grant path still relies on B06’s fakeable readback checks.
- Locators: `handoff/ambp-r15/additive-requirements.tsv` REQ-AES-141; `handoff/RUNBOOK.md` §§0,7,8,9; `handoff/validation/oracle-remediation.json` R-14/R-15 `required:true`; `handoff/validation/scripts/verify_remediation.py` post PASS logic.

## Nonblocking findings

- `handoff/validation/scripts/verify_remediation.py` R-04 hardcodes `0.7.0` fixture/lock values even though `version_pins()` is dynamic; this will obscure target-version behavior until B03 is fixed.
- R-16's doc scan is keyword-based and does not check semantic accuracy of the updated docs.
- The provided validation summary reports bundle compile/validate PASS and additive counts, but this reviewer did not independently recompile it during the interrupted review.
- The current live loop1 child commits (`426ca61`, `e8c2fa3`) and AES dirty WIP are correctly labeled as unverified drift/potential overlap in the baseline and plan documents rather than silently counted as completed work. This claim is supported by `evidence/baseline.json`, `handoff/baseline/gap-register.json`, and `lanes/ambp-spec/evidence/baseline-wip-snapshot.json`; it does not cure the execution defects above.
- The `implementation-readiness-review` skill referenced five files under `references/`, but the installed skill directory contained only `SKILL.md`; review proceeded with its explicit criteria and the user’s audit questions.

## Verified claims (inspection scope)

- Handoff inventory exists at the required paths: deliverable, README, RUNBOOK, NEW-SESSION-PROMPT, remediation-plan, ambp-r15 tables/sources/bundle, implementation blueprint/change units/rollback, validation Oracle/exact-set/scripts/raw.
- Gap register contains G-01..G-18; additive tables contain 16 REQ (131..146), 17 DAG tasks (209..225), 48 AC (229..276), and traceability claims 0 orphans in `lanes/ambp-spec/evidence/validation-summary.json`.
- Candidate bundle evidence records six members, bundle digest `96f6538d...`, content digest `59911c4f...`, compile exit 0, bundle-info exit 0, validate PASS; these are recorded claims, not independently re-run here.
- Existing raw validation evidence records baseline RED (4/25), synthetic positive 25/25, nine mutant FAIL records, and live preflight STOP; current script behavior still has the discrimination gaps in B06.
- Baseline and plan records identify live CKRS/PA loop1 commits/tags and AES dirty/untracked WIP as unverified concurrent drift, not accepted baseline completion.

## Checked locators

- `research/aes-inner-chain-remediation-plan-2026-12-24/GOAL.md`, `PLAN.md`, `TASKS.md`, `DAG.tsv`
- `research/aes-inner-chain-remediation-plan-2026-12-24/deliverable/AES_INNER_CHAIN_REMEDIATION_SOLUTION.md`
- `research/aes-inner-chain-remediation-plan-2026-12-24/handoff/README.md`, `RUNBOOK.md`, `NEW-SESSION-PROMPT.md`, `remediation-plan.json`
- `research/aes-inner-chain-remediation-plan-2026-12-24/handoff/ambp-r15/*` including additive tables, `sources.json`, `CR-INNER-CHAIN-CLOSURE-01.md`, `OWNER-AUTHORIZATION-DRAFT.md`, `bundle/*`, `openspec/*`
- `research/aes-inner-chain-remediation-plan-2026-12-24/handoff/implementation/implementation-blueprint.md`, `change-units.json`, `patch-outline.diff`, `rollback-plan.md`
- `research/aes-inner-chain-remediation-plan-2026-12-24/handoff/validation/oracle-remediation.json`, `exact-set.txt`, `baseline-lock.json`, `report.md`, `RUNNING-HARNESS.md`, `scripts/preflight.py`, `scripts/verify_remediation.py`, `scripts/refresh_baseline_lock.py`, `scripts/fixture_builder.py`, raw baseline/selftest/preflight artifacts
- `research/aes-inner-chain-remediation-plan-2026-12-24/lanes/ambp-spec/evidence/validation-summary.json`, source evidence, bundle/candidate evidence
- `research/aes-inner-chain-remediation-plan-2026-12-24/lanes/baseline-review/gap-register.json`, `report.md`, `evidence/*`
- `research/aes-inner-chain-remediation-plan-2026-12-24/evidence/baseline.json`
- Read-only Git checks in `AES/` against pinned `6d38d96`, including root vs `AMBP/r14/` hashes and CR/OWNERSHIP-BOUNDARY presence.
