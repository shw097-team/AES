# R7–R10 Review Closure — Final Repairs and Frozen Candidate

Final frozen candidate tree:
`8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`

Plugin manifest:
`43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`

## Findings and repairs (no open P0/P1)

R6 closure checks and two new fresh-context reviewers raised same-class
edge variants in the deterministic route classifier and normative-strength
audit. The final repair set:

1. **Routing — generic comparison / multi-target / follow-up**
   - General comparative `more/less ... than` and known Chinese comparative
     forms route to `FULL_RESEARCH_GATE`.
   - Multi-target extraction covers archive/common extensions, generic
     dotted extensions, dotfiles, absolute paths, no-space slash and CJK
     connectors (`并/並/與/与/以及/和/或/及/跟`, including simplified
     variants).
   - Follow-up commands cover sentence/newline/comma/colon/semicolon
     boundaries, polite/modal modifiers, and Chinese `請/然後/再/檢查/...`.
   - Atomic controls remain atomic (`line 5`, `; line 5`, `更新`, single
     explicit lookup, `e.g.`, `U.S.`, `10:30`, `C++`, `A & B`, directory
     paths).
2. **Normative audit — source and report symmetric normalization**
   - Source excerpts and report claims both use aggressive post/pre-modal
     negation normalization (including commas, adverbs, parentheticals,
     traditional/simplified Chinese negation).
   - A report token can never collapse a negated modal into its opposite.
   - Affirmative idioms and ordinary coordinated clauses stay positive
     (`Without limitation`, `No doubt`, `does not change the fact that`,
     `not surprisingly`, `there is no denying`, `does not ... and MUST`,
     `MUST 無例外地`).
   - Contrastive secondary modal forms are removed without leaving a false
     extra modal.
3. **Earlier closure items retained**
   - `--brief-file` bound to `run_dir/brief.json`; bootstrap route binding;
     JIT state integrity/gap count checks (local consistency, not host
     attestation); judge allowlist/manifest/digest and exclusive raw writes.

## Final verification

- Product suite: **141 passed in 337.26 s** (`pytest-full-final.txt`).
- Protocol instrument tests: **6 passed in 0.23 s**
  (`pytest-protocol-final.txt`).
- Fresh final review A (`FRESH_REVIEW_R10_A.md`): `ACCEPT`, no P0/P1.
- Fresh final review B (`FRESH_REVIEW_R10_B.md`): `ACCEPT`, no P0/P1.

The review loop stops at this frozen tree. Remaining untested broader
adversarial language space is a known limitation of a deterministic lexical
gate, not a claim of semantic proof; no further syntax expansion is made
without a new evidenced P0/P1 or explicit Owner authorization.
