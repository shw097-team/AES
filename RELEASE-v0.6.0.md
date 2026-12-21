# AES v0.6.0 Release Notes — MAIN_PRIMARY_RELEASED

- **Product**: AES — Agentic Engineering Stack
- **Version**: `0.6.0`
- **AMBP revision**: `2026.12.21-r7`（主用＋可執行施工；`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- **Release status**: `MAIN_PRIMARY_RELEASED_V0_6_0`
- **Release tag**: `v0.6.0`
- **Repository**: `https://github.com/shw097-team/AES` (`main`)
- **Previous release**: `v0.5.0`（tag／bytes 保留，LKG 回滾基準）

## 主要內容

- 版本化 promotion（Owner 2026-12-21 授權、`AMBP/OWNER-AUTHORIZATION-2026-12-21-r8.md`、CR-AES-023）：AES `0.5.0` → `0.6.0`；AMBP 維持 `2026.12.21-r7`。
- 本 SESSION additive runtime 能力：同 DB 控制面接縫（`round_guard`／`plan_registry`／activation 沿用）、Adaptive Routing 候選（`aes orchestrate route`；無 host receipt 不得升 M3）、strict evidence v2（`evidence-v2 verify-assure --strict`）、host raw export/M2–M3 本地結構閘門（`aes host export-raw`）、PA/CKRS 合法 exact members 與相容 tree、P8 candidate workflow（非 required）。
- 配套版本：AES-CKRS `0.5.0` → `0.5.1`（candidate tree `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204`）；AES-PA-ASES Blueprint Compiler `0.3.4` → `0.3.5`、FDE Stack `0.1.0` → `0.1.1`（PA 產品 `0.1.0`／core `core/2026.12.07-r1` 不變）。
- 同步更新：`plugin-dist/aes/plugin.json`／`.codex-plugin/plugin.json`、`core/profiles/aes-joint.json`、`core/AES.lock.json`、`DELIVERY-MANIFEST.json`、`release/aes-0.6.0-plugin.zip`（保留 `release/aes-0.5.0-plugin.zip` 舊 bytes）。
- 保留：v0.3/v0.4/v0.5/r6 歷史 evidence、既有 AC-AES-01..58、v0.5.0 tag／bytes、CKRS v0.5 contract family 與 `bind-ckrs-v050` 介面（plugin_binding 版本更新為 `0.5.1`／新 tree）。

## 安裝與驗證

- Codex 本地：解壓 `release/aes-0.6.0-plugin.zip` 得 `aes/` 目錄，指向 local plugin marketplace 或 plugin 目錄。
- GPT 私人外掛：上傳同一個 `aes-0.6.0-plugin.zip`（archive root 只有一個 `aes/` enclosing directory）。
- 驗證：`python -B .\aes\scripts\aes_cli.py version` → `0.6.0`／`ambp_revision 2026.12.21-r7`；`doctor --root .\aes\runtime` → `ok=true`、bundle digest `210291a5…`。

## 誠實邊界

- 所有本地 runtime evidence 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- PA-ASES `PRODUCT_HOLD`／J5 `PENDING_INDEPENDENT_SIGNOFF`、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 runtime 未實作部分仍 PLANNED、host-attested native plan／外部 HOLD 未關閉。
- 本次 Owner 明示的是 AES v0.6.0 package 升格／發布；不代表 PA-ASES J5、CKRS formal qualification、host attestation、license 變更或 R2-P8 完成。
