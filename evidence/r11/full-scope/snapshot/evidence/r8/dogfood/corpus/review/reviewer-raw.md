# Fresh reviewer raw notes (TEST_ENV_ONLY, host_authenticity_verified=false)
scenario: corpus
reviewer_context_id: reviewer-fe6106c0cc0743a2
reviewer_pid: 11796
maker_context_id: maker-a1bd613fa7ad4819-corpus
candidate_digest: b4494fbc14f4c3d27935e0e0dfd681c90835c29b15ec04602c5f54cf968881b5
oracle_digest: e08d90da1b2efa62d9d0657d35750ca15b35b521f04bcd107eb772b50f59cb8c
plan_digest: 5d0fc8605badd9b66fd69f0d57f96831adaa62b72adc5f33350167f0d1291774
checks:
- [PASS] request.scenario_known: corpus
- [PASS] oracle.digest: e08d90da1b2efa62d9d0657d35750ca15b35b521f04bcd107eb772b50f59cb8c
- [PASS] oracle.scenario: 
- [PASS] oracle.limits: 
- [PASS] oracle.scope: 
- [PASS] oracle.expected_round: 
- [PASS] candidate.manifest_files: claimed=14 actual=14
- [PASS] candidate.digest: b4494fbc14f4c3d27935e0e0dfd681c90835c29b15ec04602c5f54cf968881b5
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
- [PASS] state.active_plan_identity: plan-dogfood-corpus@1
- [PASS] state.expected_plan_revision: revision=1 expected=1
- [PASS] state.plan_revision_digest_valid: 
- [PASS] state.plan_revision_digest_matches: 
- [PASS] state.goal_binding_present: 
- [PASS] state.goal_binding_valid: 
- [PASS] state.goal_binding_identity: 
- [PASS] corpus.files_match_fixture: fixture=['alpha.md', 'beta.txt', 'delta.md', 'gamma.json'] actual=['alpha.md', 'beta.txt', 'delta.md', 'gamma.json']
- [PASS] corpus.copied_bytes_match_fixture: 
- [PASS] corpus.index_matches_files: 
- [PASS] corpus.digest_matches: 
- [PASS] corpus.deterministic_run2: 
- [PASS] corpus.search_query: 
- [PASS] corpus.search_min_hits: 2
- [PASS] corpus.search_hits_real: 
- [PASS] corpus.organized_digest: 
- [PASS] corpus.organized_documents: 
- [PASS] corpus.organized_hit_paths: 
- [PASS] corpus.tamper_detected: 
verdict: ACCEPT
