# CKRS v0.5.0 — Owner-authorized primary release (Outcome-Driven Closure)

CKRS v0.5.0 is formally released, promoted to primary use and product-closed
on `main` under explicit Owner authorization on **2026-12-19**.

- **Tag:** `v0.5.0` · **Branch:** `main`
- **Rollback LKG:** `v0.3.0`
- **Final plugin tree SHA-256:** `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`
- **License:** pending — All rights reserved until the Owner selects terms
  (`LICENSE-PENDING.md`, `NOTICE.md`)

## Evidence honesty (read before interpreting release)

This is an Owner-authorized release decision; it does not erase or upgrade
the underlying evaluation verdicts:

- **v0.4.1 SUNF-VNMCE isolated A/B — task-level PASS only:** 2 arms ×
  2 repeats; CKRS 122/256 vs Native 113/256; wall 1.3027×; main tokens
  1.4834×; aggregate tokens 1.5537×; critical errors 0/0. Scope is one task;
  it is not a broad benchmark.
- **v0.5 public-RFC dev pilot (r3) — `COST_FAIL`:** 4 formal-v2 dev tasks
  (`S1-02`, `S2-03`, `S3-02`, `S4-03`) × 2 arms × 1 repeat; 2 fresh blind
  judges; public RFC 6749/7636/9449/9700 only.
  - Wall **1.7285×** (gate ≤1.5×), main tokens **3.0561×** (gate ≤2.0×),
    aggregate tokens **3.1428×** (gate ≤2.0×).
  - J1 average /32: CKRS 31.75 vs Native 32.0; J2: CKRS 31.5 vs Native 31.75.
  - Preferences 4–4 (both judges preferred CKRS on S1-02/S2-03 and Native on
    S3-02/S4-03); critical errors 0/0; required points 17/17 both arms.
  - Root cause: 20–29 CKRS tool calls vs 4–16 Native on short tasks caused
    cumulative input-token overhead; S3/S4 lacked some cross-RFC alternatives/
    negative tests. v0.6 proposals are recorded but **not implemented**.
- **v0.3.0 formal evaluation v2** (`UPGRADE_EFFECTIVE`, 48×2×3): frozen
  historical evidence in `research/evidence-v2-2026.12.18/`, not reused as
  v0.5 acceptance.

Do **not** describe v0.5.0 as globally faster, cheaper, or more capable than
Native research.

## What's in v0.5.0

- Adaptive OutcomeContract (`brief`) with coverage obligations and evidence/
  budget policy.
- Executable JIT O0–O8 dynamic DAG (`jit-init` / `jit-advance` / `jit-status`)
  with O1b/O3b gap nodes, trigger-monotonic O6 and fail-closed budgets.
- Deterministic `report-audit` for requested dimensions, distinct locators,
  source coverage and explicit `file:line` validation; conditional
  `--strict-coverage`; gaps trigger O4 → O1b/O3b re-read.
- Four-axis `evidence-verify` (provenance, independence, semantic alignment,
  challenge); summary-first `search` with `--drilldown`; portable
  `manifest-build` / `manifest-verify`.
- Retained three Skills, QMD 2.9.0 deadline/fallback semantics, mature parser
  path, evidence/evaluation contracts, technical investigation/RCA and U1
  public-web limits.
- Refactored root `README.md` / `AGENTS.md`, release/status/closeout docs,
  plugin README, `release_class: formal_release` CLI metadata and CI version
  assertion `0.5.0`.

## GPT (ChatGPT) plugin update artifact

- **Asset:** `ckrs-0.5.0-skills-plugin.zip` (attached to this release)
- **SHA-256:** `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`
- **Size / files:** 207,502 bytes; 48 files
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for the three
  Skills; `scripts/`, `config/`, `dependencies.json`, `README.md`; excludes
  `tests/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- Upload to GPT (ChatGPT) to update the CKRS plugin.

## Verification

- Final release regression: **104 passed** in 130.39s
  (`releases/ckrs-0.5.0-pytest.txt`,
  `releases/ckrs-0.5.0-pytest-receipt.json`).
- Package self-check: extracted zip `version` matched source tree
  `6fbabda2...7ce82f`; `release_class: formal_release`;
  `runtime_dependency_on_pa_ases: false`.
- Official isolated Codex CLI install/list probe passed and installed tree
  matched source (`releases/ckrs-0.5.0-install-probe.json`).
- LKG `v0.3.0` zip SHA verified; rollback and restore drill passed.
- Release docs/evidence: `RELEASE-STATUS.md`, `STATUS.md`, `CLOSEOUT.md`,
  `releases/`, `research/v0.5.0-outcome-closure-2026.12.19/`.

## Rollback

Rollback LKG: `v0.3.0`. Prior formal release tag, evidence and archive remain
available; historical tags/receipts and frozen v2 evidence are unchanged.
