# AES 全棧全內鏈「原意分析與保存」升級修補方案

> 狀態：**研究交付／候選升級方案**，不是已套用產品修复，也不是 canonical AMBP 升格。  
> Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。  
> 本方案不指定產品 SemVer；版本列車與任何 release 均由 Owner 另行決策。

## 1. 目的與非目標

### 1.1 目的

把「原始 Owner 原意 → 判讀/抽取 → 正規化需求 → Goal/Plan → REQ/DAG/AC → Oracle/Receipt → 文件/交接」建立成可驗證的語義保真鏈，令下列情況 fail-closed：

- 沒有原始證據的 synthesized/agent prompt 被標成 `OWNER_EXPLICIT`；
- 摘要、改寫、拆分、壓縮、redraft 無記錄地取代原文；
- Owner 的 MUST/MUST_NOT、priority、禁止事項、freeze/candidate 邊界在規格或 handoff 中丟失；
- 同一 REQ id 的文字被語意改寫，但 affected task/AC/recompile 未更新；
- 結構 digest、版本字串、存在性檢查或 visible tests 被當作原意已滿足。

### 1.2 非目標

- 不新增第四 runtime、第二 scheduler、第二 canonical writer 或新常駐 planner。
- 不把研究原型 `candidate/intent_fidelity_v1.py` 當產品模組安裝；它只是候選契約的可執行鑑別器。
- 不自動修補、改寫或升格 `AMBP/r14`、`AMBP/r15` 歷史、舊 tags/ZIP、receipts 或 Owner 未授權的產品 repo。
- 不以 hash／embedding similarity／digest 等同語義 entailment。
- 不指定固定版本號、固定 REQ 數、固定 gate 數；Owner 提案與 AI 設計必須以 decision record 分開。

## 2. 設計原則（外部研究交叉比對）

| 原則 | 來源 | 對本方案的含義 |
|---|---|---|
| Verbatim Intent Anchor | S01 arXiv 2612.14807（2026-12-09）；S05 arXiv 2612.35810（2026-12-21） | Owner 原話是版本化、不可變、第一級資料，不是可被摘要覆蓋的 prompt 文字。 |
| Lossy Projection Ledger | S02 arXiv 2612.09551（2026-12-06/12-18）；S08 arXiv 2612.38031；S09 arXiv 2612.17115；S12 LangChain Memory | 摘要、改寫、拆 session、clarification 都必須是明示投影，帶遺漏／新增／假設記錄。 |
| Semantic Entailment ≠ Digest | S03 arXiv 2612.37100；S07 arXiv 2612.16085；S06 arXiv 2612.36177 | hash 只證完整性；visible tests 只證代理指標。每條 clause 要有 semantic alignment 與 clause-level evidence。 |
| Change-Triggered Revalidation | S02；S14 GitHub `Sam-wiz/silent-contract-drift`；S15 GitHub ReqSeq | Owner/需求文字變更時，以內容 diff 自動找受影響 plan/task/AC/Oracle/Oracle stale，不能只靠 ID delta 或 agent 自願重讀。 |
| Scope-aware Memory / Handoff Provenance | S11 LangGraph Persistence；S12；S13 Interrupts；S15 | checkpoint/記憶是 state，不是原意證明；handoff 必須含 intent capsule＋digest，而非只給連結。 |
| Independent Review＋Critic | S04 arXiv 2612.37939；S10 arXiv 2612.36092 | reviewer 同時看原文與派生證據；使用者的拒絕／轉向文字是新 revision 來源，不可只留 approve/reject boolean。 |

## 3. 建議的單一權威邊界（不新增 runtime）

