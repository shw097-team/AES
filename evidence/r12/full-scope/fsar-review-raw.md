# AES Full-Scope Acceptance Review (FSAR) — Round 17 (snapshot round18) — Raw Review

## 0. Review Identity and Verdict

| Field | Value |
|---|---|
| Mission | `AES` |
| Reviewer context | `fsar-r12-round17` |
| Frozen snapshot | `C:\Projects\Agent_Workspace\AES_Workspace\research\aes-fullstack-r12-2026-12-22\snapshot-r12-round18` |
| External detached trust anchor | `C:\Projects\Agent_Workspace\AES_Workspace\trust-store\r12-anchor.json` |
| Isolation mechanism | `IMMUTABLE_SNAPSHOT_READ_ONLY_INSTRUCTIONS` |
| Host authenticity verified | `false` |
| Claim ceiling | `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` (snapshot/product claim ceiling `TEST_ENV_ONLY`) |
| Product / plan | AES `0.11.0` / AMBP `2026.12.22-r12` / plan revision `12` |
| Reviewed at (UTC) | `2026-12-22T16:17:02Z` |

### VERDICT: `ACCEPT`

Zero blocking findings. All required positive checks pass on the unmodified frozen snapshot, all prior findings R12-R12-43 through R12-R12-51 fail closed in the repaired snapshot/anchor design, and additional adversarial probes found no acceptance bypass. Eight non-blocking advisories are recorded in section 5.

## 1. Digest and Identity Table

| Item | Recomputed / observed value |
|---|---|
| `frozen_scope_digest` (`scope_digest(scope)`) | `317968a9b75464b8b00bacb78306ed8616e56c6d64ad5e511de6eecc435b60bf` |
| `oracle_digest` (`oracle_digest(oracle)`) | `a594d19381d4744ea5b38b4427a75c8d15784b24a941876e76508212e019d0e3` |
| `candidate_digest` = `build_digest` (`_subject_from_root(snapshot)`) | `a9b4241e9eada144eaaed4af096832d2fe908d54c3421300762262050a27f7e5` (190 subject files) |
| `ledger_digest` (`ledger_digest(ledger)`) | `c0f97591c03b83098a5b70e9e6154bc72b6212d12675ee6334487a997382928f` |
| `plan_digest` / `plan_revision` | `2aa4494690dba89af6dd85627f6c3cbb6e003eb71552ed1c265cb58f229e3e7e` / `12` |
| `snapshot_digest` (from `MANIFEST.json`) | `70c95bfa73ee75c535e2478ba50f325448e24e9934c58f6408487cb826f7c065` |
| `snapshot_manifest_sha256` (`MANIFEST.json` bytes) | `85d733105baf9cc7b733321c47751523e8cf8d207b50db309f492b15a9d75ce0` |
| `REVIEW-BRIEF.json` sha256 | `6230e60dc02d8f830182b896262ec262df730094215d0def4fb479c27b166d61` |
| `anchor_sha256` (`r12-anchor.json` bytes) | `0d087e388094b2fcedbe0ff66563cc7827506efc5ba1044aa77b6956540a40c1` |
| Anchor `root_mode` / `review` pin | `snapshot` / absent pre-FSAR (expected) |
| TCB pins | 28 pins = all 25 `src/aes/*.py` + `scripts/full_scope_gate.py` + `scripts/e2e_mission_acceptance_r12.py` + `scripts/secret_scan.py`; all 28 match snapshot bytes |
| Snapshot physical files / manifest rows / harness files | 895 = 892 + 3 (`MANIFEST.json`, `snapshot-MANIFEST.json`, `REVIEW-BRIEF.json`); no `.pyc`, `__pycache__`, symlinks/junctions in original |
| `DELIVERY-MANIFEST.json` | 891 listed files verified, 0 errors/missing/unlisted/mismatch/unsafe/duplicates |
| Release ZIP | `release/aes-0.11.0-plugin.zip` 391,660 bytes, sha256 `2252d368de8b1aeb2d6121f9c4bbf894de407351e04289a45fb2e636af68da91` |
| Plugin-dist vs ZIP | 83 files, 0 byte mismatches; plugin-dist tree digest matches anchor `c85abcd018a366ead985769b8a53d0bb6b2ee9052e2e53c3fd2ba7b55b96c50e` |
| Bundle digest vs `core/AES.lock.json` | bundle `532f425b870fd474fb3af29e3d22c66d1c5b4f029209f5f7bd2b59555366dc9c`; content `91ad99e4996aaa9e155807946c1030ebf719879b276cd9ef16f712a9f560541f`; lock `components.AES.ambp_bundle_digest` matches |
| `binding_digest` | `31233bc8f442e052550a5bc19a0ea3935697ea2159929aacfaf0a3de4faf6199` (recomputed canonical body matches) |

