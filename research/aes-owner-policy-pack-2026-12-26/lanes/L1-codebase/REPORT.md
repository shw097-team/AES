# L1 — Codebase policy-surface map (AES 1.1.2 / AMBP r20 / CKRS 0.9.0)

Read-only mapping lane. Question: where would an "Owner policy pack" (per-step PEP/PDP,
verdict auto/escalate/forbid, obligations, budget, decision receipts with decision_id +
policy_digest + rule_id + verdict + prev hash, contract-bound grants, amendment process)
attach in the CURRENT AES runtime, what already exists, what is missing.

## Method

- Static reading only: `rg -n` / line-numbered reads of `AES/src/aes/*.py`, `AES/scripts/*.py`,
  `AES/core/profiles/aes-joint.json`, `AES/core/policies/*.md`, `AES/core/contracts/*.json`,
  one external caller (`AES-PA-ASES/.../pa_ases/gate.py`), one callee (`AES-CKRS/.../ckrs_runtime/jit.py`),
  plugin caches, r21 candidate draft. No code executed, no git writes, no tests, no state DB touched.
- All line numbers below were printed by `rg -n` or line-numbered `Get-Content` on 2026-12-26.
- Paths are relative to `C:\Projects\Agent_Workspace\AES_Workspace`.
- Status vocabulary: EXISTS / PARTIAL / ABSENT / UNKNOWN.
- No policy pack implementation, and no PEP/PDP, decision receipt, prev-hash, escalate, obligation
  ledger or tool-hook code exists in AES 1.1.2 (see counts). "Attach point" = existing choke point
  where an additive evaluator could be called, not a place that currently consults policy.

## 1. Surface map

