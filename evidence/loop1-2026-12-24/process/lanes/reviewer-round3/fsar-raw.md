# Fresh Independent FSAR Review (Round 3) — AES v1.0.0 loop1

**Reviewer context:** `fresh-fsar-loop1-round3-2026-12-24`  
**Maker context:** `main-aes-v1`  
**Subject:** `C:\Projects\Agent_Workspace\AES_Workspace\AES` working tree (pre-commit), build `loop1-20261224`  
**AMBP:** revision `2026.12.23-r14`, scope/plan revision 13  
**Mode:** fresh independent, read-only FSAR; no authoring, repair, or participation in Rounds 1 or 2. Only this lane's `fsar-raw.md` and `reviewer-output.json` were written.  
**Verdict:** **REJECT — 2 blocking findings, 1 advisory finding** (`FSAR-R3-B01`, `FSAR-R3-B02`, `FSAR-R3-A01`).

## 1. Frozen identity and independent integrity reconciliation

I recomputed the subject digest by two independent paths: `aes.full_scope._subject_from_root` and a separate `git ls-files -co --exclude-standard` traversal using the same exclusions. Both returned the expected digest. I did not treat any stale receipt as current evidence.

| Item | Expected | Independent observation | Result |
|---|---|---|---|
| `subject_digest` | `ee998429369587f4f9b646fcef025201ddede71100906334a85f69126cbdfb8a` (338 files) | same, 338 files, both digest paths | PASS |
| plan digest / SHA-256 `AMBP/sources.json` | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | PASS |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | same; stored `contract_digest` matched | PASS |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same; stored `contract_digest` matched | PASS |
| AMBP bundle digest | `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b` | same; AES and PA verifiers agree, 6 members, `scope_state=OPEN` | PASS |
| AMBP content digest | `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c` | same | PASS |
| AES loop1 release ZIP | `94116842e5b409cc1fd42503ad9e2f48d220ce6990dbf5342f020acfa7d946fe`, 834030 bytes, 151 members | same; 151/151 byte-identical to `plugin-dist/aes` | PASS |

- `AMBP/sources.json` revision is `2026.12.23-r14`; 130 requirements, 208 DAG tasks, 228 acceptance cases, 130 trace rows; no duplicate DAG task IDs in the current file.
- `full_scope_spec.json` (root and packaged copy) now records `source_manifest_sha256=4b83a343...` and revision 13.
- Zero `__pycache__` directories and zero `.pyc` files were present under `AES/` after all probes and tests.
- `AES` is intentionally dirty pre-commit (the loop1 delivery working tree); `AES-CKRS` and `AES-PA-ASES` worktrees were clean after every probe.
- No credential file was opened, copied, or printed. The push-time CLI `scripts/secret_scan.py` was not executed because it reads the external credential path; its patterns/helpers were inspected in memory and the repository scanners were run without touching that path.

## 2. Pre-finalization ordering (explicitly not current)

Consistent with the required ordering, I treated the following as stale by design and did not use them for acceptance: `evidence/v1/review/*`, `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`, `evidence/v1/audits/final-gate.json`, `DELIVERY-MANIFEST.json`, `evidence/v1/delivery/manifest-verify.json`, and the workspace `trust-store/r14-anchor.json`.

Read-only `v1_audit.final_gate(AES)` correctly returned `FAIL_CLOSED` with only stale-review errors (`REVIEW_SUBJECT_MISMATCH`, `REVIEW_PLAN_MISMATCH`, `REVIEW_ORACLE_MISMATCH`, `REVIEW_RECEIPT_INVALID:REVIEW_SUBJECT_MISMATCH`). Read-only `aes loop status` also failed closed on the stale anchor; this is expected before Main runs the sealed full-scope ledger and rebuilding finalization artifacts.

Current-subject artifacts independently checked:

- All 13 `v1_audit.audit_*` functions returned `PASS` on the current root; `evidence/v1/audits/summary.json` is bound to the current subject/plan/oracle, its `summary_digest` verifies, and all 13 receipt digests/bindings verify.
- `evidence/v1/checker-negative-tests.json` verifies, is bound to the current binding, and records all 8 cases (`baseline_pass`, `blocking_audit`, `missing_audit`, `reject_review`, `self_review`, `stale_binding`, `unsealed_review`, `wrong_profile`).
- `evidence/v1/security/secret-scan.json` is current with `ok=true`, `findings_count=0`, `exact_token_check=CHECKED`.
- Current install/LKG receipts report `ok=true` with `claim_ceiling=TEST_ENV_ONLY`; final installed tree matches the loop1 ZIP/dist (151/151), LKG tree matches the historical 0.11.0 ZIP (83/83), and rollback/reinstall readbacks are recorded.

