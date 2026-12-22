# AES 全棧 2026-12-21 v0.9.0 — GPT 平台外掛升級包（AMBP 2026.12.21-r10）

此資料夾提供 GPT／ChatGPT 平台「私人建立／更新外掛 → 上傳 ZIP」所需的四個升級新版外掛 ZIP，以及一個可下載保存的整包 archive。

所有版本均已推送至 `https://github.com/shw097-team/AES` 的 MAIN 與 tag `v0.9.0`／GitHub Release；AES-CKRS `0.6.0` 與 PA-ASES plugins `0.4.0`／`0.2.0` 沿用既有版本（本輪未改動其位元組）。

## ZIP 清單

| 組件 | 檔案 | 版本 | Bytes | SHA-256 | 用途 |
|---|---|---|---:|---|---|
| AES | `aes-0.9.0-plugin.zip` | `0.9.0`（AMBP `2026.12.21-r10`） | 279990 | `d60acf598c1bc6d482d3b679ab0f3a84a6168dc478a643eb5e8830c09252b224` | GPT 私人外掛上傳（archive root 為 `aes/`，含 runtime、bundle、acceptance、r10/toolchain、helper scripts、skill） |
| AES-CKRS | `ckrs-0.6.0-skills-plugin.zip` | `0.6.0`（tree `6ec12a4d…`） | 255955 | `47cdbbcc9ab1209690413b49c67e9b317f78e7ed163964ea66909ff475051cce` | GPT 私人外掛上傳（plugin.json 在 ZIP 根；research／knowledge-search／technical-investigation／AIKD／strict handoff） |
| PA-ASES Blueprint Compiler | `pa-ases-blueprint-compiler-0.4.0.zip` | `0.4.0` | 8092 | `65202dec010823a94029866d77299469b9fac894e7e0c6a5afbb2b072c3d2c02` | GPT 私人外掛上傳（skills-only：blueprint-compile、owner-intent-reconstruct、comparative-evaluation） |
| PA-ASES FDE Stack | `pa-ases-fde-stack-0.2.0.zip` | `0.2.0` | 10290 | `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4` | GPT 私人外掛上傳（skills-only：fde-execute、fde-assure、fde-deliver、fde-sbb、fde-rca） |
| 全棧整包 | `aes-fullstack-0.9.0-gpt-upgrade.zip` | `0.9.0` | 見 SHA256SUMS.txt | `見 SHA256SUMS.txt` | 將四個外掛 ZIP＋README＋SHA256SUMS 一次保存／交付 |

## GPT 平台升級步驟

1. 開啟 GPT／ChatGPT 私人外掛（skills／plugin）建立或更新入口。
2. 依序上傳四個外掛 ZIP，建立或更新外掛：
   - `aes-0.9.0-plugin.zip` → 外掛名稱 `aes`，版本 `0.9.0`，skill `aes-workflow`
   - `ckrs-0.6.0-skills-plugin.zip` → 外掛名稱 `ckrs`，版本 `0.6.0`，skills `research`、`knowledge-search`、`technical-investigation`
   - `pa-ases-blueprint-compiler-0.4.0.zip` → 外掛名稱 `pa-ases-blueprint-compiler`，版本 `0.4.0`，skills `blueprint-compile`、`owner-intent-reconstruct`、`comparative-evaluation`
   - `pa-ases-fde-stack-0.2.0.zip` → 外掛名稱 `pa-ases-fde-stack`，版本 `0.2.0`，skills `fde-execute`、`fde-assure`、`fde-deliver`、`fde-sbb`、`fde-rca`
3. 若平台保留舊版，先停用／移除舊外掛再更新，避免新舊 skill 並存；不要手改宿主 plugin cache。
4. 於新對話確認外掛版本與 skills 清單，然後執行下列本地唯讀驗證。

## 本地唯讀驗證

```powershell
# AES 解壓後（root 為 aes/）
python -B .\aes\scripts\aes_cli.py version
# 期望：version 0.9.0 / AMBP 2026.12.21-r10
python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime

# AES r10 全棧 LOOP 稽核（repo 內或解壓後依可用路徑）
python -B -m aes loop status

# CKRS（plugin.json 在 ZIP 根）
python -B .\scripts\ckrs.py version
# 期望：version 0.6.0 / tree 6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1
```

## 版本與內容摘要

- **AES 0.9.0（AMBP 2026.12.21-r10）**：
  - 工具鏈真實安裝＋TRC 鑑定：OpenSpec `2.4.1`、mise `2026.12.14`、REA `7.2.0`、zizmor `1.33.1`、Node `24.24.0`、Python `3.11.9`、pytest、Git，全部 QUALIFIED_ACTIVE（`core/toolchains/r10-toolchain.json`）。
  - `aes loop audit|status` 整合 DOP／RCC／TRC／JIT／EDL；closure strict identity（D1）與 canonical DAG 解析（D2）真實缺陷修補；EDL Tier B `IMPROVED`、`same_oracle=true`、`repaired_defects=2`。
  - JIT 14 能力 per-task routing（CKRS 6、PA-ASES 7、AES 1）；`evidence/r10/` 全套證據。
  - 全量測試：AES **213 passed, 2 skipped**；PA **750 passed, 1 skipped**；CKRS plugin-dist **45 passed**；secret scan 0；install probe ok；GitHub Actions validate success。
- **AES-CKRS 0.6.0**：`aikd-preview`／`aikd-evaluate`／`aikd-replacement-check`、evidence-verify 加嚴、strict_guard 接入 handoff exporter、tree-pin 對帳。
- **PA-ASES Blueprint Compiler 0.4.0**：OIRP strict role projection、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI。
- **PA-ASES FDE Stack 0.2.0**：SBB 四狀態機／per-tool gates／不自動安裝；RCA Specialist R0–R3／八責任／`rca_investigator.toml`；strict gate／assure／deliver 加嚴。

## 已推送位置

- Repo：`https://github.com/shw097-team/AES`
- AES main：tag `v0.9.0`；Release：https://github.com/shw097-team/AES/releases/tag/v0.9.0
- AES-CKRS：`aes-series/aes-ckrs/main`（commit `1323841667cacc78aa30caf397e5c3415c32b1af`；tag `aes-ckrs/v0.6.0`）
- AES-PA-ASES：`aes-series/aes-pa-ases/main`（commit `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`）

## 邊界

- 本地證據為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不代表宿主簽章、J5 或 formal qualification。
- 作品授權選擇、外部獨立評測、J5／宿主簽章為非阻斷可選（不影響全功能、不提醒）。
- CEE 固定 `DESCRIPTIVE_ONLY`；GPT 平台與宿主外掛實際載入狀態由平台端確認。
