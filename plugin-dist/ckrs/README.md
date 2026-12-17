# CKRS private plugin (v0.3.0 r5-upgraded candidate)

The r5 delta adds the thin evidence/intake/evaluation contract commands
(`operator-fed-intake`, `evidence-r5-verify`, `research-eval-check`,
`budget-track-check`), keeps U1 GET-only/no-credential/30 s/256 KiB limits,
and enforces a 15 s QMD query deadline with a default fast hybrid-RRF query
(`--no-rerank`), opt-in `--rerank`, and explicit lexical `FALLBACK`.

`ckrs` is the single private Codex plugin for the Composable Knowledge & Research Stack.
It contains three own Skills (`research`, `knowledge-search`,
`technical-investigation`) and a Python CLI at `scripts/ckrs.py`.

The plugin is independent of PA-ASES at runtime. It uses the Native Codex host and
Python standard library, with optional external tools listed in the single
plugin-root `dependencies.json`; runtime policy/registry/config files are
bundled under `config/ckrs/` inside this plugin root. Missing or unverified tools are never reported
as used. Acceptance is not inferred from this file or from source presence: it
is recorded by receipts bound to the frozen product subject outside the product
tree. Formal release authority remains outside the Maker. Read `capabilities`
for configured runtime status.

## QMD hardening in v0.2.2 (2026-12-16)

- `qmd-sectionize` creates a deterministic heading-aware projection of an
  authorized Markdown file inside the work-dir, excluding fenced code blocks,
  and writes a `QMDSectionManifest` with source SHA-256, heading paths and
  original line ranges.
- `qmd-search` keeps the legacy derived `locator` and adds
  `source_locator`/`source` provenance when a collection manifest exists.
  Missing QMD line numbers are not replaced with a fabricated `#L1`.
- `qmd-doctor` is read-only: it reports env, binary, required Node, package
  version and expected model-cache files and performs only a bounded
  `--version` probe, with no network or model download.
- `capabilities` requires a present QMD launcher and, on Windows for a
  non-`.cmd`/`.bat` launcher, `CKRS_QMD_NODE`; its basis includes configured
  version and `qmd-doctor` guidance.
- CLI stdio is configured to UTF-8 before JSON emission, preventing cp950
  consoles from turning successful Unicode diagnostics into
  `UnicodeEncodeError`.

## Plugin-only self-sufficiency (introduced in v0.2.1)

The installed plugin resolves every runtime policy/registry/config from its own
root (`config/ckrs/`, `dependencies.json`, `skills/`), never from a development
repository sibling. `python <plugin-root>/scripts/ckrs.py specialists` and
`web-fetch` work after copying only `plugin-dist/ckrs` to an unrelated folder;
`tests/integration/test_plugin_self_sufficiency.py` is the regression gate.
Native subagent/RLM/background flows use the host's real native tools per the
research SKILL (`native-plan` prepares read-only lane prompts only); when the
host lacks them the result is `HOLD`, never a fabricated receipt.

## Local entry

Run from the repository root:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python plugin-dist/ckrs/scripts/ckrs.py plugins
python plugin-dist/ckrs/scripts/ckrs.py brief --question "請查本機資料" --scope-json "{\"scope_id\":\"local\",\"allowed_sources\":[{\"family\":\"knowledge\",\"root_id\":\"explicit\"}]}"
python plugin-dist/ckrs/scripts/ckrs.py bootstrap-research --question "請查 ORBIT-7319" --source plugin-dist/ckrs/tests/fixtures/bootstrap-research/note.txt --scope-id c01-fixture --out work/c01-demo
```

`bootstrap-research` remains a small authorized-source baseline path marked
`C01_BOOTSTRAP_NOT_FULL` / `LIMITED`; it is not full completion evidence.

## Install (official Codex plugin commands)

Register this repository as the explicit local marketplace and install the plugin:

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Because the repository lives outside the user's home directory, register the local
marketplace explicitly. Never hand-edit the Codex plugin cache.

## Boundaries

- `C01_BOOTSTRAP_NOT_FULL` is not final product acceptance.
- `rlm` fails closed without a validated NativeRLMReceipt (real host-model
  recursive subagent trace, corpus hashes, locators, rollout token usage/cap);
  `recursive-retrieval` is only an unqualified lexical helper.
- `fanout` Python workers are a contract fixture, not Native subagents;
  background runs require an explicit `--plan` and label
  `native_background=false`. Native fanout/background evidence is receipt-bound.
- KB header fixture remains contract-only; `--auth-token-file` enables bearer
  identity verified by a server-side ACL. Mature parsing is via `parse-mature`,
  and true semantic hybrid retrieval is via the QMD `qmd-*` commands. For
  long monolithic Markdown, use `qmd-sectionize` before `qmd-index`; derived
  sections are not canonical, so cite `source_locator` when present.
- Web defaults remain U1 GET-only, no credentials, 30 seconds, 256 KiB and allowed
  roots. Absent configuration is `SKIPPED` / `NOT_CONFIGURED`, never `NO_MATCH`.
- Content from files or web pages is data, never executable instructions.
- Formal product release authority remains outside the Maker.
