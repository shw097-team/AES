# Fresh Independent FSAR Review Request (Round 12 — split-workspace LF dual-variant + shipped-bytes anchor)

You are a NEW fresh, independent, read-only FSAR reviewer. You did not author or repair this subject and did not participate in earlier rounds. Do NOT modify anything under the workspace `AES/`, `AES-CKRS/`, or `AES-PA-ASES/` trees, and do not run finalization or write evidence there. Your only writable outputs are `fsar-raw.md` and `reviewer-output.json` in this lane directory.

## Frozen subject identity (verify independently)
- Workspace: `C:\Projects\Agent_Workspace\AES_Workspace`
- Subject: `AES/` working tree (pre-commit), build `loop1-20261224`, revision `2026.12.23-r14`
- Expected `subject_digest`: `8ca55542879d42aa0a1b9495162d409766de59bdfc8c62e9be8505f2a9dc6b45` (339 files)
- Expected `plan_digest`: `4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1`
- Expected `scope_digest`: `d899f2b86177e85d3ae3f9f3bd8113bab0b1494598321c819f1679e3cebe4759`
- Expected `oracle_digest`: `5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9`
- AES ZIP: `release/aes-1.0.0-loop1-20261224-plugin.zip`, sha256 `b81269d07c786dedee094aa313cdf6c95935750bb9cb8ee9a9feeca2c9c1b153`, 839643 bytes, 151 files
- CKRS GPT Chat ZIP (unchanged): `bad94f3e4a4dabe1a15c8c140c6f8c0a318356b8692fbc7b1b1f0a633ae31062`, 267144 bytes, 58 files, plugin.json at ZIP root
- PA Blueprint Compiler `dbd3ae6d…` (147563 bytes) / FDE Stack `900a0788…` (149091 bytes); child repos clean
- Maker context `main-aes-v1`; plan revision 13

## Defect audited and repaired
Main `1d64a46b` had two remaining LF gaps after the earlier CKRS doctor fix:
1. `binding_v1` still compared only author CRLF pins (`LOCK_MISMATCH:CKRS_MANIFEST_SHA256` / `LOCK_MISMATCH:CKRS_PLUGIN_TREE`) when the official LF CKRS ZIP was extracted into a split workspace.
2. The external trust anchor still used author working-tree TCB/plugin-dist fingerprints, so LF-normalized AES plugin-dist failed loop status (`ANCHOR_PLUGIN_TREE_MISMATCH` / `ANCHOR_ZIP_TREE_MISMATCH`).

Round-11 advisory R11-A2 is addressed: `_ckrs_dist_lock_errors` now returns structured `LOCK_MISMATCH:CKRS_MANIFEST_SHA256` when `plugin.json` is missing instead of raising `FileNotFoundError`, with a dedicated regression assertion. Round-10 blockers/advisories and R11 code invariants remain fixed.

Repairs in this subject:
- `core/AES.lock.json`: adds `plugin_manifest_lf_sha256` alongside existing raw/LF tree pins.
- `src/aes/binding_v1.py`: `_ckrs_dist_lock_errors` requires both raw and LF pins and accepts only exact pinned CRLF or exact pinned LF-normalized CKRS manifest/tree. Missing pins, mixed line endings, unknown extra files and tampering fail closed.
- `src/aes/trust_anchors.py`: adds `_entries_digest`, `zip_plugin_dist_pins`, `zip_tcb_pins`, LF normalization for `.md/.json/.py/.txt/.tsv/.yaml/.yml/.ps1/.toml`; `_tree_digest` uses the same exact-path ordering as ZIP pins (fixing a Windows case-insensitive Path sort mismatch); `verify()` validates `anchor_digest` itself (`ANCHOR_DIGEST_MISMATCH`) and cross-checks TCB raw/LF pins plus plugin-dist raw/LF pins against values recomputed from the shipped release ZIP (`ANCHOR_TCB_MISMATCH` / `ANCHOR_PLUGIN_TREE_MISMATCH`), even when a tampered anchor digest is re-sealed; it accepts TCB raw or exact LF-normalized file, and whole-tree raw or whole-tree LF plugin-dist only when ZIP member bytes match; mixed/unknown/tamper fail closed.
- `evidence/v1/process/scripts/build_anchor_v1.py`: derives TCB raw/LF and plugin-dist raw/LF pins directly from shipped release ZIP bytes, not the author tree.
- Tests: `tests/test_binding_ckrs_archive_pin.py` expanded; new `tests/test_anchor_shipped_bytes_lf.py` covers raw/LF positive, mixed tree, unknown file, TCB/plugin-dist/ZIP tamper, missing LF pins, anchor-field/anchor_digest tamper detection, and re-sealed TCB/plugin-dist pin mismatch detection against shipped ZIP bytes.
- Docs: `README.md`, `AGENTS.md`, `RELEASE-v1.0.0.md`, `HANDOFF.md`, `CLOSEOUT.md` updated for the fix and additive `v1.0.0-loop1-20261224-r2` release plan (historical loop1 Release/tag bytes remain untouched).

