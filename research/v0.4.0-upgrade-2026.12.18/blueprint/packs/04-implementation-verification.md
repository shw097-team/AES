# PACK04 · 施工、驗收與交付（CKRS-V040-UPGRADE）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| T01 |  | readonly lanes report compatibility/tests/risks |
| T02 | T01 | long path search regression GREEN |
| T03 | T01 | QueryLedger v2 status + summary-first GREEN |
| T04 | T01 | brief modes + strict budget contract GREEN |
| T05 | T04 | research skill mode contract + reverse audit required GREEN |
| T06 | T02,T03,T04,T05 | full tests + smoke + fresh review + RCA closure GREEN |
| T07 | T06 | dist build/install/readback/rollback evidence |
| T08 | T07 | sanitized commit pushed and remote readback |

## 驗收

- `A1`：Windows long-path manifest search returns identical hits and no WinError 206
- `A2`：QueryLedger exposes separated status/mode/limitations and bounded summary-first output
- `A3`：Unknown budget keys fail closed; enforcement field is truthful
- `A4`：quick/standard/exhaustive brief contracts materialize and research skill enforces exhaustive bundle
- `A5`：Existing product test suite plus new regressions pass
- `A6`：Fresh-context review finds no unresolved P0/P1 and v2 frozen evidence/tag unchanged
- `A7`：Candidate dist self-test/install/readback/LKG rollback pass
- `A8`：Branch pushed to authorized repo; secret/path scan zero; remote commit readback matches
