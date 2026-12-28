# AMBP r16 Fresh Independent Adversarial Review — Round 2

- **Verdict:** `ACCEPT`
- **Blocking findings:** 0
- **Non-blocking findings:** 1 (N2: stale "12 negative mutants" descriptive text vs 21-mutant harness)
- **Reviewer:** fresh independent adversarial reviewer r2 (read-only; writes only under `lanes/reviewer-r2/`)
- **Subject:** clean worktree `workstreams/r16ws/AES`, branch `ambp-r16-20261224`, HEAD `1d64a46b44dab13e8d39b055da4b687a591efa10`
- **Round-1 findings checked for closure:** B1, B2, B3, N1 — **all RESOLVED**
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`

## 1. Commands Re-run Fresh (read-only; no repo writes)

Working directory `workstreams/r16ws/AES` with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUTF8=1`, `PYTHONPATH=<repo>\src`, `python -B`:

| Command | Exit | Result |
|---|---:|---|
| `python -B AMBP/r16/validation/validate_r16.py --root .` | 0 | `PASS`, ok=true, error_count=0, receipt_digest `65f015f362903f1fd18ddc67baa4f40b6791780c14ba9203805416fd254be024` |
| `python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests` | 0 | `PASS`, ok=true, error_count=0, `mutant_count=21`, `all_rejected=true` (21/21), receipt_digest `899c6f42212f09d1ceeaa1f5f8d66562961db30c13ec8300cb9dd5b5a37ed885` |
| `python -B -m pytest -q -p no:cacheprovider v1/tests/test_ambp_r16_upgrade.py` | 0 | 3 passed (verbose re-run with `-o addopts=""`: 3 passed in 17.25s, 0 failed/skipped) |
| `git status --short` / `git rev-parse HEAD` / `git diff --stat` | 0 | only ` M src/aes/full_scope.py` (+3 lines), `?? AMBP/r16/`, `?? v1/tests/test_ambp_r16_upgrade.py`; HEAD `1d64a46b...` |

Stored receipts were also re-digested: `R16-SELF-CHECK.json` (excluding `receipt_digest`) recomputes to `65f015...`, and `R16-NEGATIVE-TESTS.json` recomputes to `899c6f...`; both match. Evidence mtimes were unchanged by this review (08:08:42 / 08:08:58), no `__pycache__`/`.pyc` was created under `AMBP/r16`, and `research/.../scripts/validate_r16.py` is byte-identical to the product validator (sha256 `C331F47D...`).

## 2. Round-1 Finding Closure

### B1 — RESOLVED (owner / owner_repo / scope normalization)
Independent audit of all 27 rows `T209–T235` in `AMBP/r16/sources.json`, `AMBP/r16/dag.tsv`, and `AMBP/r16/bundle/dag.tsv`:
- **27/27** have exactly one non-composite owner from `{Main, AES Owner, PA-ASES Owner, CKRS Owner}` (distribution: AES Owner 11, PA-ASES Owner 7, Main 6, CKRS Owner 3).
- **27/27** have explicit valid `owner_repo` in `{AES, AES-PA-ASES, AES-CKRS}` (AES 17, AES-PA-ASES 7, AES-CKRS 3).
- **Every** `write_scope` token is `repo::path`, token repo equals `owner_repo` (0 mismatches), path is repo-relative with no outer repo prefix, no duplicated repo prefix, no path traversal/backslash, and no row mixes child and AES repos or both children.
- **Root/source parity:** 0 mismatches across `owner`, `owner_repo`, `write_scope`, `depends_on`, `expected` for all 235 rows. Root `dag.tsv:1` now has the `owner_repo` column; `T209` at `dag.tsv:210`, `T210` at `:211`, `T226` at `:227`.
- **Bundle/source parity:** 0 mismatches across `depends_on`, `write_scope`, `expected` for all 235 rows; bundle `dag.tsv` T209–T235 scopes are all `repo::path` qualified (`bundle/dag.tsv:210`, `:211`, `:227`). Bundle retains the r14 / PA-canonical four-column schema (`task_id, depends_on, write_scope, expected`; same as `AMBP/r14/bundle/dag.tsv:1`), so the repo is unambiguous from every qualified scope token consumed by that view; root and sources carry `owner`/`owner_repo` explicitly.
- **Governance CR owners:** `governance/R16-CHANGE-REQUESTS.tsv` has 26 rows, 0 composite/invalid owners (`Owner+...`, `Owner/Main`, `&`, etc.); 26/26 owners equal the corresponding requirement owner; 0 task/AC link mismatches vs traceability.
- Inherited T01–T208 rows remain the exact r14 prefix (208 rows), no mixed-owner regression introduced. Grep for old composite strings across `AMBP/r16` finds only legacy requirement text (`Owner/Main`), the design-lane diagnosis of r15, and validator mutant literals.

