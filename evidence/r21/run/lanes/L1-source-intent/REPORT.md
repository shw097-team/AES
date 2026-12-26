# L1 來源、原意與可追溯性獨立審查報告 — AES AMBP r21

- **Lane**：`L1-source-intent`（唯讀並行審查）
- **受審對象**：`AES/AMBP/r21`（83 檔；`MIRROR-SYNC.json` 記錄排除 mirror 自身後 82 檔；最新寫入時間 2026-12-27 00:35:20）
- **來源分母**：
  - `research/aes-owner-policy-pack-2026-12-26/{HANDOFF.md,research-report.md}` 及 `deliverables/aes-owner-policy-pack-2026-12-26/*`
  - `research/aes-convergence-link-optimization-2026-12-26/{HANDOFF.md,research-report.md}` 及其 `deliverables/*`
  - `AES/AMBP/r20` 唯讀基準
- **審查方法**：先由兩份來源 backlog 建立 43 個 WP 分母（29 convergence + 14 policy），再逐項對照 r21 的 WP／CR／REQ／AC／DAG／Gate、決策帳、policy pack、full-scope contract 與 r20 歷史 pin。`requirements-and-design-review` 技能所附 `references/` 檔案在磁碟上缺漏，故依 SKILL.md 主文要求以來源分母、雙向追蹤、可觀察 oracle 與負向探針人工執行。
- **宣稱邊界 check**：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`formal_qualification=false`、`production_release=false`、runtime 維持 AES `1.1.2`／CKRS `0.9.0`／PA Compiler `0.6.1`／FDE `0.5.1`；`runtime_version_bumped=false`。本報告不授予實作或發布信用。
- **最終 verdict**：**REJECT**（5 個 BLOCKING、2 個 NON_BLOCKING）

## 1. 已通過的分母與歷史邊界檢查

1. **43 個來源 WP 的 ID 集合完整**：來源 convergence backlog 為 29 個 WP（含 `WP-JH-01`／`WP-JF-01`／`WP-JS-01`），policy backlog 為 14 個 WP（`WP-PP-00`..`WP-PP-13`）；`AES/AMBP/r21/governance/WP-COVERAGE.tsv` 與 `CR-REGISTER.tsv` 均恰為 43 列且順序一致，沒有丟 ID 或改名。
2. **任務與 DAG 計數一致**：`dag.tsv` 288 列；T239..T281 一對一對應 43 WP，T282..T287 為 `GATE-G0`..`GATE-G5`，T288 為 `FINAL-FULL-CLOSE`，且 T288 可遞迴到達全部 50 個 r21 task。無未知依賴、無循環、無不可達 r21 task。
3. **r20 繼承前綴未被改寫**：`requirements` 159→183、`acceptance_cases` 315→387、`dag` 238→288、`TRACEABILITY.tsv` 159→183 的 r20 前綴完全相同；`full_scope/scope.json` 的 159 個 `inherited_outcomes` 保留原 ID 與 cases 集合。
4. **歷史 pin／版本不漂移**：`MIRROR-SYNC.json` 的 `r20_tree_digest` `988ba7e4…a053`、`r20_sources_sha256` `2cba42ba…d10e2a` 與 r20 自身 readback 一致；r20 檔案的修改時間全在 2026-12-26，未見 r21 建置造成的改寫。`R21-TOOLCHAIN-PINS.json` 與各 receipt 均明載 runtime `1.1.2` 未升版。
5. **決策與 policy digest 基本一致**：`R21-DECISION-RECORDS.json` 有 C-01..C-16、D1..D6、`pending_owner_decisions=[]`、`owner_decision_required_count=0`；43 個 CR/WP 沒有任何 `owner_decision_required=true`，也沒有實際的 `PENDING_OWNER` 狀態。policy pack canonical digest `955e3523…1df07e` 與 admission／mirror／scope 一致；raw SHA-256 `f8e4f6e4…3e4234`、Owner authority SHA-256 `caff45b6…3cc6`、schema SHA-256 `bd7fbae3…63e608` 均與實檔一致。
6. **來源快照雜湊一致**：`R21-SOURCE-MANIFEST.json` 31/31 筆 `path` 的 bytes 與 SHA-256 與 `AMBP/r21/evidence/sources/` 實檔一致，且每筆保留 `original_ref`。

## 2. BLOCKING findings

### L1-B01 — WP-03A 的 G0/G3 階段歸屬互相矛盾，且多階段 WP 的 Gate 投影不一致

