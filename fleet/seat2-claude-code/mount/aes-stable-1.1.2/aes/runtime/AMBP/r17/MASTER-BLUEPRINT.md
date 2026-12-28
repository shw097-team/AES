# MASTER-BLUEPRINT — AMBP r17 Audit-Remediated Construction Baseline

## 1. Summary
AMBP r17 is additive to r16. It preserves r14/r16 immutable bytes and 159 REQ/238 DAG/315 AC; 78 product ACs remain planned.

## 2. Reproduced r16 gaps closed by r17
1. r14/r16 immutability was manifest-self-consistent rather than externally tree-pinned.
2. Evidence/source manifest and attachment bytes were not rehashed.
3. Owner anchor provenance fields were shape-checked, not pinned/recomputed.
4. Bundle metadata could be injected and re-digested.
5. Oracle `test_node`/assertion identity was not exact-bound to sources.
6. Inherited trace case membership could be swapped without failure.
7. `scope_revision` incorrectly remained 14 in r16 scope; r17 uses 17.
8. The stale negative-mutant metadata count is corrected to 21 only in r17.

## 3. Non-negotiable boundaries
- Single Owner/Main canonical writer; no fourth runtime/plugin/scheduler/daemon/planner; PA owns intent ledger, CKRS owns evidence store, AES is thin control plane.
- All local receipts are `TEST_ENV_ONLY`; `host_authenticity_verified=false`.
- No release grant: `HOLD_NO_RELEASE`; never present blueprint-tested ACs as product release evidence.
