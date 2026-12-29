# GPT Adapter 差異、驗證與回退

本產品只有一個 Portable Core；三個宿主只是入口差異，不建立第二套工程主控。

| 宿主 | 入口 | 已驗證 | 限制 |
|---|---|---|---|
| Native Codex（Local） | `fde-execute`／`fde-assure`／`fde-deliver` | 施工、DAG、checkout、worktree、localhost、私人安裝皆 `VERIFIED_LOCAL` | 無 |
| Work | 同上 | 套件已建置，尚未在 Work 私裝 | 與 Codex 同 OS 身分，不可當獨立審查域 |
| Chat | `blueprint-compile` | 套件已建置，尚未在 Chat 私裝 | 無網路、無附件下載、release 權限未驗 |

## 驗證方式（每個宿主各自一次）

1. 安裝該宿主的私人包（見 `OWNER-INSTALL.md`）。
2. 以合成輸入觸發一次（Chat：兩輪對話＋附件；Work/Codex：讀 bundle 並跑一支薄切片）。
3. 讀回版本與 digest（`core/manifest.json`、`packages/*/manifest.json`）。
4. 執行一次拒絕例（例如無效 UTF-8 或篡改 bundle），確認顯示繁中錯誤、無效果。
5. 卸載並確認舊狀態回復。

任何一步缺失，只將該宿主記為 `PARTIAL`，不得借用其他宿主的成功。

## 回退

- Codex：刪除 `%USERPROFILE%\.codex\skills\pa-ases-*` 即回到安裝前。
- Chat/Work：以該 APP 的私人安裝介面移除；若無介面可用，改以 Markdown 專案備援並標記 `LIMITED`。
- 產品版本回退：`python -m pa_ases deliver rollback --dest <私人安裝目錄>`。
