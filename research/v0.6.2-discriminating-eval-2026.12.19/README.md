# CKRS v0.6.2 — Discriminating Evaluation Instrument

Tooling added in response to the v0.6.1 pilot verdict
`EVAL_INVALID_CEILING` (judge scores saturated at 30.25–31.50/32).

## Contents

- `protocol/checklist.json` — critical task items, including conditional
  token-endpoint TLS strength check.
- `protocol/rubric-v2.json` — eight anchored 0–3 dimensions (max 24) and the
  neutral judge output schema.
- `protocol/anchors.json` — six adversarial/calibration anchors; hidden expected
  behavior lives outside the protocol tree at `control/calibration-key.json`.
- `protocol/instrument.py` — deterministic validators and gates.
- `protocol/tests/test_discriminating_instrument.py` — unit tests.
- `protocol/PROTOCOL.md` — pre-registration, blind isolation and verdict order.

## Status

Implemented and unit-tested as an evaluation tool. **No new independent judge
run or held-out quality measurement was executed in this change.** Therefore no
claim of Native superiority or 2–4× cost achievement is made.

`build_judge_bundle` copies only the three allowlisted judge files to a
judge-visible tree; `assert_judge_tree` rejects control paths/markers. The
calibration key is never copied.
