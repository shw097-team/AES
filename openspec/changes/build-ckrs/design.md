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

### r2 修補裁決（2026-12-14）

| 決策 | 裁決 |
|---|---|
| 施工閘門 | 拆成三層：施工就緒（README/規格/DAG/工具路徑）、切片就緒（C01 READY）、產品驗收/發布（G05–G08、正式 release）。前一層不得用後一層的未完成當阻斷。 |
| 正式主體 | 施工 Bundle 的 `target_ref` 是冷凍 spec/tasks/cases/DAG 的 canonical SHA-256（`support/subject_manifest.py`）；不用 branch 名或 delivery ref。 |
| 正式匯入 | approval 的 `subject_sha256` 必須等於 `target_ref`；snapshot 以舊 bundle digest 作 `base_ref`；正式 root 必須是新的隔離根。 |
| 寫域 | C01–C10 的 `write_scope` 以互斥子目錄表述；非祖先任務不得重疊。 |
| 工具選型 | `sources/tooling.candidates.tsv` 逐項列 class/pin/entry/deps/perm/task/case/status；`sources/pins.json` 分 local/upstream。字面提及不算覆蓋。 |
| U1 | 公開 web 仍 GET-only／無憑證／30s／256KB／allowed roots；last30days、Firecrawl、Context7 等 auth/POST/Write 能力未過 CR05 一律 SKIPPED。 |
| RLM | 必須是真遞迴 provider 與 recursive trace；分塊或大 context 不算 RLM。無 provider 時該能力 HOLD，不阻 C01。 |
| 驗證 | `support/verify_ambp.py` 除 digest 外，必須對 spec THEN/case expected、trace 外鍵、DAG cycle/互斥寫域、gate 同件、import member bytes 做語義檢查，並跑負測。 |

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

建置與交付鏈：

```text
sources.json + OpenSpec + cases + dag
  -> subject manifest (SHA-256) = bundle target_ref = approval subject
  -> pa_ases compile -> bundle -> bundle-info -> candidate import
  -> verify_ambp.py (digest + semantics + negative tests)
  -> formal import (approval + snapshot) -> [C01 blocking cleared + re-signed] construction-gate READY (current r5: HOLD)
  -> C01 READY (product tasks still NOT_RUN)
```

## Risks / Trade-offs

- CR05：U1 公開 GET-only／無憑證／30s／256KB 與現代 hosted search 的差量未關；
  未證通道 SKIPPED／UNAVAILABLE，不宣三通道完整。
- CR06/07：QMD/Docling/RAGFlow 的 Windows、中文、ACL 與資源未實測；能力標 LIMITED。
- CR04/08/09/10：Hyperresearch、RLM、背景、last30days/ARIS/Context7/Firecrawl 未驗；
  不以工具名冒充已用。
- 上述未驗只阻其切片或能力，不阻 C01 walking skeleton；各切片 PoC 與真入口在
  `sources/tooling.candidates.tsv` 有具名路徑。
- CR11 license/NOTICE 與 CR12 產品發布仍待有權者；不阻本輪「主用＋可執行施工」，
  但不得宣正式產品發布或 G05–G08 PASS。

## Migration Plan

本 change 是 Greenfield 規格物化，不遷移舊 FAR 程式。舊 FAR 原件保留；新產品
只繼承意圖與需求。正式施工前凍結 exact set；需求增加走 CR，不刪案。

## Open Questions

- 正式英文全名與 product ID 的 Owner 最終確認（目前沿用 working title）。
- 是否採用 CI、具體 license/NOTICE 與正式發布權面待有權者裁決。

### r3 JIT 微重構裁決（2026-12-16）

| 決策 | 裁決 |
|---|---|
| 治理分層 | L0 硬不變量（路徑／SSRF／GET-only／schema／副作用 default-deny）常駐；L1 風險分診；L2 深驗（雙來源、challenge、JIT 核准）僅事件觸發；L3 自適應軟預算與熔斷。 |
| 預設可用 | 不預設 cost/subagent/experiment=0 EXHAUSTED；預設軟預算，超軟閾值才暫停並請求 JIT 擴額或降級。 |
| 來源分層 | Tier-1 官方標準域（rfc-editor／datatracker／openid／nist／owasp）預准；Tier-2 JIT 單次授權（TTL＋範圍）；Tier-3 拒絕；U1 GET-only／無憑證／30s／256KB／SSRF 規則不變。 |
| 驗證快取 | 複合鍵 `(claim_digest, policy_version, independence_pair, source_hash, locator)` 快取已驗 claim，受 TTL 與新反證失效；未觸發者標 DEFERRED（≠PASS、≠失敗、≠LIMITED 樣本）。 |
| 收據 | 三層分離：每次研究 coverage receipt／source_locator；local exact-set receipt；發佈／CI gate 完整同件收據。 |
| 分母 | 32 REQ／64 scenario／64 case／C01–C10 不變（原位修訂、不刪案、不擴分母）。 |

