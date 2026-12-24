# CKRS v0.7.0 — Release Notes (2026-12-24)

- **Version**: `0.7.0`; formal release; tag `v0.7.0`; rollback LKG `v0.6.0`.
- **Release artifact**: `releases/ckrs-0.7.0-skills-plugin.zip` — 57 files, 265,421 bytes, SHA-256 `ad804c388bfa6670fb051702078d80401e51269b54932dd2e3c525e66a8cfcea`.
- **Plugin tree SHA-256**: `0b37a6eedb6fdf697f80bc5369d35e63719f40d1fb9f109c85b3e81466f32f7c`; manifest `df8c3cb9807cb848250dba3309942f4fd126609a3aa7f7f661a66c171990cf73`.
- **Package layout**: plugin.json at root; scripts/config/skills/README included; tests, caches, bytecode excluded; LF-normalized; fixed ZIP timestamps; deterministic via `scripts/build_release.py`.

## Ownership upgrade

- Adds canonical CKRS-owned `scripts/ckrs_runtime/knowledge_v1.py`: RAW→STRUCTURE→SEMANTICS→JIT single-source store, ACL prefilter, EvidenceSpan, deterministic lexical retrieval/fallback, digest invalidation, `semantic_pass=false` receipts, RRR boundary and AIKD/semantic-ledger validators.
- Carries forward v0.6.0 AIKD runtime, strict evidence axes, strict `aes-handoff` guard and tree-pin reconciliation.
- AES thin adapter delegates knowledge_v1 to this runtime; AES tests verify the boundary.

## Verification

- Full regression: **124 passed** — `releases/ckrs-0.7.0-pytest.txt` / receipt.
- Official isolated Codex install probe: version 0.7.0 installed; tree digest matches `0b37a6ee…`.
- LKG drill: v0.6.0 archive installed in isolated marketplace; historical tag/bytes preserved.
- Evidence ceiling: `TEST_ENV_ONLY`; `host_authenticity_verified=false`.

## Boundaries

- Runtime independent of PA-ASES.
- Historical v0.5 public-RFC pilot `COST_FAIL` and frozen evidence unchanged; no superiority/cost claim.
- External evaluation, license selection, J5/host signature are optional non-blocking.
