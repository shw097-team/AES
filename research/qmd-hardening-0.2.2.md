# CKRS v0.2.2 — QMD section provenance and preflight hardening

Status: **LOCAL CANDIDATE / TEST_ENV_ONLY**. This note is engineering evidence
for the v0.2.2 candidate branch; it is not a formal release, independent J5
qualification, or replacement for external same-subject receipts.

## Baseline findings

Prior local testing of CKRS v0.2.1 with pinned QMD v2.9.0 (`aa247d0`) found:

- a single 3,185-line Markdown document embedded as 82 chunks, but six hybrid
  queries returned only one document-level item each, with five locators
  pointing at `#L1`;
- splitting the same document into 222 heading sections restored multi-result
  semantic retrieval, but the ad-hoc splitting script was not a plugin
  capability and did not map derived positions back to the original source;
- Windows `cp950` stdout could raise `UnicodeEncodeError` while emitting valid
  Unicode diagnostics;
- `capabilities` checked only that `CKRS_QMD_BIN` was a file, not required Node,
  configured version, or model-cache readiness.

## v0.2.2 changes

- `qmd-sectionize --work-dir <dir> --collection <name> --source <md>` creates a
  deterministic heading-aware projection inside the work-dir (excluding fenced
  code blocks) and writes `.ckrs/qmd-sections/<name>.manifest.json` with source
  SHA-256, heading paths and original line ranges. All paths are checked
  against work-dir containment and reparse/symlink rejection.
- `qmd-search` preserves the legacy derived `locator` and adds
  `source_locator`, `source`, `locator_resolved` and `exact_line_resolved`.
  Missing QMD line numbers produce an explicit section-range locator instead of
  a fabricated `#L1`. Legacy result fields remain compatible.
- `qmd-doctor` is a read-only preflight for env, binary, required Node, package
  version, expected model-cache filenames and a bounded `--version` probe. It
  never downloads models or accesses the network.
- `capabilities` requires a present launcher and, on Windows for non-`.cmd` /
  non-`.bat` launchers, `CKRS_QMD_NODE`; its basis reports the configured
  version and points to `qmd-doctor`.
- CLI stdio is reconfigured to UTF-8 before JSON output, preventing cp950
  console failures without changing parsed JSON values.

## Workflow for long Markdown

```powershell
python <plugin-root>/scripts/ckrs.py qmd-doctor --cache-dir <cache-root>
python <plugin-root>/scripts/ckrs.py qmd-sectionize --work-dir <work-dir> --collection <name> --source <relative-markdown>
python <plugin-root>/scripts/ckrs.py qmd-init --work-dir <work-dir>
python <plugin-root>/scripts/ckrs.py qmd-index --work-dir <work-dir> --collection <name> --path .ckrs/qmd-sections/<name> --update --embed
python <plugin-root>/scripts/ckrs.py qmd-search --work-dir <work-dir> --collection <name> --query "<question>" --mode query --limit 5
```

Derived sections and the manifest are not canonical documents. Cite
`source_locator` when present, and re-run `qmd-update --embed` after source
changes.

## Local verification (2026-12-16)

- real QMD v2.9.0 doctor: `READY`, version `2.9.0`, model cache present;
- real section projection: 222 sections; three semantic queries returned five
  resolved results each with original source locators (`#L2594`, `#L2388`, etc.);
- monolithic control: one item returned, unresolved and at `#L1`;
- tests: 58 core tests + 6 new QMD hardening tests + 15 web-muse regression
  tests passed in separated groups (`79 passed`);
- duplicate qmd bundles: no change; preserved as the frozen v0.2.1 subject;
- frozen cases/expected/Oracle/receipts and web-muse base metadata: unchanged.

Limits: sectioning shapes retrieval and provenance, but does not prove semantic
ranking accuracy or overall architecture effectiveness; model-cache checks
verify filenames only, not model digests; real QMD smoke uses the locally
installed pinned runtime. Formal release remains `FAIL-CLOSED`.
