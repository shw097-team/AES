# Fresh Independent FSAR Review Request (Round 7 — CKRS official LF ZIP doctor fix)

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author/repair the subject and did not participate in Rounds 1–6. Do not modify anything under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable outputs are in this lane directory.

## Frozen subject identity (verify independently)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`; subject: `AES/` working tree (pre-commit), build `loop1-20261224`
- expected `subject_digest`: `d7f638ad4a2e61c72369d46cf665874caffb5ec29856f5effd6eb1c44eaf69bc` (338 files)
- expected `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- AES loop1 ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, sha256 `06966bd2e2033f5a6972ba3e1ba35e2b442d2f2423890b1f1798f4437f792013`, 837587 bytes, 151 files
- plan revision 13; maker_context_id `main-aes-v1`; revision `2026.12.23-r14`

## What changed since Round 6 (which ACCEPTed subject 49b810fe…)
Main audited the reported CKRS official ZIP LF vs doctor CRLF tree-pin mismatch and reproduced a real defect:
- `aes doctor --ckrs-root <official CKRS ZIP extract>` returned `ok=false / BINDING_MISMATCH / tree_variant=UNKNOWN`: extracted ZIP is LF, CKRS CLI reports pinned LF tree `4d208cb9…`, but doctor only compared profile raw tree `266f35a8…` (CRLF author checkout).
- Repair (in-subject):
  1. `core/profiles/aes-joint.json` adds `ckrs_plugin_tree_lf_sha256 = 4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb`.
  2. `src/aes/orchestration.py` adds `CKRS_V050_PLUGIN_TREE_LF` and requires profile LF pin to match it (missing/tampered fails profile loading).
  3. `src/aes/cli.py::_check_live_ckrs` accepts only exact raw pinned tree OR exact LF-normalized pinned tree, with name/version/runtime dependency checks; unknown trees still fail `BINDING_MISMATCH`; `tree_variant` distinguishes `None` (raw checkout) vs `LF_NORMALIZED_OFFICIAL_ZIP`.
  4. `tests/test_cli_and_isolation.py` adds official LF tree accepted regression; `tests/test_profile_contract.py` adds missing/tampered LF pin negative regression.
  5. `v1/tests/test_inner_chain_runtime_resolution.py` from Round-6 fix remains: CKRS uniqueness uses LF-normalized tree digest (no false ambiguity between CRLF plugin-dist and LF local ZIP).
- Audit report: `research/aes-fullstack-1.0.0-operational-loop-2026-12-24/evidence/ckrs-lineending-audit/report.md` + raw doctor logs and CKRS version logs. AES ZIP rebuilt with new sha above. Current-subject audits/checker-negative/secret scan refreshed; full-scope ledger/review/acceptance/manifest/anchor/remote-readback are stale by expected pre-finalization ordering and must not be treated as current.

## Review scope
1. Recompute all digests; verify 338 files, zero `__pycache__`/`.pyc` under AES.
2. Independently inspect the doctor/profile fix: verify raw CRLF checkout and official ZIP LF tree both pass `VERIFIED_READBACK` with correct `tree_variant`, unknown/wrong tree/version/name still `BINDING_MISMATCH`, missing/tampered LF profile pin fails closed, and no fail-open regression. If useful, reproduce doctor against `tmp/ckrs_zip_repro` and `AES-CKRS/plugin-dist/ckrs`.
3. Confirm README/AGENTS refactor and all prior loop1 fixes remain intact; spot-check Round 4/5/6 blocking areas and release/package identity (CKRS GPT ZIP `bad94f3e…` 58 files plugin.json at root; AES ZIP 151 files vs plugin-dist; PA ZIPs + child worktrees clean).
4. Permitted read-only tests (PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1, per-repo PYTHONPATH, `-B -m pytest -q -p no:cacheprovider --basetemp=...`): `tests/test_cli_and_isolation.py`, `tests/test_profile_contract.py`, `v1/tests/test_inner_chain_runtime_resolution.py`, `tests/test_vnext_runtime.py`, `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_release_v070.py`, `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_130_negative.py`; PA `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; CKRS `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` or anything writing AES/plugin-dist.
   Known environment limitation: Windows `CodexSandboxUsers` ACL causes PA strict-gate trust failures; not a subject defect unless code-level bug.

## Required outputs here
1. `fsar-raw.md` — complete report with commands/results, findings, verdict, claim ceiling.
2. `reviewer-output.json` exact schema:
```json
{
  "schema_version": 1, "kind": "AES_V1_REVIEWER_OUTPUT", "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-round7-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT", "blocking_findings": [], "advisory_findings": [],
  "subject_digest": "d7f638ad...", "plan_digest": "4b83a343...", "oracle_digest": "5acaa1a9...",
  "raw_ref": "evidence/v1/review/fsar-raw.md", "raw_sha256": "<sha256 of fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`raw_sha256` MUST equal sha256 of final `fsar-raw.md`. Do not ACCEPT if any blocking finding remains. Return concise verdict summary with blocking/advisory counts and paths.
