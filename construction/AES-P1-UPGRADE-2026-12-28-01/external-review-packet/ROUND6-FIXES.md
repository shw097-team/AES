# Round 6 Read-Only Re-Review — Fixes for Round 5 Findings (F-01..F-09)

Label: 未簽章外審/異 harness 複核. Read-only; claim ceiling TEST_ENV_ONLY;
host_authenticity_verified=false; signed=false. Subject digest: see
`subject_digest.txt` (bound in package closure/freeze evidence).

Round 5 returned REJECT with 7 blocking (F-01..F-07) and 2 major (F-08/F-09).
Fixes applied with negative tests:

- **F-01 residual preflight persistent block** (`residual_ledger.py`):
  `preflight()` now scans all states; every already-REOPENED residual stays in
  `already_blocked` + `blocked_scopes`, so `ok=false` on every invocation until
  an authenticated closure is recorded. Re-opened expires only from
  ACCEPTED_UNTIL. Tests: `test_event_driven_preflight_reopens_expired_and_trigger_and_blocks`,
  `test_ledger_events_require_pinned_signature_and_legal_transitions`.
- **F-02 authenticated ledger events / legal transitions / state-fold recheck**
  (`residual_ledger.py`): every append requires an event signer
  (`RESIDUAL_EVENT_SIGNER_REQUIRED` otherwise) and stores Ed25519
  `event_auth` over seq/event/id/actor/at/payload/record_digest/prev_hash;
  `validate_chain` verifies all event_auth against `ledger_event_public_keys`
  pinned in RESIDUAL-PREAUTH; state fold enforces legal transitions
  (PROPOSED→ACCEPTED_UNTIL→REOPENED→CLOSED, REJECTED only from PROPOSED/REOPENED),
  non-empty closure evidence/reason, no duplicate PROPOSED, self-accept/same-key
  prohibition, preauthorized role and current preauth_policy_digest equality at
  fold time. Tests: `test_ledger_events_require_pinned_signature_and_legal_transitions`,
  `test_state_fold_rechecks_role_and_preauth_digest`, plus forged-event tests.
- **F-03 Gate V duplicate/empty IDs** (`four_gates.py`): result IDs must be
  non-empty unique (`V_DUPLICATE_RESULT_ID`), required_ids unique non-empty
  (`V_REQUIRED_IDS_DUPLICATE_OR_EMPTY`), and results/required_ids must match
  one-to-one in length and set (`V_DENOMINATOR_ITEM_SET_MISMATCH`). Tests added
  in `test_pev3_gate_antiritual.py` (see new F-03 negative cases).
- **F-04 A/I/V verifier signatures pinned + subject/classification binding**
  (`four_gates.py`): canonical `verifier_signature_payload(gate, doc)` binds
  gate, subject_digest, classification_digest (document without signature
  containers + verifier/review meta) and verifier metadata.
  `verify_gate_verifier_signatures()` checks every signature against pinned
  keys (production default loads `AMBP/governance/VERIFIER-TRUST-STORE.json`
  + `.pin`; explicit pinned keys only in tests) and verifies payload equality.
  Gate A requires signed verifier (and self-eval check always enforced); Gate I
  S-grade requires two distinct principals/keys/fingerprints; Gate V requires
  verified signatures (S: two distinct). Tests:
  `test_aiv_verifier_flags_without_pinned_signatures_fail_closed`,
  `test_gate_a_positive/negatives`, `test_gate_i_positive/negatives`,
  `test_gate_v_positive/negatives`.
- **F-05 verify_run_receipt Owner acceptance** (`run_facade.py`,
  `consequence_card.py`): when `technical_pass` exists and owner acceptance is
  claimed, `verify_run_receipt` verifies the signed Owner decision receipt with
  a pinned owner public key (`owner_public_key_pem` arg), expected subject
  digest, consequence-card digest, decision and scope=PRIVATE_DELIVERABLE.
  Returns `owner_acceptance_verified`, and `closure_eligible` /
  `private_deliverable_accepted` derive only from verified state; unverified
  claims add `RUN_OWNER_ACCEPTANCE_UNVERIFIED` and
  `RUN_ACCEPTANCE_SELF_SIGNED_OR_UNBOUND`. Legacy self-asserting receipts
  without `technical_pass` keep legacy semantics but never set
  closure_eligible. Tests: `test_verify_run_receipt_verifies_owner_decision_signature`.
