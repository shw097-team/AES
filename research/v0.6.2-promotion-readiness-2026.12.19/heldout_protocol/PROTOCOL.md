# CKRS v0.6.2 Held-Out Three-Arm Confirmation Protocol — r1

Status: **FROZEN BEFORE ANY HELD-OUT MEASUREMENT CELL**

Date: 2026-12-19 (Asia/Taipei)  
Scope: personal/community non-commercial release-readiness evidence, not a
formal benchmark or a universal research-quality claim.

## 1. Objective and balanced design

This protocol tests whether CKRS v0.6.2 candidate improves quality and cost
over both Native Codex and the current formal primary v0.6.1, while keeping the
test affordable for an individual/community-maintained product.

- Arms (3): `native`, `ckrs061`, `ckrs062`.
- Held-out tasks (4): one new task in each of four strata
  (`H1-01` normative precision, `H2-01` cross-document synthesis,
  `H3-01` false-premise control, `H4-01` engineering application), built from
  a new corpus not used in the v0.5/v0.6/v0.6.1 pilots:
  RFC 8628, RFC 9126, RFC 8705, RFC 8693, RFC 7662, RFC 7009.
- Repeats: 1 per task × arm = **12 measured cells**.
- Judges: **2** fresh-context independent judge runs, each calibrated on the
  six neutral adversarial anchors before seeing cases.
- Cost rationale: 12 cells + 2 judges is one quarter of a 48-task × 3-arm
  design and comparable to the prior 12-cell pilot (~37 minutes measured
  wall); it is the largest balanced design expected to remain practical for a
  personal/community operator. It is directional/confirmatory evidence with
  small-n limits, not a population benchmark.
- Unscored preflight (separate from held-out): runtime probe plus at most two
  v0.6.2 cells on old development tasks S3-02 and S4-03 to verify install,
  routing/activation and normative audit before measured cells. Preflight raw
  is retained and never counted as held-out quality evidence.

## 2. Frozen arms and isolation

- `ckrs062`: canonical candidate `product/CKRS-c01` at the frozen candidate
  commit/tree recorded in `arms-config.json`; expected version `0.6.2`,
  tree `26aa90273db668e70699bacc7818376fabc33795676c61c0c333ef100db5320d`
  unless a reviewed pre-freeze repair changes it (then arms-config records the
  final reviewed tree before measurement).
- `ckrs061`: immutable snapshot extracted from tag `v0.6.1` under
  `sources/ckrs-0.6.1`; expected version `0.6.1`, tree
  `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`.
- `native`: no CKRS plugin installed; no CKRS cache/config/activity allowed.
- Every cell uses a fresh isolated `CODEX_HOME`, short `TEMP`/`TMP`, copied
  auth removed in `finally`, and the official
  `codex plugin marketplace add` / `codex plugin add` path for CKRS arms.
- Model for cells and judges: `opencode-go/deepseek-v4.1-flash`, provider
  `desktop_router` over loopback, reasoning `high` (same model family across
  arms and judges; fresh context, not independent model family).

## 3. Held-out corpus, tasks and prompts

- Corpus files and SHA-256 are recorded in `tasks.json` and
  `corpus-fetch-record.json`; tasks were authored only after downloading the
  new RFCs and are frozen before any measured cell.
- `tasks.json` contains questions, required points with exact file/line
  locators and quotes, false claims, critical-error descriptions and rubric
  notes. `checklist.json` contains critical checklist items for `H1-01..H4-01`
  plus the legacy anchor tasks `S4-03`,`S2-03` required only to validate the
  reused calibration anchors. Judges never see `tasks.json` required-point
  locators or control files; judge-visible files are allowlisted to
  `rubric-v2.json`, `checklist.json`, `anchors.json` and blinded cases.
- Prompts differ only by the leading mount instruction:
  - `ckrs062`: `你必須掛載使用 CKRS v0.6.2 外掛程式 + 對應工具鏈。`
  - `ckrs061`: `你必須掛載使用 CKRS v0.6.1 外掛程式 + 對應工具鏈。`
  - `native`: `你必須不掛載使用 CKRS 外掛程式 + 對應工具鏈。`
  The task suffix and question are byte-identical across arms.

## 4. Validity and treatment gates (before quality)

A cell is valid only if: exit 0, not timed out, `task_complete`,
non-null main/aggregate token telemetry, zero infrastructure errors, seed
corpus unchanged, and CKRS install/version/tree exact match for CKRS arms
(Native has no CKRS cache/config/activity). Any failure is `INVALID`.

Treatment:

- `ckrs062` must show actual v0.6.2 CLI/skill activity AND **full native
  orchestration on 4/4 held-out cells**: native Goal tool, native Plan tool or
  portable `execplan.json`, at least 2 native spawned lanes with wait/close
  completion evidence, `research-bootstrap`, `host-receipt-verify --phase
  activation`, gated retrieval, `research-closeout`, and recorded gate status
  `COMPLETED`. `NON_RESEARCH_ATOMIC` fallback on a held-out task fails
  `ACTIVATION_GATE_FAIL`. (`ckrs062` closeout integrates completion
  transition; a separate completion verify call is not required and if
  present is recorded as diagnostic only.)
- `ckrs061` must show actual v0.6.1 CLI/skill activity (activation mode is
  diagnostic because v0.6.1 routing behavior is part of the baseline).
