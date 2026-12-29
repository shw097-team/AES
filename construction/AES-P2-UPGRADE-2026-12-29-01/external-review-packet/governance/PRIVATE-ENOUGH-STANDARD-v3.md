# AES 私人夠用標準 v3（可直接落盤之升級修補全文）

> 狀態：**提案，待 Owner 接受／拒絕；不是已生效，也不是施工授權。**  
> 提案編號：`PRIVATE-ENOUGH-V2-FINAL-CKRS-2026-12-28-01`  
> 上位：Owner 原意、現行有效 policy/Owner 例外、不可變歷史與既有安全邊界。  
> 取代關係：v3 取代 `PRIVATE-ENOUGH-STANDARD.md` 的 v1 強度不足處；較嚴格條款優先；沒有明示的舊權利不因 v3 擴張。  
> 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。  
> 設計邊界：不新增第四 runtime、第二 scheduler、第二 intent ledger 或 daemon；所有新欄位優先接在既有 policy／gate／ledger／receipt 與正式入口上。

## V3-00 目的、適用與優先序

1. 本标准適用 AES 私人自用全部工單（P0 收斂交付後、P1/P2 及日後其他專案），以及由 AES 執行或引用之研究、編制 AMBP、實作、驗收四類義務。
2. 五條件是**全滿足才可交付**，不是分數平均：任一條件失敗即不得宣稱完成；嚴重度不因 P1/P2 優先標籤下降。
3. 優先序：Owner 原意與明示授權／安全與不可逆邊界 → 本標準 → 專案 AMBP／政策實例 → 工具預設。下位規則只可收窄，不得放寬上位。
4. 本標準只授權 Owner 本人使用；任何對外發布、第三方可見、外部資料傳送、花費、付款、承諾、公開 repo/tag/release/package 或憑證／信任根變更，必須另過 V3-05 發布門；私人驗收對發布門**零授權力**。
5. 使用者只接受／拒絕最終成品；系統不得把技術決策包成 Owner 待決清單。詳見 V3-07。

## V3-01 五條件（可機械重算）

### F1 不假完成

1. 任何 in-scope 要求，只有在下列鏈完整時才可判完成：`requirement_id → acceptance_id → real_entrypoint → executed_receipt → observed_outcome → verifier_verdict`。
2. 以下一律不算完成證據：檔案／目錄存在、schema 合法、文件寫 PASS、receipt 路徑存在、自簽 digest、單一 summary、mock 綠、快取重放、stub echo、舊 subject 的舊 verdict、只有工具名稱而無實際 invocation。
3. `UNVERIFIED`、`NOT_RUN`、`TIMEOUT`、`UNKNOWN_EFFECT`、`could-not-verify` 各自保留，不得改寫為 PASS，也不得靜默從適用地毯式分母消失。
4. 任何完成／接受／交付宣稱必須引用 `claim_receipt_digest`；無 receipt 的結構化 completion claim 不得出現在正式報告。白話文可有解釋，但不得比 receipt 樂觀。

### F2 真實測試綠

1. 測試必須綁**最終 subject digest**（含源碼、測試、Oracle、policy、工具鏈、fixture、config）；subject 任一變更即使舊證據失效，不能用舊綠補新主體。
2. 每條必要 AC 需有：真實入口、實際命令／argv、cwd、版本、actor、exit code、raw stdout/stderr sha256、結果明細、負例或 mutant 先紅後綠、skip 原因（若有）。
3. 不可核准 skip、拒絕測試被削弱、Oracle 被改寫、test nodeid 相同但 body 被改、測試與被測物不同版本、cached PASS 當新執行。
4. 研究／編制階段的「行為測試」是對來源定位、原文對照、反方查詢、分母與覆蓋率的可重算檢查；不能用「模型說已讀」代替。

### F3 可追溯、可回滾

1. 每個結果保留：Owner 意圖／來源 locator → requirement → task/WP → artifact digest → raw evidence → gate receipt 的鏈；引用必須可解析，缺來源不得假造。
2. 每次有效果變更先記 baseline、diff、依賴／policy／toolchain pin、LKG 或前版封存參照與回滾方法。
3. S／M 具效果變更（安裝、設定、資料、權限或不可忽略的程式行為）需有可實際讀回的 rollback receipt 或受保護還原演練；尚未演練者：S 不得宣稱可回滾，M 可列有期限殘餘並不得冒充已驗。
4. 歷史 bytes／tag／ZIP／舊 evidence 不可重寫；需要修正用 additive revision。未知效果先 reconcile，再決定是否重試一次。