- **證據**：
  - `AES/AMBP/r21/full_scope/scope.json` → `outcomes[id=OUT-REQ-AES-165].statement`：「G0 必須實作 WP-00A/00B/00C/00D/**03A**/05A/07A…」。
  - `AES/AMBP/r21/WORKSTREAMS.tsv` → `R21-06.expected` 同樣把 `WP-03A` 列入 G0。
  - `AES/AMBP/r21/IMPLEMENTATION-ENTRY.md` → `Mandatory construction order` 的 G0 列明列 `T253`（WP-03A）。
  - 反向證據：`governance/WP-COVERAGE.tsv` 的 `WP-03A`（`task_id=T253`）為 `g_phase=G3`；`governance/CR-REGISTER.tsv` 的 `WP-03A.phase=G3`；`governance/GATE-TASKS.tsv` 的 `T282`（`GATE-G0`）`depends_on` 不含 `T253`，而 `T285`（`GATE-G3`）包含 `T253`。
  - 同類投影不一致還包括：`WP-PP-02` 宣告 `G0;G2`、`WP-PP-03` 宣告 `G0;G4`、`WP-PP-06` 宣告 `G0;G2`、`WP-PP-09` 宣告 `G2;G4`、`WP-JH-01` 宣告 `G0;G2;G4`、`WP-JF-01` 宣告 `G0;G1;G2;G4`，但 Gate 任務僅落在其中一個 Gate；`WP-05B` 宣告 G4 卻只出現在 G5（T287）、`WP-07A` 宣告 G0 卻同時出現在 T287、`WP-PP-10` 宣告 G1 卻出現在 T287、`WP-PP-13` 宣告 G0;G5 卻只在 T287。
  - `IMPLEMENTATION-ENTRY.md` 的 G4 列漏列 `T263`、G5 列漏列 `T247`/`T278`，但 `GATE-TASKS.tsv` 的 T286/T287 實際包含它們。
- **期望**：43 個 WP 的階段、Gate 依賴、`IMPLEMENTATION-ENTRY` 的施工順序必須由同一個來源投影；若 WP 跨階段，必須有明確的階段子義務／子任務，而不是同一 T 任務被不同表宣稱在不同 Gate 完成，也不能讓 REQ-165 宣稱 G0 必須完成 WP-03A 而 G0 Gate 不依賴 T253。
- **建議修補**：
  1. 以來源 `ROADMAP.md` 的 G3 歸屬為準，移除 REQ-AES-165/WORKSTREAMS R21-06/IMPLEMENTATION-ENTRY G0 中的 WP-03A，或把 WP-03A 拆成具名 G0/G3 子任務；
  2. 建立單一 machine-readable `wp_phase_projection`（WP→phase→task→gate），由它生成 WP-COVERAGE、CR-REGISTER、GATE-TASKS 與 IMPLEMENTATION-ENTRY；
  3. 在 `validate_r21.py` 增加「每個 task 宣告的每個 phase 必須被對應 Gate 直接或明示子任務覆蓋」與「IMPLEMENTATION-ENTRY 表格與 GATE-TASKS 完全一致」的 fail-closed 檢查。

### L1-B02 — D1–D6、C-01..C-16、12 errata 與 11 root causes 只有總量宣稱，沒有逐項採納位置、理由、範圍與回滾

- **證據**：
  - `AES/AMBP/r21/governance/R21-DECISION-RECORDS.json` 實際 keys 只有：`authority, claim_ceiling, conflicts, d1_d6, errata_count, kind, owner_decision_required_count, pending_owner_decisions, policy_pack_digest, revision, root_cause_count, schema_version`。其中 `errata_count=12`、`root_cause_count=11`，但**沒有** `errata[]` 或 `root_causes[]` 逐項清單。
  - `conflicts[*]` 的欄位只有 `conflict_id, owner_contact_required, resolution, status, topic`；`d1_d6[*]` 只有 `decision, status`。沒有任何 `reason/rationale/scope/rollback/adopted_in_wps/adopted_in_acs`。
  - `AES/AMBP/r21/acceptance/cases.tsv` → `AC-AES-328.expected` 明載必須「逐條列出 D1–D6 的 ADOPTED_DECISION、C-01..C-16 的 resolution、**12 errata 與 11 root causes 的採納位置**」；`OUT-REQ-AES-164.statement` 要求「記錄理由/範圍/回滾」；`MASTER-BLUEPRINT.md §7` 與 `R21-AUDIT-REPORT.md` 也宣稱 12 errata/11 root causes 已 adopted into WPs/ACs。現行 JSON 僅以整數計數，沒有逐項對應，AC-AES-328 無法通過語意檢查。
  - 16 個 C 與 D1..D6 雖存在且狀態皆為 `ADOPTED_*`，且 `pending_owner_decisions=[]`，但「沒有 PENDING_OWNER」不等於「逐項裁決已落地」。
