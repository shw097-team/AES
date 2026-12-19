# Fresh-Context Independent Review R3 — Reviewer B

Agent id: `01a28dc0-b76a-7811-86bb-2826e4d8903f` (Euclid), read-only, fresh context.
Target: `product/CKRS-c01` at HEAD `1ff2a2a7b3558c12ee3245f778782df02b872f6c`.

## Verdict: CHANGES_REQUIRED

P0: none.

### P1 findings

1. Complexity/comparison/multi-sentence prompts still misroute to
   `NON_RESEARCH_ATOMIC` (`brief.py:28-47`, `84-113`):
   `"Find the pros and cons of SQLite versus PostgreSQL."`,
   `"Search both files and tell me how they differ."`,
   `"Find A. Find B."`. Existing tests covered only enumerated keywords.
2. Normative audit bypassed by CJK adjacency and headings
   (`audit.py:247-285`): `伺服器MUST要求TLS file:spec.md:1。` and
   `# 伺服器 MUST 要求 TLS file:spec.md:1` both returned no modal/mismatch.
3. `assert_judge_tree` did not enforce judge bundle allowlist or digest
   binding (`instrument.py:209-255`): extra hidden files, non-json files,
   modified allowlisted files or missing manifest could pass.
4. `write_raw_once` was check-then-write, not atomic exclusive creation
   (`instrument.py:287-295`); two concurrent writers could overwrite.

### P2 findings

1. Extra-lane gap and `forced_by_bootstrap` remained declarative/editability
   claims exceeding what local JSON can prove (`orchestration.py:242-244`,
   `1025-1053`, `1285-1313`).
2. `RCA_FIX_REGRESSION.md:17` retained stale 133/5 counts vs actual 135/6.
3. New v0.6.2 evidence contains unsanitized local machine paths; hygiene
   report did not scan machine paths.
4. `AGENTS.md:118-122` still instructed duplicate
   `host-receipt-verify --phase completion`, conflicting with v0.6.2 Skills
   and closeout-integrated transition.

### Verified closed from earlier rounds

- Prior specified routing inputs, modal aliases, contrastive `MUST, not SHOULD`,
  source-root/locator/500-truncation, conditional `na`, ceiling
  completeness, calibration key isolation and bundle leak marker were fixed
  for the previously listed cases.
- Commit/main/tag/frozen-evidence integrity, FDE T01-T08 evidence, manifest
  72-file digest and credential-pattern absence verified.
