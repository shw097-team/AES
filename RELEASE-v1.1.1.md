# RELEASE-v1.1.1 — AES 全棧審查修補發布（AMBP r19 / 2026-12-26）

- **Product:** AES `1.1.1` (build `r19-20261226`)
- **AMBP:** `2026.12.26-r19-fullstack-audit-remediation` (additive r19 closure; r14/r16/r17/r18 bytes immutable)
- **Release status:** `RELEASED_V1_1_1_AMBP_R19_MAIN_LOCAL_TEST_ENV_ONLY`
- **Release tag:** `v1.1.1`
- **Inner chain:** PA Blueprint Compiler `0.6.1` · PA FDE Stack `0.5.1` · CKRS `0.8.1`
- **Claim ceiling:** `TEST_ENV_ONLY`; `host_authenticity_verified=false`
- **Owner authorization:** `AMBP/r19/OWNER-AUTHORIZATION-2026-12-26.md`,
  `AMBP/r19/governance/OWNER-RELEASE-GRANT-2026-12-26.md`, `evidence/r19/release-grant.json`

## Scope closed

- **Intent fidelity:** PA/AES require verified Owner anchors (not locator-only),
  mandatory modality, verified authority/review for every lossy projection,
  quote-bound PACK01/PACK02 bundle semantics, ledger-bound handoff capsules and
  hard-fail ABAR intent axis; CKRS consumes the real PA ledger schema and labels
  declared-only semantic checks honestly.
- **Full-stack runtime:** doctor resolves the lock-pinned current AMBP bundle and
  installed child runtime; installed-only E2E uses all four official release ZIPs;
  long-path extraction is Windows MAX_PATH safe; PA plugins ship a self-contained
  CLI bootstrap and refreshed canonical unversioned pointer ZIPs.
- **Governance / release:** release gate is fail-closed across grant schema,
  clean git, ZIP/plugin-dist parity, upgrade checksums, delivery manifest,
  closure/CR/acceptance evidence and installed E2E; readback verifier accepts
  only evidence/manifest follow-up commits after the tagged release commit and
  rejects any source/test drift.
- **AMBP r19:** 159 REQ / 238 DAG / 315 AC `PASS_TESTED`, 130 inherited outcomes
  preserved from r16 lineage + 29 active outcomes, dedicated r19 validator,
  31-case negative replay (78 historical r17 replay errors expected), additive
  r19 closure/mirror; 87-case full-scope oracle strengthened to exact pytest
  function nodes for every active acceptance case.
- **Audit closure:** 64 de-duplicated findings (52 baseline lanes + R19-01..03
  late-freeze loop findings + RV-01..09 independent-review remediation findings)
  recorded in the audit run and `AMBP/r19/evidence/R19-GAP-REGISTER.json`.

## Artifacts

- `release/aes-1.1.1-plugin.zip` (SHA-256/bytes in `core/release-pin.json`)
- `gpt-upgrade-2026-12-26-v111/` (AES + CKRS + PA Compiler + PA FDE ZIPs + `SHA256SUMS.txt`)
- `AMBP/r19/` baseline, validators, closure receipt, gap register and mirror pins
- `evidence/r19/` full-scope ledger/binding/review/acceptance, loop audit,
  installed E2E, secret scan, release gate, remote readback and review evidence
- `DELIVERY-MANIFEST.json`

## Verification

- AES full suite green (`v1/tests` + `tests`; 554 passed / 3 skipped in final log)
- CKRS full suite `153 passed`; PA full suite passed with Windows sandbox ACL
  regression runs isolated through a restricted-ACL temp directory
- r19 validator PASS; r17 historical replay 78 expected errors; 31 mutants rejected
- r19 full-scope 87/87 exact-function-node cases PASS; loop audit `STRUCTURAL_PASS_ONLY`
- Installed-only E2E `ok=true`, no loaded module path escape; secret scan findings `[]`
- Independent r19 FSAR review is sealed separately after the freeze; only
  `evidence/r19/full-scope/fsar-review.json` with zero blocking may close the release

## Upgrade / rollback

- Historical r14/r16/r17/r18 bytes, tags, ZIPs and sealed evidence remain untouched.
- Deploy additive `release/aes-1.1.1-plugin.zip` or the upgrade bundle; rollback
  target remains the prior local LKG release (see `evidence/r18/delivery/lkg.json`
  and the upgrade bundle README).
- Claim boundaries remain `TEST_ENV_ONLY` / `host_authenticity_verified=false`;
  no J5/host signature, external formal qualification or license decision is claimed.