### B2 — RESOLVED (validator fail-closed checks + negative harness)
- Source checks confirmed in `AMBP/r16/validation/validate_r16.py`: composite/invalid owner `:397`, missing/invalid `owner_repo` `:399`, unqualified scope `:410`, duplicate repo prefix `:419`, root owner/source drift `:445`, bundle scope drift/qualification `:454`, orphan planned path `:485`, multi-owner planned path `:488`, CR non-single owner `:785`, CR owner vs requirement mismatch `:787`. Also present: repo mismatch vs `owner_repo`, both-child/mixed child+AES scope, non-canonical path, task owner/expected/rollback presence, and planned path coverage is exact-one-owner.
- Negative harness `:1018–1083`, registry `:1087`: 21 mutants; fresh run rejects all 21. New mutants target intended errors: `composite_owner` → `R16_OWNER_COMPOSITE_OR_INVALID`; `missing_owner_repo` → `R16_OWNER_REPO_MISSING_OR_INVALID`; `prefixed_child_path`/`unqualified_scope` → `R16_SCOPE_NOT_OWNER_QUALIFIED` (+ bundle drift); `duplicate_repo_prefix` → `R16_SCOPE_DUPLICATE_REPO_PREFIX`; `orphan_planned_test` → `PLANNED_TEST_PATH_UNOWNED`; `multi_owner_planned_test` → `PLANNED_TEST_PATH_MULTIPLE_OWNERS`; `cr_composite_owner` → `R16_CR_OWNER_NOT_SINGLE`; `cr_owner_req_mismatch` → `R16_CR_OWNER_REQ_MISMATCH`.
- Anti-overfit probes: 14 independent novel mutations in temp copies (root-only `owner_repo` drift, bundle-only unqualified scope, path traversal `..`, semicolon/ampersand composite owners, CR missing/slash owner, brand-new orphan planned path, extra cross-child scope, broad `AES::v1` dir, backslash path, root-only owner drift, new duplicate-prefix token, trailing-space owner) were **14/14 rejected** with the appropriate named errors.

### B3 — RESOLVED (r15 planned test-path ownership)
- 78 new AC (`AC-AES-229..306`, 26 reqs × positive/negative/audit) yield **53 distinct `planned:` test paths** (52 pos/neg + 1 final-audit file).
- **0 orphan, 0 multi-owner, 53/53 covered by exactly one AES task.**
- All **32** r15 positive/negative paths (`v1/tests/test_req_131..146_{positive,negative}.py`) are covered: T216 (1: `test_req_132_negative.py`), T217 (2: 138), T220 (2: 144), T221 (2: 145), T222 (2: 139), T223 (23 remaining); all owners are AES/AES Owner.
- Final audit `v1/tests/test_ambp_r16_final_audit.py` is owned only by `T235` (T235 also owns req-156 pos/neg). All 53 planned paths are absent on disk (honest planned state).
- Scope-overlap audit with DAG-reachability: r15 `T209–T225` pairwise overlaps = **0**; overlaps among new tasks = 6, all DAG-ordered; `T226–T235` vs prior `T138–T225` = 85, all ordered; `T209–T225` vs `T01–T208` = 288, all ordered (T209 depends on T208); `T226–T235` vs `T01–T137` = 59, all ordered; **0 unordered overlaps**, 0 cycles, 0 missing dependencies.

### N1 — RESOLVED (research progress metadata)
`research/aes-ambp-r16-upgrade-2026-12-24/TASKS.md`: T01–T05 checked `[x]`, T06 unchecked `IN_PROGRESS`, T07/T08 unchecked `PENDING`. `research/.../DAG.tsv`: T01–T05 `DONE`, T06 `IN_PROGRESS`, T07/T08 `PENDING`. Matches the instructed state.

