# 從這裡開始（PA-ASES 私人首版）

## 你會用到的三個入口
1. **藍圖編譯（Chat）**：貼上你的需求與附件，讓它產出四 PACK 與施工包。
2. **自主施工（Codex/Work）**：用同一個施工包在本機建置、測試與修正。
3. **私人文件庫（本機）**：啟動後用瀏覽器開啟，匯入、搜尋、備份你的文字文件。

## 第一次啟動（不需改程式）
1. 打開資料夾 `product`。
2. 在 PowerShell 執行：
   ```powershell
   .\scripts\start-poc0.ps1
   ```
3. 瀏覽器開 <http://127.0.0.1:8765/>。
4. 「新增文件」選一個 UTF-8 文字檔，填標題，按儲存。

## 備份與回復
```powershell
.\scripts\backup-poc0.ps1
.\scripts\restore-poc0.ps1 -Backup .\private-data\backup-<時間>
```
回復會建立新資料庫並驗證，不會覆寫原檔。

## 出錯時
畫面會顯示繁中原因（例如「內容必須是有效的 UTF-8 文字檔」）。
若仍無法啟動，看 `delivery/ROLLBACK.md` 回上一個可用版本。
