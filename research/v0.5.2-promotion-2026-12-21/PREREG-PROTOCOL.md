# CKRS v0.5.2 — Pre-registered promotion protocol (2026-12-21)

## Scope

v0.5.2 is an **additive metadata and packaging patch** on the formally
released v0.5.1 baseline. It corrects the repo `VERSION.json` toolchain
metadata drift (`blueprint_compiler` 0.3.4 → 0.3.5), advances the plugin
identity to `0.5.2` for a coherent versioned release, and preserves all
research runtime semantics, contract family names (`ckrs-v0.5.0`), and frozen
evidence.

## Pre-registered promotion gates

1. **Identity**: `ckrs.py version` reports `version: 0.5.2`,
   `release_class: formal_release`,
   `foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`,
   `runtime_dependency_on_pa_ases: false`, and the final plugin tree digest.
2. **Regression**: full CKRS suite (root tests + `plugin-dist/ckrs/tests`,
   excluding technical-investigation fixtures) passes with an exact log and
   receipt bound to the final plugin tree.
3. **Packaging**: `releases/ckrs-0.5.2-skills-plugin.zip` root layout
   (`plugin.json` at ZIP root; skills/scripts/config/dependencies), excluding
   tests and caches; extracted ZIP tree digest equals source plugin tree.
4. **Official install**: fresh isolated `CODEX_HOME` official CLI
   `marketplace add` / `plugin add` / `plugin list` succeeds and reads back
   version `0.5.2` / matching tree.
5. **Rollback LKG**: existing `v0.5.1` ZIP (bytes preserved,
   SHA-256 `14762b2a…`) installs in a separate isolated home and restores to
   `0.5.2` with tree match.
6. **Claim boundary**: `LICENSE-PENDING` / all rights reserved,
   `PRODUCT_HOLD` / J5 pending unchanged; no quality/cost/speed superiority
   claim; v0.5 public-RFC pilot remains `COST_FAIL`; deprecated v0.6.x remains
   `DEPRECATED_COUNTEREXAMPLE`.

## Promotion decision

Under explicit Owner authorization on 2026-12-21, v0.5.2 is promoted to
primary on `main` when gates 1–5 pass; gate 6 limits claims and does not
authorize relaxing the checks.