- **F-06 legacy release_gate_r16 grant path disabled** (`release_gate_r16.py`):
  `_validate_release_grant` always adds
  `LEGACY_RELEASE_GRANT_PATH_DISABLED_USE_R23_RELEASE_GATE`;
  `evaluate_release_gate` never sets `release_allowed`/`published` true and
  returns BLOCK for any grant/claim. The pinned r23 gate
  (`evaluate_release_action`) is the only path. Tests updated in
  `tests/test_r23_p0.py`/`v1/tests/test_ambp_r16_final_audit.py` and P1 tests.
- **F-07 r23 release gate pinned trust store + objective facts + ref resolution**
  (`release_gate_pev3.py`): removed `facts` and caller-supplied
  `owner_public_key_pem`/`readback_public_key_pem` arguments from
  `evaluate_release_action(root, ...)`. It loads `AMBP/governance/RELEASE-TRUST-STORE.json`
  + `.pin` for owner/visibility/readback keys, derives facts only via
  `objective_facts_from_state` (signed visibility receipt verified with pinned
  visibility keys; unknown facts HOLD), resolves target refs with
  `resolve_target_ref` using git (plain tag names such as `v1` resolve to
  `refs/tags/v1` and require Owner grant; unresolvable refs fail closed as
  protected), and binds grant/readback to resolved ref + target commit +
  destination + subject. Tests: `test_pev3_release_gate.py` updated with real
  git roots + pinned stores + new negative tests (caller key args TypeError,
  empty store fails, plain tag main/tag protection) and
  `test_selfcheck_9_local_digest_without_trust_root_stays_test_env_only`.
- **F-08 verify_manifest recomputes from repo** (`touch_surface.py`):
  `verify_manifest` requires root, recomputes full manifest from
  base_ref..WORKTREE via `generate_manifest` and compares entries/max_grade/
  tree digests/worktree digest/graph digest/dynamic markers; a table digest
  mismatch or recompute mismatch is rejected. Also still validates generator
  digest and caller_facts_trusted=false. Tests in `test_pev3_touch_surface.py`.
- **F-09 consequence_card residual_valid fail-closed** (`consequence_card.py`):
  removed default-to-true. `apply_owner_decision` accepts explicit
  `residual_valid` keyword (or requires positive proof) and rejects ACCEPT
  unless `residual_valid is True`; receipt self-asserting `residual_valid=true`
  without explicit proof does not pass; receipt `residual_valid=false` with
  caller True is rejected. Tests:
  `test_owner_accept_requires_explicit_residual_valid_proof` and updated
  positives.
- **Gate A independent spec verifier receipt** (`AMBP/r23/review/`):
  second-seat Claude Code (OpenCode Go -> deepseek-v4.1-flash) read-only
  verifier executed the read-only CLI + inspected package + signed receipt
  `independent-spec-verifier.json` (ed25519 ephemeral verifier key; public key
  + `.pub.pin` alongside; label 未簽章外審/異 harness 複核; standard_sha256 =
  v3 `3f1abb48…`; binds manifest/payload/denominator digests). Validator
  (`ambp_r23.validate_package`) auto-loads the pinned pubkey and requires
  label + standard binding; current status: structural_ok=true,
  gate_a_pass=true, status GATE_A_PASS_TEST_ENV_ONLY.

Please re-read the current code copies under `code/` and evidence under
`evidence/`, verify F-01..F-09 are actually fixed and look for remaining
blocking defects (no fake completion / no forgeable acceptance / no hidden S /
no self-signed release). Return ONLY one JSON object:

    {"decision":"PASS"|"REJECT","summary":"...",
     "findings":[{"id":"...","severity":"blocking|major|minor","file":"...","detail":"..."}],
     "required_actions":["..."]}