| 權威資料 | Owner repo/module | 消費者 | 禁止 |
|---|---|---|---|
| `AES_INTENT_FIDELITY_LEDGER`、OIRP anchor/atom、projection、semantic-delta | **AES-PA-ASES** `src/pa_ases/oirp_v1.py`＋`compiler_v1.py` | AES Goal/Plan/研究 adapter、CKRS evidence verification（經 JSON contract） | AES 不得在 `src/aes/*_v1.py` 重寫 intent parser；CKRS 不得在 production import PA |
| GoalCard/PlanRevision 的 ledger binding、full-scope gate、review admission、handoff capsule | **AES** `orchestration.py`/`plan_registry.py`/`full_scope.py`/`stages_v1.py`/`research_adapter.py`/`cli.py` | n/a | 不以第二套「intent json」繞過 PA 編譯器 |
| `EvidenceSpan`、quote-bound `semantic_alignment`、`semantic_pass=false` 契約 | **AES-CKRS** `knowledge_v1.py`/`r5_contracts.py`/evidence module | PA OIRP 編譯、AES review｜僅共用 JSON schema/contract，不跨 runtime import | CKRS 不改寫 canonical intent；AES 不把 CKRS 四軸 receipt 當自動真值 |

> **重用優先：** `AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:199-290` 已有 `EvidenceSpan`（quote/locator/line range/sha256）與 raw substring 驗證；`r5_contracts.py:579-625` 已有 quote-bound `semantic_alignment` 軸。PA `oirp_v1` 應沿用同一 JSON 欄位語意，而不是另造第四套證據格式。

## 4. 候選資料契約（名稱可 additive 版本化）

### 4.1 `IntentAnchor`（內部完整原文證據）

| 欄位 | 必要 | 驗證 |
|---|---|---|
| `anchor_id` | 是 | 穩定 ID |
| `source_kind` | 是 | `VERIFIED_OWNER_TURN` / `SYNTHESIZED` / `INFERRED_PROPOSAL` |
| `authority` | 是 | `OWNER_EXPLICIT` 只可配 `VERIFIED_OWNER_TURN`；AI proposal 不可佔用 Owner 欄位 |
| `verbatim_text` | 是 | 原文，不以摘要替代；可做 credential/PII redaction，但須記錄 redaction 範圍 |
| `text_sha256` | 是 | 對 `verbatim_text` UTF-8 bytes 的 sha256 |
| `locator` | 是 | 精確 `session:<id>/<timestamp>` 或 `turn:<index>`；不是「前輪研究」模糊字串 |
| `evidence` | `OWNER_EXPLICIT` 必要 | `{path, sha256, locator, session_id, turn_index}`；必須命中**host/config 預先釘選的 trusted evidence pin**（ledger 不得自帶或自證 pin），sha 相符且 quote 與原文相符 |
| `session_id` / `timestamp_utc` | 是（production） | 對應原始 transcript／Owner 上傳文件；`turn_index` 必須與 locator 和來源 row 一致，row speaker 必須是 Owner |
| `redaction` | 有則必填 | 欄位、原 range hash、redaction policy |

**Trusted ingest 邊界：** production 的 trusted pin 必須由 host/owner 配置或不可變 raw transcript importer 提供（例如 raw rollout file sha＋parser 版本），不接受 evidence_root 下任意自洽 JSON 自證。研究原型以 harness 外部傳入 pin 驗證此機制，但這仍只是 `TEST_ENV_ONLY`，不得當宿主認證。

**Fail codes：** `INTENT_SOURCE_UNVERIFIED`、`INTENT_EVIDENCE_NOT_TRUSTED`、`INTENT_EVIDENCE_DIGEST_MISMATCH`、`INTENT_EVIDENCE_LOCATOR_INVALID`、`INTENT_EVIDENCE_SESSION_MISMATCH`、`INTENT_EVIDENCE_TURN_INDEX_MISMATCH`、`INTENT_EVIDENCE_SPEAKER_NOT_OWNER`、`INTENT_EVIDENCE_QUOTE_MISMATCH`、`INTENT_AUTHORITY_LAUNDERED`。

### 4.2 `IntentAtom`（可強制覆蓋的義務原子）