### F4 殘餘誠實列清

1. 使用 V3-04 的全域殘餘帳；沒有殘餘也必須產生 `residual_summary=[]` 與 ledger digest，不得「沒有檔案所以沒有殘餘」。
2. 每列須有可量化影響上限、事件＋最遲日期雙寫、負責工單、補償、提出者、獨立接受者、重開條件與證據。
3. P0／critical／blocking／假完成通道／fail-open／身分／帳本／信任根／未驗回滾（S 級）不得放入殘餘帳逃避，必須 HOLD 或修復。
4. 到期或事件觸發即由 V3-04 的既有 gate 入口重開；重開後原接受失效，受影響的私人交付不得宣稱 current。

### F5 宣稱不超標

1. 所有輸出使用統一 claim ceiling；本地證據只可寫 `TEST_ENV_ONLY`，不得寫 host attested、formal qualification、production release、public release 或「已公證」。
2. 私下可用只可寫 `private_deliverable_accepted`（且須 V3-07 的 Owner acceptance）；對外發布狀態獨立，`public_release` 預設 false。
3. 「已安裝＝可用」「代碼存在＝功能完成」「測試 PASS＝所有宿主可用」「外部輪子熱門＝品質合格」均為超標，必須依實際 receipt 降級用語。
4. star／下載量／Hacker News points 只能列 popularity，不得作 gating 或品質證據；外部工具成熟度須另列 release/version、tests/specs、已知問題、實際採用、獨立評估。

## V3-02 機械觸及面分級（S／M／L）與反 gaming

### 2.1 分級種類與最高原則

1. 分級只看**實際變更／動作的影響閉包**，不看工單標籤、檔名口氣、作者自評或「微工單」。
2. 任一動作取所有觸及面的最高級；只能自動升級，不能自動降級。分類不明、圖不完整、動態載入、跨 repo 不確定、路徑無法 canonicalize、symlink/junction/reparse/hardlink/8.3 alias 不能排除時，一律 **S**。
3. 三個等級：
   - **S（最高）**：任何驗證／授權／安全／不可逆／對外／信任／可審計機制，或可能改變它們的變更。
   - **M（中）**：局部功能、測試、一般 config／schema／資料轉換，且 dependency closure 證明不觸 S。
   - **L（低）**：純非載入、非指令、非契約、非生成的資訊文件或註解；修改後不可能改變行為、政策、驗收、安裝、發布或他人決策。`AGENTS.md`、`SKILL.md`、policy、standard、blueprint、task、acceptance、oracle、receipt 都不是 L。

### 2.2 S 級封閉責任面（至少包含）

1. **路徑／歷史**：policy 與 schema、core lock/pins、受保護歷史、sealed evidence、release/package/ZIP、plugin-dist、bootstrap、審查與 custody 腳本、CI 與 QA code、依賴鎖。
2. **簽章／憑證／信任根**：金鑰、CNG、簽章 ACL、trust store/pin、certificates、API token 位置、secret scanner。
3. **帳號／權限／排程**：本機與遠端帳號、群組、logon rights、Windows 排程／cron／CI trigger、worker/guardian principal。
4. **閘門與分類器本身**：policy engine、policy runtime、gate router、effect_policy、review_gate、validator、closure、release gate、severity floor、**本標準全程與分級表本身**、任何自動接受器。
5. **Oracle／測試／證據機制**：oracle、test harness、fixture generator、expected output、coverage/exact-set 計算器、receipt/manifest canonicalization、claim verifier、secret scanner、rollback harness。
6. **帳本格式**：SQLite schema、append-only writer、hash chain、residual ledger schema、round/effect/grant/lease/review records、delete/migrate/re-key。
7. **對外發布／外送**：public repo、public branch、main、tag、GitHub Release、package registry、SaaS deploy、網站、外部訊息／email、第三方分享、外部 model/API 上傳、付款、合約、價格／日期承諾。
8. **不可逆／破壞**：刪除唯一副本、格式轉換覆寫、drop table、revoke key、rotating credentials、資料外洩、無法撤回的對外承諾。
9. **跨信任邊界**：AES↔PA/CKRS↔其他 repo 的 runtime pin、schema、plugin/skill manifest、外部 policy engine（OPA/Cedar）、AIKD verdict、Hermes／其他 host 寫入 policy 或 gate。
10. **任何 terminal acceptance／release claim 的產生與修改**。

