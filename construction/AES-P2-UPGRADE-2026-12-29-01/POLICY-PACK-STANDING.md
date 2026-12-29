# P2 POLICY PACK — STANDING CONDITIONAL AUTHORIZATIONS

- Owner authorization date: 2026-12-29
- Expiry: `2027-01-05T00:00:00Z` or next subject change, whichever first; expiry report once to Owner, no silent renewal.
- Owner acceptance ref: `AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json`

## T11 conditional push

- Status: standing conditional authorization, waiting trigger; do not push unverified.
- All preconditions required: `gh` login identity=expected; remote owner/visibility expected and not public; outgoing full-tree secret-scan clean; pending commit/tag digest=sealed version (`b21af0e` / `v1.1.2-p2-20261229`); remote HEAD ancestry no divergence; remote same-name tag fingerprint identical.
- All met: automatic non-force push + fresh clone readback (head/tag/zip fingerprints match to close T11) + receipt; report only.
- Any violation: automatic escalate to Owner; no force-push, no visibility change, no destination change. Public release / destination / credential change always escalate and are not authorized.

## T12 conditional UAC

- Status: standing conditional authorization, waiting trigger; do not proactively pop UAC.
- Owner presence signal (recent interaction) must be positive before window; re-verify subject digest=sealed `34feeb09...` and phase0 before pop; mismatch -> do not pop, report directly.
- Max one pop per presence window; total retry cap 2; unpressed returns to queue, no continuous prompts.
- Transactional trust-root write: backup old -> write -> verify -> restore old on failure; record admin receipt on completion.

Standing policy digest: `3c5b7518952088940fb8e24eb97fc0472cea68161cfbe81b4b8cc98bbb048b2e`
