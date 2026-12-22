# AES 0.11.0 — GPT 平台外掛升級包（AMBP 2026.12.22-r12）

此資料夾提供 GPT／ChatGPT 平台「私人建立／更新外掛 → 上傳 ZIP」所需的 AES 升級新版外掛 ZIP。

- AES `0.11.0`（AMBP `2026.12.22-r12`）；本包只含 AES 外掛改版，其餘綁定（AES-CKRS `0.7.0`、PA-ASES Blueprint Compiler `0.5.0`、PA-ASES FDE Stack `0.4.0`）沿用既有版本資料，不在本包重複發佈。
- 驗收與遠端交付狀態以 repo 的 `evidence/r12/` 收據為準；本包身份以下表 bytes／SHA-256 為準。

## ZIP 清單

| 組件 | 檔案 | 版本 | Bytes | SHA-256 |
|---|---|---|---:|---|
| AES | `aes-0.11.0-plugin.zip` | `0.11.0`（AMBP `2026.12.22-r12`） | 392118 | `abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee` |
| 全棧整包 | `aes-fullstack-0.11.0-gpt-upgrade.zip` | `0.11.0` | 見 SHA256SUMS.txt | 見 SHA256SUMS.txt |

`aes-0.11.0-plugin.zip` 內容：archive root 為 `aes/`，含 `plugin.json`、`.codex-plugin/plugin.json`、`skills/aes-workflow/SKILL.md`、runtime（`src/aes/*.py`、`core/*`、`AMBP/sources.json`／`acceptance`／`bundle`／`full_scope`／`r10..r12` 等）與 helper scripts；83 files。

## GPT 平台升級步驟

1. 開啟 GPT／ChatGPT 私人外掛（skills／plugin）建立或更新入口。
2. 上傳 `aes-0.11.0-plugin.zip` → 外掛名稱 `aes`，版本 `0.11.0`，skill `aes-workflow`。
3. 若平台保留舊版，先停用／移除舊 AES 外掛再更新，避免新舊 skill 並存；不要手改宿主 plugin cache。
4. 於新對話確認外掛版本與 skills 清單。

## 本地唯讀驗證

```powershell
# 解壓 aes-0.11.0-plugin.zip（root 為 aes/）後
python -B .\aes\scripts\aes_cli.py version
# 期望：version 0.11.0 / AMBP 2026.12.22-r12
python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
```

## 版本與內容摘要（AES 0.11.0 / AMBP r12）

- FSOC v2：106 committed outcomes（14 active REQUIRED + 92 inherited）、106 REQ／119 DAG／177 AC、Oracle Lock 22 cases（AC-AES-156..177）。
- 外部 detached trust anchor（`root_mode=snapshot|repo`）＋完整 TCB／release／ledger／raw／evidence／snapshot pins；strict pytest summary pin（任何 failed/error summary 皆拒）；snapshot rows/coverage 與 pycache/symlink 檢查；`loop_audit` 重算 subject digest；`full_scope_evidence` 信任註冊。
- EDL Tier B D5/D6 `IMPROVED`（same_oracle=true）；TRC 8/8 `QUALIFIED_ACTIVE_CONSUMED`；JIT 14 能力 per-task 路由；secret scan 0 findings。
- 本地驗證結果（pytest／loop audit／secret scan／install probe）以 repo `evidence/r12/` 的實際收據為準。
- 邊界：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。

## 邊界

- 本地證據不代表宿主簽章、J5 或 formal qualification。
- 作品授權選擇、外部獨立評測、J5／宿主簽章為非阻斷可選（不影響全功能、不提醒）。
- GPT 平台與宿主外掛實際載入狀態由平台端確認；歷史 0.9.0 套件 `gpt-upgrade-2026-12-21-v090/` 保留不改寫。