### 2.3 分類演算法（必做）

1. 先 canonicalize target：大小寫／volume 正規化、realpath、ancestor 覆蓋、拒 symlink/reparse/hardlink/8.3 alias；以 `file:`／`dir:`／`policy:`／`gate:`／`ledger:`／`account:`／`schedule:`／`key:`／`secret:`／`publication:`／`oracle:`／`crossrepo:` 等 canonical ID 分類，不用 raw substring。
2. 由 wrapper 重算：base/head git diff（含 rename、delete、binary、mode）、submodule、跨 repo pin、reverse import/call/schema/CLI/config/plugin graph、generated file provenance、測試／oracle／policy／lock 變更。不得信 Main 的 `changed=false`、`critical_change=false`、`graph_digest` 自報。
3. 若圖或語義不完整：**S + HOLD**，而不是 M。若分類為 L，必須有可重算 `semantic_impact=EMPTY` 證據。
4. 結果寫入 `classification_receipt`：`base_tree_digest, head_tree_digest, changed_objects[], matched_surfaces[], max_grade, reason_codes[], graph_digest, classifier_digest, generated_at`。Markdown 表只從 canonical JSON 生成。

### 2.4 降級與 countersign（例外，不是常態）

1. **無自動降級**。S 的真正受保護面永不降級；只有「被錯分為 S」且 closure 證明非 S、亦無動態不確定，才可由**兩名非提案者、不同 principal/key 的獨立 verifier**簽 `classification_downgrade_receipt`：綁 base/head/diff/graph digest、理由、適用範圍、到期日。
2. M→L 需一名非提案者的獨立 verifier countersign 加 deterministic semantic-empty 證據；不得由 Main、施工 lane 或同一 session 自批。
3. 降級收據一過期、diff 一變或 closure 有 unknown 即自動回復原級；抽樣失敗亦升級。
4. 邊界案強制 escalate 到 S 並 countersign；countersign 只確認最高級，不可變成讓無關工作停等 Owner。

### 2.5 微工單與抽查

1. 微工單豁免只適用 **L**，且同時滿足：非指令／非載入／非生成／非契約、diff ≤ 2 files 且 ≤ 20 changed lines（專案可調更低，不可由 proposer 自調高）、dependency closure 證明無 S、deterministic lint/link/readback 已跑、納入抽查。
2. 尚缺任一條件即 M；任何一行觸及 S 即 S。不得以「行數小」為由免除語義／影響檢查。
3. 低級抽查用不可由 proposer 選擇的 seed（commit digest／host entropy／系統 HMAC）；每批至少 1/5（可按風險更高），抽到錯誤→同批全部重新分級／重驗，不能只修抽中那筆。
4. 抽查與生成器本身是 S；對帳表必須由受保護 generator 從 sealed manifest/diff 生成，手改無效且失效。

## V3-03 四階段硬門（成果依賴，不是每件小事全跑瀑布）

### 3.1 Gate R｜研究准入

**啟用**：任何要進入決策、AMBP、實作、對外主張或驗收的研究結論。已有有效研究可重用，但引用主體變更即重算依賴。

**必要輸入與退出條件**：

1. `OutcomeContract`：決策問題、scope、時間窗、授權來源、排除理由、預算、輸出格式；缺 scope 記 `NEEDS_SCOPE`，不得猜。
2. `source_ledger`：每個來源 ID、取得方式、URL/path、取得時間、raw sha256、bytes/行號；未跑通道記 `SKIPPED/NOT_CONFIGURED/UNAVAILABLE`，不得記無結果。
3. `claim_ledger`：每條 material claim 逐條列 `claim_id, status, locator, quote, quote_sha256, semantic_alignment`；缺 locator/quote 只能 `UNVERIFIED`；源與引用必須由 raw 重算。
4. `counterquery`：決策翻轉／高風險／低支持 claim 需 claim-bound 反方查詢、實際候選、檢視結果與拒因；空查詢、通用查詢、零候選不得記 `RESISTED`。
5. `denominator`：來源／問題／證據分母與覆蓋；缺失與反證公開；報告 audit 過，未評項目不得消失。

