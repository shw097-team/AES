# Exec Plan — 三臂凍結實測

狀態：COMPLETE（量測與裁決完成；後續為 DECISION_PLAN.md）

| # | 任務 | 證據/閘門 | 狀態 |
|---|---|---|---|
| 1 | 固定 frozen protocol、manifest、tasks、prompts、rubric、來源樹 | `protocol/protocol-manifest.json`、`PROTOCOL_REVISIONS.md` | DONE |
| 2 | 執行 preflight：S1-02 atomic 與 S4-03 full × 3 臂 | `preflight_r1/preflight-audit.json`、`preflight_r2_S4-03/preflight-audit.json` | DONE |
| 3 | 通過後執行 4 題 × 3 臂 × 1 repeat = 12 格 | `measurement_r1/summary.json` | DONE |
| 4 | 建盲評輸入、blind audit、2 位 fresh-context 盲評 | `measurement_r1/judge_input/**`、`judges/**` | DONE |
| 5 | 聚合品質／ceiling／treatment／blind／成本，產裁決與歸因 | `measurement_r1/result.json`、`FINAL_REPORT.md` | DONE |
| 6 | 提出維持／薄化／微重構計畫並回報 | `DECISION_PLAN.md` | DONE |

## 依賴

- Preflight r1/r2 能力探針已 PASS；parser/treatment 修訂已記錄。
- 12 格 validity/treatment/blind PASS。
- Ceiling gate FAIL → verdict `EVAL_INVALID_CEILING`，品質優勢未成立；成本只列觀測與 RCA。
