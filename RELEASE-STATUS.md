> **v0.5.2（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.2**（v0.5.1 的 metadata/packaging additive patch：修正 `VERSION.json` `blueprint_compiler` drift、重建一致封裝）；research runtime 語意與 contract family `ckrs-v0.5.0` 不變。v0.5.1 為 rollback LKG（tag／bytes 保留，ZIP SHA-256 `14762b2a…`）；v0.5.2 tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`、ZIP SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`、224,596 bytes／52 files；回歸 **106 passed**、official isolated install probe、LKG v0.5.1 rollback 通過；v0.6.1／v0.6.2 仍 `DEPRECATED_COUNTEREXAMPLE`；不宣稱品質／成本優勝。

> **v0.5.1（2026-12-21，Owner-authorized versioned promotion）：** 現行 primary 為 **v0.5.1**（additive patch on v0.5.0：read-only `aes-handoff` strict guard、AIKD reference pack、CI fixture hardening）。v0.5.0 為 rollback LKG（tag／bytes 保留）；v0.6.1／v0.6.2 仍為 `DEPRECATED_COUNTEREXAMPLE`。
>
> - Version: `0.5.1`；tag `v0.5.1`；tree `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`
> - Artifact: `releases/ckrs-0.5.1-skills-plugin.zip`（223,492 bytes；52 files；SHA-256 `14762b2a40f74a0ffcf48b1ce737670c6bfa6497ac980464dca57626f6486914`）
> - Verification: 106 passed；official isolated install probe tree match；LKG v0.5.0 rollback passed
> - Evidence: v0.5 public-RFC pilot 仍為 `COST_FAIL`；v0.3.0 v2 為凍結歷史證據；本版不宣稱品質／成本優勝；license PENDING。
> - 以下 v0.5.0 歷史發布段落保留。

# CKRS Release Status — v0.5.0 (2026-12-19)

> **Reactivated primary (Owner-authorized 2026-12-19):** v0.5.0 is again the
> formal primary baseline. `v0.6.1` and `v0.6.2` are **`DEPRECATED_COUNTEREXAMPLE`**
> and are not recommended for primary use; their tags, artifacts and frozen
> evidence remain preserved. See `DEPRECATIONS.md`.

## Current release (v0.5.2, 2026-12-21)

- **Version:** `0.5.2`
- **Status:** **Owner-authorized formal release — Primary use** (metadata/packaging versioned promotion on v0.5.1)
- **Canonical branch:** `main`
- **Release tag:** `v0.5.2`
- **Rollback LKG:** `v0.5.1` (previous primary; tag/bytes/evidence preserved)
- **Release artifact:** `releases/ckrs-0.5.2-skills-plugin.zip` (224,596 bytes; 52 files; SHA-256 `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`)
- **Final plugin tree SHA-256:** `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`
- **Prereg protocol / CR:** `research/v0.5.2-promotion-2026-12-21/PREREG-PROTOCOL.md`, `research/v0.5.2-promotion-2026-12-21/CR-CKRS-2026-12-21-V0.5.2.md`
- **Verification:** 106 passed; official isolated install probe tree match; LKG v0.5.1 rollback passed
- **License:** `PENDING` — All rights reserved until the Owner selects license terms; see `LICENSE-PENDING.md` and `NOTICE.md`.

## Historical v0.5.1 release (2026-12-21)

- **Version:** `0.5.1`
- **Status:** **Owner-authorized formal release — Primary use** (versioned promotion CR; additive patch on v0.5.0)
- **Canonical branch:** `main`
- **Release tag:** `v0.5.1`
- **Rollback LKG:** `v0.5.0` (previous primary; tag/bytes/evidence preserved)
- **Release artifact:** `releases/ckrs-0.5.1-skills-plugin.zip` (223,492 bytes; 52 files; SHA-256 `14762b2a40f74a0ffcf48b1ce737670c6bfa6497ac980464dca57626f6486914`)
- **Final plugin tree SHA-256:** `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`
- **Prereg protocol / CR:** `research/v0.5.1-promotion-2026-12-21/PREREG-PROTOCOL.md`, `research/v0.5.1-promotion-2026-12-21/CR-CKRS-2026-12-21-V0.5.1.md`
- **Verification:** 106 passed; official isolated install probe tree match; LKG v0.5.0 rollback passed
- **License:** `PENDING` — All rights reserved until the Owner selects license terms; see `LICENSE-PENDING.md` and `NOTICE.md`.