## 2. Positive Checks

- `full_scope.validate_scope_contract(scope, root=snapshot)` -> `[]`.
- `full_scope.validate_oracle_lock(oracle, scope)` -> `[]`.
- `full_scope.evaluate_execution(scope, oracle, ledger, None, binding, root=snapshot, require_review=False)` -> `ok=true`, `status=FULL_SCOPE_ACCEPTED`, `errors=[]`, `mission_accepted=true`, `remaining_outcomes=[]`.
- Same call with `require_review=True, review=None` -> `ok=false`, `status=FAIL_CLOSED`, `errors=["ANCHOR_REVIEW_PIN_MISSING", "FSAR_REVIEW_MISSING"]`.
- `loop_audit.audit_loop(snapshot)` -> `ok=true`, `status=STRUCTURAL_PASS_ONLY`, `errors=[]`, all checks (`dop`, `rcc`, `trc`, `jit`, `edl`, `fsoc`) true, `authority=STRUCTURAL_ONLY`, `can_accept_mission=false`; equals stored `evidence/r12/loop-audit.json` exactly (`True`).
- `evidence.verify_manifest(snapshot/DELIVERY-MANIFEST.json, snapshot)` -> `ok=true`, `file_count_manifest=891`, `files_verified=891`, empty error/missing/unlisted/mismatch lists.
- Committed universe: `AMBP/sources.json` and `closure.project_universe` give **106 requirements / 119 tasks / 177 acceptance cases**; `scope` has 14 active `REQUIRED` outcomes `OUT-REQ-AES-093..106` plus 92 inherited outcomes; `committed_outcome_count=106`; `scope_revision=12`; parent baseline preservation passes.
- Oracle / ledger / raw: **22 cases `AC-AES-156..177`**; 22 ledger rows all `PASS`, `exit=0`, `kind=EXECUTION`, all outcome IDs `OUT-REQ-AES-093..106`; 22 raw files exist, exit 0, canonical pytest argv, `raw_sha256` and ledger/binding/ledger-pin consistency pass; `core/ledger-pin.json` `raw_digest` matches raw set.
- Exchange/bundle/TRC/JIT/EDL: `core/AES.lock.json` bundle digest matches bundle; `TRC` 8 obligations / 8 ACTIVE realizations / errors `[]`; JIT `T118` ok, 14 considered, 9 INVOKED, 5 NOT_TRIGGERED; EDL `IMPROVED`, `same_oracle=true`, `regression_failures=0`, defects D5/D6 fixed; before/after oracle digests both `f53530d2ab803443cfe263b6b07b20a444e75dfd41d083ac460efa9ef09e9cef`.
- Secret scan stored receipt: `files_scanned=874`, `findings=[]`, `ok=true`, `exact_token_check=CHECKED`. Install probe: `tree_match=true`, `mismatches=[]`, 83 members, LKG present.
- Optional full pytest reproduction in a short temp copy (`f17_pt/c`, synthetic `.git` init, `AES_CKRS_TEST_ROOT` set to workspace `AES-CKRS`, default anchor present): **`274 passed, 3 skipped in 102.58s (0:01:42)`**, matching stored `evidence/r12/pytest-aes.txt` summary `274 passed, 3 skipped` (strict allowed summary).
- Anchor-absent guard check with `AES_TRUST_ANCHOR` pointing to a nonexistent temp file on the same temp copy: all 8 targeted anchor/finalization-dependent tests skipped cleanly, with skip reasons including `external detached trust anchor is not provisioned in this environment` (r10 3, r11 1, r12 3 anchor guards + 1 full-scope-awaits-FSAR skip), no failures.

## 3. Attack Matrix (Actual Error Codes; Temp Copies Only)

