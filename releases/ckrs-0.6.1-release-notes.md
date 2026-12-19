# CKRS v0.6.1 — Native Orchestration Gates (Owner-authorized primary release)

**Release date:** 2026-12-19 · **Channel:** main · **Tag:** v0.6.1  
**Rollback LKG:** v0.5.0 (formal primary release, tag/evidence preserved)  
**License:** Pending — All rights reserved until Owner specifies terms (`LICENSE-PENDING.md`, `NOTICE.md`)

## Summary

v0.6.1 promotes the v0.6 native-orchestration candidate plus its gate hardening
to the primary CKRS release on `main`. It keeps Native Codex as the sole
execution plane for Goal, Plan and subagents; CKRS adds routing/enforcement,
evidence discipline, JIT gap closure, budgets and fail-closed delivery without
creating a second runtime or scheduler.

Owner authorization promotes this release to primary use and publication. It
does not erase or upgrade prior evidence verdicts.

## Delivered changes

- **Three-entry native gate** across `research`, `knowledge-search` and
  `technical-investigation` Skills (`CKRS_NATIVE_ORCHESTRATION_GATE_V1`).
- **Capability probe + bootstrap gate:** `host-activation-probe`; READY
  `research-bootstrap` requires `--capabilities-file`, fails closed before
  brief/JIT/lanes/gate when absent or blocked, and remains retryable.
- **Run-dir gate lifecycle:** `research-gate.json` PENDING/ACTIVE/COMPLETED/
  BLOCKED with activation/completion receipt hash cross-checks; missing,
  tampered, downgraded or deleted gates fail closed.
- **Roles & compatibility:** lifecycle/final commands reject explicit lane
  actors; local `--actor` is declarative defense-in-depth; harness/rollout is
  authoritative. Dispatcher gates/budgets `search`, `search-batch`,
  `engineering-research`, `qmd-search`, `kb-search`, `web-fetch`, `rca-*` and
  `evidence-*`; raw non-run-dir calls are labeled `NON_RESEARCH_ATOMIC` and
  are not full research or valid A/B treatment.
- **Hard profile tool budget:** atomic `tool-budget.json` caps for short_fast/
  standard/deep on search rounds, queries, drilldowns and gated calls;
  duplicate-query dedupe; refusal does not mutate counters or leave output.
- **Fail-closed closeout:** completion recorded only after report-audit, ledger
  summary, manifest build and manifest verify succeed.
- **Parser hardening:** all `JsonParser` subclasses disable `allow_abbrev`.
- **Protocol helpers:** blind-input audit/sanitize, treatment-order gate and
  ceiling/non-finite score gate under
  `research/v0.6.1-orchestration-gates-2026.12.19/protocol/`.
- **Preserved contracts:** adaptive OutcomeContract/JIT O0–O8, evidence axes,
  report-audit, summary-first retrieval, portable manifests, QMD/parser/U1/KB
  boundaries, native orchestration commands and triggered cross-document
  completeness.

## Regression and release verification

- Product regression: **124 passed in 195.83s**
  (`releases/ckrs-0.6.1-pytest.txt` / `releases/ckrs-0.6.1-pytest-receipt.json`).
- Protocol helper tests: **6 passed**
  (`research/v0.6.1-orchestration-gates-2026.12.19/pytest-protocol.txt`).
- Fresh-context independent review: **ACCEPT**, no remaining P0/P1 after three
  rounds (`research/v0.6.1-orchestration-gates-2026.12.19/process/FRESH_REVIEW.md`).
- AMBP compiled/self-checked/imported with PA-ASES Blueprint Compiler and FDE
  Stack (bundle digest `0dfe5d01822c678d58634efffbacfb9f386a3dca56555c73325519aa48af252d`,
  T01–T07 APPLIED).
- Official isolated Codex CLI install probe: version `0.6.1`, formal release,
  installed tree matches source; rollback drill to LKG v0.5.0 and restore
  passed (`releases/ckrs-0.6.1-install-probe.json`).
- Package tree match: extracted-source plugin tree digest
  `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`.

## GPT (ChatGPT) plugin update archive

- **File:** `releases/ckrs-0.6.1-skills-plugin.zip`
- **SHA-256:** `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad`
- **Size / files:** 230,157 bytes; 50 files
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for
  `research`, `knowledge-search`, `technical-investigation`; supporting
  `scripts/`, `config/`, `dependencies.json`, `README.md`. Excludes `tests/`,
  `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Manifest SHA-256:** `400ae96a136b00e7291aa6bbf69540d2dc74ce9d90c7c342f5e36f98e916161f`
- **Package report SHA-256:** `e449b479aaabd53509e1b8e8fff5f15cb2a23390084c6e2181049c90b3812537`
- Upload this archive to GPT (ChatGPT) to update the CKRS plugin.

## Evidence honesty (retained)

- v0.5 public-RFC pilot remains **`COST_FAIL`**; v0.3.0 formal v2 evidence is
  frozen historical, not reused; v0.4.1 SUNF-VNMCE task gate is scope-limited.
- v0.6 vs Native R1 verdict remains **`QUALITY_NOT_PROVEN`**: native
  orchestration activation was 0/6, mandatory contract load was 0/6, judge
  ceiling saturation and blind-input leakage were present. It is not evidence
  that CKRS core research capability is inferior; nor proof of superiority.
- **No new held-out Native A/B was run for v0.6.1.** No global quality,
  speed or 2–4× cost superiority claim is made.
- Unsigned local receipts verify structure/run binding only; host authenticity
  remains `false`. Protocol helpers are local gates, not an independent judge
  or oracle.

## Upgrade / rollback

- Update GPT CKRS plugin with the zip above; for Codex CLI use official
  `codex plugin marketplace add <repo>` + `codex plugin add ckrs@ckrs-local`.
- Roll back to LKG `v0.5.0` using tag `v0.5.0` / prior release zip if needed;
  `main` and v0.5.0 evidence remain preserved.
