# Owner 補充指示與現況修正（本 SESSION 之權威輸入）

來源：使用者在 2026-12-26 本 SESSION 中先後追加，皆為直接指示，優先於
`source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md` 的舊表述。

## 1. 追加要求（A）

> 你必須讀取「AES工程收斂RCA研究」SESSION的 HANDOFF，並對該 SESSION 的研究內容進行整合和升級。

- 已讀 `deliverables/aes-convergence-link-optimization-2026-12-26/HANDOFF.md`（SHA-256 `7978ecdc…3b30e`）及其
  `FORMAL-BASIS.{md,json}`、`CLOSEOUT.md`、`research/research-report.md`（`c7d512f7…0129b`）、
  `OWNER_DECISIONS.md`、`ROADMAP.md`、`TRIANGULATION.md`、`JIT_CONVERGENCE_ADDENDUM.md`、`UPGRADE_BACKLOG.json`。
- 整合結果見 `lanes/L2-convergence/{REPORT.md,mapping.json}` 與主報告第 5 節。

## 2. 追加要求（B）：LOOP 研究任務之 goal / PLAN / TASKS

> 你必須先對 LOOP研究任務，設置可用的「goal 、PLAN、 TASKS」。

- 已先設置：`GOAL.md`、`PLAN.md`、`TASKS.md`、`control/authorized-scope.json`、`control/dag.json`，並建立對話目標
  `G-AES-OWNER-POLICY-PACK-20261226`。工具鏈收據在 `evidence/toolchain/`；JIT 狀態在 `jit-state.json`。

## 3. 追加要求（C）：用戶現況、需求修正（取代原鑑定「五件待你定版」的假設）

> - 用戶完全無工程背景，看不懂代碼，無法也不應做工程性決策；用戶只給意圖、只看成品，中間不出現待裁決清單，AI 依社群技術者最新共識代為最佳決策。例外僅限意圖矛盾、不可逆動作、預算超限、政策未涵蓋，且以補政策條文形式呈報。
> - 全系統單一單人 Owner、私人自用（不以公開發布/商業化為前提）、Native E2E 自主執行閉環、無人值守高自動化、非工程背景友善（白話呈報）。
> - 直接整合導入外界現有工具/套件/方法論，達成最快可行、最小自建、最低磨合風險、最大 runtime 複用；但防假完成的審計/收據/獨立審查核心不可移除。
> - 設計規劃、命名、術語、標準化與外界接軌：有對應概念用外界術語或附對照表，自有概念保留但必須可映射。

## 4. 本 SESSION 因此採用的解讀（不改變許可邊界）

1. 原鑑定之「五件內容層待 Owner 定版」→ 改寫為 **AI 依共識採用之預設條文**（`AI_ADOPTED_DEFAULT_DRAFT`），
   不再向 Owner 出選擇題；Owner 只會收到白話結果與（罕見）四類例外的「建議補一條政策」。
2. 原鑑定四問之技術裁決，依 2026-12-01 後外界證據修正（見主報告第 3–4 節）。
3. 收斂研究之 `D2–D6 PENDING` 與 r21 未准入 **狀態不變**；本研究沒有施工授權，也不把「AI 代為決策」當成
   runtime 變更或 r21 准入的授權。
4. 所有交付物狀態：研究報告／規劃＝可交付研究；政策包 v0.2＝`AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`；
   PDP 原型＝`RESEARCH_PROTOTYPE_NOT_RUNTIME`；任何規則 id＝`PROPOSED_NOT_RATIFIED`。
