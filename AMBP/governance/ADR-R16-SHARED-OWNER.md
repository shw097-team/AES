# ADR-R16 — Shared-owner boundary for CEE / JIT / prefab

- **Status:** ACCEPTED_LOCAL_CONSTRUCTION (TEST_ENV_ONLY, no release grant)
- **Decision:** `cee_v1`, `jit_v1`, and `prefab_v1` are shared AES control-plane
  harness capabilities with single owner `AES` (Main is the canonical writer).
- CEE remains `DESCRIPTIVE_ONLY`; it is never a relative-advantage or release gate.
- Child owner repos (PA-ASES, CKRS) consume interfaces or JSON receipts and
  must not copy AES control-plane modules or import the AES package.
- Domain capabilities remain child-owned: PA-ASES owns `oirp_v1`, `compiler_v1`,
  `sbb_v1`, `fde_v1`, `assure_v1`, `delivery_v1`; CKRS owns `knowledge_v1` and
  its production CLI/evidence-span store.
- No fourth runtime, second intent ledger, daemon or planner is introduced.

Machine-readable boundaries: `OWNERSHIP-BOUNDARY.json`,
`OWNERSHIP-MATRIX-R16.tsv`, and `capability-placement.json`.