## 3. Round-1 and Round-2 re-tests

### 3.1 Round-1 B01 (grant/lease expiry deadlock) — FIXED

Independent SQLite probe reproduced the intermediate window directly:

```text
window_ticket_exp=1010.0 grant_exp=1006.0 deny=DENY reasons=['GRANT_EXPIRED','LEASE_INVALID_OR_EXPIRED']
reissued=True waiting=None different=True
old_states=('EXPIRED','EXPIRED','RELEASED')
second_issue_waiting=True ticket_none=True
```

I also recorded a raw-verified result before expiry and merged after the grant expired: `verify_grant` returned `DENY` with `GRANT_EXPIRED`/`LEASE_INVALID_OR_EXPIRED`, while `merge` returned `ok=True`, `status=MERGED`, and final states were `('MERGED','CONSUMED','RELEASED')`. This confirms the intermediate-window reissue and merge exit are both closed.

### 3.2 Round-1 B02 / Round-2 A03 (CKRS archive pin) — FIXED

- Live `binding_v1.build_version_matrix(AES, workspace)` plus `verify_version_matrix(..., require_release_zip=True)` returned `errors=[]`.
- Live CKRS archive SHA is `bad94f3e...`, bytes 267144; raw/LF tree pins match `266f35a8...` and `4d208cb9...`.
- A temporary CKRS archive with a modified `README.md` produced `['LOCK_MISMATCH:CKRS_ARCHIVE_SHA256','LOCK_MISMATCH:CKRS_ARCHIVE_BYTES']`.
- Missing `plugin_archive_sha256`, missing `plugin_archive_bytes`, and boolean `plugin_archive_bytes` produce `LOCK_MISSING` errors; the previous conditional byte check is closed.
- `aes doctor --ckrs-root ...\AES-CKRS\plugin-dist\ckrs` returned `ok=true`, CKRS live binding `VERIFIED_READBACK`, and `v1_live_bindings` PASS with `errors=[]`.

### 3.3 Round-2 B01 (ownership scope normalization) — exact probes fixed; equivalent bypass remains

`validate_v1_write_scopes` now returns errors for all Round-2 examples:

```text
T198 'v1/tests/' -> 4 errors including NON_CANONICAL, TOO_BROAD, DIRECTORY_NOT_ALLOWED, V1_TEST_SCOPE_MISSING
T150 'AES-CKRS/.../ckrs_runtime/;v1/tests/' -> 7 errors
T162 'AES-PA-ASES/src/pa_ases/;v1/tests/' -> 7 errors
T186 'src/aes/;v1/tests/' -> 7 errors
T138 './AMBP;v1/tests/' -> 7 errors
T138 'v1/tests\\test_req_107_positive.py' -> NON_CANONICAL
```

The current DAG returns `[]` from `validate_v1_write_scopes`, and all current T138–T208 tokens resolve to existing files/directories (71 v1 tasks, 659 tokens, 151 unique paths). However, duplicate task rows and malformed task IDs are skipped before validation (see `FSAR-R3-B01`). A direct probe with two `T150` rows, a broad first row `AES-CKRS;v1/tests`, and the valid current row second returned `validator_errors=[]`; an end-to-end temp-root probe with the same duplicate inserted into all DAG mirrors and `sources.json` returned `audit_single_owner=PASS ok=True blocking=[]`. The R2-B01 path examples are cured, but the validator still accepts an unvalidated broad row through row-collapse.

Additionally, Windows trailing-dot file aliases are accepted (see advisory `FSAR-R3-A01`).

### 3.4 Round-2 B02 (empty ownership map) — exact empty map fixed; partial-map fail-open remains

Writing `{}` into a temp root now returns `FAIL_CLOSED` with `OWNERSHIP_ENFORCEMENT_EMPTY` plus the expected kind/owner/module errors (9 blocking findings); the old silent PASS is gone. A valid ownership map in the same temp root returns `PASS` (baseline).

