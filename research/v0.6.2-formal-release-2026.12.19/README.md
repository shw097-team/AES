# CKRS v0.6.2 Formal Release Evidence (2026-12-19)

Status: **FORMAL_RELEASED / PRIMARY / CLOSED** (Owner-authorized 2026-12-19)

## Release identity

- Version: `0.6.2`
- Release class / foundation: `formal_release` /
  `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`
- Canonical branch / tag: `main` / `v0.6.2`
- Rollback LKG: `v0.6.1`; older historical LKG: `v0.5.0`
- Plugin tree SHA-256:
  `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`
- Plugin manifest SHA-256:
  `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`

## Artifacts and verification

- GPT update archive: `releases/ckrs-0.6.2-skills-plugin.zip`
  - SHA-256: `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e`
  - 240,479 bytes; 50 files; source/extracted tree match true
- Package manifest: `releases/ckrs-0.6.2-package-manifest.json`
  (SHA-256 `eca6a2a94634a4f6a4b87d021b4bd3a353a2d7dc612fad182e1837c3284b7e26`)
- Package report: `releases/ckrs-0.6.2-package-report.json`
  (SHA-256 `52d956f4f3084e73f561e9676f0e918eafcafb5abbc09f89367c12e571dd4e3e`)
- Release notes: `releases/ckrs-0.6.2-release-notes.md`
  (SHA-256 `549be10203aa4dcf318386c0192af91f37ce532e7e8ce2b6706cbdb0a2a252ec`)
- Release receipt: `releases/ckrs-0.6.2-release-receipt.json`
- Regression: **141 passed in 352.91 s**
  (`releases/ckrs-0.6.2-pytest.txt` / `pytest-receipt.json`)
- Protocol tests: **6 passed in 0.24 s** (`pytest-protocol.txt`)
- Official isolated CLI install probe: pass, installed version `0.6.2`,
  installed tree = source tree (`releases/ckrs-0.6.2-install-probe.json`).
- LKG rollback drill: extracted `v0.6.1` zip, switched active, readback
  `0.6.1`, restored `0.6.2`; passed (`package-report.json`).
- GitHub Release: `v0.6.2` (release id `489169094`) —
  https://github.com/shw097-team/CKRS/releases/tag/v0.6.2 ; asset
  `ckrs-0.6.2-skills-plugin.zip` id `906374566`, downloaded SHA-256/size
  verified (`releases/ckrs-0.6.2-github-publication.json`).
- Push readback: `main` release commit
  `462430d102de16cd1850904afe40b175f911ec6a`; annotated tag object
  `dfcdd130c3af7acc032ee6f6c66e819cde15bf53`
  (`releases/ckrs-0.6.2-push-readback.json`).

## Evidence honesty

- Pre-release review/preflight/held-out evidence remains frozen under
  `research/v0.6.2-promotion-readiness-2026.12.19/`.
- The pre-registered held-out three-arm verdict is **`INVALID`**; no quality,
  superiority or 2–4× cost claim is made. See
  `research/v0.6.2-promotion-readiness-2026.12.19/heldout/RESULT_INTERPRETATION.md`.
- Local receipts are `TEST_ENV_ONLY` structural evidence; host authenticity is
  not cryptographically verified.
- Published prior tags and frozen historical evidence were not rewritten.
