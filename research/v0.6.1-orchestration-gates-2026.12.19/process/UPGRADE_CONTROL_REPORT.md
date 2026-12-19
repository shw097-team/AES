# CKRS v0.6.1-gates Upgrade — CKRS Research Control Summary

## Summary

CKRS v0.6 was upgraded as a Native-first control-plane seam refactor, not a
second runtime. The delivered candidate is `0.6.1 / candidate_release`;
`main`, tag `v0.5.0` and v0.6.0 frozen evidence remain unchanged. This is
`LOCAL_TEST_ENV_ONLY` evidence, not a formal release and not a new held-out
Native A/B quality/cost claim.

## Findings

- The prior RCA's primary defect was missing enforcement of the already
  written native-orchestration contract. The upgrade adds a shared three-Skill
  guard, mandatory host capability probe, run-dir research gate lifecycle,
  activation/completion receipt hash binding, role/atomic boundary and hard
  profile tool budgets.
- Fresh-context read-only review round 1 found no P0 and four P1 plus P2
  fail-open/method issues. All were repaired with negative tests. Round 2
  found six remaining P1 edge paths (gate downgrade/deletion, abbreviation
  bypass, optional probe, generic commands, non-finite ceiling scores); all
  were repaired. Round 3 returned **ACCEPT** with no remaining P0/P1.
- Final tests: v0.6.1 gates **10 passed**; protocol helpers **6 passed**; full
  product regression **124 passed**.

## Evidence

- AMBP compiled by PA-ASES Blueprint Compiler; bundle digest
  `0dfe5d01822c678d58634efffbacfb9f386a3dca56555c73325519aa48af252d`;
  selfcheck 0 errors; FDE candidate import and T01–T07 APPLIED.
- Implementation/evidence commits pushed:
  `d6994978ebf00ac2bc008936d8434844a0c96fe8` (content) and
  `58b9ba6e360750d6ee4763784e63be98b3048853` (readback).
- Final remote branch readback matches local HEAD; tag `v0.5.0` unchanged.
  Remote `main` already contained an external additive web-muse merge
  (`124a9b5`) before this task's push; this task did not modify `main`.
- Repo evidence path:
  `research/v0.6.1-orchestration-gates-2026.12.19/` containing AMBP,
  protocol gates, FRESH_REVIEW, RCA_FIX_REGRESSION, FDE acceptance/state,
  pytest logs and push readback.

## Limitations

- No new E0/E1 held-out Native A/B was run; no quality or 2–4× cost
  superiority is claimed. The new protocol helpers are local gates and
  fixtures, not an independently controlled judge/oracle.
- Unsigned local receipts verify structure/run binding only;
  `host_authenticity_verified=false`. Local `--actor` is declarative
  defense-in-depth; authoritative role/treatment evidence is native receipt
  plus rollout cross-check in the harness.
- Full pytest required elevated Windows privilege only for the pre-existing
  junction fixture; no security test or assertion was weakened.
