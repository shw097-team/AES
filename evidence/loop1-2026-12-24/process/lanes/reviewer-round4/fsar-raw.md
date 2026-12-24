# Fresh Independent FSAR Review (Round 4) — AES v1.0.0 loop1

**Reviewer context:** `fresh-fsar-loop1-round4-2026-12-24`  
**Maker context:** `main-aes-v1`  
**Subject:** `C:\Projects\Agent_Workspace\AES_Workspace\AES` working tree (pre-commit), build `loop1-20261224`  
**AMBP:** revision `2026.12.23-r14`, scope/plan revision 13  
**Mode:** fresh independent, read-only FSAR; no authoring, repair, or participation in Rounds 1–3. Only this lane's `fsar-raw.md` and `reviewer-output.json` were written. Temporary probe directories under `AES_Workspace\tmp\fsarr4` were created for read-only copies and removed.  
**Verdict:** **ACCEPT — 0 blocking findings, 4 advisory findings** (`FSAR-R4-A01` … `FSAR-R4-A04`).

## 1. Frozen identity and independent integrity reconciliation

All digests below were recomputed independently (an `os.walk`/SHA-256 implementation plus the AES `full_scope._subject_from_root` path; SHA-256 for files; zipfile inspection for ZIPs). No stale receipt was treated as current evidence.

| Item | Expected | Independent observation | Result |
|---|---|---|---|
| `subject_digest` | `7ce756db9f3536f185a4abf63b25484f6393fdfc5ca96ca2f1401ba8165c8ad3` (338 files) | same, 338 files, both digest paths | PASS |
| plan digest / SHA-256 `AMBP/sources.json` | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | PASS |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | same; stored `contract_digest` matches | PASS |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same; stored `contract_digest` matches | PASS |
| AMBP bundle digest | `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b` | same; AES and PA verifiers agree, 6 members, `scope_state=OPEN` | PASS |
| AMBP content digest | `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c` | same | PASS |
| AES loop1 release ZIP | `9ad45293dcb8425dce201ffb1b64cc6e248a9b7a3430cde7791703e79c400cab`, 835396 bytes, 151 members | same; 151/151 payloads byte-identical to `plugin-dist/aes` (ZIP prefix `aes/`) | PASS |
| GPT `SHA256SUMS.txt` | 5 entries | 5/5 files exist and hashes match | PASS |

- `AMBP/sources.json`: revision `2026.12.23-r14`, 130 requirements, 208 DAG rows, 228 acceptance cases, 130 trace rows. Root, bundle, r14, and `sources.json#dag` match across **all four columns** (`task_id`, `depends_on`, `write_scope`, `expected`) — 208/208 each.
- Zero `__pycache__` directories and zero `.pyc` files under `AES/` after all probes and tests. Final recomputation returned `7ce756db...` / 338 files unchanged.
- `AES` is intentionally dirty pre-commit (175 status lines); `AES-CKRS` and `AES-PA-ASES` worktrees were clean (0 dirty lines) before and after every probe.
- No credential file was opened, copied, hashed, or printed. The push-time `scripts/secret_scan.py` was not executed because it reads the external credential path; its source patterns/helpers were inspected and its stored receipt was read. The repository scanner `security_v1.scan_files` was run independently.

## 2. Pre-finalization ordering (explicitly not current)

These artifacts are stale by design and were not used for acceptance:

- `evidence/v1/review/review.json` and `fsar-raw.md`: previous review receipt bound to old subject `7c9d74d5...` / plan `4c43ee63...` / oracle `45ddf0b7...`.
- `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`: same old `7c9d74d5...` binding.
- `evidence/v1/audits/final-gate.json`: stored PASS from the previous subject.
- `DELIVERY-MANIFEST.json`, `evidence/v1/delivery/manifest-verify.json`: previous-subject values.
- Workspace `trust-store/r14-anchor.json`: present (`AES_EXTERNAL_TRUST_ANCHOR`); read-only `aes loop status` correctly failed closed on it (exit 1) with `FSOC:ANCHOR:*_MISMATCH` and `FSOC:SUBJECT_TREE_DIGEST_MISMATCH`.

Read-only `v1_audit.final_gate(AES)` returned `FAIL_CLOSED` with only stale-review errors:
`REVIEW_SUBJECT_MISMATCH`, `REVIEW_PLAN_MISMATCH`, `REVIEW_ORACLE_MISMATCH`, `REVIEW_RECEIPT_INVALID:REVIEW_SUBJECT_MISMATCH`.

