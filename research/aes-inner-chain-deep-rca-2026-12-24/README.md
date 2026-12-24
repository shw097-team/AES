# AES 全棧內鏈版本實質內容深度 RCA（第二輪）

**主報告：** [`deliverable/AES_INNER_CHAIN_DEEP_RCA.md`](deliverable/AES_INNER_CHAIN_DEEP_RCA.md)

**核心結果：**
- 歷史不是「全部只有版號」：CKRS 0.5.0/0.6.0、FDE 0.1.1、Compiler/FDE 0.4.0/0.2.0 有真 wired runtime；CKRS 0.5.2 是純版號；0.6.1/0.6.2 是 deprecated counterexamples。
- v1 S0（`328e0e7`）確實把 6 個 HIGH domain **2,488 LOC** 全部放進 AES，child static imports=0；v0.8–v0.11 也已連續四版 child 零變更。這支持「v1 大部分實質內容被窄化到 AES 主體」。
- S1（tag `v1.0.0` → `a02ddca`；CKRS `7104d26`；PA `6333584`）把 **2,544 LOC** 幾乎原樣搬回 child，AES 6 modules 降到 66 LOC facade（−97.35%），是實質 ownership relocation；但 CKRS `knowledge_v1` 仍 0 runtime importers、PA 舊 CLI 仍用舊模組、PA plugin ZIP 不含 runtime、非 workspace installed probe 失敗、cache 回退會選舊 CKRS 0.6.0、AMBP scope/CR/mirror 未修、child remote 未證，故只局部閉環。

## 目錄

- `GOAL.md`、`PLAN.md`、`TASKS.md`、`DAG.tsv`
- `evidence/snapshot-baseline.json`、`evidence/current-plugin-mount.json`、`evidence/crosswalk.json`
- `lanes/ckrs-versions/`：CKRS 9 版本 matrix/report/raw
- `lanes/compiler-fde-versions/`：Compiler/FDE 版本 diff、LOC、receipts、ZIP/tests
- `lanes/aes-ownership/`：S0→S1 quant、facade probe、cache/mount drift、governance gaps
- `lanes/sessions-intent/`：01:33Z 後增量 sessions、feature crosswalk、7 維度與 timeline
- `lanes/reviewer/`：fresh adversarial review
- `delivery/`：manifest、SHA256SUMS、remote readback

## Claim ceiling

`TEST_ENV_ONLY`；`host_authenticity_verified=false`。全部本地；不代表 J5 或外部資格。Child repos 無 configured remote，其 tags/receipts 本地；未證明遠端 child refs 發佈。`current-plugin-mount.json` 是本次 Main 以官方 CLI 安裝後的 post-cutoff filesystem snapshot，不是 live loader probe。
