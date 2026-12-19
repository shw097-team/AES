# CKRS v0.6.2 — Thin Orchestration / Micro-Refactor Candidate Evidence

> **Revision note (R3–R10 repair):** independent fresh-context reviews found
> routing/closeout/normative/instrument gaps and P2 hygiene issues. They were
> repaired on the candidate feature branch; the final reviewed plugin tree is
> `8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`.
> New tests, review closure, held-out evaluation and promotion-readiness
> evidence live in
> `research/v0.6.2-promotion-readiness-2026.12.19/`. Pre-R3 logs/readbacks in
> this directory (135/6 tests, tree `26aa…`, install probe) are retained as
> revision history, not as the final post-repair tree readback.

Status: **CANDIDATE / NOT FORMALLY RELEASED / NOT MERGED TO MAIN**  
FDE checkpoints: **V62-T01..T08 APPLIED** (terminal output `COMPLETE`,
`remaining_tasks: 0`). Fresh review disposition:
**`CHANGES_RESOLVED_LOOP_CAP`** (rounds 1 and 2 returned `CHANGES_REQUIRED`;
all listed P0/P1 closed with RCA and regression; a third independent review
was not run because the explicit 3-iteration loop cap was reached).

Base commit: `8ad5a117c35b4d3c55651488fd6599910c5e4138`. Formal primary release
on `main` remains **v0.6.1**; rollback LKG remains **v0.5.0**.

## Scope

This candidate implements the prior v0.6.1 pilot decision without rewriting
the native research core:

- deterministic `CKRS_ENTRY_ROUTE_V1` certificate and closeout route enforcement;
- thinner full orchestration: gap cap/short_fast+standard, wave contract,
  recorded-O4-gap requirement for extra lanes, closeout-integrated completion;
- tool-budget v2 (`search_batches`, `evidence_verify_calls`) with actual
  case-insensitive `search-batch` query deduplication;
- fail-closed normative-strength audit (aliases, contrastive handling, citation
  requirement, no locator truncation) before manifest/completion;
- discriminating evaluation instrument under
  `research/v0.6.2-discriminating-eval-2026.12.19/` (checklist, 0–3 rubric,
  calibration anchors, forced pairwise, isolated judge-bundle checks).

## Layout

- `sources.json`, `ambp/`, `ambp-r1/`, `ambp-r2/`, `AMBP_SELFCHECK*.json` —
  final AMBP r3 plus retained r1/r2 revision history.
- `fde/` — FDE import metadata, V62 task checkpoints, raw targeted/full logs,
  version readback, event/budget records. `fde/partial.json` preserves the
  pre-T08 interrupt snapshot; terminal T08 state is in `fde/task-V62-T08.json`
  and `fde/events.jsonl`.
- `pytest-full.txt` — **135 passed** product suite.
- `pytest-protocol.txt` — **6 passed** discriminating-instrument tests.
- `version.json` — CLI readback (`0.6.2` / `candidate_release`).
- `process/` — fresh review rounds, RCA/repair/regression record, acceptance,
  install probe and push readback.
- `process/pytest-full-loop1*.txt` — retained early full-run failures used for
  RCA (no hiding failed raw runs).
- `process/install-probe.json` — isolated `CODEX_HOME` install probe: version
  `0.6.2`, candidate class, tree/manifest match, runtime independent, global
  plugin cache untouched.
- `process/PUSH_READBACK.json` — feature-branch push/readback for commit
  `0677e9d81c64f8660f28c26fb800a1b2fa808b7e` (branch
  `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19`); `main` and tags
  `v0.6.1`/`v0.5.0` unchanged.
- `process/FDE_ACCEPTANCE.json`、`process/FDE_STATE.json` — acceptance and
  FDE state with `CHANGES_RESOLVED_LOOP_CAP` limitation recorded.
- `process/HYGIENE_REPORT.json`、`EVIDENCE_MANIFEST.json` — working-tree
  hygiene/secret scan and evidence file manifest.
- `FINAL_REPORT.md` — complete report, verification table and non-claims.

## Honest limits

- No held-out evaluation or new three-arm quality run was executed.
- No claim that v0.6.2 beats Native in quality or reaches 2–4× token cost.
- Fresh review has no independent `ACCEPT` after round 2: the 3-iteration
  loop cap was reached. Disposition is `CHANGES_RESOLVED_LOOP_CAP`.
- Local receipts are `TEST_ENV_ONLY`; PA-ASES is a local build/acceptance tool,
  not a CKRS runtime dependency.
- Tags `v0.6.1`, v0.5.0 and all frozen historical evidence remain untouched.
- v0.6.2 has no tag, release archive or GitHub Release and was not merged to
  `main`; it is a feature-branch candidate only.
