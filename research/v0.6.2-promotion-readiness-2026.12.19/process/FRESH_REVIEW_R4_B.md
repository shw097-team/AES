# Fresh-Context Independent Re-Review R4 — Verifier B

Agent id: `01a28ddc-1bff-7810-ab8d-9c1526fa3971` (Hypatia), read-only, fresh context.
Scope: repaired v0.6.2 candidate working tree; latest snapshot tree
`24ae811b486f5e40d2748df500d34d275733843d0ebf1be68418602fb0761b43` observed
during review.

## Verdict: CHANGES_REQUIRED

P0: none.

### P1 findings (2)

1. **Entry route still atomic for multi-file/comparison/multi-clause inputs
   (`brief.py:55-87`, `127-172`).**
   Examples: `Find README.md, Dockerfile`; `Find Dockerfile, Makefile`;
   `查找 README.md，Dockerfile 的位置`;
   `Find README.md, tell me its purpose`;
   `Find README.md: tell me its purpose`;
   `查找 README.md，告訴我內容`;
   `Find which database is more secure, SQLite or PostgreSQL`;
   `Find whether SQLite or PostgreSQL is more reliable`;
   `Find pros/cons of SQLite or PostgreSQL`.
2. **Normative negation bypass and wrong opposite-token mapping
   (`audit.py:269-334`).**
   `cannot be a MUST`, `isn't a MUST`, `not, a MUST`, `not an absolute MUST`
   passed against source MUST. Also mapping `not a MUST` to `MUST NOT` allowed
   negation of a prohibition to match `MUST NOT` source; same for SHOULD NOT.

### P2 findings (3)

3. Modal regex boundary missed digits/underscore (`REQUIRED_FIELDS`,
   `MUST_NOT_TOKEN`, `MUST2` matched as MUST) and Title-case ordinary
   `Recommended` in heading was treated as formal modal.
4. Over-trigger on valid single lookup: `Find ORBIT-7319 in README.md
   (e.g. section 1)` (`e.g.` treated as sentence break) and
   `Find VS Code settings in settings.json` (`VS` treated as comparison).
5. Docs/evidence tree hash stale relative to working tree after repair and
   tests were older than latest code (required rerun full suite/readback and
   refresh docs/manifest before freeze).

### Verified closed in this re-review

- Alternate brief, bootstrap receipt, JIT integrity/gap checks verified.
- Heading/CJK/path locator checks verified with real negative tests.
- Judge bundle allowlist/digest, atomic write_raw_once, 5-file
  pre-registration verified.
- Sanitization/hygiene/manifests verified for evidence roots; frozen
  main/tags/evidence untouched.
