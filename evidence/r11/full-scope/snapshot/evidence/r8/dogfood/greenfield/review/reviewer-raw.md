# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: greenfield
reviewer_context_id: reviewer-da1ffef5fe264646
reviewer_pid: 10196
maker_context_id: maker-a1bd613fa7ad4819-greenfield
candidate_digest: d059f5bf61ef18200566ced1fb7d6e3e0b5f9b5a5f62e60256030f43c9583d5f
oracle_digest: 7e0a00b4f5e8d64a8fe53022fd28174d579a5c42394350e65966e7c6aceebc72
plan_digest: 6a2a33b65e694aa4209c90c251a728335e6ea15da24c38606fa6a27786c6abbf
checks:
- [PASS] request.scenario_known: greenfield
- [PASS] oracle.digest: 7e0a00b4f5e8d64a8fe53022fd28174d579a5c42394350e65966e7c6aceebc72
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=10 actual=10
- [PASS] candidate.digest: d059f5bf61ef18200566ced1fb7d6e3e0b5f9b5a5f62e60256030f43c9583d5f
- [PASS] state.db.exists: state.db
- [PASS] state.mission_present: 
- [PASS] state.mission_id: 
- [PASS] state.binding: 
- [PASS] state.rounds_used: rounds_used=1 expected=1
- [PASS] state.max_rounds: max_rounds=3
- [PASS] state.in_flight: IN_FLIGHT
- [PASS] state.round_count: round_count=1 expected=1
- [PASS] state.round_numbers: [1]
- [PASS] state.last_round_in_flight: {'round_no': 1, 'state': 'IN_FLIGHT', 'outcome': None}
- [PASS] state.prior_rounds_failed: []
- [PASS] state.strategy_cap: {}
- [PASS] state.activation_present: 
- [PASS] state.activation_id: 
- [PASS] state.activation_mode: M1
- [PASS] state.activation_active: ACTIVE
- [PASS] state.activation_goal: 
- [PASS] state.activation_plan: 
- [PASS] state.activation_receipt_kind: 
- [PASS] state.activation_receipt_digest: 
- [PASS] state.activation_host_false: 
- [PASS] state.one_active_plan: 1
- [PASS] state.active_plan_identity: plan-dogfood-greenfield@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] greenfield.before_empty: {'kind': 'DOGFOOD_BEFORE_SNAPSHOT', 'files': [], 'count': 0, 'captured_at': '2026-12-21T11:24:08Z'}
- [PASS] greenfield.created_files: 
- [PASS] greenfield.greeter_contract: 
- [PASS] greenfield.test_contract: 
- [PASS] greenfield.pytest_green: 0
verdict: ACCEPT
