# PLAN — AES v1.0.0 全棧微重構升級施工 LOOP

## 控制面
- 模式：`JIT orchestration + HARNESS + LOOP + 動態 DAG`
- 唯一 canonical writer：Main；並行子代理僅在互斥 write scope 工作。
- 規則：3 delivery rounds、同根因最多 2 策略、UNKNOWN 先 reconcile、NOT_APPLIED 恰一次重試、resume 不重置、不得新增第四 runtime/scheduler/daemon。
- 失敗路由：`MISSING_EVIDENCE→重讀/補證`、`DESIGN_DEFECT→RCA→修補`、`AMBIGUITY→CR/權威裁決`、`TOOL_GAP→SBB/TRC`、`HOST_LIMIT→誠實 claim boundary + nonblocking`。

## 階段
| Stage | 工作 | Gate |
|---|---|---|
| S0 | 讀來源、建立 Goal/PLAN/TASKS、施工分支、工具鏈掛載 | G00 |
| S1 | 差異分析：r12→r14 的 24 REQ、20 CR、51 AC、工作包與現有 runtime 缺口 | G01 |
| S2 | v1 runtime 核心：版本/live binding、review 分層、唯一 terminal、plan stale 擴散、A1/A2、effect/UNKNOWN、host honesty | G02 |
| S3 | v1 能力面：OIRP/Compiler vNext、shared SBB/TRC、JIT 七能力、prefab、knowledge/ACL/242/AIKD、CEE 三收斂、tool registry、governance | G03 |
| S4 | AMBP r14 全量落地、6 payload、OpenSpec、雙向 trace、bundle 驗證 | G04 |
| S5 | v1 exact tests、legacy regression、destructive negative、13 類審查 | G05 |
| S6 | 打包、真 install→readback→rollback/LKG、manifest、secret scan、release ZIP、CLI 實跑 | G06 |
| S7 | fresh independent review（同 digest）；blocking 修補/重編/回歸/復審 | G07 |
| S8 | GitHub 分支 push、remote readback、工程衛生、CLOSEOUT/HANDOFF | G08 |

## 依賴拓撲（摘要）
`S0 → S1 → {S2 ∥ S3} → S4 → S5 → S6 → S7 → S8`

## 停止條件
所有 active outcomes 有 executable code + exact test node + raw evidence；0 blocking；fresh review ACCEPT；install/readback/rollback 成功；manifest/secret scan 綠；remote readback 一致。

## 最終完成摘要
- S0–S8 全部完成；兩輪 fresh FSAR：round 1 REJECT（BF-01 `oirp_v1.delta_impact` 字元切分 bug）→ RCA／修補／canonical 正反回歸 → round 2 ACCEPT（0 blocking，subject `a08e765b…`）。
- Final full-scope ledger `516b0b72…` 51/51 PASS、`FULL_SCOPE_ACCEPTED`、Mission E2E `ACCEPTED` + idempotent reuse `true`。
- 證據/封裝：13/13 audits PASS、checker negative PASS、manifest verify 1316 files、secret scan 0、toolchain 8/8 `QUALIFIED_ACTIVE_CONSUMED`、release 1.0.0／GPT 四插件包、install→readback→LKG rollback→reinstall PASS。