All mutations below were applied only to short `%TEMP%` copies (`C:\Users\user\AppData\Local\Temp\f17_r18\...`) using snapshot code with default detached anchor, except anchor-tamper/missing/inside-root tests which set `AES_TRUST_ANCHOR` only in a subprocess pointing at a temp anchor copy or nonexistent path.

### 3.1 Prior findings R12-43 through R12-49

| Scenario | Mutation (temp copy) | Actual result / error codes |
|---|---|---|
| Baseline copy | none | `ok=true`, `FULL_SCOPE_ACCEPTED`, `errors=[]`; loop `ok=true`, `STRUCTURAL_PASS_ONLY`, `errors=[]` |
| R12-43-1 ZIP reseal | Modify ZIP member `aes/README.md`; update `core/release-pin.json` sha/bytes; update MANIFEST rows + snapshot_digest (both root manifests) | `FAIL_CLOSED`: `ANCHOR_RELEASE_MISMATCH`, `ANCHOR_ZIP_TREE_MISMATCH`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH`; `validate_snapshot_manifest=[]` (anchor catches) |
| R12-43-2 raw stdout reseal | Modify raw/AC-AES-156 stdout; update ledger `raw_sha256`+`ledger_digest`; binding `ledger_digest`+`binding_digest`; `core/ledger-pin.json`; MANIFEST/snapshot_digest | `FAIL_CLOSED`: `ANCHOR_LEDGER_MISMATCH`, `ANCHOR_RAW_SET_MISMATCH`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH`; `validate_snapshot_manifest=[]` |
| R12-43-3 fake pytest-aes | Replace with `999 passed, 3 skipped in 1.0s`; reseal MANIFEST/snapshot_digest | `FAIL_CLOSED`: `ANCHOR_EVIDENCE_MISMATCH:evidence/r12/pytest-aes.txt`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH` |
| R12-43-3 strict summary variants (direct `trust_anchors.verify`) | valid original; `274 passed, 3 skipped, 1 error in 1.0s`; two summary lines; earlier fake summary + real; `999 passed...`; single `274 passed, 3 skipped in 1.0s`; `...1 warning...`; `...1 failed...` | `errors=[]` for valid; `ANCHOR_EVIDENCE_MISMATCH:evidence/r12/pytest-aes.txt` for trailing error, two lines, earlier fake+real, 999 passed, 1 failed; `errors=[]` for single allowed-only and one-warning (advisory A5) |
| R12-43-4 delete secret-scan | Delete `evidence/r12/secret-scan.json`; reseal MANIFEST/snapshot_digest | `FAIL_CLOSED`: `ANCHOR_EVIDENCE_MISSING:evidence/r12/secret-scan.json`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH` |
| R12-45 REVIEW-BRIEF modify | Change `reviewer_context_id` | `FAIL_CLOSED`: `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:REVIEW-BRIEF.json` |
| R12-45 REVIEW-BRIEF delete | remove file | `FAIL_CLOSED`: `ANCHOR_SNAPSHOT_HARNESS_MISSING:REVIEW-BRIEF.json` |
| R12-45 snapshot-MANIFEST modify | append byte to root `snapshot-MANIFEST.json` | `FAIL_CLOSED`: `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:snapshot-MANIFEST.json` |
| R12-45 snapshot-MANIFEST delete | remove root `snapshot-MANIFEST.json` | `FAIL_CLOSED`: `ANCHOR_SNAPSHOT_HARNESS_MISSING:snapshot-MANIFEST.json` |
| R12-46 root MANIFEST delete + evidence fallback | delete root `MANIFEST.json`; copy original bytes to `evidence/r12/full-scope/snapshot-MANIFEST.json` | evaluate `FAIL_CLOSED`: `ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json`, `SNAPSHOT_MANIFEST_MISSING`; loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json`, `FSOC:SNAPSHOT_MANIFEST_MISSING` |
| R12-47 AES root=None | call `evaluate_execution(..., root=None, require_review=False)` with snapshot scope | `FAIL_CLOSED`: `AES_ROOT_REQUIRED` |
| R12-48 missing anchor | `AES_TRUST_ANCHOR` nonexistent temp path | evaluate `FAIL_CLOSED`: `TRUST_ANCHOR_MISSING`; loop `FAIL_CLOSED`: `FSOC:TRUST_ANCHOR_MISSING` |
| R12-48 invalid anchor JSON | `{not valid json` | evaluate `FAIL_CLOSED`: `TRUST_ANCHOR_INVALID`; loop `FAIL_CLOSED`: `FSOC:TRUST_ANCHOR_ERROR` |
| R12-48 empty anchor object | `{}` | evaluate `FAIL_CLOSED`: `ANCHOR_SCHEMA_INVALID`; loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_SCHEMA_INVALID` |
| R12-48 missing/invalid root_mode | remove `root_mode`; set `root_mode=bogus` | evaluate `FAIL_CLOSED`: `ANCHOR_ROOT_MODE_INVALID`; loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_ROOT_MODE_INVALID` (both variants) |
| R12-48 anchor inside root | place anchor copy at root `anchor-inside.json`; point env there | evaluate `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_INSIDE_ROOT`, `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`, `SUBJECT_TREE_DIGEST_MISMATCH`; loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`, `FSOC:ANCHOR:ANCHOR_INSIDE_ROOT`, `FSOC:SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`, `FSOC:SUBJECT_TREE_DIGEST_MISMATCH` |
| R12-49 verify_manifest excluded LICENSE-PENDING | modify file, remove its row, add it to `excluded`, recompute counts | `ok=false`: errors `EXCLUDED_PROTECTED_PATH:LICENSE-PENDING.md`, unlisted `LICENSE-PENDING.md` |
| R12-49 verify_manifest excluded RELEASE-v0.10.0 | same | `ok=false`: errors `EXCLUDED_PROTECTED_PATH:RELEASE-v0.10.0.md`, unlisted `RELEASE-v0.10.0.md` |
| Extra unpinned file in snapshot | add `evidence/r12/unpinned` | evaluate `FAIL_CLOSED`: `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`; loop `FAIL_CLOSED`: `FSOC:SNAPSHOT_MANIFEST_COVERAGE_MISMATCH` |

### 3.2 R12-50 and R12-51 repairs

| Scenario | Mutation | Actual result / error codes |
|---|---|---|
| R12-50 composite `.git` **directory** | delete all 3 root harness files; create `.git/` with config; copy MANIFEST bytes to evidence fallback; tamper `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`, `evidence/r12/loop-audit.json`, `evidence/r12/remote-readback.json`; add `evidence/r12/unpinned` | evaluate (`require_review=False`) `FAIL_CLOSED`: `SNAPSHOT_MANIFEST_MISSING`, `ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json`, `:REVIEW-BRIEF.json`, `:snapshot-MANIFEST.json`; loop `FAIL_CLOSED`: same with `FSOC:` and `FSOC:ANCHOR:` prefixes; with `require_review=True` + valid synthetic review + test-only snapshot anchor carrying matching review pin: same four errors `FAIL_CLOSED` (no review-pin mismatch) |
| R12-50 composite `.git` **file** | same with `.git` regular file | evaluate no-review `FAIL_CLOSED` same four errors; loop `FAIL_CLOSED` same prefixed; test review-pin `FAIL_CLOSED` same four errors |
| .git directory alone (advisory probe) | add `.git/config` to intact snapshot copy | evaluate `ok=true`, `FULL_SCOPE_ACCEPTED`, `errors=[]`; loop `ok=true`, `STRUCTURAL_PASS_ONLY`, `errors=[]` (advisory A2; `.git` pruned from manifest/anchor/subject) |
| .git file alone | add `.git` regular file to intact snapshot copy | evaluate `FAIL_CLOSED`: `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`; loop `FAIL_CLOSED`: `FSOC:SNAPSHOT_MANIFEST_COVERAGE_MISMATCH` |
| R12-51 `src/aes/purpose.py` no reseal | append bytes | loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`, `FSOC:ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/purpose.py`, `FSOC:SNAPSHOT_MANIFEST_ROWS_INVALID`, `FSOC:SUBJECT_TREE_DIGEST_MISMATCH`; evaluate `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_TCB_MISMATCH:src/aes/purpose.py`, `SNAPSHOT_MANIFEST_ROWS_INVALID`, `SUBJECT_TREE_DIGEST_MISMATCH` |
| R12-51 `src/aes/purpose.py` + full manifest/snapshot_digest reseal | append bytes, update all manifest rows and snapshot_digest | loop `FAIL_CLOSED`: `FSOC:SUBJECT_TREE_DIGEST_MISMATCH`, `FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH`, `ANCHOR_TCB_MISMATCH:src/aes/purpose.py`; evaluate analogous without `FSOC:`; validate manifest `[]` |
| R12-51 `tests/test_ambp_r12_upgrade.py` no reseal | append bytes | loop `FAIL_CLOSED`: `FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`, `FSOC:SNAPSHOT_MANIFEST_ROWS_INVALID`, `FSOC:SUBJECT_TREE_DIGEST_MISMATCH`; evaluate analogous |
| R12-51 `tests/test_ambp_r12_upgrade.py` + manifest reseal | append + reseal | loop `FAIL_CLOSED`: `FSOC:SUBJECT_TREE_DIGEST_MISMATCH`, `FSOC:ANCHOR:ANCHOR_CANDIDATE_MISMATCH`, both `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:*`, `ANCHOR_SNAPSHOT_MISMATCH`; evaluate analogous |
| R12-51 `README.md` no reseal / reseal | same two variants | same error pattern: no-reseal includes `SNAPSHOT_MANIFEST_ROWS_INVALID`; reseal includes harness/snapshot mismatch + `SUBJECT_TREE_DIGEST_MISMATCH`; both `FAIL_CLOSED` |
| R12-51 full binding+ledger+pin+manifest reseal | tamper `README.md`, update manifest, ledger subject/build/digest, binding subject/build/ledger/digest, ledger-pin, manifest again | evaluate/loop `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_LEDGER_MISMATCH`, harness/snapshot mismatches; evaluate additionally `STALE_CASE:*:subject_digest/build_digest` and `EXECUTION_RAW_MISMATCH:*` |
| Direct tamper of acceptance/loop-audit/remote-readback without reseal | independently tamper each of 3 files | evaluate and loop `FAIL_CLOSED`: `SNAPSHOT_MANIFEST_ROWS_INVALID` / `FSOC:SNAPSHOT_MANIFEST_ROWS_INVALID` |
| Direct tamper of those 3 files + manifest/snapshot_digest reseal | same, then reseal | evaluate and loop `FAIL_CLOSED`: harness mismatches `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST.json`, `:snapshot-MANIFEST.json`, `ANCHOR_SNAPSHOT_MISMATCH` (prefixed in loop) |

### 3.3 New / regression probes

| Probe | Result (actual error codes) |
|---|---|
| Missing manifest row (`README.md`) | validate `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`; eval `FAIL_CLOSED` same + anchor harness/snapshot mismatch |
| Duplicate manifest row | validate `SNAPSHOT_MANIFEST_DUPLICATE_ROWS`; eval `FAIL_CLOSED` same + anchor harness/snapshot mismatch |
| Bad row sha / extra fake row / `../outside.txt` / absolute row | validate `SNAPSHOT_MANIFEST_ROWS_INVALID` (+ `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH` for extra/traversal/absolute); eval `FAIL_CLOSED` with same + anchor mismatch |
| Invalid JSON manifest / wrong kind | validate `SNAPSHOT_MANIFEST_INVALID`; eval `FAIL_CLOSED` with `SNAPSHOT_MANIFEST_INVALID` + anchor mismatch |
| Wrong `snapshot_digest` | validate `SNAPSHOT_DIGEST_MISMATCH`; eval `FAIL_CLOSED` with `SNAPSHOT_DIGEST_MISMATCH` + anchor harness/snapshot mismatch |
| `.pyc` file / `__pycache__/*.pyc` | validate `SNAPSHOT_PYCACHE_PRESENT`; eval `FAIL_CLOSED`: `SNAPSHOT_PYCACHE_PRESENT`, `ANCHOR_PYCACHE_PRESENT`; loop same prefixed |
| Empty `__pycache__/` dir | validate `[]` (advisory A4); eval/loop `FAIL_CLOSED`: `ANCHOR_PYCACHE_PRESENT` / `FSOC:ANCHOR:ANCHOR_PYCACHE_PRESENT` |
| `.pyo` file | validate `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`; eval `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_PYCACHE_PRESENT`, `SNAPSHOT_MANIFEST_COVERAGE_MISMATCH`, `SUBJECT_TREE_DIGEST_MISMATCH` |
| Tampered binding (`subject_files=999`) without digest reseal | eval/loop `FAIL_CLOSED`: `BINDING_DIGEST_MISMATCH` / `FSOC:BINDING_DIGEST_MISMATCH` + anchor harness/snapshot mismatches |
| Tampered binding + recomputed binding_digest | eval/loop `FAIL_CLOSED`: `ANCHOR_LEDGER_MISMATCH` / `FSOC:ANCHOR:ANCHOR_LEDGER_MISMATCH` + anchor harness/snapshot mismatches |
| Binding ledger_digest inconsistent | eval `FAIL_CLOSED`: `BINDING_DIGEST_MISMATCH`, `BINDING_LEDGER_MISMATCH`; loop `FSOC:BINDING_DIGEST_MISMATCH`, `FSOC:BINDING_LEDGER_DIGEST_MISMATCH` |
| Plugin-dist tamper + manifest reseal | eval `FAIL_CLOSED`: `ANCHOR_PLUGIN_TREE_MISMATCH`, `ANCHOR_ZIP_TREE_MISMATCH` + harness/snapshot mismatch |
| Coherent plugin-dist + ZIP + release-pin + manifest reseal | eval `FAIL_CLOSED`: `ANCHOR_PLUGIN_TREE_MISMATCH`, `ANCHOR_RELEASE_MISMATCH` + harness/snapshot mismatch (no ZIP-tree mismatch; bytes match each other but anchor release pin rejects) |
| Anchor pin mutations (temp anchor copies, subprocess env only) | wrong snapshot digest -> `ANCHOR_SNAPSHOT_MISMATCH`; wrong manifest sha -> two `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:MANIFEST/snapshot-MANIFEST`; wrong brief sha -> `ANCHOR_SNAPSHOT_HARNESS_MISMATCH:REVIEW-BRIEF.json`; wrong TCB -> `ANCHOR_TCB_MISMATCH:src/aes/full_scope.py`; wrong candidate -> `ANCHOR_CANDIDATE_MISMATCH`; wrong release -> `ANCHOR_RELEASE_MISMATCH`; wrong ledger -> `ANCHOR_LEDGER_MISMATCH`; wrong raw entry -> `ANCHOR_RAW_SET_MISMATCH`; wrong evidence -> `ANCHOR_EVIDENCE_MISMATCH:evidence/r12/secret-scan.json`; review pin mismatch -> `ANCHOR_REVIEW_MISMATCH`; matching test-only review pin on intact snapshot copy -> `FULL_SCOPE_ACCEPTED`, `errors=[]` |
| Snapshot-mode anchor on repo layout | temp repo copy with `.git`, no root harness | eval/loop `FAIL_CLOSED`: `SNAPSHOT_MANIFEST_MISSING`, `ANCHOR_SNAPSHOT_HARNESS_MISSING:MANIFEST.json`, `:REVIEW-BRIEF.json`, `:snapshot-MANIFEST.json` (prefixed in loop) |
| Repo-mode anchor on snapshot layout | temp snapshot copy with root harness, with/without `.git` dir | eval/loop `FAIL_CLOSED`: `ANCHOR_ROOT_MODE_VIOLATION:repo_has_root_harness:*` (3), `ANCHOR_ROOT_MODE_VIOLATION:repo_missing_git` (without `.git`), `ANCHOR_SNAPSHOT_MANIFEST_MISSING`; with `.git` dir still root-harness violations + missing evidence copy |
| Repo-mode anchor on genuine repo layout | temp repo copy with `.git` dir and evidence snapshot manifest copy | baseline eval `FULL_SCOPE_ACCEPTED`, loop `STRUCTURAL_PASS_ONLY` |
| Repo-mode tamper of **all 25** `src/aes/*.py` modules | each appended independently in temp repo copy | **25/25 failed**: `ANCHOR_CANDIDATE_MISMATCH`, `SUBJECT_TREE_DIGEST_MISMATCH`, and `ANCHOR_TCB_MISMATCH:<module>` for every module |
| Repo-mode `control_ledger.canonical_digest` semantic tamper | replace return expression in temp copy with `return "0" * 64` | `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_TCB_MISMATCH:src/aes/control_ledger.py`, `SUBJECT_TREE_DIGEST_MISMATCH` |
| Repo-mode 3 TCB scripts tamper | append to `full_scope_gate.py`, `e2e_mission_acceptance_r12.py`, `secret_scan.py` | each `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `ANCHOR_TCB_MISMATCH:<script>`, `SUBJECT_TREE_DIGEST_MISMATCH` |
| Repo-mode non-TCB `README.md` tamper | append bytes | `FAIL_CLOSED`: `ANCHOR_CANDIDATE_MISMATCH`, `SUBJECT_TREE_DIGEST_MISMATCH` |
| Repo-mode excluded evidence/results tamper (advisory probe) | tamper `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`, `loop-audit.json`, `remote-readback.json`, rewrite `pytest-aes.txt` to single allowed summary, add `evidence/r12/unpinned` | eval `FULL_SCOPE_ACCEPTED`, loop `STRUCTURAL_PASS_ONLY` (advisory A1; snapshot-mode rejects these) |

## 4. Blocking Findings

None. No blocking bypass or missing regression was found.

## 5. Advisory Findings (Non-Blocking)

1. **A1 — Repo-mode excluded evidence immutability gap.** With a test-only repo-mode anchor (`root_mode=repo`, outside candidate), tampering `AMBP/r12/FULL-SCOPE-ACCEPTANCE.json`, `evidence/r12/loop-audit.json`, `evidence/r12/remote-readback.json`, rewriting `evidence/r12/pytest-aes.txt` to a single allowed summary, and adding `evidence/r12/unpinned` left `evaluate_execution(...require_review=False)` at `FULL_SCOPE_ACCEPTED` and `loop_audit` at `STRUCTURAL_PASS_ONLY`. Snapshot mode (the FSAR target) rejects all of these. Acceptance-critical code/ledger/binding/raw/snapshot copy remain anchor-pinned, and these particular files are not inputs to acceptance evaluation; still, if repo-mode anchors are used for post-FSAR finalization, pin or snapshot-validate these evidence/result outputs too.
2. **A2 — `.git` directory is an ignored unpinned store in snapshot mode.** Adding `.git/config` to an intact temp snapshot copy produced `FULL_SCOPE_ACCEPTED` and `STRUCTURAL_PASS_ONLY` because `validate_snapshot_manifest`, `trust_anchors.verify`, and `_subject_from_root` all prune `.git`. The `.git` file variant is rejected by coverage mismatch. No acceptance-path consumer reads `.git` content, so this is not a demonstrated acceptance bypass, but an immutable snapshot should reject a `.git` directory (or document the intentional ignore).
3. **A3 — Python 3.11 junction explicit detection is inert.** `Path.is_junction` is absent in Python 3.11 and `Path.is_symlink()`/`os.path.islink()` return false for Windows junctions (observed on an existing Windows junction: `is_symlink=False`, reparse tag `2684354563`). Creation of reparse points was denied in this sandbox, so a mutating junction test could not be executed. However, Python 3.11 `os.walk`/scandir with `follow_symlinks=False` still traverses junctions (`entry.is_dir(follow_symlinks=False)` is true), so unpinned files are included in manifest coverage and subject digest and still fail. Recommend an explicit `lstat` `st_reparse_tag`/reparse-attribute check for portability.
4. **A4 — Empty `__pycache__` directory defense-in-depth mismatch.** `validate_snapshot_manifest` returns `[]` for an empty `__pycache__/` directory; `trust_anchors.verify` catches it (`ANCHOR_PYCACHE_PRESENT`), and the combined evaluator/loop fail closed. Recommend making the shared snapshot validator reject the directory itself too.
5. **A5 — `pytest-aes.txt` semantic (summary-only) anchor pin.** The strict full-line regex correctly rejects trailing `, 1 error`, two summary lines, earlier fake passing line, `999 passed...`, and `, 1 failed...`; it accepts any file containing exactly one allowed summary line, including a rewritten file with no dots or with `, 1 warning`. Snapshot mode protects the file bytes via the pinned MANIFEST; repo mode does not. Consider pinning the exact file hash for final evidence while keeping the allowed-summary list only for regeneration workflows.
6. **A6 — Remote readback is stale relative to current release.** `evidence/r12/remote-readback.json` is an earlier readback (observed `2026-12-22T13:29:30Z`, Release ZIP asset 384,111 bytes) while current ZIP is 391,660 bytes; `evidence/r12/RELEASE-RECEIPT.json` honestly states `remote_delivery_state=PENDING_AFTER_MISSION_ACCEPTANCE` and `full_scope_status=PENDING_FSAR_FINALIZATION`. Treat as honest pre-FSAR pending state; refresh readback after delivery.
7. **A7 — Historical r10 toolchain matrix footer in `AMBP/r12/TOOLCHAIN-COVERAGE.tsv`.** The top r12 matrix is correct, but the clearly-labeled historical appendix ends with `VERSION=AES-0.9.0` / `AMBP=2026.12.21-r10`. It is labeled historical and does not affect current gates; consider moving historical rows to a separate file to avoid misreading.
8. **A8 — Non-blocking local independence boundary.** All local evidence remains `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`; snapshot isolation is procedural (`IMMUTABLE_SNAPSHOT_READ_ONLY_INSTRUCTIONS`), not host attestation.

## 6. Boundary, Documentation, and Historical Preservation Checks

- Single Owner / Main canonical writer: `core/AES.lock.json` `owner_count=1`, `canonical_writer=Main`, profile `canonical_writer=main`; no second writer path observed in reviewed code/docs.
- No fourth runtime/scheduler: lock/profile `new_schedulers=0`, `new_runtimes=0`; loop audit DOP purpose `PERSONAL_PRIVATE_COMMUNITY` and owner decisions empty.
- CEE remains `DESCRIPTIVE_ONLY` in lock/profile; no comparative advantage gate.
- Docs drift repaired: `README.md`, `AGENTS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RELEASE-v0.11.0.md`, `AMBP/governance/CR-REGISTER.md` (`CR-AES-029`), and `AMBP/r12/SELF-CHECK-REPORT.md` consistently state AES `0.11.0` / AMBP `2026.12.22-r12`; historical 0.9.0/0.10.0 references are explicitly labeled historical/LKG/pending.
- Historical preservation verified byte-for-byte across the reference repo and all 18 available r12 snapshots (round1..round18): `evidence/r8` (162 files, `b31962dcfa6a61abf68d4ab23b6d8207732925d570aaa476b11de0c783e07a2a`), `evidence/r9` (12, `dca7eb311dfb5b364ea6c22f76804fda4cdb127a052ba5418a2b75518a87633b`), `evidence/r10` (29, `17b2863474e723203c3119dcf40a9799a5cf51aea0263336cfc5791788f419e6`), `evidence/r11` (114, `116adc7003be53178980c6a029fece1599f1f4d114bedf7a2c6c723b2de6adba`), `AMBP/r10` (5, `080161f81a11158ea04a234c07c5e6723cd1fd5f92c7129f87eb17220bac7a50`), `AMBP/r11` (8, `3727c79e79209505a99a85990679a2b56c95633da17d2f061c7686693c7feda6`), `gpt-upgrade-2026-12-21-v090` (8, `abb7ec43f094b74e714d3803e38b373eee4422170515d7bc81f19491c9d6b6e8`), and release ZIPs 0.5.0, 0.6.0, 0.6.1, 0.7.0, 0.8.0, 0.9.0, 0.10.0 all have one distinct variant each across all 19 trees.

## 7. Read-Only Statement

The frozen snapshot, reference repository, external trust anchor, and all existing artifacts were read-only and were not modified. Every mutating experiment ran on independent short-path temporary copies under `C:\Users\user\AppData\Local\Temp\f17_r18` and `C:\Users\user\AppData\Local\Temp\f17_pt` with `python -B` and `PYTHONDONTWRITEBYTECODE=1`. The output directory contains exactly two review files: `fsar-review-raw.md` and `fsar-review.json`. The final review JSON is schema-validated on a temporary repo-layout copy with `full_scope.evaluate_execution(... require_review=True)` using a test-only repo-mode anchor copy carrying the matching review pin; the immutable snapshot itself is not modified to insert FSAR files.
