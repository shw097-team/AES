# RCA, Fix and Regression Record

| Review finding | RCA / failure mode | Minimal fix | Regression evidence |
|---|---|---|---|
| R1-1 gate opt-in / unsupported gated list | run-dir absent skipped enforcement; generic commands not instrumented | strict run-dir commands narrowed to supported handlers; raw batch/engineering require explicit `--non-research-atomic`; dispatcher generic gate for qmd/kb/web/rca/evidence | `test_v061_raw_batch_requires_atomic_flag...`, `test_v061_gated_engineering...`, CLI generic gate test |
| R1-2 missing gate / R2-2 delete gate+bootstrap | gate absent treated as legacy | brief `research_gate_version` + `tool-budget.json` markers; missing/tampered gate raises `ACTIVATION_REQUIRED`/`ACTIVATION_STALE` | `test_v061_blocked_bootstrap_retry_and_deleted_or_tampered_gate` |
| R1-3 / R2-1 plaintext gate status/downgrade | status trusted without receipt/evidence invariants | `_verify_gate_binding` validates PENDING emptiness, ACTIVE ↔ host-activation hash, COMPLETED ↔ host-completion hash, rejects COMPLETED→ACTIVE downgrade | same gate tamper/downgrade tests in v061 |
| R1-4 role/bypass | omitted actor default Main; lifecycle lacked actor checks; CLI actor is not authentication | explicit lane actors rejected for lifecycle/final; actor documented declarative; harness receipt/rollout authoritative | `test_v061_raw_batch...`, role-denial assertions |
| R1-5 duplicate flags / R2-3 abbreviations | dispatch used first/raw flag while argparse used last/abbrev | `_arg_value` returns last; `allow_abbrev=False` in all JsonParser classes | duplicate run-dir test; abbreviation `BAD_ARGUMENTS` test |
| R1-6 premature completion | gate transitioned before audit/ledger/manifest | transition moved after all closeout checks pass | `test_v061_closeout_failure_keeps_gate_active...` |
| R1-7 budget timing/mutation | refusal wrote ledger; charge before remaining validation | refusal no longer mutates budget; registry/scope/specs/symlink/project validation before reservation | budget byte-stability assertion; focused tests |
| R1-8 blocked bootstrap retry | brief written before capability check blocked retry | capability validation before brief write; blocked leaves retryable dir | `test_v061_blocked_bootstrap_retry...` |
| R2-4 optional capability probe | READY bootstrap could skip probe entirely | mandatory `--capabilities-file`; absent/blocked returns `BLOCKED_HOST_CAPABILITY` without brief | `test_v061_blocked_bootstrap_retry...` + v0.6 helper update |
| R1-9 treatment gate false accepts | completed ids not tied to spawned agents; substring phase; partial markers | per-agent spawn/wait/close order + same-id linkage; exact `--phase` parse; full marker list | protocol `test_treatment_gate_*` |
| R1-10 / R2-6 ceiling malformed scores | negative/NaN totals lowered mean / bypassed ceiling | finite/range/unique-case/equal-coverage/threshold validation; reject non-finite JSON constants | protocol `test_ceiling_gate_pass_and_invalid` |
| R1-11 docs overclaim | docs promised stronger enforcement than code | V0.6.1-GATES and OpenSpec narrowed to implemented behavior + declarative actor/harness authority | readback + final review ACCEPT |

Final verification:

- `pytest-v061.txt`: 10 passed.
- `pytest-protocol.txt`: 6 passed.
- `pytest-full.txt`: 124 passed in 181.05s (escalated only for existing Windows junction fixture; no code/test weakening).
- Fresh review round 3: ACCEPT, no remaining P0/P1.
