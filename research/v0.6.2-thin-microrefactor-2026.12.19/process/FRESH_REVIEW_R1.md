# Fresh Review — Round 1 (pre-repair)

Date: 2026-12-19  
Base: `8ad5a117c35b4d3c55651488fd6599910c5e4138`  
Reviewers: two fresh-context read-only subagents; working tree only, no edits.

## Verdict

**CHANGES_REQUIRED** (P0: none; P1: 7 code/evidence blockers; P2: several
fail-closed/consistency gaps).

## P1 findings recorded

1. Entry-route classifier misclassified investigation/debug/root-cause prompts
   as atomic because bare `查`/`定位` were atomic markers and English/CJK
   multi-part patterns were missing.
2. Normative-strength regex missed `SHALL`, `SHALL NOT`, `REQUIRED` and did not
   canonicalize aliases.
3. Normative check skipped when source root absent, when a modal claim lacked a
   same-line validated locator, and when basename resolution was ambiguous.
4. `resolved[:500]` truncated internal locator validation data, allowing later
   claims to bypass the modal check.
5. More-than-2 lanes trusted a bare mutable `gap_rounds` counter; wave caps were
   not enforced from run evidence, and the test institutionalized a manual
   state edit.
6. Conditional checklist `na` did not check whether the registered condition
   fired (e.g., TLS anchor could skip `S4-C6`).
7. Docs referenced a candidate evidence directory that did not yet exist; full
   regression was not yet green.

## P2 findings recorded

- Contrastive statements (`MUST, not SHOULD`) false-positive; quote matching
  case-folded; ceiling gate accepted empty/incomplete arms; `validate_case.ok`
  ignored critical failures; minimal route certificates passed; calibration key
  had no judge-bundle isolation, adversarial anchors lacked score ceilings;
  docs mixed feature-branch candidate with `main`; AMBP scopes overlapped.

Repair actions and regression mapping are recorded in
`RCA_FIX_REGRESSION.md`. Round 2 re-review is recorded in `FRESH_REVIEW.md`.