| 欄位 | 必要 | 驗證 |
|---|---|---|
| `atom_id`, `anchor_id` | 是 | 參照存在的 anchor |
| `quote` | 是 | 必須是 anchor `verbatim_text` 的精確連續 substring |
| `obligation_type` | 是 | GOAL / CONSTRAINT / PROHIBITION / PRIORITY / NON_GOAL / ACCEPTANCE / DEFINITION / PROCESS / PREFERENCE |
| `modality` | 是 | MUST / MUST_NOT / SHOULD / MAY；與來源 modal 不得靜默漂移 |
| `priority` | 是 | Owner priority 與分析師 severity 分欄，如未區分須註明 |
| `authority` | 是 | OWNER_EXPLICIT 只可繼承 verified Owner anchor；AI choice 用 REVIEWED_INFERENCE / AI_PROPOSAL＋decision_ref |
| `status` | 是 | ACTIVE / SUPERSEDED / EXCLUDED；SUPERSEDED 必有 `superseded_by` 指向 ACTIVE atom；EXCLUDED 必有 authority ref |

**Fail codes：** `INTENT_QUOTE_NOT_VERBATIM`、`INTENT_MODALITY_INVALID`、`INTENT_SUPERSEDES_UNKNOWN`、`INTENT_EXCLUSION_UNAUTHORIZED`。

### 4.3 `IntentProjection`（有損投影帳本）

| 欄位 | 必要 | 驗證 |
|---|---|---|
| `projection_id` | 是 | 穩定唯一 ID |
| `downstream_kind`, `downstream_id` | 是 | 例如 `GOAL_CARD_OBJECTIVE`/`G-...`、`AMBP_REQUIREMENT`/`REQ-AES-...`、`ACCEPTANCE_CASE`/`AC-...`、`PLAN_TASK`/`T...` |
| `text` | 是 | downstream artifact 的實際文字（不是只摘要） |
| `source_atom_ids[]` | 是 | 至少一個 Active atom |
| `disposition` | 是 | PRESERVED / NARROWED / BROADENED / TRANSFORMED / DEFERRED / OMITTED |
| `loss_descriptor` | 非 PRESERVED 必填 | `{change_kind, drift_codes[], rationale, semantic_review_ref}` |
| `owner_authority_ref` | 弱化/反轉/省略/延後必填 | 指向 Owner decision/CR/receipt；AI 不得自批 |
| `semantic_review_ref` | 非 PRESERVED 必填 | 獨立 review 或外部 entailment check；未執行只能 `NOT_PERFORMED`/HOLD，不可假 PASS |

**規則：**

- `PRESERVED`：`text` 必須**恰等於**來源 atom(s) 的原 quote 按順序串接（空白正規化只作用於換行）；「保留 quote 但外加矛盾句／新增義務」為 `INTENT_PRESERVED_CONTRADICTION`，quote 被改寫／摘要為 `INTENT_SILENT_PARAPHRASE`。標籤／說明文字應放獨立 `projection_label`，不得混入 downstream 宣稱文字。
- 任何非 `PRESERVED`：必須有 `loss_descriptor` 與明示的 `drift_codes`；偵測到 MUST/MUST_NOT 丟失、SHOULD 弱化、義務新增或極性反轉時，實際偵測 set 必須被 `drift_codes` 完整聲明，且需 owner authority（任何 modality/polarity/strength drift 都需 Owner），否則是 `INTENT_DRIFT_NOT_DECLARED` / `INTENT_LOSSY_PROJECTION_UNAUTHORIZED`；未知 drift code 為 `INTENT_DRIFT_CODE_UNKNOWN`。合法 lossy projection 要有 owner-authorized positive control。
- 每個 Active atom 至少被一 projection 覆蓋；未覆蓋為 `INTENT_OBLIGATION_UNMAPPED:<atom_id>`。
- 每個 Owner prompt 至少產生一 anchor；本次 SESSION 的第一個 Owner 指令及中途 correction 必入帳。`required_locators` 由 host/controller scope 提供（不是 ledger 自己說有），缺少 verified anchor 即 `CURRENT_OWNER_INTENT_MISSING:<turn locator>`；研究原型已有此 validator 與 mutant。

