# Change: inner-chain closure remediation (r15 additive)

- Base: AES AMBP r14 `2026.12.23-r14` / bundle `3bfb9bf0…`.
- Additive only: retain all 130 REQ / 208 DAG / 228 AC; add 16 REQ / 17 tasks / 48 AC.
- Authority: `OWNER-AUTHORIZATION-DRAFT` becomes valid only after Owner signs the r15 authorization and the candidate `authorization_ref` is updated and recompiled.
- Scope: close PA runtime packaging, deterministic resolver/cache, CKRS/PA production consumption, installed-only E2E, exclusive AMBP ownership, CR/mirror/governance, child remote provenance, documentation, anti-regression and release-gate substance proof.
- Non-goals: no fourth plugin/runtime/scheduler; no modification of historical tags, ZIPs or frozen receipts; no automatic release without separate release grant.
