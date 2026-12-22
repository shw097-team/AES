# FSAR Independent Full-Scope Review Raw (r12)

- Reviewer context: `fsar-r12-distinct-01`
- Maker context: `main-aes-r12`
- Mission: `AES`
- Frozen snapshot: `AES/evidence/r12/full-scope/snapshot`
- Review mode: fresh-context independent read-only inspection; only `evidence/r12/full-scope/fsar-review-raw.md` and `evidence/r12/full-scope/fsar-review.json` were written.
- Claim ceiling: `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`
- Host authenticity verified: `false`
- Conclusion: **FAIL (concrete blockers remain)**

## 1. Snapshot, manifests and digests

- `MANIFEST.json` has 888 unique rows, 888/888 files exist with matching byte sizes and SHA-256 (0 bad). Snapshot has 890 physical files: the 888 rows plus `MANIFEST.json` and `REVIEW-BRIEF.json`. Recomputed `snapshot_digest` over canonical JSON of `MANIFEST.json` without `snapshot_digest` = `018c63619bedbd7ec9b8fac0c829529fde0467f490de4158bf5885fc24665585`, matching `MANIFEST.json` and `REVIEW-BRIEF.json`.
- `DELIVERY-MANIFEST.json` lists 887 files / 10,276,357 bytes; 887/887 hashes and byte sizes match, `ok=true`, `issues=[]`; excluded harness files are `DELIVERY-MANIFEST.json`, `MANIFEST.json`, `REVIEW-BRIEF.json`.
- Recomputed scope digest `d39ca3b102998269b67fff4da5c0ba819846ed31077b6e1562ce55a2796043bd`, oracle digest `4cb9bd873d17fc0dcd3ec7c2d8fb9cdd3247d43929f7688b09e31c3056c68f7f`, ledger digest `0065fae0ecd5352fe5e649e9bccd091f4e89fe6e9cfc5e3bb45a861bec123795`, binding digest `2553650236e2a98e42f04d5e5238fa6c1b5fa071ff9af83a4b685c8acc15accb`, and plan digest `aa8cfec67940071d55b2602c56a5e746b1bf23c97d5aaaad69b37557453b319a`; all match `REVIEW-BRIEF.json`, scope/oracle, binding, ledger and run summary. `plan_revision=12`; subject/build digest is `409955cd9a9b070148ef5205e524b5bab182885534fa44ac4ca15c82c3b82880`.

## 2. Scope, Oracle, ledger and raw executions

- `full_scope.validate_scope_contract(scope, root=snapshot)` returns `[]`. Scope is schema v2 with 14 active REQUIRED outcomes (`OUT-REQ-AES-093`..`OUT-REQ-AES-106`, matching brief) plus 92 inherited; `committed_outcome_count=106`, `len(outcomes)=14`, `len(inherited_outcomes)=92`.
- `full_scope.validate_oracle_lock(oracle, scope)` returns `[]`: 22 cases `AC-AES-156`..`AC-AES-177`; exact oracle case set equals ledger case set and required case union.
- Ledger has 22 rows, all `status=PASS`, `exit=0`, `kind=EXECUTION`; all raw refs exist, raw SHA-256 matches, each raw has matching case/assertion/test node/argv/digests, `exit=0`, empty stderr, passing stdout. Directory has exactly the 22 referenced files. `evaluate_execution(..., require_review=False)` returns `ok=true`, `errors=[]`, `remaining_outcomes=[]`.
- Authority and source hashes resolve and match: `AMBP/OWNER-AUTHORIZATION-2026-12-22-r14.md` SHA-256 `422e7e18e49f0a580011fad544261705ebadfb82df78b8b0b104ad7033e7f7c7`; `AMBP/sources.json` SHA-256 `aa8cfec67940071d55b2602c56a5e746b1bf23c97d5aaaad69b37557453b319a`.

## 3. Required implementation checks

