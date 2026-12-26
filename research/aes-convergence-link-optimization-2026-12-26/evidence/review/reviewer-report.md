# AES 收斂研究｜Fresh-context 獨立審查報告

- **審查時間**：2026-12-26 20:59（Asia/Taipei）
- **審查身分**：fresh-context 獨立審查者；未參與研究、未修改 AES/CKRS/PA、未重跑會寫入 AES repo 的 gate。
- **審查範圍**：使用者指定的 19 個主報告／交付物／抽查證據檔，另唯讀抽查 report-corpus 原檔、harness 原始碼與 S0 rollout。
- **裁決**：**REJECT**（4 項 blocking；核心研究方向、session 實況與外部窗口大致成立，但施工契約仍有安全與決策一致性缺口）。
- **限制**：外部來源只核對已保存 ledger、日期欄位、短摘與交叉映射，未重新上網抓取原文；未重跑 AES full-scope、pytest 或任何 validator。

## 1. 裁決摘要

本研究有實質價值，也已真正回答原題：**RCA、2026-12-26 session 實況、2026-12-01 後外部交叉、五鏈＋兩斷點與 additive 升級規劃均有覆蓋**。主要收據數字（r20 911 files、3,577-entry manifest、secret scan 9,438 files + 6,071 ZIP members、554 dots + 3 skip markers、loop audit 僅 `STRUCTURAL_PASS_ONLY` / `cost,tokens=NOT_MEASURED`）可重讀核對；33 筆外部來源均在日期窗口內，且明確標示 22 篇 preprint、7 項缺口（5 項 `NO_MATCH_AFTER_CUTOFF`、1 項 `PARTIAL_MATCH_OR_NO_MATCH`、1 項 `NOT_EXTERNALLY_VERIFIABLE`）與不可外推 AES 的限制。

但以下 4 項直接違反歷史不可變、fail-closed 或決策 DAG 自洽性，**不能原樣交付施工**：

1. **WP-00C 要在 `AMBP/r20` 原地修改 negative validator，會破壞 r20 tree digest pin**，與「歷史不可變」及「r20 validator/hash 續綠」直接矛盾。
2. **LIGHT tier 與 harness 明文 skip fresh independent FSAR**，同時契約又宣稱 FSAR 不可被分級繞過，且 WP-00D 要對任何 subject 變更無 fresh FSAR 即 DENY；gate 語意自相矛盾。
3. **cache key 的規範 schema 缺 oracle/test/assertion digest 等必要輸入**，與敘述層「key 包含 oracle/scope/platform」不一致；prototype 亦只以 normalized hash 計 key，未驗 raw-pin 分離，存在 stale oracle/環境造成 false PASS 的實作風險。
4. **`EXECUTION_DAG.json` 的 critical path 有 6/11 段不是實際 edge，`next_decision_sequence` 反向違反 `WP-01E -> depends_on WP-01C`，且 `GATE-G0` 無任何入邊**；DAG 不能作為可靠施工順序。

## 2. 已核實、可保留的部分

