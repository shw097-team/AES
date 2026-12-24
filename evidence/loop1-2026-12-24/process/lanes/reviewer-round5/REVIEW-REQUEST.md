# Fresh Independent FSAR Review Request (Round 5 — README/AGENTS refactor) — AES v1.0.0 loop1

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author/repair the subject and did not participate in Rounds 1–4. Do not modify anything under `AES/`, `AES-CKRS/`, or `AES-PA-ASES/`. Your only writable outputs are in this lane directory.

## Frozen subject identity (verify independently)
- workspace: `C:\Projects\Agent_Workspace\AES_Workspace`; subject: `AES/` working tree (pre-commit), build `loop1-20261224`
- expected `subject_digest`: `75ab1f25704f127890a7b9c5e9ea8e6b8549633d2c95e3571c5b2fedb71f7c72` (338 files)
- expected `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- AMBP bundle/content: `4e0ae29859211e2defa45867e18bfd9ad203f78dac995849845e756d6dfbac9b` / `97ba39a8522bbbd99a2ac5f449518a1df80bdf99fc28ef55f746e3e36e8ad93c`
- current AES loop1 ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, sha256 `aad9f6181b0e8011e7fff75a8a9b3d1c81df6a7351e71ca47dfd580d41c565de`, 837187 bytes, 151 files
- plan revision 13; maker_context_id `main-aes-v1`; revision `2026.12.23-r14`

## What changed since Round 4 (which ACCEPTed subject 7ce756db…)
Main was asked to fully refactor repo-root `README.md` and `AGENTS.md` for the upgraded AES full-stack loop1 kit and promotion/release workflow. Only these instructions/docs changed in-subject; code, AMBP, tests, lock, release-pin semantics are materially the same loop1 build. Because README is packaged into AES plugin-dist, the AES loop1 ZIP was rebuilt (new sha above). Current-subject `evidence/v1/audits/*` + summary + `checker-negative-tests.json` and `security/secret-scan.json` were refreshed. Other artifacts (full-scope ledger/review/acceptance/anchor/manifest/remote-readback) are stale by expected pre-finalization ordering and must not be treated as current.

## Review scope (blocking if real defect)
1. Recompute all digests independently; verify subject digest/338 files, zero `__pycache__`/`.pyc` under AES.
2. Review the rewritten `AES/README.md` and `AES/AGENTS.md` for factual accuracy, completeness, ownership/fail-closed invariants, promotion/release workflow, correct artifact names, claim ceiling (`TEST_ENV_ONLY`, host false, no J5/external evaluation overclaim), and consistency with actual code/AMBP/evidence. Check both root docs have no stale claims and no forbidden active tokens (`CANDIDATE`, `UNVERIFIED`, `PLANNED`, `HOLD`).
3. Verify loop1 substantive code/state-machine/fail-closed/security/AMBP/ownership behavior and prior R1–R4 blocking fixes remain present (spot-check regressions and permitted tests).
4. Check release/package consistency: AES ZIP 151 members vs plugin-dist; PA/CKRS zips and child commits/tags/clean worktrees as before; CKRS GPT Chat ZIP structure (`plugin.json` at root, version/buildRevision 0.7.0/loop1-20261224, 58 files, 267144 bytes, sha `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`).
5. Permitted read-only tests (PYTHONDONTWRITEBYTECODE=1, PYTHONUTF8=1, per-repo PYTHONPATH, `-B -m pytest -q -p no:cacheprovider --basetemp=...`): `tests/test_dag_scope_audit.py`, `tests/test_binding_ckrs_archive_pin.py`, `tests/test_security_scan_hardening.py`, `tests/test_bundle_gate_fail_closed.py`, `tests/test_round_guard.py`, `tests/test_vnext_runtime.py`, `tests/test_release_v070.py`, `tests/test_ambp_r8_upgrade.py::test_r8_tree_pin_reconciliation`, `tests/test_ambp_r10_upgrade.py::test_r10_sources_bundle_and_docs` (not `test_r10_dop_and_no_hold` as it invokes stale loop status), `v1/tests/test_state_machine_scope_lease_deadlock.py`, `v1/tests/test_req_107_{positive,negative}.py`, `v1/tests/test_req_116_positive.py`, `v1/tests/test_req_117_{positive,negative}.py`, `v1/tests/test_req_130_negative.py`, `v1/tests/test_inner_chain_runtime_resolution.py`; PA `tests/test_execution_dag_toposort.py tests/test_v1_cli_consumption.py tests/test_v1_ownership_modules.py`; CKRS `plugin-dist/ckrs/tests/test_knowledge_cli.py plugin-dist/ckrs/tests/test_knowledge_v1.py`. Do NOT run `v1/tests/test_req_130_positive.py` or anything writing AES/plugin-dist.
   Known environment limitation: Windows sandbox ACL principal `CodexSandboxUsers` causes strict-gate ACL trust failures in PA tests; not a subject defect unless code-level bug.

## Required outputs here
1. `fsar-raw.md` — complete report with commands/results, findings, explicit verdict, claim ceiling.
2. `reviewer-output.json` exact schema consumed by package_review_v1:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-loop1-round5-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "75ab1f25...",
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