However, the ownership block still treats optional/missing sections as empty loops. Removing or emptying `aes_adapters`, `capability_owners`, or `child_domain_crs` returned `PASS`, and `owners.AES={}` returned `PASS`. A concrete violation probe injected `class KnowledgeStore` into the temp `src/aes/knowledge_v1.py` and set `aes_adapters={}`: `audit_single_owner` returned `PASS ok=True blocking=[]`; restoring the intact map made the same tampered adapter return `FAIL_CLOSED` with `OWNERSHIP_ADAPTER_HAS_DOMAIN_IMPLEMENTATION:knowledge_v1:class KnowledgeStore`. This is a residual fail-open equivalent to the R2-B02 class (see `FSAR-R3-B02`). JSON `null`, lists, and strings also raise `AttributeError` in direct calls rather than a structured receipt; run_audits wraps those as `FAIL_CLOSED`, so that is not counted separately, but mandatory schema validation is missing.

### 3.5 Prior advisory fixes

- `FSAR-R2-A01`: fixed. `security_v1.scan_text` and `scripts/secret_scan.py` use `finditer` for all matches per line and only suppress values with a leading delimiter-separated fixture marker. Probes returned findings for a comment-only marker, a fixture first assignment plus a second real assignment, and a substring marker (`notEXAMPLEsecret`); leading `SYNTHETIC-`/`FIXTURE_` fixture values remained suppressed.
- `FSAR-R2-A02`: fixed. Both `AMBP/full_scope_spec.json` and `plugin-dist/aes/runtime/AMBP/full_scope_spec.json` carry the current sources hash and revision 13.
- `FSAR-R2-A03`: fixed. CKRS byte-length pin is mandatory and rejects missing/non-int/boolean values as above.

## 4. Blocking findings

### FSAR-R3-B01 — Duplicate DAG rows collapse before scope validation, allowing an unvalidated broad write scope

**Severity:** Blocking  
**Locator:** `AES/src/aes/v1_audit.py:365-435` (`by_id = {r.get("task_id"): r for r in rows}` and ID skips), `AES/src/aes/v1_audit.py:500-530` (DAG validation)  
**Detail:** `validate_v1_write_scopes` iterates `by_id`, so when a task ID occurs more than once, only the last row is validated. The root/bundle/r14/sources mirror comparison also uses dict comprehensions keyed by task ID. Inserting a malicious duplicate `T150` row with `write_scope='AES-CKRS;v1/tests'` before the valid current row, in all mirrors and in `sources.json#dag`, produced zero validator errors and `audit_single_owner` `PASS` with no blocking findings. Rows with malformed task IDs are likewise skipped by the `T...`/numeric filter. This leaves a broad directory scope authorized in the canonical DAG while the ownership audit reports no error, defeating the claimed “every v1 task write-scope token is validated” fail-closed property.

### FSAR-R3-B02 — Non-empty ownership map can omit mandatory enforcement sections and disable adapter/capability/CR checks

**Severity:** Blocking  
**Locator:** `AES/src/aes/v1_audit.py:464-542` (`audit_single_owner`)  
**Detail:** After the empty-map repair, the ownership block runs for a non-empty dict, but each enforcement section is read as `ownership_map.get("...") or {}` and checked only if populated. A non-empty map with a missing or empty `aes_adapters`, `capability_owners`, or `child_domain_crs` section returns `PASS`; `owners.AES={}` also returns `PASS`. In an independent temp-root reproduction, an AES adapter containing `class KnowledgeStore` passed when `aes_adapters` was set to `{}`, while the same tampered adapter failed when the intact map was restored. This allows removal of the map section that would detect a forbidden AES domain implementation or missing child-CR evidence while preserving a non-empty valid-looking ownership map. Mandatory schema/section presence, non-empty requirements, owner fields, and consistent map shape are not enforced.

## 5. Advisory finding

### FSAR-R3-A01 — Windows trailing-dot file aliases bypass the canonical token check, though they remain narrow file aliases

**Locator:** `AES/src/aes/v1_audit.py:390-419`  
**Detail:** On Windows, paths ending in `.` resolve to the underlying file for `Path.exists()`/`is_file()`, while `posixpath.normpath` leaves the dot. The canonical rule (`norm == raw`) therefore accepts these non-canonical tokens:

```text
T198 'v1/tests/test_req_107_positive.py.' -> []
T186 'src/aes/v1_audit.py.;v1/tests/test_req_107_positive.py' -> []
```

No directory/broad scope was found through this alias; `_scope_path_is_dir` still rejects directory aliases. It is counted as advisory because it accepts a non-POSIX alias but does not expand the authorized file set. The canonical check should compare resolved Windows paths and/or reject trailing dots/spaces per segment.

