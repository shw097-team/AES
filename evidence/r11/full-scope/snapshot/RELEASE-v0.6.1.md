# AES v0.6.1 Release Notes — MAIN_PRIMARY_RELEASED

- **Product**: AES — Agentic Engineering Stack
- **Version**: `0.6.1`
- **AMBP revision**: `2026.12.21-r7`（主用＋可執行施工；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- **Release status**: `MAIN_PRIMARY_RELEASED_V0_6_1`
- **Release tag**: `v0.6.1`
- **Repository**: `https://github.com/shw097-team/AES` (`main`)
- **Previous release / rollback LKG**: `v0.6.0`（tag／ZIP bytes 保留）

## 主要內容

- Owner 2026-12-21 新授權版本化 promotion（`AMBP/OWNER-AUTHORIZATION-2026-12-21-r9.md`、`CR-AES-024`）。
- AES `0.6.0` → `0.6.1`：納入 CEE 退役 claim 寫入邊界硬化
  （`synergy` 與非法 `claim_scope` 於 prereg/trial 寫入時 fail-closed，輸出仍固定
  `DESCRIPTIVE_ONLY`），以及本輪 full-stack-loop 研究／重現／回歸證據。
- 配套版本：AES-CKRS `0.5.1` → **`0.5.2`**（metadata/packaging additive patch；
  plugin tree `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc`）；
  AES-PA-ASES test-only main promotion（plugin 仍 `pa-ases-blueprint-compiler 0.3.5`／
  `pa-ases-fde-stack 0.1.1`，產品 `0.1.0`／core `core/2026.12.07-r1` 不變）。
- 同步更新：`plugin-dist/aes/plugin.json`、`.codex-plugin/plugin.json`、
  `core/profiles/aes-joint.json`、`core/AES.lock.json`、
  `DELIVERY-MANIFEST.json`、`release/aes-0.6.1-plugin.zip`。
- 保留：`release/aes-0.5.0-plugin.zip`、`release/aes-0.6.0-plugin.zip` 舊 bytes；
  AMBP r7 bundle／digest、歷史 evidence、舊 tags。

## 安裝與驗證

- Codex 本地：解壓 `release/aes-0.6.1-plugin.zip` 得 `aes/`，指向 local marketplace 或 plugin 目錄。
- GPT 私人外掛：上傳同一個 `aes-0.6.1-plugin.zip`（archive root 只有單一 `aes/` 目錄）。
- 驗證：`python -B aes\scripts\aes_cli.py version` → `0.6.1`；`doctor --root aes\runtime` →
  `ok=true`、bundle digest `210291a5…`、CKRS 0.5.2 live binding `VERIFIED_READBACK`。

## 發布資產

- `release/aes-0.6.1-plugin.zip`：158,725 bytes、39 files、
  SHA-256 `f0dfce4b3c946e5133b265e47d87f830e4a013445d39192decb3ac876f8e7da4`。
- 舊 `release/aes-0.6.0-plugin.zip`：158,028 bytes、SHA-256
  `55a8052062d07b1715affbb5d84640b9e0937efabc0fa235192d72fa6c1206d0`（原樣保留）。

## 誠實邊界

- 所有本地 runtime evidence 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- PA-ASES `PRODUCT_HOLD`／J5 `PENDING_INDEPENDENT_SIGNOFF`、CKRS/AES
  `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 runtime 未實作部分 `PLANNED`、
  external HOLD 均不變；本次 promotion 不等於 host attestation、J5 或正式外部資格。
