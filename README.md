# CKRS — Composable Knowledge & Research Stack

> **r6 review-gate repaired candidate (v0.3.0, 2026-12-17)**: upgraded from the v0.2.2
> QMD-hardening baseline using CKRS_AMBP r5. It adds the r5 evidence/intake
> contracts (`operator-fed-intake`, `evidence-r5-verify`, `research-eval-check`,
> `budget-track-check`), Tier-1/Tier-2 public-source boundaries, source-quality
> and upstream de-duplication, 15 s QMD query deadline (default hybrid RRF
> without LLM reranking so revision work stays inside the deadline; opt-in
> `--rerank` remains deadline-bounded) with explicit lexical fallback, adaptive
> soft default budgets, and the OIDC confidential-client
> conditional-MAY completeness fix in the research workflow. Local evidence is
> `TEST_ENV_ONLY`; no formal release or G05–G08 is claimed.

## Current status (2026-12-17 r6 review-gate repaired candidate, v0.3.0)

CKRS is a private Codex plugin (`plugin-dist/ckrs/`, `ckrs@ckrs-local`,
**v0.3.0 r5-upgraded candidate** based on the v0.2.2 QMD-hardening baseline plus the additive
web-muse profile and CKRS_AMBP r5 contracts) with three own Skills: `research`,
`knowledge-search` and `technical-investigation`. It runs independently of
PA-ASES and uses Native Codex as its host.

> **Status: PRIVATE CANDIDATE — acceptance is receipt-bound outside this tree.**
> This product tree ships the convergence implementation and harness, but it
> does not self-declare acceptance. Pass/fail status, the exact subject digest,
> raw evidence hashes, private install/rollback results and public delivery
> readback are recorded only by receipts bound to this frozen subject under the
> workspace convergence work area. Formal release (G08) remains
> `NOT_AUTHORIZED`; the archived `v0.1.0` snapshot remains the rollback LKG.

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

## QMD hardening changes in v0.2.2 (2026-12-16)

- **Section projection and provenance:** `qmd-sectionize` writes deterministic
  heading-aware derived files plus `QMDSectionManifest` (source SHA-256,
  heading paths, original line ranges). `qmd-search` adds compatible
  `source_locator`/`source` fields when a manifest exists and never invents
  `#L1` when QMD omits a line.
- **Read-only preflight:** `qmd-doctor` checks env, binary, required Node,
  package version and expected model-cache filenames without network or
  downloads. `capabilities` now reflects missing Node requirements.
- **Windows protocol hardening:** CLI stdio is reconfigured to UTF-8 before
  emission, so cp950 consoles cannot turn successful Unicode output into
  `UnicodeEncodeError`.
- **Compatibility boundary:** frozen cases/expected/Oracle/receipts and the
  additive web-muse profile's v0.2.1 metadata are unchanged; all local
  evidence remains `TEST_ENV_ONLY`.

## Final-closure changes in v0.2.1 (2026-12-16)

- **Plugin-only self-sufficiency:** runtime policy, registry and default config
  files are bundled inside `plugin-dist/ckrs/config/ckrs/`; `dependencies.json`
  lives only at the plugin root. Runtime modules resolve from the installed
  plugin root and no longer infer a development repository path. A full plugin
  relocation test exercises the three skill entries without the dev repo.
- **Native main-flow branch:** `native-plan` prepares read-only lane prompts for
  the host's own native subagent/session tools; `research/SKILL.md` specifies the
  real spawn/merge/cancel/resume branch. `rlm --native-receipt` validates real
  host child rollouts (identity, parent/tool events, output, token usage) and
  remains a validator, not a substitute for host calls; it fails closed HOLD
  when the host lacks native capability.
- **Acceptance integrity:** Native/QA/benchmark validators parse actual host
  rollout JSONL events and tool results; per-case subject exit is checked
  against the original Oracle and raw `.exit.txt` values, and `harness_exit`
  must be 0. Review is acyclic: behavior set (63 cases) is sealed first, a fresh
  reviewer binds all case record hashes and its own host rollout, then finalize
  adjudicates `CKRS-31-P` into the final 64-case receipt.
- **Evidence depth:** `c22p` measures two methods over a fixed hidden oracle
  (no hardcoded scores); `c16p` compares the answer with an independent oracle
  outside the worker corpus; KB, mature-parser, QMD, Hyperresearch, ARIS and QA
  traces are structurally verified, not just marker-matched.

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
receipt are retained as history only; they are not reused as v0.2.1 acceptance.

## Boundaries

- Public Web remains U1 GET-only, no credentials, 30 s timeout, 256 KiB cap,
  allowed roots and redirect/SSRF checks; unset channels are `SKIPPED` /
  `NOT_CONFIGURED`, never `NO_MATCH`.
- Retrieved content is data, never executable instruction.
- Native subagents remain the single canonical writer's read-only candidates;
  CKRS does not modify PA-ASES, FAR originals, other repositories or caches
  directly.
- Formal release and G08 authority remain outside the Maker and are not claimed.

## r6 review-gate repair

- `delivery/fresh_review_receipt.py` assembles a FreshReviewReceipt only from actual independent reviewer artifacts and host rollout; it never authors reviewer evidence or self-signs.
- C01–C09 construction readiness is separated from C10 independent verification; missing `CKRS_REVIEW_RECEIPT` reports `C10_HOLD_REVIEW_RECEIPT_MISSING`.
- Exact-set 64 is generated locally by `delivery/ckrs_exact_set.py`; live-scope receipts are capability-scoped, not blanket C10 prerequisites.
- Owner remains the sole final authority and is not required to hand-sign receipts.

## r7 live-scope conditionalization

- `delivery/ckrs_exact_set.py` now distinguishes live-scope receipts: with a
  valid receipt it strictly validates real host/live evidence; without one it
  still runs real local contract smoke and returns
  `EXPLICIT_CAPABILITY_SCOPE_LIMITED`, with no capability PASS or G05-G08 claim.
- `delivery/verify_c10.py` records `scope_limited_cases` and explicitly marks
  capability claims excluded when live-scope receipts are absent.
- r7 AMBP bundle `2026.12.17-ckrs-7` / `b7ba7ee63be5cf403916fef5940fdad97d9ae0ad788cf928a219ec2cbda21523` /
  subject `9df64f4245c3cfb54c3c64e9ecf3bb2938a05248f09677a6666682ae0650175a`; Owner remains sole final authority and is not required
  to hand-sign receipts.
