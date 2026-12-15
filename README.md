# CKRS — Composable Knowledge & Research Stack

## Current status (2026-12-15 convergence candidate)

CKRS is a private Codex plugin (`plugin-dist/ckrs/`, `ckrs@ckrs-local`,
**v0.2.0 convergence candidate**) with three own Skills: `research`,
`knowledge-search` and `technical-investigation`. It runs independently of
PA-ASES and uses Native Codex as its host.

> **Status: PARTIAL / capability HOLD.** This candidate hardens false-green
> acceptance and delivers real local search, parsing, evidence/RCA, bounded
> background worker and raw-derived evidence-challenge paths. Required
> native-session E2E, qualified RLM, mature Docling/QMD/KB auth receipts and
> Native background receipts are still HOLD/BLOCKED in this environment.
> The known-good main private install remains `v0.1.0`; `v0.2.0` is a candidate,
> not a formal release.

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

- `rlm` fails closed with `RLM_PROVIDER_NOT_INSTALLED`. The deterministic
  `recursive-retrieval` helper reports `qualified=false`, `answer=null` and
  `model_calls=0`; it is never accepted as RLM positive evidence.
- `research-start` requires an explicit task `--plan`; tasks execute a
  read-only Python worker and persist verified stdout/stderr/artifact digests.
  It is labeled `python_bounded_local_runner`, `native_background=false`.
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
- `delivery/ckrs_exact_set.py` requires receipt-bound same-subject evidence for
  Native E2E/fanout, real KB auth, Docling, QMD and fresh review; legacy
  `fresh-review.md` length is no longer sufficient.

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