| 主題 | 審查結果 |
|---|---|
| r20 收據層事實 | `acceptance-result.json`：87 cases／29 outcomes／`errors=[]`；`snapshot-MANIFEST.json`：911 files；`DELIVERY-MANIFEST.json`：3,577 entries；`secret-scan.json`：9,438 files、6,071 ZIP members、0 findings；`pytest-aes-full.txt`：554 個 `.`、3 個 `s`，receipt exit 0。與主報告一致。 |
| 版本與工具鏈 | AES 1.1.2、r20 revision、HEAD `037a561...`、CKRS 0.9.0 tree `7ed12f86...e6aa`、doctor `ok=true`、loop audit `status=STRUCTURAL_PASS_ONLY` / `can_accept_mission=false` 均與快照證據一致。 |
| Session 實況 | S0 總計 1,819 calls、3 compactions、spawn 15/16；S2 1,029（≥）calls、36/37 spawn；S3 18:38 首次完成後仍有 179 calls（R2 128 + R3 51）。S0 若直接合併 `item_completed` 會膨脹為 3,378，重算成立。 |
| 原報告 errata 主幹 | 910→911 files、53/9/47→55/8/47（後補 62）、4 棵複本→4 目錄 3 非空、66 目錄→66 即時項目、`validate_r20.py` 非覆寫而僅 negative validator 覆寫、CI 只收 300/557、release gate 未直接驗 r20 full-scope/FSAR/anchor，均有 patch／log／程式證據支持。 |
| Claim ceiling | 主報告明示 `RESEARCH_AND_PLANNING_ONLY`、`TEST_ENV_ONLY`、`production_release=false`；未把 prototype harness 說成 runtime 已修改，未把外部廠商倍率直接外推 AES，這點合格。 |
| 外部窗口 | 33 筆來源 ID、URL、日期、等級與 `deliverables/SOURCES.json` 對齊；22 篇明確標 preprint；7 項缺口（5 `NO_MATCH_AFTER_CUTOFF`、1 `PARTIAL_MATCH_OR_NO_MATCH`、1 `NOT_EXTERNALLY_VERIFIABLE`）沒有以舊文冒充新證據。 |
| 五鏈＋兩斷點 | 模型、工具、證據、上下文、治理，加上入口／三地、宿主，共 7 個區塊都有工作包；`WP-04A..E`、`WP-05A..B` 有對應驗收或 Owner 決策。 |
| 工程邊界（多數） | 明確拒絕立即搬 root、拒絕 tracked ZIP 去重、不新增第四 runtime/daemon、raw pin 與 semantic digest 在敘述層分離、fresh FSAR 不外包 cache；active writer 存在時只 additive pointer。 |

## 3. Blocking 問題

### BLK-01｜WP-00C 原地修改 r20 negative validator，違反歷史不可變且會使 r20 tree pin 失效

**證據與矛盾**

- `deliverables/ARCHITECTURE_CONTRACT.md:9`：`AMBP/` 的 r14–r20 只能讀，不得補欄位、修改或去重。
- `deliverables/UPGRADE_BACKLOG.json:101-132`：WP-00C 要把 `validate_r20_negative.py` 的 `OUT` 改成 `--out`，且 `owner_decision_required=false`。
- `deliverables/ROADMAP.md:10,18,23` 同時宣稱不改歷史、新能力走 additive r21+、G0 不需 Owner 即可做不改變驗證結果的工具。
- 但 `evidence/report-corpus/AES/AMBP/r20/validation/validate_r20.py:116-123` 對 `AMBP/r20` 計算 tree digest，只排除 `MIRROR-SYNC.json`、`R20-SELF-CHECK.json`、`R20-NEGATIVE-TESTS.json`；`validate_r20_negative.py` 在納入 hash 的樹內。任何原地修改都會改變 `r20_tree_digest`，使 `R20_MIRROR_TREE_DIGEST_MISMATCH`，直接破壞 r20 `validate_r20.py` 綠燈。

**影響**：這是 P0 的第一個工作包，執行後即破壞本研究承諾保留的歷史收據與 pinned tree；且被標為無需 Owner。屬真正安全／歷史邊界阻塞。

**必要修正**

- 保持 `AMBP/r20/**` byte-identical；不得修改 `validate_r20_negative.py`。
- 將唯讀化與 deterministic payload 實作放在新的 additive r21 路徑（或 repo 外新工具），新收據寫新路徑；另外新增「r20 全樹與 `validate_r20.py` 仍 PASS」的 pre/post 驗收。
- 將 WP-00C 的路徑、rollback、Owner 欄位及 ROADMAP 文字同步更新，不能寫「修改 r20 script 後 sealed bytes 不變」。

### BLK-02｜LIGHT tier／harness 明文 skip FSAR，與契約不變量和 WP-00D 的 fail-closed 要求衝突

**證據與矛盾**

- `deliverables/ARCHITECTURE_CONTRACT.md:8`：「獨立 FSAR 不得被 cache 或分級繞過」；同檔 `:12`：「subject 變則 fresh FSAR」。
- 同檔 `:96-98`：LIGHT 必要檢查只有 links/spelling/claim-marker schema、manifest fragment；AFFECTED 才要求 fresh independent FSAR。
- `scripts/convergence_harness.py:218-220` 對 DOC_PROSE 只選 `docs.links_and_claims`；`scripts/test_convergence_harness.py:35-39` 更把 `fresh_independent_required == False` 寫成通過條件。
- `deliverables/UPGRADE_BACKLOG.json:271-276` WP-01C 又宣稱「Independent FSAR... always fresh when subject changes」；`UPGRADE_BACKLOG.json:158-161` WP-00D 要求「subject mutated without fresh FSAR ⇒ DENY」。

