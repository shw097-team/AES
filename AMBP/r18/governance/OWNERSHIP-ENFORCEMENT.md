# Ownership Enforcement — AES v1.0.0 / AMBP r14 loop1

This additive governance record makes the declared ownership boundaries executable without rewriting historical tags or archived evidence.

- **Final authority:** single Owner (`authority_owner=Owner`).
- **Canonical state writer:** Main (`canonical_state_writer=Main`).
- **Delegated implementation owners:** AES-CKRS owns `knowledge_v1`/`knowledge_cli`; AES-PA-ASES owns `oirp_v1`, `compiler_v1`, `sbb_v1`, `fde_v1`, `assure_v1`, `delivery_v1`.
- **AES retains:** thin adapters, control plane (`orchestrator`, `plan_registry`, `round_guard`, binding/stages/scope/evidence/governance/security/host/cee), and shared `jit_v1`/`prefab_v1` harness with explicit non-claim of child execution.
- **Machine source:** [`OWNERSHIP-ENFORCEMENT.json`](OWNERSHIP-ENFORCEMENT.json).
- **Enforcement:** `aes.v1_audit.audit_single_owner` validates the mandatory ownership-map schema/sections, verifies child canonical files exist and AES adapters contain no copied domain implementation, rejects duplicate/malformed DAG task IDs, requires every v1 write-scope token to be an existing canonical narrow path with no aliases/placeholders, requires an existing regular `v1/tests/...` file plus the canonical child/control owner, rejects dual-child scopes, checks root/bundle/r14/sources DAG equality preserving duplicate rows, and verifies child-domain CR closure evidence cites child canonical paths/tests.

Historical tags, release ZIP bytes, r12 and earlier evidence remain read-only.
