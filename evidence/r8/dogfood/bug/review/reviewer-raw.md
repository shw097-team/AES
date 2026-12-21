# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: bug
reviewer_context_id: reviewer-aab57f3e9c6f43f6
reviewer_pid: 9340
maker_context_id: maker-a1bd613fa7ad4819-bug
candidate_digest: e655ff19f2112b6658249c5cf2a3e7f6b75aec4e9482b33eadb25813cba74a43
oracle_digest: 53e9f2972c8f58dd5ab3dd500468d2de5fee4ccaf97c76a2cedb55c535993a06
plan_digest: 834adfe4a569368f58b19d8c77e5c7771996d85fdd1e55b1120d44b48f0ea3fc
checks:
- [PASS] request.scenario_known: bug
- [PASS] oracle.digest: 53e9f2972c8f58dd5ab3dd500468d2de5fee4ccaf97c76a2cedb55c535993a06
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=13 actual=13
- [PASS] candidate.digest: e655ff19f2112b6658249c5cf2a3e7f6b75aec4e9482b33eadb25813cba74a43
- [PASS] state.db.exists: state.db
- [PASS] state.mission_present: 
- [PASS] state.mission_id: 
- [PASS] state.binding: 
- [PASS] state.rounds_used: rounds_used=2 expected=2
- [PASS] state.max_rounds: max_rounds=3
- [PASS] state.in_flight: IN_FLIGHT
- [PASS] state.round_count: round_count=2 expected=2
- [PASS] state.round_numbers: [1, 2]
- [PASS] state.last_round_in_flight: {'round_no': 2, 'state': 'IN_FLIGHT', 'outcome': None}
- [PASS] state.prior_rounds_failed: [{'round_no': 1, 'state': 'FAILED', 'outcome': 'FAILED'}]
- [PASS] state.strategy_cap: {'slug-delimiter': 2}
- [PASS] state.expected_strategies: actual={'slug-delimiter': 2} expected={'slug-delimiter': 2}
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
- [PASS] state.active_plan_identity: plan-dogfood-bug@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] bug.red_failed: 1
- [PASS] bug.green_passed: 0
- [PASS] bug.patch_diff: 
- [PASS] bug.fixed_source: 
- [PASS] bug.test_file_unchanged: 
- [PASS] bug.strategy_cap: {'kind': 'DOGFOOD_STRATEGY_CAP_CHECK', 'root_cause': 'slug-delimiter', 'recorded': [{'ok': True, 'mission_id': 'dogfood-bug', 'root_cause': 'slug-delimiter', 'strategies': ['reproduce-red-test'], 'count': 1}, {'ok': True, 'mission_id': 'dogfood-bug', 'root_cause': 'slug-delimiter', 'strategies': ['minimal-whitespace-collapse', 'reproduce-red-test'], 'count': 2}], 'rejected_code': 'STRATEGY_CAP', 'rejected_ok': True, 'checked_at': '2026-12-21T11:24:14Z'}
- [PASS] bug.round1_failed: 
- [PASS] bug.round2_begin: 
verdict: ACCEPT
