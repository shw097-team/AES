# CKRS delivery and coexistence evidence (C09)

This directory records the C09 coexistence, independence and PA-ASES dogfood
boundary checks. Raw private logs remain under the workspace `work/raw`
directory and are intentionally not copied into this public projection.

- `coexistence-report.json`: manifest-level CKRS + PA-ASES coexistence readback
  using the actual locally installed PA-ASES marketplace source. Conflict
  fixtures for duplicate Skill names, duplicate plugin names, duplicate full
  workflows and global Stop/PreToolUse/SessionStart hooks are exercised by
  `tests/integration/test_c09.py`; conflicting plugins are detected and
  isolated without changing their files or blocking unrelated CKRS work.
- `independence-report.json`: CKRS CLI executed under isolated Python (`-I`,
  empty `PYTHONPATH`) with no PA-ASES runtime import or environment dependency.
- `dogfood-report.json`: generated from the real C01-C08 private checkpoints. It
  records that PA-ASES `0.1.0` was used without upgrading or modifying PA-ASES.
  Integration defects were fixed in CKRS support only; no CKRS PASS is borrowed
  as a PA-ASES J5 claim and J5 does not block CKRS.

Host-level readback collected separately: `codex plugin list --marketplace
ckrs-local --json` and `--marketplace pa-ases-local --json` both report
`installed`/`enabled`; `codex debug prompt-input` contains both CKRS and
PA-ASES Skill catalogs. Local test evidence is `TEST_ENV_ONLY`; private
candidate and formal product release remain separate.

## Final-closure candidate v0.2.1 (2026-12-16)

`ckrs_exact_set.py` now fails closed on semantic gaps instead of accepting
fixture-only evidence. Required positive cases reject `LIMITED`/catalog-only,
Python-worker fanout, sleep-marker background, deterministic helper RLM,
prefilled challenge answers/RUN experiments, unverified KB headers and
file-length-only reviews. Receipt-bound same-subject evidence is required via
`CKRS_NATIVE_E2E_RECEIPT`, `CKRS_NATIVE_FANOUT_RECEIPT`,
`CKRS_NATIVE_RLM_RECEIPT`, `CKRS_RLM_ORACLE`,
`CKRS_NATIVE_BACKGROUND_RECEIPT`, `CKRS_LIVE_KB_RECEIPT`,
`CKRS_MATURE_PARSER_RECEIPT`, `CKRS_QMD_RECEIPT`,
`CKRS_HYPERRESEARCH_RECEIPT`, `CKRS_ARIS_RECEIPT`,
`CKRS_COEXISTENCE_RECEIPT`, `CKRS_RESEARCH_BENCHMARK_RECEIPT`,
`CKRS_PAPER_FULLTEXT_QA_RECEIPT`, `CKRS_VERSIONED_DOCS_RECEIPT`,
`CKRS_DEEP_SYNTHESIS_RECEIPT` and `CKRS_REVIEW_RECEIPT` where applicable.
Without them the case fails as `HOST_UNVERIFIED`, not PASS.

v0.2.1 review is acyclic and two-phase: run `--mode behavior` to seal the 63
substantive cases (excluding `CKRS-31-P`) in `behavior-set-receipt.json`; a
fresh reviewer reads that receipt and raw case files, writes its own
transcript/data and host rollout evidence, and binds all 63 case-record hashes
(no verdict is prompted, no self-reference); then run `--mode finalize
--review-receipt <receipt>` to adjudicate `CKRS-31-P` and emit the final
64-case `exact-set-receipt.json`. Every case checks `harness_exit == 0`, the
original-Oracle subject exit is present in raw `.exit.txt` files, and raw
hashes match. The old v0.1.0 `fresh-review.md` is superseded history only.
## r6 review-gate clarification (2026-12-17)

- Owner remains the sole final authority. Fresh reviewer, exact-set and
  live-scope receipts are evidence gates, never a second Owner or release grant.
- Owner is not required to hand-sign or hand-create receipts. The execution
  harness may orchestrate a host-native `fresh_subagent` in a new context and
  assemble a wrapper from that reviewer's actual artifacts via
  `delivery/fresh_review_receipt.py`; the Maker must not author reviewer
  verdicts/transcripts/review-data or fabricate host rollouts.
- The 64-case exact-set receipt is generated locally by
  `delivery/ckrs_exact_set.py` during verification; it is not an Owner
  prerequisite.
- Live-scope receipts (`CKRS_NATIVE_*`, live KB, QMD, parser, benchmark, etc.)
  are capability-scoped and apply only to claims for those capabilities or
  G05–G08, not as blanket prerequisites for the base C10 exact set.
- C01–C09 construction readiness is separated from C10 independent
  verification: missing `CKRS_REVIEW_RECEIPT` yields structured
  `C10_HOLD_REVIEW_RECEIPT_MISSING`, not a false claim that construction
  itself was never ready.
