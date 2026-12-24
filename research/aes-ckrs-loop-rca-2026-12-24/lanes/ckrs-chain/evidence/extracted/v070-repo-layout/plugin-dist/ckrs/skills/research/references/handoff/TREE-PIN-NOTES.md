# Tree-pin reconciliation notes (R2-P8 / AC-75)

> Runtime helper: `tree_pin.py`; CLI: `ckrs.py tree-pin-verify --expected <pin-or-alias> [--root <plugin-root>]`.
> 本檔只登錄 repo 現有證據可查的完整 digest；不捏造 hash，不覆寫 release/history pin。
> 本輪 R2-P8 修改 plugin tree 後，working tree digest 會改變；正式新 candidate/release pin 仍由 Main 以現行流程登錄。

## 已登錄的完整 pin（來源與限制）

| 別名 / id | Version | Role | Full tree SHA-256 | 來源 | 限制 |
|---|---|---|---|---|---|
| `baseline` / `v0.5.0_baseline` | 0.5.0 | released baseline | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` | `RELEASE-STATUS.md`、`releases/ckrs-0.5.0-release-receipt.json`、`releases/ckrs-0.5.0-install-probe.json`、`source/AES-CKRS_升級藍圖.md` | 歷史基線 pin；本 runtime 未重下載 ZIP 重算。 |
| `lkg` / `v0.5.1_lkg` | 0.5.1 | rollback LKG | `dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204` | `AGENTS.md` v0.5.1 note、`releases/ckrs-0.5.1-release-receipt.json`、`releases/ckrs-0.5.1-install-probe.json` | 歷史 rollback LKG pin；未重下載 ZIP 重算。 |
| `previous_release` / `v0.5.2` | 0.5.2 | released previous primary | `1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc` | `AGENTS.md` v0.5.2 note、`RELEASE-STATUS.md`、`releases/ckrs-0.5.2-release-receipt.json`、`releases/ckrs-0.5.2-install-probe.json` | 歷史 v0.5.2 released tree pin；v0.6.0 的 current pin 由外部 AES profile／release receipt 綁定，避免模組自我參照。 |
| `candidate` / `existing_candidate` / `v0.5.0_candidate_0972acb` | 0.5.0 | existing candidate tree | `0972acb7e8ae8826b9db09bcdbfe8804aaa884639c4253bbabb6e785a6215d47` | `source/AES-CKRS_升級藍圖.md`（`existing_candidate_tree` / `adapter_allowed_candidate_tree`） | 來自藍圖證據；未在本 checkout 重算相等。 |
| `remote` / `remote_observed` / `remote_observed_b5a4a6a` | 0.5.0 | remote observed mismatch | `b5a4a6a76879428db96eade135d549db1b48099142bd1b8b840dacc1594feecf` | `C:/Projects/Agent_Workspace/AES_Workspace/research/remote_aes_doctor.json`（`ckrs_live_binding.obs_plugin_tree_sha256`） | 觀察到遠端 binding mismatch（`ok=false`，expected `6fbabda…`）；只作對帳紀錄，不是可信 baseline。 |

## 使用與邊界

- `--expected` 接受完整 64-hex pin、已登錄別名，或 ≥7 hex 的已登錄前綴（例如 `1ba016ff`、`6fbabda`、`0972acb`、`b5a4a6a`）。
- 未登錄前綴、模糊前綴、非法格式一律拒絕（`PIN_UNKNOWN_PREFIX` / `PIN_AMBIGUOUS_PREFIX` / `PIN_INVALID`），不猜測、不補造 hash。
- 呼叫端仍可傳入完整 64-hex expected pin 作比較，但結果會標記 `registry_known=false`（非 repo 登錄 pin）。
- `verify_tree_pin` 只做本地內容樹 SHA-256 比對（`verification_basis=LOCAL_CONTENT_TREE_SHA256_MATCH_ONLY`）；不證明 ZIP 來源、外部簽章、host attestation 或 release 授權。
- 本輪 R2-P8 候選修改後的 working tree digest 需在最終修改凍結後重算並由 Main 登錄新 candidate pin；不可沿用舊 release pin 冒充新 tree。
