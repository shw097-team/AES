# STATUS — CKRS v0.6.1 (2026-12-19)

> **Candidate update (not released):** current feature-branch checkout is
> **v0.6.2** (`candidate_release` /
> `CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR`, branch
> `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19`, not merged to `main`).
> Formal primary release on `main` remains **v0.6.1**; rollback LKG `v0.5.0`. See
> `V0.6.2-THIN-MICROREFACTOR.md` and
> `research/v0.6.2-thin-microrefactor-2026.12.19/`. The release table below is
> historical formal v0.6.1 truth.

## Current product state

| Layer | State | Where recorded |
|---|---|---|
| Product | CKRS Codex plugin **v0.6.1** (`formal_release`) | `plugin-dist/ckrs/plugin.json`, `scripts/ckrs.py version` |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-19) | `RELEASE-STATUS.md`, `VERSION.json`, `CLOSEOUT.md` |
| Public repo | `main`; annotated release tag `v0.6.1`; GitHub Release `v0.6.1` | https://github.com/shw097-team/CKRS |
| Release artifact | `releases/ckrs-0.6.1-skills-plugin.zip` — 50 files, 230,157 bytes, SHA-256 `53a021db…0d4a09ad` | `releases/ckrs-0.6.1-release-receipt.json` |
| Final plugin tree | `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd` | `ckrs.py version`, `releases/ckrs-0.6.1-install-probe.json` |
| Final regression | **124 passed in 195.83 s** | `releases/ckrs-0.6.1-pytest.txt` / `pytest-receipt.json` |
| Protocol helpers | **6 passed** | `research/v0.6.1-orchestration-gates-2026.12.19/pytest-protocol.txt` |
| Install / rollback | Official isolated CLI install tree match; LKG `v0.5.0` rollback passed | `releases/ckrs-0.6.1-install-probe.json`, `package-report.json` |
| Fresh review | **ACCEPT**, no remaining P0/P1 after 3 rounds | `research/v0.6.1-orchestration-gates-2026.12.19/process/FRESH_REVIEW.md` |
| Rollback LKG | `v0.5.0` (prior formal primary release) | git history / tag / prior artifact |
| License | Pending — All rights reserved | `LICENSE-PENDING.md`, `NOTICE.md` |

## Evidence status (retain honestly)

- **v0.6-vs-Native R1:** `QUALITY_NOT_PROVEN`; native orchestration calls 0/6,
  mandatory contract load 0/6; CKRS 376 vs Native 375 combined, preference
  Native 6 / CKRS 4 / tie 2; ceiling saturation and blind-input leak. Not proof
  of inferiority and not proof of superiority.
- **v0.5 public-RFC dev pilot:** `COST_FAIL` (4 dev tasks × 2 arms × 1 repeat;
  wall 1.7285×, main tokens 3.0561×, aggregate 3.1428×).
- **v0.3.0 formal evaluation v2:** `UPGRADE_EFFECTIVE` frozen historical only;
  not reused for v0.6.1.
- **v0.4.1 SUNF-VNMCE:** task-level PASS only.
- No new held-out Native A/B for v0.6.1; no global quality/speed/cost claim.

## Current implementation

CKRS is a self-sufficient Codex plugin (`plugin-dist/ckrs/`) with three Skills
— `research`, `knowledge-search`, `technical-investigation` — and a CLI
(`scripts/ckrs.py`). v0.6.1 includes:

- Native orchestration gate across all three Skills:
  `host-activation-probe` → `research-bootstrap --capabilities-file` → native
  Goal/ExecPlan + 2–4 read-only subagents → `host-receipt-verify --phase
  activation` → gated research → `--phase completion` → `research-closeout`.
- Run-dir `research-gate.json` PENDING/ACTIVE/COMPLETED/BLOCKED with receipt
  hash cross-checks; missing/tampered/downgraded gates fail closed.
- Dispatcher-level gating/budget/actor controls and `NON_RESEARCH_ATOMIC`
  labeling; atomic profile `tool-budget.json` hard caps; fail-closed closeout.
- Adaptive OutcomeContract, JIT O0–O8 dynamic DAG, O1b/O3b gaps, trigger-only
  O6, evidence axes, report-audit, summary-first retrieval, portable manifests,
  QMD/parser/U1/KB boundaries, triggered cross-document completeness.
- Local protocol hardening helpers for blind-input audit/sanitize,
  treatment-order gate and ceiling/non-finite score gate.

## Quick verification

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```