### 4.4 `SemanticDelta`（取代 ID-only delta 的不足）

輸入：`base_sources`、`new_sources`、可選 change。

比對至少：

- requirements：added / removed / **same-id text_changed**；
- acceptance cases：added / removed / expected_changed；
- turns：added / removed / text/role/supersedes changed；
- non_goals：added / removed；
- atoms/projections：quote/modality/priority/disposition 變化（production 版本）。

**原型範圍：** 本研究 `intent_fidelity_v1.semantic_delta` 已實作 requirements text、AC expected、turns、non_goals 的 semantic diff；atoms/projections diff 明列 production IC-03，不宣稱 prototype 已完全覆蓋。

任一語意變化：

- `requires_recompile=true`；
- changed requirement 必須有 task mapping 與 AC mapping，否則 `INTENT_DELTA_TASK_UNMAPPED` / `INTENT_DELTA_CASE_UNMAPPED`；
- affected tasks 依新 DAG 做 downstream closure；若 affected cases 空 → `INTENT_DELTA_CASE_SET_EMPTY`。

## 5. 檔案級修補藍圖與原子 Change Units

| CU | Owner repo / 主檔 | 改動 | 依賴 | 驗收與回滾 |
|---|---|---|---|---|
| **IC-01** Intent anchor ingest | `AES-PA-ASES/src/pa_ases/oirp_v1.py`、`cli.py`、`tests/test_*intent*` | `ingest_sources(..., evidence_root, trusted_evidence)` 新增 trusted pin、session/turn/speaker/quote/sha 驗證；pin 由 host/config 或不可變 raw importer 提供，非 ledger 自帶；legacy sources 只可得 `LEGACY_UNVERIFIED` ceiling；`explicit` 無 trusted evidence 不得計 owner_explicit。輸出 ledger schema_version=1 或後續 additive version 與 digest。 | — | positive verified anchor PASS；B02/B05/forged explicit/self-consistent fake evidence FAIL。回滾：移除新欄位/函式與 tests，舊呼叫仍讀 legacy 但不可宣稱 verified。 |
| **IC-02 Atoms & projection validator** | `AES-PA-ASES/src/pa_ases/oirp_v1.py`、`compiler_v1.py`、`compiler.py::_pack01/_pack02` | 新增 `atoms[]`、`projections[]`、`validate_projection_map`、`validate_current_owner_intent`；PACK01/02 保留全原文並附 atom/projection 表格；PRESERVED 必須恰等於 quote(s)，quote 外加矛盾句 fail；lossy 需 loss descriptor、完整 drift_codes、review/owner auth。 | IC-01 | positive＋owner-authorized lossy positive control PASS；19 類負測（見 §7）全抓。回滾：移除 additive schema/validator；舊 bundle 仍可讀但只能 legacy ceiling。 |
| **IC-03 Semantic delta / REVISE guard** | `AES-PA-ASES/src/pa_ases/oirp_v1.py::delta_impact`、`compiler.py::revise`、`compiler_v1.py::compile_path_receipt` | 保留舊 `delta_impact` 相容；新增 `semantic_delta(base,new_sources,change)`（毋須 caller 枚舉 ID）；`REVISE` 要求 semantic delta 無 unmapped；同 ID 文字變更必須重編／重跑受影響 cases；production 再加 atoms/projections diff。 | IC-02 | B03 合約對照：metadata-only call miss vs declared-ID positive control；candidate same-ID delta 回 true 並擋 unmapped。回滾：舊 ID delta 保持 legacy、新 gate 可關但限 `LEGACY_UNVERIFIED`。 |
| **IC-04 Goal/Plan/Request intent binding** | `AES/src/aes/orchestration.py::validate_goal_card`、`plan_registry.py`、`research_adapter.py::create_request` | GoalCard 必填 `intent_ledger_digest`、`intent_projection_id`；objective 必須等於 projection text；PlanRevision/TaskSpec 綁 ledger/projection IDs；ResearchRequest 的 question 必為 projection 或明示 derived_from＋loss。 | PA IC-01/02 | B01 反例在 AES validator FAIL；正例 PASS；research request mismatch FAIL。回滾：舊欄位缺省時 `INTENT_BINDING_MISSING`/legacy diagnostic，不得 PASS；移除新增欄位即回舊結構。 |
| **IC-05 Full-scope / doctor / review / handoff gates** | `AES/src/aes/full_scope.py`、`stages_v1.py`、`cli.py`、`src/aes/research_adapter.py` | scope/oracle/ledger/review 綁 `intent_ledger_digest`；`validate_scope_contract` 驗 active atoms coverage；`evaluate_execution` 要求 scope outcome statement = projection text；review 需 `intent_fidelity` 軸或 `NOT_PERFORMED`；handoff 需自足 `HandoffIntentCapsule`（原文錨點/active MUST/NOT/freeze/decision pending/digest）。 | IC-02/04 | 對 r15 的 O-R15 假 explicit 必須 DUPLICATE/AUTHORITY_INVALID；link-only handoff FAIL；B04 semantic inject/reseal FAIL。回滾：保留舊 receipt 為 legacy viewer；撤回新 gate 只可降 claim ceiling。 |
| **IC-06 CKRS quote/semantic alignment consumer** | `AES-CKRS`（不改 canonical intent）：`plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py`、`r5_contracts.py`、research/evidence command consumer | 接受 PA ledger 的 JSON `EvidenceSpan` 相容欄位做 quote-bound semantic check；`semantic_pass` 永遠不得由 structural 強制 true；回傳 `NOT_PERFORMED/OK/INVALID` 與 basis。 | IC-01/02 | 缺 quote / hash mismatch / wrong source => DENY；`aligned` 僅為 declared quote-bound，不得升格 semantic truth。回滾：移除新 consumer adapter，既有 evidence-verify 不改。 |
| **IC-07 專屬測試與 harness** | `AES-PA-ASES/tests/`、`AES/tests/`、`AES/v1/tests/`、`AES-CKRS/plugin-dist/ckrs/tests/`；研究 run harness | 將本 run 6 baseline probes、19 exact-error-set mutants、two positive controls 轉為產品 required cases `R-INTENT-01..`；加入 trusted raw importer fixture、quote-preserving contradiction、OBLIGATION_STRENGTHENED、wrong drift_codes、forged self-consistent evidence、CURRENT_OWNER_INTENT_MISSING；再加入跨 repo installed-only E2E：clean HOME＋real CLI、handoff roundtrip、legacy r15 retro-audit、concurrent dirty WIP。 | IC-01..06 | baseline RED／修補 GREEN／negative all caught；不得只跑 synthetic；0 skip。回滾：tests additive revert，不得刪除舊 exact-set/Oracle。 |
| **IC-08 Additive AMBP candidate & handoff migration** | `AES/AMBP`（只讀歷史；新 candidate revision under owner-authorized clean worktree）、`research/.../HANDOFF` | 依 Owner 授權後才新增 additive candidate：納入 `intent_fidelity` REQ/AC/DAG、scope 規則、release gate 接線；寫 `HandoffIntentCapsule` 與 migration report；不改 r14/r15 歷史 bytes。 | IC-01..07 | Owner 簽署、clean baseline、preflight READY、compile 6-member valid、fresh review ACCEPT；無簽署即 HOLD，不改產品。回滾：不升格 candidate，維持 frozen，不重寫歷史。 |

