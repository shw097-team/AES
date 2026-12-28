# AMBP r16 Fresh Adversarial Independent Review

- **Verdict:** `REJECT`
- **Blocking findings:** 3
- **Non-blocking findings:** 1
- **Reviewer:** fresh adversarial independent reviewer (read-only; writes only under `lanes/reviewer/`)
- **Subject:** clean worktree `workstreams/r16ws/AES` uncommitted AMBP r16 upgrade at HEAD `1d64a46b44dab13e8d39b055da4b687a591efa10`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`; this review re-ran local assertions and independently recomputed hashes, but did not re-run the PA compiler CLI inside this interrupted review turn.

## Commands Re-run Fresh

1. In `workstreams/r16ws/AES`:
   - `python -B AMBP/r16/validation/validate_r16.py --root .` -> exit 0, `PASS`, 0 errors, receipt digest `82f67ce685073ef4766ed2dc4efffcd7ecb4f53f82b561bc0b3dc45866bae5c9`.
   - `python -B AMBP/r16/validation/validate_r16.py --root . --negative-tests` -> exit 0, `PASS`, 0 errors, 12/12 mutants rejected, receipt digest `e86246ddf13541859d9221a6615180eae8ab95eaa34aa4bcd761cb94e241f80c`.
   - `python -B -m pytest -p no:cacheprovider v1/tests/test_ambp_r16_upgrade.py -q` -> exit 0, `3 passed`.
2. Independent read-only Python audits (stdin, no workspace writes):
   - r14 manifest and 130/208/228 prefix equality.
   - r15 16/17/48 inheritance comparison.
   - r16 bundle, scope/oracle, source-manifest, CR/ownership, and status checks.
   - Independent re-read of both raw rollout JSONL files against all 9 Owner anchors.

## Independently Confirmed Passes

- r14 baseline manifest verifies 34/34 files; r16 `sources.json` preserves the r14 130 requirements, 208 DAG rows, 228 acceptance cases, 130 trace rows, and 32 legacy turns byte-for-value as prefixes.
- r15 candidate content is retained at 16 requirements / 17 tasks / 48 acceptance cases, with only intended r15-to-r16 overlay redirects and added metadata.
- Totals are 156 REQ / 235 DAG / 306 AC; all 78 additive AC (`AC-AES-229..306`) are `PLANNED_FOR_CONSTRUCTION` and point to non-existent `planned:` test nodes; no fake `PASS_TESTED` was found in the additive set.
- All 9 Owner anchors independently match raw rollout line SHA, raw-text SHA, redacted-text SHA, byte count, timestamp, ordinal, and user-message role. `O-R15-01..03` are absent as Owner-explicit turns in r16; r16 records them as rejected synthetic IDs.
- Bundle member hashes, content digest, bundle digest, full-scope/oracle digests, source-manifest hashes, owner-authorization hashes, and bundle/root PACK byte equality all recompute consistently.
- `git status` in the clean worktree contains only `src/aes/full_scope.py` modification plus untracked `AMBP/r16/` and `v1/tests/test_ambp_r16_upgrade.py`; no fourth runtime/scheduler/planner was introduced and no r14 tracked history was modified.

## Blocking Findings

### B1. Required scope/owner normalization was not applied; the construction DAG is not directly executable under a single unambiguous owner/path contract

- **File:line:** `workstreams/r16ws/AES/AMBP/r16/dag.tsv:1`, `:211`, `:219`, `:223-227`; `workstreams/r16ws/AES/AMBP/r16/bundle/dag.tsv:1`; `workstreams/r16ws/AES/AMBP/r16/evidence/R16-DESIGN-LANE-REPORT.md:42`, `:50`; `workstreams/r16ws/AES/AMBP/r16/evidence/R16-ADDITIVE-DESIGN.json:372`, `:377`.
- **Evidence:**
  - The frozen design lane marks `MN-02` (`r15_write_scope_repo_relative`) and `MN-07` (`new_task_scope_disjointness`) as `REQUIRED`, recommends adding `owner_repo` and stripping the outer repo prefix from `write_scope`, and the design report claims all tasks are repo-relative with one accountable owner.
  - Actual construction rows violate that contract. For example `T210` (`dag.tsv:211`) has composite owner `PA-ASES Owner+Main` and prefix path `AES-PA-ASES/...`; `T218` (`dag.tsv:219`) has `Main+Governance` and `AES/...`; `T226` (`dag.tsv:227`) has `owner=PA-ASES Owner` but still `AES-PA-ASES/src/pa_ases/oirp_v1.py;...` even though the design source specified `owner_repo=AES-PA-ASES` with repo-relative `src/...`.
  - The authoritative root `AMBP/r16/dag.tsv` header has no `owner_repo` column, and the bundle DAG has only four columns (`dag.tsv:1`). For T209-T225 `owner_repo` is absent altogether, so consumers must infer a repository from the path prefix while the design contract says to remove that prefix. Resolving these paths relative to `owner_repo` would double-prefix child-repo paths; resolving them from the workspace root requires undocumented cwd guessing and makes `AES/` ambiguous with the dirty main worktree.
  - Multiple composite owner strings (`Main+Governance`, `PA-ASES Owner+Main`, `Validation+Main`, `Main+Reviewer`, etc.) remain in the task rows, contrary to the required single accountable owner and role separation.
- **Impact:** The baseline cannot be handed to a construction loop with a deterministic single-owner, single-repo, fail-closed scope contract. This directly violates single-owner, feasibility, internal-conflict, and directly-executable-baseline requirements.
- **Minimal fix:** Rebuild the r16 DAG/sources overlay so every T209-T235 row has exactly one accountable owner, an explicit `owner_repo`, and clean repo-relative `write_scope` tokens with no duplicated repo prefix; carry `owner_repo` into the root and bundle DAG views (or publish an unambiguous canonical resolution rule consumed by those views); update CR/ownership rows and regenerate bundle/scope receipts.

### B2. The r16 validator does not detect the B1 owner/scope defect and therefore overstates `scope_and_ownership: ok`

- **File:line:** `workstreams/r16ws/AES/AMBP/r16/validation/validate_r16.py:363-447` (especially `:379-402`), `workstreams/r16ws/AES/AMBP/r16/evidence/R16-SELF-CHECK.json` (`checks.scope_and_ownership.ok=true`).
- **Evidence:**
  - `_scope_check` only requires a non-empty `owner` string (`:401-402`) and recognizes stars-with-child prefixes (`:390-400`); it does not reject `+` composite owners, does not require `owner_repo`, does not reject workspace-prefixed child paths, and does not verify that a path without the prefix resolves under the declared repo.
  - Its overlap normalizer strips only `AES/`, not `AES-PA-ASES/` or `AES-CKRS/` (`:408-413`), and the negative harness has no mutant for composite ownership or repo-relative path semantics.
  - Fresh self-check therefore returns PASS while B1 remains present.
- **Impact:** The saved PASS receipt cannot support acceptance of the single-owner/scope gate; future repairs could regress again without failing the validator.
- **Minimal fix:** Add fail-closed checks for single-token owners, mandatory `owner_repo`, repo-relative canonical paths, no duplicate repo prefix, and equality between root/bundle/source construction views; add negative mutants for composite owner, missing `owner_repo`, prefixed child path, and ambiguous cwd-relative path; regenerate both receipts.

### B3. Inherited r15 positive/negative test paths remain orphaned from task write scopes

- **File:line:** `workstreams/r16ws/AES/AMBP/r16/evidence/R16-ADDITIVE-DESIGN.json:375` (`MN-05`), `workstreams/r16ws/AES/AMBP/r16/dag.tsv:224` (T223 scope), `workstreams/r16ws/AES/AMBP/r16/acceptance/cases.tsv` (`AC-AES-229..276` planned verification paths).
- **Evidence:**
  - The design lane explicitly records `MN-05` as `REQUIRED`: the 48 r15 ACs reference 33 AES `v1/tests/test_req_131..146` / final-audit files, while no T209-T225 scope owned them; it requires assigning them to T223 or another explicit overlay.
  - In the generated r16, the final-audit file `v1/tests/test_ambp_r16_final_audit.py` is now owned by T235, but T223's scope at `dag.tsv:224` still lists only four r16-specific test/evidence paths. None of the 32 planned `v1/tests/test_req_131..146_positive.py` / `_negative.py` paths is listed in any task's `write_scope`.
  - The validator checks planned-node format and non-existence, but not that every planned verification path is covered by a task scope, so this orphan gap is not caught.
- **Impact:** During construction, the r15 verification suite cannot be implemented within the declared ownership matrix without creating an untracked scope violation; requirement-to-AC-to-task trace closure is incomplete at the test-file ownership layer.
- **Minimal fix:** Assign the 32 r15 positive/negative planned test files (and any shared helper they require) explicitly to T223 or a dedicated AES validation task with matching `owner_repo` and dependency ordering; add a validator assertion that every `planned:` test path is covered by exactly one compatible task scope; rerun positive and negative validation.

## Non-blocking Findings

### N1. Research-run progress metadata is stale relative to produced artifacts

- **File:line:** `research/aes-ambp-r16-upgrade-2026-12-24/TASKS.md:3-10`; `research/aes-ambp-r16-upgrade-2026-12-24/DAG.tsv:2-9`.
- **Evidence:** All T01-T08 checkboxes remain unchecked; `DAG.tsv` still shows T01 `IN_PROGRESS` and T02-T08 `PENDING`, although T02-T05 artifacts and validation receipts exist and this review is T06.
- **Minimal fix:** Update `TASKS.md` and `DAG.tsv` statuses as each loop gate completes; keep T06/T07/T08 pending until review and push/readback actually finish.

## Verdict

`REJECT` — 3 blocking findings. The r16 baseline must not be accepted, committed as final, pushed as closed, or represented as ready for direct construction until B1-B3 are repaired and the full assertions/negative harness are rerun.