| # | Surface | Status | Anchors (file:line) | What exists (1 line) | Gap vs Owner policy pack |
|---|---|---|---|---|---|
| S1 | `orchestrate activate` | EXISTS (no policy) | orchestrator.py:111,121-123,158-161,172-181,191-219,222-231,260-270 | Validates mode/lanes/host/CKRS, writes one ACTIVE `AES_ACTIVATION_RECEIPT_V2` with digest; supersedes stale activation and revokes old grants/leases (228-259). | Activation binds goal/plan/lanes/host/ckrs digests only; no policy_digest, no decision receipt, no rule evaluation. |
| S2 | `orchestrate next` (= `issue_ticket`) | EXISTS (no policy) | cli.py:289-294,868-874; orchestrator.py:367-466,430-451,452-453 | Picks first ready task and persists `DISPATCH_TICKET` (nonce, write_scope, expires_at=now+300s default at 368/447, digest). | Ticket carries no policy_digest/decision_id/obligations/allowed_tools; no evaluate step before issue. |
| S3 | `issue_grant` / `verify_ticket` / lease TTL | EXISTS (no policy) | orchestrator.py:469-478,481-594,507-520,526-553,549,569-584,579 | Issues `EXECUTION_GRANT` + `LANE_LEASE` (fencing token, single-use nonce, `expires_at=min(ticket.exp,now+ttl)`, lease expiry = grant expiry), enforces one active lease/lane and `shared_max_active_children` (512-520). | Grant/lease fields have no policy_digest, decision_id, obligations, tool/skill allowlist; `heartbeat_at` written once (579) with no renew API. |
| S4 | `verify_grant` (fresh per-call recheck) | PARTIAL | orchestrator.py:597-708,669,670-676,679-700,701-707,708; cli.py:307,885-891 | Recomputes ALLOW/DENY from stored grant/lease/plan/activation/ticket state; writes `GRANT_VERIFICATION_RECEIPT` (verification_id, inputs_digest, state_revision, decision, reasons) into `grant_verifications`; CLI exit 0/2. | Binary ALLOW/DENY only (no auto/escalate/forbid, no obligations, no rule_id); inputs_digest covers grant/task/lane/scope/state_revision only (670-676); no policy_digest, no prev hash. |
| S5 | PA-ASES strict gate calling `verify-grant` | EXISTS (closest "per step" caller) | AES-PA-ASES/plugin-dist/pa-ases-fde-stack/src/pa_ases/gate.py:333-428,360-365,394-404,441-473 | Runs `python -B -m aes orchestrate verify-grant` at startup/task/effect phases (442,460,470); saves raw receipts under strict/<grant>/<lease>/<attempt>/ (430-439). | Only 3 PA phases (not each tool call); any non-ALLOW or missing field raises `AES_VERIFY_GRANT_DENIED` (394-404,423-427) so "escalate" cannot be represented without PA change. |
| S6 | `orchestrate record-event` | EXISTS (no policy) | orchestrator.py:33-36,711-732,735-828,776,784-786,794-812 | Validates `HostEventEnvelope` and optional raw export; requires ticket GRANTED/RESULT_RECORDED + active grant; writes `HOST_EVENT_VERIFICATION_RECEIPT` (evidence_class HOST_RAW_VERIFIED_LOCAL only under AES_HOST_RAW_ROOT). | Event evidence only; no policy verdict/receipt linkage. |
| S7 | `record_result` | EXISTS (minimal checks) | orchestrator.py:831-911,849-850,870-879,882-893,894-910; 443 | Requires non-empty JSON object, ticket state GRANTED, active grant; stores `AES_TASK_RESULT` row + `AES_RESULT_RECEIPT` with sha256 digest. | `expected_output_schema="AES_TASK_RESULT_V1"` is a label only (443); no artifacts check, no verifier PASS, no decision/obligation receipts required. |
| S8 | `verify_reviewer_receipt` / `verify_accept` | EXISTS (no policy) | orchestrator.py:1015-1045,1039,1048-1308,1072-1086,1090-1106,1120-1141,1144-1160,1165-1190 | Acceptance needs ACCEPTANCE_RECEIPT (verdict ACCEPTED 1080), round 1..3, exact_cases, test_raw sha, independent fresh reviewer (verdict ACCEPT/ACCEPTED/PASS 1039, read_only/no_repair/fresh_context), task/phase or MISSION full_scope bundle + registered evidence row/runner sha. | Acceptance is domain-level; no policy decision receipt, no per-step obligations evidence required. |
| S9 | `merge` / `stop` / `record_delegation` | EXISTS (no policy) | orchestrator.py:927-1001,932-934,949,1311-1333,1336-1339 | Merge requires delegation evidence_class HOST_RAW_VERIFIED_LOCAL and a recorded result; stop sets STOPPED and revokes grants/tickets/activation. | Neither checks any policy pack/decision receipt. |
| S10 | orchestration.py validators + `load_profile` | EXISTS (profile contract) | orchestration.py:243-435,254-263,297-304,341-357,358-368,369-381,382-386,387-390,391-399,445-478,528,668,737,785,840,943-993 | Closed profile contract: required keys, version/pin equality, exact rounds/strategies/budget/modes/claim/purpose/nonblocking/capability/toolchain values; validators for GoalCard/Plan/LaneMatrix/HostReceipt/CKRS/activation; `route_mode` pure helper (943). | Only presence/shape checks; `budget.tasks_max`/`wall_seconds_max` are validated as positive numbers (344-347) and never enforced at runtime; no policy keys; extra top-level keys are tolerated but `claim_status` key-set is exact (372-374); receipt digests do not commit to profile content. |
| S11 | `round_guard.py` | EXISTS (round/strategy cap only) | round_guard.py:1-12,57-63,111-167,213-227,314-337,339-420,422-436,447-474,476-529 | Missions/rounds/strategies/effects state machine in same SQLite: max_rounds 1..3 (226), deadline check (322), 3 rounds cap (328), 2 strategies per root cause (431), ACCEPTED needs orchestrator acceptance binding (373-385), UNKNOWN effect blocks (464-465), NOT_APPLIED retry max 1 (469-470). | No policy evaluation; no family/severity concepts (severity only in governance_v1 CR P0..P2, line 23); no escalation receipt; "budget" appears only in docstring (line 9). |
| S12 | `effects_v2.py` | EXISTS (effect ledger) | effects_v2.py:16-39,48-122,84-86,125-194,159-165,206-278,281-312 | Deterministic effect_id/attempt_id; begin requires active grant+lease+activation+current plan and `round_no==1` (84-86); UNKNOWN blocks (159-160); one retry after NOT_APPLIED (163-165); reconcile needs non-empty evidence_ref (244). | Effect begin/complete has no policy verdict/decision receipt or budget charge; no per-step decision ledger. |
| S13 | `jit_v1.py` | PARTIAL | jit_v1.py:24-61,96-105,149-220,267-302,277,295-296,305-361,527-776,744-750 | Seven-duty exact-set routing evaluator; `policy_ref` is an optional free-form string on SKIPPED_BY_POLICY decisions, required only as non-empty (749-750); decision digest = sha256(canonical body) (96-105). | `policy_ref` is an opaque label, never resolved or hashed against a policy document; evaluator is offline verification, not a runtime hook. |
| S14 | `research_adapter.py` + CKRS bridge | EXISTS (no jit-advance call from AES) | research_adapter.py:19-21,38-70,77-150,99-113,133; ckrs_v050_bridge.py:401,484-488 | Verifies CKRS 0.9.0 identity/tree; spawns `ckrs.py brief` and `ckrs.py jit-init`; `policy_binding` field = CKRS identity object (133); handoff verifies jit-state COMPLETE. | `jit-advance` is never invoked from AES src/scripts (0 hits); no policy_ref/decision evaluation before spawning CKRS. |
| S15 | CKRS `jit-advance` (callee, for reference) | EXISTS (no policy args) | AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/jit.py:306-321 | CLI flags: node/status/evidence-ref/gap/triggered/note/artifact/--budget-file/--charge-category/--charge-amount/--charge-reason. | CKRS plugin-dist has 0 hits for policy_ref / decision_id / policy_digest; only budget charging flags exist. |
| S16 | `governance_v1.py` | EXISTS (offline governance checks) | governance_v1.py:20-56,208,369,489-560,582,633,683,710,723-758,765,850,912,948 | CR-V1 register validation, Owner decision inputs, CEE fixed DESCRIPTIVE_ONLY policy check, forbidden-claim scan, exception entries (cr_id/scope/expiry/rollback), governance overhead metric, ownership matrix, write-scope exclusivity. | Artifact/document validators only; not called from orchestrator/round_guard/effects/CLI orchestrate path. |
| S17 | `purpose.py` (DOP) | EXISTS (closest verdict taxonomy) | purpose.py:5-11,14-42,45-59 | Pure `governance_route(item)` -> disposition (ADVISORY_NONBLOCKING, BLOCK_AFFECTED_SCOPE, REPAIR_INTERNAL, DEGRADE_SCOPED_LIMITED, NONBLOCKING_WITH_FACT_RETAINED, OWNER_DECISION_IF_SCOPE_CHANGES) with `blocks` scope list; `owner_decisions` filters. | Caller-driven single-item helper (CLI `purpose check`); dispositions resemble auto/escalate/forbid but no policy_digest/rule_id/decision receipt and nothing enforces `blocks`. |
| S18 | `security_v1.py` | EXISTS (utility checks) | security_v1.py:15-29,39-55,58-118,121-126,129-138,141-161,164-180,183-197 | Secret-pattern scan, argv scan, TLS host allowlist (github.com only), dependency inventory digest, readback guard, release-grant shape check. | Standalone helpers; no runtime policy decision point. |
| S19 | `capability_routing.py` | EXISTS (offline verifier) | capability_routing.py:17-64,67,78,88,134-263,171-172,196-215 | 14 capabilities exact-set routing with statuses INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY; INVOKED needs raw + consumption receipts; SKIPPED_BY_POLICY needs only reason and non-trigger (no policy_ref, unlike jit_v1). | Verifier only; not invoked by orchestrator/grant/effect; no digest is consumed by ticket/grant. |
| S20 | `scope_v1.py` | EXISTS (doc invariants) | scope_v1.py:11-25,28-82,85-115,118-122,125-147 | No-shrink AMBP counts (130 REQ / 208 DAG / 228 AC etc.), lineage preservation, thin-control-plane check (owner_count 1, active children 3). | Static document assertions; not a runtime policy engine. |
| S21 | `host_v1.py` / `host_adapter.py` | EXISTS (raw-evidence trust root) | host_v1.py:12-24,41-82,85-112,115-125,128-159; host_adapter.py:19-31,34-58,80,114-160,221,265,271 | Trusted raw root from env `AES_HOST_RAW_ROOT` (host_adapter.py:34-58) gates `HOST_RAW_VERIFIED_LOCAL`; raw export parser/native binding; host matrix observed/unknown; failure routes; `resume_budget` refuses reset. | Trust anchors are evidence-path roots, not policy signing keys; host_authenticity_verified always false; no per-call tool interception. |
| S22 | full_scope gate / FSAR / release gate | EXISTS (offline gates) | full_scope.py:353-390,393,556,906-910,1470-1479,1755-1789; scripts/full_scope_gate.py:71,117,228-254; release_gate_r16.py:109-137,284-445,431-438 | FSAR review verdict must be ACCEPT/ACCEPTED/PASS (1470); register_evidence persists bundle digests + runner_sha256 (353-390) for MISSION accept (orchestrator 1165-1190); release gate yields RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY / HOLD_NO_RELEASE / BLOCK (431-438) with Owner release-grant checks (116-136). | Offline/final gates; their "decision" is a gate receipt, not per-step decision receipt; no policy_digest/prev-hash chain. |
| S23 | `loop_audit.py` / `evidence.py` / `evidence_v1.py` | EXISTS (structural receipts) | loop_audit.py:4-7,62-63,29-59,253-305; evidence.py:98,139,278; evidence_v1.py:12,19,65 | `audit_loop` integrates DOP/RCC/TRC/JIT/EDL and states it "adds no new runtime or scheduler"; evidence manifest build/verify (sha256 per file); evidence receipt statuses PASS_TESTED/FAIL/LIMITED/NOT_RUN. | Structural/offline; no runtime enforcement and no policy receipts. |
| S24 | `control_ledger.py` | EXISTS (storage, no chain) | control_ledger.py:26-31,50-315,109,148,174,185,212,239,278,292,298,317-345,349-367,380-394 | Single additive SQLite schema (`CREATE TABLE IF NOT EXISTS`) + `tx()`, `canonical_digest`, per-row digest columns, monotonic `ledger_meta.state_revision` via `bump_revision`. | No hash chain/prev-hash field (grep 0); no policy_decisions / obligation / budget-charge tables; revision is an integer counter only. |
| S25 | `intent_governance_v1.py` | PARTIAL (static decision records) | intent_governance_v1.py:15-27,90-155,97,146,158-173 | Validates Owner-decision/authority provenance records with `decision_id` and returns `AES_INTENT_GOVERNANCE_RECEIPT` (status PASS/HOLD); registry duplicate check. | Document provenance validation, not a runtime PDP; decision_id namespace unrelated to policy verdicts; not called from orchestrator. |
| S26 | `trust_anchors.py` | EXISTS (release TCB anchors) | trust_anchors.py:2-9,22,31,160-185 | Detached external trust anchor (`AES_TRUST_ANCHOR`) pinning TCB hashes + contract/evidence identities for r14+ full-scope verification. | Protects release evidence from self-resealing; not a runtime policy trust root. |
| S27 | Profile `aes-joint.json` policy-adjacent fields | EXISTS (fixed constants) | AES/core/profiles/aes-joint.json:18,21,22-35,36-67,68-74,75-77,78-104,105-108,120-124,125-129,130-142 | max_delivery_rounds 3, max_same_root_cause_strategies 2, lanes caps, activation requirements, budget {tasks_max 12, wall_seconds_max 3600, tokens NOT_MEASURED_UNLESS_HOST_RECEIPT, ckrs_hard_caps_scope}, release_separate, allow_unapproved_effects=false, unknown_effect_policy BLOCK_RECONCILE, modes M0-M4, claim_status, purpose.governance ADVISORY_NONBLOCKING_UNLESS_SAFETY_OR_SCOPE_CHANGE, nonblocking list, capability_routing. | Values are sealed by code literals in load_profile (orchestration.py:297-434) rather than by a profile digest; adding an optional `policy` block passes load_profile (extra keys tolerated) but no consumer reads it; claim_status exact keyset and budget.tokens literal must not change. |
| S28 | Codex/plugin host hook (PreToolUse / pre-tool) | ABSENT in discovered artifacts; host capability UNKNOWN | AES/core/policies/authority.md:11-12; plugin-dist/aes/plugin.json (no hooks field); grep counts | 0 hits for hook / pre-tool / PreToolUse / PEP / PDP in AES src+scripts; no hooks.json in AES plugin-dist or plugin caches; policy doc states native direct/shell is UNENFORCED_NATIVE_DIRECT and a new host hook needs Owner CR. CKRS skill reference file `ckrs_module.py:22,81-87` only names PreToolUse as reference knowledge, not a shipped hook. | No host-level interception exists to hang a PEP on; only CLI-managed paths (orchestrate/verify-grant called by PA gate) are machine-enforced. Codex host hook support itself was not inspected -> UNKNOWN. |
| S29 | r21 candidate draft (not admitted) | EXISTS as draft docs only | research/aes-convergence-ambp-r21-promotion-2026-12-26/candidate/r21-not-admitted/CANDIDATE-STATUS.md; .../AMBP-r21-CANDIDATE-NOT-ADMITTED/admission/jit-convergence-addendum.md:28-35,103-109; architecture-contract.md:62 | Draft mentions PolicyBundleV1, RuntimePolicyEnvelopeV1, AES_LOOP_POLICY_V1, policy_digest, AES_STOP_DECISION_V1; states ticket/grant lack `policy_digest` (addendum:35). | Literal "policy pack"/"政策包"/decision_id/policy_ref = 0 hits in candidate tree; not admitted, must not be treated as implemented. |

