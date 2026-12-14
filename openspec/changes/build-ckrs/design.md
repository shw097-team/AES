# Design

## Context

CKRS 是獨立的 Composable Knowledge & Research Stack，由單一私人 Codex Plugin 交付；
PA-ASES 是建造工具與可選協作者，不是 Runtime 依賴。權威順序為：最新 Owner 明示 >
仍有效的 U1/U2 原意 > 合法採納的 CKRS 規格 > r1 與其他研究。

## Goals / Non-Goals

Goals：以 Native Codex 為唯一通用宿主；三個自有 Skill 入口；每次主動盤點
Knowledge／Memory／Web 三類來源；證據可定位、重大主張雙獨立來源；候選知識
不自行升格；同一工作單元只有一個 canonical writer；PA-ASES 可直接消費研究結果。

Non-Goals：不建新 Agent Runtime／OS、Provider registry、scheduler、第二 Tracker、
第二 RAG 平台、通用 crawler、Skill Loader、全域 cache 或第二 Compiler；不搬遷舊 FAR
實作；不為自舉預先升級 PA-ASES。

## Decisions

| 決策 | 裁決 |
|---|---|
| 宿主 | Native Codex：Skills、Session、Subagents、原生工具 |
| 封裝 | 單一 CKRS private plugin，三個 namespaced Skills |
| 來源 | 每次依授權與相關性查詢 Knowledge／Memory／Web；不建立全域知識庫 |
| 檢索 | Native/ripgrep 先行；QMD 本地混合；Docling 複雜文件；RAGFlow 既有服務優先 |
| 深研 | Hyperresearch scoped pipeline；失效時 Native 多源限域 |
| 證據 | 原生 artifact 優先；必要時薄 JSON 投影與 Schema 檢查；不投票裁決 |
| 記憶 | 授權候選 Vault；重用時重驗 freshness |
| 交付 | 官方 manifest／Loader、Git、原生測試、LKG；不另建資格平台 |

## Architecture

```text
Owner / PA-ASES / Other Projects
  -> CKRS plugin (research | knowledge-search | technical-investigation)
  -> Native Codex host (Skills, Session, Subagents, tools)
  -> Authorized source discovery (Knowledge / Memory / Web)
  -> Native + QMD + Docling + existing RAGFlow/MCP + specialists
  -> Evidence synthesis & verification
  -> Report / Knowledge Note / RCA / Improvement Proposal
  -> Candidate Vault / optional PA-ASES handoff
```

## Risks / Trade-offs

- CR05：U1 公開 GET-only／無憑證／30s／256KB 與現代 hosted search 的差量未關；
  未證通道 SKIPPED／UNAVAILABLE，不宣三通道完整。
- CR06/07：QMD/Docling/RAGFlow 的 Windows、中文、ACL 與資源未實測；能力標 LIMITED。
- CR04/08/09/10：Hyperresearch、RLM、背景、last30days/ARIS/Context7/Firecrawl 未驗；
  不以工具名冒充已用。
- CR01/03/11/12：宿主、目標 Repo、manifest/license、正式發布權面仍待現地讀回。

## Migration Plan

本 change 是 Greenfield 規格物化，不遷移舊 FAR 程式。舊 FAR 原件保留；新產品
只繼承意圖與需求。正式施工前凍結 exact set；需求增加走 CR，不刪案。

## Open Questions

- 正式英文全名、版本號與 product ID 待 Owner 採納。
- 是否採用 CI、具體 license/NOTICE 與發布權面待有權者裁決。