**Fail**：找不到引用、quote hash 不符、把 provenance 當語義對齊、沒有反方查詢、以搜尋無結果當不存在、把研究 PASS 當實作 PASS。

### 3.2 Gate A｜編制 AMBP 准入

**啟用**：任何 committed requirement/acceptance/WP/oracle 或 blueprint revision；AMBP 編制本身預設 **S**。

**必要輸入與退出條件**：

1. **原意保真軸**：verified Owner intent ledger/信任錨；每個 requirement 可反向映射到 intent atom；`PRESERVED` 必須原文精確拼接；AI 推導／摘要不得升格 `OWNER_EXPLICIT`；衝突保留不得靜默合併。
2. **分母凍結**：requirements、WP、AC、oracle 集合及 hash；新增／刪除／拆分需 change receipt；active atom 100% 映射；`full_quantity_required=true`、`scope_reduction_allowed=false`、`partial_acceptance_allowed=false`；不可把必要項改 optional／另案 CR／P2 偷降。
3. **落點對帳**：每 REQ 有 `WP, write_scope, owner, source_atom, AC, oracle, evidence schema, rollback, budget`；DAG 無反向依賴、terminal closure 完整；每 AC 有 executable steps、expected outcome、negative control；每道硬門有專屬 `policy_class/rule/default_verdict/obligations`，不得七閘共用一個 generic AUTO。
4. **自評禁用**：AMBP 作者／Main 不得作最終 spec fidelity 或 acceptance 自評；由非作者 verifier 重算分母、原意投影與 AC 可執行性；S 版本用 fresh read-only。

**Fail**：只有來源 hash 無逐條語義投影、orphan requirement/AC、gate 無專屬 policy 綁定、AC 不可執行、分母未凍結、writer 自評。

### 3.3 Gate I｜實作准入

**啟用**：任何 code/config/data/install/doc 變更；強度依 V3-02。

**必要輸入與退出條件**：

1. 基線、change mapping（REQ/WP）、write scope、LKG/rollback、policy gate 與 resource reserve；每個效果走既有 `begin_effect` 或等效受保護 wrapper，禁止 direct bypass 冒充受管。
2. **逐 REQ 真接線**：entrypoint、call chain、trigger、producer→consumer digest、實際 invocation、可觀察行為；沒有 trigger 的模組／CLI 不算完成。
3. **負測與繞道**：每保護機制至少壞版紅／好版綠，並測缺 receipt、tampered digest、stale subject、skip、wrong route、cache replay、env override、direct write；改變測試／Oracle／policy／classifier 自身必 S 並重建 subject。
4. **安裝版指紋對帳**：source/package/installed tree digest 一致；從 installed entry 做 smoke；版本／依賴／plugin pin 出收據；未安裝不同版不得算交付。
5. S 與跨信任邊界變更需 fresh read-only獨立 review；M 至少獨立 verifier；L 依 V3-02 檢查／抽查。

**Fail**：只有檔案／grep／mock、REQ 無 trigger、負例未殺、測試改綠、安裝不一致、rollback 未讀回、policy facts 只有 caller 自報。

### 3.4 Gate V｜驗收與私人交付准入

**必要輸入與退出條件**：

1. **分母固定且不蒸發**：輸出欄位固定分開 `required, passed, failed, skipped_unapproved, could_not_verify, not_applicable`；`UNVERIFIED/could-not-verify` 不入 pass 分子，也不得出現在 pass 敘述或從分母消失。核心／決策必要項的 CV = HOLD；非核心可依 V3-04 走殘餘並有期限。
2. **raw 重算**：由 verifier 從 raw log、subject digest、oracle、test files、policy、receipt 重算；不信施工摘要；所有 routine AC exact-set 對齊；舊 verdict 不能用於新 subject。
3. **收斂 vs LOOP 分層**：`review_attempt` 不設總次數上限，`delivery_round`／硬預算仍依既有政策；兩者事件映射須分開，不得每次 review 偷耗 delivery round，也不得改名重置。收斂以 root-family 重開、external escape、open blockers、成本等量測，不以「輪數多」單獨判失敗，也不以「一直修」冒充收斂。
4. **重審範圍**：施工內圈只重審「受影響閉包＋固定 sentinel」，但 closure 須由受保護 verifier 從 diff/reverse dependencies/schema/CLI/plugin/config/cross-repo pin 重算；動態 caller 不明、共享 Oracle/test/policy/trust 或影響太廣 → FULL。**terminal acceptance** 必對最終整體 subject 跑完整適用 suite 與獨立簽收。
5. **Maker/Checker 分權**：作者／Main 不得是最終 acceptor；S 需 fresh read-only 獨立 verifier／必要時雙簽；L 可自動但抽查；分權記錄須綁 principal/key/nonce，本地證據不稱 host attestation。
6. **技術通過 ≠ Owner 接受**：gate 只產生 `technical_pass=true, ready_for_owner_acceptance=true`；Owner 作 ACCEPT／REJECT 後才可設 `private_deliverable_accepted=true`。缺 Owner 決定停 `AWAITING_OWNER_ACCEPTANCE`，不得 `accepted = not errors`。
7. **殘餘與發布門**：V3-04 ledger 有效；無逾期／禁入項；若為私人本地交付，仍不得跨 V3-05。

