# Fresh Independent FSAR Review — AMBP r17→r18 Full-Stack Construction Closure

- Reviewer context: `fresh-fsar-reviewer-r18-01`
- Maker context: `main-aes-v1`
- Profile: `FSAR`
- Reviewer independence: fresh read-only reviewer; no authoring/repair/terminal authority; no git commit/push
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`; no release grant → `HOLD_NO_RELEASE`
- Verdict: **REJECT**
- Blocking findings: **7**
- Advisory findings: **5**

## 1. Bound Candidate Identity

Independently recomputed from the AES worktree using `python -B -X utf8` with `from aes import full_scope` (with `PYTHONDONTWRITEBYTECODE=1`):

| Item | Recomputed value | Binding | Result |
|---|---|---|---|
| `subject_digest` | `dd38569506c8c64e892f45d37d075b64bc6bc14d3a223befc9b7bb0517683a39` | same | MATCH |
| subject file count | `721` | `721` | MATCH |
| `plan_digest` (SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| root `AMBP/full_scope/scope.json` seal | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | internal seal | MATCH |
| root `AMBP/full_scope/oracle-lock.json` seal | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | internal seal | MATCH |

Worktree heads observed: AES `cb13efbd6549be22a51c40e40704f643c2fd67d0` (branch `ambp-r17-impl-20261225`), PA-ASES `4bfc2cac965830010f56ede99f53f97293abc6b6`, CKRS `d67f21476e5c14e0ef04847e1c6074e135581f5e`. All three worktrees were clean at the end of review (test-induced audit-file changes and generated `__pycache__` were restored/removed).

## 2. What Was Inspected

AES: `src/aes/intent_binding_v1.py`, `intent_handoff_v1.py`, `intent_governance_v1.py`, `intent_audit_v1.py`, `runtime_distribution.py`, `doctor.py`, `release_gate_r16.py`, `full_scope.py`, `orchestration.py`, `plan_registry.py`, `stages_v1.py`, `research_adapter.py`, `cli.py`, new `v1/tests/test_req_131..156` positive/negative tests and `test_ambp_r16_final_audit.py`, `test_ambp_r17_validation.py`, `v1/tests/intent_fidelity_e2e_support.py`, `scripts/r16_installed_only_e2e.py`, `scripts/release_gate_r16.py`, `scripts/verify_release_readback.py`.

AMBP/r18 and preservation: `AMBP/r18/sources.json`, `dag.tsv`, `acceptance/cases.tsv`, `governance/CR-CLOSURE-AMENDMENT-R16.tsv`, `governance/R16-CHANGE-REQUESTS.tsv`, `governance/R17-CHANGE-REQUESTS.tsv`, `evidence/CR-CLOSURE-RECEIPTS.json`, `evidence/R18-CLOSURE-RECEIPT.json`, `MIRROR-SYNC.json`, `R17-MIRROR-SYNC.json`, `bundle/bundle.json` and packs, `blueprint/*`, `openspec/*`, `full_scope/*`, `evidence/r18/**`, `AMBP/MIRROR-SYNC.json`, and `AMBP/r17/validation/validate_r17.py`. Also compared `AMBP/r14`, `AMBP/r16`, `AMBP/r17` tree digests.

PA-ASES: `src/pa_ases/intent_anchor_v1.py`, `intent_projection_v1.py`, `intent_delta_v1.py`, `intent_compatibility_v1.py`, `intent_migration_v1.py`, `compiler_v1.py`, `oirp_v1.py`, `chain.py`, `cli.py`, plugin manifests/runtime manifests, deterministic ZIPs, `plugin-dist/plugin-package-manifests.json`, and release evidence.

CKRS: `plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`, `knowledge_cli.py`, `r5_contracts.py`, `scripts/ckrs.py`, `releases/ckrs-0.8.0-*` ZIP/manifest/report/receipt/install probe, and `plugin-dist/ckrs/tests`.

## 3. Commands Run and Observed Results

### AES
- `python -B -m pytest v1/tests -q` (with `PYTHONDONTWRITEBYTECODE=1`): **4 failed**. Failures:
  - `test_inner_chain_runtime_resolution.py::test_installed_cache_selects_pinned_ckrs_and_rejects_old_tree` and `test_installed_cache_finds_packaged_pa_runtime`: `WinError 206`/`FileNotFoundError` from Windows sandbox temporary path length (environment, not product defect).
  - `test_req_130_negative.py::test_req_130_negative` and `test_req_130_positive.py::test_req_130_positive`: stale `evidence/v1/review` subject digest `REVIEW_SUBJECT_MISMATCH` (expected in-flight re-seal; not treated as product defect).
- `python -B -m pytest tests -q --tb=line`: **9 failed**, all in the expected stale-anchor/loop-evidence category: `test_ambp_r10_upgrade.py` 3 tests, `test_ambp_r11_upgrade.py` 2 tests, `test_ambp_r12_upgrade.py` 4 tests. These fail on stale external trust-anchor/hash evidence, not on the new r18 implementation logic I inspected.
- `AMBP/r17/validation/validate_r17.py --root .`: exit 1 with exactly 78 `status_honesty:PLANNED_TEST_ALREADY_EXISTS:*` errors now that the r18 positive/negative/audit tests exist. `test_ambp_r17_validation.py` explicitly asserts this historical superseded state; however r18 docs still present this command as a verification command (advisory A-01).
- `scripts/release_gate_r16.py --root .`: live run returned `ok=true`, `decision=HOLD_NO_RELEASE`, no errors, `TEST_ENV_ONLY`, `host_authenticity_verified=false`.
- `scripts/verify_release_readback.py --root .`: `ok=true`; actual `release/aes-1.1.0-plugin.zip` SHA-256 `6d106ba7372e74351fdffe9de09a3ae00dd35c59903efb63fcd502fee9e37c3d`, 4,403,876 bytes, 566 files, fixed ZIP timestamp, and every ZIP member byte-matches `plugin-dist/aes` (zero missing/extra/different).
- `aes.runtime_distribution.inspect_four_artifacts(ROOT, WORKSPACE)`: `ok=true`; AES `1.1.0`, PA Compiler `0.6.0`, PA FDE `0.5.0`, CKRS `0.8.0`; PA runtime digest `ed3b9e13…`; CKRS runtime tree `d793fa13…`.
- `AMBP/r18` bundle validated by PA compiler (`python -B -X utf8 -m pa_ases compiler-v1 --bundle .../AMBP/r18/bundle`): `ok=true`, revision `2026.12.25-r18-fullstack-construction-closure`, bundle digest `cc744c104b9a6d592f5c28390d6efd58d755578ffe02e25c9bfb602f486f36fe`.

### PA-ASES
- Full `python -B -m pytest -q` (with `PYTHONDONTWRITEBYTECODE=1`): **1 failed, 1 skipped**; failure is `delivery/tools/tests/test_case_probe.py::test_authority_probe_hashes_every_listed_file` because `delivery/tools/case_probe.py` hardcodes `C:\Projects\Agent_Workspace\PA-ASES_Workspace\PA-ASES_AMBP\ACTIVE-TARGET.json`, which does not exist in this workstream checkout (environment/fixture path, not called a product defect).
- Re-run excluding that environment-bound file: exit 0 (no test failures; one skip). Targeted intent/compatibility/migration tests and the full suite outside that case passed.
- Plugin artifacts: blueprint compiler `0.6.0`, FDE stack `0.5.0`; `plugin-package-manifests.json` `ok=true`; ZIPs 160,787/162,227 bytes, 58/60 members, fixed 1980 timestamp, LF text, include `runtime.json` and `src/pa_ases` runtime modules, no tests.

### CKRS
- `python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests`: **2 failed, 150 passed**. Failures:
  - `tests/integration/test_c09.py::test_independence_without_pa_ases_runtime_and_other_project`: found a `__pycache__` directory under `plugin-dist/ckrs/scripts/ckrs_runtime` left by an earlier test/CLI subprocess; after cleanup the isolated test file passed **4/4**.
  - `tests/knowledge-search/test_c02.py::test_unauthorized_root_traversal_and_reparse_are_rejected`: Windows junction creation denied (`WinError 1314`; environment; requires `CKRS_REPARSE_FIXTURE`).
- `python -B -m pytest -q -p no:cacheprovider plugin-dist/ckrs/tests`: **72 passed**.
- CKRS release `0.8.0`: ZIP SHA-256 `fcbd38f168e0c1eb2ea8f979581555b19f93ffa16079231b47917775c6f11216`, 280,814 bytes, 58 members, fixed timestamp, no tests; manifest/report/receipt/install-probe hashes and tree `d793fa13…` agree, `HOLD_NO_RELEASE`. Append-only `KnowledgeStore` journal hash-chain and raw-byte quote/span/SHA verification are substantive, not stubs.

## 4. Blocking Findings

### B-01 — r18 self-tree digest in MIRROR-SYNC does not match the current r18 tree
`AMBP/r18/MIRROR-SYNC.json` and root `AMBP/MIRROR-SYNC.json` pin `r18_tree_digest = 14fa372f889e374ce9516fc36024ecac59a0037a5825626257758c032d0215f8`.
Independently recomputing `validate_r17._tree_digest` over `AMBP/r18` (109 files) gives:
`9c78268257fb289d1f4461e9c11ceb5eaa6ce4f10ceb1d3a8e4b754e104c5796`.
The r14/r16/r17 pins do match the current trees (`4810d962…`, `17e7077e…`, `9fd743a9…`), so preservation of those historical trees is verified, but the r18 closure self-pin is false. No r18-specific test recomputes the r18 tree pin; `intent_audit_v1.validate_mirror_sync` only recomputes r14/r16/r17, and `test_req_137_positive` only compares r18's r14 field with the root copy.

### B-02 — r18 sources and bundle metadata drift
`AMBP/r18/sources.json` and `AMBP/r18/bundle/bundle.json` disagree on two identity fields:
- `sources.json.target_ref = refs/heads/ambp-r17-20261225` vs `bundle.json.target_ref = refs/heads/ambp-r17-impl-20261225` (the actual checkout branch is `ambp-r17-impl-20261225`).
- `sources.json.scope_ref = scope:aes-fullstack-r17-audit-remediated-construction` vs `bundle.json.scope_ref = scope:aes-fullstack-r18-construction-closure`.
The PA compiler validates the bundle's internal hashes and six members (`ok=true`), but it does not enforce `bundle` vs `sources` metadata parity. r18's copied validator is byte-identical to r17's and does not validate r18 metadata.

### B-03 — 26-CR closure amendment does not satisfy declared owner-repo canonical module/test-node binding
Checking each `CR-R16-*` row of `AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv` against the declared `owner_repo` worktree:
- **18 of 26 rows** cite at least one `canonical_module` that does not exist in the declared owner repo: `CR-R16-02, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 20, 21, 23, 24, 26`.
- **8 of 26 rows** declare a child repo (`AES-PA-ASES` or `AES-CKRS`) as `owner_repo` while their `test_node` is an AES-only `v1/tests/...` path not present in that child repo: `CR-R16-01, 03, 04, 17, 18, 19, 22, 25`.
- The content mapping is also misaligned in multiple rows. E.g. `CR-R16-02` (REQ-AES-132 `child_runtime`) cites `src/pa_ases/__init__.py` instead of AES `src/aes/child_runtime.py`; `CR-R16-08` (REQ-AES-138 binding/cache) cites CKRS `knowledge_v1.py`; `CR-R16-14` (REQ-AES-144 governance/ADR) cites PA `sbb_v1.py`; `CR-R16-15` (REQ-AES-145 release gate) cites CKRS `knowledge_v1.py`.
The positive test `test_req_136_positive.py` masks the ownership defect by accepting a path existing in any of AES/PA/CKRS/owner_repo rather than enforcing the row's declared owner repo; `CR-CLOSURE-RECEIPTS.json` only lists CR IDs and provides no per-row module/test digest receipts.

### B-04 — Installed-only E2E acceptance is simulated from workspace source copies, not installed release artifacts
`v1/tests/intent_fidelity_e2e_support.py::prepare_installed_root` copies live `ROOT/src/aes`, `AES-PA-ASES/src/pa_ases`, and a CKRS `plugin-dist` subtree directly into a temp directory; the comment states it is “simulating a freshly built artifact.” It does not unpack or install `release/aes-1.1.0-plugin.zip`, the PA 0.6.0/0.5.0 ZIPs, or CKRS 0.8.0 ZIP. `scripts/r16_installed_only_e2e.py` similarly copies `plugin-dist` and then overlays the live `ROOT/src/aes` (“Keep runtime copies current ... if plugin-dist lags src”). Therefore AC-AES-253..255 and AC-AES-298..300 / REQ-AES-139 and REQ-AES-154 claims of clean-HOME installed-artifact round-trip are not supported by an actual artifact-install test; the stored evidence summary is from the simulated tree.

### B-05 — Current evidence/r18 delivery evidence is stale or self-contradictory
- `evidence/r18/delivery/release-gate.json` records `ok=false`, `decision=BLOCK`, errors `DIRTY_WIP:AES`, `DIRTY_WIP:AES-CKRS`, `DIRTY_WIP:AES-PA-ASES`; a live read-only rerun now returns `ok=true`, `decision=HOLD_NO_RELEASE`. The committed receipt does not represent the candidate state.
- `evidence/r18/final-acceptance/summary.json` is `{"kind":"AES_R18_FINAL_ACCEPTANCE_PENDING_FINAL_COMMIT","ok":false}`.
- `evidence/r18/delivery/lkg.json` and `reinstall-readback.json` bind `candidate_sha256=b9157acec7b25c1bcda4665c012e35d21fb4e037ed43a8d4d4101997d140617c` and `candidate_bytes=4400475`, while actual `release/aes-1.1.0-plugin.zip` and `core/release-pin.json` are `6d106ba7372e74351fdffe9de09a3ae00dd35c59903efb63fcd502fee9e37c3d` / `4403876`.
- `plugin-dist/aes/runtime/core/release-pin.json` (inside the actual ZIP) pins yet another stale ZIP hash `ecec507c…` / `4400991` bytes, so the packaged artifact contains a release pin that does not match the enclosing ZIP.
This is a material identity/evidence contradiction even though the claim ceiling itself says `TEST_ENV_ONLY` / `HOLD_NO_RELEASE`.

### B-06 — Current r18 closure package still contains contradictory PLANNED status claims
- `AMBP/r18/openspec/changes/build-aes/specs/aes/spec.md:5`: “r15/r16 product AC remain PLANNED_FOR_CONSTRUCTION; only 9 r17 audit AC are blueprint-tested.”
- `AMBP/r18/blueprint/03-architecture-contracts.md:53` and `AMBP/r18/bundle/packs/03-architecture-contracts.md:53`: “r15/r16 新 78 AC 全 PLANNED_FOR_CONSTRUCTION”.
- `AMBP/r18/blueprint/02-domain-requirements.md` and its bundle pack still define `PLANNED_FOR_CONSTRUCTION` as the required status for those ACs.
Meanwhile `AMBP/r18/acceptance/cases.tsv` marks all 78 AC-AES-229..306 `PASS_TESTED`, and README/GOAL state they are closed. Contradictory live status text in the current r18 blueprint, bundle and OpenSpec violates the closure's own status-honesty requirement.

### B-07 — PA intent-anchor trust gate and append-only ledger requirements are not fully implemented
`src/pa_ases/intent_anchor_v1.py::validate_anchor` accepts `trusted_pins=None`, and `oirp_v1.ingest_sources` passes pins only when a caller supplies a trusted-evidence dict. A direct test with a fabricated anchor having `role=explicit`, `speaker=Owner`, `authority=OWNER_EXPLICIT`, locator/session/turn, and self-computed quote SHA but no `source_kind=VERIFIED_OWNER_TURN`, no `timestamp_utc`, no external evidence path/SHA, and no trusted pin returned `validate_anchor` `ok=true`; `oirp_v1.ingest_sources` returned `ok=true` and `owner_explicit_count=1`. The modules also contain no append-only persistence implementation (no journal/DB/file store; they only return JSON and CLI `--out` writes output). This falls short of REQ-AES-147 / AC-AES-277..278 (“every OWNER_EXPLICIT anchor must bind a host/config trusted pin and append-only immutable ledger”). The r18 tests only exercise the trusted-pin rejection paths when a non-matching pin is explicitly supplied and do not test the no-pin production CLI path.

## 5. Advisory Findings

- **A-01 — r17 validator command in r18 docs exits non-zero:** `AMBP/r18/IMPLEMENTATION-ENTRY.md` and root/README verification guidance reference running `AMBP/r17/validation/validate_r17.py --root .`. Running it now exits 1 with 78 `PLANNED_TEST_ALREADY_EXISTS` errors because r18 tests exist. This is expected by `test_ambp_r17_validation.py` as historical supersession, but should be documented so it is not mistaken for a passing verification command; `AMBP/r18/validation/validate_r17.py` is an unchanged copy of the r17 validator and does not validate r18 metadata.
- **A-02 — r18 full_scope files are copies of r17:** `AMBP/r18/full_scope/scope.json` and `oracle-lock.json` remain byte-identical in digest semantics to r17 (`scope_revision=17`, source manifest `AMBP/r17/evidence/R17-SOURCE-MANIFEST.json`, scope digest `859250bf…`, oracle digest `60fc86ea…`). This may be intentional inherited universe reuse, but r18 closure should explicitly state that the r18 full-scope contract is the pinned r17 contract rather than presenting it as a new r18 scope binding.
- **A-03 — AES lock lineage fields are stale/ambiguous:** `core/AES.lock.json` has `components.AES.ambp_revision` = r18 but `ambp_bundle_digest` = `4e0ae298…` (r14 baseline bundle digest), not r18 bundle `cc744c10…`; `AMBP/r18/sources.json` `base_ref`/`lineage.parent_revision` still point to r16 (`b4a59d9a…` / `2026.12.24-r16-...`) despite `closure_of: AMBP/r17`. If these fields denote lineage ancestors rather than current bindings, rename/annotate them; otherwise update them.
- **A-04 — CKRS test-order side effect and environment limitations:** the full CKRS run can leave `__pycache__` under `plugin-dist/ckrs/scripts/ckrs_runtime`, causing c09's cleanliness assertion to fail until cleanup; isolated c09 passed 4/4 after cleanup. `test_c02` needs junction creation privilege or `CKRS_REPARSE_FIXTURE`. These are test/environment issues, not product implementation defects, but should be recorded when claiming full-suite status.
- **A-05 — Shallow audit acceptance nodes:** many of the 78 AC audit nodes in `test_ambp_r16_final_audit.py` are existence/readback checks only (e.g., REQ-147/148/149/155 audit functions mostly assert module file existence; REQ-139/154 read stored summary files). Positive/negative nodes cover some behavior, but the audit nodes alone would not detect the B-03/B-04/B-07 gaps.

## 6. Axis Verdicts

| Axis | Status | Basis |
|---|---|---|
| `identity_and_digests` | **FAIL** | Bound subject/plan/oracle match, but r18 self-tree pin mismatches actual r18 tree; stale embedded delivery/release pins. |
| `full_scope` | **PASS** | r18 sources/cases preserve 159 REQ / 238 DAG / 315 AC, 159 trace rows, and r17 scope/oracle seals; no shrink found. |
| `intent_fidelity` | **FAIL** | PA trusted-pin enforcement and append-only ledger persistence gaps; installed E2E is simulated. |
| `owner_boundaries` | **FAIL** | 18/26 CR amendment rows cite canonical modules absent from declared owner_repo; 8/26 test nodes are outside declared child owner repos; many mappings are semantically wrong. |
| `tests_and_evidence` | **FAIL** | Delivery receipts contradict current candidate/ZIP; r18 package contains stale PLANNED text; installed-only E2E does not install artifacts. |
| `status_honesty` | **FAIL** | Current r18 docs/bundle contradict PASS_TESTED closure with PLANNED claims; final-acceptance summary remains ok=false; committed release-gate receipt says BLOCK while current gate says HOLD_NO_RELEASE. |

## 7. Disposition

**REJECT** — do not treat AMBP r18 as a verified construction closure until the r18 self-tree pin, source/bundle metadata parity, 26-CR owner-repo canonical mappings, installed-artifact E2E evidence, stale delivery receipts and contradictory PLANNED text are corrected/re-sealed, and PA trusted-pin/append-only ledger enforcement is implemented and negatively tested. Claim ceiling remains `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `HOLD_NO_RELEASE`.
