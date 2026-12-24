# AES、AES-CKRS LOOP RCA — 研究包

**主報告：** [`deliverable/AES_CKRS_LOOP_RCA.md`](deliverable/AES_CKRS_LOOP_RCA.md)

**一句話結果：** 全期「只升 AES、從未升內鏈」不成立（v0.6/v0.7 有真實 child commit/tag/Release/tests）；但 v1.0.0/r14 交付把 OIRP/Compiler/Knowledge/SBB/FDE/Delivery 等能力大量寫進 AES 主體，CKRS 0.7/Compiler 0.5/FDE 0.4 僅是未提交 WIP／重標／重封 ZIP，無 child commit/tag/release；`doctor`/`binding_v1` PASS 不足以證明 child 發布或 live mount。裁決：**QUALIFIED_YES（v1.0.0 窄化高信心成立）**。

## 入口

- `GOAL.md`：目標、授權、完成條件。
- `PLAN.md`、`DAG.tsv`、`TASKS.md`：JIT + HARNESS + LOOP 動態 DAG。
- `evidence/mount-and-baseline.json`：官方掛載與 T01 baseline。
- `evidence/discriminating-binding-empty-home.json`：單一變因實驗，空 HOME 仍 binding PASS。
- `evidence/crosswalk.json`：12 項交叉鑑定與 RCA。
- `evidence/snapshot-boundary.json`：並行 session 導致的後續漂移邊界。
- `lanes/history-intent/`：19 歷史檔、262 claims、完整意圖重建。
- `lanes/codex-sessions/`：783 JSONL→763 threads；180 納入（10 root+170 subagent）、583 排除。
- `lanes/ckrs-chain/`：CKRS repo/artifact/cache/binding 實證。
- `lanes/compiler-fde-chain/`：Compiler/FDE repo/artifact/cache/runtime/tests 實證。
- `lanes/reviewer/`：fresh adversarial review。
- `delivery/`：manifest、secret scan、Git push／遠端 readback。

## Claim boundary

所有本地收據均 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。研究 snapshot 固定在 T01（約 `2026-12-24T01:15Z`）與 T03 語料截止 `2026-12-24T01:33:00Z`；另一 active session `01a2a379` 在截止後持續修改 child repos，屬在途補救，不計作原始 v1.0.0 已完成。
