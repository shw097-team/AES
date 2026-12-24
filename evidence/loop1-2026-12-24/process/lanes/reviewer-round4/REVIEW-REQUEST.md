# Fresh Independent FSAR Review Request (Round 4) — AES v1.0.0 loop1

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author/repair the subject and did not participate in Rounds 1–3. Do not modify anything under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable outputs are in this lane directory.

## Frozen subject identity (verify independently)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`; subject: `AES/` working tree (pre-commit), build revision `loop1-20261224`
- expected `subject_digest`: `7ce756db9f3536f185a4abf63b25484f6393fdfc5ca96ca2f1401ba8165c8ad3` (338 files)
- expected `plan_digest` (sha256 `AMBP/sources.json`): `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- AMBP bundle digest: `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`; content digest: `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c`
- AES release ZIP `release/aes-1.0.0-loop1-20261224-plugin.zip`: sha256 `9ad45293dcb8425dce201ffb1b64cc6e248a9b7a3430cde7791703e79c400cab`, 835396 bytes, 151 members
- plan revision 13; maker_context_id `main-aes-v1`; revision `2026.12.23-r14`

## Round-3 findings and repairs (verify independently)
Round 3 (`lanes/reviewer-round3/`) returned REJECT with 2 blockers + 1 advisory; Rounds 1–2 blockers were confirmed fixed.
- **FSAR-R3-B01**: duplicate DAG rows collapsed via dict comprehension before validation, allowing an unvalidated broad row; malformed IDs skipped.
  Repair: `validate_v1_write_scopes` now iterates every row, rejects malformed/non-`T<digits>` IDs and duplicate task IDs, validates each duplicate row's scope too, and returns errors. DAG mirror/sources comparisons now use `_dag_signature` (sorted tuples preserving duplicates) rather than dicts. Regression: `tests/test_dag_scope_audit.py::test_validate_v1_write_scopes_rejects_duplicate_and_malformed_rows`.
- **FSAR-R3-B02**: non-empty ownership map with omitted/empty mandatory sections (`aes_adapters`, `capability_owners`, `child_domain_crs`, `owners.AES={}`) skipped checks and returned PASS.
  Repair: `validate_ownership_map` extracted and called unconditionally; requires non-empty typed `authority_order`, `single_owner_scope`, `owners`, `capability_owners`, `aes_adapters`, `child_domain_crs`, `shared_harness`, `effective_scope_policy`; each owner has role/root (AES allowed_prefixes; children runtime_root + non-empty canonical_modules); all 6 required adapters with path + non-empty forbidden_tokens and real content check; all 6 adapter capacities + child modules present in capability_owners; all 7 required child-domain CR keys with existing child paths and CR-register closure citations; non-object JSON returns structured failure. Added `knowledge_cli`/`assure_v1` capability owners. Regression: `tests/test_dag_scope_audit.py::test_validate_ownership_map_requires_all_mandatory_sections` plus existing empty-map integration test.
- **FSAR-R3-A01**: Windows trailing-dot path aliases passed canonical check.
  Repair: canonical token check rejects any path segment ending in `.` or space (and double slash/backslash/`./`/`..`/absolute/drive); regression probes added for `v1/tests/test_req_107_positive.py.` and `src/aes/v1_audit.py.;v1/tests/test_req_107_positive.py`.

## Pre-finalization ordering (expected)
Formal FSAR receipt must exist before Main runs the sealed full-scope ledger; thus `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`, `evidence/v1/review/*`, `evidence/v1/audits/final-gate.json`, `DELIVERY-MANIFEST.json`, manifest-verify, and `trust-store/r14-anchor.json` are stale-by-ordering and must not be treated as current. Current-subject audits (13/13 PASS), checker-negative (8 cases), secret scan (0 findings), release/ZIP/plugin-dist, install/LKG probe are refreshed.

## Review scope
1. Recompute all digests; verify 338 files, zero `__pycache__`/`.pyc` under AES; no secrets (never touch credential file).
2. Re-test R3-B01 duplicate/malformed DAG end-to-end probes and R3-B02 partial-map/adapter bypass probes; also verify prior B01/B02/B03 and R2 fixes remain fixed. Look for bypasses/regressions.
3. Review loop1 substance and regressions: child runtime fail-closed resolution/thin AES adapters; state machine (PA DAG topological sort, expiry reaper including GRANTED-ticket orphan closure, merge-after-expiry, plan scope canonicalization/revise, effect scope/attempt/round, MISSION acceptance cleanup); fail-closed final_gate sealed FSAR, bundle gate, RoundGuard, loop audit; secret scanner; AMBP governance/mirror/workstream/CR/ownership; PA/CKRS product CLIs + packaged runtime; docs/claim ceiling (`TEST_ENV_ONLY`, host false, no J5/external-eval overclaim).
4. Child identities: CKRS HEAD `426ca61ab1258d45b0c65bbc0167d47887e9972b` tag `v0.7.0-loop1-20261224` tree `f96736a019701df39037f569ab0902a97f342eec`, plugin tree `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`, LF tree `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`, ZIP sha `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`; PA HEAD `da459e56521005cfeb932fa2b881402e6799a4a2` tags both loop1 tags, tree `c9cb77c281519719f88f60124200d8d8df161c64`, compiler ZIP `dbd3ae6dc02b7b6d8f36c79f5eab37890e53fa57657a93b96db6b8d2bb6edb89`, FDE ZIP `900a0788f1ac8b72cce87dab5f2421b544cc18e42dce0fd0fab19c612481dd3c`, PA runtime digest `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c`. Both child worktrees clean.
5. Permitted read-only tests (PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1, per-repo PYTHONPATH, `-B -m pytest -q -p no:cacheprovider --basetemp=...`): `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_{positive,negative}.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_117_{positive,negative}.py`, `v1/tests/test_req_130_negative.py`, `v1/tests/test_inner_chain_runtime_resolution.py`; PA `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; CKRS `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` or anything writing AES/plugin-dist.
   Known environment limitation: two `tests/test_vnext_pa_integration.py` strict tests fail because Windows sandbox ACL principal `CodexSandboxUsers` exists on temp paths; not a subject defect unless a code-level trust bug is found.

## Required outputs here
1. `fsar-raw.md` — complete report, commands/outputs, findings, explicit verdict, claim ceiling.
2. `reviewer-output.json` exact schema:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-round4-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "7ce756db...",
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
