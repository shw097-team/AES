# Fresh Review 2 — AES v0.1.0 Candidate (Post-Fix Recheck)

**Date:** 2026-12-19
**Review type:** fresh-context, read-only local audit
**Subject:** `C:\Projects\Agent_Workspace\AES_Workspace\AES` (HEAD `8684c3f4d37bf34fc6542e716273f9639b832f02`, tree `b78d5b6d3348862a7c8894e8d5a3a4dc1f769b90`, branch `main`, remote `https://github.com/shw097-team/AES.git`)
**Mode:** read-only (no writes into AES_Workspace; only this report written)

## 1. Verdict

**FAIL** — the F3–F7 contract fixes and the local 77-test evidence are real and verified, but **one P1 delivery-integrity defect remains**: the pushed commit `8684c3f` is not the reviewed tree.

At audit time `git status` in `AES_Workspace\AES` shows:

- `M DELIVERY-MANIFEST.json` (rebuilt 16:43:14 +08, after the 16:41:57 commit and 16:42:31 push readback)
- `M src/aes/evidence.py` (the `.git` exclusion fix in `build_manifest`/`verify_manifest`)
- `M tests/test_manifest_bundle.py` (regression test for `.git` exclusion)
- `?? evidence/delivery/` (`push-readback.json`, created 16:42:31, never committed)

The committed/pushed `DELIVERY-MANIFEST.json` in `8684c3f` has `file_count=110` and **lists `.git/*` files**. On a clean archive of `HEAD` (`git archive HEAD` → temp dir), `verify_manifest` returns **`ok=false`, `file_count_manifest=110`, `files_verified=92`, `missing=18` (`.git/config`, `.git/HEAD`, `.git/hooks/*`, …)**. So a fresh clone of the pushed candidate fails its own manifest verification, lacks `evidence/delivery/push-readback.json`, and lacks the `.git`-skip fix. The working-tree manifest (93 files) verifies only because of uncommitted changes.

This directly weakens F1/F2 closure (push/readback and manifest claims) and AC-AES-18. Fix is small and mechanical (see §5).

## 2. What ran / observed

All commands run in `C:\Projects\Agent_Workspace\AES_Workspace\AES` unless noted.

| Check | Command | Observed | Exit |
|---|---|---|---|
| Pytest (once) | `$env:PYTHONPATH="$PWD\src"; python -B -m pytest -q -p no:cacheprovider` | **77 passed**, 0 failed/error/skipped (8 test modules: test_cee, test_ckrs_bridge, test_cli_and_isolation, test_evidence_acceptance, test_manifest_bundle, test_orchestration, test_profile_contract, test_round_guard) | **0** |
| Doctor | `python -B -m aes doctor` | `ok:true`; profile `aes-joint` 0.1.0; `ambp_bundle.ok=true`, `bundle_digest=5eee036e7efd919cdd0483642f4ad9a0ae7cee881372f3227c21eb7324491911`, `revision=2026.12.19-r1`, `files_verified=6`; `limitations=["doctor is read-only and structural; no host attestation or formal qualification"]` | **0** |
| Manifest verify (working tree) | `verify_manifest("DELIVERY-MANIFEST.json",".")` | `ok=true`, `file_count=93`, `files_verified=93`, missing/unlisted/hash_mismatch/bytes_mismatch/unsafe/errors all empty; includes `evidence/delivery/push-readback.json` | 0 |
| Manifest verify (pushed HEAD, clean archive) | `git archive HEAD` to temp + HEAD `evidence.py` | **`ok=false`**, `manifest=110`, `verified=92`, `missing=18` (`.git/*`) | 0 (result false) |
| Git state | `git status --porcelain`, `git rev-parse HEAD HEAD^{tree}` | HEAD `8684c3f…`, tree `b78d5b6…`; **3 modified + 1 untracked dir** (see §1) | — |
| Stored test evidence | read `evidence/tests/{pytest-receipt.json,pytest-full.txt,junit.xml}` | receipt: 77 tests, 0 failures, 0 errors, 0 skipped, 7.117 s, `scope=TEST_ENV_ONLY_LOCAL`; junit: tests=77 errors=0 failures=0 skipped=0; stdout: 77 dots | — |
| Push readback | read `evidence/delivery/push-readback.json` | local/remote/ls-remote all `8684c3f…`, tree `b78d5b6…`, `commit_matches/tree_matches/ls_remote_matches=true`, `repo=shw097-team/AES`, branch `main` | — |
| Isolation / imports | grep `src/aes/*.py` for `pa_ases`/`ckrs` imports | only docstring mention `src/aes/paases_bridge.py:1`; no runtime imports (`test_cli_and_isolation.py` covers) | — |
| Secret scan receipt | read `evidence/security/secret-scan.json` | 0 findings, 89 files, patterns aws_key/bearer_header/ghp/github_pat/private_key/EXACT_LOCAL_TOKEN; no credential material seen in files I read | — |

