# Fresh Independent FSAR Review Request — AES v1.0.0 loop1

You are a fresh, independent, read-only FSAR reviewer for the AES full-stack loop1 delivery. You did not author or repair the subject. Do not modify any file under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable output directory is this lane directory.

## Frozen subject identity (verify independently; do not trust this note alone)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- subject repo: `AES/` (working tree, pre-commit)
- expected `subject_digest`: `23116c38fe0918ba2ced6b38fbd2b419a26fc2572410f7254fefd7735c6ad13b` (336 files)
- expected `plan_digest` = sha256(`AMBP/sources.json`): `620638b402e86fefec1651fcb41d3333de86177866b590ae07f192a9c7644fed`
- expected `oracle_digest`: `b685faa2522ce241b135fd73ea7f4a87e48bb57538c4ceb8da9397d296d5ed43`
- expected `scope_digest`: `1a8374b5212c9d24a40fb77881694d85d26aa263b097ccb73e6dd3e038964d8d`
- plan revision: 13
- maker_context_id: `main-aes-v1`
- revision: `2026.12.23-r14`

## Environment
Use PowerShell and:
```powershell
$ws='C:\Projects\Agent_Workspace\AES_Workspace'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
$env:PYTHONPATH="$ws\AES\src"
Set-Location "$ws\AES"
```
For pytest use `-B -m pytest -q -p no:cacheprovider --basetemp="$ws\tmp\pt_reviewer"`.

## Current pre-finalization state (expected; not a reason to guess)
The formal fresh FSAR review receipt must exist before Main may execute the single sealed full-scope ledger (`package_review_v1.py`). Therefore `evidence/r14/full-scope/{ledger.json,binding.json,acceptance-result.json,fsar-review.json}`, `evidence/v1/review/review.json`, `evidence/v1/audits/final-gate.json`, `DELIVERY-MANIFEST.json`, manifest-verify, and `trust-store/r14-anchor.json` are still from the previous round / stale by expected ordering. Main will rebuild those only after your ACCEPT. Do not accept stale evidence as current; state this ordering explicitly in your report.

Already rebuilt and inspectable:
- AES `release/aes-1.0.0-loop1-20261224-plugin.zip`, `core/release-pin.json`, `plugin-dist/aes/`, `gpt-upgrade-2026-12-24-v100-loop1/`, install/LKG probe evidence.
- AES-CKRS and AES-PA-ASES commits/tags listed below; both worktrees clean.
- `evidence/v1/audits/*.json` + `summary.json` bound to current subject (13/13 PASS), `evidence/v1/checker-negative-tests.json`, `evidence/v1/security/secret-scan.json` (0 findings).
- `AMBP/WORKSTREAMS-EVIDENCE.tsv` (89 rows), `AMBP/governance/OWNERSHIP-ENFORCEMENT.json`, root/r14 mirror sync, v1 verification nodes, CR closure child paths.

