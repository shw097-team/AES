> **v0.5.2（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.2**（v0.5.1 的 metadata/packaging additive patch：修正 `VERSION.json` `blueprint_compiler` drift、重建一致封裝）；research runtime 語意與 contract family `ckrs-v0.5.0` 不變。v0.5.1 為 rollback LKG（tag／bytes 保留，ZIP SHA-256 `14762b2a…`）；v0.5.2 tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`、ZIP SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`、224,596 bytes／52 files；回歸 **106 passed**、official isolated install probe、LKG v0.5.1 rollback 通過；v0.6.1／v0.6.2 仍 `DEPRECATED_COUNTEREXAMPLE`；不宣稱品質／成本優勝。

> **v0.5.1（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.1**（additive patch on v0.5.0：read-only `aes-handoff` strict guard、AIKD reference pack、CI fixture hardening）。v0.5.0 為 rollback LKG（tag／bytes 保留）；v0.6.1／v0.6.2 仍為 `DEPRECATED_COUNTEREXAMPLE`。
>
> - Version: `0.5.1`；tag `v0.5.1`；tree `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`
> - Artifact: `releases/ckrs-0.5.1-skills-plugin.zip`（223,492 bytes；52 files；SHA-256 `14762b2a40f74a0ffcf48b1ce737670c6bfa6497ac980464dca57626f6486914`）
> - Verification: 106 passed；official isolated install probe tree match；LKG v0.5.0 rollback passed
> - Evidence: v0.5 public-RFC pilot 仍為 `COST_FAIL`；v0.3.0 v2 為凍結歷史證據；本版不宣稱品質／成本優勝；license PENDING。
> - 以下 v0.5.0 歷史發布段落保留。

# CLOSEOUT — CKRS v0.5.0 Formal Release (2026-12-19)

> **Reactivation note:** after v0.6.1/v0.6.2 failed to establish the required
> quality/cost outcome, Owner authorized returning primary to v0.5.0 on
> 2026-12-19. Both v0.6 releases are now `DEPRECATED_COUNTEREXAMPLE`; see
> `DEPRECATIONS.md`. Historical v0.5 release records below are unchanged.

