# CKRS v0.5.2 — Release Notes (2026-12-21)

- **Version**: `0.5.2` (formal release; Owner-authorized versioned promotion)
- **Release class**: `formal_release`
- **Foundation level**: `PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`
- **Canonical branch / tag**: `main` / `v0.5.2` (remotes: `aes-series/aes-ckrs/main` / `aes-ckrs/v0.5.2`)
- **Rollback LKG**: `v0.5.1` (previous formal primary; tag/bytes/evidence preserved)

## Contents

- Additive metadata/packaging patch on v0.5.1: corrects `VERSION.json`
  `toolchain.blueprint_compiler` drift to `0.3.5` and aligns plugin identity
  to `0.5.2` for a coherent versioned release.
- Research runtime semantics, contract family `ckrs-v0.5.0`, three skills and
  QMD/evidence/JIT behavior are unchanged.
- Deprecated v0.6.1/v0.6.2 remain `DEPRECATED_COUNTEREXAMPLE`.

## Release artifact

- `releases/ckrs-0.5.2-skills-plugin.zip`
- Size: 224,596 bytes; 52 files
- SHA-256: `97cd70ca434caba1dfa214436f186f9b0a0fafa9d2a9d4f1e08231daf5a68cec`
- Plugin tree SHA-256: `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`
- Package manifest: `releases/ckrs-0.5.2-package-manifest.json`
- Package report: `releases/ckrs-0.5.2-package-report.json`
- Release receipt: `releases/ckrs-0.5.2-release-receipt.json`

## Verification

- Full regression: **106 passed, 0 failed**
  (`releases/ckrs-0.5.2-pytest.txt`, receipt `releases/ckrs-0.5.2-pytest-receipt.json`).
- Official isolated install probe: version `0.5.2`, installed tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc` matches source.
- LKG rollback drill: `v0.5.1` ZIP installed in isolated home, tree
  `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`; restore back to `v0.5.2` passed.

## Evidence boundary

- v0.5 public-RFC pilot remains `COST_FAIL`; v0.4.1 SUNF task-gate PASS is
  single-task scoped; v0.3.0 evaluation v2 is frozen historical evidence.
- No quality/cost/speed superiority claim is made for v0.5.2.
- License remains `PENDING` / All rights reserved (`LICENSE-PENDING.md`, `NOTICE.md`).
- PA-ASES `PRODUCT_HOLD` / J5 pending and external holds unchanged.
