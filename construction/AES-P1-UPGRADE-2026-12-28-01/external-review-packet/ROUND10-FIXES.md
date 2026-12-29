# Round 10 Read-Only Re-Review — Fixes for Round 9 Findings (R9-01..R9-06)

Label: 未簽章外審/異 harness 複核. Read-only; TEST_ENV_ONLY;
host_authenticity_verified=false; signed=false.

- **R9-01 Gate A caller key removed**: `ambp_r23.validate_package` no longer
  accepts `verifier_public_key_pem`. It loads the verifier public key only
  from the external `trust-anchors/ambp-r23-verifier.pub` (+ `.pin`); missing
  anchor fails closed. Regression test asserts passing a caller key raises
  TypeError and that only the externally pinned key yields gate_a_pass.
  Receipt was refreshed by the second-seat verifier against the current
  manifest (`824b78d6…`) after the R9 code change.
- **R9-02 Gate V owner key external**: `gate_v_acceptance` no longer accepts
  `owner_public_key_pem`. Owner decision receipts verify only against keys in
  external `trust-anchors/owner-decision-trust-store.json` (+ `.pin`); empty
  store fails closed (`OWNER_DECISION_NO_PINNED_TRUST_KEY_FAIL_CLOSED`).
- **R9-03 preauth external anchor**: `load_preauth`, `accept` and the
  state-fold `_verify_acceptance_payload` call
  `verify_preauth_external_anchor()`, which recomputes the full preauth
  digest (including `acceptor_identities`, keys, roles and caps) and compares
  it to external `trust-anchors/residual-preauth.digest` (+ `.pin`). In-repo
  sibling `.pin` files are no longer trusted; caller `pinned_digest` cannot
  override the external anchor. The adjacent preauth file is only auto-loaded
  through `load_preauth` which enforces the external anchor.
- **R9-04 caller trust params removed**: `validate_owner_grant`,
  `verify_remote_readback` and `objective_facts_from_state` no longer accept
  caller keys / caller `trust_store`. They load the external release trust
  store themselves. `evaluate_release_action` remains the only release gate
  entry and uses the resolved target ref/commit + signed facts receipt.
- **R9-05 countersign store hardening**: `load_countersign_trust_store`
  rejects duplicate key_ids; `validate_downgrade` requires
  `base_tree_digest` to equal external
  `touch-surface-baseline.json.baseline_tree_digest` (P0 baseline tree
  `b01dadc2…`) and requires decision base/head digests to match the signed
  payload. Countersign principals must match the principal pinned for that
  key_id.
- **R9-06 verifier principal/key attribution**: `verifier-trust-store.json`
  rows now carry `{key_id, principal, public_key_pem}`; signature
  verification requires the signature's claimed key_id/principal to match
  the pinned row (distinct fingerprints still required for double signoff).
  Duplicate key_ids are rejected.

Re-read `ROUND10-FIXES.md` plus code (`trust_anchors.py`,
`release_gate_pev3.py`, `residual_ledger.py`, `four_gates.py`,
`touch_surface.py`, `ambp_r23.py`, `run_facade.py`, `release_gate_r16.py`)
and `evidence/` (trust-anchors snapshot, AMBP-VALIDATION, verifier receipt,
preauth digest, residual ledger summary). Verify R9 fixes and look for any
remaining blocking fail-open / forgeable acceptance / caller-controlled trust
path. Return ONLY one JSON object:

    {"decision":"PASS"|"REJECT","summary":"...",
     "findings":[{"id":"...","severity":"blocking|major|minor","file":"...","detail":"..."}],
     "required_actions":["..."]}

If no blocking issue remains, return PASS (major/minor may be reported).
