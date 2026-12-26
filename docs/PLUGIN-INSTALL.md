# AES v1.1.2 Plugin Install

## Artifact

`release/aes-1.1.2-plugin.zip` contains one enclosing `aes/` directory with:

- `plugin.json` — Agent Plugins 1.0 portable manifest (`name=aes`, `version=1.1.2`)
- `.codex-plugin/plugin.json` — Codex compatibility overlay
- `skills/aes-workflow/SKILL.md` — workflow skill
- `scripts/aes_cli.py` — self-contained CLI wrapper
- `runtime/` — AES runtime, profiles, contracts, AMBP bundle and acceptance map

## Codex local install

1. Unzip `release/aes-1.1.2-plugin.zip`; keep the `aes/` folder.
2. Point the local plugin marketplace at the unzipped `aes/` folder (or copy it into the configured local plugin directory).
3. Verify from the unzipped folder:

```powershell
python -B .\aes\scripts\aes_cli.py version
python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
```

Expected: version `1.1.2`, profile `aes-joint`, doctor `ok=true`, current AMBP
`AMBP/r20` (`2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`).

## GPT private plugin

1. Open the private/workspace plugin creation flow.
2. Upload `release/aes-1.1.2-plugin.zip` as the plugin archive.
3. After creation, confirm plugin `aes` version `1.1.2` and skill `aes-workflow` are present, then install it into the private/workspace account.

All local receipts remain `TEST_ENV_ONLY` and `host_authenticity_verified=false`;
this is an Owner-authorized local-test-environment release under AMBP r20, not
PA-ASES J5, host signature or formal external qualification.
