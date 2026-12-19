# CKRS v0.5.0 Primary Reactivation / v0.6 Deprecation Evidence

Date: 2026-12-19 (Owner-authorized rollback)

## Decision

- **Current primary / baseline:** CKRS **v0.5.0** (`main`, tag `v0.5.0`).
- **Deprecated counterexamples:** **v0.6.2** and **v0.6.1**
  (`DEPRECATED_COUNTEREXAMPLE`), with **v0.6.0** historical deprecated.
- Tags, GitHub Releases, ZIPs, receipts and frozen evidence are preserved
  unchanged for traceability; no history was rewritten.

## Why rollback

- v0.6.2 pre-registered held-out verdict was `INVALID`; descriptive judge
  means were below v0.6.1 in both judges; cost vs Native was wall 6.694×,
  main tokens 75.637×, aggregate tokens 83.234× (and vs v0.6.1 wall 2.116×,
  main tokens 3.663×). No quality or cost-superiority proof exists.
- v0.6.1 three-arm pilot was `EVAL_INVALID_CEILING`, full orchestration only
  2/4 cells, one critical error; cost vs Native was wall 3.726×, main tokens
  24.017×, aggregate tokens 28.063×.
- v0.5.0 is the lighter practical baseline. It is **not** a proven
  quality/cost winner: its public-RFC pilot remains `COST_FAIL`, quality
  gates did not pass, critical errors 0/0, preferences 4–4. Its historical
  v0.3.0 rollback LKG remains recorded.
- Design lesson: unconditional full Goal/ExecPlan/multi-subagent orchestration
  is rejected; future work should start from v0.5.0 and use JIT conditional
  escalation with budgets and a fresh pre-registered evaluation.

## Restored product identity

- Plugin tree:
  `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`
- Plugin manifest:
  `d62d398b2aa368f70de19f7888bc1e5323e31623bafc4b658f2c358b6047a2bd`
- Release artifact:
  `releases/ckrs-0.5.0-skills-plugin.zip` — 207,502 bytes, 48 files,
  SHA-256 `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`

## Authoritative markers

- Root `DEPRECATIONS.md`, `VERSION.json`, `README.md`, `AGENTS.md`,
  `RELEASE-STATUS.md`, `STATUS.md`.
- GitHub Release `v0.5.0` restored as latest; `v0.6.1`/`v0.6.2` release notes
  marked deprecated/counterexample without deleting historical artifacts.