## 2. Search counts (AES/src + AES/scripts only; `rg -c -i`)

| Term | Hits | Files | Key hits |
|---|---|---|---|
| decision_id | 5 | 2 | src/aes/intent_governance_v1.py:97,146,171; src/aes/full_scope.py:1708 (SBB decision record field) |
| policy_digest | 0 | 0 | — |
| policy_ref | 5 | 1 | src/aes/jit_v1.py:277,295,296,749,750 (free-form label only) |
| verdict | 63 | 17 | scripts/dogfood_p8.py 16, cee.py 11, orchestrator.py 8 (1039,1080,1226,1229,1245,1257...), stages_v1.py 6, paases_evidence.py 5 |
| escalat(e/ion) | 0 | 0 | — |
| forbid | 39 | 10 | cee_v1.py 14, governance_v1.py 10, v1_audit.py 6, evidence_v1.py 2, jit_v1.py 2; 1 each in orchestrator/security_v1/tools_v1/trust_anchors/loop_audit |
| obligation | 75 | 13 | tool_realization.py 36 (tool obligations), governance_v1.py 9, qualify_toolchain_r10..r14 5 each, cli.py 3, intent_binding_v1.py 2, 1 each full_scope/loop_audit/v1_audit/intent_handoff/edl_r11_report |
| pre-tool / pretool / pre_tool | 0 | 0 | — |
| hook | 0 | 0 | — (0 in src+scripts; only AES/core hits are policy doc authority.md:11-12 "host hook 需 Owner CR") |
| PEP / PDP (word) | 0 | 0 | — |
| policy engine / policy-as-code | 0 | 0 | — |
| trust_root | 0 | 0 | `trust.anchor` instead: 19 hits / 4 files (trust_anchors.py, full_scope.py, loop_audit.py, v1_audit.py) |
| hash chain / hash_chain | 0 | 0 | no prev_digest / previous_digest / merkle hits either |
| prev_receipt / decision_receipt / DecisionReceipt | 0 | 0 | — |
| budget | 50 | 9 | jit_v1.py 15 (budget only as Context projection field 343-361), cee_v1.py 13, orchestration.py 12 (profile validation), governance_v1.py 3, host_v1.py 2 (resume_budget), v1_audit.py 2, round_guard.py 1 (docstring line 9), research_adapter.py 1, scripts/e2e_demo.py 1 |
| receipt | 935 | 47 | broad receipt vocabulary; none named policy/decision receipt |