## Historical v0.5.0 release (2026-12-19)

- **Version:** `0.5.0`; **Release tag:** `v0.5.0`; **Rollback LKG:** `v0.3.0`; **Release artifact:** `releases/ckrs-0.5.0-skills-plugin.zip`; **Final plugin tree SHA-256:** `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`.

## Owner authorization (2026-12-19, verbatim)

> 你把0.5的zip產出，供用戶對GPT的CKRS外掛程式進行升級；
> 你使用憑證把0.5升格為主用並發布，併入MAIN，連帶把zip和相關測試證據也上推；
> 然後把REPO首頁的README和AGENTS，進行0.5對應的完整重構升級。

## Release decision and evidence honesty

Owner authorization promotes v0.5.0 to primary use and releases it. This is an
**Owner-authorized release decision**, not a claim that the evidence gates for
universal research superiority were met. The evidence verdicts below are
retained without alteration:

- v0.4.1 SUNF-VNMCE isolated A/B: **task-level PASS** (single task × 2
  repeats). Evidence: `research/v0.4.1-outcome-jit-2026.12.18/`.
- v0.5 public-RFC dev pilot: **`COST_FAIL`** (original ≤1.5× wall / ≤2×
  tokens target not met; quality superiority not proven). Evidence:
  `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/`.
- v0.3.0 formal evaluation v2 (`UPGRADE_EFFECTIVE`, 48×2×3):
  **frozen historical evidence** for v0.3.0, not reused as v0.5 acceptance.

**No claim is made that v0.5.0 is globally faster, cheaper, or more capable
than Native research.** v0.6 proposals in `RCA_RESULT_V05.md` are not
implemented in this release.

## Evidence summary

### v0.4.1 isolated SUNF-VNMCE task gate — PASS (task-level scope)

- 2 arms × 2 repeats; two fresh blind judges; prompts differed only by the
  explicit mount / non-mount prefix and named v0.4.1.
- CKRS **122/256** vs Native **113/256**; both judges preferred a CKRS case.
- Wall **1.3027×** (≤1.5×), main tokens **1.4834×** (≤2.0×), aggregate tokens
  **1.5537×** (≤2.0×), critical errors **0 / 0**.
- Scope: SUNF-VNMCE single task only; no broad benchmark claim.
- Report: `research/v0.4.1-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/AB_RESULT.md`.

### v0.5 public-RFC dev pilot (r3) — `COST_FAIL`

- 4 pre-existing formal-v2 dev-split tasks (`S1-02`, `S2-03`, `S3-02`,
  `S4-03`) × 2 arms × 1 repeat = 8 cells; 2 fresh-context blind judges; public
  RFC 6749/7636/9449/9700 corpus only (no HQMCF payload).
- Validity passed: 8/8 valid, exit 0, no seed mutation, CKRS install tree
  match, 0 sandbox infrastructure errors, runtime probe `ok=true`, usage audit
  CKRS command marker 4/4 vs Native 0/4; copied auth files removed.
- Cost failed: wall **1.7285×** (gate ≤1.5×), main tokens **3.0561×**
  (gate ≤2.0×), aggregate tokens **3.1428×** (gate ≤2.0×).
- Quality gates not met: J1 average /32 CKRS **31.75** vs Native **32.0**;
  J2 **31.5** vs **31.75**; task preferences CKRS **4** / Native **4** (both
  judges preferred CKRS on S1-02/S2-03 and Native on S3-02/S4-03); required
  points 17/17 both arms; critical errors 0/0.
- Root cause: CKRS skill produced 20–29 tool calls per task vs Native 4–16,
  accumulating input tokens far beyond budget on short single-source tasks;
  S3/S4 also lacked some cross-RFC alternatives/negative tests present in
  Native answers.
