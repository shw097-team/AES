# Proposal — Build AES v1.0.0 from AMBP 2026.12.23-r13

## Why
r12 delivers a tested thin control plane but six cross-session v1 research streams remain LIMITed/FAIL-CLOSED with real P0 gaps (version-binding mismatch, RRR/ABAR admission, sole terminal, plan invalidation, SBB dual consumer, A1/A2, host evidence and 242 semantic coverage).

## What Changes
Upgrade the full AES stack AMBP additively: preserve 106 r12 requirements/outcomes, add 24 v1 requirements and 78 named workstreams, define executable DAG/acceptance and strict fail-closed gates, without adding runtime/planner/scheduler or shrinking scope.

## Capabilities
OIRP, SBB, AMBP 2.0, CKRS/Research, FDE RCA/Execute/Assure/Deliver, Native Plan/Review lanes, JIT 7, TRC/tool anti-degradation, Governance/CEE, Delivery/Readback.

## Impact
Main writes canonical AMBP; subagents read-only or disjoint scopes; historical tags/bytes untouched; v1 release requires separate runtime evidence and Owner authorization.
