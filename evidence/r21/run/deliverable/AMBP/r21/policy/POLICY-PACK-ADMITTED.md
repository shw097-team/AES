# POLICY PACK v1.0 — ADMITTED PRIMARY BASELINE

- Source draft: `deliverables/aes-owner-policy-pack-2026-12-26/policy_pack.v0.2.draft.json` (preserved immutable).
- Admitted artifact: `policy_pack.v1.0.admitted.json` (`ADMITTED_PRIMARY_POLICY_PACK_R21`, `effective=true`).
- Canonical policy digest: `95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938`.
- Owner authorization: `OWNER-AUTHORIZATION-2026-12-27.md`.
- Claim ceiling: `TEST_ENV_ONLY`; policy is an admitted planning/execution baseline, not a second runtime.

## Closed counts

- 14 decision classes; 14 explicit forbid rules; 4 Owner exception classes; 5 AI-adopted content defaults; 18 terminology mappings.
- `forbid_list` always wins; approvals cannot override forbids/hard caps/audit core.
- BUDGET/THRESHOLD values remain `null` until G0 convergence receipt; never invented, never zero-filled.
- Amendment is CR subtype: RELAX (limited pre-delegation or one plain-language confirmation), TIGHTEN/CLARIFY auto after guardian + replay; revert restores prior signed digest and invalidates stale grants.
- Only Owner interruptions: `INTENT_CONFLICT`, `IRREVERSIBLE_ACTION`, `BUDGET_OVERRUN`, `POLICY_NOT_COVERED` — phrased as plain-language proposed clause, safe default `HOLD_FAIL_CLOSED`.

## Runtime integration (to implement, not yet claimed)

`AES/core/OWNER_POLICY.lock.json`; `AES_POLICY_DECISION_V1` hash chain; `control_ledger` additive tables; three-state `verify_grant`; PA gate contract; `record_result`/`verify_accept`/CLOSEOUT consumption; single loop-step PEP (`WP-04E`); host pre-tool gate (`WP-PP-09`/`WP-JH-01`); separate `shadow_pdp` (`WP-PP-10`); optional CI/shadow differential OPA/Cedar.
