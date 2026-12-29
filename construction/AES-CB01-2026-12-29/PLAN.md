# PLAN｜P-AES-CB01-R1

> JIT 編排＋HARNESS＋LOOP＋動態 DAG；每 N 輪未結案先自我 RCA 再續跑，不設輪次上限。

| 階段 | 任務 | 依賴 | 退出／證據 |
|---|---|---|---|
| P00 | 真相層唯讀、輸入凍結、九維簡表、原始對照核銷、設計三問 | 無 | `NINE-DIM-BASELINE.md`、`SOURCE-RECONCILIATION.tsv`、`DESIGN-THREE-QUESTIONS.md` |
| P01 | 多子代理平行抽取：卡20 replay fixture、原始 cross-check、MAKER/card 回寫草案 | P00 | `evidence/lanes/`（disjoint writes） |
| P02 | 持久計數＋fingerprint＋原子狀態；trip 事件與證據包；fail-closed | P00 | `AES/src/aes/p2/circuit_breaker.py`、unit/negative tests |
| P03 | 唯一 harness 修補入口接線、P2 CLI／p1_wiring 真呼叫、half-open 解鎖 | P02 | `AES/src/aes/p2/repair_harness.py`、`AES/src/aes/p2/p1_wiring.py`、`AES/src/aes/p2/p2_cli.py` |
| P04 | 故障注入 (a)–(f)、mutation red→green、真實工單 trip (g) | P03 | `evidence/acceptance/`、`evidence/mutation/`、`evidence/real-work-order/` |
| P05 | MAKER 佇列登記＋卡48/46 回寫建議；卡21 PATCH_BASE 對帳 | P00 | `MAKER-QUEUE-REGISTRATION.json`、`CARD21-RECONCILIATION.json` |
| P06 | 基線 patch plan、delta 重驗、rollback drill、封存 ZIP/readback、安裝面如實標 | P04 | `evidence/delta/`、`evidence/seal/`、`PAYLOAD-SHA256.json` |
| P07 | 全量回歸、delta 後 fresh-context 第二席審查、blocking 修補至 0 | P04–P06 | `evidence/second-seat/` |
| P08 | 五條件對帳、結案報告、原始對照核銷表、停點 | P07 | `CLOSEOUT-REPORT.md`、`FIVE-CONDITIONS-RECONCILIATION.json` |

## 寫入邊界

- 自有目錄：`construction/AES-CB01-2026-12-29/**`。
- AES 基線 patch 面：`AES/src/aes/p2/**`、`AES/tests/test_p2_circuit_breaker.py`、`AES/scripts/work_order_repair_harness.py`、必要之 `AES/evidence/p2/CB01-*`、plugin-dist 同步副本與 release ZIP。
- 禁止：`CARD21-B-LEDGER-2026-12-29/**`、卡30/31/44/54/17 自有目錄、在跑房 subject、歷史 r14–r23 bytes/tags/sealed evidence、真錢、憑證、推送、公開發布、Owner 裁決推送。
