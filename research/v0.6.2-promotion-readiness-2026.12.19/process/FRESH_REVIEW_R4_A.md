# Fresh-Context Independent Re-Review R4 — Verifier A

Agent id: `01a28ddc-1ba7-7342-a851-18610a4336a3` (Descartes), read-only, fresh context.
Scope: repaired v0.6.2 candidate working tree (first R3 repair snapshot);
intermediate tree `24ae811b...` observed during re-review.

## Verdict: CHANGES_REQUIRED

P0: none.

### P1 findings (2)

1. **Entry routing still misroutes multi-target / comparison / multi-command
   prompts to `NON_RESEARCH_ATOMIC` (`brief.py:55-75`, `114-147`).**
   Examples: `"Find README.md. Summarize it."`,
   `"Search README.md and summarize its claims."`,
   `"Find a comparison of SQLite and PostgreSQL."`,
   `"Find which of SQLite and PostgreSQL is better."`,
   `"Find ORBIT-7319 and ORBIT-7320."`,
   `"查找 ORBIT-7319 和 ORBIT-7320 的代號"`.
   Causes: sentence break regex missed ordinary `letter. Next` boundaries;
   synthesis markers lacked comparison/summarize words; no generic multi-target
   identifier check.
2. **Normative negation/contrastive still bypassable
   (`audit.py:273-290`, `293-313`).**
   Examples passing against source `MUST`: `MUST never`, `MUST under no
   circumstances`, `not necessarily a MUST`, `no longer a MUST`,
   `並非一項 MUST`, `不再是一項 MUST`, `MUST not be REQUIRED`; plus
   plain `not` contrastive stripping issue.

### Verified closed in this re-review

- Alternate `--brief-file` binding rejected (`BRIEF_FILE_NOT_BOUND`).
- Bootstrap forced-route receipt binding verified.
- JIT integrity digest/gap cardinality checks verified; limitation honestly
  documented (local structural gate, not crypto host attestation).
- Heading, CJK adjacency, path traversal/wrong-directory locator checks passed.
- Judge bundle strict allowlist/manifest/digest, atomic `write_raw_once`,
  and 5-file pre-registration (including `instrument.py`) passed.
- Evidence sanitization/manifests/hygiene, stale RCA count fix, AGENTS
  completion-verify fix verified. Focused suite 21 passed.
