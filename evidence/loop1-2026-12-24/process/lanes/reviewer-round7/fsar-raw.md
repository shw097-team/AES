# Fresh Independent FSAR Review — Round 7 (CKRS Official LF ZIP Doctor Fix)

- Reviewer context: `fresh-fsar-loop1-round7-2026-12-24`
- Maker context: `main-aes-v1`
- Profile: `FSAR`
- Subject workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- Subject: `AES/` working tree (pre-commit), build `loop1-20261224`, AMBP `2026.12.23-r14`
- Independence: fresh read-only reviewer; did not author, repair, or participate in Rounds 1–6
- Claim ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- Verdict: **ACCEPT**
- Blocking findings: **0**
- Advisory findings: **1**

## 1. Frozen Subject Identity and Digest Reconstruction

I independently reconstructed the subject digest from `git ls-files -co --exclude-standard`
using the exclusion rules in `AES/scripts/full_scope_gate.py::subject_digest`, then sealed the
current `AMBP/full_scope/scope.json` and `oracle-lock.json` with `aes.full_scope`.

Results:

| Item | Independently computed value | Expected | Result |
|---|---|---|---|
| `subject_digest` | `d7f638ad4a2e61c72369d46cf665874caffb5ec29856f5effd6eb1c44eaf69bc` | same | MATCH |
| Subject file count | `338` | `338` | MATCH |
| `plan_digest` (raw SHA-256 of `AMBP/sources.json`) | `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1` | same | MATCH |
| `scope_digest` | `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759` | same | MATCH |
| `oracle_digest` | `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9` | same | MATCH |
| Scope/oracle internal contract seals | both `true` | valid | PASS |

Additional checks:

- `AES/` contains zero `__pycache__` directories and zero `.pyc` files.
- Recomputing the subject digest after all permitted tests returned the identical digest and
  `338` files.
- `git status --short` shows the expected pre-commit working-tree changes, including the
  doctor/profile LF pin changes in `core/profiles/aes-joint.json`, `src/aes/cli.py`,
  `src/aes/orchestration.py`, `src/aes/child_runtime.py`, tests, and rebuilt package/evidence
  mirrors. No unexpected source modifications were observed.

## 2. Doctor/Profile LF Pin Repair Inspection

Code reviewed in `core/profiles/aes-joint.json`, `src/aes/orchestration.py`,
`src/aes/cli.py`, `src/aes/child_runtime.py`, `tests/test_cli_and_isolation.py`,
`tests/test_profile_contract.py`, and `v1/tests/test_inner_chain_runtime_resolution.py`.

Confirmed invariants:

1. `core/profiles/aes-joint.json` pins:
   - raw tree: `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`
   - LF-normalized tree: `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`
2. `orchestration.load_profile` requires the LF field to equal the hard-coded
   `CKRS_V050_PLUGIN_TREE_LF`; a missing or modified LF pin raises `PROFILE_INVALID`.
3. `cli._check_live_ckrs` requires all of:
   - observed `name == "ckrs"`
   - observed `version == expected_version`
   - observed `runtime_dependency_on_pa_ases is False`
   - observed tree is exactly the raw pinned tree **or** exactly the LF pinned tree
   It maps the raw match to `tree_variant=null` and the LF match to
   `tree_variant="LF_NORMALIZED_OFFICIAL_ZIP"`; unknown trees remain `BINDING_MISMATCH`.
4. `child_runtime._ckrs_tree_digest` normalizes text line endings and excludes tests/caches;
   `resolve_ckrs_root` uses that digest only after candidate pin validation, so equivalent
   CRLF and LF pinned CKRS trees are not reported as ambiguous.

## 3. Independent Runtime Reproduction (Read-Only Against Real Trees)

Real CKRS CLI and AES doctor were run against the two existing trees:

1. CRLF author/plugin-dist checkout:
   - Path: `C:\Projects\Agent_Workspace\AES_Workspace\AES-CKRS\plugin-dist\ckrs`
   - `scripts/ckrs.py version` reported `name=ckrs`, `version=0.7.0`,
     `plugin_tree_sha256=266f35a8...`, `runtime_dependency_on_pa_ases=false`.
   - `python -B -m aes doctor --root ...\AES --ckrs-root ...\plugin-dist\ckrs` returned
     `ok=true`, status `VERIFIED_READBACK`, `tree_variant=null`.
2. Official LF ZIP extraction:
   - Path: `C:\Projects\Agent_Workspace\AES_Workspace\tmp\ckrs_zip_repro`
   - Verified this directory contains exactly the same `58` files, with zero byte
     differences, as `AES-CKRS/releases/ckrs-0.7.0-loop1-20261224-skills-plugin.zip`.
   - `scripts/ckrs.py version` reported `plugin_tree_sha256=4d208cb9...`.
   - `python -B -m aes doctor --root ...\AES --ckrs-root ...\tmp\ckrs_zip_repro`
     returned `ok=true`, status `VERIFIED_READBACK`,
     `tree_variant="LF_NORMALIZED_OFFICIAL_ZIP"`.

