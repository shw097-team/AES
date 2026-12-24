# Fresh Independent FSAR Review Request (Round 2) — AES v1.0.0 loop1

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author or repair the subject and did not participate in round 1. Do not modify any file under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable output directory is this lane directory.

## Frozen subject identity (verify independently)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- subject repo: `AES/` working tree, pre-commit, build revision `loop1-20261224`
- expected `subject_digest`: `843705a39992de7b519fec4cf5605f3e02cade70f138d2922ecc5efb5281cfb7` (338 files)
- expected `plan_digest` (sha256 `AMBP/sources.json`): `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- AMBP bundle digest: `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b`
- AMBP content digest: `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c`
- AES release ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, sha256 `a57b9f95f29f9ba92c0a5be031bf877a63e23cb79023f9f84ea2054500a307b8`, 833475 bytes, 151 members
- plan revision: 13; maker_context_id: `main-aes-v1`; revision: `2026.12.23-r14`

## Why round 2: round-1 blocking findings and Main repairs (verify each independently)
Round 1 (`lanes/reviewer/`) returned REJECT with:
- B01: grant/lease expiry before ticket expiry stranded a `GRANTED` ticket.
  Repair: `src/aes/orchestrator.py::_reap_expired` now expires `GRANTED` tickets with no live active grant+lease in the same transaction. Regression: `v1/tests/test_state_machine_scope_lease_deadlock.py::test_expired_grant_before_ticket_expiry_is_reissued`.
- B02: CKRS ZIP bytes were not compared to lock pin.
  Repair: `src/aes/binding_v1.py::_verify_ckrs_archive_lock` checks `plugin_archive_sha256` and `plugin_archive_bytes`; `build_version_matrix` also verifies CKRS `plugin_tree_sha256` against live `ckrs_tree_digest`. Regression: `tests/test_binding_ckrs_archive_pin.py`. Reproduce the prior tampered-README probe if useful: altered bytes must now produce `LOCK_MISMATCH:CKRS_ARCHIVE_SHA256`.
- B03: v1 DAG write scopes had nonexistent/broad/placeholder tokens and audit failed to detect them.
  Repair: all T138–T208 `write_scope` values in `AMBP/sources.json`, `AMBP/dag.tsv`, `AMBP/bundle/dag.tsv`, `AMBP/r14/dag.tsv` were rebuilt to existing, narrowed paths; T138 uses `tests/test_bundle_gate_fail_closed.py`; T150–161 use CKRS canonical runtime/tests; T162–173 use PA compiler/oirp/sbb canonical files/tests; T174–185 use PA FDE/assure/deliver/sbb canonical + existing AES tests; T186–197 use AES control files + existing tests; T198–208 use concrete AMBP/script/evidence/test paths. `v1_audit.validate_v1_write_scopes` now rejects broad/placeholder/traversal/nonexistent tokens, requires exact `v1/tests/...`, rejects dual-child scopes, requires canonical child/control owner per family, and checks root/bundle/r14/sources DAG equality. Regression: `tests/test_dag_scope_audit.py`.
Advisories also repaired: A01 AMBP README checker-negative wording updated to 8 named cases; A02 generic-password exemption now inspects only the matched credential value (not any comment marker) in `security_v1.py` + `secret_scan.py` with regression test; A03 `trust_anchors.release_zip_path` now fails closed to a nonexistent sentinel when release-pin is missing/invalid/unsafe.
Ripple updates: `AMBP/sources.json`, scope/oracle digests, bundle/content digests, `src/aes/full_scope.py` constants, `src/aes/v1_audit.py` bundle digest expectation, lock/profile/docs/CR register/READMEs were synchronized; `AMBP/governance/CR-REGISTER.md` retains historical CR-AES-001..029 lineage; `AMBP/r14/` mirror matches root. Capability routing raw/consumption digests and `evidence/vnext/e2e` were refreshed.

## Current pre-finalization ordering (expected)
The formal FSAR receipt must exist before Main executes the sealed full-scope ledger. Therefore `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`, `evidence/v1/review/{review.json,reviewer-output.json,fsar-raw.md}`, `evidence/v1/audits/final-gate.json`, `DELIVERY-MANIFEST.json`, manifest-verify and `trust-store/r14-anchor.json` are still from the previous round / stale by expected ordering. Main will rebuild them only after your ACCEPT. Do not treat stale artifacts as current; note this ordering explicitly. Already current: audits/summary (13/13 PASS) + checker-negative receipt + secret scan (0 findings) bound to the current subject, release ZIP/GPT/plugin-dist, install/LKG probe.

## Review scope
1. Recompute all expected digests; verify 338 files, no `__pycache__`/`.pyc` under AES, and no PyPI/ambient fallback. Check no secrets; never read/print the credential file.
2. Verify B01/B02/B03 fixes and regressions above, and look for regressions or bypasses the fixes may have introduced (state machine, binding, ownership/audit).
3. Inspect substantive loop1 changes (not version-only): child runtime fail-closed pinned resolution; AES thin adapters; state machine; fail-closed `final_gate`, bundle gate, RoundGuard, loop audit; security scan hardening; AMBP executable verification, root/r14 mirror, workstream evidence, CR child canonical closure, ownership audit; PA topological DAG; PA/CKRS product CLIs; plugin packaging/runtime; docs/claim ceiling (`TEST_ENV_ONLY`, `host_authenticity_verified=false`, no J5/external-eval overclaim).
4. Child identities/worktrees:
   - CKRS HEAD `426ca61ab1258d45b0c65bbc0167d47887e9972b`, tag `v0.7.0-loop1-20261224`, tree `f96736a019701df39037f569ab0902a97f342eec`; plugin tree `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`; LF tree `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`; ZIP sha `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`.
   - PA HEAD `da459e56521005cfeb932fa2b881402e6799a4a2`, tags `pa-ases-blueprint-compiler-v0.5.0-loop1-20261224`, `pa-ases-fde-stack-v0.4.0-loop1-20261224`, tree `c9cb77c281519719f88f60124200d8d8df161c64`; compiler ZIP sha `dbd3ae6dc02b7b6d8f36c79f5eab37890e53fa57657a93b96db6b8d2bb6edb89`; FDE ZIP sha `900a0788f1ac8b72cce87dab5f2421b544cc18e42dce0fd0fab19c612481dd3c`; runtime payload sha `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c`.
   Both child worktrees must be clean.
5. Read-only tests permitted (use `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, per-repo PYTHONPATH, `-B -m pytest -q -p no:cacheprovider --basetemp=...`): all listed in prior request plus `tests/test_binding_ckrs_archive_pin.py`, `tests/test_dag_scope_audit.py`, `tests/test_security_scan_hardening.py`, `tests/test_dag_scope_audit.py`, `tests/test_round_guard.py`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_{positive,negative}.py`, `v1/tests/test_req_130_negative.py`, `tests/test_bundle_gate_fail_closed.py`, `v1/tests/test_inner_chain_runtime_resolution.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`; PA `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; CKRS `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` (writes tracked audits) or anything that writes AES/plugin-dist.
   Known environment limitation: two `tests/test_vnext_pa_integration.py` strict tests fail because Windows sandbox ACL principal `CodexSandboxUsers` exists on temp paths; not a subject defect unless a code-level trust bug is found.

## Required outputs in this lane directory
1. `fsar-raw.md` — full report, commands/outputs, findings, explicit verdict, claim ceiling.
2. `reviewer-output.json` — exact schema:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-round2-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "843705a3...",
  "plan_digest": "4b83a343...",
  "oracle_digest": "5acaa1a9...",
  "raw_ref": "evidence/v1/review/fsar-raw.md",
  "raw_sha256": "<sha256 of fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY",
  "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`raw_sha256` MUST equal sha256 of final fsar-raw.md. Do not set ACCEPT if any blocking finding remains. Return concise verdict summary with blocking/advisory counts and paths.