### r5 升級修補裁決（2026-12-17）

| 決策 | 裁決 |
|---|---|
| 評測與成本軌 | 先 fresh empirical baseline（native/current）→凍結 target/deficits→再跑同 protocol 三臂；正式矩陣為 ≥48 tasks、S1–S4、每 task×arm ≥2 repeats；source root 未驗、缺格、fixture/TEST_ENV_ONLY、小樣本皆不得 `UPGRADE_EFFECTIVE`。standard 預設 ≤1.0x；`high_allowance` 執行前 opt-in，2x/2.5x/3x，>2x 需 extension_authorization，跨軌禁互宣。 |
| Web-Muse JIT+ 移植 | 只薄採：operator-fed intake 證據分類、來源品質宣告與 material primary/independent 支撐、同 publisher/mirror 合併、自報／無錨點 ledger 降格、fail-closed 核心不可 waive、相對成本倍率。不移植：第二 Runtime／ledger／CLI、operator 自批 Owner／Tier-1、固定八章節／50–90 搜尋／30–60 開頁／15 分鐘／層級 waive 配額、可選 `source_quality_gate` 繞道。 |
| 來源與追溯 | N11／W16／W17 登錄 sources、registry、traceability 與反向表；雙向 set/count/orphan 由 verifier 檢查；N6 與 sources 定義一致；tooling 45 列逐列 pin_ref 對應 pins，參考型不得冒充產品已驗。 |
| C01 施工前置 | r5 gate 維持 `HOLD`（`execute_allowed=false`，ready_task C01）；blocking 為 C01 前必須完成之事項：由 Owner／delegated operator 以保留 lineage 的受控 fast-forward 將 product/c01 對齊 v0.2.2 `4199fbf`（tree `ba6f768c…`；r5 不改 product）；同步產品 verifier／expected 為 r5 並修 C01 loader cache race；C10 前取得 fresh／foreign review receipt；wrapper 未具 lock／extend-budget 前僅監督式執行；blocking 解除並重簽 gate／approval／formal root 後才可轉 READY。 |
| 本輪邊界 | 只改 CKRS_AMBP 與研究／交付證據；不執行 C01–C10、不改 CKRS 產品或 PA-ASES 本體、不宣正式 release／G08；產品驗收與 g05_g08 保持 NOT_RUN。 |

### r6 閘門分層與獨立複審自動化裁決（2026-12-17）

| 決策 | 裁決 |
|---|---|
| 唯一 Owner | Owner 仍為最終授權與正式採納主體；fresh reviewer、exact-set、live-scope 收據只是證據閘門，不構成第二 Owner。Owner 不需親自簽收或手工製作 receipts。 |
| 複審責任 | 執行流程以 host-native `fresh_subagent` 新上下文編排獨立 reviewer（`reviewer_id != author_id`），封存行為集 receipt、逐案 review data、transcript、host rollout；Maker 可組裝引用 receipt，但不得代寫 reviewer verdict／檔案或自簽。 |
| exact-set | 64 案 exact-set receipt 由產品 `delivery/ckrs_exact_set.py` 驗證時本地產生；不是 Owner 事先交付項目。 |
| live-scope | Native E2E／fanout／RLM／background／live-KB／QMD／mature-parser 等 live-scope receipts 條件化，只對應能力或 G05–G08 宣稱，不一律列為 C10 基本 exact-set 前置。 |
| 閘門分層 | `construction-gate` 的 `READY` 只代表工程施工接縫已授權可用；C01–C09 施工就緒與 C10 獨立驗收分欄；C10 缺 fresh reviewer receipt 時回結構化 C10 HOLD，不把 C10 驗收待辦誤報為整體施工尚未就緒。 |
| HARNESS+LOOP | 正式修補包含 RED→GREEN、原生測試、fresh-context 複審、RCA、回歸與可回滾交付；不自簽、不造假 rollout、不以 live-scope 全部收據嚇阻或轉嫁 Owner。 |
| 分母 | 維持 32 REQ／64 scenario／64 case／C01–C10；原位修訂 REQ-CKRS-27/28/31/32 與 8 個案例 expected。 |

### r7 live-scope 條件化正式修補裁決（2026-12-17）

- r6 行為集實跑發現：12 個 live-scope 能力案例在 receipt 未設定時仍直接 FAIL，與 r6「live-scope 僅能力條件化、不列 C10 基本前置」不一致。
- r7 原位修訂這 12 案 expected 為兩分支：有有效 receipt 時維持嚴格真能力驗證；無 receipt 時本地 contract smoke 仍真跑，回傳 `EXPLICIT_CAPABILITY_SCOPE_LIMITED`，不宣該能力已驗或 G05–G08，且不得 skip／echo／冒充 PASS 能力。
- 維護 C10 基本 exact-set 可誠實結案，同時不降級真實 live 能力主張；維持 32 REQ／64 scenario／64 case／C01–C10。
