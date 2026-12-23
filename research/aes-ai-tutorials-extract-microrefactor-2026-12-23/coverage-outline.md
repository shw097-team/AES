# AI教程_1208 全冊可用內容抽取 — Coverage Outline

## 研究對象
- 主語料：`source/AI教程_1208/AI教程_1208_vol-01.md`..`vol-10.md`（10 卷、137,106 行、4,683,839 bytes、242 SRC、20 個唯一 SHA-256）
- 主應用：AES v1.0.0 全棧微重構規劃、CORE Commander/PLAN/Reviewer（剛完成 R0）、Blueprint Compiler、FDE Stack、CKRS、全域藍圖與討論
- 延續研究：fullstack、CKRS、Blueprint Compiler、FDE Stack、Command/PLAN/Reviewer 五回合 R0（全部 LIMITED）

## 11 個必需維度
1. original_intent / design_intent：教程提取是為服務 AES 單一 Owner Native-first 自主工程閉環，不是把教程變成新規範。
2. pain_points：長上下文膨脹、計畫漂移、假完成、知識檢索漂移、工具選型失焦、重複審查/重工。
3. requirements / goals：全冊 242 來源、10 卷完整盤點；可用內容矩陣、來源定位、風險、選型與後續驗證；SUPPORT/CANDIDATE 而非 authoritative。
4. comparison：SDD/OpenSpec/Spec Kit/Superpowers/REA/Codex 方法 vs 現行 AMBP/OpenSpec；RAG/GraphRAG/LLM Wiki/Ontology 方法 vs AIKD/raw/JIT；LangGraph/LangChain/MCP/OpenClaw vs AES thin control plane。
5. root_cause / counterevidence：教程是否有「假完成、越界、不可復用、重工、token 不省」風險；方法宣稱 vs 沒有本地實證；工具熱度 vs SBB/TRC 必要。
6. evidence / limitations：機械 242 全冊索引、3+2 子代理定向深讀、CKRS 搜尋 ledgers、2026-11-01+ web search、strict audit、evidence/challenge、manifest；全部教程 SUPPORT only。

## 抽取方法
- `tutorial-inventory.csv`: 242 rows，volume、source_id、heading_line、section range、title、folder、declared bytes、topic_family、aes_domains、disposition、rationale。
- `tutorial-inventory.json`: 10 volumes stats、family/disposition counts、source hashes。
- `tutorial-extractions.tsv`: 人工可讀的候選抽取條目（來源、行號、可重用資產、AES 對應、決策、限制、驗證下一步）。
- `tutorial-triage-summary.md`: 全冊覆蓋與熱點、方法論、工具選型、反證。
- `evidence-case.json` / challenge / audit：證據軸、反面 challenge 與 manifest。