Current-subject artifacts independently checked:

- All 13 live `v1_audit.AUDIT_FUNCTIONS[...](AES)` calls returned `ok=True, status=PASS, blocking=[]` on the current root.
- All 13 stored `evidence/v1/audits/*.json` receipts have `ok=True`, valid `receipt_digest`, and current binding `7ce756db.../4b83a343.../5acaa1a9...`; `summary.json` has `ok=True`, valid `summary_digest`, current binding.
- `evidence/v1/checker-negative-tests.json` verifies, is bound to the current binding, and records all 8 cases: `baseline_pass` ok, and `blocking_audit`, `missing_audit`, `reject_review`, `self_review`, `stale_binding`, `unsealed_review`, `wrong_profile` all rejected.
- `evidence/v1/security/secret-scan.json`: `ok=true`, `findings_count=0`, `exact_token_check=CHECKED`, `files_scanned=3158`, `zip_members_scanned=1463`.
- `evidence/v1/delivery/install-readback.json`: `ok=true`, initial/final 1.0.0 (`files_verified=151`) and rollback 0.11.0 (`files_verified=83`), all `TEST_ENV_ONLY`. Current `installed/aes` tree is 151/151 byte-identical to the loop1 ZIP; `installed.lkg/aes` is 83/83 byte-identical to `aes-0.11.0-plugin.zip`; `installed-only-smoke.json` exit 0.

## 3. Round-3 findings re-test

### 3.1 FSAR-R3-B01 (duplicate/malformed DAG rows) — FIXED

Independent direct validator probes (current root, actual rows, in-memory modifications):

```text
current DAG: rows 208, dups [], malformed [], validate_v1_write_scopes -> []
dup_broad_first (broad AES-CKRS;v1/tests + valid T150) -> 7 errors
  [TOO_BROAD:T150:AES-CKRS, DIRECTORY_NOT_ALLOWED:T150:AES-CKRS,
   TOO_BROAD:T150:v1/tests, DIRECTORY_NOT_ALLOWED:T150:v1/tests,
   V1_TEST_SCOPE_MISSING:T150, CHILD_CANONICAL_SCOPE_MISSING:T150:AES-CKRS,
   OWNERSHIP_DAG_DUPLICATE_TASK:T150]
dup_broad_second -> 7 errors (same set + duplicate)
dup_identical_T150 -> 1 error [OWNERSHIP_DAG_DUPLICATE_TASK:T150]
dup_valid_plus_extra_v1_test -> 4 errors incl. DUPLICATE_TASK + TOO_BROAD
malformed ids T15x / X150 / 150 / T / '' / None / 'T-150' / 'T150 ' / 'T150\n'
  -> each 1 error [OWNERSHIP_DAG_TASK_ID_INVALID:...]
non-dict row -> 1 error [OWNERSHIP_DAG_ROW_INVALID]
```

Independent end-to-end temp-root copy (AES tree + required siblings; baseline audit `PASS`):

```text
baseline copied root                         -> ok=True  PASS        blocking=0
duplicate broad row in all 3 dag files + sources.dag -> ok=False FAIL_CLOSED blocking=7
  (includes OWNERSHIP_DAG_DUPLICATE_TASK:T150 + TOO_BROAD/DIRECTORY_NOT_ALLOWED/
   V1_TEST_SCOPE_MISSING/CHILD_CANONICAL_SCOPE_MISSING)
duplicate identical valid T150 row in all mirrors     -> ok=False FAIL_CLOSED blocking=1
malformed T15x / X150 / 150 / T-150 in all mirrors    -> ok=False FAIL_CLOSED blocking=1 each
bundle dag write_scope drift only                     -> OWNERSHIP_DAG_COPY_DRIFT:AMBP/bundle/dag.tsv
sources.dag write_scope drift only                    -> OWNERSHIP_DAG_SOURCES_DRIFT
final restore                                         -> ok=True  PASS        blocking=0
```

Residual edge cases are advisory only (see Section 7): Unicode-digit task IDs (`FSAR-R4-A01`) and `_dag_signature` field coverage (`FSAR-R4-A03`). Neither permits an unvalidated or broad write scope.