Note: `python -B -m compileall -q src tests` was attempted and returned 1 with `PermissionError` writing `__pycache__` (repo is read-only for this reviewer); this is a write-permission artifact, not a code error. `pytest` (with `-B`) compiled/imported all modules cleanly.

## 3. F1–F7 closure table

| ID | Sev | Claim verified? | Evidence locator | Residual |
|---|---|---|---|---|
| F1 | P0 | **Partially closed** | `tasks.md:95-104` T11/T12 now unchecked `[ ]`; `docs/LOOP-REPORT.md` exists (8.5 KB); `DELIVERY-MANIFEST.json` 93 files; `evidence/delivery/push-readback.json` exists; `evidence/review/fresh-review-1.md` exists; docs counts say 77 tests / 8 modules (`04-implementation-verification.md:18,76,82`, `LOOP-REPORT.md:24,41`, `README.md`); bundle digest `5eee036e…` matches doctor | **P1 open**: pushed commit `8684c3f` ≠ reviewed tree (`.git`-skip fix, test, 93-file manifest, push readback all uncommitted; HEAD manifest 110 files fails on clean archive). AC-AES-18 remains `HOLD` while `04-implementation-verification.md:8,59` still says "AC-AES-18 於 push readback 後更新" — stale wording; AC-18 should only flip after clean-clone readback. |
| F2 | P1 | **Closed (local)** | `evidence/tests/pytest-receipt.json` (77/0/0/0, 7.117 s, `TEST_ENV_ONLY_LOCAL`), `junit.xml` (tests=77, failures=0, errors=0, skipped=0), `pytest-full.txt` (77 dots); reviewer's own run 77 passed exit 0 | Same P1 as F1: pushed HEAD's manifest/evidence differ from working tree. |
| F3 | P1 | **Closed** | `src/aes/round_guard.py:202-207` `_effect(..., mission_id)` raises `EFFECT_MISSION_MISMATCH`; `222-223` `effect_begin` rejects row owned by other mission; `238-248,255-262,268-287` complete/unknown/reconcile/status accept optional `mission_id` and reject mismatch; `tests/test_round_guard.py:205` cross-mission negative (begin/complete/status) | None |
| F4 | P1 | **Closed** | `round_guard.py:240-242` rejects non-str/blank `attempt_id` with `ATTEMPT_REQUIRED`; `246-247` compares stored attempt (`STALE_ATTEMPT`); `cli.py:108,112,117` `--attempt-id required=True` for begin/complete/unknown; `test_round_guard.py:205` asserts `None` and `""` both `ATTEMPT_REQUIRED` | None |
| F5 | P1 | **Closed** | `src/aes/orchestration.py:327-328` `if ckrs_full and lane.get("read_only") is not True: raise AESError("LANES_READ_ONLY", ...)`; dead `pass` branch gone; negative tests in `tests/test_orchestration.py` (`with pytest.raises(AESError)` on `read_only` variants) | None |
| F6 | P1 | **Closed (structural TEST_ENV_ONLY)** | `src/aes/ckrs_bridge.py:55-93`: `receipt_ref` must be safe relative path, file must exist, `sha256_file == receipt_sha256` for activation and completion; `brief_sha256` strict equality for goal-card+execplan vs `brief.json` (raises `CKRS_BINDING_INVALID`, no `None` pass); `evidence/external/ckrs-run-2026-12-19/host-receipt-activation.json` (5664 B) and `host-receipt-completion.json` (6252 B) present; `evidence/e2e/ckrs-binding-receipt.json` shows `activation_receipt_ref_verified=true`, `completion_receipt_ref_verified=true`, `host_authenticity_verified=false`, `acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`; tests `test_ckrs_bridge.py::test_bind_rejects_missing_or_tampered_receipt_ref_files`, `::test_bind_rejects_missing_brief_binding_on_card` | Receipt still asserts only structural file/hash binding, not host attestation (honestly labeled). |
| F7 | P2 | **Closed (spec amended)** | `AMBP/openspec/changes/build-aes/specs/aes/spec.md:109` now requires "interaction percentile paired bootstrap CI 下界 >0（deterministic seed 由 preregistration 固定）" — no longer "bias-corrected"; `src/aes/cee.py:483-506` implements percentile paired bootstrap with `random.Random(prereg["seed"])`, 2000 resamples; deterministic test `tests/test_cee.py:365 test_deterministic_percentile_bootstrap_constant_interactions`; remaining "bias-corrected" strings only in historical `evidence/review/fresh-review-1.md` and `evidence/loop/LOOP-LOG.md:47,53` (history preserved, correct) | None |

