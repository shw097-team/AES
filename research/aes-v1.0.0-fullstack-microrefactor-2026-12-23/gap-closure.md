# JIT O1b／O3b Gap Closure — Targeted Re-read Result

## Trigger
O4 first pass passed report-audit strict coverage (11/11 dimensions, 26 distinct locators, 11/11 source files covered; `report-audit-pre-gap.json`), but four substantive R0 evidence gaps remained. They are real research gaps, not report formatting gaps. JIT DAG dynamically added O1b/O3b.

## Gap 1 — R0-03 true host/provider telemetry
- Targeted re-read: current session confirms AES CLI 0.11.0, CKRS 0.7.0, Python 3.11.9 and actual host tool calls. No provider token/cost raw receipt is available to this run.
- Result: **UNRESOLVED_GAP**. Axis remains `LIMITED` / `NOT_MEASURED`; cannot claim true host-attested E2E, token savings, or cost/latency improvement.
- Required closure: real Codex+Flash host/model/provider raw receipt for the same task/Oracle/budget; then bind digest to candidate subject.

## Gap 2 — R0-07 raw AIKD ZIP/NRTV semantic closure
- Targeted re-read: mounted CKRS 0.7.0 contains `scripts/ckrs_runtime/aikd.py` with bounded structural runtime: default `PARTIAL_PREVIEW`; `PASS_REPLACEMENT` requires signed external NRTV binding + threshold + coverage + DOC-00 + EEE + consent; 12 slots/8 capsule fields/DOC-00 8 fields are present. It explicitly states it is not a model/trainer/independent semantic qualification.
- Result: **UNRESOLVED_GAP** for the original AIKD corpus ZIP / 45 REQ / 32 drift semantic closure and independent replacement. Runtime existence is `OBSERVED_LOCAL_STRUCTURAL`, not semantic qualification.
- Required closure: supply original AIKD ZIP/NRTV raw + semantic alignment ledger + independent replacement evidence.

## Gap 3 — R0-16 242 tutorial semantic adjudication
- Targeted re-read: `tutorial-volume-inventory.json` mechanically verifies 10 volumes, 4,683,839 bytes, 137,106 lines, exactly 242 SRC index rows with SHA-256 per volume. Only source-index/mechanical coverage is complete.
- Result: **UNRESOLVED_GAP** for per-source semantic adopt/reject/defer dispositions. Do not claim 242/242 semantic PASS.
- Required closure: 242-row semantic ledger with exact locator, quote, applicable consumer, decision and negative applicability.

## Gap 4 — R0-17 held-out CEE telemetry / cost baseline
- Targeted re-read: AES `src/aes/cee.py` is a descriptive comparison harness only (`claim_scope=DESCRIPTIVE_ONLY`, prereg/sealed holdout/trial cap); no Native/AES/v1 matched A/B/C run or provider telemetry exists in this session. Existing loop-audit cost/token fields are not measured.
- Result: **UNRESOLVED_GAP**. All improvement ratios stay `NOT_MEASURED` / `null`; no relative-advantage release gate is justified.
- Required closure: preregistered matched three-arm trial with sealed holdout, true raw telemetry, and blind evaluation.

## Synthesis after O1b/O3b
These gaps are documented in `research-report.md` under limitations/CR; no unsupported PASS claim is made. Report audit remains strict PASS. O4 can be rechecked as DONE with residual gaps recorded as OPEN CR_OPEN (blocking only the affected consumers, not the entire read-only research). Research run status remains `LIMITED`.
