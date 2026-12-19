# Local Engineering Assurance Summary

Status: `TEST_ENV_ONLY_LOCAL_ASSURANCE` — not a self-signed formal release verdict.

| Case | Result | Evidence |
|---|---|---|
| A1 long-path search | PASS | `tests/knowledge-search/test_c02.py` real 170 long-path fixture + cross-platform 400-path UTF-16 argv batching test; sanitized full-corpus summary shows 1,246 hits without WinError 206 |
| A2 QueryLedger split/bounded | PASS | `operation_status`, `retrieval_mode`, `scope_limitations`; summary-only full-corpus ledger 61,339 bytes; legacy status retained |
| A3 strict budget | PASS | unknown outer/inner keys and non-dict budget fail closed; soft<=hard/finite validation; advisory projection has no fake used/state |
| A4 modes + skill contract | PASS | `brief` defaults exhaustive; quick/standard/exhaustive manifests tested; research SKILL requires exhaustive deliverables or N/A and forbids COMPLETE when missing |
| A5 regression | PASS | full suite 92 passed on commit `4112ee7e3e3afc3fdd310c2078f1f053f5bf98af`; receipt bound to raw output |
| A6 fresh review | PASS | `reviews/FRESH_REVIEW.md` ACCEPT; P0/P1=0; v2 frozen evidence and v0.3.0 tag unchanged |
| A7 delivery | PASS | candidate zip 189,114 bytes / 45 files; private 0.3.0→0.4.0 install, rollback to 0.3.0, reinstall 0.4.0 all exit 0 |
| A8 push | PASS | branch `feat/ckrs-v0.4.0-2026.12.18` pushed to `shw097-team/CKRS`; remote hash `e5796cebf54fd2cf5cba4e5cf39f04927cb75cdc` matches local |

Formal promotion, production readiness and independent qualification remain `NOT_CLAIMED`.