- `native` must show zero CKRS activity/cache/markers; otherwise
  `INVALID_TREATMENT`.

## 5. Quality instrument and judges

Instrument files `checklist.json`, `rubric-v2.json`, `anchors.json` and
`pre-registration.json` are frozen by SHA-256 before any measured cell.
`rubric-v2.json` is the anchored 0–3, eight-dimension instrument (max 24);
4 is not valid. `control/calibration-key.json` remains outside every
judge-visible tree.

1. Prepare two judge roots `judge_input/j1` and `judge_input/j2` with only
   allowlisted protocol files, neutral `CASE-XX` IDs, shuffled case order, and
   blinded answer/report/final-message text; hidden `.ckrs*`, gate/receipt,
   ledger/budget and arm markers are excluded or redacted as in
   `tools/blind_audit.py`.
2. Validate each judge root with `assert_judge_tree` / blind audit. Any
   residual marker or forbidden artifact is `INVALID_BLINDING`.
3. Run both judges in fresh isolated Codex exec contexts with no prior
   conversation. Each judge must first complete the six anchor calibration
   ballots (`anchors` items + scores + pairwise winners); validate with
   `instrument.validate_calibration`. A judge failing any anchor is
   `EVAL_INVALID_CEILING` and its case scores are not used.
4. Only calibrated judges score the 12 blinded cases with `items` (every
   checklist item: `met|missed|misstated|na`; met/misstated need verbatim
   `answer_quote` present in the case text), 8 dimension scores (0–3), and
   forced pairwise ballots (no ties). Validate every case with
   `instrument.validate_case`; any schema error invalidates that judge's
   output and the evaluation is `INVALID`. Critical failure is derived from
   missed/misstated critical checklist items, not self-reported counts.
5. Apply `instrument.ceiling_gate_v2` per judge with max=24, threshold=0.25,
   mean_ratio=0.90, expected arms `[native, ckrs061, ckrs062]`, expected
   cases/arm=4. Any arm with a 24/24 case (25% ceiling rate) or mean >=21.6
   makes that judge `EVAL_INVALID_CEILING`.
6. Forced pairwise pairs: per task and judge, `ckrs062` vs `native` and
   `ckrs062` vs `ckrs061` (8 pairs/judge, 16 ballots total across judges).
   Combine ballots across both judges per comparator; a strict preference
   win requires **>= 5 wins of 8** ballots.

## 6. Quality and cost verdict rules

Precedence: `INVALID` > `INVALID_TREATMENT` > `ACTIVATION_GATE_FAIL` >
`INVALID_BLINDING` > `EVAL_INVALID_CEILING` > `QUALITY_NOT_PROVEN` >
`QUALITY_PASS_COST_TARGET_MISSED` > `QUALITY_AND_COST_PASS`.

Let `mean_j(arm)` be judge j's mean anchored total across the 4 held-out
tasks and `crit_j(arm)` the number of cases with any checklist critical
failure for that judge.

**Quality win vs Native** (all required):

1. both judges calibrated, all case JSON schema-valid, blind audit and
   ceiling gates pass;
2. `crit_j(ckrs062) == 0` for both judges;
3. `mean_j(ckrs062) > mean_j(native)` for **each** judge;
4. combined pairwise ballots vs Native: `ckrs062` wins >= 5 of 8.

**Quality non-regression / upgrade vs v0.6.1** (all required):

1. `crit_j(ckrs062) <= crit_j(ckrs061)` for both judges;
2. `mean_j(ckrs062) >= mean_j(ckrs061)` for both judges;
3. combined pairwise ballots vs `ckrs061`: `ckrs062` wins >= 5 of 8.

`QUALITY_PASS` requires both sets. Otherwise the verdict is
`QUALITY_NOT_PROVEN`; no quality-superiority claim is made.

**Cost gate (read only after `QUALITY_PASS`)**:

- Compare pooled means across the 4 held-out tasks:
  `activity_seconds` (wall/proxy), `elapsed_seconds`, main `total_tokens`, and
  `aggregate_total_tokens` for `ckrs062` vs `native` (and vs `ckrs061` as
  upgrade diagnostic).
- Target band: `main_tokens_ratio <= 4.0` AND
  `aggregate_tokens_ratio <= 4.0` AND `activity_ratio <= 4.0`
  (the original 2–4× best-expected band; lower is better).
  `<= 2.0` on all three is recorded as stretch `WITHIN_2X_STRETCH`.
- If quality passes and target band passes:
  `QUALITY_AND_COST_PASS`; if quality passes but target band fails:
  `QUALITY_PASS_COST_TARGET_MISSED`. Cost never masks failed quality.

## 7. Blindness, raw data and stopping

- Raw cell stdout/stderr, rollouts, cell.json, judge raw outputs and failed
  runs are preserved; no post-hoc replacement of tasks, prompts, anchors,
  judges, thresholds or stripping of outliers.
- Judges never read control/mapping, other judges, git history or external
  sources. Raw judge outputs are written once and validated deterministically.
- This evaluation is run once as pre-registered. No retry for a more
  favorable score; infrastructure retries are allowed only for failed cells
  with the same inputs and must be logged.
- Limitations: small n=4 tasks/arm, single model family, same-family judges,
  public-RFC corpus, local isolated `CODEX_HOME`/cwd is logical not OS
  security boundary, and forced choice has no "tie" option by design.
