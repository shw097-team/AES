# AES v0.9.0 Plugin Package

AES — Agentic Engineering Stack — thin native-first orchestration control plane for the PA-ASES × CKRS toolchain.

## Package layout

- `plugin.json` — Agent Plugins 1.0 portable manifest
- `.codex-plugin/plugin.json` — Codex compatibility overlay
- `skills/aes-workflow/SKILL.md` — bundled workflow skill
- `scripts/aes_cli.py` — self-contained stdlib CLI wrapper
- `runtime/` — AES Python runtime, vNext/code profiles, contracts, AMBP bundle and acceptance map

## Codex local use

Install this directory as a local plugin or unzip `aes-0.9.0-plugin.zip` and point the local marketplace at the unzipped `aes/` directory. Verify:

```powershell
python -B .\scripts\aes_cli.py version
python -B .\scripts\aes_cli.py doctor --root .\runtime
```

## GPT private plugin

Upload `aes-0.9.0-plugin.zip` as a skills-only plugin archive for private account/workspace creation. The archive contains one enclosing `aes/` directory and no marketplace wrapper.

All local evidence remains `TEST_ENV_ONLY` and `host_authenticity_verified=false`; release/promotion status is governed by the repository release record and Owner authorization.

## AMBP r9 (FSC-2026.12.21-r1)

Adds DOP purpose governance, RCC closure projection (`aes closure`), TRC tool realization (`aes tools`), JIT capability routing (`aes capability`), EDL Tier B dogfood (`scripts/edl_dogfood.py`) and closure preflight; no fourth runtime.

## AMBP r10 (AES 0.9.0)

Ships real toolchain qualification (OpenSpec 2.4.1, mise 2026.12.14, REA 7.2.0, zizmor 1.33.1, Node 24.24.0), `aes loop audit|status` integrated loop gate, closure strict identity, canonical DAG parsing, JIT per-task routing decisions, real-defect EDL evidence and helper scripts under `scripts/`; no fourth runtime.
