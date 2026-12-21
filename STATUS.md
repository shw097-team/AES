> **v0.5.2（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.2**（v0.5.1 的 metadata/packaging additive patch：修正 `VERSION.json` `blueprint_compiler` drift、重建一致封裝）；research runtime 語意與 contract family `ckrs-v0.5.0` 不變。v0.5.1 為 rollback LKG（tag／bytes 保留，ZIP SHA-256 `14762b2a…`）；v0.5.2 tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`、ZIP SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`、224,596 bytes／52 files；回歸 **106 passed**、official isolated install probe、LKG v0.5.1 rollback 通過；v0.6.1／v0.6.2 仍 `DEPRECATED_COUNTEREXAMPLE`；不宣稱品質／成本優勝。

> **v0.5.1（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.1**（additive patch on v0.5.0：read-only `aes-handoff` strict guard、AIKD reference pack、CI fixture hardening）。v0.5.0 為 rollback LKG（tag／bytes 保留）；v0.6.1／v0.6.2 仍為 `DEPRECATED_COUNTEREXAMPLE`。
>
> - Version: `0.5.1`；tag `v0.5.1`；tree `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`
> - Artifact: `releases/ckrs-0.5.1-skills-plugin.zip`（223,492 bytes；52 files；SHA-256 `14762b2a40f74a0ffcf48b1ce737670c6bfa6497ac980464dca57626f6486914`）
> - Verification: 106 passed；official isolated install probe tree match；LKG v0.5.0 rollback passed
> - Evidence: v0.5 public-RFC pilot 仍為 `COST_FAIL`；v0.3.0 v2 為凍結歷史證據；本版不宣稱品質／成本優勝；license PENDING。
> - 以下 v0.5.0 歷史發布段落保留。

# STATUS — CKRS v0.5.0 (2026-12-19)

> **Primary rollback:** v0.5.0 restored as current primary; v0.6.1/v0.6.2
> marked `DEPRECATED_COUNTEREXAMPLE`. See `DEPRECATIONS.md`.

## Current product state

| Layer | State | Where recorded |
|---|---|---|
| Product | CKRS Codex plugin **v0.5.0** (`formal_release`) | `plugin-dist/ckrs/plugin.json`, `scripts/ckrs.py version` |
| Release | **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-19) | `RELEASE-STATUS.md`, `CLOSEOUT.md`, `VERSION.json` |
| Public repo | `main` merged; annotated release tag `v0.5.0` | GitHub `shw097-team/CKRS` |
| Release artifact | `releases/ckrs-0.5.0-skills-plugin.zip` — 48 files, 207,502 bytes, SHA-256 `9a33989e...3cae37` | `RELEASE-STATUS.md`, `releases/ckrs-0.5.0-release-receipt.json` |
| Final plugin tree | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` | `ckrs.py version`, `releases/ckrs-0.5.0-install-probe.json` |
| Final regression | **104 passed** | `releases/ckrs-0.5.0-pytest.txt`, `releases/ckrs-0.5.0-pytest-receipt.json` |
| Install / rollback | Official isolated CLI install tree match; LKG `v0.3.0` rollback passed | `releases/ckrs-0.5.0-install-probe.json` |
| Rollback LKG | `v0.3.0` | git history / archived release snapshot / tag |
| License | Pending — All rights reserved | `LICENSE-PENDING.md`, `NOTICE.md` |

## Evidence status (retain honestly)

- **v0.4.1 SUNF-VNMCE isolated A/B:** task-level **PASS** (single task × 2
  repeats; CKRS 122/256 vs Native 113/256; wall 1.3027×; main tokens 1.4834×;
  aggregate 1.5537×; critical errors 0/0). Evidence:
  `research/v0.4.1-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/AB_RESULT.md`.
- **v0.5 public-RFC 4-task dev pilot (r3): `COST_FAIL`.** 8/8 valid cells,
  0 infrastructure errors, runtime probe ok, usage audit CKRS 4/4 vs Native
  0/4. Wall **1.7285×** (≤1.5×), main tokens **3.0561×** (≤2×), aggregate
  tokens **3.1428×** (≤2×); J1 31.75 vs 32.0, J2 31.5 vs 31.75; preferences
  4–4; critical errors 0/0. Evidence:
  `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/`.
- **v0.3.0 formal evaluation v2:** `UPGRADE_EFFECTIVE` (48×2×3) is frozen
  historical v0.3.0 evidence in `research/evidence-v2-2026.12.18/`; not reused
  as v0.5 acceptance.
- **No global superiority / speed / token-efficiency claim** is made for
  v0.5.0. Owner release authorization does not rewrite the `COST_FAIL` result.

## Current implementation

CKRS is a self-sufficient Codex plugin (`plugin-dist/ckrs/`) with three Skills
— `research`, `knowledge-search`, `technical-investigation` — and a CLI
(`scripts/ckrs.py`). It runs independently of PA-ASES. v0.5.0 includes:

- **Outcome-driven JIT/dynamic DAG:** adaptive `brief` OutcomeContract with
  coverage obligations; O0–O8 `jit-init`/`jit-advance`/`jit-status`; dynamic
  O1b/O3b gap nodes; trigger-monotonic O6; fail-closed budget checks.
- **Closure audit:** `report-audit` for requested dimensions, distinct
  locators, source-inventory coverage and explicit `file:line` validation;
  conditional `--strict-coverage` fail-closed behavior; audit gaps map to
  JIT O4 → O1b/O3b re-read.
- **Evidence/search/delivery:** four-axis `evidence-verify` (provenance,
  independence, semantic alignment, challenge); summary-first `search` with
  `--drilldown`; recomputable `ledger-summary`; portable
  `manifest-build`/`manifest-verify`.
- **Retained capabilities:** QMD 2.9.0 section-aware retrieval with 15 s fast
  hybrid-RRF default and explicit lexical fallback; mature parser path;
  evidence/evaluation contracts; technical investigation/RCA; U1 GET-only web
  limits; honest capability boundaries.

## Verification

- Product tests: **104 passed** on final release tree (fixtures excluded).
- Release artifact: 48 files; `plugin.json` version `0.5.0`; shortDescription
  27 chars; no tests/caches in zip; extracted tree equals source tree.
- Official isolated CLI install/list passed; LKG `v0.3.0` rollback/restore
  passed.
- Root `README.md`/`AGENTS.md` refactored for v0.5.0; CI version assertion
  `0.5.0`; plugin README updated; repository clean.

## Historical records

AMBP r2–r7 artifacts under `bundle/`, `packs/`, `snapshots/`, `support/`,
`approvals/`, `delivery/`, `cases/`, `evidence/`, `evaluation/`, and legacy
root files remain read-only historical records. Frozen v0.3.0 evaluation and
pre-release v0.5 candidate evidence are not rewritten; current release truth
is recorded in this file, `RELEASE-STATUS.md`, `CLOSEOUT.md`, `VERSION.json`,
`releases/` and `research/v0.5.0-outcome-closure-2026.12.19/`.