- **期望**：每個 C/errata/root cause/D 決議至少要有：決議 ID、題目、理由、影響範圍、回滾方式、採納的 WP/Task/AC 清單；12 個 errata 與 11 個 root causes 必須逐項可反查，不可用 count 替代 ID set 對帳。
- **建議修補**：
  1. 在 `R21-DECISION-RECORDS.json` 增加 `errata[]`（ERR-01..ERR-12，附 correction/adopted_by_tasks/adopted_by_acs）與 `root_causes[]`（RC-01..RC-11，附 adopted_by_tasks/adopted_by_acs）；
  2. 為每個 conflict 與 D1..D6 增加 `reason_zh`、`scope`、`rollback`、`adopted_in_wps/tasks/acs`；
  3. 同步更新 TSV，並讓 validator 檢查每個 ID 的集合封閉，而非只比對 `errata_count==12`、`root_cause_count==11`。

### L1-B03 — C-05、C-07、C-16 的裁決與實際 policy／contract／AC 相矛盾或未落地

- **證據**：
  - **C-05**：`R21-DECISION-RECORDS.json#conflicts[conflict_id=C-05].resolution` 決定「Use one typed forbid_list with category ACTION/SEVERITY/AMENDMENT/CLAIM; protected classes map to SEVERITY」。但 `policy/policy_pack.v1.0.admitted.json` 的 `forbid_list[*]` key 聯集只有 `rule_id,title_zh,when`，完全沒有 `category`；`policy/policy_pack.schema.json#/$defs/forbid_rule` 也只允許這三個欄位且 `additionalProperties=false`。也就是 C-05 決議在正式准入的 policy schema 中不但沒實作，還被 schema 禁止。
  - **C-07**：決議要求分離並以 digest 互引 `AES_GATE_DECISION_V1` 等收據家族，但在 r21 非來源副本檔案中，`AES_GATE_DECISION_V1` 只出現於 `CONFLICTS-AND-BLOCKERS.md`、`R21-DECISION-RECORDS.json`、`R21-DECISION-RECORDS.tsv`；`policy/receipt_model`、scope、acceptance、full-scope contract 均未定義或驗收它。
  - **C-16**：決議要求分離定義 `ENFORCEMENT_CLOSURE` 與 `ACCEPTANCE_CLOSURE`，但兩詞只出現在上述三個決策／衝突檔；`acceptance/cases.tsv` 無任何 AC 提及或驗收這兩個 closure 條件，policy pack 與 full-scope contract 也沒有 operational definition。
- **期望**：C-01..C-16 的 resolution 必須能對應到實際 artifact（schema 欄位、policy pack 條款、contract、WP/AC）；不能只在 decision log 寫下與正式 schema 相反的決定。
- **建議修補**：
  1. C-05：在 policy pack 的 `forbid_list` 加入 typed `category`（至少 ACTION/SEVERITY/AMENDMENT/CLAIM），同步 schema／admission digest／負向測試；或修改決議與 schema 使其一致並記錄替代方案；
  2. C-07：把 `AES_GATE_DECISION_V1` 加入 receipt family／schema／對應 WP 與 AC，否則不得宣稱 C-07 已解決；
  3. C-16：在 contract 與 AC 中定義 `ENFORCEMENT_CLOSURE`（宿主／wrapper 實際執行證據）與 `ACCEPTANCE_CLOSURE`（outcome predicate + claim receipt），並加入兩者互不推導的負向測試。

### L1-B04 — WP→REQ/AC 語意追蹤不足：多個來源 WP 的核心 acceptance 被映射到無關的共用 AC，部分在任何新 AC 中完全沒有 oracle

