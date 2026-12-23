# AI教程_1208 全冊可用內容抽取 — 2026-11-01 後外部研究與反證

> **證據級別**：本檔全部來自 `web_search` 搜尋表面與本地附件引用，狀態 `SEARCH_SURFACED + ATTACHMENT_CITED`／`SUPPORT`；沒有直接 U1 GET bytes hash、沒有本地重現、沒有 AES/Flash 配對實測。不得升格 `VERIFIED`，不得當作正式 Oracle/SLO/Release Gate。

## 1. 本輪 web_search（2026-12-23）表面

搜尋圍繞：OpenSpec / Spec Kit / Superpowers、LLM Wiki / RAG / GraphRAG / Ontology、Codex `AGENTS.md` / skills、LangGraph / MCP / multi-agent、AI coding verification/review。以下全部只作候選／反證線索；當前文件日期未顯示者不虛構日期。

| 來源／主題 | 搜尋所見與可用內容 | 對教程主張的裁決 |
|---|---|---|
| OpenSpec GitHub — https://github.com/Fission-AI/OpenSpec | 官方 repo／docs 指向現行 OpenSpec CLI、change/spec 生命週期與 delta-spec 工作流；本機 AES 已綁定 OpenSpec 2.4.1 | **KEEP 既有 OpenSpec**；教程命令／schema 需對照官方現行版本；不另造第二 SDD／第二 spec 權威 |
| Spec Kit GitHub — https://github.com/github/spec-kit | 官方 repo 描述 Specify / Plan / Tasks 等 SDD 流程；可作方法比較 | **METHOD_ONLY**；不得安裝成第二 planner/runtime；教程中的旗標／命令需官方核實 |
| Superpowers GitHub — https://github.com/obra/superpowers | 官方 repo 呈現 skills 方法庫；另有搜尋結果指 overlapping skills 污染 context、與 Codex 使用存在兼容問題（bridge 類 issue） | **DEFER_TOOL_EVAL**；只抽 Skill manifest/progressive disclosure/checklist；不因熱門直接掛載全套 skills |
| Reddit r/cursor thread：`We tried spec-driven development for months. We couldn't prove it improved the code.`（搜尋表面；原文 URL/日期未直接取得） | 與教程「SDD 3× token／效果最好」形成反證：團隊長期試用仍無法證明改善 | **SUPPORT 反證**；不能以教程或行銷句宣稱 SDD 優勢；CEE 必須量同條件 total cost + quality |
| LLM Wiki / agent-native retrieval（搜尋結果含 `Retrieval as Reasoning: Self-Evolving Agent-Native Retrieval via LLM-Wiki`，arXiv:2605.25480，2026-05；及 TrustGraph GitHub、Neo4j/GraphRAG/企業 Ontology 討論） | LLM Wiki 被描述為 agent-native retrieval/知識演化方向；GraphRAG／Ontology 作為關係推理候選 | **背景／SUPPORT**；2605.25480 早於 2026-11 時間窗；全部缺本地 raw；只支持 Wiki/raw/GraphRAG/Ontology 是候選，不支持「Wiki 必然更省/更準」 |
| OpenAI Codex Skills — https://developers.openai.com/codex/skills | 官方技能機制：skills 以 manifest/skill 結構按需載入，並非全量常駐 prompt | **SUPPORT** progressive disclosure / Skill manifest；教程 token 數字與安全主張仍需本地驗證 |
| Codex Prompting / Workflows docs — https://developers.openai.com/codex/prompting ；https://developers.openai.com/codex/workflows/ | 小型高效能 prompt、使用 AGENTS.md/專案指令與工具槓桿；工作流用 code/docs 不重複既有配置 | **SUPPORT** 最小必要 context；反證「把全冊 242 源灌入 context」 |
| OpenAI「How to evaluate skills」— https://developers.openai.com/blog/eval-skills | skill 評估應有 held-out／實際任務評估，不宜只看自我感覺 | **SUPPORT** Skill/Prefab 生命週期與評估，不是教程 7 維/40+ Q&A 的證據替代 |
| LangGraph / MCP / multi-agent 搜尋表面（多為教程、框架文章與 GitHub） | 支持 state graph、checkpoint、human interrupt、MCP tool discovery、memory/trace 等 pattern；沒看到可在本機重現的 matched AES 效果比較 | **DEFER／借模式**；不得直接取代 Native Codex Plan/Goal/Subagent/worktree 或新建第四 runtime；MCP/STDIO 必須 sandbox/allowlist |

## 2. 本地附件引用之 2026-11-01 後研究（與前五回合延續）

以下曾在藍圖／討論／前回合報告被引用；均只到 `SUPPORT`／`ATTACHMENT_CITED`，未直接取得全文或本地重現：