### 3.2 FSAR-R3-B02 (partial ownership map bypass) — FIXED

Independent end-to-end temp-root probes against `audit_single_owner` (baseline valid map `PASS`, `blockers=0`; every tampered map restored afterward):

```text
{} map                                     -> FAIL_CLOSED 42 blockers (EMPTY + kind/owner/adapter/cap/CR errors)
omit/empty authority_order                  -> FAIL_CLOSED (SECTION_MISSING + SECTION_INVALID)
omit/empty single_owner_scope               -> FAIL_CLOSED (SECTION_MISSING + SECTION_INVALID)
omit/empty owners / owners.AES={} / owner missing -> FAIL_CLOSED (OWNER_MISSING/INVALID + cap errors)
omit/empty capability_owners                -> FAIL_CLOSED (SECTION errors + CAPABILITY_OWNER_MISSING x8)
omit/empty aes_adapters                     -> FAIL_CLOSED (SECTION errors + ADAPTER_DEFINITION_MISSING x6)
omit/empty child_domain_crs                 -> FAIL_CLOSED (SECTION errors + CHILD_CR_DEFINITION_MISSING x7)
omit/empty shared_harness / effective_scope_policy -> FAIL_CLOSED (SECTION_MISSING + SECTION_INVALID)
invalid section types (list/str/int)        -> FAIL_CLOSED (SECTION_INVALID)
missing role/root/allowed_prefixes/runtime_root -> FAIL_CLOSED (OWNER_FIELD_MISSING)
empty canonical_modules / missing module file / empty path -> FAIL_CLOSED
kind / authority_owner / canonical_state_writer invalid   -> FAIL_CLOSED
capability owner missing knowledge_v1 or knowledge_cli -> FAIL_CLOSED
capability owner unknown owner / null       -> FAIL_CLOSED
adapter missing, forbidden_tokens empty/missing, path empty/missing, spec string -> FAIL_CLOSED
tampered adapter ('class KnowledgeStore') + intact map -> FAIL_CLOSED 1
  [OWNERSHIP_ADAPTER_HAS_DOMAIN_IMPLEMENTATION:knowledge_v1:class KnowledgeStore]
tampered adapter + aes_adapters={}          -> FAIL_CLOSED 7
tampered adapter + aes_adapters omitted     -> FAIL_CLOSED 8
child CR missing / path missing / empty / path not in CR closure_evidence / extra unknown CR -> FAIL_CLOSED
JSON list / string / null / number / malformed JSON -> FAIL_CLOSED (43 blockers each)
ownership file missing                      -> FAIL_CLOSED (44 blockers)
temporary CR register missing CR-V1-07 row  -> FAIL_CLOSED [OWNERSHIP_CHILD_CR_MISSING:CR-V1-07]
final baseline                              -> PASS, blockers=0
```

A non-required extra entry under `aes_adapters` is accepted but is still schema-checked and token-scanned; this is not a bypass. Semantic-value hardening observations are recorded as `FSAR-R4-A04`.

### 3.3 FSAR-R3-A01 (Windows trailing-dot advisory) — FIXED

Direct probes now reject trailing-dot and related aliases:

```text
T198 'v1/tests/test_req_107_positive.py.' -> 1 error [OWNERSHIP_WRITE_SCOPE_NON_CANONICAL:T198:...]
T186 'src/aes/v1_audit.py.;v1/tests/test_req_107_positive.py' -> 2 errors (NON_CANONICAL for both tokens)
'v1/tests\\test_req_107_positive.py' / 'v1//tests/...' / 'v1/./tests/...' /
'v1/tests/../tests/...' / trailing '/' / leading '/' -> errors
'v1/tests/test_req_107_positive.py:ads' -> PATH_MISSING + V1_TEST_SCOPE_MISSING
```

A trailing space at the end of a semicolon token is trimmed by the split/normalisation and resolves to the exact canonical file token; this does not expand the authorized set. A case-variant child path alias is advisory `FSAR-R4-A02`.

### 3.4 Prior Round-1/Round-2 fixes remain fixed

- **R1-B01 / R2 state machine**: independent SQLite probe reproduced the intermediate window and merge exit:

```text
ticket_exp 1010.0 grant_exp 1006.0
window verify @1007 -> DENY reasons=['GRANT_EXPIRED','LEASE_INVALID_OR_EXPIRED']
reissued=True waiting=None different=True
old states -> ticket EXPIRED, grant EXPIRED, lease RELEASED
new grant issued, new lease id different, verify @1009 -> ALLOW
merge-after-expiry (result recorded before expiry, verify after expiry -> DENY):
  merge ok=True status=MERGED; final states -> ticket MERGED, grant CONSUMED, lease RELEASED, task_result MERGED
negative (result updated_at after expiry): merge rejected -> ACTIVE_GRANT_REQUIRED
```

- **R1-B02 / R2-A03 CKRS archive pin**: live `build_version_matrix(AES, WS)` + `verify_version_matrix(..., require_release_zip=True)` returned `errors=[]`. Direct lock probes: real archive `errors=[]`; tampered README copy produced `['LOCK_MISMATCH:CKRS_ARCHIVE_SHA256','LOCK_MISMATCH:CKRS_ARCHIVE_BYTES']`; missing SHA -> `LOCK_MISSING:CKRS_ARCHIVE_SHA256`; missing bytes -> `LOCK_MISSING:CKRS_ARCHIVE_BYTES`; boolean bytes -> `LOCK_MISSING:CKRS_ARCHIVE_BYTES`.
- **R2-B01 exact path examples**: `tests/test_dag_scope_audit.py::test_validate_v1_write_scopes_rejects_normalization_bypasses` passed; current DAG `validate_v1_write_scopes` returns `[]`; 71 v1 tasks, 659 tokens (151 unique), all tokens resolve. Residual duplicate/malformed cases are fixed as above.
- **R2-B02 empty ownership map**: `{}` now returns 42 blockers including `OWNERSHIP_ENFORCEMENT_EMPTY`; partial maps fixed as above.
- **R2-A01 secret scanner**: `tests/test_security_scan_hardening.py` passed 4 tests (comment-only marker, all matches, leading marker rule, ZIP scanning).
- **R2-A02 full-scope spec hash**: both `AMBP/full_scope_spec.json` and packaged `plugin-dist/aes/runtime/AMBP/full_scope_spec.json` record `source_manifest_sha256=4b83a343...` and `scope_revision=13`.
- **R2-A03 trust-anchor/release-pin behavior**: covered by `tests/test_release_v070.py` and state probes; no regression observed.

## 4. Loop1 substance

### 4.1 Child runtime fail-closed resolution and thin adapters

The six AES adapters are 14-line, 521–527 byte loaders (`__init__.py` module `_impl = _load_owner_module(...)` and public-name re-export only); no domain implementation copy exists in them.

Independent installed-only probe: extracted the AES loop1 ZIP, CKRS ZIP, PA compiler ZIP, and PA FDE ZIP only into a scratch `USERPROFILE\.codex\plugins\cache\aes-loop1\...` cache, added an old 0.6.0 CKRS cache entry without `knowledge_v1`, set `PYTHONPATH` to the extracted AES runtime `src`, ran from a cwd outside the extracted tree:

```text
ckrs_root = ...\tmp\fsarr4\installed\home\.codex\plugins\cache\aes-loop1\ckrs\0.7.0
pa_root   = ...\tmp\fsarr4\installed\home\.codex\plugins\cache\aes-loop1\pa-ases-blueprint-compiler\0.5.0\src
knowledge_v1._impl -> cache\...\ckrs\0.7.0\scripts\ckrs_runtime\knowledge_v1.py
oirp_v1 / compiler_v1 / sbb_v1 / fde_v1 / delivery_v1._impl -> cache\...\pa-ases-blueprint-compiler\0.5.0\src\pa_ases\*.py
modules_loaded_from_original_subject = 0
raw decision ALLOW; oirp route CONTRACT_PROJECTION; fde validate_rca ok=True
invalid AES_CKRS_ROOT env -> ChildRuntimeError CHILD_RUNTIME_INVALID_ENV:AES-CKRS (no fallback)
```

`v1/tests/test_inner_chain_runtime_resolution.py` passed (installed cache selects pinned CKRS and rejects old tree; ambiguous runtime trees raise `CHILD_RUNTIME_AMBIGUOUS`; metadata-only/tampered PA runtime returns None; explicit invalid env fails closed; ancestor cache resolves siblings).

### 4.2 State machine, PA DAG, effects, plan scope

