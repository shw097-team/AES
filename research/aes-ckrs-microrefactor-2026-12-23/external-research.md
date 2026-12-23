# AES-CKRS 微重構 — 2026-11-01 至 2026-12-23 外部研究增量（承接前回合）

> 本檔承接前一回合 `research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/external-research.md`，只補 CKRS／AIKD／檢索／偏好軌跡重用的交叉比對。搜尋採原生 `web_search`；來源屬 `SEARCH_SURFACED`，未做直接 U1 原文抓取與 bytes hash，不能升格 `VERIFIED`。所有數字為原論文設定，不是 AES/CKRS 實測。

## 1. 2026-11-01 後直接相關新來源（搜尋結果摘要）

| 日期 | 來源 | 摘要事實 | 對 AES-CKRS v1.0.0 的研究裁決 |
|---|---|---|---|
| 2026-12-04 | SkillRSI: A Skill Reuse & Skill Integration Framework for LLM Agents — https://arxiv.org/abs/2612.07398v1 | 以可重用 skill prefab（slot 化程序）支撐技能重用與演化；作者回報在 DeepSeek-V3.2/ALFWorld/WebShop/SciWorld/τ²-bench 上 85.3 vs 76.4，並有多倍 cold-start 加速；為作者自報與特定模型設定 | **SUPPORT** K08「版本化 trajectory/prefab」方向；**不可借** 當 CKRS 0.7 或 AES Flash 的跨域/跨模型增益。仍需同 source/tool pin、負適用範圍、ACL/版本失效與真 consumer。 |
| 2026-12-21 | LLM Wiki vs Raw: RAG vs Compiled Wiki — https://arxiv.org/abs/2612.35420v1 | 8 個資料集對比 RAG 與編譯 Wiki：Wiki 在需聚合多來源的 multi-hop 問題及 token 效率較佳，但事實層面品質不穩定較優；完整編譯成本常超線性，LLM 讀取約 124k token/query 可造成 7–25% fact loss，hybrid 較佳 | **反證** K03/K04「AIKD/Wiki 必然好或可取代 raw」；**採納** Raw+派生層+JIT 查詢混合，並把建庫/更新成本、fact loss、factuality 與原始來源回查列入實驗。 |
| 2026-12（工作論文） | claim verification — https://arxiv.org/abs/2612.14537；epistemic drift — https://arxiv.org/abs/2612.34833（主計劃引用） | 引用存在不等於支持；區分 attribution/endorsement；認知漂移可令舊結論失效 | **SUPPORT** K09 四軸證據與 K06 context 需要 mandatory constraints＋stale invalidation；**不可** 由單一引用或同名鏡像判 PASS。 |
| 2026-11-04 | HarnessFlow — https://arxiv.org/abs/2612.03569（藍圖引用） | 以預算內離線比較改善 harness 流程 | **SUPPORT** K07 動態 DAG、限度實驗；**REJECT** 無界自我改寫或每日 MCTS。 |
| 2026-11-01 後 | HALT / cost-aware retrieval — https://arxiv.org/abs/2608.02009、https://arxiv.org/abs/2610.37358（主計劃引用，部分為 8/10 月背景） | 資訊足夠即停止、依成本/收益決定檢索 | **SUPPORT** K02/K05/K07 快路與 deadline/停止條件；不同 benchmark，不證明 AES 成本。 |

## 2. 與範圍相關的背景研究（不在 11-01 後，只作概念 SUPPORT）
- Distilling Agentic Systems: A Roadmap across Models, Artifacts, and Harnesses — https://arxiv.org/abs/2609.36630（2026-09，前窗外）：蒸餾需分模型／工件／harness，重用取決於 regime，不能宣稱普適蒸餾更省。
- Agent Memory Distillation: From Experience to Memory — https://arxiv.org/abs/2608.07169（2026-08，前窗外）：把軌跡蒸餾成規則/程序記憶；記憶讀取方式高度依情境，無單一最佳格式。
- Skill-KD — https://arxiv.org/abs/2607.28048（2026-07，前窗外）：教師供 skill library 的蒸餾方法；不是 CKRS/AES 的實證。

## 3. 前回合仍有效的外部反證（不重複計算為新來源）
- **HarnessTax**（arXiv 2612.05657，2026-12-03）：較重 harness 成本可達 2.1×而成功率無統計顯著差異；支持 CKRS 薄控制面與依觸發啟用，不支持全量常駐研究 DAG。
- **Coding Agents (Don't) Adhere to Process Requirements**（arXiv 2612.12229，2026-12-08）：流程遵守率約 38.4%–52.5%；支持 O0–O8、Evidence、RRR、strict audit 必須 runtime receipt，而非只寫 Skill 文件。
- **SpecEngineeringBench**（arXiv 2611.32973，2026-11-24）：高測試覆蓋/通過率不等於缺陷揭露；支持 K09 獨立 oracle/negative，不支持以 report-audit 結構 PASS 冒充研究真。
- **More Agents, More Samples, or More Thinking?**（arXiv 2611.17610）與 **Parallel Subagents**（arXiv 2611.33893）：多代理需任務適合且有獨立檢查收益；支持 2–3 併行/4 分 3+1，不支持無差別 fan-out。
- **Thoughtworks Radar Vol.35（2026-11）**將 OpenSpec 升至 Trial、強調大量 Markdown 需維護紀律；**LLM4S 1.0.0**／**Pia ADR-0118** 支持 1.0 是相容性與工程資格承諾，不是功能數口號。
- **AWS SpecLens（2026-12-08）**：spec-derived negative tests/mutation 是方向，非 AES 產品實測。

## 4. 外部研究綜合裁決
1. **ADOPT**：Raw → 派生指標 → 語義正文 → JIT context；Raw/Structural/Semantic 分母分開，Wiki/AIKD 不是免費替代。
2. **ADOPT**：QMD hybrid 只在 binary/模型/endpoint/授權成立時啟用；固定 15 秒 deadline，fallback 顯式降級；Native lexical/rg 優先。
3. **ADOPT**：Prefab 只重用有版本、前提、負例、有效期、ACL 與真 consumer 的程序；一次成功或作者自報百分比不得跨域通用。
4. **REJECT**：以 242/242 標題數、45/45 REQ 數、67% 頁面順序一致或純結構 audit 當語義完成；以 LLM-Wiki 或 GraphRAG 智能體熱度取代盲測。
5. **REJECT**：未取得模型、真實 provider token/cost trace、held-out blind judges，就宣稱比 Native 快/省；歷史 CKRS v0.5 `COST_FAIL`（wall 1.7285×、主 tokens 3.0561×、總 tokens 3.1428×、盲評 4:4）必須保留，0.6.1/.2 為 deprecated counterexample。
6. **NOT MEASURED**：CKRS 0.7.0 與 AES 0.11.0 的專家／長時程／跨模型比較、QMD hybrid 品質與延遲、AIKD 正文可讀性、Prefab 失效率與跨域錯放率；本輪無新 A/B/held-out 实验。

## 5. 證據等級
- 本輪搜尋結果為 `SEARCH_SURFACED + ATTACHMENT_CITED`；未直接抓取原網站 bytes，不標 `DIRECT_U1_GET`。
- 上述百分比與排名全是原作者報告；與 AES/CKRS 無同 subject/same oracle 綁定，不能當 CKRS v1.0.0 的驗收或發布優勢證明。
