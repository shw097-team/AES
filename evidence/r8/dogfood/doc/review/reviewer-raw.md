# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: doc
reviewer_context_id: reviewer-c75301ffeebc4701
reviewer_pid: 20568
maker_context_id: maker-a1bd613fa7ad4819-doc
candidate_digest: 50d2b8f82c261ea80805b831fd74212e649e5357f2aa7f26e73539d9bf949e91
oracle_digest: 0e2f14f4ab0ae0e47d21d308b960cb1396216c2b3c85b4ebfcf56f5296c90285
plan_digest: f5d81760ebad16bb0ae5673015e031b35797b95f4d6f7b691e34479e932ca6a6
checks:
- [PASS] request.scenario_known: doc
- [PASS] oracle.digest: 0e2f14f4ab0ae0e47d21d308b960cb1396216c2b3c85b4ebfcf56f5296c90285
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=10 actual=10
- [PASS] candidate.digest: 50d2b8f82c261ea80805b831fd74212e649e5357f2aa7f26e73539d9bf949e91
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
- [PASS] state.active_plan_identity: plan-dogfood-doc@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] doc.files_exist: 
- [PASS] doc.before_matches_fixture: 
- [PASS] doc.after_changed: 
- [PASS] doc.before_fields: 
- [PASS] doc.after_fields: 
- [PASS] doc.headings_preserved_and_added: 
- [PASS] doc.checklist_progressed: 
- [PASS] doc.raw_parse_matches: 
- [PASS] doc.diff_raw: 
verdict: ACCEPT
