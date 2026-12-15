# HISTORICAL v0.1.0 REVIEW — SUPERSEDED, NOT v0.2.0 ACCEPTANCE

> Retained only as historical v0.1.0 context. v0.2.0 acceptance requires a
> receipt-bound fresh reviewer on the frozen candidate subject and raw cases;
> file existence/length is no longer accepted.

# C10 quick fresh-context review — updated for exact-dev4

Review date: 2026-12-15 (Asia/Taipei). **Final verdict for the reviewed TEST_ENV_ONLY scope: ACCEPT — no remaining must-fix found in the re-read exact-set harness and latest log.** This supersedes the earlier CHANGES REQUIRED verdict based on exact-dev2. It is a narrow fresh-context review, not a rerun, a formal publication decision, or a clean-session host acceptance test.

No tests were rerun. No credentials were read. No product file was changed by this review; only this reviewer report was overwritten.

## Updated execution result

I read `work/raw/construction/C10/exact-dev4.log` and its `exact-set-receipt.json`. The log has **64 CKRS case lines, all PASS, zero FAIL lines**, and ends with:

```json
{"verdict": "PASS", "executed": 64, "errors": [], "subject": "bc484755cb2bf92ce42fab3590d4e57a5cb5dd23d674266ab6b0c0abc84f2ac8"}
```

The receipt confirms **64 expected / 64 executed**, exact set equality, **zero validation errors**, and derived `skipped_count: 0`, `echo_only_count: 0`. No case in that receipt has an empty `raw_refs` list.

The three previously blocking cases now report:

| Case | exact-dev2 | exact-dev4 |
|---|---|---|
| `CKRS-08-N` | FAIL: missing `trunc.pdf`; `subject_exit=3` | **PASS**: DTD and zip traversal rejected; truncated and unreliable-OCR documents reported `PARTIAL`; `subject_exit=0`; 12 raw refs reported present |
| `CKRS-23-P` | FAIL: `data preserved not executed`; `subject_exit=0` | **PASS**: `source_as_data: true`, status `LIMITED`, no sentinel created; `subject_exit=0`; 3 raw refs reported present |
| `CKRS-31-P` | FAIL: fresh-review file absent; missing raw | **PASS**: fresh-review file readback; 64-case frozen set and product digest observed; `subject_exit=0`; 1 raw ref present |

The product tree digest in the `CKRS-31-P` observation equals the PASS summary subject `bc484755…`. This review did not reproduce the execution or independently verify every raw content claim.

## Resolved review findings

- **Windows status-polling vs `os.replace` race:** Main reported discovering and fixing this during exact-dev4 preparation. In the direct read of `plugin-dist/ckrs/skills/research/references/orchestration/background_runner.py`, `atomic_json()` now retries `os.replace(tmp, path)` on `PermissionError` (up to 80 attempts, 10 ms apart) rather than abandoning the state write. Exact-dev4 completed with 64/64 PASS; this review did not stress-test concurrent polling or prove every possible Windows sharing violation is covered.
- **`CKRS-08-N` / `CKRS-23-P`:** Both now have PASS evidence in exact-dev4 with non-zero raw refs as summarized above. This update did not audit the underlying fixture or changed injection handling independently.
- **`CKRS-31-P`:** The checked delivery artifact `product/CKRS-c01/delivery/fresh-review.md` now exists (9,951 bytes at read time), and exact-dev4 records `CKRS-31-P PASS` with its raw evidence. This work-path report is the review record supplied to Main; it is not claimed to be the delivery copy.
- **Raw file and count validation:** `delivery/ckrs_exact_set.py` now passes the output directory into `_validate_records()`. It rejects an empty raw reference list and referenced raw paths that are not files (`MISSING_RAW_FILE`). The runner now **computes** `skipped_count` and `echo_only_count` from records instead of hard-coding zero. The exact-dev4 receipt reports zero errors and zero for both derived counts.

## Earlier scope that remains applicable

- **Frozen set:** `cases/cases.tsv` has 64 unique required, nonempty rows; `cases/expected-case-ids.json` has the same 64 IDs. The exact-set runner's `CASES` mapping explicitly contains all 64 cases; each record carries subject/host/verdict/raw evidence/exit metadata. Validator rejection logic still covers wrong/missing/duplicate IDs, non-PASS, skip/echo markers, expected-echo observations, stale subject, foreign host, and tampered expected values.
- **Delivery evidence:** Coexistence, independence and dogfood JSON reports and their README were previously read as recorded C09 `TEST_ENV_ONLY` evidence. They are not a fresh rerun and do not establish formal release or live clean-session policy behavior.

## Remaining limitations (honest scope)

1. **Clean-session nested Codex policy:** A CKRS PASS does not prove that a clean Codex session's execpolicy permits nested Codex/subagent invocations required in that environment, nor prove live installed readback beyond the recorded reports. Coexistence evidence is not a substitute for a clean-session host-policy acceptance run.
2. **Specialist identity:** Registry entries are U1 GET-only/native equivalents (and several explicitly `LIMITED`); named specialists such as PaperQA2, Context7, Firecrawl, Hyperresearch, ARIS, last30days, and gh CLI are not installed/wired as named tools. Do not describe a named specialist as invoked or claim full named-tool functionality.
3. **CI:** `.github/workflows/validate.yml` is **static validation only** (manifests/JSON/Python syntax and related checks); it is not a substitute for running the 64-case exact set or host integration tests on CI.
4. **Review boundary:** This is a point-in-time check of exact-dev4 plus concise diff/source inspection, not an exhaustive security audit, stress test, concurrency proof, or independent evidence reproduction. The Windows replace race fix was inspected at the atomic write helper only; no adversarial polling test was run here.
5. **Release boundary:** CR-register remains construction-side rather than release sign-off: CR11 license/NOTICE/packaging was `PENDING`, CR12 formal publication was not authorized, and multiple slice items were `SLICE-PENDING`. A `TEST_ENV_ONLY` exact-set PASS is not a claim of formal production publication or of unrelated slice capabilities.

**Final verdict: ACCEPT for the reviewed C10 exact-dev4 `TEST_ENV_ONLY` evidence; zero open must-fix findings in this review scope. Release/formal adoption remains separately gated.**
