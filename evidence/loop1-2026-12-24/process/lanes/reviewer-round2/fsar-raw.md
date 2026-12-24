# Fresh Independent FSAR Review — AES v1.0.0 loop1 (Round 2)

**Reviewer context:** `fresh-fsar-loop1-round2-2026-12-24`  
**Maker context:** `main-aes-v1`  
**Subject:** `C:\Projects\Agent_Workspace\AES_Workspace\AES` working tree, build `loop1-20261224`  
**AMBP revision:** `2026.12.23-r14`, scope/plan revision 13  
**Review mode:** fresh independent, read-only, no repair; only this lane's `fsar-raw.md` and `reviewer-output.json` were written  
**Verdict:** **REJECT — 2 blocking findings, 3 advisory findings**

## 1. Frozen identity and integrity

I independently recomputed the frozen subject using the repository's canonical JSON/digest rules and fresh filesystem reads, without relying on any stale receipt:

| Item | Expected | Independently recomputed | Result |
|---|---|---|---|
| `subject_digest` | `843705a39992de7b519fec4cf5605f3e02cade70f138d2922ecc5efb5281cfb7` (338 files) | same, 338 files | PASS |
| plan digest / SHA-256 `AMBP/sources.json` | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | PASS |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | same; stored `contract_digest` matched | PASS |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same; stored `contract_digest` matched | PASS |
| AMBP `bundle_digest` | `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b` | same | PASS |
| AMBP `content_digest` | `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c` | same | PASS |
| AES loop1 release ZIP | `a57b9f95f29f9ba92c0a5be031bf877a63e23cb79023f9f84ea2054500a307b8`, 833475 bytes, 151 members | same, 151 members | PASS |

- AMBP `sources.json` revision is `2026.12.23-r14`; `scope.json`/`full_scope_spec.json` scope revision is 13. `full_scope_gate.py` defaults maker context to `main-aes-v1`.
- Zero `__pycache__` directories and zero `.pyc` files exist anywhere under `AES/`.
- After tests and probes, `subject_digest` was still `843705a39992de7b519fec4cf5605f3e02cade70f138d2922ecc5efb5281cfb7` with 338 files. Both child worktrees remained clean.
- No credential file was opened, copied, or printed. The push-time secret-scan CLI was not executed because it reads the external credential target; only pattern/archive scanning was run, plus read-only code inspection.
- `pyproject.toml` declares no runtime dependencies; the only dependency lock is the CI test-runner lock with exact versions and SHA-256 hashes. An installed-only temp extraction test confirmed AES adapters resolve CKRS/PA from the pinned installed plugin cache with a clean temporary `HOME`, no workspace `AES-CKRS`/`AES-PA-ASES` on `PYTHONPATH`, and no ambient site-packages source.

## 2. Pre-finalization ordering (explicit)

I treated the following as stale by the expected pre-finalization ordering and did **not** use them as current acceptance evidence:

- `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`
- `evidence/v1/review/{review.json,reviewer-output.json}` (still old subject `7c9d74d5…`, old plan `4c43ee63…`, old oracle `45ddf0b7…`)
- `evidence/v1/audits/final-gate.json`
- `DELIVERY-MANIFEST.json`, manifest-verify, and `trust-store/r14-anchor.json`

A read-only call to `v1_audit.final_gate(AES)` correctly failed closed with:

```text
ok=False status=FAIL_CLOSED audits_checked=13
blocking_findings=['REVIEW_SUBJECT_MISMATCH','REVIEW_PLAN_MISMATCH',
 'REVIEW_ORACLE_MISMATCH','REVIEW_RECEIPT_INVALID:REVIEW_SUBJECT_MISMATCH']
```

This is expected ordering, not a defect. Current-subject artifacts were independently checked:

- All 13 audit receipts (excluding intentionally stale `final-gate.json`) are `PASS`, their `receipt_digest` values verify, and each binding equals the current `{subject, plan, oracle}` triple. `summary.json` (`summary_digest 95e24d8d…`) contains 13/13 PASS.
- `evidence/v1/checker-negative-tests.json` is valid, bound to the current subject, and names all 8 cases (`baseline_pass`, `blocking_audit`, `missing_audit`, `reject_review`, `self_review`, `stale_binding`, `unsealed_review`, `wrong_profile`).
- `evidence/v1/security/secret-scan.json` records 0 findings and `exact_token_check=CHECKED`.
- Install/LKG probe, readback, and rollback receipts are `ok=true` with `claim_ceiling=TEST_ENV_ONLY`.

## 3. Round-1 blockers re-test

### Prior B01 (grant/lease expiry deadlock) — FIXED

`orchestrator._reap_expired` now expires a `GRANTED` ticket when no live `ACTIVE` + unexpired execution grant/lane lease remains. Independent SQLite probe reproduced the former intermediate window:

```text
ticket expires_at=1010, grant/lease expires_at=1006
issue_ticket(now=1007):
  waiting=None, new_ticket=True, ticket_id differs
  old ticket=EXPIRED, old grant=EXPIRED, old lease=RELEASED
```

A follow-up `issue_ticket` before granting the new ticket returned `waiting=true` with no extra ticket, so the reissued ticket is not duplicated. I also probed the merge path added for results recorded before expiry: after the grant expired, `verify_grant` returned `DENY`, `merge` returned `ok=true`, and states became ticket `MERGED`, grant `CONSUMED`, lease `RELEASED`.

The permitted state-machine regression file passed, including `test_expired_grant_before_ticket_expiry_is_reissued`.

### Prior B02 (CKRS ZIP pin) — FIXED

`binding_v1._verify_ckrs_archive_lock` now compares SHA-256 and byte length against the lock, and `build_version_matrix` also verifies the live CKRS `plugin_tree_sha256`. Independent checks:

- `build_version_matrix` + `verify_version_matrix(require_release_zip=True)` returned `errors=[]`.
- Live CKRS archive SHA and tree equal lock pins (`bad94f3e…`, `266f35a8…`).
- Rebuilt temporary CKRS ZIP with altered `README.md` bytes produced:

```text
tampered_sha=faaef8a1c7950fa82be16957b8b13828402ff446d5a30bb289a0ad20cc7a8107
errors=['LOCK_MISMATCH:CKRS_ARCHIVE_SHA256','LOCK_MISMATCH:CKRS_ARCHIVE_BYTES']
```

`aes doctor --ckrs-root …` returned `ok=true`, `v1_live_bindings.errors=[]`, and the live CKRS/PA/version matrix matched. Prior B02 is cured on the represented code paths.

### Prior B03 (DAG write scopes / ownership audit) — DATA REPAIRED, ENFORCEMENT STILL BYPASSABLE

The current DAG is materially repaired: all T138–T208 tokens resolve to existing files/directories; root `dag.tsv`, `bundle/dag.tsv`, `r14/dag.tsv`, and `sources.json#dag` agree; `validate_v1_write_scopes` returns `[]` on the current DAG and rejects the prior exact examples (`AES-CKRS`, `input corpus`, `v1/tests`, missing paths, and dual-child tokens).

However, the repaired validator/audit remain fail-open under simple equivalent forms. This is a remaining blocking defect and is detailed as R2-B01/R2-B02 below.

## 4. Blocking findings

### FSAR-R2-B01 — Ownership write-scope validator is bypassed by trailing slashes, dot segments, and directory-only scopes

**Severity:** Blocking  
**Area:** Ownership/audit / B03 remediation  
**Locator:** `AES/src/aes/v1_audit.py:333-393` (`_BROAD_V1_SCOPE_TOKENS`, `validate_v1_write_scopes`)

The validator compares raw tokens to a small exact-string broad-token set and checks `t.startswith("v1/tests/")`; it does not normalize paths, test case-insensitively (Windows), reject `.` / `./`, or require a `v1/tests/...` token to be an existing file inside `v1/tests`. Independent probes against the current frozen tree returned **zero errors** for all of these invalid/broad scopes:

