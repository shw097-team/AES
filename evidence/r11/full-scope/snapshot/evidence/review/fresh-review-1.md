# Fresh Review 1 — AES v0.1.0 First Usable Candidate

**Date:** 2026-12-19 (Asia/Taipei)
**Review type:** fresh-context, read-only structural/local audit (staging snapshot)
**Subject:** `C:\Projects\Agent_Workspace\PA-ASES_ES_Workspace\AES-build-2026.12.19\repo`

## 1. Verdict

**FAIL** for **"first usable AES candidate"** (not a formal release).

The CLI, profile and AMBP bundle are usable (`aes doctor` exit 0), but at the audited snapshot the acceptance/evidence claims are not supported: the reviewer's pytest run exited 1, the stored pytest receipt is stale (64 vs 73 tests), T11/T12 are pre-checked without the required review/readback artifacts, and multiple normative contract checks are missing or overstated. Under `AMBP/GOAL.md` success criteria (tests pass; real evidence; readback/rollback), the candidate cannot yet be accepted as truthfully PASS.

## 2. Scope & what was actually run

- Read: `README.md`, `AGENTS.md`, `AMBP/GOAL.md`, `AMBP/MASTER-BLUEPRINT.md`, `AMBP/blueprint/04-implementation-verification.md`, `AMBP/acceptance/cases.tsv`, `AMBP/openspec/changes/build-aes/{proposal.md,design.md,tasks.md,specs/aes/spec.md}`, `AMBP/governance/CR-REGISTER.md`, `core/profiles/aes-joint.json`, `src/aes/*.py`, `tests/*.py`, `evidence/e2e/e2e-summary.json`, `evidence/e2e/ckrs-binding-receipt.json`, plus evidence/script/doc presence checks.
- `PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider` → **exit 1**, **73 tests collected: 72 passed, 1 failed**. Failure: `tests/test_evidence_acceptance.py::test_loop_log_bounded_and_complete_stages` (`evidence/loop/LOOP-LOG.md` missing at the moment of this run).
- `PYTHONPATH=src python -B -m aes doctor` → **exit 0**; profile OK; AMBP bundle OK (`files_verified=6`, `bundle_digest=211287ecc55ba2868e98eeca613b96d42c33762994a08e6ef39f63e0d8ebaa0b`).
- Read-only regex secret scan over the repo → 0 high-signal credential hits.
- Snapshot time: **2026-12-19T16:34:19+08:00**. The staging tree was being written concurrently during the audit (`LOOP-LOG.md`, `secret-scan.json`, `EVIDENCE-MAP.md` appeared during review). Findings reflect the available snapshot; the reviewer did not re-run pytest after those concurrent writes.

## 3. Findings

