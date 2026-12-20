# AES v0.5.0 Release Notes — MAIN_PRIMARY_RELEASED

- **Product**: AES — Agentic Engineering Stack
- **Version**: `0.5.0`
- **AMBP baseline revision**: `2026.12.20-r6`（release promotion overlay 由 Owner v07／CR-AES-021 記錄）
- **Release status**: `MAIN_PRIMARY_RELEASED_V0_5_0`
- **Release tag**: `v0.5.0`
- **Repository**: `https://github.com/shw097-team/AES` (`main`)

## 主要內容

- AES thin native-first control-plane runtime 0.5.0：R2-P0..R2-P7 本機實作並測試（vNext contracts/migration、host adapter、plan registry CAS、orchestration grant/lease、delegation/worktree、effects/recovery、CKRS v0.5 handoff、PA evidence adapter、VNext CLI）。
- AMBP v0.5.0/r6、bundle、acceptance、review、secret scan、delivery manifest 與 clean-clone 證據保留在 repo。
- AES-PA-ASES／AES-CKRS 系列參照集中於 AES repo；上游 CKRS／PA-ASES repo 已凍結並公告不再更新。
- 安裝包：`release/aes-0.5.0-plugin.zip`（Codex 本地 plugin／GPT 私人 plugin 建立用完整 portable plugin archive）。
- Python wheel 可由 `pyproject.toml` 建置；release 包內含 runtime、profiles、contracts、AMBP bundle 與 skill。

## 安裝與驗證

Codex 本地：
1. 解壓 `release/aes-0.5.0-plugin.zip` 得到 `aes/` 目錄。
2. 以 local plugin marketplace 指向該目錄，或直接用 zip 解壓後的 plugin 目錄。
3. 驗證：
   ```powershell
   python -B .\aes\scripts\aes_cli.py version
   python -B .\aes\scripts\aes_cli.py doctor --root .\aes\runtime
   ```

GPT 私人外掛：
1. 在私人／工作區 plugin 建立流程上傳 `release/aes-0.5.0-plugin.zip`（archive root 只有一個 `aes/` enclosing directory）。
2. 建立後在安裝詳情驗證 plugin 名稱 `aes`、版本 `0.5.0` 與 skill `aes-workflow` 出現。

## 誠實邊界

- 所有本地 runtime evidence 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 本次 Owner 明示的是 AES v0.5.0 package 升格／發布；不代表 PA-ASES J5、CKRS formal qualification、host attestation、license 變更或 R2-P8 完成。
- 文件與 receipt 不得被解讀為密碼學簽章；Owner 指示以本檔與 `AMBP/OWNER-AUTHORIZATION-2026-12-20-v07.md` 為準。