## 6. 產品 gate 接線（最小、可執行）

1. **`pa_ases oirp-v1 --verify --evidence-root ... --trusted-evidence <host-pinned manifest> --require-locator turn:2,turn:3`**：產 `IntentFidelityLedger`、`IntentProjectionValidation`、`CurrentOwnerIntentCoverage`；trusted pin 由 host/config/importer 提供，不得由 ledger 自填。不合法 exit 2，receipt 含 ledger digest、errors、claim ceiling。
2. **`compiler_v1.validate_bundle_v1`**：六 member 完整性之外，若 bundle 宣告 `intent_ledger_ref/digest`，必須驗 ref 存在、digest 一致、PACK01/02 中 active atoms 全對應；有 active atoms 未覆蓋 → FAIL。
3. **AES `validate_goal_card`**：呼叫/讀回 PA ledger digest（經 JSON artifact，不 import PA），拒 `INTENT_LEDGER_DIGEST_MISMATCH`、`INTENT_GOAL_PROJECTION_TEXT_MISMATCH`；`plan_registry.revise` 將 `semantic_delta` digest 寫入 PlanRevision，content diff 必 stale 舊 acceptance。
4. **`full_scope.evaluate_execution`**：既有 `SOURCE_OUTCOME_STATEMENT_MISMATCH` 強化為比對 projection text（不能只比 `sources.json` 自填 REQ）；scope contract 新增 `intent_ledger_digest` 並核 active atom coverage。
5. **`aes doctor` / `aes runtime-status`**：報告 `intent_fidelity: UNVERIFIED_LEGACY | VALID | FAIL`；`UNVERIFIED_LEGACY` 不阻舊讀取，但不得產生 `VERIFIED`/`ACCEPTED` 新 receipt。
6. **Review admission**：`stages_v1` 加 required profile/axis `intent_fidelity`；reviewer raw 必須列 atom→projection 對照與 `semantic_alignment.status`，無執行的 axis 只能 `NOT_PERFORMED`；`ACCEPT` 不得在 `CURRENT_OWNER_INTENT_MISSING`/active orphan 存在時成立。
7. **Handoff**：任何 `HANDOFF.md`/new-session prompt 由 `HandoffIntentCapsule` 生成或驗證；link-only 為 `HANDOFF_INTENT_CAPSULE_MISSING`。

