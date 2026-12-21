# CKRS v0.5.1 — Pre-registered promotion protocol (2026-12-21)

## Scope

v0.5.1 is an **additive patch** on the formal v0.5.0 Outcome-Driven Closure
contract. Changes since v0.5.0:

- read-only `aes-handoff` strict guard (`skills/research/references/handoff/strict_guard.py`,
  `ckrs_module.py` version check updated to 0.5.1; contract family stays `ckrs-v0.5.0`);
- AIKD reference pack (`skills/research/references/knowledge/AIKD.md`,
  `AIKD-DISPOSITION.md`);
- CI fixture hardening (`tests/...`, plugin tests) and plugin README/version metadata.

No research runtime algorithm, JIT DAG, evidence axis, or report-audit behavior is changed.
Deprecated v0.6.1/v0.6.2 contracts remain deprecated counterexamples.

## Pre-registered gates (fixed before execution)

1. **Identity**: `ckrs.py version` reports `version: 0.5.1`,
   `plugin_tree_sha256` equals the release tree digest, `runtime_dependency_on_pa_ases: false`,
   `release_class: formal_release`.
2. **Regression quality gate**: full product suite
   `python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests`
   must pass 100% with 0 failed. Raw log and receipt are stored under `releases/`.
3. **Packaging**: `releases/ckrs-0.5.1-skills-plugin.zip` (root layout, excludes tests/caches)
   extracted tree digest must equal the source plugin tree digest.
4. **Official install probe**: isolated `CODEX_HOME` official `codex plugin marketplace add`
   / `plugin add` / `plugin list` readback; installed version 0.5.1 and tree match.
5. **LKG rollback drill**: v0.5.0 release zip SHA-256 verified; rollback to v0.5.0 and
   restore to v0.5.1 succeeds.
6. **Honesty boundary**: no claim of quality/cost superiority over Native or v0.5.0 is made.
   The v0.5.0 public-RFC dev pilot remains `COST_FAIL`; v0.3.0 formal evaluation v2 remains
   frozen historical evidence. Any future comparative claim requires a new pre-registered
   protocol under a new version/iteration (DEPRECATIONS.md).

## Decision rule

Owner explicitly authorized the versioned promotion CR on 2026-12-21. Under that
authorization, v0.5.1 is promoted when gates 1–5 pass; gate 6 limits claims, not the
additive patch release. If any of gates 1–5 fails, promotion fails closed and v0.5.0
remains primary.