## 4. New findings (introduced or left)

| ID | Sev | Location | Evidence | Minimal fix |
|---|---|---|---|---|
| N1 | **P1** | git index/worktree vs `DELIVERY-MANIFEST.json`, `src/aes/evidence.py`, `tests/test_manifest_bundle.py`, `evidence/delivery/` | Pushed `8684c3f` manifest has 110 files including `.git/*`; clean-archive `verify_manifest` → `ok=false`, 18 missing (`.git/config` etc.); working tree has 3 modified + `?? evidence/delivery/`; push readback (16:42:31) predates manifest rebuild (16:43:14) and HEAD commit (16:41:57) does not contain any of them | 1) Commit `src/aes/evidence.py`, `tests/test_manifest_bundle.py`, `evidence/delivery/push-readback.json` (or regenerate after push); 2) rebuild `DELIVERY-MANIFEST.json` from the clean committed tree (push readback either excluded from manifest or regenerated after push); 3) commit + push; 4) re-run `git ls-remote` readback against the new HEAD and verify `verify-manifest` on a clean clone of that HEAD. |
| N2 | P2 | `AMBP/blueprint/04-implementation-verification.md:8,59`; `AMBP/acceptance/cases.tsv` AC-AES-18 | Text says AC-AES-18 "於 push readback 後更新" while `push-readback.json` exists (but uncommitted) and AC-18 is still `HOLD` | After N1 fix, update AC-18 and the two doc lines with the final readback commit/sha; keep `HOLD` if remote CI/readback not verifiable. |
| N3 | P2 | `docs/EVIDENCE-MAP.md:14`; `evidence/security/secret-scan.json` | EVIDENCE-MAP says `test_ckrs_bridge.py（6 tests）` but file now has **8** tests; secret scan `files_scanned=89` while manifest is **93** files (scan ran 16:40:03 before push readback/final files) | Correct count to 8 and re-run secret scan on final frozen tree (expect 0). |

No new P0 found. F3–F7 changes did not weaken existing guards; full suite still passes (77 tests).

## 5. Honest-limits checklist

- [x] `1+1>2` / quality / cost / speed superiority: **`NOT_PROVEN`** — only synthetic CEE demo (`evidence/e2e/cee-synthetic-demo.json`, marked synthetic); no real study.
- [x] Native Plan E2E: **`NOT_PROVEN`** — host probe `plan_available=false`, portable ExecPlan fallback / `LIMITED`; `host_authenticity_verified=false`.
- [x] CKRS binding: structural `LOCAL_TEST_ENV_ONLY_STRUCTURAL` (`host_authenticity_verified=false`) — file/hash consistency only, not host attestation or research quality.
- [x] PA-ASES remains `PRODUCT_HOLD` / J5 pending; AES v0.1.0 is `FIRST_USABLE_CANDIDATE` only; no `PRODUCT_QUALIFIED`/`DELIVERED`/`CLOSED`/formal release claimed (README.md:5,83; LOOP-REPORT.md:5,12-15,57,62; spec.md:157).
- [x] CKRS v0.6.1 license `PENDING`; AES LICENSE `PENDING`; original workspaces read-only.
- [x] No secrets/credentials observed in repo files read; `secret-scan.json` 0 findings (refresh for final 93-file tree, N3).
- [x] No `pa_ases`/`ckrs` runtime imports in `src/aes` (only docstring string `paases_bridge.py:1`).
- [x] Tasks T11/T12 unchecked pending review (honest); AC-AES-18 still `HOLD`.
- [ ] Push/readback + manifest reproducibility from remote HEAD: **NOT satisfied** at snapshot (N1).
- [ ] Final docs/evidence freeze consistency: **minor drift** (N2/N3).

## 6. Minimal fix list to reach PASS

1. Commit the pending `.git`-skip fix (`src/aes/evidence.py`), its test (`tests/test_manifest_bundle.py`), `evidence/delivery/` and a consistently rebuilt `DELIVERY-MANIFEST.json`; push to `main`.
2. Re-run push readback against the new HEAD; verify `DELIVERY-MANIFEST.json` from a **clean clone/archive** of that HEAD (`ok=true`, no `.git/*` entries, expected file count).
3. Refresh `secret-scan.json` on the final tree; fix `EVIDENCE-MAP.md` test count; update or leave AC-AES-18 `HOLD` with accurate wording.
4. Re-run `pytest` once on the frozen tree and regenerate receipt/junit if anything changed.

## 7. Statement

**TEST_ENV_ONLY structural/local review. Reviewer #2 is not a formal signer; this report grants no formal qualification, no `PRODUCT_QUALIFIED`, no `DELIVERED`/`CLOSED`, and does not assert J5.**
