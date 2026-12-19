# CKRS v0.5 Independent Review Closure

Subject final commit: `d54ab3b6bb69684e973498ca2c909b4fc4caf596`
Plugin tree: `cd64938f76e484c4585b9b1f2d41a2864efcbc476d4dd3b70ac1887d727ae778`

## First fresh-context review

- P0: none.
- P1 findings (all fixed and re-reviewed):
  1. Unsafe `file:` locators were silently skipped; now invalid/unsafe paths
     and bad line ranges are reported in `explicit_file_locators.invalid` and
     fail the audit.
  2. Repeated or unverified locators could meet the threshold; threshold now
     uses `distinct_locator_count`, and strict mode requires at least one
     validated explicit file locator.
  3. Strict coverage could pass without `--source-root` or with scan errors;
     now fail-closed with `SOURCE_ROOT_REQUIRED_FOR_STRICT_COVERAGE` and
     `SOURCE_SCAN_INCOMPLETE`.
  4. Source-root reparse check occurred after resolve; now checks raw path and
     ancestors before `resolve(strict=True)`.
  5. Skill forced `--strict-coverage` for quick/single-line; now conditional
     on the brief's `strict_coverage_recommended` path or explicit request.
- P2 fixes after re-review:
  - Skill path corrected to
    `outcome_contract.coverage_obligations.audit_thresholds.strict_coverage_recommended`.
  - Plain paragraph dimension labels (`原始意圖：...`) accepted.

## Re-review result

**No P0/P1 remain.** Residual P2 limitations:

- shorthand citations (`L123`, `《alias》:line`) can still contribute to the
  distinct locator count without file-bound validation;
- filename-line range tail and ambiguous duplicate basenames are heuristic;
- dimension/source coverage is a structural heuristic, not semantic truth;
- v0.5 model A/B has not been run; only v0.4.1 SUNF-VNMCE task gate passed.

Resolution: 104 tests passed on final commit; P0/P1 closed; P2 documented as
limits rather than hidden.
