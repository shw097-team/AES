# Round 5 Read-Only Re-Review — delta after Round 3/4

Label: 未簽章外審/異 harness 複核. Read-only (`--tools Read`), claim ceiling
TEST_ENV_ONLY, host_authenticity_verified=false, signed=false.

Round 3 returned REJECT (F-R3-1..8). Round 4 hit max_turns with no verdict
(recorded as NO_VERDICT, never PASS). The following real code changes were
applied after Round 3/4, with regression tests in `code/tests/test_pev3_*.py`:

- F-R3-1 Gate V: reject absent/empty/non-list results for pass; require
  required_ids matching result ids; count reconciliation; reject SKIP/NA
  downgrades of core ids; core_ids required; CV/fail item separation.
- F-R3-2 Gate V Owner binding: ACCEPTED/REJECTED requires non-empty subject
  and consequence-card digest plus validated eight-field card and a signed
  Owner decision receipt verified with pinned public key; otherwise pending.
- F-R3-3 residual S replay: state-fold re-verifies chain; duplicate PROPOSED
  rejected; acceptance bound to proposal digest, level/scope/deadline/trigger
  and preauth policy digest; single-use per transition; S acceptance needs
  Owner decision receipt with scope=RESIDUAL_S_ACCEPTANCE + matching
  residual_id + validated consequence card; generic deliverable receipt cannot
  be replayed.
- F-R3-4/5 touch-surface: falsy/empty base_ref fails up to S; classification
  grades both old_path and path (rename cannot hide S deletion); git untracked
  (including ignored untracked) and dirty worktree changes are included;
  worktree_digest mismatch fails verification.
- F-R3-6 Gate R: every claim source_id must resolve to a declared, non-
  unavailable source row whose raw hash matches supplied raw content.
- F-R3-7/8: countersign principals normalized; derive_acceptance_state
  requires non-empty subject digest matching signed receipt.
- Additional Round-3/4 follow-up fixes: Owner decision receipt scope enforced
  (expected_scope) in verify/apply/derive/write; apply_owner_decision
  preserves residual_valid and rejects ACCEPT when false; release gate
  derives main/tag protection from target_ref (never trusts caller boolean);
  Owner grant binds destination_class, target_ref, target_commit and expected
  subject digest, with expiry; visibility/readback receipts require freshness
  (read_at/expires_at); custody worker split:
  bootstrap/run_custody_worker.py no longer computes `accepted = not errors`;
  it emits technical_pass + owner_acceptance=PENDING +
  private_deliverable_accepted=false and status AWAITING_OWNER_ACCEPTANCE/HOLD.

Task: re-read the code copies in this packet (`code/src/aes/r23/*.py`,
`code/src/aes/cli.py`, `code/bootstrap/run_custody_worker.py`) and verify these
fixes plus earlier issues. Look for remaining blocking fail-open / forgeable
acceptance / hidden-S / obsolete gate bypasses. Return ONLY one JSON object:
`{"decision":"PASS"|"REJECT","summary":"...","findings":[{"id":"...","severity":"blocking|major|minor","file":"...","detail":"..."}],"required_actions":["..."]}`.
If everything blocking is fixed and no new blocking issue is found, return
PASS. Do not modify files.