**影響**：同一份契約同時規定「任何 subject 變更必 fresh FSAR」與「docs-only 可 skip FSAR」。實作時可被路徑分類繞過，且 prototype 的分類器把任意 `.md`（含 root README/HANDOFF/規則文件）視為 DOC_PROSE；gate 的 fail-closed 結果不可預測。

**必要修正**

- 若保留 LIGHT，必須先明確定義什麼變更**不構成**被治理 subject（例如 owner-approved、獨立路徑的 non-shipped scratch prose），並同步修改 AGENTS/HANDOFF 政策、WP-00D 驗收與 WP-01C invariant；不能同時寫「FSAR 永不繞過」。
- 最保守方案是 LIGHT 仍要求 fresh FSAR，只省掉 heavy oracle/tests；若要省略 FSAR，至少應有 Owner 明確授權的 policy 變更、protected path/claim-marker 檢查與負向測試（README、AGENTS、HANDOFF、OWNER/contract 文件不可落入 LIGHT）。

### BLK-03｜cache key 規範未閉合：缺 oracle/test/assertion digest，raw 與 semantic 的角色也不一致

**證據與矛盾**

- `deliverables/ARCHITECTURE_CONTRACT.md:48-63` 的 `AES_CHECK_SPEC_V1` 只有 `check_id/version`、command、`input_raw_digests`、`input_semantic_digests`、policy/scope/environment 等欄位，**沒有 `oracle_digest` 或 test/assertion 檔 digest**；但 `:63` 又要求「oracle 未變」才可 hit。
- `research-report.md:141` 與 `deliverables/UPGRADE_BACKLOG.json:228` 敘述 cache key 包含 `oracle/scope/policy/toolchain/platform/python/env flags`；但 `cache_key = SHA256(canonical_json(check_spec))` 的具體 schema 沒有 oracle 與 platform 欄位，且 WP-01B 驗收 `:236-239` 只列「content/tool/policy tamper」而未要求 oracle/test tamper 測試。
- `scripts/convergence_harness.py:47-49,113-127` 只 hash normalized input；`scripts/test_convergence_harness.py:79-84` 要求 replacement/BOM 與 CRLF 的 `src/a.py` 產生**相同 cache key**。這證明的是 semantic key 相同，未實作或驗證 raw pin 必須拒絕變體。

**影響**：若照 schema 實作，變更 oracle 測試斷言、fixture/helper 或執行平台而 source 檔不變時，可能重用舊 PASS；這會破壞 fail-closed、raw vs semantic digest 分離與「改 oracle 必 FULL」的承諾。

**必要修正**

- 在 `AES_CHECK_SPEC_V1` 明確加入並雜湊：`oracle_digest`、測試檔與 assertion/fixture/helper closure、`raw_input_digests` 與 `semantic_input_digests`（分開）、scope、policy、toolchain/runner、platform、Python/deps、env flags；說明哪一種 digest 有資格單獨放行 cache（raw 不得被 normalized 取代）。
- 將 WP-01B 驗收補上：oracle/test/assertion/fixture/helper 任一改動即 miss；toolchain/platform/env/scope 任一改動即 miss；raw pin 對 CRLF/BOM 仍 reject，只有額外 semantic index 可相匹配；prototype 若保留，需同時測試 raw reject 與 semantic match，不能只測同 key。

### BLK-04｜EXECUTION_DAG critical path／next sequence／GATE-G0 與依賴圖不一致

**證據**

- `deliverables/EXECUTION_DAG.json:339-345`：`GATE-G0` 的 `depends_on=[]`，且全 46 條 edges 中沒有任何入邊指向 `GATE-G0`；G0 gate 可在 G0 工作包尚未完成時即被視為 ready。
- `deliverables/EXECUTION_DAG.json:639-651` 的 critical path 有 11 個相鄰 transition，其中 **6 個不是 edges**：
  - `WP-00D -> WP-00B`
  - `WP-01B -> WP-01E`
  - `WP-01E -> WP-01C`
  - `GATE-G1 -> WP-02A`
  - `WP-02C -> WP-03B`
  - `WP-03B -> WP-04E`
