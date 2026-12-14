# PACK03 · 架構、契約與宿主（CKRS-NATIVE-CONSTRUCTION）

## 組件

- **Native Codex host**：唯一通用 Agent 宿主；Loader、Session、Subagents、原生工具。
- **CKRS plugin**：三個 namespaced Skills 與單一私人套件；C01 先建 walking skeleton。
- **Source discovery**：依授權與相關性主動盤點 Knowledge／Memory／Web；9 roots 清冊。
- **Native/ripgrep**：精確搜尋與檔案定位；realpath/symlink 邊界。
- **QMD**：本地混合檢索（v2.9.0 候選）；只索引授權衍生文本。
- **Docling**：複雜文件解析；保留結構 JSON 與頁/儲存格 locator（v2.159.0 候選）。
- **MarkItDown**：FALLBACK 輕量轉換；只准 convert_local/convert_stream，禁 hosted 外送。
- **RAGFlow / existing RAG**：既有檢索服務；read-only 接線，使用使用者現有 endpoint/ACL。
- **Specialists**：Hyperresearch／ARIS 精選／last30days／Context7／Firecrawl／PaperQA2；逐項 registry，未准通道 SKIPPED。
- **RLM provider**：真遞迴子呼叫 provider（alexzhang13/rlm v1.0.0 候選）；需 sandbox/token cap/recursive trace。
- **Evidence layer**：SourceDenominator／Query／Snapshot／Disposition／CrossReference ledger、claim status 與來源獨立性。
- **Candidate Vault**：授權候選知識；重用時重驗 freshness；不冒充所有 KB。
- **PA-ASES**：建造工具與可選協作者；Compiler/OpenSpec/Git 接縫；非 Runtime 依賴。
- **Tooling registry**：sources/tooling.candidates.tsv 與 pins.json；class、pin、entry、deps、perm、task、case、status。
- **Subject manifest**：冷凍 spec/tasks/cases/DAG 的 canonical SHA-256；作 bundle target_ref 與 approval subject。
- **Construction gate**：三層閘門：施工就緒／切片就緒／產品驗收與發布；與正式 root 同件機器檢查。
- **Verifier**：support/verify_ambp.py 重算 digest、語義對帳、DAG 互斥、gate 同件與負測。

## 契約

- `Brief`：task_id、question、scope、authorized sources、as_of、budget、depth、output。
- `Root registry`：9 roots；每列 family、root_id、owner、scope、enabled、evidence_ref；未列即 SKIPPED。
- `Source coverage`：family、source_id、attempted、query_id、outcome、count、time、raw_ref、error、transport_policy。
- `Evidence`：id、source_id、origin_key、locator、timestamps、version/digest、excerpt、independence_group、raw_ref。
- `CrossReferenceLedger`：claim_id、agreement、disagreement、overlap、authority、freshness、provenance；不以票數裁決。
- `Claim`：support_refs、contrary_refs、challenge outcome、status、limits；單一來源不得標 VERIFIED。
- `TriSourceCoverageReceipt`：HIT/NO_MATCH/UNAVAILABLE/NOT_CONFIGURED/ACCESS_DENIED/ERROR/PARTIAL/SKIPPED/NOT_APPLICABLE 逐一記錄，不得互代。
- `Budget`：wall/token/cost/retry/subagent/experiment 六類；超限中止或降級並記原因；cancel_on 五條件。
- `Report`：scope、coverage、方法、findings、證據、alternative、recommendation、limitations、status。
- `RCA`：failure、version、repro、hypotheses、discriminating test、root cause or unknown、fix/regression handoff。
- `Improvement Proposal`：subject、issue、evidence、alternative、small delta、affected req/test、rollback。
- `Tooling candidate`：candidate_id、class、upstream、pin、entry、deps、perm、task、case、status、evidence；字面提及不算覆蓋。
- `Construction gate`：status READY/HOLD；execute_allowed；bundle_digest、subject_sha256、formal_root、ready_task；READY 需無 blocking 且 formal root 同件。
- `Formal subject`：target_ref = canonical subject SHA-256；approval.subject_sha256 相等；snapshot 容許 base_ref；不以 branch 名代替。
- `Verifier`：重算 member/bundle/content digest；spec THEN = case expected；trace/DAG/gate/import 語義；重算 hash 的篡改仍須被語義檢查拒絕。

## 宿主角色

- Native Codex：必要宿主與 Loader（讀回：codex-cli 0.164.0；r1 快照 0.177.4（漂移已記））
- PA-ASES private CLI：Blueprint Compiler 與施工閘門（讀回：pa-ases 0.1.0；source docstring 0.2.0（版本字串衝突已記））
- OpenSpec：唯一規格與 Tasks（讀回：2.0.0；上游 v2.4.1（pin 漂移已記））
- Git / GitHub：交付與公開讀回（Git 2.53.0；gh 未安裝；network 於交付時再驗）
- Hyperresearch / QMD / Docling / RAGFlow / specialists：可組合專業能力（UNVERIFIED／NOT_INSTALLED；逐項 registry 與 CR gate）
- RLM provider：真遞迴研究（MISSING provider；v1.0.0 候選；未接線）
