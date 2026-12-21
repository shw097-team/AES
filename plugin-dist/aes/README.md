# AES v0.6.1 Plugin Package

AES — Agentic Engineering Stack — thin native-first orchestration control plane for the PA-ASES × CKRS toolchain.

## Package layout

- `plugin.json` — Agent Plugins 1.0 portable manifest
- `.codex-plugin/plugin.json` — Codex compatibility overlay
- `skills/aes-workflow/SKILL.md` — bundled workflow skill
- `scripts/aes_cli.py` — self-contained stdlib CLI wrapper
- `runtime/` — AES Python runtime, vNext/code profiles, contracts, AMBP bundle and acceptance map

## Codex local use

Install this directory as a local plugin or unzip `aes-0.6.1-plugin.zip` and point the local marketplace at the unzipped `aes/` directory. Verify:

```powershell
python -B .\scripts\aes_cli.py version
python -B .\scripts\aes_cli.py doctor --root .\runtime
```

## GPT private plugin

Upload `aes-0.6.1-plugin.zip` as a skills-only plugin archive for private account/workspace creation. The archive contains one enclosing `aes/` directory and no marketplace wrapper.

All local evidence remains `TEST_ENV_ONLY` and `host_authenticity_verified=false`; release/promotion status is governed by the repository release record and Owner authorization.
