# R5 Final Verification — Repair Log

Target: post-R4 candidate. R5 verifiers returned `CHANGES_REQUIRED`, P0 none
(see `FRESH_REVIEW_R5_A.md`, `FRESH_REVIEW_R5_B.md`).

## Code repairs

| Finding | Repair | Regression |
|---|---|---|
| R5-B P1 routing: `.tsv` / `or` / `plus` / comparison adjectives still atomic | atomic classification now requires an explicit single target (one file/locator or one uppercase target ID); no target => conservative full gate; added `.tsv`/`.jsonl` etc, comparison/`or`/`plus`/Chinese conjunction markers, follow-up command markers | `test_v062_routing.py` added all R5 variants; targeted routing/normative/cost tests passed |
| R5-B P1 negation: curly contractions, `does not have to be`, `not considered`, `MUST at no time`, `MUST by no means`, `不一定`, `無需` | normalized curly apostrophes; broadened pre-negation contractions/fillers and Chinese negators; expanded post-modal negation phrases; negated tokens remain distinct `NOT <modal>` | `test_v062_normative_strength.py` added all R5 variants plus opposite-modal tests |
| R5-B P2 JIT advance laundered tampered state | `jit-advance` validates existing `integrity_sha256` before mutation and refuses `JIT_STATE_TAMPERED` | `test_v062_cost.py` added laundering negative; forged O4/integrity tests remain green |
| R5-B P2 single-lookup over-trigger (`U.S.`, `etc.`, `VS-Code`, `10:30`, `see:`) | removed sentence-break heuristic; colon removed from clause separators (follow-up commands caught explicitly); `vs` excluded for hyphen/code product names; e.g./i.e. handling retained | routing test asserts atomic for all listed single lookups |
| R5-A P1 / R5-B: stale tree hash, logs, docs/manifest | freeze final code, rerun full suite and protocol tests, regenerate readback/docs/manifests and point docs to final r5 logs | final log/readback/evidence recorded in this file's "Final code freeze" section |

## P2 documentation

- `REPAIR_R4.md` log filename pointer fixed to
  `process/pytest-full-r4-final.txt`/`pytest-protocol-r4-final.txt`.
- Root docs updated to final tree and R5 final logs.

## Final code freeze

- Final candidate plugin tree:
  `9569a9032f75615787b6839e3860735abf446e7fb0892804ff199cec8aad830c`.
- Product suite after R5 repairs: **139 passed in 288.14 s**
  (`pytest-full-r5-final.txt`).
- Protocol tests: **6 passed in 0.23 s** (`pytest-protocol-r5-final.txt`).
- Readback: `version-readback-r5.json` (manifest unchanged
  `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`).
- Previous `dba06...`/`r4-final` logs are retained only as historical
  intermediate revision evidence; docs point to r5 final.