## V3-04 全域殘餘帳（單一、受保護、會重開）

### 4.1 欄位與狀態機（固定 schema；缺任一 key = HOLD）

`residual_id, created_at, source_event, scope (goal/ticket/REQ/artifact/subject_digest), impact_ceiling_quantity, impact_asset, reversibility_window, level(S/M/L), reason, evidence_ref(s), proposer_principal, acceptor_principal, acceptor_role, acceptor_decision_receipt, preauth_policy_digest, accepted_at, trigger_condition, deadline_absolute, owner_ticket, compensation_ref, compensation_verified, valid_until, status(PROPOSED|ACCEPTED_UNTIL|REOPENED|CLOSED|REJECTED), reopen_history[], closure_evidence, last_evaluated_at`

狀態只可由 append-only 事件推進：`PROPOSED → ACCEPTED_UNTIL → REOPENED → CLOSED/REJECTED`；不得直接刪列或由施工方改回 ACCEPTED。

### 4.2 接受者與責任

1. 提出者不得等於接受者；不得同 principal、同 key、同 alias 或同一可控 session。Main／施工 lane／Maker 不得自批。
2. 接受者為**政策預授權的獨立 verifier／guardian**（既有 review/validator 角色即可），依已凍結影響上限、等級與 `RESIDUAL-PREAUTH.json` 決定：L 可由 policy gate 自動接受；M 由獨立 verifier 在預授權上限內接受；S 只有在非禁入且 Owner 明文接受／拒絕後才可接受。只有超預授權上限／不可逆／對外／預算超限／Owner 權限／意圖矛盾才呈 Owner；不得把每條殘餘變 Owner 裁決稅。
3. 接受決定必須 signed receipt，包含：核過的 scope、為何不是 blocking/critical、補償是否有效、到期日、重開條件、與 proposer 無利益衝突。
4. 爭議、缺欄、未知接受者一律 fail-closed HOLD；不接受口頭、註解或 prose 的「非阻塞」。

### 4.3 到期、雙寫與自動重開

1. **事件＋最遲日期雙寫**：`trigger_condition` 與 `deadline_absolute` 兩者都要填；先到者先重開。
2. **預設上限**：S ≤ 30 日、M ≤ 90 日、L ≤ 180 日（皆從 created_at 起算，可更短；不得自動續期）。延期需新 acceptor 依新證據決定，不得由 proposer 改日期；顯著拉長或超上限需正式 policy/Owner。
3. **事件驅動自動重開**：沒有新增 background daemon 時，只能宣稱 `EVENT_DRIVEN_AUTO_REOPEN`：每一次既有入口（`aes run`, plan creation, protected `begin_effect`, review, validate, closeout, release gate, doctor）都必須先讀 ledger 並以目前時間／事件重算；到期、trigger=true、scope/subject 變更、補償失效或相關缺陷重開 → 立即 append `REOPENED`、建立 work item、令受影響接受失效、擋 terminal private acceptance／release。若既有 Windows 排程或 CI 被合法使用，可額外每日檢查，但不得新建 daemon／scheduler。無 process 時不宣稱牆鐘自動動作，receipt 記 `reopen_mode=EVENT_DRIVEN_ONLY`。
4. 逾期列不得繼續算被接受；若專案無 valid closure 或 compensation 失效，受影響 scope 必須 HOLD，其餘未受影響工作可續跑。
5. **禁入殘餘**：任何 critical/P0/blocking、假完成、fail-open、身分代簽、帳本改寫、信任根、未驗回滾 S、必要功能未完成、未授權外送、憑證／私隱風險、無期限未知。它們只能是 open blocker 並自動修復或合法停。
6. 全域殘餘帳 schema、writer、generator 與到期檢查器本身為 S；寫入 append-only／可重算 hash chain；任何變更走 S 驗證與獨立 review。

