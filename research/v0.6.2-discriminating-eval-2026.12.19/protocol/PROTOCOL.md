# CKRS v0.6.2 discriminating evaluation protocol (tooling only)

This protocol addresses the `EVAL_INVALID_CEILING` failure observed in the
v0.6.1 three-arm pilot: all arms averaged 30.25–31.50/32, so the old 0–4 rubric
could not discriminate. This directory implements the replacement instrument;
it does **not** claim a new quality result until an independent run is executed.

## Frozen instrument boundaries

- `checklist.json`: task-specific critical items; judges must answer every item
  with `met`, `missed`, `misstated`, or `na` (only conditional items may be
  `na`, and only when the item's registered `trigger_regex` does not fire).
  `met`/`misstated` require an `answer_quote` matching the blinded case text
  after whitespace normalization; matching is case-sensitive.
- `rubric-v2.json`: eight dimensions anchored 0–3, maximum **24**. 4 is not a
  valid score. The checklist—not self-reported critical counts—determines a
  case's critical failure.
- `anchors.json` + sibling `../control/calibration-key.json`: six neutral
  calibration anchors. The key is control data outside the protocol directory
  and must never enter a judge-visible tree. Use `build_judge_bundle` to copy
  only allowlisted judge files and `assert_judge_tree` before serving a judge
  tree. A judge must pass every anchor (including score ceilings for
  adversarial anchors) before scoring real cases; failure is
  `EVAL_INVALID_CEILING`, not a reason to add judges and average over it.
- `instrument.py` / its tests: deterministic validation of checklist quotes,
  score types/ranges, calibration expectations, ceiling gates, forced
  pairwise ballots (no ties) and head-to-head tallying.

## Stage order for a future real evaluation

1. Pre-register tasks, checklist, anchors, case/arm mapping and judge count
   before execution. Do not alter them after seeing outputs.
2. Build each judge-visible tree with `build_judge_bundle` (never copy the
   sibling `control/` directory) and run `assert_judge_tree`. Run each judge on
   a **fresh** calibration context/tree containing only neutral anchor IDs and
   answers. Validate with `validate_calibration`.
3. Only calibrated judges evaluate blinded cases. Each case carries candidate
   text only; exclude hidden `.ckrs*` and method logs, then run blind audit.
4. Validate each case with `validate_case`; derive critical failures from the
   checklist. Reject missing/extra items, fabricated quotes, bool/float scores,
   unsupported `na`, ties or missing pairs.
5. Apply `ceiling_gate_v2` with the pre-registered arm set and expected case
   count to arm score lists (max 24, ceiling threshold 25%, mean threshold 90%
   of 24). Empty/incomplete arms or any violation is `EVAL_INVALID_CEILING`.
6. Only after calibration, checklist, blind and ceiling gates pass, interpret
   quality. A head-to-head preference requires a valid forced winner; evaluate
   candidate wins/losses against Native and v0.5.0 separately.
7. Cost is read only after the quality gate passes. This tooling makes no
   claim about held-out performance, independent host attestation or formal
   release promotion.

## Sample-size caveat

With four cases per arm, `<25%` ceiling rate means **zero** 24/24 cases are
allowed. This is deliberate zero-tolerance for the small pilot; for a larger
confirmatory run pre-register at least five cases per judge/arm or choose a
different threshold *before* execution. Never relax it after seeing results.
