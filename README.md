# AES — Agentic Engineering Stack（v0.7.0）

**AES = PA-ASES × CKRS 的 thin execution control plane**：三個既有 Plugin（Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`）＋單一 active `aes-joint` profile family＋`aes` CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/子代理研究能力。

## 現行狀態

- Product：`0.7.0`；AMBP：`2026.12.21-r8`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- Package release：`MAIN_PRIMARY_RELEASED_V0_7_0`；tag `v0.7.0`
- Runtime：`V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 全部 runtime 已實作並本地測試
- CKRS：`0.6.0`；plugin tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`
- 可選待辦（不阻斷）：作品授權維持現狀、外部獨立評測、J5／宿主簽章；ruleset 不變
- CEE 固定 `DESCRIPTIVE_ONLY`；撤回之相對優勢 claim 不恢復

## 主要能力

- AES control plane：RoundGuard、plan_registry、orchestrator/grant/lease、delegation/worktree、host raw、research handoff。
- PA Blueprint Compiler：`blueprint-compile`、`owner-intent-reconstruct`（OIRP runtime）、`comparative-evaluation`（DESCRIPTIVE_ONLY）。
- PA FDE Stack：`fde-execute/assure/deliver`、`fde-sbb`（SBB runtime）、`fde-rca`（RCA Specialist runtime）。
- CKRS：research、knowledge-search、technical-investigation、AIKD runtime、strict evidence/handoff、tree pin。

## 安裝

- Codex 本地 plugin：安裝 `plugin-dist/aes` 或解壓 `release/aes-0.7.0-plugin.zip`。
- GPT 私人 plugin：上傳 `release/aes-0.7.0-plugin.zip`；archive root 為 `aes/`，含 `plugin.json`、`.codex-plugin/plugin.json`、`skills/aes-workflow/SKILL.md`、self-contained `runtime/` 與 `scripts/aes_cli.py`。
- PA/CKRS plugin 版本與 ZIP 見 `RESEARCH` 證據與各 repo `releases/`／`plugin-dist/`。

## 快速驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\dogfood_p8.py --out evidence\r8\dogfood
python -B scripts\secret_scan.py
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

## 證據與文件

- AMBP：`AMBP/`（`GOAL.md`、`MASTER-BLUEPRINT.md`、`blueprint/01..04`、`acceptance/cases.tsv`、`bundle/`）
- 本輪證據：`evidence/r8/`（pytest、dogfood、manifest、release receipt）
- 歷史證據：`evidence/vnext/`、`evidence/loop/`、`evidence/release-v0.6.1/` 等保留不改寫。
- 舊版本 tags／ZIP bytes（v0.5.0、v0.6.0、v0.6.1）保留。