## 3. Independent Integrity / Main-Claim Re-verification
- **Counts/lineage:** 156 REQ / 235 DAG / 306 AC / 156 trace rows / 41 turns. r14 prefixes equal for 130 requirements, 208 DAG rows, 228 acceptance rows, 130 trace rows, 32 turns, 15 non_goals, 10 contracts, 78 domain_terms, 7 components, 1 host, 21 attachments. r14 manifest recomputes 34/34. Root `AMBP/sources.json` is still `2026.12.23-r14` (130/208/228) and key root files equal `AMBP/r14` bytes.
- **r15 inheritance:** 16 additive REQs (131–146), 17 tasks (T209–T225), 48 AC (229–276) retained from r15 handoff with intended single-owner/qualified-scope overlay and r15→r16 final-audit path remap.
- **Status honesty:** all 78 new AC in both `sources.json` and `acceptance/cases.tsv` are `PLANNED_FOR_CONSTRUCTION`; legacy 228 remain `PASS_TESTED`; no `planned:` test file exists; every new AC has planned verification and 26 reqs have the exact pos/neg/audit triplet. Traceability task/AC unions cover all 235 tasks and 306 ACs; CR↔trace task/AC links match; every new task has acceptance/expected/rollback/owner/owner_repo and a trace row; all trace source_refs resolve to existing files (0 unresolved).
- **Bundle digests / PA compile:** 6/6 member hashes match; `bundle_digest=b4a59d9a30fbee5350e31cd1520eb36202068e0f693c3e6b8582017bd5a55235` and `content_digest=9b52043b4ee376b143cc1b38de8412970cb0aaf1f38852877c994299e187fb72` recompute exactly; independently ran sibling PA `pa_ases.compiler_v1.validate_bundle_v1` with `require_exact_six=True, require_open=True` → PASS, same digests, member_count 6, dag_tasks 235. Source manifest 7/7 hashes match.
- **full_scope:** `validate_scope_contract` errors `[]`, `validate_oracle_lock` errors `[]`; `scope_digest=39bd0ee8...`, `oracle_digest=804980a4...` recompute and equal `contract_digest` fields; `owner_authority_sha256` and `source_manifest_sha256` match files; `parent_scope_digest` matches r14 scope; 26 new + 130 inherited = 156 outcomes; 78 oracle cases equal the 78 new AC IDs; 0 statement/task binding mismatches.
- **Owner intent anchors:** re-read both raw rollout JSONL files; **9/9** anchors verify on line sha, `response_item/message/role=user`, ordinal, timestamp, pre-redaction raw text sha/bytes, redacted text sha and exact stored text, locator, speaker/role. Sources has 41 turns = 32 legacy + 9 anchors with 0 field mismatches. `O-R15-01..03` absent from anchors and sources turns; synthetic marker check false. Note: the active current-session rollout grew after extraction (now 8,174,537 bytes / 2,818 lines vs recorded snapshot 5,475,354 bytes / 1,713 lines); all 9 anchor line hashes still match the raw lines, so anchor integrity holds.
- **Tools/governance:** registry validation `[]`; 229 tools (229 distinct IDs), 30 ADR definitions, 8/8 mandatory qualified+consumed, `r12_rejected_preserved=true`, 0 missing ADR/alias collisions/R12 union gaps. 89 WORKSTREAMS rows / 89 evidence rows all `IMPLEMENTED_LOCAL_TESTED`; trace uses all 89 workstream IDs. Legacy CR 20 `CLOSED_V1_LOCAL_TESTED`; 26 r16 CR `OPEN_FOR_CONSTRUCTION` covering REQ-131..156 once. Ownership map validation `[]` and 3 required capability pins present. 0 active tools mentioning scheduler/daemon/planner; governance overhead ratio 2.333 ≤ 3.0 with no flags; native E2E, unattended resume, and thin control plane all ok.
- **Hygiene:** `git status --short` after review is still exactly the expected three paths; r14/r15 bytes not modified; no new runtime/scheduler/planner. `src/aes/full_scope.py` diff is a 3-line whitelist addition for r16 governance/authorization refs.

## 4. Non-blocking Finding

### N2 — Stale "12 negative mutants" descriptive text after harness expanded to 21 (non-blocking)
- `AMBP/r16/GOAL.md:6`: "12 negative mutants"; `AMBP/r16/README.md:25`: "自檢與 12 類 negative mutants"; `AMBP/r16/sources.json:2293` component role "12 類負測" (mirrored to `blueprint/03-architecture-contracts.md:19` and `bundle/packs/03-architecture-contracts.md:19`).
- Actual harness has `mutant_count=21` with all 21 rejected. This is stale descriptive metadata left from the pre-remediation 12-mutant harness; it affects no gate, status, count (156/235/306), scope/ownership, or digest validity. Minimal fix: update the string to 21 and regenerate blueprint/bundle/scope/source receipts at the next rebuild.

## 5. Verdict

`ACCEPT` — 0 blocking findings. Self-check PASS, 21/21 negative mutants rejected, 3/3 pytest passed, B1/B2/B3 and N1 all RESOLVED, integrity/lineage/status-honesty claims independently re-verified, and no new blocking defect found. The single remaining finding N2 is a non-blocking documentation count drift.
