# AI教程_1208 全冊可用內容抽取 R0 研究交付包（2026-12-23）

> **狀態：`LIMITED`。** 全冊 10 卷、242 SRC records 的機械盤點、5 條唯讀子代理抽取、58 條 curated extraction、外部交叉比對、反證/限制、DAG/PLAN/TASKS、strict audit 與證據已交付；教程與外部資料全部僅 `SUPPORT`／`ADOPT_CANDIDATE`；`claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；本地收據 `TEST_ENV_ONLY`。

## 入口
1. `research-report.md` — 唯一 canonical 報告（全冊盤點、AES 能力域候選、反證、衝突、gaps、證據與建議）
2. `tutorial-inventory.csv`／`tutorial-inventory.json` — 242 SRC records × 10 卷的完整 mechanical inventory（line range、family、disposition、hashes）
3. `tutorial-extractions.csv` — 58 條 curated extraction（locators、SRC IDs、asset、AES target、disposition、risk、next step）
4. `tutorial-keyword-counts.csv`／`tutorial-keyword-totals.json` — 35 terms × 10 卷機械熱度
5. `PLAN.md`／`TASKS.md`／`core-extraction-dag.json`／`goal-plan-tasks.json`／`tasks.json`
6. `current-state-gap-matrix.csv`（22 gaps）／`coverage-matrix.csv`
7. `external-research.md` — 2026-11-01 後 web_search／附件引用外部資料（全部 SUPPORT）
8. `gap-closure.md`（O4→O1b/O3b 四缺口）、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`
9. `report-audit.json`、`evidence/evidence-result.json`、`challenges/o6/challenge-result.json`、`query-summary.json`、`delivery-manifest.json`
10. `native-plan/native-plan.json`、`lane-1..5.md` — 5 個原生唯讀子代理、2 波（max3）的 provenance

## 核心結論
- **ADOPT_CANDIDATE（僅候選）**：SDD delta-spec／PlanRevision 狀態、三維 Verify／完成三查、session handoff、Spec Kit 憲章（版本化）／human gates、複雜度路由、Wiki 三層 raw/wiki/schema/index/log、EvidenceSpan、檢索選型/baseline-first/可選 hybrid/rerank、ACL 前濾/HITL/audit、ComponentContract/docs drift、Agent typed state/tool-call/supervisor whitelist/HITL/memory/cache/Skill manifest/MCP contract/trace schema、negative/security tests。
- **SUPPORT**：教程的流程/案例/自承反證；全部 external 2026-11-01+ 研究與官方 repos（無 DIRECT_U1）。
- **DEFER（SBB/TRC）**：Spec Kit、Superpowers、LangGraph/LangChain/Langfuse/DeepAgents/OpenClaw、MCP/skill bundles、MinerU/OCR、LlamaIndex、Semantica、REA/瀏覽器自動化等；未驗 license/ABI/probe/consumer/rollback。
- **REJECT**：直接以教程整套框架作第二 runtime/planner/terminal；prompt-only 安全；bypass permissions；thread_id=ACL；state-only cache；自動 compare-choose/覆蓋/刪舊事實；自動 code→spec 回寫；無界 retry/8 輪無預算；未驗數字（3×、95%、70%、50% precision/+30%、LlamaIndex最強）；把教程當正式 ABAR/Oracle。
- **未完成／OPEN**：242×逐源語義 disposition（R0-16）、官方原課件與版本、兩獨立 primary origin、matched CEE telemetry、各工具 qualification、前五回合 P0（RRR/ABAR、RoundGuard 第二 ACCEPTED、plan invalidation、review persisted invalidation、host raw、CKRS/PA version/dirty）。

> 本包不是 Owner CR、正式 AMBP、ABAR、Grant、FSAR 或 Release；請依 `PLAN.md`／`TASKS.md` 與 `gap-closure.md` 的後續順序處理。