- 特別是 `EXECUTION_DAG.json:443-447` 的實際 edge 是 `WP-01C -> WP-01E`（WP-01E depends_on WP-01C），但 critical path `:644-645` 反向寫成 `WP-01E -> WP-01C`。
- `deliverables/UPGRADE_BACKLOG.json:1027-1037` 的 `next_decision_sequence` 也把 `WP-01E` 放在 `WP-01C` 前，直接違反 WP-01E 的 `depends_on`。
- 另 `ROADMAP.md:15-21` 把 WP-05A 放進 G0 退出條件，但 backlog 為 P1 且 depends_on WP-00D，DAG phase 寫 `Wave 0 Wave 4`；同一工作包三處排序不一致。

**影響**：DAG 本身雖無 cycle（31 nodes／46 edges 可完整拓撲排序、WP `depends_on` 與 edges 一致、所有 WP acceptance 非空），但決策層的 critical path、decision sequence 與 gate readiness 是錯的；若照其順序執行，會先承諾歷史修改（WP-00C）並在 shadow router 未建立前安排 replay calibration，且 G0 gate 失去把關作用。

**必要修正**

- 由單一 edges 集合用程式生成 `critical_path`、`next_decision_sequence` 與 `gate` ready 條件；加入自動檢查：critical path 每段必須是 edge、sequence 必須是 topological order、`GATE-G0` 必須依賴對應 G0 WPs。
- 分開 WP-01E 的「建立 replay corpus」與「shadow router false-negative calibration」；若後者需要 WP-01C，明確連邊並統一 ROADMAP／backlog／DAG 順序。

## 4. Advisory（不阻擋，但應修正）

1. **`+566` 應為 `+564`**：以 L1 的 S0 phase 1=1,202、至 19:45=1,766 重數，14:58:35 後至 19:45:06 是 564 calls；`+566` 來自把 14:58 前累計寫成 1,200（若以 14:55:57 goal-complete call 為錨，則是 573）。見 `research-report.md:51,79`、`deliverables/RCA_MATRIX.json:76,428`、`deliverables/RCA.md:51`、`lanes/L3-audit-recheck/claim_audit.json:182,262`。
2. **「554 dots、3 s」措辭易誤讀**：`pytest-aes-full.txt` 沒有 elapsed summary；檔案中實際是 554 個 `.` + 3 個 skip marker `s`，搭配 receipt exit 0 才能合理表述為 554 passed/3 skipped。建議把「3 s」改寫為「3 個 skip marker `s`」。
3. **Owner decision 與 owner-gated WPs 未完全對齊**：backlog 有 12 個 `owner_decision_required=true`（WP-00A、00D、01C、02C、03A、04A、04C、04E、05A、05B、06A、07A），`OWNER_DECISIONS.md` 的 D1–D5 未逐一明示 WP-02C severity floor、WP-03A change class、WP-04C U1/bridge 單一通道、WP-04E wrapper、WP-05B HostAdapter、WP-06A eval；D1 的整體 CR 候選授權是否涵蓋各項應說清楚，否則實作時會停在 Owner gate。
4. **`report-audit.json` 是結構覆蓋，不是語意定位證明**：它只驗 6 個 explicit file locators，16 個 basename locators（`AGENTS.md:25`、`HANDOFF.md:39`、`REPORT.md:1` 等）仍為 `UNKNOWN_OR_AMBIGUOUS_SOURCE`。主報告 Citation Anchors 建議使用可解析的相對路徑（如 `AES/AGENTS.md:25`）。
5. **外部 ledger 短摘未覆蓋所有被引數字**：S03 的 10.6×/79%、S06 的 $0.25/$1.50/$10 只存在於 note/limit 而非 `quote`；S18 的 7.4%/55.9% 未出現在 ledger，且 S18 的 `claim_mappings` 對 C05 重複出現 `supports` 與 `adjacent_only` 兩個 stance。主報告未把這些效果量外推 AES，故不阻擋；但若要保持可重讀性，應把每個被引數字對應的原文短摘與單一 stance 存檔。
6. **WP-04C 的 dedupe 驗收應明示歷史範圍**：`duplicate body bytes drop while all refs resolve` 需改為只處理新建／非歷史、非 pinned body；r14–r20 的 sealed evidence body 不得刪。這是防止實作者以全域 dedupe 違反不變量。
7. **WP-05A 階段不一致**：ROADMAP 放 G0，backlog 為 P1 且依賴 WP-00D；若它確為 G0 退出條件，需加入 `GATE-G0` 入邊並修正 priority/phase；否則從 G0 表移到 G4。

