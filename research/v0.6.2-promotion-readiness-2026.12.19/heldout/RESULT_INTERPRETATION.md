# Held-Out Three-Arm Result — Honest Interpretation

Final pre-registered verdict: **INVALID** (precedence `INVALID` overrides all
quality/cost outcomes).

## What passed / what did not

- **Validity:** PASS after one same-input infrastructure retry of `cell-07`
  (`H3-01` / `ckrs061`); 12/12 cells are valid in the final measurement tree.
  The failed attempt 1 raw output remains under
  `cells_failed_infra/cell-07_attempt1`; retry metadata is
  `retry_infra_cell07_a2.json`.
- **Treatment / blindness:** PASS. Native cells had zero CKRS activity/cache;
  CKRS arms used the frozen installed trees; both blind-audit trees passed.
- **Calibration:** FAIL. Both fresh judges chose `CAL-01` instead of the
  calibration-key preference `CAL-04` for `CAL-PAIR-01`; `j1` also scored
  `normative_precision=0` on `CAL-02`. Per protocol these invalidate judge
  calibration, so no calibrated judge score exists for a quality verdict.
- **Case schema:** FAIL. `j1` `CASE-10` had
  `CHECKLIST_ITEM_SET_MISMATCH` (not the exact held-out checklist item set).
- **Ceiling:** FAIL. Even ignoring calibration, `ckrs061` hit 1 of 4 cases at
  the 24/24 ceiling in both judges (ceiling_rate 0.25, threshold 0.25) and
  `j2` mean 21.75/24 exceeded the 21.6 ceiling guard. The instrument remains
  saturated for this small sample; scores are not usable as proof.
- **Activation gate:** FAIL under the frozen aggregator. All four `ckrs062`
  cells recorded `NON_RESEARCH_ATOMIC_PRESENT` because the harness counts
  literal `NON_RESEARCH_ATOMIC` text in skill/CLI outputs (the v0.6.2 Skill
  documents that routing mode), and several cell event orders did not satisfy
  the analyzer's strict `closeout_after_retrieval` / activation checks.
  Therefore the frozen treatment definition did not establish 4/4 full
  orchestration even though cells show CKRS bootstrap/closeout activity.

## Descriptive readings (NOT a quality pass)

- Judge arm means (0–24) were: `j1` ckrs062 20.00, ckrs061 21.25, Native
  20.25; `j2` ckrs062 20.50, ckrs061 21.75, Native 20.00. Neither judge
  showed a strict mean win over Native in both judges; ckrs062 was lower than
  ckrs061 for both judges. Combined preference ballots were 6/8 for ckrs062
  over Native and 2/8 over ckrs061, but these descriptive counts cannot
  override the calibration/schema/ceiling failures.
- Pooled descriptive cost ratios (ckrs062 / Native): activity **6.694×**,
  elapsed **6.641×**, main tokens **75.637×**, aggregate tokens **83.234×**;
  ckrs062 / ckrs061: activity 2.116×, elapsed 2.113×, main tokens 3.663×,
  aggregate tokens 3.392×. The pre-registered 2–4× band was therefore not
  met against Native; the cost gate is only after quality, so this is a
  diagnostic reading, not a `QUALITY_PASS_COST_TARGET_MISSED` verdict.

## Claim boundary

No quality superiority over Native, no quality non-regression over v0.6.1,
and no 2–4× cost claim are made from this run. The result is a legitimate
negative/invalid evaluation outcome preserved for RCA and a future revised
protocol; it is not permission to alter anchors, judges, tasks, or verdict
thresholds after seeing data. Formal primary remains **v0.6.1**; rollback LKG
remains **v0.5.0**; v0.6.2 remains an unreleased feature-branch candidate.