```text
T198  v1/tests/                                                  -> []
T150  AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/;v1/tests/   -> []
T162  AES-PA-ASES/src/pa_ases/;v1/tests/                          -> []
T186  src/aes/;v1/tests/                                          -> []
T138  ./AMBP;v1/tests/                                            -> []
```

Each first token authorizes an entire directory (the whole `v1/tests`, CKRS runtime, PA source, AES source, or AMBP subtree), contradicting the claimed rejection of broad tokens and the requirement for exact `v1/tests/...` file scopes. `audit_single_owner` directly accepts this empty error list and emits PASS. Also, duplicate task rows collapse in `by_id` before validation, and only the last row is checked.

### FSAR-R2-B02 — `audit_single_owner` returns PASS and skips all ownership checks when `OWNERSHIP-ENFORCEMENT.json` is an empty/falsy JSON object

**Severity:** Blocking  
**Area:** Ownership/audit / fail-closed  
**Locator:** `AES/src/aes/v1_audit.py:412-498`

All ownership validation—kind/owner fields, canonical child modules, adapter checks, DAG scope validation, mirror equality, and child-CR evidence—is inside `if ownership_map:`. If `AMBP/governance/OWNERSHIP-ENFORCEMENT.json` exists but contains `{}`, the block is skipped without adding an error. Reproduced using a temporary root containing the required profile/lock/sources/scope/authority files and `{}` for the ownership file:

```text
status=PASS ok=True blocking=[]
metrics: ownership_enforcement_digest=None, capability_placements=0
```

Thus an empty valid JSON object disables the whole single-owner audit while still producing a PASS receipt. This independently defeats the B03 repair even if path normalization is fixed.

## 5. Advisory findings

### FSAR-R2-A01 — Generic-password hardening fixes the old comment-marker bypass, but only first-match-per-line is inspected and fixture markers remain substring-based

**Locator:** `AES/src/aes/security_v1.py:31-49`; `AES/scripts/secret_scan.py:62-70`

The old case (real generic assignment with a trailing fixture-word comment) is now detected. Residual edge cases remain: the loop uses `pattern.search` once per pattern per line, so a line with a fixture-marked first assignment followed by a second non-fixture assignment returns no finding; and any fixture marker appearing as a substring inside the matched value suppresses the finding. Current scans found no secrets; this is scanner hardening, not demonstrated leakage.

### FSAR-R2-A02 — Non-runtime seed `AMBP/full_scope_spec.json` retains the previous sources hash

**Locator:** `AES/AMBP/full_scope_spec.json`; packaged copy `AES/plugin-dist/aes/runtime/AMBP/full_scope_spec.json`

Both files still record `source_manifest_sha256 = 4c43ee634f0f9babfef81de5518892c8ca9f230bc42274365c6e3a7a5c328b96`, while current `AMBP/sources.json` and canonical `AMBP/full_scope/scope.json` are `4b83a343…`. No runtime or audit consumer references this seed, and root/plugin-dist copies match each other, so this is metadata drift only.

### FSAR-R2-A03 — CKRS byte-length pin enforcement is conditional

**Locator:** `AES/src/aes/binding_v1.py:169-182`

`plugin_archive_bytes` is checked only when it is an `int`; a missing or non-integer field silently skips the size error. The current lock supplies the correct integer and the SHA-256 pin already binds exact bytes, so this is defense-in-depth only.

## 6. Verification performed — commands and results

### 6.1 Permitted tests

Environment: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, per-repo `PYTHONPATH`, `python -B -m pytest -q -p no:cacheprovider -o addopts=''`.

