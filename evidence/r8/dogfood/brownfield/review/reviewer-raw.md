# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: brownfield
reviewer_context_id: reviewer-d8601eb85a2c4474
reviewer_pid: 10092
maker_context_id: maker-a1bd613fa7ad4819-brownfield
candidate_digest: 36c6886e69797e2b210f9a38e9c353e9f591334468de235126b2ba8a1400a132
oracle_digest: be027d11b51eb3a8b7d378b398635511ff6639e90714bdf9cbb1f508932675fa
plan_digest: 7da85826df773c759c24b892dde93f0a6faaf6bf4de185ba5f317d92fdb750dc
checks:
- [PASS] request.scenario_known: brownfield
- [PASS] oracle.digest: be027d11b51eb3a8b7d378b398635511ff6639e90714bdf9cbb1f508932675fa
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=14 actual=14
- [PASS] candidate.digest: 36c6886e69797e2b210f9a38e9c353e9f591334468de235126b2ba8a1400a132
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
- [PASS] state.active_plan_identity: plan-dogfood-brownfield@2
- [PASS] state.expected_plan_revision: revision=2 expected=2
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.prior_plan_superseded: [(1, 'SUPERSEDED'), (2, 'ACTIVE')]
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] brownfield.asset_preserved: original fixture asset digest unchanged
- [PASS] brownfield.source_changed: 
- [PASS] brownfield.legacy_and_new_functions: 
- [PASS] brownfield.baseline_green: 
- [PASS] brownfield.regression_green: 
- [PASS] brownfield.digest_verification: 
- [PASS] brownfield.plan_revisioned: ['T-DOGFOOD-BROWNFIELD']
verdict: ACCEPT
