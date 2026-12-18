# STATUS — CKRS v0.3.0 (2026-12-18)

## Current product state

| Layer | State | Where recorded |
|---|---|---|
| Product | CKRS Codex plugin **v0.3.0** | `plugin-dist/ckrs/plugin.json` |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** | `RELEASE-STATUS.md`, `CLOSEOUT.md`, `VERSION.json` |
| Public repo | `main` merged; release tag `v0.3.0` | GitHub `shw097-team/CKRS` |
| Formal evaluation v2 | **`UPGRADE_EFFECTIVE`** (official compare) | `research/evidence-v2-2026.12.18/` |
| Release artifact | `releases/ckrs-0.3.0-skills-plugin.zip` SHA-256 `cdaaecd4...21ba0` | `RELEASE-STATUS.md` |
| Rollback LKG | `v0.2.1` | git history / archived release snapshot |
| License | Pending — All rights reserved | `LICENSE-PENDING.md`, `NOTICE.md` |

## Current implementation

CKRS is a self-sufficient Codex plugin (`plugin-dist/ckrs/`) with three Skills — `research`, `knowledge-search`, `technical-investigation` — and a Python CLI (`scripts/ckrs.py`). It runs independently of PA-ASES. v0.3.0 includes:

- research workflow upgrades: literal question-clause closure, named/implicated RFC section normative sweep, depth closure, old/new RFC contrast, deterministic verbatim citation binding;
- QMD hardening: section-aware provenance, `qmd-doctor`, fast hybrid-RRF default (`--no-rerank`, `query_rrf_no_rerank`) within the 15 s deadline, opt-in `--rerank`, explicit lexical `FALLBACK`;
- evidence/evaluation contracts and controlled high-allowance budget policy;
- live-scope conditionalization with explicit `EXPLICIT_CAPABILITY_SCOPE_LIMITED` when receipts are absent (no capability or G05–G08 overclaim).

## Verification

- Product tests: **86 passed** (`tests/` + `plugin-dist/ckrs/tests`, fixtures excluded).
- Formal evaluation v2: 48 tasks × 2 repeats × 3 arms; 3-judge median/majority; all 288 answers citation-valid; official verdict `UPGRADE_EFFECTIVE` (comparison digest `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`).
- Release package: 45 files; `plugin.json` version `0.3.0`; shortDescription 27 chars; no tests/caches in zip.

## Historical records

AMBP r2–r7 artifacts under `bundle/`, `packs/`, `snapshots/`, `support/`, `approvals/`, `delivery/`, `cases/`, `evidence/` and the former detailed AMBP status text are historical records of earlier milestones. They are retained read-only and are not current release or acceptance truth. See git history for the prior frozen status documents.