`doctor` also verified the profile, AMBP bundle (`4e0ae298...`), and v1 live bindings
(`PASS`) in both runs.

## 4. Fail-Closed Negative Matrix and Tampered Profile Checks

Using an auto-cleaned temporary fake CKRS CLI and the unchanged AES CLI, I exercised:

| Scenario | Doctor/helper result | Exit code |
|---|---|---|
| exact raw pinned tree (`266f35...`) | `ok=true`, `VERIFIED_READBACK`, `tree_variant=null` | 0 |
| exact LF pinned tree (`4d208c...`) | `ok=true`, `VERIFIED_READBACK`, `tree_variant=LF_NORMALIZED_OFFICIAL_ZIP` | 0 |
| correct name/version, unknown tree | `ok=false`, `BINDING_MISMATCH`, `tree_variant=UNKNOWN` | 1 |
| correct name/tree, wrong version `0.6.2` | `ok=false`, `BINDING_MISMATCH` | 1 |
| wrong name `evil`, correct version/LF tree | `ok=false`, `BINDING_MISMATCH` | 1 |
| correct identity, `runtime_dependency_on_pa_ases=true` | `ok=false`, `BINDING_MISMATCH` | 1 |
| correct name/version, missing tree field | `ok=false`, `BINDING_MISMATCH` | 1 |

Profile LF pin checks:

- Removing `ckrs_plugin_tree_lf_sha256`: `load_profile` raises
  `AESError(code="PROFILE_INVALID")`; `doctor` exits `1` with
  `profile.ok=false`, `profile.error=PROFILE_INVALID`.
- Replacing `ckrs_plugin_tree_lf_sha256` with `"0" * 64`: same fail-closed result.

No fail-open regression was observed for the frozen profile or for any tested LF pin,
tree, version, name, or runtime-dependency case.

## 5. README/AGENTS, Prior Loop-1 Fixes, and Current Evidence

- Read `AES/README.md` and `AES/AGENTS.md` in full. Both remain aligned with AES
  `1.0.0`, AMBP `2026.12.23-r14`, build `loop1-20261224`, CKRS `0.7.0`, PA
  Blueprint `0.5.0` / FDE `0.4.0`, single-Owner/Main canonical writer, no fourth
  runtime/planner/ledger, child ownership boundaries, historical immutability, and
  `TEST_ENV_ONLY` / non-host-attested claim ceilings.
- Current-subject audit summary has 13 checks and all are `ok=true`; its binding equals
  the verified subject/plan/oracle digests.
- `evidence/v1/checker-negative-tests.json` is `status=PASS`, `ok=true`, zero blocking
  findings, and bound to the verified subject/plan/oracle digests.
- `evidence/v1/security/secret-scan.json` has `findings_count=0` and empty `findings`.
- `evidence/v1/delivery/install-probe.json` has `ok=true` and `TEST_ENV_ONLY`.
- Per the request, the pre-finalization full-scope ledger/review/acceptance/manifest/anchor/
  remote-readback artifacts were treated as stale for current-subject acceptance and were
  not used as evidence of current acceptance.
- The permitted regression tests cover the prior Round 4/5/6 areas (state-machine expiry
  and scope/lease handling, negative acceptance cases, round guard, DAG/ownership scope
  audit, bundle fail-closed behavior, archive pinning, security scan hardening, inner-chain
  resolution); all executed successfully.

## 6. Release and Child Repository Identity

