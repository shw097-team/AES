# CKRS — Composable Knowledge & Research Stack

## Current status (2026-12-15 convergence candidate)

CKRS is a private Codex plugin (`plugin-dist/ckrs/`, `ckrs@ckrs-local`,
**v0.2.0 convergence candidate**) with three own Skills: `research`,
`knowledge-search` and `technical-investigation`. It runs independently of
PA-ASES and uses Native Codex as its host.

> **Status: PRIVATE CANDIDATE — local TEST_ENV_ONLY capability convergence
> complete.** This candidate closes the named false greens and adds real
> native-session E2E, native subagent fanout/background/scoped resume,
> native-model recursive RLM receipts, pinned QMD v2.9.0 hybrid retrieval,
> mature PDF/OOXML/OCR parsing, authenticated read-only KB wiring,
> Hyperresearch scoped PoC, selected ARIS method adaptation and same-subject
> receipt gating. Formal release (G08) remains `NOT_AUTHORIZED`; the previous
> `v0.1.0` snapshot remains the rollback LKG.

Install with the official CLI (never hand-edit the plugin cache):

```powershell
codex plugin marketplace add <CKRS-repository-root>
codex plugin add ckrs@ckrs-local
codex plugin list --marketplace ckrs-local --json
```

Read the installed version and honest capability matrix:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python plugin-dist/ckrs/scripts/ckrs.py plugins
```

## Capability boundaries changed in v0.2.0

- `rlm` fails closed without a receipt; `rlm --native-receipt` validates a
  host-model recursive subagent receipt (corpus hashes, parent/child trace,
  source locators, host rollout token usage/cap). The deterministic
  `recursive-retrieval` helper remains `qualified=false` and is never accepted
  as RLM positive evidence.
- `research-start` requires an explicit task `--plan`; the local worker runner
  persists verified stdout/stderr/artifact digests and remains labeled
  `native_background=false`. Native session background/restart/cancel evidence
  is accepted only via receipt-bound host session traces.
- `fanout` is a Python worker contract fixture, explicitly
  `native_subagents=false` / `host_sandbox=false`; Native subagent acceptance
  requires a host-session receipt.
- `evidence-challenge` rejects prefilled `revised_conclusion` and self-declared
  `experiment.status=RUN`; it executes a Python experiment in a workspace and
  derives `observed` from raw stdout. Counterexamples require a locator.
- `evidence-verify` executes the challenge query against supplied excerpts
  instead of trusting self-attested `ran/outcome`.
- `research-reconcile` requires a structured receiver observation and verifies
  it against actual artifact/process state.
- `specialist-deep` is `COMPLETE` only when all U1 branches are HIT; `LIMITED`
  is never a complete positive PASS. The local HTTP KB fixture is labeled as a
  contract-only unauthenticated header fixture, not a real ACL.
- `parse-mature` uses existing official-runtime pdfplumber/pypdfium2/
  python-docx/openpyxl/python-pptx and Windows OCR as a qualified mature
  equivalent; `qmd-init/index/update/search` wire pinned QMD v2.9.0 through
  isolated config/cache and scoped collections; KB connectors support
  bearer-token-file identity against server ACLs.
- `delivery/ckrs_exact_set.py` requires receipt-bound same-subject evidence for
  Native E2E/fanout/RLM/background, real KB auth, mature parser, QMD,
  Hyperresearch/ARIS selected reuse and fresh review; legacy `fresh-review.md`
  length is no longer sufficient.

Dependencies, pinned upstream commits, licenses and fallbacks are in
`config/ckrs/dependencies.json`, `config/ckrs/research/specialists/registry.json`
and `sources/pins.json`.

## Repository navigation

| Purpose | Path |
|---|---|
| Product plugin | `plugin-dist/ckrs/` |
| Behavior specification (32 REQ / 64 scenarios) | `openspec/changes/build-ckrs/specs/` |
| Frozen verification plan / cases | `cases/cases.tsv`, `cases/expected-case-ids.json`, `cases/verification-plan.md` |
| Project-native exact-set harness | `delivery/ckrs_exact_set.py` |
| Tests | `plugin-dist/ckrs/tests/`, `tests/` |
| Dependency / pin inventory | `config/ckrs/`, `sources/pins.json` |
| Continuation / status | `STATUS.md`, `HANDOFF.md`, `RESUME.md`, `CLOSEOUT.md` |
| Historical AMBP artifacts | `bundle/`, `packs/`, `snapshots/`, `support/` |

Historical C01–C10 APPLIED checkpoints and the old 64/64 `TEST_ENV_ONLY`
receipt are retained as history only; they are not reused as v0.2.0 acceptance.

## Boundaries

- Public Web remains U1 GET-only, no credentials, 30 s timeout, 256 KiB cap,
  allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` /
  `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instruction.
- Native subagents remain the single canonical writer's read-only candidates;
  CKRS does not modify PA-ASES, FAR originals, other repositories or caches
  directly.
- Formal release and G08 authority remain outside the Maker and are not claimed.
