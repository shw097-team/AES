# 回復（LKG）

## 文件資料
```powershell
.\scripts\backup-poc0.ps1
.\scripts\restore-poc0.ps1 -Backup .\private-data\backup-<時間>
```
還原流程：驗 manifest digest → 開新庫 → integrity_check → 比對文件/關聯/版本 → 才建新檔。

## 產品版本
```powershell
python -m pa_ases deliver rollback --dest <私人安裝目錄>
```
安裝時會保留 `上一版.lkg`；回復後讀回版本與檔頭 digest。

## 基線
AMBP 主用指標 `PA-ASES_AMBP/ACTIVE-TARGET.json` 不改；產品進度只反映在 working `tasks.md`。