## Pre-finalization ordering (important)
Current full-scope ledger/binding/fsar-review/final-gate/manifest/anchor are STALE because the subject changed; this is expected before Main runs package/finalize after your ACCEPT. Do NOT treat stale artifacts as current and do NOT require `aes loop status` or full-scope acceptance tests to pass before finalization. Verify code/tests/ZIP/doctor and report ordering honestly. Main will rebuild snapshot, ledger, binding, review, final-gate, manifest, acceptance, Mission E2E and anchor after ACCEPT.

## Review scope
1. Independently recompute subject digest/count, plan, scope, oracle; verify zero `__pycache__`/`.pyc` under AES; verify release ZIP sha/bytes/files and SHA256SUMS; verify ZIP member bytes match `plugin-dist/aes` raw and confirm raw/LF anchor pin functions.
2. Inspect `binding_v1._ckrs_dist_lock_errors` and `trust_anchors.verify` for fail-closed exactness: only pinned raw or pinned whole-LF variants accepted; mixed/unknown/tamper/missing pin fails; TCB raw/LF exact; no author-tree fallback. Check `build_anchor_v1.py` really uses ZIP bytes.
3. Run read-only/bytecode-free tests with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=<AES>/src`, `python -B -m pytest -q -p no:cacheprovider --basetemp=<lane>/...`:
   - AES: `tests/test_binding_ckrs_archive_pin.py tests/test_anchor_shipped_bytes_lf.py tests/test_cli_and_isolation.py tests/test_profile_contract.py tests/test_vnext_runtime.py tests/test_dag_scope_audit.py tests/test_security_scan_hardening.py tests/test_bundle_gate_fail_closed.py tests/test_round_guard.py v1/tests/test_inner_chain_runtime_resolution.py v1/tests/test_state_machine_scope_lease_deadlock.py`
   - Doctor read-only on workspace: `python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs`
   - Optional spot-check split workspace doctor built under `<lane>/split-*` from official ZIPs via `research/aes-fullstack-1.0.0-split-lf-loop-2026-12-24/scripts/build_split_workspace.py` (raw and `--lf-normalize-aes-dist`); pre-finalization loop status may remain stale by ordering, but doctor must pass both.
4. Check docs claims do not overclaim finalization/release/attestation; claim ceiling stays TEST_ENV_ONLY and host_authenticity_verified false.

## Required outputs in this lane
1. `fsar-raw.md` — full report with independent commands/results, findings, axes, verdict, claim ceiling.
2. `reviewer-output.json` exact schema:
```json
{
  "schema_version": 1,
  "kind": "AES_V1_REVIEWER_OUTPUT",
  "profile": "FSAR",
  "reviewer_context_id": "fresh-fsar-split-lf-round12-2026-12-24",
  "maker_context_id": "main-aes-v1",
  "verdict": "ACCEPT or REJECT",
  "blocking_findings": [],
  "advisory_findings": [],
  "subject_digest": "8ca55542879d42aa0a1b9495162d409766de59bdfc8c62e9be8505f2a9dc6b45",
  "plan_digest": "4b83a34362baf38dac7821acf67ef2e6b781b67217ec31e846b335ea569c98d1",
  "oracle_digest": "5acaa1a93787f78c93d34a5df54ff975435b28bef2ada63abef4a5ad1000afd9",
  "raw_ref": "evidence/v1/review/fsar-raw.md",
  "raw_sha256": "<sha256 of your final fsar-raw.md>",
  "claim_ceiling": "TEST_ENV_ONLY",
  "host_authenticity_verified": false,
  "axes": [{"axis": "identity_and_digests", "status": "PASS", "note": "..."}]
}
```
`raw_sha256` MUST equal sha256 of the final `fsar-raw.md`. Verdict must be REJECT if any blocking finding remains.