- **AES**, final run with `--basetemp="$ws\tmp\fsarr2a"`:
  - `v1/tests/test_state_machine_scope_lease_deadlock.py`
  - `v1/tests/test_req_117_positive.py`, `v1/tests/test_req_117_negative.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_130_negative.py`
  - `tests/test_binding_ckrs_archive_pin.py`, `tests/test_dag_scope_audit.py`, `tests/test_security_scan_hardening.py`
  - `tests/test_round_guard.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`
  - `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`
  - `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`
  - `v1/tests/test_inner_chain_runtime_resolution.py`
  - **Result: 61 passed in 13.56s.**
  - An earlier run using the long sandbox temp path had 60 pass / 1 fail (`test_installed_cache_finds_packaged_pa_runtime`, Windows `WinError 206` path length). A second attempt used a shared scratch parent that was concurrently removed and therefore produced setup FileNotFoundError errors, not subject failures. The final isolated run passed cleanly.
- **AES-PA-ASES**, `--basetemp="$ws\tmp\fsarr2pa"`:
  - `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`
  - **Result: 10 passed in 0.49s.**
- **AES-CKRS**, `--basetemp="$ws\tmp\fsarr2ckrs"`:
  - `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`
  - **Result: 3 passed in 0.82s.**

The forbidden `v1/tests/test_req_130_positive.py` and any writer-of-subject tests were not run. Reviewer scratch test dirs were removed afterward.

### 6.2 State machine, fail-closed, and installed-only probes

- PA `execution.py::read_dag` rejects empty DAGs, unknown dependencies, self/cyclic dependencies, and returns a stable topological order; 10 PA tests passed.
- `final_gate` negative tests, RoundGuard legacy-terminal tests, bundle gate fail-closed tests, and inner-chain runtime-resolution tests all passed within the 61 AES tests.
- Independent installed-only temp-cache probe exited 0 and resolved CKRS `0.7.0` and PA Blueprint Compiler `0.5.0` from the extracted pinned cache under a clean `HOME`/CWD.
- Independent secret-pattern scan (no external credential touched):

```text
AES:         1718 text + 1463 ZIP members, 6 skips, 0 findings
AES-CKRS:    1774 text + 532 ZIP members,  0 skips, 0 findings
AES-PA-ASES:  514 text + 162 ZIP members,  0 skips, 0 findings
loop static:   12 text files, 0 findings
```

### 6.3 AMBP, ownership evidence, and governance

- AES `paases_bridge.verify_bundle` and PA `compiler_v1.validate_bundle_v1` both verified `AMBP/bundle` with exactly six members, `scope_state=OPEN`, and current `bundle_digest`/`content_digest`.
- Root/r14 mirror: 33 common files byte-identical, 0 differences; `sources.json`, three DAG copies, READMEs, workstream evidence, and ownership JSON all match.
- `sources.json`: 130 requirements, 208 DAG tasks, 228 acceptance cases, 130 traceability rows. All 13 read-only `v1_audit.audit_*` functions returned PASS.
- `WORKSTREAMS-EVIDENCE.tsv`: 89 rows, IDs exactly match `WORKSTREAMS.tsv`, all 89 `IMPLEMENTED_LOCAL_TESTED` with `TEST_ENV_ONLY`, 354 referenced test nodes resolve to existing files/functions, and implementation/evidence paths exist.
- `CR-REGISTER.tsv`: 20 rows all `CLOSED_V1_LOCAL_TESTED`; `CR-CLOSURE.json` has 20 matching keys; authority SHA matches; CR-V1-07/08/09/10/11/12/15 closure evidence cites existing child canonical files.
- No active `PLANNED`/`HOLD` product status was found; occurrences are historical/non-current text, negative-case language, or conditional requirement wording.
- Despite the valid current data, the ownership/audit bypasses in R2-B01/R2-B02 invalidate the claimed fail-closed ownership audit; `single-owner` PASS therefore does not cure the blocking findings.

### 6.4 Release/version/package identity