- PA `execution.read_dag` rejects empty DAG, duplicate IDs, unknown dependencies, cycles/self-dependency, and returns stable topological order; `tests/test_execution_dag_toposort.py` passed in the PA suite.
- Expiry reaper closes `ISSUED`, `GRANTED`, active grants, active leases, and stranded `GRANTED` tickets with no live grant/lease in one transaction; merge-after-expiry exit verified above; MISSION acceptance cleanup verified by test (`test_mission_accept_releases_active_grants_leases_and_tickets`: zero ACTIVE leases/grants and zero ISSUED/GRANTED/RESULT_RECORDED tickets after terminal acceptance).
- Plan registry `_normalize_scope_list` is set/order/case-insensitive; `revise_plan` enforces CAS (`expected_revision` + `base_digest`), revokes affected tickets/grants, marks unaffected active tickets/grants `REISSUE_REQUIRED`, releases active leases, stales old reviewer receipts/acceptance bindings, carries forward only terminal unaffected results; `v1/tests/test_state_machine_scope_lease_deadlock.py` passed.
- `effects_v2.begin_effect` enforces grant/lease/mission/plan/round/attempt binding and scope coverage; effect scope/attempt/round probe/test passed; `UNKNOWN` blocks reconciliation/re-attempt behavior covered by RoundGuard tests.

### 4.3 Final gate, bundle gate, RoundGuard, loop audit

- `final_gate` verifies all 13 audit receipts' digests and bindings, summary digest/ok, checker-negative receipt digest/ok/binding, sealed FSAR review receipt digest, profile `FSAR`, ACCEPT verdict/no blockers, reviewer≠maker independence, authority flags, subject/plan/oracle binding, raw file existence/digest. Live gate failed closed on stale review only; `v1/tests/test_req_130_negative.py` passed; checker-negative receipt current with 8 cases.
- Bundle gate (`paases_bridge.verify_bundle` and PA `compiler_v1.validate_bundle_v1`) both `ok`, 6 members, `scope_state=OPEN`, exact digests; `tests/test_bundle_gate_fail_closed.py` passed (resealed HOLD rejected, missing content digest rejected, missing discovery payload rejected even resealed, resealed OPEN passes).
- `tests/test_round_guard.py` passed all round-guard/effect/strategy/acceptance/activation negative tests; no bypass observed.
- `loop_audit.audit_loop` is structural-only (`authority=STRUCTURAL_ONLY`, `can_accept_mission=False`, `TEST_ENV_ONLY`). Read-only `aes loop status` exited 1 with fail-closed anchor mismatches, as expected for the pre-finalization stale anchor.

### 4.4 Secret scanner

Independent `security_v1.scan_files` runs (no credential access):

```text
AES:         ok=True files_scanned=1718 zip_members_scanned=1463 skipped=6 findings=0
AES-CKRS:    ok=True files_scanned=1774 zip_members_scanned=532  skipped=0 findings=0
AES-PA-ASES: ok=True files_scanned=514  zip_members_scanned=162  skipped=0 findings=0
loop top-level 5 files: findings=0
```

Stored `secret-scan.json` is current with 0 findings and `exact_token_check=CHECKED`.

## 5. Child identities, packaging, and release identity