## 6. Loop1 state machine, gates, and runtime checks

- PA `execution.read_dag` topological ordering, empty/unknown/cycle rejection, and state-machine expiry/merge/reissue behavior were covered by the permitted tests and independent probe above.
- `MISSION ACCEPTED` releases active grants/leases/tickets, revise releases leases and marks grants/tickets `REISSUE_REQUIRED`, effect scope/attempt/round validation rejects mismatches, and scope set canonicalization is covered by `v1/tests/test_state_machine_scope_lease_deadlock.py` (8 tests passed).
- `final_gate` verifies all audit receipt digests/bindings, summary digest, checker-negative receipt/binding, reviewer receipt seal, profile, and independence; `v1/tests/test_req_130_negative.py` passed. Live `final_gate` failed closed only on stale pre-finalization review bindings.
- Bundle gate rejects HOLD, missing content digest, missing required discovery payload, and accepts only re-sealed OPEN bundles (`tests/test_bundle_gate_fail_closed.py` passed). RoundGuard tests passed, including legacy-terminal and activation binding failures.
- `child_runtime` independently resolved an installed-only extraction under a clean temp home with no workspace sibling on `PYTHONPATH`/cwd inside the workspace. All six AES adapters and `assure_v1` loaded from `home\.codex\plugins\cache\...`; zero loaded module paths pointed into `C:\Projects\Agent_Workspace\AES_Workspace`. The six AES adapters are 521–527 bytes, 14-line thin loaders.
- Installed-only probe used the AES loop1 ZIP extracted outside the workspace, with CKRS/PA plugin-dist copied as pinned version trees; no credential or external cache was modified.

## 7. AMBP, governance, mirror, and evidence checks

- AMBP bundle verified by both `aes.paases_bridge.verify_bundle` and `pa_ases.compiler_v1.validate_bundle_v1`: 6 members, `scope_state=OPEN`, bundle/content digests as expected.
- Root/r14 overlap: 33 common files byte-identical, 0 differences; `dag.tsv`, `bundle/dag.tsv`, `r14/dag.tsv`, and `sources.json#dag` agree (current no-duplicate data). Ownership JSON and WORKSTREAMS-EVIDENCE copies in root, r14, and plugin-dist are byte-identical.
- WORKSTREAMS-EVIDENCE: 89 rows matching 89 WORKSTREAMS IDs, all `IMPLEMENTED_LOCAL_TESTED`, all referenced test files/functions and evidence paths exist; no missing rows.
- CR register: 20 rows, all `CLOSED_V1_LOCAL_TESTED`; `CR-CLOSURE.json` has 20 entries and `ALL_20_CR_CLOSED_LOCAL_TESTED`. Child-domain CRs (CR-V1-07/08/09/10/11/12/15) cite existing child canonical files/tests in addition to AES adapters.
- All 13 audits pass on the current tree, including `single-owner` (`ownership_enforcement_digest=b6958698...`, `capability_placements=20`) and `blocker-linkage`. This validates the current clean data, not the tamper-resistance defects above.
- Current root `AMBP/sources.json`: 130/130 requirements traceable, 208 DAG tasks, 228 AC rows, no unresolved evidence refs.

## 8. Child identities, packaging, and release identity