| ID | Sev | File:line | Evidence | Why it matters | Minimal fix |
|---|---|---|---|---|---|
| F1 | P0 | `AMBP/openspec/changes/build-aes/tasks.md:95-104`; `AMBP/acceptance/cases.tsv:15-19`; `AMBP/blueprint/04-implementation-verification.md:8,76`; `README.md:73-75` | T11 and T12 are checked `[x]`, and AC-14/16/17 are `PASS_TESTED`, yet at snapshot: `evidence/review/fresh-review-1.md` did not exist (this report is the first), `DELIVERY-MANIFEST.json` absent, `evidence/delivery/push-readback.json` absent, `docs/LOOP-REPORT.md` absent, and no `.git` directory is present in this staging copy. AC-18 remains `HOLD` while T12 claims push/readback complete. The checked tasks also claim "6 test modules" (`tasks.md:89`) while 8 test modules exist. | Acceptance/checklist state is not evidence-backed. This is a governance-integrity failure, not a cosmetic doc issue, and makes the candidate's PASS claims non-auditable. | Revert unsupported `[x]`/`PASS_TESTED` entries to `HOLD`/`PLANNED`; run the fresh review, regenerate delivery manifest, and record real readback (or mark `UNVERIFIED`) before re-checking T11/T12. Correct test-module count and refresh receipts against current files. |
| F2 | P1 | `tests/test_evidence_acceptance.py:26-27`; `evidence/tests/pytest-receipt.json:6-8`; `evidence/tests/pytest-full.txt` (64 dots); `AMBP/blueprint/04-implementation-verification.md:8,76` | Stored receipt/JUnit record **64 tests, 0 failures**; current suite has **73 tests**. Reviewer's single run exited **1** (72 passed / 1 failed) because `evidence/loop/LOOP-LOG.md` was absent at run time. Docs claim "73 tests all pass". | The stored "all green" evidence does not cover the current test suite, and the documented PASS_TESTED status is unsupported by current raw output. | Once the evidence tree is stable, rerun `pytest` with `PYTHONPATH=src`, save full stdout/stderr/exit code/JUnit/receipt, and update the documented counts; do not claim PASS from stale 64-test evidence. |
| F3 | P1 | `src/aes/round_guard.py:63-72,202-225,273-278` | `effects` is keyed by global `effect_id` only; `effect_begin` validates the requested mission exists but never checks `row["mission_id"] == mission_id`. Calling `effect_begin("e1", "m2", "a")` after `e1` was APPLIED under `"m1"` returns `reused: true` for `m2`; other states also operate across missions. `effect_status` has no mission scope. | Effect identity is not mission-bound. A second mission can inherit another mission's APPLIED/UNKNOWN/retry state or mutate its effect row, defeating the single-mission state guard. | Scope effect lookup/locking by mission (e.g. PK `(mission_id, effect_id)` or reject any row whose `mission_id` differs) and include mission ownership in all effect operations; add a cross-mission negative test. |
| F4 | P1 | `src/aes/round_guard.py:228-241`; `src/aes/cli.py:112,230-231` | `effect_complete(effect_id, attempt_id=None)` permits omitting `attempt_id`; the stale-attempt check is skipped when `None`, so an `IN_FLIGHT` effect can be marked `APPLIED` without proving the current attempt. CLI `--attempt-id` is optional. | Violates REQ-AES-006 ("only the current attempt may complete") and weakens effect reconciliation safety. | Require a non-empty `attempt_id` for `effect complete` (Python API and CLI) and always compare it to the stored attempt; add a negative test for omitted attempt. |
| F5 | P1 | `src/aes/orchestration.py:312-340` (dead branch at `327-328`) | `validate_lanes(..., ckrs_full=True)` never requires `read_only=true`; `if lane.get("read_only") is False and not ckrs_full: pass` does nothing. Lanes with `read_only: false` and `canonical_writer: false` pass when scopes are disjoint. REQ-AES-007 requires CKRS full 2–4 **read-only** lanes. | A writer-capable lane can be accepted in the CKRS full matrix, violating the single-writer/isolation boundary. | When `ckrs_full` is true, reject any lane with `read_only is not True` (and ensure required role rules); add negative tests for missing/false `read_only`. |
| F6 | P1 | `src/aes/ckrs_bridge.py:55-70,87-88`; `evidence/e2e/ckrs-binding-receipt.json:21-28` | Activation/completion verification only compares self-declared `receipt_sha256` fields between `research-gate.json` and `host-activation.json` / `host-completion.json`. It never hashes `receipt_ref` artifacts (which are absent from `evidence/external/ckrs-run-2026-12-19/`) and never checks their existence. `brief_sha_matches_card` / `execplan_sha_matches_card` become true when the card field is `None`. Yet receipt reports `activation_receipt_bound=true`, `completion_receipt_bound=true`, `run_binding_verified=true`. | The structural receipt claims hash-bound activation/completion receipts that are not actually verified. This overstates binding evidence even within the acknowledged `TEST_ENV_ONLY` scope. | Require `receipt_ref` files to exist and verify their SHA-256 against the gate/activation/completion values; require explicit non-null `brief_sha256` matches or report them as unknown/false; add tamper tests for coordinated metadata edits and missing receipt files. |
| F7 | P2 | `src/aes/cee.py:483-506` | CEE uses an ordinary percentile bootstrap: resample means, sort, and index `(alpha/2)`/`(1-alpha/2)` with clamping. REQ-AES-009 (`spec.md:109,120`) requires a **bias-corrected** bootstrap CI lower bound >0. | The implemented decision rule differs from the normative preregistered method; a PASS could be justified by a different confidence interval than the one specified. | Implement the specified bias-corrected (BC/BCa) bootstrap or explicitly amend the spec to percentile bootstrap; add a deterministic test against known numbers. |

### Checked and not material

- AMBP bundle digest/member verification is valid: `aes doctor` exit 0; `bundle.json` / 6 members verify; tamper and unexpected-member tests pass.
- Runtime isolation passed the reviewed test suite: no `pa_ases` / `ckrs` imports and no sourced workspace paths in `src/aes`.
- Round guard happy-path semantics tested by the suite (3-round cap, early stop, UNKNOWN terminal, strategy cap, UNKNOWN reconcile, one NOT_APPLIED retry) passed; remaining issues are F3/F4.
- No secrets/credential material observed in the reviewed files; `evidence/security/secret-scan.json` reports 0 findings (84 files), and reviewer regex scan found none.

## 4. Honest-limits checklist

- [x] `1+1>2` / quality / speed / token superiority: **`NOT_PROVEN`**. Only a CEE **synthetic** demo exists (`evidence/e2e/cee-synthetic-demo.json` explicitly marked synthetic); no real matched study or Owner-authorized data has been run.
- [x] Native Plan E2E: **`NOT_PROVEN`**. Host probe is caller-supplied and `plan_available=false`; only `portable_execplan_fallback` / `LIMITED` is claimed; `host_authenticity_verified=false`.
- [x] CKRS binding: **structural/local `TEST_ENV_ONLY`** (`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`), not host attestation; receipt coverage has the F6 gap.
- [x] PA-ASES remains `PRODUCT_HOLD` / J5 pending; AES v0.1.0 is only `FIRST_USABLE_CANDIDATE`; no `PRODUCT_QUALIFIED`, `DELIVERED`, `CLOSED`, or formal release is claimed.
- [x] CKRS v0.6.1 license remains `PENDING`; original PA-ASES/CKRS workspaces are read-only inputs.
- [x] No secrets in repo/log/docs/argv observed; credential handling not exercised against live services in this review.
- [ ] Tasks/acceptance checkbox honesty: **NOT satisfied at snapshot** (F1/F2).
- [ ] Full contract conformity: **NOT satisfied at snapshot** (F3–F7).
- [x] Staging tree changed concurrently during review; findings are a point-in-time snapshot and must be rechecked after Main regenerates evidence.

## 5. Review statement

**TEST_ENV_ONLY structural/local review; reviewer is not formal signer; no formal qualification or J5 claimed.**
