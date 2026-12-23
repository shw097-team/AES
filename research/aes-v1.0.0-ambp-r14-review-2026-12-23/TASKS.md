# TASKS — AES v1.0.0 全棧 AMBP r14 動態任務清單

狀態：`AMBP_ADMITTED_LOCAL_DELIVERY_PENDING_APPROVAL`（Main 維護）

| ID | 依賴 | 工作 | 狀態 | 證據 |
|---|---|---|---|---|
| T00 | — | 讀 r13 HANDOFF、建立 r14 SESSION Goal/PLAN/TASKS | DONE | `GOAL.md/PLAN.md/TASKS.md` |
| T01 | — | 掛載/核對 AES 0.11.0、AES-CKRS 0.7.0、Blueprint Compiler 0.5.0、FDE 0.4.0 與 8 工具鏈 | DONE | `evidence/r14-toolchain-mount.json` |
| T02 | — | 封存 r13 唯讀基線、來源索引 354 files/8 roots、version lineage | DONE | `inputs/source-index.json` |
| T03 | — | 3 並行唯讀子代理 A/B/C 審查 r13 | DONE | `lanes/r14-*.md` |
| T04 | — | 整合 findings、RCA、定義 r14 patches | DONE | `checks/remediation-log.md` |
| T05 | — | 實作 r14 修補（validator/AC/registry/DAG/invariant/review binding/generator/docs） | DONE | `scripts/*.py` |
| T06 | — | 重建 r14 AMBP 全量 130/208/228/78+11/229/30 ADR/20 CR 與 bundle 6 payload | DONE | `deliverable/AMBP/` |
| T07 | — | 17 structural checks + true destructive negatives + checker negative + blueprint drill | DONE | `checks/*.json` |
| T08 | — | Fresh independent review of exact bundle/content/sources digest | DONE | `checks/independent-review.json` |
| T09 | — | blocking → RCA→patch→recompile→negative+regression→fresh re-review | DONE | `review rounds` |
| T10 | — | 最終 self-check 綁 fresh ACCEPT；同步狀態/文件/counts | DONE | `checks/final-gate.json、checks/summary.json` |
| T11 | — | 交付 manifest/SHA256SUMS/secret scan；GitHub branch push + remote readback | PENDING_OWNER_PUSH_APPROVAL | `delivery/` |
| T12 | — | 工程衛生、CLEANUP-MANIFEST、CLOSEOUT/HANDOFF、最終 readback | PENDING_OWNER_PUSH_APPROVAL | `CLOSEOUT.md、HANDOFF.md` |

## 固定驗收門檻
- 130 REQ（106+24）、208 DAG、228 AC、78 具名工作包 + 11 gates、229 canonical tools、30 ADR、20 CR 全量保留。
- 0 blocking；final-gate PASS；fresh independent review ACCEPT；bundle validate PASS；digest/content_digest/6 member SHA 自洽。
- 交付分支 remote readback 一致、manifest/SHA256SUMS/secret scan PASS。
- 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`；不宣稱 runtime v1/Release 完成。
