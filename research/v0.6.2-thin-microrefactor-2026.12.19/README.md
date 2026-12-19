# CKRS v0.6.2 — Thin Orchestration / Micro-Refactor Candidate Evidence

Status: **CANDIDATE / NOT FORMALLY RELEASED / NOT MERGED TO MAIN**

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
  version readback, event/budget records.
- `pytest-full.txt` — **135 passed** product suite.
- `pytest-protocol.txt` — **6 passed** discriminating-instrument tests.
- `version.json` — CLI readback (`0.6.2` / `candidate_release`).
- `process/` — fresh review rounds, RCA/repair/regression record, acceptance,
  install probe and push readback.
- `process/pytest-full-loop1*.txt` — retained early full-run failures used for
  RCA (no hiding failed raw runs).

## Honest limits

- No held-out evaluation or new three-arm quality run was executed.
- No claim that v0.6.2 beats Native in quality or reaches 2–4× token cost.
- Local receipts are `TEST_ENV_ONLY`; PA-ASES is a local build/acceptance tool,
  not a CKRS runtime dependency.
- Tags `v0.6.1`, v0.5.0 and all frozen historical evidence remain untouched.