- Trusted registration: `full_scope.register_evidence` hash-binds contract/oracle/ledger/review/binding into `full_scope_evidence`; `orchestrator.verify_accept` requires a registered `bundle_digest`, matching trusted runner SHA-256 and matching scope/oracle/ledger/subject/build/plan fields.
- RoundGuard: in an integrated DB, `finish(..., outcome=ACCEPTED, ...)` requires matching orchestrator `acceptance_bindings` row and digest.
- Dynamic DAG revocation: `plan_registry.revise_plan` revokes stale tickets/grants, releases active leases, invalidates stale results, preserves applied effects and reports unknown effects in the same transaction.
- SBB: all 3 `AMBP/r12/SBB-DECISIONS.json` records pass `validate_sbb_decision` with output digest, candidate `fit_gap`/`why_or_reject`, consumer task and source checks.
- JIT strict: `evaluate_task_routing(..., strict=True)` returns `ok=true`, `errors=[]` for T118 with all 14 capabilities considered. TRC strict: all 8 `r12-toolchain.json` obligations/realizations pass `evaluate_realization(..., strict=True)` with probe/consumer receipts.
- EDL: before/after manifest `oracle_digest` equal (`f53530d2ab803443cfe263b6b07b20a444e75dfd41d083ac460efa9ef09e9cef`), red raw hash matches before manifest, after manifest equals `after-r12.json`, report is `IMPROVED`, `same_oracle=true`, D5/D6 fixed and red-detected.
- Loop audit reports `STRUCTURAL_PASS_ONLY` with DOP/RCC/TRC/JIT/EDL/FSOC checks ok; single Owner/Main and 0 new runtime/scheduler are stated in profile/lock/auth.

## 4. Blocking findings

### BF-01 — Current-facing documentation still drifts from the r12/0.11.0 candidate

- `README.md:5,13-15,32-34,41,64-69,84-90,101-123,130-140,149` still states mixed r10/r11 facts: release `MAIN_PRIMARY_RELEASED_V0_10_0`, runtime `V0100_FSCL_R11_IMPLEMENTED_LOCAL_TESTED`, plugins `0.4.0/0.2.0/0.6.0`, r10 counts `28 turns/72 REQ/83 DAG/117 AC`, old ZIP digest `d60acf...`/279,990 bytes/55 files, r10 evidence paths and `213 passed, 2 skipped`; lines 84-90 describe `gpt-upgrade-2026-12-21-v090/` as containing 0.11.0 zips, but the actual directory contains only 0.9.0 packages.
- `AGENTS.md:39-43,68,73-77,86` retains r10 paths/scripts/test references and the wrong baseline line `version 0.10.0 / ambp_revision 2026.12.22-r12`; `AMBP/governance/CR-REGISTER.md` header/table also remains stale. This directly contradicts OUT-REQ-AES-103 / AC-AES-170, AC-AES-177 and the claimed docs-drift repair. The passing test only checks a narrow token subset, not full consistency.

### BF-02 — Release and pytest evidence contradict the candidate claim

- `evidence/r12/RELEASE-RECEIPT.json` has `"version": "0.10.0"` while `release_zip` is `release/aes-0.11.0-plugin.zip` (SHA-256 `a0c39f6f...` matches and bytes=374963; version field is wrong).
- `evidence/r12/pytest-aes.txt` records `5 failed, 259 passed, 2 skipped`; `evidence/r12/pytest-legacy.txt` also records failing tests. Thus the snapshot's own current full/pytest evidence is red, not the "全量 pytest 綠" claim. This affects OUT-REQ-AES-106 / AC-AES-174, AC-AES-175 and the docs/status claim in OUT-REQ-AES-103.

### BF-03 — Oracle case-to-test mapping does not exercise the claimed outcomes

- AC-AES-172 and AC-AES-173 (OUT-REQ-AES-105: full-scope acceptance / Mission Gate E2E) are mapped to `test_r12_unregistered_mission_bundle_rejected` and `test_r12_revise_plan_revokes_stale_execution`, which are already the tests for AC-AES-161 and AC-AES-163 and do not exercise FSAR acceptance, `FULL_SCOPE_ACCEPTED`, or Mission Gate E2E. The actual `test_r12_full_scope_acceptance_and_mission_e2e` is not an oracle case and currently fails because acceptance is pending.
- AC-AES-174 and AC-AES-175 (OUT-REQ-AES-106: packaging/delivery/evidence) are mapped to `test_r12_sources_bundle_and_docs_sync`, already used by AC-AES-170/171/177; it does not verify release ZIP/install/LKG/secret-scan/loop-audit/readback. The actual `test_r12_release_version_manifest_evidence_and_history` is not an oracle case.
- Therefore `AC-AES-172`, `AC-AES-173`, `AC-AES-174`, `AC-AES-175` (and docs cases `AC-AES-170`, `AC-AES-177`) are unsupported acceptances despite raw PASS rows.

## 5. Verdict

**FAIL.** The immutable hashes and core FSOC/Oracle/ledger/raw/runtime checks pass, but concrete docs, release-evidence, red-test-evidence and oracle-mapping blockers remain; the candidate cannot be accepted as r12 full-scope complete.
