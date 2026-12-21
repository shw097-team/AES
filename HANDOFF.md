# HANDOFF — AES v0.7.0 / AMBP r8

## 當前狀態

- AES `0.7.0`、AMBP `2026.12.21-r8`、tag `v0.7.0`；全部 R2-P8 runtime 已實作並本地測試。
- CKRS `0.6.0`（tree `6ec12a4d…`）；PA Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`。
- 三 repo 工作樹乾淨、CI/測試/證據/版本封裝均已入庫；remote readback 見 `evidence/r8/` 或研究工作區。
- 本地證據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

## 後續使用

1. 以 `AMBP/GOAL.md`、`AMBP/blueprint/03..04` 開始新任務。
2. 執行驗證：見 `AGENTS.md`。
3. 如未來新增功能，依 AMBP 變更流程另開版本；不要改寫 v0.7.0 已發布 tags/bytes。

## 可選待辦（不阻斷）

- 作品授權維持現狀（全部權利保留）；不自動選 license。
- 外部獨立評測未執行。
- J5／宿主簽章未取得；不影響本地全功能使用，不阻斷。
- GitHub ruleset／required check 未改。

## 歷史

舊 `v0.5.0`、`v0.6.0`、`v0.6.1` tags、ZIP bytes、release receipt 與 `AMBP/r7/` 保留作歷史。
