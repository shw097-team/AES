# AES v0.5.0 Plugin Install

## Artifact

`release/aes-0.5.0-plugin.zip` contains one enclosing `aes/` directory with:

- `plugin.json` — Agent Plugins 1.0 portable manifest (`name=aes`, `version=0.5.0`)
- `.codex-plugin/plugin.json` — Codex compatibility overlay
- `skills/aes-workflow/SKILL.md` — workflow skill
- `scripts/aes_cli.py` — self-contained CLI wrapper
- `runtime/` — AES runtime, profiles, contracts, AMBP bundle and acceptance map

## Codex local install

1. Unzip `release/aes-0.5.0-plugin.zip`; keep the `aes/` folder.
2. Point the local plugin marketplace at the unzipped `aes/` folder (or copy it into the configured local plugin directory).
3. Verify from the unzipped folder:

```powershell
python -B .\aes\scripts\aes_cli.py version
python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
```

Expected: version `0.5.0`, profile `aes-joint`, doctor `ok=true`, bundle revision `2026.12.20-r6`.

## GPT private plugin

1. Open the private/workspace plugin creation flow.
2. Upload `release/aes-0.5.0-plugin.zip` as a skills-only plugin archive.
3. After creation, confirm plugin `aes` version `0.5.0` and skill `aes-workflow` are present, then install it into the private/workspace account.

All local receipts remain `TEST_ENV_ONLY` and `host_authenticity_verified=false`; this is an AES package release under Owner v07/CR-AES-021, not PA-ASES J5 or CKRS qualification.
