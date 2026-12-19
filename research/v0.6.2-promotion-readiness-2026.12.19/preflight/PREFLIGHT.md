# Unscored Preflight — CKRS v0.6.2 Final Tree

Status: **PASS (unscored; not held-out quality evidence)**

Final tree:
`8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`

Protocol manifest:
`44332742553d0f06a64ed9240bd04da5f4d6b6d9066b11b1cb3f412acca99e7d`

## Runtime and cells

- Runtime probe: `ok=true`; no provisioning/package-identity failure.
- Dev tasks: `S3-02`, `S4-03` (unscored preflight, old development corpus).
- Cells: **2/2 valid**, exit 0, no timeout, infrastructure errors 0,
  credentials removed in finally.
- `S4-03`: 1375.59 s, CKRS CLI invocations 17, orchestration tool-call count 15.
- `S3-02`: 988.34 s, CKRS CLI invocations 7, orchestration tool-call count 8.
- Both cells produced a run-local `research-gate.json` with
  `status: COMPLETED`, bound brief/goal/execplan/lane hashes and completion
  receipts; both used `research-bootstrap`, `research-closeout`,
  `report-audit`, native Goal/Plan tools and native subagents.
- Local receipts are `TEST_ENV_ONLY` structural evidence
  (`host_authenticity_verified=false`), not cryptographic host attestation.

Raw pilot artifacts remain in the workspace work directory (`preflight_r2/`);
the previous incomplete/superseded old-tree preflight is preserved as
`preflight_r1_superseded_old_tree66f4_incomplete/` and was not counted.
