# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: skill
reviewer_context_id: reviewer-7530b7ffd5b74862
reviewer_pid: 20176
maker_context_id: maker-a1bd613fa7ad4819-skill
candidate_digest: 8cd43c4d908b7b0faea61a245579bd21016c6d5c899ad396217295c26ac1642f
oracle_digest: cf1e7a9a56aa0d44db583926a292edce0ccfb089872c7ac81c9758d5c7785b79
plan_digest: 0a6aedc36285b8abaa28c16810548c6133231d33df081931e6b7d281c26ec342
checks:
- [PASS] request.scenario_known: skill
- [PASS] oracle.digest: cf1e7a9a56aa0d44db583926a292edce0ccfb089872c7ac81c9758d5c7785b79
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=11 actual=11
- [PASS] candidate.digest: 8cd43c4d908b7b0faea61a245579bd21016c6d5c899ad396217295c26ac1642f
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
- [PASS] state.active_plan_identity: plan-dogfood-skill@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] skill.source_files_exist: 
- [PASS] skill.frontmatter: 
- [PASS] skill.required_sections: []
- [PASS] skill.boundary_text: 
- [PASS] skill.snapshots_match_repo: 
- [PASS] skill.contract_artifact: 
- [PASS] skill.cli_version_matches_plugin: 
- [PASS] skill.cli_doctor_ok: 
verdict: ACCEPT
