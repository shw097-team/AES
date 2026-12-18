# PACK04 · 施工、驗收與交付（CKRS-V050-OUTCOME-CLOSURE）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| V5-T01 |  | AMBP v1 compiled/selfcheck/imported |
| V5-T02 | V5-T01 | report-audit + coverage obligations tests GREEN |
| V5-T03 | V5-T02 | 0.5.0 metadata + full regression GREEN |
| V5-T04 | V5-T02,V5-T03 | fresh review findings closed or logged |
| V5-T05 | V5-T04 | candidate zip/install/LKG rollback readback |
| V5-T06 | V5-T05 | sanitized commit/push/readback |

## 驗收

- `V5-A1`：report-audit 通過完整八維報告、定位與來源覆蓋
- `V5-A2`：缺 requested dimension、低 locator、低來源覆蓋與無效 file:line 在 strict 模式 fail-closed
- `V5-A3`：brief OutcomeContract 含 coverage_obligations/audit_thresholds；quick/standard/exhaustive 相容
- `V5-A4`：research Skill 指示 final report-audit、gap 再讀與避免工具敘述膨脹
- `V5-A5`：既有 101 tests＋新 audit tests 全量通過
- `V5-A6`：plugin version 0.5.0、tree digest 一致、OpenSpec delta 與文件更新
- `V5-A7`：獨立 review 無未關閉 P0/P1；P2 登錄
- `V5-A8`：v0.5 候選交付/安裝/LKG rollback/readback 通過
- `V5-A9`：v0.5 證據/分支推送 GitHub 並讀回；未執行未授權模型 A/B 則明示
