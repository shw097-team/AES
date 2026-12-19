# Fresh Review — Round 2 (post first repair)

Date: 2026-12-19. Two new fresh-context read-only reviewers checked the repaired
working tree against base `8ad5a117c35b4d3c55651488fd6599910c5e4138`.

## Verdict

**CHANGES_REQUIRED** (P0: none). Reviewers confirmed the major prior repairs
(normative citation/alias/truncation fixes, gap-state binding, calibration
separation, route certificate strictness, ceiling-sample checks) and found the
following remaining blockers:

1. Entry classifier still routed `定位`/`查找` combinations and `第一、`/
   `（一）` CJK enumerations to `NON_RESEARCH_ATOMIC`.
2. Normative parser accidentally removed the official `NOT RECOMMENDED` alias
   via contrastive stripping; `not a MUST` was still treated as MUST.
3. Protocol test evidence/FDE checkpoint still said 5 passed while the current
   protocol suite had 6 tests; final FDE acceptance/install/push evidence was
   not yet produced.
4. P2 gaps: lane limits were read from mutable brief contract; `max_waves` was
   non-enforceable metadata; conditional item without `trigger_regex` allowed
   `na`; AMBP T02/T03 scopes still overlapped at file level; some docs retained
   v0.6.1 timestamps/counts.

All three P1s and material P2s were repaired in Loop 3; see
`RCA_FIX_REGRESSION.md`. Final verification is recorded there and in
`FDE_ACCEPTANCE.json`. Per the explicit three-iteration cap, no fourth
independent review round was run; final review status is
`CHANGES_RESOLVED_LOOP_CAP`, not an independently signed ACCEPT.