| Artifact / identity | Independent observation | Result |
|---|---|---|
| AES loop1 ZIP | `94116842...`, 834030 B, 151 members, 151/151 identical to `plugin-dist/aes` | PASS |
| GPT `SHA256SUMS.txt` | 5 entries; all 5 files exist and hashes match (AES/CKRS/PA compiler/PA FDE/README) | PASS |
| CKRS HEAD / tree | `426ca61ab1258d45b0c65bbc0167d47887e9972b` / `f96736a019701df39037f569ab0902a97f342eec` | PASS |
| CKRS tag / worktree | `v0.7.0-loop1-20261224`; clean | PASS |
| CKRS raw / LF tree | `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b` / `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb` | PASS |
| CKRS ZIP | `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267144 B, 58 members; normalized bytes match 58/58 included plugin-dist files | PASS |
| PA HEAD / tree | `da459e56521005cfeb932fa2b881402e6799a4a2` / `c9cb77c281519719f88f60124200d8d8df161c64` | PASS |
| PA tags / worktree | both loop1 tags present; clean | PASS |
| PA compiler ZIP | `dbd3ae6dc02b7b6d8f36c79f5eab37890e53fa57657a93b96db6b8d2bb6edb89`, 147563 B, 53 members, 44 Python members, 0 byte mismatches to dist | PASS |
| PA FDE ZIP | `900a0788f1ac8b72cce87dab5f2421b544cc18e42dce0fd0fab19c612481dd3c`, 149091 B, 55 members, 44 Python members, 0 byte mismatches to dist | PASS |
| PA runtime digest | `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c` in source and both packaged runtimes | PASS |
| AES doctor | `ok=true`; profile, AMBP bundle, CKRS live binding, and v1 live bindings PASS | PASS |

## 9. Secret scan and docs/claim ceiling

- Independent `security_v1.scan_files` scans (no credential file access):

```text
AES:        ok=True files_scanned=1718 zip_members_scanned=1463 skipped=6 findings=0
AES-CKRS:   ok=True files_scanned=1774 zip_members_scanned=532  skipped=0 findings=0
AES-PA-ASES:ok=True files_scanned=514  zip_members_scanned=162  skipped=0 findings=0
loop top:   5 files, findings=0
```

- Prior R2-A01 edge cases were re-probed and fixed in both scanner implementations; current scan receipt remains 0 findings.
- README, AGENTS, HANDOFF, CLOSEOUT, RELEASE-v1.0.0, AMBP, and packaged docs consistently state `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, and CEE `DESCRIPTIVE_ONLY`. No J5, external-evaluation, host-attestation, or production PASS overclaim was found. External evaluation/J5/license remain explicitly non-blocking optional boundaries.
- Claim ceiling for this review remains **`TEST_ENV_ONLY`**, **`host_authenticity_verified=false`**.

## 10. Permitted tests and command output

Environment for all runs: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, per-repo `PYTHONPATH`, `python -B -m pytest -q -p no:cacheprovider --basetemp=...` (AES/PA/CKRS runs used `-o addopts=''` to display the final summary). Scratch basetemps were created under `AES_Workspace\tmp\fsarr3-*` and removed; a first attempt using `C:\tmp` failed at basetemp creation with a sandbox `PermissionError` before any test ran.

- **AES (66 tests):**
  `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_positive.py`, `v1/tests/test_req_107_negative.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_117_positive.py`, `v1/tests/test_req_117_negative.py`, `v1/tests/test_req_130_negative.py`, `v1/tests/test_inner_chain_runtime_resolution.py` → **66 passed in 15.97s**.
- **AES-PA-ASES (10 tests):** `tests/test_execution_dag_toposort.py`, `tests/test_v1_cli_consumption.py`, `tests/test_v1_ownership_modules.py` → **10 passed in 0.61s**.
- **AES-CKRS (3 tests):** `plugin-dist/ckrs/tests/test_knowledge_cli.py`, `plugin-dist/ckrs/tests/test_knowledge_v1.py` → **3 passed in 1.06s**.
- Total permitted tests: **79 passed**. `v1/tests/test_req_130_positive.py` and writer tests were not run, as required.
- Other key commands/read-only probes: digest/identity script (`full_scope._subject_from_root`, `git ls-files`, SHA-256/zip comparisons), `binding_v1.build_version_matrix` + tampered archive probe, B01 SQLite merge/reissue probe, installed-only extracted-plugin probe, `v1_audit` 13 audit calls + `final_gate`, `aes doctor --ckrs-root ...\plugin-dist\ckrs`, `aes loop status`, and `security_v1.scan_files`.

## 11. Final verdict

**REJECT.** The exact Round-2 normalization probes, exact empty-ownership-map regression, Round-1 B01/B02, Round-2 A01/A02/A03, and all current data/package identities pass. However, two real fail-open bypasses remain in the ownership enforcement code:

1. Duplicate/variant DAG task rows collapse before `validate_v1_write_scopes`, allowing an unvalidated broad write scope to remain in the canonical DAG while `audit_single_owner` returns PASS.
2. A non-empty ownership map can omit or empty mandatory `aes_adapters`/`capability_owners`/`child_domain_crs` sections, disabling those checks while `audit_single_owner` returns PASS; an AES adapter with duplicated domain implementation passes under `aes_adapters={}`.

Because these are blocking defects in the claimed strict ownership fail-closed audit, Main must not treat this review as ACCEPT and must not finalize the sealed full-scope ledger/acceptance from it.

**Claim ceiling:** `TEST_ENV_ONLY`  
**host_authenticity_verified:** `false`  
**Independence:** fresh local read-only FSAR, not host-attested  
**Terminal state:** not written by reviewer