| Artifact/check | Result |
|---|---|
| AES loop1 ZIP `AES/release/aes-1.0.0-loop1-20261224-plugin.zip` | `837587` bytes; SHA-256 `06966bd2e2033f5a6972ba3e1ba35e2b442d2f2423890b1f1798f4437f792013` |
| AES ZIP inventory | `151` files, all under `aes/`; zero cache/bytecode entries; byte-for-byte equal to `AES/plugin-dist/aes`; no missing/extra plugin-dist files |
| AES GPT copy | identical SHA-256 and bytes; `core/release-pin.json` matches `837587`, `151`, `06966bd2...` |
| CKRS GPT ZIP `ckrs-0.7.0-loop1-20261224-skills-plugin.zip` | `267144` bytes; SHA-256 `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`; `58` files; root `plugin.json` |
| CKRS ZIP content | root has `plugin.json`, `dependencies.json`, `README.md`, `scripts`, `skills`, `config`; no tests/cache; `version=0.7.0`, `buildRevision=loop1-20261224`; in-memory exact tree digest `4d208cb9...` (matches LF pin) |
| CKRS GPT copy / child repo | GPT copy identical; child `AES-CKRS` HEAD `426ca61ab1258d45b0c65bbc0167d47887e9972b`, tree `f96736a019701df39037f569ab0902a97f342eec`, tag `v0.7.0-loop1-20261224`, clean worktree; both match `AES.lock.json` |
| PA ZIPs | Blueprint `147563` bytes / `dbd3ae6d...`; FDE `149091` bytes / `900a0788...`; `53` and `55` entries; each has root `runtime.json`; GPT copies identical; both match `AES.lock.json` |
| PA child repo | HEAD `da459e56521005cfeb932fa2b881402e6799a4a2`, tree `c9cb77c281519719f88f60124200d8d8df161c64`, tags for Blueprint 0.5.0 / FDE 0.4.0 loop1, clean worktree; `pa_runtime_digest` `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c` matches lock |
| `gpt-upgrade-2026-12-24-v100-loop1/SHA256SUMS.txt` | all archive entries and README hash (`b6bb6cf0...`) match actual files |
| `plugin-dist/aes` source sync | source, scripts, README, profile, and lock copies have zero hash differences from `AES/` |

## 7. Permitted Read-Only Test Runs

Environment used: `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, per-repo
`PYTHONPATH`, `python -B -m pytest -q -p no:cacheprovider --basetemp=<short temp dir>`.
All temp test directories were outside the subject and were removed after each run.

- AES batch (75 tests):
  `tests/test_cli_and_isolation.py`, `tests/test_profile_contract.py`,
  `v1/tests/test_inner_chain_runtime_resolution.py`, `tests/test_vnext_runtime.py`,
  `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`,
  `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`,
  `tests/test_round_guard.py`, `tests/test_release_v070.py`,
  `v1/tests/test_state_machine_scope_lease_deadlock.py`,
  `v1/tests/test_req_130_negative.py`
  → **75 collected, 75 passed, exit 0**.
  Note: an initial attempt using the very deep default sandbox temp path hit Windows
  `WinError 206` filename/path-length errors in test fixture creation; rerunning with a
  short temp `--basetemp` under `C:\Users\user\AppData\Local\Temp` passed all 75 tests.
  This is an environment path-length artifact, not a subject failure.
- PA batch (`PYTHONPATH=...\AES-PA-ASES\src`):
  `tests/test_execution_dag_toposort.py`, `tests/test_v1_cli_consumption.py`,
  `tests/test_v1_ownership_modules.py`
  → **10 collected, 10 passed, exit 0**.
- CKRS batch (`PYTHONPATH=...\AES-CKRS\plugin-dist\ckrs\scripts`, workdir `AES-CKRS`):
  `plugin-dist/ckrs/tests/test_knowledge_cli.py`,
  `plugin-dist/ckrs/tests/test_knowledge_v1.py`
  → **3 passed in 0.84s, exit 0**.
- Prohibited `v1/tests/test_req_130_positive.py` was not run; nothing under
  `AES/`, `AES-CKRS/`, or `AES-PA-ASES/` was written by the reviewer. After tests:
  zero `__pycache__`/`.pyc` in `AES/`, child git worktrees clean, subject digest unchanged.

## 8. Findings and Verdict

### Blocking findings

None.

### Advisory findings

1. **ADV-R7-01 — unvalidated shadow `ckrs_product_pin` in profile/doctor path.**
   `orchestration.load_profile` validates `plugin_bindings`,
   `ckrs_plugin_tree_sha256`, and the new `ckrs_plugin_tree_lf_sha256`, but does not
   validate the profile's `ckrs_product_pin.version` / `.tree_sha256`;
   `cli._check_live_ckrs` prefers those shadow fields over the validated top-level
   fields when computing `expected_version` / `expected_tree`. In an isolated temp
   profile test, changing only `ckrs_product_pin` to `version=9.9.9`,
   `tree_sha256="b"*64` still passed `load_profile`, and `_check_live_ckrs` returned
   `ok=true` / `VERIFIED_READBACK` against a matching fake CKRS CLI. This is
   pre-existing behavior and does not affect the frozen profile or the LF-specific
   regression checks above, so it is advisory; recommend rejecting or ignoring the
   shadow fields (and validating `ckrs_product_pin` against the same hard-coded
   pins).

## 9. Claim Ceiling and Limitations

This review is local, independent-in-process FSAR evidence only:
`TEST_ENV_ONLY`, `host_authenticity_verified=false`, and
`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`. It does not claim external evaluation, J5,
host signatures, or production attestation. It does not treat pre-finalization
full-scope acceptance artifacts as current. No credential files were read or
modified.

**Final verdict: ACCEPT (0 blocking findings, 1 advisory finding).**