## 5. 逐題審查結論

| 指定問題 | 結論 | 摘要 |
|---|---|---|
| 1. 主張是否超出證據等級／false completion／未量測當已證／政策當 hard gate／外部效果量外推 | **通過** | 主報告明確標 `RESEARCH_AND_PLANNING_ONLY`、`TEST_ENV_ONLY`；「改一檔全量」被判為政策而非自動 gate；EDL `status=IMPROVED` 但 `cost/tokens=NOT_MEASURED` 已明示；外部廠商效果量不當 AES 預期；prototype 不冒充 runtime。 |
| 2. 是否遺漏或錯引關鍵數字／檔名／line／日期 | **部分不通過** | 大部分數字與日期可對；`+566` 應為 `+564`；「3 s」措辭含糊；report-audit 多個 basename 未解析；其餘關鍵檔名與行號抽查對得上。 |
| 3. 是否違反 thin control plane／歷史不可變／fail-closed／raw vs semantic／active writer | **不通過（有 blocking）** | thin control（不新增 runtime）與 active writer 邊界寫得正確；但 WP-00C 修改 r20 違反歷史；LIGHT skip FSAR 違反 fail-closed；cache schema 未綁 oracle/test 且 prototype 只驗 normalized key，raw/semantic 邊界未落地。 |
| 4. 工作包／DAG 是否有循環、危險啟用順序、驗收不清 | **不通過（有 blocking）** | DAG 無 cycle、depends 與 edges 一致、驗收數量非空；但 critical path 6/11 非 edge、next sequence 將 WP-01E 置於其 dependency WP-01C 前、GATE-G0 無入邊；WP-05A 階段不一致。 |
| 5. 五鏈＋兩斷點、2026-12-01 後外部交叉、Owner decisions 是否可用 | **大致可用，需修補** | 7 個鏈路／斷點均有 WP 與 KPI；33 筆窗口內來源與 7 項缺口標示明確；Owner D1–D5 可用，但未逐一映射所有 owner-gated WPs。 |
| 6. 是否真正回答原始意圖（RCA＋session 實況＋外部＋升級修補規劃） | **是** | 有 session 量化、程式實況、RCA 11 項、外部三角、分級／證據經濟／治理／五鏈規劃；問題不在缺題，而在 blocker 修正前不可施工。 |

## 6. 唯讀檢查命令與結果摘要

本審查只執行下列唯讀動作：

- `Get-ChildItem -LiteralPath <run-dir> -Recurse -File`：建立檔案清單與大小。
- 以 PowerShell `Get-Content` 逐檔行號閱讀指定的 19 檔案，並抽查 `evidence/report-corpus/AES/...`、`scripts/convergence_harness.py`、`scripts/test_convergence_harness.py`。
- `python -B -`（stdlib `json`）parse 9 個 JSON，核對：
  - `SOURCES` = 33；
  - L2 `source_map` = 42 claims / 171 evidence rows；
  - backlog = 25 WPs；DAG = 31 nodes / 46 edges；topological sort = 31/31（無 cycle）；
  - critical path 非 edge transitions = 6；
  - sequence 違反依賴 = `WP-01E depends WP-01C`；
  - `GATE-G0` incoming = 0。
- `Get-FileHash -Algorithm SHA256`：`research-report.md` 與 `SOURCES.json` 指定的 report/L4 sha256 均相符；`evidence/harness/unittest.log` sha256 與 receipt 相符，log 顯示 `Ran 16 tests ... OK`。
- 只讀 S0 JSONL 重數 `response_item` tool calls：總 1,819；截至 14:58:35 為 1,202；截至 19:45:06 為 1,766；差額 **564**。
- 重數 `pytest-aes-full.txt`：554 個 `.`、3 個 `s`。

未執行：`full_scope_gate.py`、任何 pytest、`validate_r20_negative.py`、AES runtime 修改、任何寫入 AES/CKRS/PA repo 的動作。
