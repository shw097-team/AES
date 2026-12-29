# Round 8 Read-Only Re-Review — Fixes for Round 7 Findings (R7-01..R7-08)

Label: 未簽章外審/異 harness 複核. Read-only; TEST_ENV_ONLY;
host_authenticity_verified=false; signed=false.

- **R7-01 external trust anchors**: new `trust_anchors.py` keeps release,
  verifier (A/I/V), countersign, touch-surface baseline and residual-ledger
  head anchors in workspace-level `trust-anchors/` (outside the AES repo).
  `release_gate_pev3`, `four_gates`, `touch_surface.validate_downgrade`,
  `verify_manifest`, `residual_ledger` and `ambp_r23.validate_package` load
  from that external store only (pinned JSON/text + `.pin` digest, or
  external ledger-head anchor). Caller key arguments were removed from gate
  APIs; missing/mismatched anchor fails closed.
- **R7-02 objective facts / secret scan**: `evaluate_release_action` no longer
  accepts caller booleans (`is_release_artifact`, `external_commitment`,
  `payment`, `data_classification`, `reversibility`, `secret_scan_clean`,
  `artifact_paths`) or `facts`. Security-relevant facts are carried by a
  signed `AES_RELEASE_FACTS_RECEIPT` verified under a pinned external `facts`
  key; it binds remote_url_digest, resolved target_ref, resolved target
  commit, release-artifact flag, external commitment, payment,
  data_classification, reversibility, secret_scan_clean, artifact_paths and
  expiry. Missing/invalid receipt for any non-local action is fail-closed.
- **R7-03 target commit binding**: `resolve_target_ref` returns git-resolved
  `resolved_ref` + `commit`; `evaluate_release_action` requires non-empty
  `target_commit` equal to that resolved commit (`TARGET_COMMIT_DOES_NOT_MATCH_RESOLVED_REF`);
  grant/readback binding uses the resolved values.
- **R7-04 residual ledger external head**: every `_append` writes an
  external `trust-anchors/ledger-heads/<pathhash>.json` checkpoint
  (seq/event_count/head_hash + anchor_digest). `validate_chain` fails on
  missing anchor for non-empty ledger (`LEDGER_HEAD_ANCHOR_MISSING`) and on
  any truncated/replayed prefix (`LEDGER_TRUNCATED_OR_REPLAYED`); env
  `AES_RESIDUAL_LEDGER` override removed from `default_ledger_path`.
  New tests: truncation/replay + missing anchor.
- **R7-05 touch-surface trusted baseline**: `verify_manifest` requires the
  external `touch-surface-baseline.json` anchor; manifest base_ref must
  resolve to the anchored P0 commit, then entries/max_grade/tree digests are
  recomputed against that anchor (never against the manifest-supplied
  baseline). New test: recomputed self-consistent S-relabeled manifest rejected.
- **R7-06 countersign trust root**: `validate_downgrade` no longer accepts
  `signer_public_keys` or verifier callback. Keys+principals come from the
  external `countersign-trust-store.json`; principal must match stored
  identity for that key_id; payload binds decision classification digest,
  base_tree_digest, head_tree_digest and graph_digest; decision must carry
  matching base/head tree digests.
- **R7-07 acceptor identity mapping**: `RESIDUAL-PREAUTH.json` pins
  `acceptor_identities[level] = {principal, role, key_id, public_key_pem}`.
  accept and state-fold match claimed principal+role+key_id against the
  identity whose pinned key verifies the signature; arbitrary claims or key
  reuse across identities fail. New test: receipt signed by pinned key but
  claiming another principal is rejected (`RESIDUAL_ACCEPTOR_IDENTITY_MISMATCH`).
- **R7-08 production preflight**: `production_preflight(scope)` loads
  `AMBP/governance/RESIDUAL-ACTIVE-TRIGGERS.json` active triggers and current
  `full_scope` subject digest and is now used by run_facade and
  release_gate_r16; CLI `residual-preflight` uses it when no explicit inputs.
- **Gate A receipt refreshed**: after the code changes, AMBP r23 package was
  regenerated and the second-seat read-only verifier re-verified 8/8 checks
  and re-signed the receipt bound to the current manifest/payload/denominator
  digests; verifier public key is pinned in the external
  `trust-anchors/ambp-r23-verifier.pub` (+.pin), not in the repo.

Re-read the current code copies (`code/src/aes/r23/trust_anchors.py`,
`release_gate_pev3.py`, `residual_ledger.py`, `four_gates.py`,
`touch_surface.py`, `run_facade.py`, `ambp_r23.py`, `release_gate_r16.py`)
and `evidence/` (including `evidence/trust-anchors/`). Verify R7 fixes and
look for remaining blocking defects. Return ONLY one JSON object:

    {"decision":"PASS"|"REJECT","summary":"...",
     "findings":[{"id":"...","severity":"blocking|major|minor","file":"...","detail":"..."}],
     "required_actions":["..."]}
