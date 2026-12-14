# 宿主、工具鏈與載入證據

版本：`2026.12.14-r1`｜範圍：本次編制（compile-only），不代表 CKRS 產品 Runtime。

## 1. 實際讀回

| 項目 | 實際值 | 來源 |
|---|---|---|
| Codex CLI | `codex-cli 0.164.0` | `codex --version` |
| Blueprint Compiler plugin | `pa-ases-blueprint-compiler@pa-ases-local` 0.3.4，`installed, enabled` | `codex plugin list` |
| Plugin 來源 | `...\r312-loopfix\plugin-dist\pa-ases-blueprint-compiler` | 同左 |
| Skill 載入 | 本 session 可用技能清單含 `blueprint-compile`，入口技能 `pa-ases-blueprint-compiler` | 宿主技能目錄 |
| PA-ASES CLI | `pa-ases 0.1.0`，`python -m pa_ases` | `PYTHONPATH=<PA-ASES_PRIVATE>\src` |
| OpenSpec | `2.0.0`（schema `spec-driven`） | `openspec --version` |
| Git | `2.53.0.windows.1` | `git --version` |
| Python | `3.11.9` | `python --version` |
| Node／npm | `v24.19.0`／`11.17.0` | `node --version`／`npm --version` |
| `gh` CLI | 未安裝 | `where gh` 無結果 |

原始輸出：`evidence/tool-baseline.json`、`evidence/codex-plugin-list.txt`、`evidence/git-version.txt`。

## 2. 本次使用的原生路徑

```powershell
$env:PYTHONPATH = "<PA-ASES_PRIVATE>\src"
python -m pa_ases --version
openspec validate build-ckrs --strict
python -m pa_ases compile --sources sources\sources.json --out bundle
python -m pa_ases bundle-info --bundle bundle
python -m pa_ases import --bundle bundle --root candidate-root --candidate
```

不修改 PA-ASES cache／安裝、不改 plugin-dist、不手寫 digest。Bundle 由 native compiler 產生，
digest 由 `support/verify_ambp.py` 獨立重算。

## 3. 隔離與權限

- Main 是唯一 canonical writer；研究子代理只回傳候選文字，不寫正式規格、不接觸憑證、不推送。
- 候選 import 到 `CKRS_AMBP/candidate-root`，`current.json` 標 `formal: false`；不是產品 activation。
- GitHub 憑證僅在短生命週期 PowerShell 子程序內以 `GH_TOKEN`／askpass 使用；不進 argv、URL、log 或工件。
- 公開 Repo 採 allowlist stage＋staged diff＋secret scan；禁止 `git add .`。

## 4. 已知限制

- `gh` 未安裝：Repo 建立／推送以受控 REST 呼叫與 Git askpass 完成；若權限不足則公開交付 HOLD，不隱瞞。
- 宿主背景／長程能力未驗（CR09）；本 Mission 只做同步編制。
- 本次不執行 CKRS 產品案例 G05–G08；Bundle 是編制候選，不是產品合格證。