## 7. 必要回歸案例（把本次 harness 產品化）

### 7.1 Baseline false-green → 修補後 required fail

| Case | Baseline 實測 | 修補後 required code |
|---|---|---|
| B01 矛盾 GoalCard objective | `validate_goal_card` 接受並回 hash | `INTENT_LEDGER_DIGEST_MISMATCH` / `INTENT_GOAL_PROJECTION_TEXT_MISMATCH` |
| B02 synthetic turn 自稱 Owner explicit | `ingest_sources` ok=true、count=1 | `INTENT_SOURCE_UNVERIFIED` / `INTENT_AUTHORITY_LAUNDERED` |
| B03 API 無 new_sources 參數的 caller-contract 缺口 | metadata-only call 回 `requires_recompile=false`；正對照以 `requirement_ids=["REQ-1"]` 回 true 並映射 T1/AC-1 | `semantic_delta(base,new,change)` 不待 caller 枚舉 ID，回 requires_recompile=true 並擋 `INTENT_DELTA_TASK_UNMAPPED` / `INTENT_DELTA_CASE_UNMAPPED` |
| B04 重封 bundle 注入相反 Owner 指示（結構 validator 本無 semantic 參數） | `validate_bundle_v1` 仍 ok=true；只證明 bundle-validation 邊界缺 ledger-bound semantic gate | 外層 ledger-bound gate 要 fail；bundle-only validator 只能標 legacy/unbound，不得稱 intent-valid |
| B05 r15 三條 O-R15 無原始 Owner message／locator | 全 rollout 7 則 Owner-authored；本 run 4-turn 窗口樣本；r15 35 turns 全無 locator/sha，3 條仍 explicit Owner | `CURRENT_OWNER_INTENT_MISSING`、`INTENT_SOURCE_UNVERIFIED`、`INTENT_EVIDENCE_NOT_TRUSTED`；不得 retroactively 當 Owner explicit |
| B06 REQ 只有 `{id,text}`、無 quote/atom | 146 reqs 無 quote 欄 | `INTENT_REQUIREMENT_QUOTE_BINDING_MISSING` |

