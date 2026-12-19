# R3 Fresh-Context Review — Repair and Regression

Date: 2026-12-19  
Target before repair: `product/CKRS-c01` HEAD
`1ff2a2a7b3558c12ee3245f778782df02b872f6c`; plugin tree
`26aa90273db668e70699bacc7818376fabc33795676c61c0c333ef100db5320d`.  
R3 intermediate repaired tree:
`249c6d6ea657df083481830f18acae78631234e74ed618767c729cf5379c3f2e`;
final post-R4 repaired plugin tree:
`dba06bd11c4161d54a956183c93d7b87c8ac06cc803f5f5fa59f435ed044b42f`.

Reviewers: two independent fresh-context read-only reviewers, agent ids
`01a28dc0-b720-7d50-91d9-305a513fb4d5` (A) and
`01a28dc0-b76a-7811-86bb-2826e4d8903f` (B); raw findings in
`FRESH_REVIEW_R3_A.md` / `FRESH_REVIEW_R3_B.md`. Both verdicts:
`CHANGES_REQUIRED`, P0 none.

## P1 repairs

| Finding | Root cause | Repair | Regression |
|---|---|---|---|
| Multi-target and comparison prompts misrouted atomic | atomic test only checked a generic lookup word + length/questions | `brief.py` adds explicit multi-target file/locator count, multiple lookup verbs, synthesis/comparison cues (`versus`, `differ`, `pros/cons`, `both files`, CJK synonyms), and multiple-sentence/clause guard → `FULL_RESEARCH_GATE`; single explicit locator lookup remains atomic | `tests/integration/test_v062_routing.py` new full-only cases + single `Find ORBIT-7319 in README.md` atomic case |
| Alternate `--brief-file` bypasses bound brief/route/audit | closeout accepted any file inside run-dir | closeout requires requested brief path to resolve exactly to canonical `run_dir/brief.json`; otherwise `BRIEF_FILE_NOT_BOUND` | `test_v062_closeout_rejects_unbound_alternate_brief` |
| Complete forged O4 gap JSON accepted | mutable JIT state had no integrity digest or gap-event cardinality checks | `jit.py` adds `integrity_sha256` over brief/state/events/nodes; init/advance stamp it; extra-lane gate requires digest match, `gap_rounds == O4 gap events`, non-empty state gaps subset of O4 event gap union; forced route requires binding to `bootstrap-receipt.json` (brief hash/route match) | `test_v062_forged_full_jit_o4_gap_without_integrity_is_rejected`; `test_v062_forced_route_requires_bound_bootstrap_receipt`; existing real-gap test passes |
| Heading normative claims skipped | explicit `startswith("#")` exclusion | all lines audited | `test_v062_normative_headings_cjk_negation_and_locator_path_safety` heading SHOULD!=MUST + heading pass |
| CJK-adjacent modal bypass | `\b` word boundary treats CJK as word chars | ASCII-letter lookarounds in modal regex | same test: `伺服器SHOULD要求TLS` rejected, `伺服器MUST...` passes |
| Negated modal (`not a MUST`, `而非 MUST`) ignored | negation treated as contrastive and stripped | contrastive stripping keeps primary modal only for `MUST, not SHOULD`/`rather than`; standalone negation emits explicit `NOT <modal>` token so it cannot match source `MUST` | same test negative cases; existing `MUST, not SHOULD` positive remains green |
| Wrong-dir/traversal locator resolved by basename | filename regex discarded path and validator used basename | filename regex captures paths; path-containing refs must be safe relative path in inventory; no basename fallback | same test `notes/spec.md:1` and `../spec.md:1` rejected as invalid locator |
| Judge bundle allowlist/digest not enforced | `assert_judge_tree` only scanned marker strings | strict bundle mode requires exact allowlist + manifest, rejects extra/nested/missing entries, verifies SHA-256 of all three protocol files, and fails when manifest missing | `test_discriminating_instrument.py`: extra `.py`, modified rubric, missing manifest |
| Raw output write-once race | exists-check then `write_text` | `write_raw_once` uses `os.open(O_CREAT|O_EXCL)` exclusive create | concurrent two-thread writer test (one winner, content unchanged) |

## P2 repairs

- `instrument.py` added to `PREREGISTERED_PROTOCOL_FILES`; old
  `pre-registration.json` updated to include validator hash.
- `RCA_FIX_REGRESSION.md` stale `133/5` corrected to `135/6`.
- `AGENTS.md` gate workflow corrected to closeout-integrated completion;
  duplicate `host-receipt-verify --phase completion` removed.
- v0.6.2 evidence machine paths sanitized with placeholder mapping
  (`<REPO>`, `<WORKSPACE>`, `<USER_HOME>`, `<PYTHON>`); raw pre-sanitization
  hashes/replacements recorded in `SANITIZATION_LOG.json`. Raw logs remain
  preserved outside repo work area. Hygiene report extended to machine-path
  scanning (updated before next commit).
- Documentation overclaims corrected: JIT state integrity is described as
  local structural consistency, not cryptographic host attestation.

## Verification after repair

- Product suite: **139 passed in 290.30 s** (`pytest-full-r3.txt`; run with
  short workspace `ptmp` TEMP path after an earlier environment-only long-path
  failure in deep temp dir; that failing test passed on rerun with short temp).
- Discriminating instrument protocol: **6 passed in 0.25 s**
  (`pytest-protocol-r3.txt`).
- Repaired candidate tree readback:
  `249c6d6ea657df083481830f18acae78631234e74ed618767c729cf5379c3f2e`.
- No freeze of formal release, no merge to main, no tag/ZIP/GitHub Release.
