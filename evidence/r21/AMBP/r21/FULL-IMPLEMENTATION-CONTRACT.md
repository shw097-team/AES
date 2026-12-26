# FULL-IMPLEMENTATION-CONTRACT — AMBP r21

**Contract:** `FULL_IMPLEMENTATION_CLOSURE` · **Revision:** `2026.12.27-r21-fullstack-convergence-owner-policy-construction` · **Status:** `ACTIVE_FOR_CONSTRUCTION`

## Hard rule

1. **Full quantity required:** 43/43 source WPs (29 convergence + 14 policy) MUST be implemented, tested, receipted and accepted. No MVP, sample, P0-only, optional, deferred, replacement, or slice may reduce the final denominator.
2. **Staging is not shrinking:** G0→G5 is the execution order inside one LOOP. Every gate is mandatory; `FINAL-FULL-CLOSE` (T288) requires `GATE-G0..GATE-G5`.
3. **Machine projection:** `full_scope/FULL-IMPLEMENTATION-CONTRACT.json` defines `required_wp_ids`, required tasks, gates and completion predicate.
4. **Evidence rule:** each AC must be verified by real execution in the owning repo; only fresh receipts count. No report/digest/“all APPLIED” may substitute for implemented behavior.
5. **Status honesty:** all 43 CRs start `ADMITTED_FOR_CONSTRUCTION` / `NOT_STARTED`. A WP may move to `DONE` only after tests, runtime evidence, regression, rollback path and relevant gate receipt exist.
6. **Policy/safety:** policy pack v1.0 applies; forbid always wins; protected severity never downgrades; no pending Owner engineering list; only four policy exception classes interrupt the Owner.
7. **Boundary:** this contract admits the blueprint; it does not claim the 43 WPs are implemented, and does not bump AES runtime version.