Additional verified counts: `jit-init`/`ckrs.py` in AES src: research_adapter.py:106-113 (no `jit-advance` hit in AES src/scripts);
CKRS plugin-dist: policy_ref 0, decision_id 0, policy_digest 0; r21 candidate tree: "policy pack" 0, "政策包" 0, "policy_pack" 0,
decision_id 0, policy_ref 0, policy_digest 6 (3 unique lines x 2 copies), pre-tool 14 (incl. citation titles), verdict 104.

## 3. Toolchain hook check (item 11)

- `AES/src/aes/host_adapter.py` is an export-file parser/binding verifier (raw root env, digest, evidence_class), not a hook.
- `AES/plugin-dist/aes/plugin.json` has no hooks field; `Get-ChildItem -Filter hooks*.json` over
  `C:\Users\user\.codex\plugins\cache` returned none; `aes-fullstack-v112-20261226` has no hook file.
- Only automated pre-execution interception found: PA-ASES `gate.py:361` calling AES `verify-grant`
  (startup/task/effect). Everything else is cooperative CLI usage (`authority.md:11`).
- Whether Codex itself can run PreToolUse-style hooks on this host: UNKNOWN (not inspected); ABSENT in AES artifacts.

## 4. Minimal additive adapter list (no code changes made; design notes only)