- **HarnessTax** — arXiv:2612.05657（2026-12-03）：支持薄控制面、成本實測，不支持固定常駐大量 commander/reviewer/agent；亦提醒多代理/重試成本。
- **HarnessFlow** — 前回合附件給出 2611.06254，另一輪註記見 2612.03569；**arXiv ID 不一致，正式引用前必須回原站確認**；只作有界改善方法 SUPPORT。
- **More Agents, More Samples, or More Thinking?** — arXiv:2611.17610（2026-11）：相同取樣/算力下多代理無普遍增益；反證「多個 reviewer/Agent 必然更獨立」。
- **SkillRSI** — arXiv:2612.07398（2026-12-04）：重複控制/規劃/審查可編譯成 verified prefab，但未知語義/重大例外不可硬編、一次成功不等於通用。
- **SpecBench** — arXiv:2612.13254（2026-12-08）：支持獨立 Oracle、spec-derived checks/negative；教程自行寫測試可能延續實作者誤解。
- **Coding Agents (Don't) Adhere to Process Requirements** — arXiv:2612.12229（2026-12-08）：文字流程遵守有限，支持 runtime gate/grant/receipt，不支持 prompt-only 管制。
- **LLM Wiki vs Raw** — arXiv:2612.35420（2026-12-21）：反證「編譯 Wiki 必然更省/更好」；支持 raw+AIKD+JIT query 三分母、raw immutable；與教程互證「需保留 raw/來源」但也反證效能行銷。
- **When Passing Checks Do Not Establish Completion** — arXiv:2611.22835v2（2026-12）：partial checks/摘要不等於完成；支持 FDE/FSAR 真入口、exact cases、scope/authorization check。
- **When Does Feedback Help?** — arXiv:2612.02313（2026-12）：feedback 對困難任務增益有限、反覆回饋不保證超過最佳樣本；支持 bounded iteration/early stop，不支持 8 輪／無限 relevance retry。
- **Rethinking Mutation Testing for the LLM Era** — arXiv:2612.16085（2026-12）：spec-derived mutation/negative tests 可作 Assure 候選，非本地實證。
- **From Verification Failures to Reusable Guidance** — arXiv:2609.39022v4（2026-12-01 更新）：fail→guidance 候選；限定領域，不能直接升格 Skill/Policy。
- **Parallel Subagents / 多代理效能研究線索**（前回合提到 2611.33893）：只作「真 host/time overlap/cost 需要本地量測」的提醒，無教程框架效果的本地證明。
- AWS SpecLens（2026-12-08）、Thoughtworks Technology Radar Vol.35（2026-11）、OpenSpec Radar Trial（2026-11-04）：工程趨勢與驗證方向 SUPPORT；不是 AES 或本冊教程實測。

## 3. 交叉比對：教程可用內容與外部反證

| 教程主張／方法 | 外部對照 | 最終裁決 |
|---|---|---|
| OpenSpec / Spec Kit / Superpowers 流程與 skills | 官方專案存在且可作方法參考；但兼容性、版本、重複 skill context 污染等問題；Reddit SDD 長期試用無法證明改善 | 抽 schema/清單/流程方法 **ADOPT_CANDIDATE**；整套工具不直接裝、不當第二 scheduler，CEE 需實測 |
| SDD 多花 token 但可少返工 | 教程自己說「3 倍 token」只是要質疑；Reddit 反證效果不穩；HarnessTax/LLM Wiki vs Raw 反證成本/摘要宣稱 | CEE `DESCRIPTIVE_ONLY`；沒 matched telemetry 記 `null/NOT_MEASURED`；不得寫節省率或 release gate |
| RAG / GraphRAG / LLM Wiki / Ontology 選型 | 官方/研究線索支持不同角色，但無同語料 A/B；LLM Wiki vs Raw 明確反證優越性 | 抽 baseline-first 選型矩陣、四維 heuristic、失效分類與 provenance；向量 DB/GraphRAG/Ontology 非必然；Wiki 不可取代 raw |
| LangChain/LangGraph/MCP/OpenClaw 工具呼叫、checkpoint、HITL、trace | 官方/教程只示範框架 pattern；無本地 matched 成本、無 OS/ACL 證明；教程自己承認 prompt 不可靠 | 只借 state/cache/checkpoint/interrupt/tool-call/reasoning trace **schema**；**REJECT** 第二 runtime/planner/terminal；STDIO/MCP/skill 供應鏈列高風險 |
| 多代理 / 並行 / 任務審批 | More Agents 反證普遍收益；教程自己也指出強依賴/同檔並寫易失敗 | 保留 ≤3 children、disjoint write scope、DAG/序列化；真 host overlap 需 raw；教程不證 Native 並行 |
| Skill / MCP 安全與供應鏈 | 教程有實際反例（prompt injection、密鑰落檔、任意 STDIO 程式）；外部官方亦建議 skill evaluation | 建 manifest/簽章/allowlist/sandbox/PII/secret-out-of-band 負例；不以 prompt/UI approval 代 Grant/ACL |
| 知識庫驗收與效益（7 維、40+ 題、50% precision、+30%） | 教程無原始題庫/分母/baseline；外部研究強調 held-out/negative/telemetry | 只作 acceptance checklist seed；不當 SLO、Oracle、FSAR 或產品效益 |

## 4. 反證與限制

1. **搜尋結果異質**：教程多是 2026-09 至 12 的教學影片 ASR 逐字稿；同課重錄多份（例如 vol-01–03 85 筆只有 65 份唯一正文）；不可將重錄／轉載視為兩個獨立 origin。
2. **框架熱度與效能不證明**：LlamaIndex/LangChain/LangGraph/Langfuse/OpenClaw/DeepAgents 的官方存在只證明軟體存在；不證明企業安全、成本、語義品質或比 Native Codex 優越。
3. **教程自承不足**：教程多處承認 prompt 不可靠、流程可能過重、GraphRAG/Ontology 維護成本高、RAG 檢索需評估、秘鑰輸入聊天框不安全；這些是最好的反證來源。
4. **外部僅 SUPPORT**：所有外部資料未取得全文／license／版本 pin／本地授權；正式引用前需官方原文、兩個獨立來源、語義對齊、triggered challenge 與真正 consumer receipt；目前只能作為 R0 候選設計與下一步實驗清單。
