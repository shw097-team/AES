# RCA, Repair and Regression — v0.6.2 Candidate

## Root-cause classes

| Finding | Root cause | Minimal repair | Regression evidence |
|---|---|---|---|
| Misrouted investigation/debug prompts | atomic markers `查`/`定位` were too broad; missing CJK list and English debug/premise markers | removed bare markers; added debug/investigation/premise triggers and CJK enumerations | `test_v062_routing.py`: full-only matrix + atomic lookup still atomic |
| Normative aliases bypass | incomplete modal lexicon and raw string set comparison | canonical modal map (`SHALL`/`REQUIRED`→MUST etc.), case-insensitive matching | alias positive/negative tests in `test_v062_normative_strength.py` |
| Normative source/locator bypass | optional source-root skipped; no-locator/unresolved lines skipped; first 500 locators truncated | source-root mandatory when modality present; contextual same/next-2-line locator resolution; no internal truncation; unresolved is error; missing locator claim is error | no-source-root closeout, unlocated line, ambiguous basename, >500 locator tests |
| Extra-lane gap spoofing | validator trusted bare `gap_rounds`; test edited JSON directly | require `OutcomeJitDag`, brief SHA binding, non-empty `gaps`, recorded O4 event with gaps; tests use real `jit-advance O0..O4 --gap`; forged-counter negative test | `test_v062_cost.py::test_v062_standard_gap_cap_and_wave_requires_recorded_o4_gap` |
| Conditional `na` bypass | no executable trigger check | checklist `S4-C6.trigger_regex`; `na` rejected when trigger fires | `test_discriminating_instrument.py` triggered/untreated `na` tests |
| Calibration leniency | CAL-03/06 only required critical failure | expected score ceilings 12 for both; key moved outside protocol tree; allowlist `build_judge_bundle`/`assert_judge_tree` | anchor inflation negative tests + bundle leak test |
| Ceiling empty/partial bypass | gate accepted empty/short arm lists; `validate_case.ok` ignored critical failures | require non-empty arms, expected arm set and 4 cases per arm defaults; `validate_case.ok` = schema AND critical pass | `test_discriminating_instrument.py` empty/partial/arm-mismatch and critical-failure tests |
| Contrastive false positive | all modal tokens treated as assertions | strip `not/rather than/instead of/而非/…` modal mentions before extraction | contrastive `MUST, not SHOULD` positive test |
| Route certificate minimal-dict bypass | only kind/mode/digest checked | require schema/rule/reasons/non-empty reasons and top-level==contract route; reclassify question and require bootstrap force proof when applicable | minimal/missing-top route negative tests in `test_v062_routing.py` |
| Docs/AMBP consistency | working-tree candidate described as main; DAG scopes overlapped/ambiguous; evidence absent | clarify candidate branch vs formal `main` v0.6.1; explicit file-level scopes; compile revision `2026.12.19-ckrs-v062-2`, selfcheck and import; evidence directory materialized | AMBP selfcheck + FDE T01; evidence manifest/push readback |
| Loop-1 full-suite failures | Windows sandbox TEMP path exceeded path limit; no junction privilege; bundled/product config byte drift | short local `ptmp`, explicit NTFS junction fixture, synced bundled and product config | later full logs: **135 passed** product + **6 passed** protocol in `pytest-full.txt` / `pytest-protocol.txt` |

## Loop discipline

- Loop 1: initial implementation + targeted tests; full runs exposed 2 env
  failures and 1 config-sync failure, all preserved in `loop1-*` logs.
- Loop 2: two fresh reviewers returned CHANGES_REQUIRED; all P1 blockers and
  material P2s repaired as above; targeted suite **46 passed** then FDE
  T01–T06 executed with targeted tests and full regression green.
- Loop 3: second fresh review (`FRESH_REVIEW_R2.md`) found remaining classifier
  (`定位` + `查找`, `第一、`/`（一）`), `NOT RECOMMENDED` normalization,
  mutable brief-limit, missing trigger and stale evidence issues. These were
  repaired: entry markers/regex extended; `NOT RECOMMENDED` protected before
  contrastive stripping and optional articles handled; lane limits fixed to
  invariant 2/4 with `ORCHESTRATION_CONTRACT_TAMPERED` on mutation; unused
  `max_waves` field removed; missing conditional trigger fails closed; AMBP
  revision r3 records symbol-level scopes; docs/evidence counts aligned.
  Final FDE T01–T06 re-executed on `ambp-root-final` with the final tree.

## Final verification

- Product suite: **135 passed in 266.72 s** (`pytest-full.txt`).
- Discriminating protocol tests: **6 passed** (`pytest-protocol.txt`).
- FDE V62-T01..T06 APPLIED on final `ambp-root-final`; V62-T07/T08 recorded
  after review disposition and feature-branch push readback.
- Candidate CLI readback: `0.6.2`, `candidate_release`,
  `CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR`, runtime PA-ASES dependency false.
- No formal release/tag/GitHub Release; `main` remains v0.6.1 formal release and
  rollback LKG v0.5.0.
