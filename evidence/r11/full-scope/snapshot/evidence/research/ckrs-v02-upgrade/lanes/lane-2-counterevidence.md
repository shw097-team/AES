# Lane 2 (lane-2-counterevidence) — read-only counterevidence, tradeoffs, risks

- Subagent: Darwin (agent_id 01a28db2-5234-79b2-aaaa-2adb0ea559dc); read_only=true; canonical_writer=false.
- Method: counterevidence review of AES HEAD 1d96b51, prior D-01..D-22/G1..G9, PA-ASES compiler and CKRS 0.6.1; no writes.

## Key claims / counterevidence
1. Activation enforcement only in CLI is bypassable; enforcement must live in RoundGuard/SQLite begin/effect APIs. Locator: cli.py:218-240; round_guard.py:136-155,210-223; tests/test_cli_and_isolation.py:56-77.
2. Requiring holdout opened before record_trial breaks blind holdout ordering (seal -> record -> open -> evaluate). Recommended: record requires sealed; evaluate requires opened+rehash. Locator: cee.py:298-332,334-338,415-420; e2e_demo.py:155-158.
3. Existing schema HostCapabilityReceipt requires `requirements` while probe outputs `required_tool_groups`; ActivationReceipt required sha256 goal/plan digests but M0/M1 can be null. r2 must align schema with real receipts. Locator: schema:81-110; orchestration.py:76-99,359-411.
4. CKRS binding should not be unconditionally required for M2–M4 unless ckrs_full; when provided must verify mission/parent digests. Locator: profile:29-37; orchestration.py:387-388; ckrs_bridge.py:88-119.
5. Single activations PK mission_id has no revision history/CAS for superseding plans; append-only revision/CAS remains a limitation unless extended. Locator: schema ExecPlan:42-55; orchestration.py:186-195.
6. All-effect mission_id is directionally correct but breaks old direct calls/tests/E2E; update all readers and add negative tests. Locator: round_guard.py:202-208,238-287; cli.py:109-129; tests/test_round_guard.py:120-156,205-225.
7. CEE digest algorithm must not change (includes registered_at); verify on load/restore; add tamper tests. Locator: cee.py:286-296,384-389.
8. Synthetic CEE output claim_scope=1+1>2 must be fixed (synthetic_demo -> NOT_PROVEN). Locator: cee.py:580-586; evidence/e2e/cee-synthetic-demo.json:6,62.
9. Manifest basename exclusion and nested manifest skip are unsound; use resolved relative paths and persist `excluded` for verify. Locator: evidence.py:30-61,97-106.
10. Bundle total count "exactly 6" would be wrong because PA-ASES revise may append revision.json (allowed). Require the 5 core members + unique + roles; allow optional revision.json. Locator: paases_bridge.py:21-51; PA/compiler.py:240-252.
11. CLI argparse usage errors bypass JSON; custom ArgumentParser.error needed; help/--version remain documented exceptions. Locator: cli.py:266-281.
12. Profile plugin binding identity: PA-ASES runtime __version__ 0.1.0 vs declared compiler 0.3.4 — record runtime path/version honestly; do not claim live 0.3.4 attestation. Locator: core/profiles/aes-joint.json:11-15; PA/__init__.py:3,12.
13. Scope normalization must keep legal wildcard `*`, same-lane and dependency-ordered overlap exceptions; reject traversal/absolute/drive/UNC; decide case policy explicitly. Locator: orchestration.py:150-180,335-340.
14. Probe tokenization must keep real catalog names (goals__*, multi_agent_v1__*) and existing synthetic test names (goal_tool, spawn_agent, update_plan) while rejecting negatives like goalkeeper_tool. Locator: orchestration.py:61-99; tests/test_orchestration.py:31-51; CKRS orchestration.py:152-168.
15. Worktree isolation should require distinct planned worktrees/quotes only for multi-lane; same base_commit across worktrees is allowed; single-lane exempt. Locator: profile:24-27; orchestration.py:303-349.
16. sources.json is an implicit compiler schema: new top-level keys won't render; put new contracts into existing requirements/contracts/acceptance_cases/dag strings. Locator: PA/compiler.py:14-60,83-117,120-138.
17. External HOLDs remain outside program control: 1+1>2/quality/cost superiority, native Plan E2E, host authenticity, formal release, PA PRODUCT_HOLD/J5, CKRS/AES license, CI required checks, real CEE budget. Locator: GOAL.md:28-30,57-62; profile:56-61; CKRS binding receipt limitations.
