> **v0.5.2（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.2**（v0.5.1 的 metadata/packaging additive patch：修正 `VERSION.json` `blueprint_compiler` drift、重建一致封裝）；research runtime 語意與 contract family `ckrs-v0.5.0` 不變。v0.5.1 為 rollback LKG（tag／bytes 保留，ZIP SHA-256 `14762b2a…`）；v0.5.2 tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`、ZIP SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`、224,596 bytes／52 files；回歸 **106 passed**、official isolated install probe、LKG v0.5.1 rollback 通過；v0.6.1／v0.6.2 仍 `DEPRECATED_COUNTEREXAMPLE`；不宣稱品質／成本優勝。

# RESUME — CKRS v0.5.0 Released (2026-12-19)

> **Primary rollback (2026-12-19):** v0.5.0 is the active primary baseline
> again; v0.6.1 and v0.6.2 are deprecated counterexamples (`DEPRECATIONS.md`).

## Current resume point

- Product: CKRS plugin **v0.5.0**, formally released / primary / closed on
  `main` (annotated tag `v0.5.0`); rollback LKG: **`v0.3.0`**.
- Final plugin tree:
  `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`.
- Release artifact: `releases/ckrs-0.5.0-skills-plugin.zip` (upload to
  GPT/ChatGPT to update the plugin; also attached to GitHub Release `v0.5.0`).
- Release verification: **104 passed**; official isolated CLI install tree
  match; LKG `v0.3.0` rollback passed.
- Read first: `README.md`, `AGENTS.md`, `RELEASE-STATUS.md`, `STATUS.md`,
  `CLOSEOUT.md`.

## Evidence status

- v0.4.1 SUNF-VNMCE A/B: task-level PASS (scope-limited; 122/256 vs 113/256;
  wall 1.30×; main tokens 1.48×; aggregate 1.55×; critical errors 0/0).
- v0.5 public-RFC dev pilot: **`COST_FAIL`** (wall 1.7285×; main tokens
  3.0561×; aggregate 3.1428×; J1 31.75 vs 32.0; J2 31.5 vs 31.75;
  preferences 4–4; critical errors 0/0). No global superiority claim.
- v0.3.0 formal evaluation v2 (`UPGRADE_EFFECTIVE`) remains frozen historical
  evidence in `research/evidence-v2-2026.12.18/`, not reused for v0.5.
- v0.6 proposals are recorded in
  `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/RCA_RESULT_V05.md`
  and are not yet implemented.

## Quick verification

```powershell
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B plugin-dist/ckrs/scripts/ckrs.py capabilities
python -B plugin-dist/ckrs/scripts/ckrs.py plugins
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Set `TEMP`/`TMP` to a short local temp directory on Windows if long temporary
paths or symlink privileges cause unrelated environment failures.

## History

Historical AMBP r2–r7 status/resume text and pre-release v0.5 candidate
evidence remain in git history and their research directories; current release
truth is this v0.5.0 record plus `RELEASE-STATUS.md`, `STATUS.md`,
`CLOSEOUT.md`, `VERSION.json` and `releases/`.
