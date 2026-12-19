# STATUS — CKRS v0.6.2 (2026-12-19)

## Current product state

| Layer | State | Where recorded |
|---|---|---|
| Product | CKRS Codex plugin **v0.6.2** (`formal_release`) | `plugin-dist/ckrs/plugin.json`, `scripts/ckrs.py version` |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-19) | `RELEASE-STATUS.md`, `VERSION.json`, `CLOSEOUT.md` |
| Public repo | `main`; annotated release tag `v0.6.2`; GitHub Release `v0.6.2` | https://github.com/shw097-team/CKRS |
| Release artifact | `releases/ckrs-0.6.2-skills-plugin.zip` — 50 files, 240,479 bytes, SHA-256 `860ab3bc…e80772b2e` | `releases/ckrs-0.6.2-release-receipt.json` |
| Final plugin tree | `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa` | `ckrs.py version`, `releases/ckrs-0.6.2-install-probe.json` |
| Plugin manifest | `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa` | `plugin-dist/ckrs/plugin.json` |
| Final regression | **141 passed in 352.91 s** | `releases/ckrs-0.6.2-pytest.txt` / `pytest-receipt.json` |
| Protocol tests | **6 passed in 0.24 s** | `research/v0.6.2-formal-release-2026.12.19/pytest-protocol.txt` |
| Install / rollback | Official isolated CLI install tree match; LKG `v0.6.1` rollback passed | `releases/ckrs-0.6.2-install-probe.json`, `package-report.json` |
| Fresh review | **ACCEPT** (R10 A/B), no remaining P0/P1 | `research/v0.6.2-promotion-readiness-2026.12.19/process/` |
| Rollback LKG | `v0.6.1` (prior formal primary release) | git history / tag / prior artifact |
| Older LKG | `v0.5.0` (historical) | git history / tag / prior artifact |
| License | Pending — All rights reserved | `LICENSE-PENDING.md`, `NOTICE.md` |

## Evidence status (retain honestly)

- **v0.6.2 held-out three-arm confirmation:** `INVALID`. 4 new RFC tasks ×
  3 arms × 1 repeat; 12/12 cells valid after one logged same-input
  infrastructure retry; judges failed calibration, j1 had a checklist-set
  schema mismatch, ceiling saturated and the activation analyzer gate failed.
  Descriptive cost ratios ckrs062/Native: activity 6.694×, elapsed 6.641×,
  main tokens 75.637×, aggregate tokens 83.234×. No quality/cost claim.
- **v0.6.1 three-arm pilot:** `EVAL_INVALID_CEILING`.
- **v0.6-vs-Native R1:** `QUALITY_NOT_PROVEN`.
- **v0.5 public-RFC pilot:** `COST_FAIL`.
- **v0.4.1 SUNF-VNMCE:** task-level PASS only; **v0.3.0 evaluation v2:**
  frozen historical `UPGRADE_EFFECTIVE`, not reused.

## Current implementation

CKRS is a self-sufficient Codex plugin (`plugin-dist/ckrs/`) with three Skills
— `research`, `knowledge-search`, `technical-investigation` — and a CLI
(`scripts/ckrs.py`). v0.6.2 adds:

- `CKRS_ENTRY_ROUTE_V1` deterministic routing certificate and closeout
  enforcement (full research gate vs explicit single-locator atomic lookup).
- Thinner full orchestration: `max_gap_rounds=1` for short_fast/standard,
  invariant lane limits (2 initial / 4 total), recorded O4 gap requirement
  for extra lanes, closeout-integrated completion transition.
- Hard tool budget v2 (`search_batches`, `evidence_verify_calls`) and
  case-insensitive `search-batch` dedupe.
- Normative-strength audit across explicit locators, including
  English/traditional/simplified Chinese edge normalization, fail-closed
  before manifest/completion.
- Discriminating evaluation instrument v2 and judge-bundle/raw-write hardening.

It retains the v0.6.1 native-orchestration gate, run-dir gate lifecycle,
role/atomic boundaries, budgets, fail-closed closeout, adaptive
OutcomeContract/JIT O0–O8, evidence axes, summary-first retrieval, portable
manifests, QMD/parser/U1/KB boundaries and triggered cross-document
completeness.

## Quick verification

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider `
  --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```
