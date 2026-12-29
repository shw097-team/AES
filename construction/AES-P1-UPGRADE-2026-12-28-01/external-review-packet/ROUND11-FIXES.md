# Round 11 Read-Only Re-Review — Fixes for Round 10 Findings (R10-01..R10-03)

Label: 未簽章外審/異 harness 複核. Read-only; TEST_ENV_ONLY;
host_authenticity_verified=false; signed=false.

- **R10-01 downgrade recomputed from repo (blocking)**:
  - `classify_changes` now records `base_tree_digest` and `head_tree_digest`
    from git in the classification document; `classification_digest` covers
    them.
  - `validate_downgrade` now REQUIRES `root` and loads the external
    `touch-surface-baseline.json` anchor (baseline_commit +
    baseline_tree_digest). It recomputes the current repository
    classification with `classify_changes(root, base_ref=baseline_commit)`
    and rejects unless `decision` exactly matches the recomputed
    `entries`, `max_grade`, `worktree_digest`, `graph_digest`,
    `base_tree_digest`, `head_tree_digest`, `routing_tier`;
    `max_grade` is re-derived from entries; `classification_digest` is
    recomputed over the decision content; caller-supplied
    base/head/graph tree digest arguments must equal the recomputed values;
    the countersign payload is built from the recomputed digests (not caller
    claims). Replay of an old countersign against a different worktree/head
    fails because the fresh classification no longer matches. Tests in
    `test_pev3_countersign_sampling.py` and `test_pev3_touch_surface.py` now
    build real temp git repos, classify from the anchored baseline, sign the
    real payload, and assert the recompute/replay/tree-binding failures.
- **R10-02 owner trust store kind/attribution (major)**: `gate_v_acceptance`
  validates `owner-decision-trust-store.json` kind ==
  `AES_PEV3_OWNER_TRUST_STORE`, rejects duplicate key_ids, and only accepts
  an Owner receipt when its `signature_key_id` AND `owner_ref` match the
  pinned row's `key_id` and `principal` and the signature verifies under that
  row's public key. Empty/unknown/duplicate stores fail closed
  (`V_OWNER_DECISION_PRINCIPAL_KEY_MISMATCH` / unverified).
- **R10-03 AMBP verifier identity pin (minor)**: second-seat signer writes
  external `trust-anchors/ambp-r23-verifier-identity.json` (+pin) with
  kind/principal/key_id/role. `ambp_r23.validate_package` now requires the
  receipt's `verifiers[].principal` and `key_id` to match this pinned
  identity anchor (`SPEC_VERIFIER_IDENTITY_NOT_PINNED` /
  `SPEC_VERIFIER_IDENTITY_ANCHOR_MISSING`). Gate A receipt was re-signed by
  the second-seat verifier against the current manifest
  (`a3137a4e…`) after the R10 code change.

Re-read `ROUND11-FIXES.md` plus code (`touch_surface.py`,
`countersign_sampling.py`, `four_gates.py`, `ambp_r23.py`,
`trust_anchors.py`, `residual_ledger.py`, `release_gate_pev3.py`,
`run_facade.py`, `release_gate_r16.py`) and `evidence/` (trust-anchors
snapshot incl. updated verifier pub/identity, AMBP-VALIDATION, preauth
digest, residual ledger summary, test receipt). Verify R10 fixes and look
for any remaining blocking fail-open / forgeable acceptance /
caller-controlled trust path. Return ONLY one JSON object:

    {"decision":"PASS"|"REJECT","summary":"...",
     "findings":[{"id":"...","severity":"blocking|major|minor","file":"...","detail":"..."}],
     "required_actions":["..."]}

If no blocking issue remains, return PASS (major/minor may be reported).
