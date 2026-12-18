# CKRS v0.5 Exec Plan

| ID | Task | Depends | Verification |
|---|---|---|---|
| V5-T01 | 建立 v0.5 AMBP 並自檢 | — | Blueprint Compiler compile/selfcheck/import |
| V5-T02 | 新增 report-audit 與 coverage obligations | V5-T01 | 新測試 RED→GREEN |
| V5-T03 | 精簡 Skill 更新與 0.5.0 metadata/OpenSpec | V5-T02 | 全量回歸 |
| V5-T04 | 獨立 review/RCA/修補 | V5-T02,V5-T03 | review 全關閉或登錄 |
| V5-T05 | 打包、安裝讀回、LKG rollback | V5-T04 | delivery receipt |
| V5-T06 | v0.5 證據/GitHub branch push | V5-T05 | push readback |
