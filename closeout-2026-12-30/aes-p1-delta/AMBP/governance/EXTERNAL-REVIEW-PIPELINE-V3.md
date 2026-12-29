# Routine External Review Shape (v3) — P1

- **Routine external review:** Orca dispatches the seat-2 read-only reviewer. The stable AES fingerprint/version is recorded in the review request; the verdict is written directly by the reviewer (not transcribed by the maker) and binds the audited subject fingerprint; access is read-only.
- **Label:** `未簽章外審/異 harness 複核` (unsigned external review, different-harness cross-check), `TEST_ENV_ONLY`, `host_authenticity_verified=false`. It is evidence, not host attestation.
- **Legacy guardian pipeline:** the routine `AES-ReviewGate-Guardian` submission pipeline is retired; its timer is not repaired. Historical receipts are preserved unchanged.
- **Reviewer identities:** the two reviewer accounts (`AESReviewerR1`, `AESReviewerR2`) and nonexportable CNG keys are frozen on standby. Thin signing may be enabled for one reviewer only on S-grade items, and then the whole signing ACL/guardian chain must pass S-grade verification.
- **R2/R3:** R2 raw findings receive classification countersign first; this P1 delta review follows. `validate` red output from P0 is preserved verbatim; it is not changed to green.
