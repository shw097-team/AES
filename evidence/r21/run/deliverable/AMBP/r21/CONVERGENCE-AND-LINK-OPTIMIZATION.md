# CONVERGENCE & LINK OPTIMIZATION PLAN — AMBP r21

## Engineering convergence WPs (29)

| WP | Task | Phase | Title |
|---|---|---|---|
| WP-00A | T239 | G0 | Current-truth pointer and fenced archive cutover |
| WP-00B | T240 | G0 | Convergence telemetry baseline and ledger |
| WP-00C | T241 | G0 | Additive read-only negative validator wrapper (r20 untouched) |
| WP-00D | T242 | G0 | Close CI/release-gate enforcement gaps |
| WP-01A | T243 | G1 | Executable evidence dependency graph |
| WP-01B | T244 | G1 | Content-addressed deterministic receipt reuse |
| WP-01C | T245 | G1 | Tiered gate router with shadow mode and full backstop |
| WP-01D | T246 | G1 | Incremental Merkle manifest with full reconcile |
| WP-01E1 | T247 | G1 | Historical-hole replay corpus v1 |
| WP-01E2 | T248 | G1 | Shadow router calibration and full backstop gate |
| WP-02A | T249 | G2 | Closed schemas and typed validator generation |
| WP-02B | T250 | G2 | Failure-family registry and circuit breaker |
| WP-02C | T251 | G2 | Severity policy with protected floor |
| WP-02D | T252 | G2 | Property/fuzz invariants with curated promotion |
| WP-03A | T253 | G3 | Chore lane and post-closeout scope fence |
| WP-03B | T254 | G3 | Gate-emitted claim receipts and document references |
| WP-03C | T255 | G3 | Finding registry set reconciliation and disposition proof |
| WP-04A | T256 | G4 | Model capability admission and isolated A/B |
| WP-04B | T257 | G4 | Self-explaining CLI with examples and error catalog |
| WP-04C | T258 | G4 | CKRS evidence bridge and U1 single-channel decision |
| WP-04D | T259 | G4 | Lane slice and compact return contract |
| WP-04E | T260 | G4 | Governance execution receipts and reduced-friction wrapper |
| WP-JH-01 | T261 | G2 | Dynamic Harness: compiled RuntimePolicyEnvelope and host action gate |
| WP-JF-01 | T262 | G2 | Runtime Feedback Loop: deterministic receipt-first feedback packet |
| WP-JS-01 | T263 | G2 | Stopping Rules: pre-sealed policy, dual-track termination, budget reservation and escalation |
| WP-05A | T264 | G0 | Three-site release and legacy verification matrix |
| WP-05B | T265 | G5 | Host-neutral adapter contract and no-Codex conformance test |
| WP-06A | T266 | G5 | Private eval, pass^k, false-completion and semantic mutants |
| WP-07A | T267 | G0 | Safe hygiene index; no tracked-history dedupe |

## Link optimization targets

1. **Model link:** real catalog re-collection + isolated A/B (`WP-04A`); absent evidence keeps current router, no false `parallel=False` or slowdown claim.
2. **Tool/CLI link:** WP-04B self-explaining CLI with examples/error catalog; reduce parameter archaeology to 0.
3. **Evidence link:** WP-04C single decision between CKRS U1 channel and bridge, real consumer receipt; body/text duplication indexed not piled.
4. **Context link:** WP-04D lane slices + compact return schema; repeated cached read/bytes moved measured.
5. **Governance link:** WP-04E single loop-step wrapper genuinely calls CKRS `jit-advance`, requires decision_id/artifact/verifier; closeout shows governance execution rate.
6. **Entry/truth:** WP-00A generated CURRENT pointer, fenced cutover only after active-writer=0.
7. **Host link:** WP-05B host-neutral adapter contract + no-Codex conformance; missing hook stays `HOST_NOT_ENFORCEABLE`.

## JIT three-factor addendum (mandatory WPs)

- `WP-JH-01` Dynamic Harness → source G0/G2/G4, r21 final validation gate G2: RuntimePolicyEnvelope, host action gate, attenuating delegation, egress/sandbox.
- `WP-JF-01` Runtime Feedback Loop → source G0/G1/G2/G4, r21 final validation gate G2: receipt-first feedback, repair tickets, constraint/residual receipt, regression ratchet.
- `WP-JS-01` Stopping Rules → source G0/G2/G3/G4, r21 final validation gate G2: sealed loop policy, dual-track stop decisions, compound budget reservation, UNKNOWN reconcile, honest degrade.

No new runtime/scheduler/daemon is permitted; all integrate existing AES/PA/CKRS seams.