| Artifact / identity | Independent observation | Result |
|---|---|---|
| CKRS HEAD | `426ca61ab1258d45b0c65bbc0167d47887e9972b` | PASS |
| CKRS tree / tag / worktree | `f96736a019701df39037f569ab0902a97f342eec`; tag `v0.7.0-loop1-20261224`; clean | PASS |
| CKRS plugin tree / LF tree | `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b` / `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`; lock pins match; manifest sha `a81978bf...` matches | PASS |
| CKRS ZIP | `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267144 B, 58 file members; 58/58 included dist files match after LF normalisation; 9 test files intentionally not packaged | PASS |
| PA HEAD | `da459e56521005cfeb932fa2b881402e6799a4a2` | PASS |
| PA tree / tags / worktree | `c9cb77c281519719f88f60124200d8d8df161c64`; both loop1 tags present; clean | PASS |
| PA compiler ZIP | `dbd3ae6dc02b7b6d8f36c79f5eab37890e53fa57657a93b96db6b8d2bb6edb89`, 147563 B, 53 members; 53/53 match dist | PASS |
| PA FDE ZIP | `900a0788f1ac8b72cce87dab5f2421b544cc18e42dce0fd0fab19c612481dd3c`, 149091 B, 55 members; 55/55 match dist | PASS |
| PA runtime digest | `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c` in source `src/pa_ases`, compiler package, FDE package, and runtime.json files | PASS |
| AES doctor | `ok=true`; profile, AMBP bundle (6 files), CKRS live binding `VERIFIED_READBACK`, v1 live bindings PASS `errors=[]` | PASS |
| PA / CKRS product CLIs | `python -m pa_ases.cli --help` exit 0 (includes `oirp-v1`, `compiler-v1`, `sbb-v1`, `fde-v1`, `delivery-v1`, `assure-v1`); packaged `ckrs.py --help` exit 0 | PASS |

## 6. AMBP governance, mirror, workstream, CR, and traceability checks

- `AMBP/sources.json` traceability: 130 trace rows equal 130 requirement IDs; every trace task resolves to a DAG task and every trace case resolves to an acceptance case; every requirement has at least one acceptance case; `cases.tsv` has 228 cases all `PASS_TESTED`; `validate_scope_contract` and `validate_oracle_lock` returned `[]`.
- Root/r14 overlap: 33 common files byte-identical, 0 differences. `AMBP/dag.tsv`, `AMBP/bundle/dag.tsv`, `AMBP/r14/dag.tsv`, and `sources.json#dag` agree on all 4 columns.
- Ownership map copies: `AMBP/governance/OWNERSHIP-ENFORCEMENT.json`, `AMBP/r14/governance/OWNERSHIP-ENFORCEMENT.json`, and `plugin-dist/aes/runtime/AMBP/governance/OWNERSHIP-ENFORCEMENT.json` are byte-identical (`f977b23413250334...`).
- `WORKSTREAMS-EVIDENCE.tsv`: 89 rows match 89 `WORKSTREAMS.tsv` IDs; all `IMPLEMENTED_LOCAL_TESTED`, `TEST_ENV_ONLY`; every referenced path token and every referenced `file.py::test_func` resolves and exists (0 missing).
- CR register: 20 rows all `CLOSED_V1_LOCAL_TESTED`; 95 closure evidence path tokens all exist; child-domain CRs CR-V1-07/08/09/10/11/12/15 cite existing child canonical files/tests and appear in `closure_evidence`; `CR-CLOSURE.json` has 20 entries, `ALL_20_CR_CLOSED_LOCAL_TESTED`.
- Current audits include `single-owner` (`ownership_enforcement_digest` and placement counts valid) and all other 12 audits PASS on the current data.

## 7. Advisory findings (non-blocking)

### FSAR-R4-A01 — Unicode decimal-digit task IDs are accepted as valid and evade string-based duplicate detection

**Locator:** `AES/src/aes/v1_audit.py:399-404`  
**Detail:** `re.fullmatch(r"T\d+", tid)` uses Unicode `\d`, so `T١٥٠` (Arabic-Indic digits) is accepted and `int("١٥٠") == 150`. Direct probes returned zero errors for `T١٥٠` with a valid scope, and an end-to-end temp-root insertion of `T١٥٠` alongside `T150` in all DAG mirrors and `sources.json#dag` returned `audit_single_owner PASS`. The same ID with a broad `AES-CKRS;v1/tests` scope is still rejected by 6 scope errors, so this does not authorize broad or unvalidated scope; it only accepts a non-ASCII malformed ID and misses a semantic duplicate. Suggested hardening: `[0-9]`/`re.ASCII` and numeric duplicate keys.

### FSAR-R4-A02 — Windows case-variant child path tokens bypass the dual-child scope rule

**Locator:** `AES/src/aes/v1_audit.py:451-454`  
**Detail:** `has_ckrs` / `has_pa` use case-sensitive prefix checks while Windows path resolution is case-insensitive. Direct probes returned zero errors for T150 scope plus `aes-pa-ases/src/pa_ases/compiler_v1.py` and T162 scope plus `aes-ckrs/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`, whereas the canonical uppercase spellings correctly produced `OWNERSHIP_DUAL_CHILD_SCOPE`. Every token still resolves to an existing exact file; no directory/broad scope was found. Suggested hardening: casefold path comparisons (or require exact canonical repository segment case) for the cross-child rule.

### FSAR-R4-A03 — `_dag_signature` mirror comparison ignores the `expected` column and drops non-dict entries