1. Policy pack artifact + digest: new file (e.g. `AES/core/policies/owner-policy-pack.v1.json`) with `policy_digest = sha256(canonical_json)`;
   do not mutate pinned profile literals (orchestration.py:297-434); an additive optional `policy` block in aes-joint.json is tolerated by
   `load_profile` (no exact-key check) but would be unread until code consumes it.
2. Evaluator module: pure function `evaluate(step, subject_digest, state) -> {decision_id, policy_digest, rule_id, verdict(auto|escalate|forbid), obligations[], prev_digest}`;
   no such module or naming exists today (0 hits).
3. Call sites (all currently policy-free): `orchestrator.issue_ticket` before ticket digest (430-453); `verify_grant` input digest/receipt
   (670-700; note PA `gate.py:387-389` recomputes digest over all fields except digest/ok/exit_code, so added fields must be inside the sealed body);
   `effects_v2.begin_effect` (125-194); `record_result` (831-911); `verify_accept` (1048); `issue_grant` (481-594) for contract-bound grants.
4. Verdict plumbing: `verify_grant` decision enum is `ALLOW/DENY` (669) and PA gate treats anything else as AES_VERIFY_GRANT_DENIED (gate.py:394-404);
   "escalate" requires a PA-side contract change (cross-repo) and an Owner-facing receipt queue that does not exist.