- **證據**（`governance/CR-REGISTER.tsv` 的 accept 對照 `governance/WP-COVERAGE.tsv` 的 `acceptance_cases` 與 `acceptance/cases.tsv` 的 expected）：
  - **WP-06A（T266）**：CR acceptance 要求 frozen tasks 上 baseline/candidate 同題評分、`false-completion` 與 `pass^k` 分開報告、mutant survival 與 CI；但 WP-COVERAGE 只綁 `AC-AES-382;AC-AES-383;AC-AES-384`，三者內容是 r21 self-check、negative harness、independent review/gap register，沒有 private eval／`pass^k`／`false-completion`／semantic mutant。全 `acceptance/cases.tsv` 對這些詞 0 命中。
  - **WP-PP-12（T280）**：CR acceptance 要求 refusal 只指名違反的 argument、plain summary 無工程術語、4 種 exception cards；卻綁到 `AC-AES-364;365;366`（policy pin/hash chain、grant 三態、budget/amendment），全 AC 對 `policy explain`／拒絕碼／白話 0 命中。
  - **WP-PP-07（T275）**：CR acceptance 要求同族第 2 次 blocking 升級、protected downgrade 拒絕、fixed round cap 不是唯一停止訊號；卻綁到 `AC-AES-364;365;366`（完全未提 family/protected/settled-loop）。真正涵蓋 family/protected 的 `AC-AES-341/342/350` 被綁在 WP-02B/02C/JS-01，而非 WP-PP-07。
  - **WP-PP-09（T277）**：CR acceptance 要求無 enforcement evidence 的 claim 降級、hook fault deny、不得依賴模型自報；卻綁到 `AC-AES-364;365;366`，未cover `host_capabilities`／PEP capability declaration；只有 `AC-AES-348/360/384` 在別的 WP 下提到 `HOST_NOT_ENFORCEABLE`。
  - **WP-PP-13（T281）**：CR acceptance 要求 red-team 12+ 類收據與 CI differential only；卻綁到 `AC-AES-382..384`；CI differential 僅在 `AC-AES-368/369`（WP-PP-10/REQ-177），red-team 12+ 類在全 AC 0 命中。
  - **WP-05A（T264）**：CR acceptance 要求同一矩陣在每個可達站點通過、不可達站點標 `NOT_VERIFIED`、VM Muse 先驗連線與 rollback；卻綁到 `AC-AES-331..333`，全 AC 對「三地／VM Muse／NOT_VERIFIED」0 命中。
  - **WP-03A（T253）**：CR acceptance 要求 post-closeout chore 不產生新版本、新 goal 要有 Owner/authorized turn receipt、shipped-doc edit 分類為 PRODUCT_CHANGE；卻綁到 `AC-AES-331..333`，全 AC 對 `post-closeout`／結案後 0 命中（AC-AES-337 只是 replay corpus 的 docs-only chore 案例，不是 scope fence 驗收）。
  - **WP-00B（T240）與 WP-00C（T241）**：CR acceptance 的 baseline receipt 欄位／公式／S0/S2/S3 replay、兩次執行相同 payload digest／不可寫 out 在 mutants 前失敗，均未出現在所綁 `AC-AES-331..333`；AC-AES-333 只有 null/NOT_MEASURED。
  - `FULL-IMPLEMENTATION-CONTRACT.json` 的完成謂詞只要求 `all_43_wps_status=IMPLEMENTED_TESTED` 與 `all_six_gates_pass`／AC 全通過；當 WP 綁到無關的 3 個泛用 AC 時，理論上可在沒有驗證 WP acceptance 的情況下宣告 WP DONE。
- **期望**：每個來源 WP 的 acceptance 條款都必須落到至少一個 deterministic、observable、可執行的 AC/test node，且 WP→AC 對應必須是語意對應而非 3 個泛用 ID 的集合相等；`FINAL-FULL-CLOSE` 必須以「43 WP × 各自 acceptance 皆 receipted」為 denominator，而不是只看總 AC 數。
- **建議修補**：
  1. 為 43 個 WP 建 `WP_ACCEPTANCE_MATRIX`：每個 CR acceptance clause 一列，對應唯一 `AC-*` 與 `test_node`；缺者補 AC（優先補 WP-06A、WP-05A、WP-03A、WP-PP-12、WP-PP-13、WP-00B、WP-00C、WP-PP-07、WP-PP-09）；
  2. 將 WP-COVERAGE 的 `acceptance_cases` 改為反映真正覆蓋其 CR acceptance 的 AC 集合，不再把 10 個 policy WP 一律綁到同一組 364..366；
  3. validator 增加「每列 CR acceptance clause 至少 1 個對應 AC，且 AC expected 含可觀察終態與負向 oracle」檢查。

### L1-B05 — `sources.json` 的 `requirement_traceability` 只有 159 筆，缺少 24 條新 REQ 的機讀追蹤

