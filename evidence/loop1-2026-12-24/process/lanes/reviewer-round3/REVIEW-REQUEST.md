# Fresh Independent FSAR Review Request (Round 3) — AES v1.0.0 loop1

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author/repair the subject and did not participate in Rounds 1 or 2. Do not modify anything under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable outputs are in this lane directory.

## Frozen subject identity (verify independently)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`; subject: `AES/` working tree (pre-commit), build revision `loop1-20261224`
- expected `subject_digest`: `ee998429369587f4f9b646fcef025201ddede71100906334a85f69126cbdfb8a` (338 files)
- expected `plan_digest` (sha256 `AMBP/sources.json`): `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- AMBP bundle digest: `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`; content digest: `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c`
- AES release ZIP `release/aes-1.0.0-loop1-20261224-plugin.zip`: sha256 `94116842e5b409cc1fd42503ad9e2f48d220ce6990dbf5342f020acfa7d946fe`, 834030 bytes, 151 members
- plan revision 13; maker_context_id `main-aes-v1`; revision `2026.12.23-r14`

## Round-2 blocking findings and repairs (verify independently)
Round 2 (`lanes/reviewer-round2/`) returned REJECT with 2 blockers; previous Round-1 B01/B02 were confirmed fixed and B03 data accepted.
- **FSAR-R2-B01**: `validate_v1_write_scopes` accepted trailing-slash/dot/directory-only broad scopes.
  Repair: `src/aes/v1_audit.py` now requires canonical relative POSIX tokens (rejects backslashes, `./`, trailing slash, `..`, absolute/drive, `//`, non-normal forms), rejects broad tokens after normalization, requires every `v1/tests/...` token to be an existing regular file, and rejects directory-valued scopes except the explicit narrow output/package allowlist (`evidence/v1/{knowledge,sbb,prefab,audits,delivery,security,process}`, `evidence/r14/full-scope`, `plugin-dist/aes`, `gpt-upgrade-2026-12-24-v100-loop1`). Round-2 probes `T198=v1/tests/`, `T150=AES-CKRS/.../ckrs_runtime/;v1/tests/`, `T162=AES-PA-ASES/src/pa_ases/;v1/tests/`, `T186=src/aes/;v1/tests/`, `T138=./AMBP;v1/tests/` must now return errors; regression added in `tests/test_dag_scope_audit.py::test_validate_v1_write_scopes_rejects_normalization_bypasses`.
- **FSAR-R2-B02**: empty `OWNERSHIP-ENFORCEMENT.json` (`{}`) skipped all ownership validation and returned PASS.
  Repair: `audit_single_owner` now runs the ownership block whenever the map is not None and explicitly emits `OWNERSHIP_ENFORCEMENT_EMPTY`; regression `tests/test_dag_scope_audit.py::test_audit_single_owner_fails_closed_on_empty_ownership_map` writes `{}` into a temp root and expects FAIL_CLOSED.
Round-2 advisories also repaired: A01 generic password scanning now uses `finditer` (all matches per line) and only ignores values beginning with a delimiter-separated fixture marker (`SYNTHETIC-` etc.) in both `security_v1.py` and `scripts/secret_scan.py`, with new regression tests; A02 `AMBP/full_scope_spec.json` updated to current sources hash `4b83...`; A03 CKRS archive byte-length pin is now mandatory (missing/non-int errors `LOCK_MISSING:CKRS_ARCHIVE_BYTES`).

## Current pre-finalization ordering (expected)
The formal FSAR receipt must exist before Main executes the sealed full-scope ledger. Thus `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`, `evidence/v1/review/*`, `evidence/v1/audits/final-gate.json`, `DELIVERY-MANIFEST.json`, manifest-verify and `trust-store/r14-anchor.json` are stale by expected ordering and must NOT be treated as current. Current-subject artifacts already refreshed: `evidence/v1/audits/*` (13/13 PASS) + summary, `checker-negative-tests.json` (8 cases), `security/secret-scan.json` (0 findings), release ZIP/GPT/plugin-dist, install/LKG probe.

## Review scope (blocking if real defect)
1. Independently recompute all digests; verify 338 files, no `__pycache__`/`.pyc` under AES; no secrets (never read/print credential file).
2. Re-test Round-2 blockers and prior Round-1 B01/B02/B03; verify new regressions pass and look for bypasses/regressions.
3. Review loop1 substance (not version-only): child runtime fail-closed pinned resolution + thin AES adapters; state machine (DAG topological order, expiry reaper, merge, plan scope set canonicalization/revise, effect scope/attempt, MISSION acceptance release); fail-closed final_gate sealed FSAR, bundle gate, RoundGuard, loop audit; secret scan; AMBP executable verification, root/r14 mirror, workstream evidence, CR child canonical closure, strict ownership audit; PA/CKRS product CLIs and packaged runtime; docs and claim ceiling (`TEST_ENV_ONLY`, `host_authenticity_verified=false`, no J5/external-eval overclaim).
4. Child identities: CKRS HEAD `426ca61ab1258d45b0c65bbc0167d47887e9972b` tag `v0.7.0-loop1-20261224` tree `f96736a019701df39037f569ab0902a97f342eec`, plugin tree `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`, LF tree `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`, ZIP sha `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`; PA HEAD `da459e56521005cfeb932fa2b881402e6799a4a2` tags both loop1 tags, tree `c9cb77c281519719f88f60124200d8d8df161c64`, compiler ZIP `dbd3ae6dc02b7b6d8f36c79f5eab37890e53fa57657a93b96db6b8d2bb6edb89`, FDE ZIP `900a0788f1ac8b72cce87dab5f2421b544cc18e42dce0fd0fab19c612481dd3c`, PA runtime digest `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c`. Both child worktrees clean.
5. Read-only permitted tests (PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1, per-repo PYTHONPATH, `-B -m pytest -q -p no:cacheprovider --basetemp=...`): `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_{positive,negative}.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_117_{positive,negative}.py`, `v1/tests/test_req_130_negative.py`, `v1/tests/test_inner_chain_runtime_resolution.py`; PA `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; CKRS `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` or anything writing AES/plugin-dist.
   Known environment limitation: two `tests/test_vnext_pa_integration.py` strict tests fail because Windows sandbox ACL principal `CodexSandboxUsers` exists on temp paths; not a subject defect unless code-level trust bug.

## Required outputs here
1. `fsar-raw.md` — full report with commands/outputs, findings, explicit verdict, claim ceiling.
2. `reviewer-output.json` exact schema:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-round3-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "ee998429...",
  "plan_digest": "4b83a343...",
  "oracle_digest": "5acaa1a9...",
  "raw_ref": "evidence/v1/review/fsar-raw.md",
  "raw_sha256": "<sha256 of fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY",
  "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`raw_sha256` MUST equal sha256 of final `fsar-raw.md`. Do not ACCEPT if any blocking finding remains. Return concise verdict summary with blocking/advisory counts and paths.