| Item | Value |
|---|---|
| Mission | CKRS v0.5.0 formal promotion, release and product closure |
| Product | CKRS Codex plugin `v0.5.0` (`release_class: formal_release`) |
| Release verdict | **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-19) |
| Evidence disposition | v0.4.1 SUNF task-gate PASS (scope-limited); v0.5 public-RFC pilot **`COST_FAIL`** retained; v0.3.0 v2 frozen baseline preserved |
| Canonical branch / tag | `main` / `v0.5.0` |
| Rollback LKG | `v0.3.0` |
| Release artifact | `releases/ckrs-0.5.0-skills-plugin.zip` (207,502 bytes; 48 files; SHA-256 `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`) |
| Final plugin tree SHA-256 | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` |
| Final regression | 104 passed (`releases/ckrs-0.5.0-pytest.txt` / receipt) |
| Official install / rollback | Isolated official CLI install tree match; v0.3.0 rollback passed (`releases/ckrs-0.5.0-install-probe.json`) |

## Owner authorization (verbatim, 2026-12-19)

> 你把0.5的zip產出，供用戶對GPT的CKRS外掛程式進行升級；
> 你使用憑證把0.5升格為主用並發布，併入MAIN，連帶把zip和相關測試證據也上推；
> 然後把REPO首頁的README和AGENTS，進行0.5對應的完整重構升級。

## Delivered

1. **Product promotion:** `plugin-dist/ckrs` promoted as released v0.5.0;
   `ckrs.py version` reports `release_class: formal_release`,
   `foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`, version
   `0.5.0`, and the final tree digest. Plugin README and version test updated.
2. **Release docs and repository guide:** root `README.md` and `AGENTS.md`
   fully rewritten for v0.5.0 (current release, honest pilot limitations, v0.5
   contracts, evidence map, commands, guardrails); `RELEASE-STATUS.md`,
   `STATUS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RESUME.md`, `VERSION.json`, CI
   version assertion and plugin README updated.
3. **Release evidence:** `releases/` contains final zip, package manifest/
   report, release receipt, official install probe, and final pytest log/
   receipt. Candidate pilot protocol/results/RCA remain archived under
   `research/v0.5.0-outcome-closure-2026.12.19/`.
4. **GPT (ChatGPT) update package:** `releases/ckrs-0.5.0-skills-plugin.zip`
   — `plugin.json` at ZIP root, three Skills, CLI/config/dependencies/README;
   no tests or caches; also attached to GitHub Release `v0.5.0`.
5. **GitHub integration:** feature branch merged into `main`, annotated tag
   `v0.5.0` pushed, GitHub Release published with zip asset. Rollback LKG is
   the prior released `v0.3.0`.

## Verification

- Product suite on final tree: **104 passed** in 130.39s (fixtures excluded).
- Package manifest: 48 files, all SHA-256 listed; extracted zip `version`
  matched source tree `6fbabda2...7ce82f`.
- Official isolated Codex CLI: marketplace add, plugin add and plugin list
  exit 0; installed version 0.5.0 / tree match; runtime dependency on PA-ASES
  false.
- LKG rollback: prior `ckrs-0.3.0-skills-plugin.zip` SHA-256 verified
  (`cdaaecd4...21ba0`); rollback to 0.3.0 and restore to 0.5.0 passed.

## Residual limitations

- **v0.5 public-RFC dev pilot returned `COST_FAIL`**: wall 1.7285×
  (gate 1.5×), main tokens 3.0561× (gate 2.0×), aggregate tokens 3.1428×;
  blind judges did not rank CKRS above Native (J1 31.75 vs 32.0; J2 31.5 vs
  31.75; preferences 4–4; critical errors 0/0). No global research superiority
  or cost-efficiency claim is made for v0.5.0.
- Pilot scope was 4 dev-split tasks × 1 repeat × 1 model; not a held-out
  formal benchmark. v0.6 suggestions (short-task O0–O2 fast path, batched
  query calls, tool-turn budget, cross-RFC false-premise/engineering
  checklists) are recorded but not implemented.
- `report-audit` coverage/locator checks are structural heuristics, not
  semantic entailment; shorthand locators can contribute to counts unless
  strict explicit file-locator validation is available.
- v0.3.0 formal evaluation v2 is frozen historical evidence and is not reused
  as v0.5 acceptance. Historical AMBP r2–r7 receipts remain read-only.
- License remains pending: CKRS original content is All rights reserved until
  the Owner selects terms (`LICENSE-PENDING.md`, `NOTICE.md`).

## Rollback

- Rollback LKG: `v0.3.0`. Use the prior release zip
  (`releases/ckrs-0.3.0-skills-plugin.zip` in local release archive / GitHub
  Release `v0.3.0`) and its tagged commit if rollback is required.
- Do not reuse historical AMBP receipts as v0.5 acceptance; v0.5 release
  record is `RELEASE-STATUS.md`, `releases/ckrs-0.5.0-release-receipt.json`
  and the evidence directories referenced above.

## Session rollback / hygiene / handoff closure (2026-12-19)

- **Owner-authorized rollback executed:** `plugin-dist/ckrs/` and `tests/`
  restored from tag `v0.5.0`; `main` rollback commit
  `34017e838adf43ffcf8fd3b2093613d6e7492a45`; evidence commit
  `65b09b2fe5969b67afe09e18f2f17128eaeb75cd`.
- **Primary state:** v0.5.0 `FORMAL_RELEASED_PRIMARY_REACTIVATED`;
  v0.6.2 and v0.6.1 `DEPRECATED_COUNTEREXAMPLE`; GitHub Release latest restored
  to v0.5.0; v0.6.1/v0.6.2 release names/bodies marked deprecated and assets
  preserved. Details: `DEPRECATIONS.md`.
- **Homepage docs:** `README.md` and `AGENTS.md` are the v0.5.0 tag versions in
  substance, with only the required rollback/deprecation banner pointing to
  `DEPRECATIONS.md`.
- **Post-rollback verification:** **104 passed in 169.81 s**; the first run
  without `CKRS_REPARSE_FIXTURE` had one environment-only junction-permission
  failure, then was rerun with the existing fixture and passed 104/104.
- **Local engineering hygiene:** removed workspace `ptmp/` (10,001 files,
  37.46 MB of regenerable pytest/test temp); repo cache directories and
  `.pyc`/temp files remaining = 0; rollback change scan = 0 secret or machine
  path hits. Raw held-out/preflight/release evidence under `work/` was
  preserved for traceability; a bulk deletion that would have included raw
  measurement evidence was intentionally not performed.
- **Evidence:** `research/v0.5.0-reactivation-2026.12.19/` (`README.md`,
  `rollback-facts.json`, `pytest.txt`, `github-rollback-labels.json`,
  `hygiene-report.json`).