本研究 prototype 已把 B01–B06 重現為 baseline RED（pinned HEAD subtree import），並以 candidate 函式層 GREEN／19 exact-error-set negative mutants caught 驗證判別力。這不是產品 E2E 或 handoff roundtrip；詳見 `evidence/intent-fidelity-harness-result.json`。

### 7.2 追加產品級 required cases（建議 ID）

- `R-INTENT-01` forged Owner explicit（no evidence）→ fail。
- `R-INTENT-02` evidence sha/locator/quote 任一不符 → fail。
- `R-INTENT-03` verbatim quote 改寫／摘要成 PRESERVED → `INTENT_SILENT_PARAPHRASE`。
- `R-INTENT-04` 少一條 Active atom projection → `INTENT_OBLIGATION_UNMAPPED`。
- `R-INTENT-05` MUST/MUST_NOT 弱化／反轉，未 owner authority → `INTENT_LOSSY_PROJECTION_UNAUTHORIZED`。
- `R-INTENT-06` same-ID requirement text change，未重編 tasks/cases → fail。
- `R-INTENT-07` GoalCard objective 不屬 ledger projection／stale digest → fail。
- `R-INTENT-08` 新增/更新 Owner correction 未 supersede 舊 active assumption → fail。
- `R-INTENT-09` Owner freeze/candidate-only 規則丟失 → `CANDIDATE_FREEZE_DRIFT`（與歷史 IP-R04 相容）。
- `R-INTENT-10` handoff link-only／capsule digest mismatch → fail。
- `R-INTENT-11` AI proposal（版本號/額外 gate/固定配額）被寫進 mandatory expected 但無 Owner decision → fail。
- `R-INTENT-12` legacy r15 sources 經新 gate → 不得回傳 `ACCEPTED`；只可 `UNVERIFIED_LEGACY`（read-only）或修訂為 candidate。
- `R-INTENT-13` positive roundtrip：owner verified prompt→atoms→Goal/REQ/AC/Plan→handoff→new session readback → PASS。
- `R-INTENT-14` clean HOME installed-only E2E 使用新 receipt 且無 workspace PYTHONPATH → PASS。
- `R-INTENT-15` 保留 quote 但外加矛盾句 → `INTENT_PRESERVED_CONTRADICTION`。
- `R-INTENT-16` `OBLIGATION_STRENGTHENED` / 錯誤或空 `drift_codes` 未 Owner 授權 → `INTENT_DRIFT_NOT_DECLARED` + `INTENT_LOSSY_PROJECTION_UNAUTHORIZED`。
- `R-INTENT-17` 自洽偽造 evidence file 但不在 trusted pin → `INTENT_EVIDENCE_NOT_TRUSTED`。
- `R-INTENT-18` 缺 current Owner prompt / required locator → `CURRENT_OWNER_INTENT_MISSING`。
- `R-INTENT-19` owner-authorized lossy projection positive control → PASS（避免把所有 lossy 都拒絕的 false deny）。

## 8. 遷移順序與 Owner gate

1. **本 run 凍結**：保留 `candidate/intent_fidelity_v1.py`、harness、evidence、lane reports；不改產品 repo／AMBP。
2. **Owner 決策**：決定是否授權 additive candidate（不先指定 SemVer）；Owner 簽署 decision record 後才可在 clean worktree 開分支。
3. **Phase A（PA）**：先實作 IC-01..03 與 unit tests；legacy readers 保持可用但降 ceiling。
4. **Phase B（AES）**：接 IC-04..05；對現有 r14/r15 以 `UNVERIFIED_LEGACY` 方式回報，不追溯偽造 evidence。
5. **Phase C（CKRS）**：接 IC-06；確保不改 CKRS canonical semantics，不讓 `semantic_pass` 被 structural 代填。
6. **Phase D（tests/E2E）**：IC-07；跑 baseline RED→post GREEN、negative mutants、installed-only temp HOME、rollback/LKG。
7. **Phase E（AMBP candidate/release）**：IC-08；fresh review 0 blocking；無 Owner release grant 時保留 sealed HOLD，不宣稱 published。

