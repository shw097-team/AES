# 知識來源／檢索／文件理解 — 現地 fit-gap

版本：`2026.12.14-r1`｜性質：編制研究候選（SUPPORT），不是產品驗收。

## 1. 現地探針（2026-12-14，Windows）

| 能力 | 實際觀測 | 判定 |
|---|---|---|
| Native 檔案／精確搜尋 | `rg 15.2.0` 可用；Codex 內建檔案讀取可用 | AVAILABLE |
| Node 執行環境 | `node v24.19.0`、`npm 11.17.0` | AVAILABLE；QMD 要求 Node ≥22，但**未實測 QMD** |
| QMD | `where qmd` 無結果 | NOT_INSTALLED（CR06） |
| Docling | `python -c "import docling"` → `False` | NOT_INSTALLED（CR06） |
| Trafilatura | import 失敗；`httpx` 可用 | NOT_INSTALLED；僅受控 httpx 可用 |
| RAGFlow／既有 RAG | 無 endpoint、dataset、ACL 或 MCP 可讀回 | NOT_CONFIGURED（CR07） |
| 既有 KB / MCP | 本 Mission 未取得任何實際 connector 清單 | UNVERIFIED |

## 2. 角色與接縫

| 層 | 設計角色 | 本 Mission 狀態 | 後續驗證 |
|---|---|---|---|
| Session／附件 | 宿主可見檔案與上下文；以 file/session ID 定位 | 本 Mission 可讀 source 目錄 | 附件未掛載時記 MISSING，不以檔名猜內容 |
| 本地／專案 | 明示 root、rg、realpath containment | rg 可用；未建立產品索引 | 兩使用者／專案隔離 fixture；symlink/reparse 越界負測 |
| QMD | 本地混合檢索（BM25/vector/rerank） | 未安裝 | 精確 pin、中文 gold set、CPU/GPU 資源、collection 隔離 |
| Docling | 複雜 PDF／掃描／表格之結構化解析 | 未安裝 | 多頁 PDF、掃描頁、表格、繁體中文；保留 page map 與結構 JSON |
| 既有 RAGFlow／RAG | 大型持久知識；優先使用既有 read-only 服務 | 無 endpoint | 兩獨立 dataset、ACL、版本、備份／回復、費率 |
| 公開 Web | U1：GET-only、無 credential、30s、256KB、allow roots | 未執行任何 web 研究 | 逐 transport 負測；不符合即 SKIPPED |

## 3. 不可跨越的契約

1. **不搬家、不建全域知識庫**：CKRS 只在授權來源上發現與檢索，不把使用者資料集中成第二 canonical store。
2. **原文優先**：RAG 命中摘要不是原始文件；citation 必須能回到文件／chunk／頁／行。
3. **同源不等獨立**：原文件與其衍生索引（QMD／RAGFlow chunk）只算一個 origin。
4. **缺件不是零**：`NOT_CONFIGURED`、`UNAVAILABLE`、`ACCESS_DENIED`、`ERROR` 與 `NO_MATCH` 分開；缺 DB 不記 ZERO。
5. **安全是 transport 強制**：Skill 文字不能取代宿主 sandbox／ACL；公開 web 不因 hosted search 而自動豁免 U1。
6. **解析失敗要降級**：OCR 不可靠或 Markdown roundtrip 遺失頁碼時標 `PARTIAL`，不得捏造 locator。

## 4. 本次不可宣稱

- 不可宣稱 QMD／Docling／RAGFlow 已整合、已通過中文或 Windows 測試。
- 不可宣稱「三類來源」已完整實跑；本 Mission 只做設計與編制。
- 不可用小型 fixture 代表大型 KB recall／precision 或 ACL 已驗。
- 不可把外部 benchmark（DRBench 等）當作 CKRS 已跑結果。

## 5. 後續驗證（不施工）

1. CR06：以固定版本安裝 QMD／Docling 於隔離環境，跑中英混合、掃描、表格 gold set；記錄模型、CPU/GPU、索引隔離與解除安裝。
2. CR06：比對 Docling 結構 JSON 與原頁 locator；以 Markdown roundtrip 遺失案例作負測。
3. CR07：取得兩個真正授權的 read-only dataset，驗 ACL、No Match vs Unavailable、原始 locator 與版本。
4. CR05：對 hosted search／MCP／Firecrawl 逐項做 GET-only、redirect、SSRF、byte cap、timeout 與 auth 差量負測。
5. REQ06/09：建立兩個獨立 user/project fixture，證明 scoped run 只看到各自來源。