- Protocol manifest was frozen before execution (`protocol-manifest.json`);
  r1 pre-cell driver bug and r2 sandbox provisioning/runtime confound were
  documented in `results/RCA_PRE_R3.md`; r3 is the first and only measured
  iteration. Results/RCA: `results/AB_RESULT.md`, `result.json`,
  `RCA_RESULT_V05.md`.

### v0.3.0 formal evaluation v2 — frozen historical baseline

- Official `research_eval.py compare` verdict: `UPGRADE_EFFECTIVE`; 48 tasks ×
  2 repeats × 3 arms; 3-judge median/majority protocol; 288/288 answers
  citation-valid; comparison digest
  `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d`.
- Evidence: `research/evidence-v2-2026.12.18/`. This directory and its
  receipts are unchanged and are not current v0.5 acceptance.

## Historical v0.5.0 release artifact for GPT (ChatGPT) plugin update

- **Archive:** `releases/ckrs-0.5.0-skills-plugin.zip` (also attached to GitHub
  Release `v0.5.0`)
- **SHA-256:** `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37`
- **Size / files:** 207,502 bytes; 48 files
- **Layout:** `plugin.json` at ZIP root; `skills/<name>/SKILL.md` for
  `research`, `knowledge-search`, `technical-investigation`; `scripts/`,
  `config/`, `dependencies.json`, `README.md`; excludes `tests/`,
  `__pycache__/`, `*.pyc`, `.pytest_cache/`.
- **Manifest:** name `ckrs`, version `0.5.0`, displayName `CKRS`,
  shortDescription `Research & knowledge search` (27 chars), category
  `Developer Tools`.
- **Provenance:** `releases/ckrs-0.5.0-package-manifest.json` (SHA-256
  `7fa97b66ec06c10114258ed205fc601690669abfcb4fa0f15c14adab7d8b8d9e`),
  `releases/ckrs-0.5.0-package-report.json`,
  `releases/ckrs-0.5.0-release-receipt.json`.
- Upload this archive to GPT (ChatGPT) to update the CKRS plugin.

## Product verification

- Product test suite on final release tree: **104 passed** in 130.39s
  (`python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests`);
  log/receipt: `releases/ckrs-0.5.0-pytest.txt`,
  `releases/ckrs-0.5.0-pytest-receipt.json`.
- Package self-check: extracted zip `version` reports `0.5.0`,
  `release_class: formal_release`,
  `foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`, and tree
  digest `6fbabda2...7ce82f` equal to source; official isolated CLI
  `plugin marketplace add` / `plugin add` / `plugin list` succeeded and
  installed tree matched (`releases/ckrs-0.5.0-install-probe.json`).
- LKG rollback: v0.3.0 zip SHA verified and rollback/restore drill passed.
- Repository docs: root `README.md` and `AGENTS.md` refactored for v0.5.0;
  `STATUS.md`, `CLOSEOUT.md`, `HANDOFF.md`, `RESUME.md`, `VERSION.json`,
  `plugin-dist/ckrs/README.md` and CI version assertion (`0.5.0`) updated.

## Historical releases and records

- `v0.3.0` (2026-12-18) was the prior Owner-authorized primary release
  (`UPGRADE_EFFECTIVE` under formal v2); its tag, receipts and
  `research/evidence-v2-2026.12.18/` remain unchanged and serve as rollback
  LKG.
- `v0.2.1` (2026-12-16) and older AMBP r2–r7 artifacts under `bundle/`,
  `packs/`, `snapshots/`, `support/`, `cases/`, `approvals/`, `delivery/` are
  read-only history. They are not reused as v0.5 acceptance.
- Pre-release v0.5 candidate evidence under
  `research/v0.5.0-outcome-closure-2026.12.19/` is preserved as recorded; the
  final release tree differs from candidate tree `cd64938f...` only in
  release metadata (`release_class` / `foundation_level`), plugin README and
  the matching test assertion; research behavior is unchanged and final tree
  passed 104 tests.
