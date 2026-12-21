# CKRS v0.5.1 — Release Notes (2026-12-21)

- **Version**: `0.5.1` (formal release; Owner-authorized versioned promotion)
- **Previous primary**: `v0.5.0` (tag/zip/bytes preserved; rollback LKG)
- **Deprecated counterexamples**: `v0.6.1`, `v0.6.2` (unchanged)
- **Contract family**: `ckrs-v0.5.0` (unchanged; read-only `aes-handoff` protocol)
- **Canonical branch / tag**: `main` / `v0.5.1`

## Delivered

- Read-only `aes-handoff` strict guard (`skills/research/references/handoff/strict_guard.py`,
  `ckrs_module.py` accepts `ckrs@0.5.1`, contract family stays `ckrs-v0.5.0`).
- AIKD reference pack (`skills/research/references/knowledge/AIKD.md`,
  `AIKD-DISPOSITION.md`).
- CI fixture hardening (`tests/knowledge-search/test_c02.py`, plugin tests) and
  version metadata (`plugin.json`, `VERSION.json`, docs).
- Release artifact: `releases/ckrs-0.5.1-skills-plugin.zip` (root layout; excludes tests/caches).

## Evidence honesty

- v0.5.0 public-RFC dev pilot remains `COST_FAIL`; v0.3.0 formal evaluation v2 remains
  frozen historical evidence and is not reused. No claim that v0.5.1 is faster, cheaper,
  or globally superior to Native or v0.5.0.
- v0.5.1 promotion is under explicit Owner authorization and the pre-registered protocol
  `research/v0.5.1-promotion-2026-12-21/PREREG-PROTOCOL.md`: regression suite, identity/tree
  digest, extracted zip tree match, official isolated install probe, and v0.5.0 LKG rollback.
- License remains PENDING / all rights reserved.
