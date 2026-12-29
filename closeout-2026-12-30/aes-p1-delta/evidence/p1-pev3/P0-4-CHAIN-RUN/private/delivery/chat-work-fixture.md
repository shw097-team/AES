# Chat／Work 同件功能測試 fixture（固定輸入）

> 用途：Chat 與 Work 必須使用**同一份**輸入，才能構成同件（same-file）功能證據。
> 版本：`cw-fixture/1`

## 需求（原樣貼上，不要改字）

我要一個本機 CLI 書籤工具 `bmk`，只使用 Python 標準函式庫，資料存 SQLite。

驗收條件（atoms）：

- **A1**：`bmk add <url> <title>` 新增一筆書籤並回傳 id；重複 URL 需回傳既有 id，不新增第二筆。
- **A2**：`bmk list` 依建立時間列出所有書籤（id、title、url）。
- **A3**：`bmk export --json` 輸出單一 JSON 陣列到 stdout；空資料庫輸出 `[]`。

非目標：網路同步、瀏覽器擴充、多使用者。

## 產出要求

- 四個 PACK：`01-intent-outcomes.md`、`02-domain-requirements.md`、`03-architecture-contracts.md`、`04-implementation-verification.md`。
- `bundle.json`（含四個 PACK 的 sha256 與 `content_digest`）。
- 不得引用本機絕對路徑、不得捏造未執行的測試結果。
