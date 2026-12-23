# r14 並行唯讀子代理 B — 工具／選型／工作流覆蓋防降級與工作包審查（r13 baseline）

- 審查對象：`research/aes-v1.0.0-ambp-microrefactor-2026-12-23/deliverable/AMBP`；唯讀，無修改。
- 結論：2 P0 blocking（B-F1 具名工具缺漏、B-F2 alias/disposition 衝突）；P1×1、P2×2、P3×1。
- 已確認：r13 229 tools unique id/name、CANONICAL required_by 683 tokens、8 mandatory、30 ADR 定義、11 structured fields 非空、8 anti-pattern REJECTED、TOOL-COVERAGE 229 rows 同步；WORKSTREAMS 89 rows 各族數/依賴/DAG 一致。
- Findings：
  - **B-F1 P0**：REQ-AES-069 要求 r10/r12 具名矩陣，但 Beads、Ralph、HarnessFlow、EvoAudit、Harness-of-Harness、Symphony、ARIS、RLM、CRAG、Haystack、Dify、Phoenix/OTel、pdfplumber、pypdfium2、python-docx、openpyxl、python-pptx、Pillow、HTTPX、uv、npm ci、official plugin installer、gh CLI、GitHub connector、rg、CKRS seven specialists 等 0 命中且未列 not_covered。
  - **B-F2 P0**：r12 `REJECTED_DUPLICATE_CORE` 的 LangGraph/LlamaIndex/GraphRAG/RAPTOR/DSPy 等被改 CANDIDATE_EVAL；同概念 T-LangGraph/T-GraphRAG/T-MCP/T-SpecKit/T-MinerU/T-QMD/T-Semantica 與 canonical 條目 disposition 衝突（MCP CANDIDATE vs JIT、SpecKit SUPPORT vs CANDIDATE、MinerU JIT vs CANDIDATE），可繞過 REJECTED。
  - **B-F3 P1**：PACK03 主體仍寫 v0.5.0/r6、Blueprint 0.3.4/FDE 0.1.0、profile 0.7.0/r8 等舊基線，與 r14 現行版本漂移。
  - **B-F4 P2**：`build_docs.py` 只取 workstream 第一個 required_req 投影 `required_by`，189 lane tools 少列需求連結（如 mise 實為 13 REQ 只投影 3）。
  - **B-F5 P2**：hardcoded 清單 + lane 清單依名稱字串合併形成雙 SSOT 風險；40/229 tools 完全沒有 ADR token；governance 只算 ratio 失明。
  - **B-F6 P3**：PACK04 T75 `loop audit|status` 未轉義 `|`，表格只剩 207 列。
- r14 修補：B-F1 於 registry 重寫中新增 r12 union entries 並以 71 keywords 驗證覆蓋；B-F2 alias map 合併 + r12 disposition override（LangGraph/LlamaIndex/GraphRAG/RAPTOR/DSPy/OpenClaw/Temporal/LangChain REJECTED；MCP/MinerU JIT；SpecKit/Superpowers/外部評測 SUPPORT_ONLY）+ conflict validator；B-F3 PACK03 v1 與 r12 lineage 分區；B-F4 required_by 全 workstream union；B-F5 每列強制 ADR、strict token mapping 無 fallback、治理實算 alias conflict/missing ADR；B-F6 Markdown escape。