## V3-05 發布門、公私界線與「先上再說」

### 5.1 私人範圍

1. 私人標準只覆蓋 Owner 本人本機／Owner 控制儲存之自用，不外送第三方、不公開散布、不對外承諾、不花費。
2. `private_deliverable_accepted` 不授權任何遠端公開、第三方可見、外部模型上傳、email、付款或 release；即使本地全綠亦同。

### 5.2 發布門硬條款（落地在既有 policy＋release gate）

1. 新增必要 facts（封閉 schema）：`destination_class(LOCAL_ONLY|OWNER_PRIVATE_REMOTE|EXTERNAL_PUBLIC|THIRD_PARTY)`, `repository_visibility(PUBLIC|PRIVATE|UNKNOWN)`, `remote_owner(OWNER|OTHER|UNKNOWN)`, `audience(OWNER_ONLY|THIRD_PARTY|PUBLIC|UNKNOWN)`, `is_release_artifact`, `is_main_or_tag`, `external_commitment`, `payment`, `data_classification`, `reversibility`。
2. **缺值／UNKNOWN → HOLD（不得 AUTO）**。公開可見性、第三方 audience、public release/tag/main/package、外部訊息、付款／承諾、憑證變更、外部資料上傳一律 Owner 明文授權；`RELEASE_PUBLIC` 不可由私人殘餘接受豁免。
3. Owner 私有 remote 的非 main／非 release 分支 push，只有在 `destination_class=OWNER_PRIVATE_REMOTE`, `visibility=PRIVATE`, `remote_owner=OWNER`, `audience=OWNER_ONLY`, non-force、secret scan clean、gate receipt、readback 才能 AUTO；任一 visibility/owner/audience 不確定 → 轉發布門。
4. 發布門必須在 effect 前檢查；若 native direct／shell 無法被攔截，明文標 `UNENFORCED_NATIVE_DIRECT`，對 S／對外動作以 OS ACL／分離 principal 或 owner 明文批准才可做；不得先做後補文件。
5. 對外 release 需：Owner grant（綁 subject/destination/digest/預算）、權利／licence、secret/PII 掃描、來源與 build/release attestation（若主張）、readback、撤回方案或明示不可逆接受、claim ceiling 校正。

### 5.3 StoryForge class 的邊界事件

1. 本地無 StoryForge 發布／gate 證據，故本案把「已穿越」列 `UNVERIFIED_CLAIM`，不當已證。
2. 若任何專案被證已越過邊界：記錄 `POST_BOUNDARY_EVENT`，立刻停止新增外送、保留證據、列補救工單，並由 Owner 看最壞後果卡後決定撤回／補救；不得追溯說「當時已過發布門」，不得用私人接受或殘餘帳洗白。
3. 該專案未補門／Owner 未接受前，只可做本地補救與防擴散工作，不得繼續任何對外動作。

## V3-06 零裁決、Owner 權限與接受／拒絕分離

1. **Owner 只在五類保留閘介入**：意圖矛盾；不可逆／不可撤回；預算超限；對外發布／花費；Owner 權限／必要受保護權限。  
   其他技術、證據、方案、工具、測試、RCA、修補、重跑與分級由系統自動解決，不呈待決清單。
2. `POLICY_NOT_COVERED` 不再是常態 Owner 例外：無匹配規則先 `SAFE_HOLD`＋自動草擬政策卡；只可自動新增／收窄檔限、澄清或 deny；凡會擴張權限、ODD、硬上限、對外／憑證規則者才升 Owner。所有自動補條須獨立 guardian＋回放＋receipt，不得 Main 自批。
3. 授權決策必須由確定性查表／policy engine 執行；LLM 只供事實、候選或說明，不得當最終授權閘。事實由受保護 PIP/wrapper 從實際 state/raw proof 產生，caller 自述 facts 不得授權。
4. **Owner acceptance 與 technical pass 分離**：
   - `technical_pass`：gate／獨立 verifier 的技術判定；
   - `ready_for_owner_acceptance`：技術 pass、殘餘有效、無禁入項；
   - `owner_acceptance`：`PENDING|ACCEPTED|REJECTED`，附 owner_ref、time、consequence_card_digest；
   - `private_deliverable_accepted=true` 只在技術 pass AND Owner `ACCEPTED` 時成立。
