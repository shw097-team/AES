# AES v0.5.0 — HANDOFF

## 1. Current state

- **AES v0.5.0 is RELEASED MAIN PRIMARY**: `MAIN_PRIMARY_RELEASED_V0_5_0`, tag `v0.5.0`, release commit `fcff6fd2fec0ae2b9625133dd9c8c408d26da652`, release URL https://github.com/shw097-team/AES/releases/tag/v0.5.0.
- Owner authorization: `AMBP/OWNER-AUTHORIZATION-2026-12-20-v07.md`; change record CR-AES-021.
- Runtime: R2-P0..R2-P7 local structural implementation/tests (`TEST_ENV_ONLY`); R2-P7-PG Owner promotion recorded; R2-P8 still `PLANNED`.
- Plugin package: `plugin-dist/aes/`; release zip `release/aes-0.5.0-plugin.zip`; full zip and wheel in `upgrade-2026.12.20-release-v05/` and GitHub Release.
- Upstream repos `PA-ASES` and `CKRS` are frozen; all future updates go to `shw097-team/AES` and AES series refs.

## 2. Read first in a new session

1. `AGENTS.md` → `README.md` → `RELEASE-v0.5.0.md`
2. `AMBP/OWNER-AUTHORIZATION-2026-12-20-v07.md` → `AMBP/GOAL.md` → `AMBP/governance/CR-REGISTER.md`
3. `core/AES.lock.json` → `core/profiles/aes-joint.json`
4. `docs/PLUGIN-INSTALL.md`, `docs/REPO-FREEZE-POLICY.md`, `docs/EVIDENCE-MAP.md`
5. `CLOSEOUT.md` and workspace `C:\Projects\Agent_Workspace\AES_Workspace\README.md` + `CLEANUP-MANIFEST.json`

## 3. Verification commands

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
python -B .\plugin-dist\aes\scripts\aes_cli.py version
```

## 4. Release artifacts and installation

- Codex local: unzip `release/aes-0.5.0-plugin.zip` to `aes/`, point local plugin marketplace at the folder (or use local plugin install), then run `python -B aes\scripts\aes_cli.py version` and `doctor --root aes\runtime`.
- GPT private: upload `aes-0.5.0-plugin.zip` as a skills-only private plugin archive; verify `aes` `0.5.0` and `aes-workflow` skill.
- Release asset hashes and local paths: workspace `upgrade-2026.12.20-release-v05/RELEASE-ARTIFACTS.json`.

## 5. Remaining work / next-session queue

1. R2-P8 optional method capabilities and CI hardening — separate CR, currently PLANNED; do not silently implement under v0.5.0.
2. Host-attested Native Goal/Plan E2E and host-owned raw source/trust root beyond local `AES_HOST_RAW_ROOT` — requires owner-approved host hook/CR; keep `TEST_ENV_ONLY` claims.
3. PA-ASES J5 / `PRODUCT_HOLD`, CKRS/AES license and any external qualification remain with their original authority; AES release does not change them.
4. Future CKRS/PA-ASES upgrades must be made in AES/AES series (upstream repos frozen); do not reopen upstream CKRS/PA-ASES repos.
5. If modifying release artifacts later, rebuild `DELIVERY-MANIFEST.json`, refresh release evidence, update tag/release deliberately and preserve prior evidence.

## 6. Boundaries and rollback

- `host_authenticity_verified=false`; `TEST_ENV_ONLY`; CEE `DESCRIPTIVE_ONLY`; no claim of host attestation, PA J5, CKRS qualification or R2-P8 completion.
- Rollback: previous main `2169618fc16c82fa0317e877ffe8a1c564b63f76` or v0.4 baseline `009bf89be447af50240e22fbbbff6a9341a5a9f1`; remove/replace local plugin install; preserve git history/evidence and baseline tags.