| Artifact | Independently observed | Result |
|---|---|---|
| AES loop1 ZIP | `a57b9f95…`, 833475 B, 151 members | matches release pin/GPT; byte-identical to 151/151 `plugin-dist/aes` files; all LF raw comparisons clean |
| CKRS loop1 ZIP | `bad94f3e…`, 267144 B | matches lock/GPT; 58 archive files match plugin-dist after LF normalization (dist has 67 incl. 9 tests intentionally not packaged) |
| PA compiler 0.5.0 ZIP | `dbd3ae6d…`, 147563 B | matches GPT; 53/53 files byte-identical to dist |
| PA FDE 0.4.0 ZIP | `900a0788…`, 149091 B | matches GPT; 55/55 files byte-identical to dist |
| GPT `SHA256SUMS.txt` | 5 entries (4 archives + README) | all SHA-256 values match |
| PA runtime Python digest | `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c` | matches lock, both packaged plugins, and live source |
| CKRS plugin trees | raw `266f35a8…`; LF-normalized `4d208cb9…` | both match lock |
| CKRS git identity | HEAD `426ca61a…`, tree `f96736a0…`, tag `v0.7.0-loop1-20261224`, clean | PASS |
| PA git identity | HEAD `da459e56…`, tree `c9cb77c2…`, both loop1 tags, clean | PASS |

`aes doctor --ckrs-root …` returned `ok=true` with `matrix_digest=0e68f4df…`.

### 6.5 Docs and claim boundary

README/AGENTS/HANDOFF/CLOSEOUT/RELEASE/AMBP docs are consistent on v1.0.0 loop1, child versions, digest values, local install/readback/LKG, and explicitly preserve `TEST_ENV_ONLY`, `host_authenticity_verified=false`, `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`, and CEE `DESCRIPTIVE_ONLY`. No J5/external-evaluation/host-attestation PASS overclaim was found. The only doc/metadata drift found is the non-runtime `full_scope_spec.json` advisory above.

## 7. Final verdict

**REJECT.** Prior B01 and B02 are fixed, and the current B03 DAG data is repaired, but the ownership audit remains fail-open in two independently reproduced ways:

1. `validate_v1_write_scopes` accepts broad directory scopes and a directory-only `v1/tests/` token via trailing slashes / dot segments / Windows path equivalences.
2. `audit_single_owner` returns PASS while skipping all ownership, DAG, mirror, adapter, and CR checks if `OWNERSHIP-ENFORCEMENT.json` is an empty JSON object.

Because blocking findings remain, Main must not treat this review as ACCEPT and must not run the sealed full-scope ledger or rebuild acceptance evidence from it.

**Claim ceiling:** `TEST_ENV_ONLY`  
**host_authenticity_verified:** `false`  
**Independence:** local fresh independent read-only review, not host-attested  
**Terminal state:** not written by reviewer

## 8. Key commands actually run

- `git -C AES status --short --branch`, `git -C AES log -5 --oneline --decorate`, `git -C AES diff --stat`; focused `git diff` for `orchestrator.py`.
- Python read-only recomputation of subject/plan/scope/oracle/bundle/content digests, child git resolution, CKRS raw/LF tree digests, PA runtime digest, ZIP hashes/counts, archive-vs-dist comparisons, and GPT SHA256SUMS.
- `python -B -m aes doctor --ckrs-root …`.
- Python read-only bundle verification via AES `paases_bridge.verify_bundle` and PA `compiler_v1.validate_bundle_v1`; direct 13 `v1_audit.audit_*` calls; read-only `v1_audit.final_gate(AES)`.
- Independent `security_v1.scan_files` over AES, AES-CKRS, AES-PA-ASES, plus static loop-report scan; no external credential file access.
- Temporary, auto-cleaned Python probes for: B01 expiry window, merge-after-expiry, tampered CKRS README ZIP, scope-validator path bypasses, empty ownership JSON audit bypass, A02 scanner edge cases, A03 `release_zip_path` sentinels, and installed-only cache resolution.
- Permitted pytest invocations listed in section 6.1 (`61 + 10 + 3 = 74 passed` in the final clean runs).
