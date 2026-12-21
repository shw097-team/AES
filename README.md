# AES — Agentic Engineering Stack（v0.9.0）

**AES = PA-ASES × CKRS 的 thin execution control plane**：三個既有 Plugin（Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`）＋單一 active `aes-joint` profile family＋`aes` CLI。AES 不新增第四個 Plugin、不建 scheduler、不重作原生 Goal/Plan/子代理研究能力。

## 現行狀態

- Product：`0.9.0`；AMBP：`2026.12.21-r10`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- Package release：`MAIN_PRIMARY_RELEASED_V0_9_0`；tag `v0.9.0`
- Runtime：`V090_FULLSTACK_R10_IMPLEMENTED_LOCAL_TESTED`
- 工具鏈（QUALIFIED_ACTIVE）：OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest、Git；收據 `core/toolchains/r10-toolchain.json`
- CKRS：`0.6.0`；plugin tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`
- 非阻斷可選待辦（不影響全功能、不提醒）：作品授權選擇、外部獨立評測、J5/宿主簽章；ruleset 不變
- CEE 固定 `DESCRIPTIVE_ONLY`；撤回之相對優勢 claim 不恢復

## 主要能力

- **r10 全棧落地**：`aes loop audit|status` 整合 DOP/RCC/TRC/JIT/EDL；`src/aes/loop_audit.py`。
- **TRC 真實資格化**：`tool_realization.execute_qualification_command` / `build_qualification_receipt` 真實執行工具命令、擷取 executable/output sha256 與版本 pin；`scripts/qualify_toolchain_r10.py`；`core/toolchains/r10-toolchain.json`。
- **RCC strict identity**：`closure.contract_digest` + `plan_revision` + exact-case/dependency 嚴格檢查（D1 已修）。
- **canonical DAG**：`aes tools project --dag AMBP/sources.json` 正確解析 dag list 與逗號/分號依賴（D2 已修）。
- **JIT 能力路由**：14 能力（CKRS 6、PA-ASES 7、AES 1）逐 task 全量考慮；`evidence/r10/capability-routing-decisions.json`。
- **EDL real-defect Tier B**：baseline `98adb7e` 的真實缺陷 D1/D2 紅→修補→同 oracle 綠；`evidence/r10/dogfood/edl-r10-report.json`。
- **結構預檢**：`scripts/closure_preflight.py` 支援 canonical `AES_RCC_CLOSURE_CONTRACT` ledger 驗證。
- AES control plane：RoundGuard、plan_registry、orchestrator/grant/lease、delegation/worktree、host raw、research handoff。
- PA Blueprint Compiler / FDE Stack / CKRS：沿用既有能力（blueprint-compile、OIRP、CEE DESCRIPTIVE_ONLY、SBB、RCA、Execute/Assure/Deliver、AIKD、strict handoff、tree pin）。

## 安裝

- Codex 本地 plugin：安裝 `plugin-dist/aes` 或解壓 `release/aes-0.9.0-plugin.zip`（55 files，279,990 bytes）。
- archive root 為 `aes/`，含 `plugin.json`、`.codex-plugin/plugin.json`、`skills/aes-workflow/SKILL.md`、self-contained `runtime/`（含 `core/toolchains/r10-toolchain.json`、`AMBP/sources.json`、`AMBP/r10/`）與 `scripts/`（`aes_cli.py`、`closure_preflight.py`、`edl_dogfood.py`、`edl_r10_report.py`、`qualify_toolchain_r10.py`）。

## 快速驗證

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes loop audit --out evidence\r10\loop-audit.json
python -B -m aes loop status
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\secret_scan.py --out evidence\r10\secret-scan.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

## 證據與文件

- AMBP：`AMBP/`（`GOAL.md`、`MASTER-BLUEPRINT.md`、`blueprint/01..04`、`acceptance/cases.tsv`、`bundle/`、`r10/`）
- 本輪證據：`evidence/r10/`（toolchain probes、EDL red/after raw＋report、loop audit、pytest raw、secret scan、install probe、release receipt、self-check）
- 歷史 r9/r8 artifacts 與 v0.5.0/v0.6.0/v0.6.1/v0.7.0/v0.8.0 ZIP bytes 保留不改寫。