5. Owner 只作最終成品接受／拒絕（及上述例外），不逐階段、不逐項簽收、不回答工程問題。Owner REJECT 若在授權內觸發自動 RCA／修補；只有意圖矛盾等例外才停等。
6. 每次 Owner 介入記 `owner_intervention_reason`；若原因是普通工程細節，視為流程缺陷並自動 RCA，不得正常化。

## V3-07 後果式白話呈報（Owner 只判最壞後果）

每次需 Owner 決策或最終接受／拒絕，必附同一張 consequence card，固定八欄：

1. `request_and_options`：一句要做什麼、為何現在要決定；系統已收斂成接受／拒絕（可附 1–2 個可執行方案），不要求 Owner 選工程方案；
2. `worst_credible_outcome_and_impact_ceiling`：最壞可信後果（資產／資料／安全／金錢／時間／對外／法律與權利）＋可量化上限（金額、個資筆數、檔案／裝置範圍、停機、不可逆窗口），不用模糊詞；
3. `reversibility_and_containment`：可否撤回、撤回窗口、是否已演練；AES 已做的限制／備份／隔離／補償及證據；
4. `accept_consequence`：接受後下一步與最壞結果；
5. `reject_consequence`：拒絕後下一步與最壞結果（含授權內自動替代；不可把拒絕寫成無路可走）；
6. `evidence_digest_and_appendix`：receipt／附件 digest，可展開技術細節但不能隱藏會改變後果的事實；
7. `expiry_reopen_owner`：絕對到期／事件觸發、重開條件、負責工單、acceptor／owner；
8. `recommended_default_and_unknowns`：安全預設與理由、`could_not_verify`／未驗欄；最後只收 `decision_requested=ACCEPT|REJECT`。

禁止：以「已處理／風險很低／應該沒事」取代數字與到期；以摘要遮蔽已知 critical；在 Owner 決定前先做不可逆／對外效果。

## V3-08 P1/P2、四轉換點與外部輪子

1. **分軸**：priority（P0/P1/P2/P3）只決定順序；severity（blocking/critical/…）決定能否放行；verification tier（S/M/L 或 FULL/AFFECTED/…）決定證據強度；residual state（OPEN/ACCEPTED/REOPENED/CLOSED）決定能否帶到期使用。四者不得混寫，P2 不得免驗，priority 不得改 proof ceiling。
2. **P1/P2 項目**依 `P1-P2-CLASSIFICATION.tsv` 落盤；本輪只提案，不施工。
3. **四轉換點**（皆 S，跨點任何資料／權限／語義轉移自動升 S 並串接 lineage＋獨立 review）：
   - OPA `enforce`：僅可作 CI/shadow；若成為 runtime enforce 或 receipt 授權來源，S 且需新 CR；不得把外部 OPA 直接裝入 AES 取代 pinned evaluator。
   - Cedar runtime：作為 runtime PDP/PEP 或授權判定來源即 S；現行否決 runtime 安裝，只允許離線分析／shadow 提案。
   - AIKD 供判定：`aikd_runtime` 目前只 `AVAILABLE_CANDIDATE_PARTIAL_PREVIEW`、`semantic_pass=false`；任何將其報告用於決策／接受／資格宣稱即 S，需外部證據／獨立驗證，不可自簽 NRTV。
   - Hermes 寫政策：任何外宿主、記憶或 agent 寫入 policy/classification/gate/ledger schema 為 S；政策寫入只准既有受保護修憲/amendment 路徑，AI 不得寫入放寬自身權限。
4. **外部輪子原則**：只借形狀，不因熱門引入新 runtime；Spec Kit 借前置工件依賴、Inspect 借 eval log/complete-vs-pass/unjudged/usage、promptfoo 借 baseline 不洗失敗與 machine-readable exit status、OPA 借 decision log/negative corpus、GitHub attestations 借 digest/subject 欄位。任何安裝／服務／跨信任接線本身 S 並另票，不在 v3 自動授權。

## V3-09 證據、宣稱與本地邊界

