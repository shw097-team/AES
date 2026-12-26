# CONFLICTS, DECISIONS & BLOCKERS — AMBP r21

## AI engineering decisions (no pending Owner list)

- **C-01** — D1–D6 label overload and D1 split: Keep OD-D1..D6 as one canonical engineering decision register; rename replay table PP-REPLAY-*; record D1_formal_basis separately.
- **C-02** — D5 archive/dedupe vs tracked-history immutability: Tracked/sealed/sole copies are FORBID; only non-tracked regenerable non-evidence copies may auto-hygiene after dry-run and quiescence.
- **C-03** — D2/D3 auto cutover vs Owner move: Only additive CURRENT.json is automatic; root move is gated by active-writer=0 plus fenced copy/hash. Tier activation uses sealed evidence predicate, not an Owner question.
- **C-04** — D4/D6 scope drift and GATE-G5 missing wiring: D4 bundles 04A–04E + 05B + 06A; D6 is JIT planning/implementation WPs; wire WP-05B, WP-07A and policy review into GATE-G5.
- **C-05** — Protected classes vs forbid_list vs deferred list: Use one typed forbid_list with category ACTION/SEVERITY/AMENDMENT/CLAIM; protected classes map to SEVERITY; deferred items remain rationale only.
- **C-06** — Amendment vs additive CR taxonomy: Amendment is a CR subtype: POLICY_AMENDMENT_RELAX/TIGHTEN/CLARIFY; policy files are sensitive path and product-change/FULL.
- **C-07** — Receipt name overload: Use distinct digest-linked receipt families: AES_POLICY_DECISION_V1, CLAIM_RECEIPT_V1, AES_GATE_DECISION_V1, AES_STOP_DECISION_V1, RuntimeFeedbackEnvelopeV1, convergence receipt.
- **C-08** — policy_pack_digest vs AES_CHECK_SPEC policy_digest and anchors: policy_pack_digest=SHA256(canonical pack); check-spec policy_digest composes pack/routing/oracle/severity; additive pin only; never mutate r14–r20 anchors.
- **C-09** — Policy object family layering: L0 Owner Policy Pack; canonical PolicyBundleV1; L1 AMBP gate defaults; L2 RuntimePolicyEnvelopeV1; L3 grant binding; AES_LOOP_POLICY_V1 is sealed mission view.
- **C-10** — Compile-time governance vs loop-step PEP: Enforce only in single loop-step wrapper and host pre-tool gate; AMBP compile/audit are not runtime enforcement; per-eligible-step receipts required.
- **C-11** — Two meanings of shadow: Separate shadow_router and shadow_pdp with independent per-class flags and receipts; both use evidence thresholds and never silently promote.
- **C-12** — Budget duplicated in five places: Policy holds caps/obligations; mission seals AES_LOOP_POLICY_V1; reserve/charge through existing RoundGuard/effects/CKRS ledger; unknown=null not 0.
- **C-13** — Five content-layer items vs corrected single non-engineer Owner: Adopt AI defaults for all five items; no pending-decision list; owner is contacted only for four exception classes with proposed plain-language clauses.
- **C-14** — External terminology vs AES vocabulary: Ship terminology_map with external aliases (PAP/PDP/PEP/PIP, ODD, deny-overrides, obligations, decision log, break-glass) mapped to canonical AES names.
- **C-15** — Ratification/double-sign vs one private Owner: Single human Owner; guardian is an independent fresh-context agent; RELAX uses limited pre-delegation or one plain-language confirmation, not a second human.
- **C-16** — Enforcement closure vs acceptance closure: Define ENFORCEMENT_CLOSURE separately from ACCEPTANCE_CLOSURE (outcome predicate + claim receipt); neither implies the other.

## Gaps / limits registered honestly

- 43/43 WPs are `NOT_STARTED`; AMBP admission is not runtime implementation.
- `HOST_NOT_ENFORCEABLE` until a real enforceable hook is implemented and proven; CLI-governed paths still receipt every eligible step.
- Budgets/thresholds remain `null` until G0 convergence receipt measurement.
- OPA/Cedar/cedarpy are optional SUPPORT_ONLY CI/shadow differential; OpenFGA/Gatekeeper are REJECTED for local runtime (resident/K8s-only); none installed/claimed.
- r21 runtime/full-scope whitelist extension is a scheduled WP-00D/WP-05A implementation item; r21 structural self-check does not pretend it is already implemented.
- License selection, external independent evaluation and J5/host signature remain optional non-blocking follow-ups; `TEST_ENV_ONLY`, `host_authenticity_verified=false`.