### Schema versioning／舊 artifact 相容

- 新 ledger/schema 用 additive `schema_version`（研究原型 v1）；新增欄位不得改寫既有 `AES_V1_OIRP_LEDGER` 欄位語意。舊 `sources.json`／bundle 缺 `intent_ledger_ref` 時，新 reader 回 `UNVERIFIED_LEGACY`，只可作 read-only viewer，不可產生新 `ACCEPTED`/`VERIFIED` receipt。
- 舊 reader 只讀舊欄位時，可讀取新 artifact 的 legacy projection（忽略 additive 欄位），但必須記錄 `intent_binding_ignored=true` 與降 ceiling；不得反過來把 legacy artifact 當新 verified。
- Migration 必須是獨立 additive command/receipt（例：`pa_ases intent migrate --from <legacy-sources.json> --out <candidate-ledger.json> --evidence-root <trusted-root> --trusted-evidence <host-manifest>`）；結果只標 `CANDIDATE_MIGRATED_NEEDS_OWNER`，無 raw evidence 的 turn 永不自動升級成 `OWNER_EXPLICIT`。
- 正式施工前需有 schema compatibility matrix（舊 reader×新 artifact、新 reader×舊 artifact、新 reader×新 artifact）與 migration roundtrip receipt；未提供前不得切換 required gate。

### Rollback

- 各 IC 以單一 additive commit/feature gate 可 revert；不得重寫歷史 tag/ZIP/r14 bytes。
- 若新 gate 造成 false deny，回舊版只可作 `LEGACY_UNVERIFIED` viewer，不能把 `VERIFIED`/semantic PASS 的舊 receipt 洗回有效。
- Installed cache 問題以 LKG 安裝還原；未取得 grant 不推送 remote。
- 任何 rollback 需重新跑 baseline RED（確認仍會抓到舊缺陷）與新 gate 的 positive tests（確認沒有把真值殺掉）。
- Rollback 驗證矩陣：`old schema→old reader`（保留）、`new schema→old reader`（legacy projection + ceiling 降級）、`old schema→new reader`（UNVERIFIED_LEGACY/HOLD）、`new schema→new reader`（verified gate）；4 格皆需 receipt，不靠文件宣稱。

## 9. 風險與反證

- **風險 1：新增人工負擔。** 緩解：Owner 只需保存原文與批准 rare lossy projections；一般 preserved/verbatim projection 自動驗；高風險 clause（MUST_NOT/授權/歷史不可變/安裝 remote）才要求獨立 review。
- **風險 2：語意 paraphrase 不可能全靠 regex。** 本候選模組只抓 modality/quote/coverage 明確可判部分；production 需保留 `NOT_PERFORMED`／`INSUFFICIENT`／reviewer semantic axis，不得將 lexical green 當真理。
- **風險 3：schema 膨脹與第二模型。** 為避免此，anchor/atom/projection 由 PA OIRP/Compiler 唯一擁有，AES/CKRS 只讀 JSON receipt；不新增 plugin/runtime/ledger。
- **反證：** 現行 AES 已有 exact source→outcome statement check（`full_scope.py:851-875`）、full raw/digest/binding、CKRS EvidenceSpan；因此不能說 AES 「完全沒有」意圖/證據能力。缺口集中在上游 authority 與 requirement extraction/projection 沒有同等強度的 quote/semantic binding。
- **反證：** 歷史 v0.6/v0.7 確實做過真 child 升級；原 v1 S0 ownership 錯置是多因（過寬 scope、模型施工、驗收代理），不能單因「沒有 intent ledger」解釋全部。
