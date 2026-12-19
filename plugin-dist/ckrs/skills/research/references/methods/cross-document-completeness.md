# Cross-Document Completeness (triggered checklist)

Load only when the task involves a false premise, prevention/security,
RFC/standards, cross-version conflict, engineering tests, or 2+ related
documents. This is a compact addition to `normative-completeness.md`; it does
not replace the base method or claim semantic truth by itself.

## Sweep

1. **Required base text:** capture the directly relevant MUST / SHOULD / MAY
   requirements, actor/client split and exceptions.
2. **Related later or companion documents:** check enumerated references,
   later RFCs/versions, supersession and compatibility notes.
3. **Alternatives and defenses:** record alternative mitigations, compensating
   controls, per-client / per-installation exceptions and deployment limits.
4. **Negative tests:** include applicable failure cases such as unknown
   client, cross-client use, replay, downgrade, rotation, signature failure,
   log leakage and missing scope.
5. **Residual gaps:** keep unresolved conflicts, contrary evidence and
   unverified assumptions explicit.

## Report fields (when triggered)

- `alternatives_considered`
- `later_sources_checked`
- `negative_tests`
- `residual_gaps`

For OAuth/OIDC false-premise or engineering questions, explicitly consider
PKCE, DPoP, sender-constrained tokens, rotation, replay/downgrade defenses and
the applicable public-client / per-installation exceptions. Do not add extra
tool rounds when the current synthesis already has the evidence.