1. 本地／私人證據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不可寫成正式資格、production release 或 public release。
2. 只有真正外部簽章／NRTV／host attested 才可按其權威面使用；本地 self-sign、fixture、mock、截圖、模型摘要皆不升格。
3. 外部工具品質分軸記錄：release/version/maintenance、tests/spec/known issues、actual adoption、independent evaluation、popularity。star/points 不可進 quality total；來源時間窗、是否預印本、是否第一方自測要留在 ledger。
4. 對外發布、公開發行與正式 qualification 只能是另案 Owner release gate；不是 v3 的默認結果。

## V3-10 落實方式、責任與不得新增的儀式

1. **落點**：分級 manifest、政策 facts/schema、residual schema、classification/acceptance 欄位都先放入既有 `AES/core/policies/`、`OWNER_POLICY.lock.json`、既有 `r23`/`r21` policy/gate/validator 與既有 SQLite ledgers；不新增第四 runtime、scheduler、DB、第二 intent ledger 或重複登記冊。
2. **唯一 canonical writer**：Main 寫；平行 lane 唯讀。分類器／表／validator／generator 變更本身 S，需獨立 review；不得在施工中自批。
3. **最小產物**：一份 machine-readable `touch-surface-manifest`（或 policy schema 內表）＋一份全域 residual ledger＋現有 gate receipts 擴欄；Markdown 由 JSON 生成或引用，不再複製一份手改 SOP。
4. **禁止新儀式**：不得為每張小票要求 Owner 簽名、不得新增重複 checklist、不得用更多文件／蓋章代替行為負測；每道門至少一個會擋的 negative fixture，否則該門視為未實作。
5. **版本化**：v3 由 Owner 接受後生效；歷史 sealed evidence 不重寫；新加欄位 additive，舊收據缺欄按 fail-closed 或明示 legacy，不靜默補 true。

## V3-11 最低驗收（v3 自身要怎麼被證明有效）

在 Owner 接受後，任何實作票至少要證明以下負測會紅、正測會綠（全部 `TEST_ENV_ONLY`）：

1. **分級**：未知名／動態 import／symlink／跨 repo 路徑→S；把 S 當 L 自批→拒；降級無雙 independent countersign→拒；微工單碰一行 policy→S。
2. **研究**：缺 locator／quote hash 錯／空反方查詢／分母掉項→FAIL；反例、缺來源揭露、report audit 通過→PASS。
3. **AMBP**：來源只有 hash 無逐條原意投影／共用 generic gate AUTO／AC 無 executable steps→FAIL；全量分母凍結＋每 gate 專屬 rule＋fresh verifier→PASS。
4. **實作**：只有檔案存在、REQ 無 trigger、mock 綠、test body 同 nodeid 改寫、installed mismatch→FAIL；真入口／negative mutant kill／installed readback→PASS。
5. **驗收**：CV 混入 pass、全量分母縮水、核心 CV 放行、`accepted=not errors` 自代 Owner、S 無獨立 review→FAIL；分欄 denominator、Owner acceptance 獨立、terminal full suite→PASS。
6. **殘餘**：proposer=acceptor、缺 owner/compensation/trigger、過 30/90/180 日、到期後仍 accepted、critical 進 ledger→FAIL；到期 gate entry 自動 REOPENED、獨立接受、補償讀回→PASS。
7. **發布**：repository_visibility=UNKNOWN/PUBLIC、remote_owner=OTHER、audience 未定、public main/tag/package、外部上傳、付款→HOLD/ESCALATE；私人 local gate 不得解鎖。
8. **零裁決**：普通測試紅／reviewer REJECT／缺內部證據→自動 RCA 修補重審，不問 Owner；真正五類例外才 consequence card；`POLICY_NOT_COVERED` 只自動收窄，不放寬。
9. **外部 attestation**：本地 digest 合法但無 trust root→只能 `TEST_ENV_ONLY`，不得寫 host attested；外部 predicate/issuer 不明→拒。
10. **無新 runtime**：檢查 active plan／writer／schema 無第二套；所有新功能走既有入口並有 negative fixture。

---

**結語**：v3 的改動不是把 v1 變得更官僚，而是把 v2 的六個好方向補成可遊戲測試、可重算、可停止、可負責的版本：**分類預設 fail-up、四階段不是讀文件而是負測、殘餘不是逃生門而是會重開的帳、私人接受不是發布、技術通過不是 Owner 接受、白話不是藏細節。**
