# R60 — 2026-12-12 最終 Codex 掛載、同件核證與一次真使用

去敏公開投影；私人 raw 與安裝樹留在 Mission 私域。產品仍是
`PRODUCT_HOLD`、`release_allowed=false`。

## F1 基線（繼承，不重建）

- AMBP r5 `2026.12.12-local.9-engineering-r5`、manifest `8d450913…`。
- HEAD `1cb4f49`、tree `b0d71e4`、clean；受保護 run `48927996759` PASS
  （226/226、7/7、J1–J4、J5 pending）。
- `doctor`：AMBP／repo／private／plugin-dist 全綠；私人安裝 verify ok。

## F2 實際掛載（官方 plugin loader）

本輪用官方 Codex CLI 完成兩個私人 Plugin 的真掛載：

- 在 repo 建 local marketplace `.agents/plugins/marketplace.json`（`pa-ases-local`），
  指向 `plugin-dist` 的兩個 plugin。
- `codex plugin marketplace add <repo>` → `codex plugin add
  pa-ases-fde-stack@pa-ases-local`、`pa-ases-blueprint-compiler@pa-ases-local`。
- `codex plugin list` 讀回：兩者 **installed, enabled**（0.1.0／0.3.4）。
- `check-plugin-drift.py` 對官方 cache 與 `plugin-dist`：FDE 8 檔、Compiler
  6 檔，0 missing／0 extra／0 changed。
- 新 session 的 `codex debug prompt-input` 顯示四個 plugin skills：
  `pa-ases-fde-stack:fde-execute/fde-assure/fde-deliver`（r6）與
  `pa-ases-blueprint-compiler:blueprint-compile`（r5），
  即 loader 真的把 plugin cache 納入 model-visible prompt。

另有 `.codex/skills` 的個人 skill 副本（r0），本輪也同步刷新；四個檔案與
plugin cache、repo `core/skills` 完全相等。官方 plugin loader 的權威證據是
`plugin-mount.json`；`loader.json` 只記錄個人層（已標 superseded）。舊的
`created-by-me-remote` cache 是孤立 metadata，不是 loader；未覆寫。

個人 skill 安裝（輔助）：

| 套件 | package digest | 檔案 | 舊版回復 |
|---|---|---|---|
| `pa-ases-fde-stack` | `4730a96d…` | 9 | `.codex/skills-lkg/pa-ases-fde-stack` |
| `pa-ases-blueprint-compiler` | `d0b0832b…` | 6 | `.codex/skills-lkg/pa-ases-blueprint-compiler` |

四個 Skill 的安裝 bytes 與 repo `core/skills/...` 完全相等：`fde-execute`
2487B、`fde-assure` 1794B、`fde-deliver` 2337B、`blueprint-compile` 相同。

## F3 一次真使用（note-index v2）

以已掛載的四 Skills 走一次陌生增量：

1. `blueprint-compile`：以完整 sources（U01–U05）COMPILE 出 r4，bundle
   `a24afb84…`、content `9afcf402…`；U05 在 discovery、無 r2 誤歸屬，
   affected 只有已定義的 `T03`；REQ-009 在專案 spec。
2. `fde-execute`：DAG D01–D05 全 APPLIED；實作 query `--limit` 與
   `--sort title|path`。
3. `fde-assure`：專案測試 **7 passed**；fresh-context reviewer 另行反查。
4. `fde-deliver`：dist `db3e9e16…`、product `0.2.1`、source commit
   `0fa9b68…`、4 檔、install readback ok、verify ok；`--limit 0` 正確
   exit 2、stdout 空、stderr 有診斷；LKG 為 v1 `0.1.0`（`fb468856…`）；
   rollback 回 v1 後舊 CLI 正確拒絕 `--sort`（exit 2），再安裝 v4 並 verify。

機械命令全部用 `PA-ASES_PRIVATE/src`（已安裝 PA-ASES stack 0.1.0）執行，不是 repo
CLI；四份安裝 Skill 內的命令字串與實際執行相符。

## 限制

- synthetic note fixtures、單一 Codex 宿主、`TEST_ENV_ONLY`。
- 不宣正式 qualification／promotion；J5 仍 pending。
- 本次 session 的 skill inventory 是更新前的快照；新 thread 會載入
  `.codex/skills` 的新 bytes。未以 Chat／Work 重測。

## 檔案

| 檔案 | 內容 |
|---|---|
| `loader.json` | 個人 `.codex/skills` 層（已標 superseded）與兩個 package 讀回；官方 loader 見 `plugin-mount.json` |
| `plugin-mount.json` | 官方 marketplace／plugin add、installed+enabled、r5／r6 skill 路徑與 prompt-input 讀回 |
| `plugin-list.txt` | `codex plugin list` 的 PA-ASES 摘錄（installed, enabled） |
| `prompt-skills.txt` | 新 session prompt-input 中的 PA-ASES skill 行（去敏摘錄） |
| `product-status.txt` | note-index product HEAD 與乾淨狀態 |
| `hygiene.json` | R57–R60 升格／主用矩陣、壓縮保留清單與衛生結果（去敏） |
| `use.json` | REVISE／execute／tests／deliver／rollback 的同件摘要與 digests |
