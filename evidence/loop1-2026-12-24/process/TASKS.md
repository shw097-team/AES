# TASKS — AES 全棧 1.0.0 LOOP（Main 維護）

| ID | 依賴 | 任務 | 狀態 | 證據 |
|---|---|---|---|---|
| T00 | — | 建立 Goal/PLAN/TASKS/DAG 與 session scope | DONE | GOAL.md / PLAN.md / TASKS.md / DAG.tsv |
| T01 | T00 | 固定三 repo、plugin、工具鏈、baseline snapshot；重現 loop status FAIL | IN_PROGRESS | `evidence/baseline/` |
| T02 | T01 | Lane L1 來源反向／需求覆蓋／衝突／殘留 token／Owner | IN_PROGRESS | `lanes/requirements-sources/` |
| T03 | T01 | Lane L2 內鏈實質升級／入口 wiring／封裝／非 workspace 安裝／fallback | IN_PROGRESS | `lanes/inner-chain/` |
| T04 | T01 | Lane L3 破壞性缺漏與 fail-closed 測試 | IN_PROGRESS | `lanes/fail-closed-ops/` |
| T05 | T01 | Lane L4 營運／版本／封裝／remote／host mount／claim ceiling | IN_PROGRESS | `lanes/release-remote/` |
| T06 | T02,T03,T04,T05 | Main 交叉裁決、RCA、分級與修補計畫 | PENDING | `evidence/RCA.md` |
| T07 | T06 | 修補全部確認 blocking 與可修缺口；child-first + AES adapter/control | PENDING | code/tests/spec diff |
| T08 | T07 | 三 repo 全量回歸、負向測試與獨立 exact nodes | PENDING | `evidence/regression/` |
| T09 | T08 | 重建 lock/profile/release/ZIP/GPT/manifest/full-scope/anchor/review/E2E | PENDING | `evidence/rebuild/` |
| T10 | T09 | fresh independent review；blocking 回流修補 | PENDING | `lanes/reviewer/` |
| T11 | T10 | secret scan、GitHub push、remote readback、文件與結案 | PENDING | `evidence/delivery/` |
| T12 | T01 | 狀態機追加審查：依賴死鎖、lease 不釋放、scope 大小寫敏感與正規化 | IN_PROGRESS | `lanes/state-machine/` |
| T13 | T12 | 修補確認之死鎖／lease／scope 狀態機問題、補正反回歸併入主回歸 | PENDING | `evidence/state-machine/` |

