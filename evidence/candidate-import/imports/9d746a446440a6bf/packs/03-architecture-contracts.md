# PACK03 · 架構、契約與宿主（CKRS-NATIVE-CONSTRUCTION）

## 組件

- **Native Codex host**：唯一通用 Agent 宿主；Loader、Session、Subagents、原生工具。
- **CKRS plugin**：三個 namespaced Skills 與產品組合語義。
- **Source discovery**：依授權與相關性盤點 Knowledge／Memory／Web。
- **Native/ripgrep**：精確原文搜尋與檔案定位。
- **QMD**：本地混合檢索候選；只索引授權衍生文本。
- **Docling**：複雜文件解析；保留結構 JSON 與原頁定位。
- **RAGFlow / existing RAG**：既有大型知識服務；read-only 優先。
- **Specialists**：Hyperresearch、ARIS、last30days、Context7、Firecrawl 按需組合。
- **Evidence layer**：Evidence Matrix、claim status、反證與來源獨立性。
- **Candidate Vault**：授權候選知識；重用時重驗 freshness。
- **PA-ASES**：建造工具與可選正式工程接手者；非 Runtime 依賴。

## 契約

- `Brief`：task_id、question、scope、authorized sources、as_of、budget、depth、output。
- `Source coverage`：family、source_id、attempted、query_id、outcome、count、time、raw_ref、error、truncated。
- `Evidence`：id、source_id、origin_key、locator、timestamps、version/digest、excerpt、independence。
- `Claim`：support_refs、contrary_refs、challenge outcome、status、limits；雙獨立支持才 VERIFIED。
- `Report`：scope、coverage、方法、findings、反證、alternative、recommendation、limitations、sources。
- `RCA`：failure、version、repro、hypotheses、discriminating test、root cause or unverified、fix、regression。
- `Improvement Proposal`：subject、issue、evidence、alternative、small delta、affected req/test、rollback、approval。

## 宿主角色

- Native Codex：必要宿主與 Loader（讀回：codex-cli 0.164.0）
- PA-ASES private CLI：Blueprint Compiler／可選工程接手（讀回：pa-ases 0.1.0）
- OpenSpec：唯一規格與 Tasks（讀回：2.0.0）
- Git / GitHub：版本與公開交付（Git 2.53.0；gh 未安裝）
- Hyperresearch / QMD / Docling / RAGFlow / specialists：可組合專業能力（UNVERIFIED（CR04/06/07/10））
