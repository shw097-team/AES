# Fresh-Context Independent Review R3 — Reviewer A

Agent id: `01a28dc0-b720-7d50-91d9-305a513fb4d5` (Kant), read-only, fresh context.
Target: `product/CKRS-c01` at HEAD `1ff2a2a7b3558c12ee3245f778782df02b872f6c`.

## Verdict: CHANGES_REQUIRED

P0: none.

### P1 findings

1. Entry route classifier still classifies multi-target lookups as
   `NON_RESEARCH_ATOMIC` (`brief.py:89-110`). Inputs
   `"查找 README.md 和 plugin.json 的位置"`,
   `"查找 auth.py 及 config.py 的定義"`,
   `"Please lookup README.md and LICENSE-PENDING.md"` were all atomic.
2. `research-closeout --brief-file` accepts an unbound alternate brief
   (`orchestration.py:1251-1259`, `1279-1313`, `1394-1408`, `1103-1127`,
   `242-247`): receipt/gate bind `run_dir/brief.json`, but closeout reads an
   arbitrary alternate relative brief for route/audit thresholds.
3. Extra-lane O4 gap can be forged by editing `jit-state.json` directly
   (`orchestration.py:1025-1053`, `242-243`; `jit.py:259-291`, `507-516`):
   there is no integrity digest/chain over mutable JIT state.
4. Normative-strength audit skips all Markdown headings
   (`audit.py:281-285`, `529-531`); a downgraded modal claim in a `#` heading
   returns `modal_line_count: 0`.
5. Negated modal claims (`not a MUST`/`no MUST`) are stripped as contrastive
   and ignored (`audit.py:250-268`, `281-285`; test `364-375`); source MUST
   with report `not a MUST` passed.
6. Bare `filename:line` locator strips paths and resolves by basename
   (`audit.py:33-36`, `65-72`, `186-203`); `../spec.md:1` or
   `wrong/dir/spec.md:1` could resolve to an authorized basename.

### P2 findings

7. Discriminating judge tree allowlist and preregistration coverage are
   incomplete (`instrument.py:225-231`, `240-255`, `258-284`):
   `assert_judge_tree()` did not read the bundle manifest, did not enforce an
   allowlist, and `instrument.py` was not in the preregistered file set.
8. `RCA_FIX_REGRESSION.md:17` still recorded the older counts
   (`133 passed` / `5 passed`) contradicting actual logs `135` / `6`.
9. New v0.6.2 evidence contains unsanitized machine paths
   (`version.json:6,22`, `process/install-probe.json:5-7`,
   `pytest-full.txt:1`) contrary to `AGENTS.md:134`.

### Verified closed from earlier rounds

- Bare `查`/`定位` atomic markers removed; specified CJK/debug triggers work.
- Modal aliases (`SHALL`/`REQUIRED`), `NOT RECOMMENDED`, missing source root,
  unresolved locator and >500 locator truncation repaired for prior inputs.
- Extra lanes without any recorded gap fail; contract tamper fails; conditional
  trigger, ceiling completeness, calibration key placement repaired.
- Commit/branch/main/tag integrity, frozen evidence unchanged, manifest
  72/72 hashes matched; no credential pattern in diff.