5. Receipts storage: new additive tables in `control_ledger.SCHEMA_SQL`/`ensure_vnext_schema` (50,324) with `decision_id`, `policy_digest`, `rule_id`,
   `verdict`, `prev_digest`; today `ledger_meta.state_revision` is a plain integer (380-394) and no prev-hash column exists anywhere.
6. Grant/ticket additive fields: `policy_digest`, `decision_id`, `obligations`, `allowed_tools`, `budget_charge` — `core/contracts/aes-vnext.schema.json`
   has no `additionalProperties:false` (grep 0 hits), and `digest = canonical_digest(body)` recomputes automatically; PA `gate.py` tolerates extra receipt fields.
7. Budget: `budget.tasks_max=12` / `wall_seconds_max=3600` (aes-joint.json:69-70) are dead constants at runtime (only orchestration.py:344-347);
   enforced limits are rounds<=3, strategies<=2/root, active children<=3, ticket/grant TTL 300s, effect retry<=1. Any budget ledger is new.
8. Host hook: absent; adding one is an Owner CR item (`authority.md:11-12`) and depends on host hook support (UNKNOWN).

## 5. Explicit UNKNOWNs

- Codex host hook / PreToolUse runtime support on this machine (not inspected).
- Whether any out-of-workspace consumer reads profile extra keys (only AES tree + PA gate + CKRS jit.py inspected).
- Whether `AES-CKRS` plugin-dist is byte-identical to the installed mounted plugin tree (not hashed here).