## What to review (blocking if real defect)
1. Recompute subject/plan/oracle/scope digests and verify they match the request; check no `__pycache__`/`.pyc` under AES.
2. Inspect the loop1 code changes vs prior commit (`git -C AES diff` / recent files). Verify real substantive upgrades, not version-only:
   - `src/aes/child_runtime.py` fail-closed pinned child resolution; AES adapters thin; PA/CKRS canonical implementations.
   - State machine: dependency deadlock (PA `execution.py` topological order), lease/grant/ticket release & expiry (`orchestrator.py`, `plan_registry.py`, `effects_v2.py`, `round_guard.py`), scope case/duplicate/order normalization, attempt binding. Look for regressions/security holes and verify tests `v1/tests/test_state_machine_scope_lease_deadlock.py`, `AES-PA-ASES/tests/test_execution_dag_toposort.py`.
   - Fail-closed: `v1_audit.final_gate` sealed FSAR receipt, `paases_bridge` bundle gate, `round_guard` legacy terminal, `loop_audit` RCC/AMBP bundle, tool coverage.
   - Security: `security_v1.py`, `scripts/secret_scan.py` patterns + ZIP member scanning; verify no secret leakage in repo/logs; never read/print the credential file.
   - AMBP governance: `AMBP/sources.json` verification executable, `dag.tsv` write scopes, root/r14 mirror consistency, `CR-REGISTER.tsv` / `CR-CLOSURE.json` child canonical closure, `WORKSTREAMS-EVIDENCE.tsv`, bundle digest `ead9c3c4aebb15fd4d93d1fe95b67778fa17eba42fd51dd06ea5254ba63176b5`, content digest `bf61e197290e471af869e9ca5f6b6ff532c20f477ed093866de6423730d05bae`. Note historical narrative may contain `PLANNED`/`HOLD` words in earlier requirements/negative cases; decide whether any active status remains.
   - Release/version consistency: AES 1.0.0 loop1 zip sha `040ad70c2a5bc78e7c18c420f92bef7bd453614411167782be30d6952daad69e` (verify actual), PA compiler 0.5.0 loop1 zip sha `dbd3ae…`, FDE 0.4.0 loop1 zip sha `900a07…` (verify actual files), CKRS 0.7.0 loop1 zip sha `bad94f…`; child commits/tags:
     - AES-CKRS HEAD `426ca61ab1258d45b0c65bbc0167d47887e9972b` tag `v0.7.0-loop1-20261224`, tree pin `266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b`, LF-normalized tree `4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`
     - AES-PA-ASES HEAD `da459e56521005cfeb932fa2b881402e6799a4a2` tags `pa-ases-blueprint-compiler-v0.5.0-loop1-20261224`, `pa-ases-fde-stack-v0.4.0-loop1-20261224`; runtime payload sha `72b36cf54d988930f648d4498b486cf12605280e2b77282b4d87109bf2fcc35c`.
   - Docs: README/AGENTS/HANDOFF/CLOSEOUT/RELEASE-v1.0.0 and AMBP README/goal/entry/ownership are consistent with loop1 facts; no overclaim of host attestation/J5/external evaluation; claim ceiling TEST_ENV_ONLY, host_authenticity_verified=false.
3. Read-only tests you may run: `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_117_{positive,negative}.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_130_negative.py`, `tests/test_vnext_runtime.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_security_scan_hardening.py`, `tests/test_round_guard.py`, `v1/tests/test_inner_chain_runtime_resolution.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_orchestration.py::test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding`; in `AES-PA-ASES`: `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; in `AES-CKRS`: `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` (it writes tracked audits). Do not run anything that writes `AES/` or `plugin-dist/`.
   Known environment limitation: two `tests/test_vnext_pa_integration.py` strict tests fail in this sandbox because a Windows ACL principal `CodexSandboxUsers` exists on temp paths; treat as environment limitation if reproduced, not a subject defect, unless you find a code-level trust bug.

## Required outputs in this lane directory
1. `fsar-raw.md` — complete review report in Chinese or English, including commands actually run, outputs summary, blockers/advisories, claim ceiling, and explicit verdict.
2. `reviewer-output.json` — exact schema consumed by `package_review_v1.py`:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "23116c...",
  "plan_digest": "620638...",
  "oracle_digest": "b685fa...",
  "raw_ref": "evidence/v1/review/fsar-raw.md",
  "raw_sha256": "<sha256 of fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY",
  "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`axes` must be a non-empty array of named axes with status `PASS`/`ADVISORY` etc; include at least identity, ownership/inner-chain, state machine, fail-closed/security, AMBP/governance, release/versions/docs, and pre-finalization ordering. `raw_sha256` MUST equal sha256 of the final `fsar-raw.md`. Do not set `verdict=ACCEPT` if you have any blocking finding; list every blocking finding.
Return a concise summary to the parent including verdict, number of blocking/advisory findings, and file paths.
