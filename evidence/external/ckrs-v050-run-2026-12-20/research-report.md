# CKRS v0.5.0 Integration Run — Structural Evidence

## findings

This run was produced by the mounted CKRS v0.5.0 CLI for AES v0.3.0 integration.
It is an OutcomeContract/JIT research artifact, not a host attestation or a
quality/synergy proof. It provides a real, hash-verifiable v0.5 run shape for
`aes bind-ckrs-v050` and activation `--ckrs-full`.

The CKRS Owner decision and rollback evidence establish v0.5.0 as the baseline
and isolate v0.6.1/v0.6.2 as counterexamples (L1–L5). AES therefore pins
`ckrs@0.5.0` and plugin tree `6fbabda…` (L6–L8), and the bridge requires the
v0.5 brief/JIT/report-audit/query-summary/manifest chain (L9–L13).

## evidence

- Brief and JIT state are bound by SHA-256 (L14–L18).
- Search ledger and query summary are local exact lexical results only (L19–L22).
- Report audit and delivery manifest bind this report byte-for-byte (L23–L27).
- `host_authenticity_verified=false` and `LOCAL_TEST_ENV_ONLY_STRUCTURAL` remain (L28–L30).

## limitations

No live model or external web claim is made here. Exact lexical search counts
are not semantic coverage. This structural demo does not prove research
quality, cost efficiency, `1+1>2`, or formal qualification.
