# R4 Fresh-Context Re-Review — Repair Log

Target: R3-repaired v0.6.2 candidate working tree. Two independent fresh
reviewers (`FRESH_REVIEW_R4_A.md`, `FRESH_REVIEW_R4_B.md`) returned
`CHANGES_REQUIRED`, P0 none.

## P1 repairs

| R4 finding | Repair | Regression |
|---|---|---|
| A: sentence/next-clause boundaries (`README.md. Summarize`, `Search README.md and summarize its claims`) still atomic | fixed internal sentence-break regex; added comparison/summary/claim markers; multi-target uppercase identifiers; compound lookup clauses | `test_v062_routing.py`: added all reviewer cases, single lookup positive remains atomic |
| A/B: multi-file and comma/colon clauses (`Find README.md, Dockerfile`, `Find Dockerfile, Makefile`, `查找 README.md，Dockerfile 的位置`, `...: tell me...`) still atomic | extensionless file names (Dockerfile/Makefile/etc), optional `:line`, comma/colon/Chinese comma/colon compound clause detection after removing target tokens; regex word-boundary fixes | same routing test matrix |
| A/B: comparison variants (`more secure`, `more reliable`, `pros/cons`) still atomic | added comparison expressions + generic `more <quality>` alternatives | same routing test matrix |
| A/B: negation/contrastive variants (`MUST never`, `MUST under no circumstances`, `not necessarily a MUST`, `no longer a MUST`, `並非一項 MUST`, `不再是一項 MUST`, `MUST not be REQUIRED`, `cannot`, `isn't`, `not,`, `not an absolute`) bypassed | expanded pre/post-negation patterns to handle intervening words and contractions; contrastive requires explicit comma/或 rather-than/而非; negated tokens are now distinct `NOT <modal>` (never mapped to the opposite modal) | `test_v062_normative_strength.py` added all reviewer variants + opposite-source MUST NOT/SHOULD NOT negative tests |
| B P2: identifiers (`REQUIRED_FIELDS`, `MUST_NOT_TOKEN`, `MUST2`) / Title-case `Recommended` false positives | modal boundaries use `[A-Za-z0-9_]`; formal modal recognition is uppercase RFC-keyword only; headings still audited for formal uppercase modals | new identifier/Title-case safe report test |
| B P2: valid single lookup over-trigger (`Find ORBIT-7319 in README.md (e.g. section 1)`, `Find VS Code settings in settings.json`) | exclude e.g./i.e./vs sentence abbreviations; exclude `VS Code` from comparison trigger; strip target tokens before clause checks | routing test asserts these remain `NON_RESEARCH_ATOMIC` |

## P2 repair

- R4-B finding 5 (stale tree hash/test evidence) is closed after final
  full-suite rerun and docs/readback refresh; final candidate tree is
  `dba06bd11c4161d54a956183c93d7b87c8ac06cc803f5f5fa59f435ed044b42f`.
- Existing verified-closed items remain unchanged (brief-file binding,
  bootstrap receipt, JIT integrity/gap checks, judge bundle allowlist/digest,
  atomic raw write-once, 5-file pre-registration, sanitization/hygiene,
  frozen main/tag integrity).

## Final post-R4 verification

- Product suite after R4 code freeze: **139 passed in 288.33 s**
  (`process/pytest-full-r4-final.txt`).
- Protocol tests: **6 passed in 0.24 s**
  (`process/pytest-protocol-r4-final.txt`).
