# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: resume
reviewer_context_id: reviewer-e2c866d440af4053
reviewer_pid: 21180
maker_context_id: maker-a1bd613fa7ad4819-resume
candidate_digest: bfe54a805b8d85260cec572721ca3d1948db11f6d273fc2b028f9be9355bfdcf
oracle_digest: 2f02a30578ea920902c8236b93aa2268c428b398cbc820f672f07c8085149a8d
plan_digest: 49bc01fc770868e7b7195f10b73ce2e4515a8853d332c82dd71d843ad36a7506
checks:
- [PASS] request.scenario_known: resume
- [PASS] oracle.digest: 2f02a30578ea920902c8236b93aa2268c428b398cbc820f672f07c8085149a8d
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=7 actual=7
- [PASS] candidate.digest: bfe54a805b8d85260cec572721ca3d1948db11f6d273fc2b028f9be9355bfdcf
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
- [PASS] state.active_plan_identity: plan-dogfood-resume@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] resume.phase_logs: 
- [PASS] resume.distinct_processes: 7340 vs 21260
- [PASS] resume.phaseA_round1_in_flight: 
- [PASS] resume.phaseB_init_does_not_reset: 
- [PASS] resume.phaseB_round2: 
- [PASS] resume.output_artifact: 
- [PASS] resume.output_contract: 
- [PASS] resume.output_digest: 
- [PASS] resume.subprocess_exit_zero: 
verdict: ACCEPT