**Locator:** `AES/src/aes/v1_audit.py:373-379`  
**Detail:** `_dag_signature` compares only `(task_id, depends_on, write_scope)` and filters `isinstance(r, dict)`. An end-to-end temp-root change to the `expected` field of T150 in `AMBP/bundle/dag.tsv` only returned `audit_single_owner PASS` (no drift error), while a write_scope change in the same file was correctly rejected. A non-dict entry in `sources.json#dag` would likewise be silently omitted. Current root/bundle/r14/sources data matches on all four columns (verified separately). Suggested hardening: include all DAG columns and reject non-dict rows in `sources.dag`.

### FSAR-R4-A04 — Ownership map schema is enforced, but declared semantic values are not constrained

**Locator:** `AES/src/aes/v1_audit.py:533-596`  
**Detail:** `validate_ownership_map` now fails closed on missing/empty mandatory sections and checks referenced paths exist, which closes FSAR-R3-B02. It does not assert semantic values: e.g. `capability_owners["knowledge_v1"]="AES"`, mapping all capabilities to `"AES"`, arbitrary non-empty `allowed_prefixes`, or pointing a child `canonical_modules` entry at another existing file all returned zero validator errors in direct probes. Likewise adapter `forbidden_tokens` are data-driven from the same map. The checked-in map has the correct owners/paths/tokens, and the audit's structural fail-closed contract holds; this is a hardening observation about content pinning rather than a remaining section-omission bypass.

## 8. Permitted tests and command output

Environment for all runs: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, per-repo `PYTHONPATH`, `python -B -m pytest -q -p no:cacheprovider --basetemp=<scratch> -o addopts=""`. Scratch basetemps were created under `AES_Workspace\tmp\fsarr4` and removed.

- **AES (68 tests):** `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_positive.py`, `v1/tests/test_req_107_negative.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_117_positive.py`, `v1/tests/test_req_117_negative.py`, `v1/tests/test_req_130_negative.py`, `v1/tests/test_inner_chain_runtime_resolution.py` → **68 passed in 16.62s**.
- **AES-PA-ASES (10 tests):** `tests/test_execution_dag_toposort.py`, `tests/test_v1_cli_consumption.py`, `tests/test_v1_ownership_modules.py` → **10 passed in 0.50s**.
- **AES-CKRS (3 tests):** `plugin-dist/ckrs/tests/test_knowledge_cli.py`, `plugin-dist/ckrs/tests/test_knowledge_v1.py` → **3 passed in 0.83s**.
- Total permitted tests: **81 passed**. `v1/tests/test_req_130_positive.py` and any writer/plugin-dist test were not run, as required.
- Other read-only commands/probes: independent digest/zip/child identity script, `v1_audit` 13 audit calls + stored receipt verification + `final_gate`, `aes doctor --ckrs-root ...\plugin-dist\ckrs`, `aes loop status`, `security_v1.scan_files`, Round-3 direct/e2e tamper probes, R1/R2 state and archive-lock probes, installed-only extraction probe.

## 9. Final verdict

**ACCEPT — 0 blocking findings, 4 advisory findings.**

The Round-3 blocking defects are fixed and independently reproduced as fail-closed:

1. Duplicate and malformed DAG rows no longer collapse; every row is validated, duplicate/malformed IDs error, duplicates are preserved in mirror/sources signature comparisons, and end-to-end tampered DAGs return `FAIL_CLOSED`.
2. Non-empty ownership maps missing or emptying any mandatory section, owner fields, adapter definitions, capability owners, or child CR evidence now return `FAIL_CLOSED`, including the tampered-adapter reproduction that previously passed under an empty section.
3. The trailing-dot advisory is fixed; trailing-dot path tokens are rejected as non-canonical.
4. All Round-1/Round-2 fixes remain intact; loop1 runtime, state machine, fail-closed gates, scanner, AMBP governance, child identities/packaging, installed probe, and docs claim ceiling were independently verified.

The four advisories are hardening gaps that do not permit broad, directory, non-existent, or unvalidated write scopes and do not alter the current clean-subject evidence.

**Claim ceiling:** `TEST_ENV_ONLY`  
**host_authenticity_verified:** `false`  
**Independence:** fresh local read-only FSAR, not host-attested  
**Terminal state:** not written by reviewer