- **證據**：
  - `AES/AMBP/r21/sources.json`：`requirements` 183 筆、`acceptance_cases` 387 筆、`dag` 288 筆，但 `requirement_traceability` **159 筆**，最後一筆為 `REQ-AES-159`；REQ-AES-160..183 全部不在這個欄位。
  - 同樹 `AES/AMBP/r21/TRACEABILITY.tsv` 有 183 列，最後一列為 `REQ-AES-183` 且含 `tasks=T280,T288`、`acceptance_cases=AC-AES-385..387`、`source_refs=...`。
  - `AC-AES-320.expected` 宣稱「24 條新需求皆有來源與 source_refs」；`sources.json` 是 canonical machine manifest，與 standalone TRACEABILITY.tsv 出現 159/183 漂移。
  - `validation/validate_r21.py` 的 traceability 檢查只讀 standalone `TRACEABILITY.tsv`（183 筆）與其 AC 集合，未檢查 `sources.json.requirement_traceability` 是否同步。
- **期望**：若 `requirements` 為 183，則 `sources.json.requirement_traceability` 必須覆蓋全部 183 條（或明確定義 delta 載體與 24 條新 REQ 的對應，但不能讓兩個 canonical 清單沉默不一致）。
- **建議修補**：
  1. 將 `TRACEABILITY.tsv` 的 REQ-AES-160..183 24 筆同步寫入 `sources.json.requirement_traceability`（保留 r20 159 筆不變）；
  2. 重算 `sources.json`/bundle/closure receipt 的相關 digest；
  3. 在 validator 加 `len(requirement_traceability)==183` 與逐筆 `(requirement,tasks,acceptance_cases,source_refs)` parity 檢查。

## 3. NON_BLOCKING findings

### L1-N01 — `R21-DECISION-RECORDS.tsv` 只有 C-01..C-16，沒有 D1..D6 列

- **證據**：`governance/R21-DECISION-RECORDS.tsv` 只有 16 列 C-*；`MASTER-BLUEPRINT.md §7` 說 D1–D6 與 C-01..C-16 均在 JSON **and** TSV 解決。JSON 有 `d1_d6`，所以不是資料遺失，但 TSV 消費者會漏掉 D1..D6。
- **期望／修補**：在 TSV 補 D1..D6 列（或明示 TSV 僅列 conflicts），並讓文件敘述與實際表一致。

### L1-N02 — 自檢／validator 只做計數與集合相等，對本次五個阻塞無 detect 能力

- **證據**：`validation/validate_r21.py` 只驗 `errata_count==12`、`root_cause_count==11`、43 WP ID 集合、`TRACEABILITY.tsv` 183 列與 AC set equality；沒有驗證 CR acceptance 與 AC 語意、WP phase 與 Gate 歸屬、C-05 schema 欄位、`sources.json.requirement_traceability` parity。`R21-AUDIT-REPORT.md` 因而宣稱「15/15 covered」也無法阻擋上述缺口。
- **期望／修補**：把本報告 B01–B05 轉成 validator negative assertions；在 `R21-AUDIT-REPORT.md` 區分「結構計數通過」與「語意／驗收 oracle 覆蓋通過」。

## 4. 負向探針與結案判斷

- 移除任一來源 WP：43/43 ID 與 T239..T281 一對一檢查目前可抓到（通過）。
- 改寫任一 r20 bytes：r20 tree digest/sources pin 檢查可抓到（通過）。
- 把任一 WP 改為 `DONE`/`PASS_TESTED`：目前狀態皆 `NOT_STARTED`，結構檢查可抓到（通過）。
- **但**把 WP-03A 從 G0 移到 G3：validator 不會抓（B01）；刪掉 12 errata/11 RC 逐項細目只留 count：validator 不會抓（B02）；把 C-05 typed category 從 policy schema 拿掉：validator 不會抓且 schema 仍 PASS（B03）；把 WP-06A/WP-05A/WP-PP-12 的核心 acceptance 全刪、只留共用 AC：validator 不會抓（B04）；在 `sources.json` 留下 24 筆沒有 traceability 的 requirements：validator 不會抓（B05）。
- 依「有任一 unresolved BLOCKING finding 不得結案」規則，本次獨立審查 verdict 為 **REJECT**；不以「43/43 ID 或 183/288/387 計數表面一致」或「無 PENDING_OWNER」替代原意／可追溯性／可執行驗收的實質覆蓋。
