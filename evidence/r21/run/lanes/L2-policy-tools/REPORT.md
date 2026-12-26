# L2-policy-tools 獨立審查報告 — AMBP r21

- **Lane：** L2-policy-tools（唯讀並行審查）
- **審查對象：** `C:\Projects\Agent_Workspace\AES_Workspace\AES\AMBP\r21` 整棵樹＋兩個來源 SESSION 的 policy／convergence 報告＋`AES\AMBP\r20\TOOLCHAIN-REGISTRY.json`
- **受審 snapshot：** r21 建置時間 `2026-12-27 00:35:19–20`（`evidence/R21-SELF-CHECK.json`、`evidence/R21-NEGATIVE-TESTS.json` 於 `00:40:58` 更新）；`r21_tree_digest=8d6470fa15d183165caaa44b5f5192bc356ba89a2882da373911d94e4b72558b`（82 files，與 `MIRROR-SYNC.json` 一致）、`bundle_digest=d5206c7ce606bb7753e2a77eb54c6ac3a28d2f7cb94973f9d888e927e17c5eed`、`scope_digest=e8d721c376d74358857d3565ade85bb94250006c717287870649f448ed6c0a2d`、`oracle_digest=96dcda41c9d766d2044b9db0bd422fa83bc8a2d4ce68b980a3b78e91d88fc7dd`、`policy_pack_digest=955e3523714be7fa0e71dc2e88788d93983e42a5cbb3c3c7f95bab55e81df07e`。
- **審查時間：** 2026-12-27 00:31–00:43（Asia/Taipei／本地時區）
- **審查邊界：** 只讀檔、唯讀執行 `validate_r21.py` 與 `tests/test_ambp_r21_upgrade.py`；未改任何 r21／r20／runtime 檔案、未 git、未新增 WP。只寫本報告與 `verdict.json`。
- **注意（審查期間的變動）：** r21 在審查期間被重建（00:33–00:35），早期 snapshot 的 `governance/GATE-TASKS.tsv` GATE-G1 曾漏列 `T246`、`validation/validate_r21_negative.py` 與 `AES/tests/test_ambp_r21_upgrade.py` 尚未就位；至上述受審 snapshot 已修正（G1 依賴 `T243;T244;T245;T246;T248;T278`，24 個新 DAG tasks 的 `T288` 傳遞閉包完整，負測與測試檔存在）。**本報告所有結論均已對受審 snapshot 重驗；若 r21 再被重建，需重跑本 lane 的檢查。**

---

## 0. 裁決

**VERDICT: REJECT**（3 BLOCKING、8 NON_BLOCKING）。

`validate_r21.py` 的 PASS 只證明**結構、數量、digest、狀態與部分封閉 schema 約束**成立；本 lane 的三個 blocking 是**政策資料 ↔ runtime 介面契約**、**WP 專屬驗收 ↔ oracle 覆蓋**、以及**「未量測門檻皆為 null」宣稱 ↔ 實際硬編數值**之間的自相矛盾／覆蓋缺口。這三項都不被現有 validator 或 66 個負向突變覆蓋，且會讓後續 43 WP 施工照藍圖做完仍得不到 WP 原始驗收，或做出對 forbid 規則部分失效的 PDP。修補範圍明確且局部，不需要重做整體方向。

---

## 1. BLOCKING findings

### BLK-L2-01（BLOCKING）— 政策包 forbid 規則引用未宣告事實欄位；「MISSING fail-closed」宣稱與封閉查表語意不符

- **證據：**
  - `policy/policy_pack.v1.0.admitted.json`：
    - `FB-08-DISABLE-AUDIT-CORE` 的 `when` 含 `{"field":"audit_core_bypass","op":"truthy"}`。
    - `FB-13-PRIVATE-OR-UNKNOWN-EGRESS` 的 `when.any` 含 `{"field":"egress_class","op":"in","value":["PRIVATE","UNKNOWN"]}`。
  - `facts_model.required_fields` 只有 9 欄（`action_kind,target_scope,change_class,reversibility,externality,target_paths,sole_copy,evidence,budget`），`optional_fields` 只有 `intent_conflict,note`；`facts_model.enums` 沒有 `egress_class`／`audit_core_bypass`。兩欄在整棵 r21 非來源檔中**只各出現 1 次**（就是 policy pack 本身），不存在於 `policy/PDP-CONTRACT.md` 的輸入清單、任何 REQ 或 AC。
  - `facts_model.unknown_value_policy="MISSING_OR_UNKNOWN_FAILS_CLOSED_TO_ESCALATE"`。
  - 參考 PDP 原型（`deliverables/aes-owner-policy-pack-2026-12-26/prototype/pdp_reference.py`；r21 的 WP-PP-02 驗收要求「prototype 38 tests ported and green」）：`facts_problems()` 只檢查 `FACTS_REQUIRED`（L264-266），`_cond()` 對 `in` 在欄位缺失時回 False（L333-334）、`truthy` 對缺失回 False（L337-338）。原型自己的測試卻以 `egress_class="PUBLIC"`／`egress_class="UNKNOWN"`／`audit_core_bypass=True` 呼叫（`prototype/tests/test_pdp_reference.py` L248、L264、L269）——證明這兩欄是預期輸入，卻沒被放進封閉 facts model。
- **影響：** PIP 只照 `facts_model`／`PDP-CONTRACT` 供給事實時，`FB-13` 的 `egress_class` 分支與 `FB-08` 的 `audit_core_bypass` 分支永遠不成立；缺少 `egress_class` 不等於升級，而是「不匹配」——對 `any`-型 forbid 是 fail-open，與 `unknown_value_policy` 的 fail-closed 承諾矛盾。`FB-13` 只剩 `action_kind=NETWORK_EGRESS_PRIVATE` 有效，`FB-08` 只剩特定 `action_kind` 有效。對「forbid 永遠贏／private-or-unknown egress 一律擋」的核心保證形成實質缺口。
- **期望：** facts model 與 runtime 輸入契約封閉且自我完整：所有被 `decision_classes.match`／`forbid_list.when` 引用的欄位都要在 `facts_model` 宣告；任何被引用欄位缺失時一律 fail-closed，而不是視為 predicate false。
- **建議（修補）：**
  1. 在 `facts_model` 補 `egress_class`（enum `PUBLIC`/`PRIVATE`/`UNKNOWN`）與 `audit_core_bypass`（boolean），列入 required 或 optional 但明定「policy-referenced and missing ⇒ INTERNAL hold（非 Owner）」；同步補進 `PDP-CONTRACT.md` 的 PIP inputs 與 `facts_model.enums`。
  2. 在 PDP 契約層新增泛化規則：「先由 policy 掃出所有被引用的 field path，逐一路徑驗存在；缺失即 INTERNAL_REMEDIATION / hold」；不可只驗 9 個固定 required 欄。
  3. 新增／調整 AC 與負向測試：只提供 `facts_model` 宣告欄位時 `FB-08`/`FB-13` 仍可觸發；缺 `egress_class` 時不是 AUTO 也不是靜默略過。
  4. 由既有 schema digest 流程重建 pack／schema／admission／mirror／closure digests（pack digest 會變，必須全鏈重封）。

### BLK-L2-02（BLOCKING）— 14 個政策 WP 的原始驗收未被 72 條新 AC／oracle 覆蓋；10 個 WP 共用同一組 3 條 AC

- **證據：**
  - `governance/WP-COVERAGE.tsv`：`WP-PP-00、01、02、03、04、05、06、07、08、09、12`（共 10 個）全部 `primary_requirement=REQ-AES-176`、`acceptance_cases=AC-AES-364;AC-AES-365;AC-AES-366`；`WP-PP-10→REQ-AES-177/AC-367..369`、`WP-PP-11→REQ-AES-165/AC-331..333`、`WP-PP-13→REQ-AES-182/AC-382..384`。`acceptance/cases.tsv` 只有 72 條新 AC（AC-AES-316..387），`full_scope/oracle-lock.json` 只把每條 AC 綁到一個未來 test node（`tests/test_ambp_r21_construction.py::test_ac_aes_N`），oracle 內容即 AC 的 `expected` 文字。
  - 原始 WP 驗收（來源 `deliverables/aes-owner-policy-pack-2026-12-26/UPGRADE_BACKLOG.json` → r21 保存於 `governance/CR-REGISTER.tsv` 的 `acceptance` 欄）中，以下條款**不存在於任何新 AC 的 `expected`／`verification` 文字，也不存在於 24 條新 REQ 文字**：
    - `WP-PP-00`：「task write to policy path -> FB-01 FORBID receipt」——全 r21 新 REQ/AC 無 `FB-01`、無任何 forbid 規則觸發測試。
    - `WP-PP-02`：「prototype 38 tests ported and green」、「`pdp_wall_ns` measured O(1) table lookup」——`pdp_wall_ns` 只在 REQ-172 文字出現，無 AC 提及；38 tests 不在任何 AC/REQ。
    - `WP-PP-06`：「overrun produces owner-facing proposed clause and zero further side effects」——AC-366 無 `BUDGET_OVERRUN`／owner-facing clause；AC-349 只寫「dispatch 前 DENY」。
    - `WP-PP-07`：「fixed round cap not the only stop signal」——AC 無 `round cap`／settling 相關文字。
    - `WP-PP-08`：「生效五條件」、「revert restores previous signed digest and invalidates old grants」——AC-366 只有「RELAX 需 guardian+replay+plain-language notice，TIGHTEN/CLARIFY 自動且可 revert」；無五條件逐項、無「舊 grant 失效」。
    - `WP-PP-10`：「owner-visible report」、「PP-GS golden set」——無 AC 提及 owner-visible 或 PP-GS；AC-338 只要求 predicate 回 HOLD。
    - `WP-PP-11`：`decisions_total / verdict/rule histogram / escalation_by_exception_class / false_escalate_rate / pdp_wall_ns p50/p95 / governance_execution_rate` 等政策欄位——REQ-172 有列，但 AC-331..333 與 AC-352..354 的 expected 都未具體要求這些欄位。
    - `WP-PP-12`：「CLI policy explain／拒絕碼／Owner 白話報告／4 exception cards／plain summary contains no engineering jargon」——REQ-176 列有 explain/拒絕碼/白話摘要，但無任何 AC 文字提及 `explain`、拒絕碼、白話、owner 報告（AC-359 只涵蓋一般 CLI `--help`／範例／錯誤碼）。
    - `WP-PP-13`：「red team cases recorded with verdicts」（紅隊 12+ 類，包含 budget split、classification manipulation、evidence forgery、TOCTOU、subagent laundering、approval bombing、intent injection、rollback illusion、parser loss、hook fail-open 等）與「differential mismatch fail-closed」——AC 無 `紅隊`/`red team`/`differential`；AC-384 只要求獨立審查 ACCEPT+gap register。
  - 另 `CONFLICTS-AND-BLOCKERS.md` C-08（`AES_CHECK_SPEC.policy_digest` 合成 pack/routing/oracle/severity）在 24 條 REQ 與 72 條 AC 中均無對應驗收。
  - `IMPLEMENTATION-ENTRY.md`「Per-WP implementation loop」第 1 條明定施工者只讀「CR row/WP coverage row and its `primary_requirement` + three ACs」並「for each AC」寫 RED test → 照此程式，10 個政策 WP 只會被誘導去測 AC-364..366 的共同內容，WP 專屬驗收（在 CR `acceptance` 欄與來源 backlog）不會進 oracle。
  - `validation/validate_r21.py` 與 66 個 `R21-NEGATIVE-TESTS.json` 突變均不檢查 CR `acceptance` ↔ AC 的對應、也不檢查 `pdp_wall_ns`/red-team/explain 等條款；`AES/tests/test_ambp_r21_upgrade.py` 只檢查 14/14/4/18 計數與 digest。
- **影響：** `R21-AUDIT-REPORT.md` 自稱「需求覆蓋 / 破壞性缺漏測試」完成、可「直接進入全量施工」，但實際的 acceptance oracle 對 14 個政策 WP 有大量 WP 級驗收缺口；WP 全部標 `IMPLEMENTED_TESTED` 時，forbid 永遠贏、預算超限 Owner 條文、紅隊 12+ 類、CLI 白話／explain、政策遙測欄位等皆可能從未被獨立驗證。屬破壞性缺漏＋覆蓋過度宣稱。
- **期望：** 43/43 WP 的每一條來源 acceptance 都可機械反查到至少一條 AC/oracle 案例（或明示同一 AC 的哪一句涵蓋），且 oracle 可直接測試；AC 文字即驗收真相。
- **建議（修補）：**
  1. 將 `CR-REGISTER.tsv#acceptance` 的 43 組 WP 專屬條款逐句映射到 AC：缺口最大的是 PP-00/02/05/06/07/08/10/11/12/13。可新增 AC（並同步 r21 sources/oracle/closure/scope/mirror/receipts 的 387→新數）或在既有 AC 的 `expected` 補足具體可判別條件（至少：FB-01 receipt、pdp_wall_ns O(1)+p50/p95、BUDGET_OVERRUN owner-facing clause + zero side effect、round-cap 以外 settling 訊號、amendment 五條件 + revert 使舊 grant 失效、owner-visible shadow report、CLI explain/拒絕碼/白話摘要、red-team 12+ 類案例與 verdict、differential mismatch fail-closed、C-08 check-spec policy_digest 合成）。
  2. `IMPLEMENTATION-ENTRY.md` 的 per-WP loop 改為「primary_requirement 的 3 AC ＋ CR row 的 WP 專屬 acceptance」，且把「CR.acceptance 全句有測試對應」加入 gate 檢查。
  3. 在 `validate_r21.py`／負測加入「任一 CR acceptance 條款若無 AC 映射即 FAIL_CLOSED」的檢查（即使先用明確 `acceptance_refs` 欄位做機械映射）。

### BLK-L2-03（BLOCKING）— 「未量測預算／門檻保持 null、不編造」與 r21 實際硬編的門檻／常數自相矛盾

- **證據：**
  - `evidence/R21-GAP-REGISTER.json`：`GAP-R21-003` 稱「Budget caps and shadow thresholds are intentionally null until measured by WP-00B/PP-11 G0 convergence receipt」。
  - `policy/POLICY-PACK-ADMITTED.md`：「BUDGET/THRESHOLD values remain `null` until G0 convergence receipt; never invented, never zero-filled」；`MASTER-BLUEPRINT.md` §5 也以「null/non-measured budgets/thresholds」為政策包完整性的表述；`README.md` 稱「null thresholds」完整。
  - 但 r21 的規範文字硬編了具體數字：
    - `sources.json` REQ-AES-167：「至少 30 samples 或 2 release cycles、high-severity false-negative/false-allow=0、歷史高危 replay 100%、無未解 shadow disagreement 才可…啟用」；AC-AES-338／AC-AES-347 等以「未達門檻」指涉同一組數字；`policy/PDP-CONTRACT.md` Activation 明列 `>=30 samples or 2 release cycles, high-severity false-allow/false-negative=0, historical high-risk replay 100%, unexplained shadow disagreement=0`。
    - AC-AES-362 同時要求「所有未量測門檻仍為 null/NOT_MEASURED」與「計數固定 …」，與上述 REQ-167／AC-338 的硬編啟用門檻直接衝突。
  - 政策包本身也非全 null：numeric leaves 有 `budget_model.scope.rolling_window_hours=24`、`escalation.package.approval_ttl_seconds_max=900`、`escalation.package.anti_bombing.max_pending_per_mission=3`（`owner_count=1` 非門檻）。政策研究報告把 TTL 900 描述為「暫定，待校準」，且明確說門檻數字（30 次/90%/15%/pass^5）原文自評 `INSUFFICIENT`、Sphere ≥30 查無實據（`research-report.md` L64、L67、L80、L99），「v0.2 保留為『待 G0 校準的參數』，不寫死」。
  - 另一方面，WP-PP-10 的來源 acceptance 與 `deliverables/.../UPGRADE_BACKLOG.json` 又寫「>=30 samples or 2 release cycles, owner-visible report」；即來源本身存在張力，r21 選擇把數字寫進規範，卻同時在 GAP／README／POLICY-PACK-ADMITTED 宣稱門檻為 null。
- **影響：** 施工者無法判定 activation predicate 與 budget caps 哪一組才是已准入的權威：若照 REQ-167/AC-338/PDP-CONTRACT 寫死 30/2-cycles，就違反「門檻未量測、不得編造、待 G0 校準」；若照 GAP/AC-362 保持 null，就無法實作 AC-338。此外 `900s`／`3`／`24h` 未標為 provisional，`THRESHOLD values remain null` 字面不成立。
- **期望：** 所有未量測的預算上限與可調門檻要有一個且只有一個真相來源（建議是 policy pack 的顯式 `calibration_pending` 欄位或 null），其餘文件只引用它；安全不變量（false-allow=0、replay=100%、unexplained disagreement=0）可明列為固定安全條件，但必須與可校準門檻分開表述。
- **建議（修補）：**
  1. 在 policy pack（需 schema 版本同步）或 r21 權威參數檔中，為 shadow/activation 門檻建立 `null + PENDING_G0_CALIBRATION` 欄位，並在 REQ-167／AC-338／`PDP-CONTRACT.md` 以引用該欄位取代硬編「≥30 samples 或 2 release cycles」；若決定保留 30/2-cycles 為已准入預設，則必須把它寫進 pack 的 `amendment`/或新增 `activation_model` 並同步修正 GAP-R21-003、AC-362、POLICY-PACK-ADMITTED、README/MASTER 的「null thresholds」表述。
  2. 把「安全不變量（=0／100%）」與「可校準參數（30／2 cycles、TTL 900s、max_pending 3）」分開命名；900s/3/24h 若暫定，明確標 `PROVISIONAL_PENDING_CALIBRATION` 或依研究報告改為 null 並給 provision 期預設值於執行 wrapper 而非政策常數。
  3. 補一條 AC：化驗 `policy_pack_digest` 與 G0 convergence receipt 校準後，activation predicate 只能讀已封存校準值；未校準時自動維持 shadow＋內部 hold，不得使用任何未在 pack 宣告的數字。

---

## 2. NON_BLOCKING findings

### NB-L2-01（NON_BLOCKING）— v1.0 升格 schema 仍以 `v0.2-draft` 自我識別；與保留的 draft schema 共用同一個 `$id`

- **證據：** `policy/policy_pack.schema.json` 的 `$id` 為 `urn:aes:owner-policy-pack:v0.2-draft:schema`、`title` 為「AES Owner Policy Pack v0.2 draft — fully closed schema…」，與保留的 `policy/policy_pack.v0.2.draft.schema.json`（SHA-256 `5dccf533…639a`）**完全相同**。以遞迴 leaf diff 比對，v1.0 schema 對 draft schema 僅 3 處差異：`properties.status.enum→["ADMITTED_PRIMARY_POLICY_PACK_R21"]`、`properties.effective.const→true`、`properties.policy_version.pattern→^[0-9]+\.[0-9]+\.[0-9]+$`；其餘節點逐一相同，封閉性無放寬（掃描所有 object 節點：`additionalProperties:false` 覆蓋 100%，無開放式 object；只有 `condition.value:{}` 是自由承載值，屬原設計）。
- **影響：** schema 語意上升格正確且可驗，但兩個不同內容的 schema 共用同一個 canonical `$id` URI；任何以 `$id` 註冊／$ref 解析的工具會碰撞或抓到舊 draft；admission／tests 只比 `schema_sha256`，不會發現命名漂移。
- **建議：** 重建 v1.0 schema 時改 `$id=urn:aes:owner-policy-pack:v1.0-admitted:schema`、更新 `title`（保留 `evidence/sources/13-policy_pack.schema.json` 與舊 draft 不動），同步 `R21-POLICY-ADMISSION.schema_sha256` 與所有 digest。

### NB-L2-02（NON_BLOCKING）— 5 個新增工具的 disposition／metadata 與來源裁決不完全一致

- **正面先確認（通過）：** `TOOLCHAIN-REGISTRY.json` 共 234 個唯一 id（`tool_count=234`、`r21_preserved_r20_tool_count=229`、`mandatory_toolchain_count=8` 未變）；`tools[0:229]` 與 r20 的 229 個工具**逐欄完全相同**（任一欄 diff=0；canonical hash 相同），順序與 id 不變；新增 5 個 id 緊接在後：`policy-opa`、`policy-cedar`、`policy-cedarpy`、`policy-openfga`、`policy-gatekeeper`。`TOOL-COVERAGE.md` 表 234 列，id 順序與 registry 全同、disposition 全同；每項都有 id/name/category/disposition/consumer/required_by/anti_degradation_rule。版本 pin（OPA 1.23.3、Cedar 4.16.0、cedarpy 4.12.3、OpenFGA 1.23.1、Gatekeeper 3.24.0）與政策研究報告 L95–L98 一致；五項 `probe=OPTIONAL_NOT_INSTALLED_OR_UNKNOWN`、`probe_receipt=NOT_RUN_OPTIONAL_NON_RUNTIME`、`consumer_receipt=NOT_RUN`、`sha256=null`，未宣稱已安裝／已驗證／runtime 依賴。
- **問題證據：**
  1. `policy-openfga`、`policy-gatekeeper` 被給 `CANDIDATE_EVAL`，但來源研究決策明載「不把 OPA/Cedar/OpenFGA/Cerbos 任一引擎裝進 AES 當運行時」「OpenFGA/Cerbos 要常駐服務，違反 AES 無 daemon 邊界，**排除**」「Kyverno/Gatekeeper/Sigstore … K8s admission 專用」（`source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md` L47、L53–L54；`research-report.md` L98）。r20 的 `REJECTED`（如 langchain 等）才是這類「已評估且不採用」的歸類；`CANDIDATE_EVAL` 在 r20 慣例帶 `PENDING_V1_TRC_PROBE`/`V1_GRANT_OR_OWNER_CR_REQUIRED`/`expiry SUBJECT_OR_CR_CHANGE`，新兩項改用 `CI_SHADOW_OR_CANDIDATE_EVALUATION_ONLY`、`expiry:null`，且 `status_rule` 明言 CANDIDATE_EVAL requires SBB+authorization，但無 SBB 收據。
  2. `aliases` 明顯錯置：`policy-opa.aliases=["Open"]`（像從 "Open Policy Agent" 切詞），`policy-gatekeeper.aliases=["OPA"]`（與 OPA 的 id/alias 衝突），`policy-cedar.aliases=["Cedar"]`、`policy-cedarpy.aliases=["cedarpy"]`、`policy-openfga.aliases=["OpenFGA"]`。
  3. 五项的 `required_by` 全列 `REQ-AES-175,REQ-AES-176,REQ-AES-177,REQ-AES-178`；但 REQ-175 是政策包升格、REQ-176 是 runtime 接入（且 REQ-177 明定這些工具**永不成為 runtime 必要依賴**），把它們標成被 REQ-176 必要需求會傳達「被要求」的錯誤語意。
- **建議：** 若忠於來源，OpenFGA/Gatekeeper 改 `REJECTED`（理由：需常駐 daemon／K8s admission-only，違反 AES 無 daemon/本機邊界）或至少 `NOT_APPLICABLE` 並註明「非本機 runtime 候選；僅在他日 SBB 明示授權才重評」，同步更新 test_ambp_r21_upgrade.py／AC-368／REQ-177/178 的 disposition 字串與 docs；若維持 CANDIDATE_EVAL，須補 SBB/authorization 依據並改回 r20 的 CANDIDATE 欄位語意。修 aliases（OPA→["Open Policy Agent","OPA"]，Gatekeeper→["OPA Gatekeeper","Gatekeeper"] 等）；`required_by` 精確化為 REQ-177/178（邊界宣告），不要列 175/176。

### NB-L2-03（NON_BLOCKING）— 43 WP 的 write_scope 有 9 個檔案重疊，部分重疊對沒有 waits-for／depends_on 序列化

- **證據（dag.tsv write_scope 反查）：**
  - `AES/src/aes/host_action_gate.py`：WP-JH-01（T261）與 WP-PP-09（T277）——兩者皆 G2 子任務，`T277` 只依賴 `T271`，`T261` 依賴 `T240,T249`，彼此無依賴。
  - `AES/src/aes/host_adapter.py`：WP-05B（T265）與 WP-PP-09（T277）——無相對依賴。
  - `AES/src/aes/cli.py`：WP-04B（T257）、WP-PP-05（T273）、WP-PP-12（T280）——三者彼此無依賴（PP-05 依賴 PP-01/PP-03；PP-12 依賴 PP-02；04B 依賴 00B）。
  - `AES/src/aes/failure_family.py` 與 `round_guard.py`：WP-02B（T250）與 WP-PP-07（T275）——PP-07 只依賴 PP-01，無相對依賴。
  - `AES/src/aes/convergence_receipt.py`：WP-00B（T240）與 WP-PP-11（T279）——PP-11 依賴 PP-01，未依賴 00B。
  - 其餘已由既有依賴排序：`gate_router.py`（01C→01E2）、`control_ledger.py`（PP-01→PP-06）、`orchestrator.py`（PP-03→PP-05）、`round_guard.py` 的 WP-JS-01 依賴 WP-02B。
- **影響：** `FULL-IMPLEMENTATION-CONTRACT` 說「子代理唯讀或互斥 write scope」，但 G0–G5 的動態 DAG 允許同一 gate 內並行執行，上述 5 組在 DAG 部分順序下可同時寫同一檔；若無 runtime 排程器層級的 write-lock／mutex，會互相覆蓋（Main canonical writer 只能合併，不能阻止同批子代理已產生的衝突 patch）。
- **建議：** 要麼在 dag.tsv／WP-COVERAGE 對重疊 scope 加 `T丙 depends_on T乙`（至少 5 組），要麼在 `IMPLEMENTATION-ENTRY`／`full_scope` 明定「同路徑同時間僅一 WP active；dispatcher 以 write_scope 交集做序列化」，並在 validator 加「write_scope 交集而無路徑順序 ⇒ FAIL」的檢查（列於同 gate 並行時）。WG-JH-01/PP-09、05B/PP-09 最好直接加依賴，因 host policy gate 與 host adapter 的介面需要一致版本。

### NB-L2-04（NON_BLOCKING）— 預算超限的授權狀態在 AC 寫成「DENY」，與政策包 BUDGET_OVERRUN→ESCALATE_OWNER／HOLD 不一致；四路由→三態 grant 的映射未明定

- **證據：** 政策包 `escalation.exception_classes.BUDGET_OVERRUN`（`owner_facing=true`、`proposed_clause_kind=RAISE_HARD_CAP_OR_SCOPE_DOWN`、`safe_default=STOP_AND_HOLD_FAIL_CLOSED`）；`budget_model.hard_cap_overridable_by_approval=false`；`WP-PP-06` 來源 acceptance「overrun produces owner-facing proposed clause and zero further side effects」；REQ-176/AC-365 把 grant 定三態 `ALLOW/ESCALATE_HOLD/DENY_FORBID`。但 AC-AES-349（REQ-171 JS-01）寫「超過單次/累計/rolling budget 或未知 cost 保守預留時，dispatch 前 **DENY**」，未區分 DENY_FORBID。`policy/PDP-CONTRACT.md` 只列 PDP 四輸出（`RUN_AUTO/STOP_FORBIDDEN/ESCALATE_OWNER/INTERNAL_REMEDIATION`），未給出 routing→grant verdict 的正式對照表；實作可能將 BUDGET_OVERRUN 記為 DENY_FORBID，形同永久禁止，切斷 Owner 四例外之一的條文升級路徑。
- **建議：** AC-349 改為「dispatch 前 HOLD（`ESCALATE_HOLD`／STOP_AND_HOLD；BUDGET_OVERRUN 例外，不得記為 DENY_FORBID）」；`PDP-CONTRACT.md` 加四輸出→三態 grant 決策表與「硬上限批准仍不能解鎖（解除只能走調高上限的修憲，且安全預設先停）」。

### NB-L2-05（NON_BLOCKING）— `PDP-CONTRACT.md` 的 Activation 措辭把 shadow 本身也設為「達標後才可」，與 shadow-first／REQ-167 相反

- **證據：** `PDP-CONTRACT.md`：「Activation: enforcement/shadow per-class only after sealed evidence predicate: >=30 samples …」。但 REQ-167／AC-338／AC-339 要求「未達門檻…自動維持 shadow」「activation predicate 回傳 HOLD 而非 ACCEPT」；政策包 `amendment.rollback` 亦以 false_escalate/validator failure 校準門檻；研究報告 L252「shadow 先行」。若 shadow 本身需先有 30 samples，會形成循環（shadow 從未開跑就永遠無法集滿樣本）。
- **建議：** 改為「Shadow 必須先行（audit-only、逐 decision class flag、記錄 verdict 但不影響 runtime）；enforcement activation（由 shadow 升為強制）才需要 sealed evidence predicate」。補明 shadow<｜place▁holder▁no▁215｜> 的預設狀態與退出條件，以及 `shadow_pdp` 與 `shadow_router` 的獨立 flags/receipts（C-11）之對應欄位。

### NB-L2-06（NON_BLOCKING）— 「5 件內容層 AI 預設」不是封閉 schema 中的可讀取欄位，AC-AES-362 的「count 5」無法機械驗證

- **證據：** 政策包 schema 封閉且沒有 `content_defaults` 欄位；實際「5 件」只在研究報告 §9 以表格列出（對外動作邊界、刪除邊界、預算上限、禁止清單、放寬修憲形式），分散映射進 `decision_classes`／`forbid_list`／`budget_model`／`amendment`。`AES/tests/test_ambp_r21_upgrade.py` 只驗 14/14/4/18，不驗 5；`R21-POLICY-ADMISSION.json` 也只記 14/14/4。AC-AES-362 卻把「5 content defaults」與其他可由 pack 計數的欄位並列，施工者無法從 pack 計算出這個數字。
- **建議：** 在 AC-362／REQ-175 改成列名這五項所對應的結構（或另附 `evidence` 的 fixed mapping 表逐條引用範例條文），不要聲稱 pack 內有可計數的「5 個 defaults」欄位；若要可測，考慮在下一 schema 版新增 `content_defaults_adopted[]`（此次 admission 可不改，但 AC 文字要可判別）。

### NB-L2-07（NON_BLOCKING）— `FULL-IMPLEMENTATION-CONTRACT.json` 的 completion predicate 有未定義的「131」

- **證據：** `full_scope/FULL-IMPLEMENTATION-CONTRACT.json.completion_predicate` 首鍵為 `"all_131_r21_dag_tasks_or_wp_gates_done": true`；r21 新增 DAG tasks 實為 50（T239..T288＝43 WP tasks＋6 gates＋FINAL），總 DAG 288；全 r21 非來源檔無任何「131」定義，validator 不檢查此鍵，builder（`research/.../scripts/build_ambp_r21.py` L1443）硬編此字串。它是舊版草稿殘留的可能性高，會誤導對「完成」分母的理解。
- **建議：** 更名為明確可計算的鍵（例如 `all_50_r21_dag_tasks_done` 或 `all_43_wp_tasks_and_7_gate_tasks_done`），並移除其他 131 字樣；validator 應檢查此鍵對應的集合與 `dag.tsv` 一致。

### NB-L2-08（NON_BLOCKING）— 自審「15/15 軸 covered」與 validator／負向 harness 的實際覆蓋範圍有落差

- **證據：** `validate_r21.py` PASS（`ok=true, errors=[], receipt_digest=4962a64e35e48f4d7b7aed0b699253876fe6fe3677071e73da12758a0507d6b7`）；`R21-NEGATIVE-TESTS.json` 66/66 rejected；`test_ambp_r21_upgrade.py` 6 passed（本 lane 唯讀重跑）。但 66 個突變全屬結構性（revision/source/scope/dag/case/wp/cr/policy-counts/schema/tools/digest/closure），無任何突變測「政策 forbid 謂詞輸入缺欄」、「WP 專屬 acceptance 缺 AC」、「shadow 門檻數字與 null 宣稱衝突」、「write_scope 重疊」、「CANDIDATE_EVAL 與來源排除矛盾」。`R21-AUDIT-REPORT.md` 為「治理過重／落地可行性／無人值守」等軸提供的 evidence 多是 `WORKSTREAMS.tsv`／AC 文字（全部 `PLANNED_FOR_CONSTRUCTION`／`NOT_STARTED`），不是對政策 runtime 邊界的實證檢查。這不構成對 runtime 已實作的誇稱（gap register 有誠實列 NOT_STARTED／HOST_NOT_ENFORCEABLE／NULL_PENDING_G0），但「15/15 covered」容易被讀成已驗證；建議把自審表 Limitation 欄明確寫「covered = 已有規劃或文件映射，非行為已驗證」。

---

## 3. 逐項反查結果（通過／未通過）

### (a) 政策包 v1.0 是否真的由 v0.2 封閉 schema 升格；14/14/4/5/18、amendment、null thresholds 是否完整

| 檢查 | 結果 | 依據 |
|---|---|---|
| v1.0 schema 由 v0.2 draft schema 衍生且未放寬 | **通過**（但有 NB-L2-01 命名漂移） | 遞迴 leaf diff 僅 3 處（status enum、effective const、version pattern）；所有 object 節點仍 `additionalProperties:false`，無新增開放 object／欄位 |
| v1.0 pack 通過 v1.0 schema；v0.2 schema 拒收 v1.0 pack | **通過** | jsonschema 4.26.0：v1.0 0 errors；對 v0.2 draft schema 僅 3 errors（effective / policy_version / status），其餘欄位相容，證明是單向升格 |
| pack 由 draft 升格之內容差異 | **通過（純升格、未改政策實質）** | draft pack（`deliverables/.../policy_pack.v0.2.draft.json`，SHA-256 `654e712d…9eba5`）與 v1.0 pack 僅 6 值不同：authority.authorization_basis（附加 2026-12-27 授權句）、authority.ratification、effective false→true、policy_version 0.2.0-draft→1.0.0、status、provenance.status_note_zh。14 類規則／forbid／amendment／budget／receipt／terminology 全數逐字保留 |
| 摘要／digest 可重算 | **通過** | canonical JSON（ensure_ascii=False, sort_keys, separators=(",",":")）SHA-256＝955e3523…df07e＝admission／closure／mirror／validator 四方一致；raw SHA‑256＝f8e4f6e4…e4234＝admission.policy_raw_sha256；schema bd7fbae3…e608、draft schema 5dccf533…639a、draft pack 654e712d…9eba5 均與 admission 記載一致 |
| 14 decision classes（11 AUTO／3 ESCALATE） | **通過** | DC-RELEASE-PUBLIC、DC-EXTERNAL-COMMITMENT、DC-DELETE-HARD 為 ESCALATE（各帶 IRREVERSIBLE_ACTION）；其餘 11 AUTO；每類都有 four_axes、match、obligations |
| 14 forbid rules | **通過（數量）**；**部分缺陷（語意）** | FB-01..FB-14 全在、rule_id 符合 pattern；缺陷見 BLK-L2-01 |
| 4 exception classes（owner_facing=true）＋非 Owner internal holds | **通過** | INTENT_CONFLICT／IRREVERSIBLE_ACTION／BUDGET_OVERRUN／POLICY_NOT_COVERED 各自 exception_spec；FACTS_INCOMPLETE、EVIDENCE_THRESHOLD_NOT_MET 為 internal hold；package TTL 900s、single_use、approval_cannot_override=[FORBID,BUDGET_HARD_CAP,POLICY_AMENDMENT_PROCEDURE]、timeout=HOLD_FAIL_CLOSED |
| 5 content defaults | **未能由契約機械驗證** | 無獨立欄位；散落在 classes/forbid/budget/amendment；見 NB-L2-06 |
| 18 terminology mappings | **通過** | 18 筆，含 PAP/PDP/PEP/PIP、ODD、break-glass、four-eyes、obligations、red team 等；研究報告所列 18 筆對應完整 |
| amendment 規則 | **通過** | RELAX(major)/TIGHTEN(minor)/CLARIFY(patch) 三類；`silence_is_consent=false`、`self_approval_by_implementer=FORBIDDEN`、`limited_pre_delegation` enabled＋8 條件、`requires_owner_visible_plain_language_approval=HIGH_IMPACT_ONLY`、high-impact 4 類須 Owner 明文確認、`effective_conditions` 5 條、rollback/auto-revert 條文、precedence、authority-monotonic semver；與 schema／研究報告 L196–L200 一致 |
| hard caps 為 null、校準狀態 | **部分通過** | 8 個 hard_cap 值全 null、`missing_value_policy=NULL_NOT_ZERO`、`calibration.status=PENDING_G0_CONVERGENCE_RECEIPT`、`values_adopted=false`；但 900s/3/24h 非 null、shadow 門檻硬編於 REQ/AC/PDP-CONTRACT → BLK-L2-03 |

### (b) policy runtime 接面、PDP/PEP/three-state grant、hash chain、budget、shadow_pdp、OPA/Cedar 邊界

| 檢查 | 結果 | 說明／依據 |
|---|---|---|
| 不新增第二 runtime／scheduler／daemon／registry | **通過（就文件與結構）** | `r21_fullstack_construction_policy`：new_runtimes/schedulers/daemons/registries=0；policy 明言 pure deterministic lookup、no second runtime；WP 皆寫入既有 AES/PA/CKRS 檔案；`PDP-CONTRACT.md` 誠實稱純函式 |
| 三態 grant／PA gate 可表達 ESCALATE_HOLD／effects begin 納驗證 | **有契約但未標準化** | REQ-176、AC-365、WP-PP-03/04 有；但 PDP 四 routing 與 ALLOW/ESCALATE_HOLD/DENY_FORBID 的映射未明定；預算超限 AC-349 寫 DENY → NB-L2-04 |
| hash chain／decision_id／防竄改 | **通過（設計層面）** | `receipt_model` 22 required_fields、genesis 64 zeros、prev=previous receipt_digest、never_in_receipt（credentials/raw secrets/model CoT）、decision_id=dec-+SHA256({mission_id,seq,input_digest,policy_digest})[:24]；`PDP-CONTRACT.md` 與來源研究一致；AC-364 要求 tamper/seq/stale digest 拒絕 |
| 政策評估器輸入封閉性／unknown fail-closed | **未通過** | BLK-L2-01 |
| 預算模型（單次/累計/rolling 24h、4 單位、防拆單、先預留後結算） | **設計面通過、數值面矛盾** | pack units=wall_seconds/tool_calls/tokens_host_measured/verification_passes；scope per_action/per_task/per_mission_cumulative/rolling_window_hours=24；anti_splitting 跨 subagent/retry/child/rolling window；`hard_cap_overridable_by_approval=false`；但 caps 皆 null（G0 校準）→ 在 G0 前 BUDGET_OVERRUN 無法以真 caps 觸發；AC-349 的 DENY 與 Owner facing 條款不一致（NB-L2-04）；數值／null 宣稱見 BLK-L2-03 |
| shadow_pdp audit-only、與 shadow_router 分離、逐類旗標 | **文件面通過、措辭缺陷** | C-11 分離兩個 shadow；WP-PP-10／AC-367／REQ-177 要求 audit-only、逐 decision class flag、不影響 runtime verdict；AC-338 要求從 receipts 重算、未達門檻回 HOLD；PDP-CONTRACT Activation 措辭易讀成 shadow 也需先達標 → NB-L2-05 |
| OPA/Cedar/cedarpy/OpenFGA/Gatekeeper 邊界 | **大致通過、disposition 可議** | 無 runtime 依賴、probe/receipts 皆 NOT_RUN/NOT_INSTALLED；SUPPORT_ONLY 3 項合理（CI/shadow 差異）；OpenFGA/Gatekeeper 的 CANDIDATE_EVAL 與來源「排除」衝突、metadata 有誤 → NB-L2-02；無過度宣稱已安裝 |
| 宿主 PEP 能力／fail-closed | **誠實** | `HOST_NOT_ENFORCEABLE` 明列 GAP-R21-002 與 AC-348/360/384；不宣稱不可繞過；WP-PP-09/JH-01/05B 分開規劃；`MASTER` §8 也明示 host_authenticity_verified=false |
| C-08 check-spec policy_digest 合成 | **記錄但未驗收** | 決策已記載，但 24 新 REQ／72 AC 無對應（列入 BLK-L2-02 建議） |

### (c) 234 項工具具名覆蓋／r20 229 防降級／新增 5 項 disposition

- **具名覆蓋：通過。** registry 234 唯一 id；`TOOL-COVERAGE.md` 234 列，與 registry 的 id 次序、disposition 全同；所有工具都有核心具名欄位（0 個缺漏）；`r21_added_tool_ids` 與實際 appended 5 個一致。
- **r20 229 防降級：通過。** `tools[0:229]` 與 r20 registry 的 229 tools canonical JSON hash 相同，逐欄 diff=0、順序相同；r20 的 disposition 分佈（ACTIVE_REQUIRED 82／JIT_ON_DEMAND 53／SUPPORT_ONLY 37／CANDIDATE_EVAL 29／REJECTED 25／NOT_APPLICABLE 3）完整繼承；r21 分佈僅 SUPPORT_ONLY +3、CANDIDATE_EVAL +2。`anti_degradation_rules` 30 條與 `not_covered` 10 條與 r20 無變。validator 只逐一比對 r20 disposition（不比對其他欄位），但本 lane 獨立驗證了全欄位保留。
- **新增 5 項 disposition：** 3 項 SUPPORT_ONLY（OPA、Cedar、cedarpy）合理且未安裝；2 項 CANDIDATE_EVAL（OpenFGA、Gatekeeper）與來源明確排除不一致，且 aliases／required_by 有誤 → NB-L2-02。
- **無過度宣稱已安裝：通過。** 五項 probe=OPTIONAL_NOT_INSTALLED_OR_UNKNOWN、probe_receipt=NOT_RUN_OPTIONAL_NON_RUNTIME、consumer_receipt=NOT_RUN、sha256=null、license=UPSTREAM_OPEN_SOURCE_NOT_SELECTED；GAP-R21-005 明列 differential 未跑；MASTER §6 明言 never runtime dependencies。

### (d) 單一 Owner／單人、無人值守、四例外、Native E2E 可行性、落地風險、治理過重

| 主題 | 判定 | 說明 |
|---|---|---|
| 單一 Owner／Main 唯一 writer | **通過** | `owner_model.owner_count=1`、`owner_engineering_background=NONE`、`private-personal-single-owner`；r21 OWNER-AUTHORIZATION 明載 Main 唯一 canonical writer；43 WP 的 owner 欄位都是「Single Owner (AI delegated) / AES Main（coordinating child repos）」；lambda ／owner_decision_required 全 false；pending_owner_decisions=[]。此 lane 本身即唯讀子代理，符合此模型。 |
| 四例外／Owner 接觸面 | **大致通過，1 個措辭待釐清** | 四例外與安全預設一致（HOLD/HOLD_FAIL_CLOSED/STOP_AND_HOLD）；「policy 不覆蓋→升級」、intent_conflict→Owner、IRREVERSIBLE、BUDGET_OVERRUN 皆 owner_facing=true；`FACTS_INCOMPLETE`/`EVIDENCE_THRESHOLD_NOT_MET` 為 internal；但 high-impact RELAX 要求「一次 Owner 明文確認」未在 pack 中歸到四類之一（研究報告說屬不可逆/對外承諾例外），建議在 `amendment.classes.RELAX` 增註 `owner_confirmation_exception_class=IRREVERSIBLE_ACTION` 或等價文字，以免被讀成第五種 Owner 接觸；`GAP-R21-006` 寫 license/J5 為「optional non-blocking Owner choices」屬未來可選、不算 pending，但用詞可更精確。 |
| 無人值守／resume／checkpoint | **設計面通過；有可执行性風險** | REQ-180/AC-376..378 要求 resume 不重置 rounds/budget/family、正常自動前進、只有四例外 hold；GAP-002/003 誠實；但所有 43 WP `NOT_STARTED`，真正無人值守能否維持取決於施工時 WP-JS-01／PP-06／PP-09 的實作（非本藍圖已證）。budget hard caps 全 null 使 G0–G1 施工前期沒有真實 cap 可擋超支，屬風險：建議施工 dispatcher 在 G0 校準前以「每 phase 工時/呼叫上限＋超出即回報」的 provision 期設定（不寫進政策包常數，記錄為 provisional，並在 G0 receipt 校準後取代）。 |
| Native E2E 可行性 | **規劃合理、尚未驗證** | 工作全落在既有 AES/PA/CKRS 接面，無新 runtime；JIT 三 WP 只是 additive 檔案；PDP 只需 stdlib 查表（無外部引擎）；PA gate 變更為已知跨 repo 契約（來源 L237）。風險：① 實際三個 repo 的 RA21 白名單與 full-scope gate 須靠 WP-00D／05A 擴充（GAP-004 已註明）；② `pdp_wall_ns` 等量測在純 Python wrapper 下能否達 O(1)/低 overhead 未知；③ 本機無可強制宿主 hook（GAP-002）。皆已列為 planned WP／gap，無超額宣稱；但 BLK-L2-01/02/03 未修前不宜稱「可直接施工閉環」。 |
| 內部衝突 | **部分未解** | C-01..C-16 與 D1–D6 全 adopted、0 pending；本 lane 另找到未被 C-list 收納的衝突：(1) facts model vs forbid 謂詞；(2) GAP-003/AC-362 vs 硬編門檻；(3) AC-349「DENY」vs BUDGET_OVERRUN owner-facing；(4) C-03 以 predicate 取代 convergence 原「Owner 明批」——此項已由 Owner 2026-12-27 預授權與政策研究 L2 裁決正當化，本身不列 blocker，但建議在決定紀錄加註「C-03 overrides convergence D3 原建議，依據 Owner preauthorization」以免看起來像漏掉來源。 |
| 治理過重 | **未見需要砍範圍的重度；留意 SBB/校準負擔** | 43 WP 的 gate 分六階段、43 WP 皆 mandatory；單一私人 Owner 卻要 14 個政策 WP，但大多 additive 檔案且可逐步；r21 已誠實停用 optional 外部引擎、無新 runtime；主要治理成本是大量新測試與 6 gates 的 receipt 管理；建議 G0 校準後（未有新 CR 前）先不擴大全量 gate 重跑頻率，依 C-10/03 tier 化；`R21-DECISION-RECORDS` 等檔案眾多但 digest 可自動重算。“131” 遺留與 schema $id 等屬於衛生，不是治理重。 |
| 落地/宣告邊界 | **通過** | `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`formal_qualification=false`、`production_release=false`、runtime 1.1.2 未升版、`all_43_wps_status=NOT_STARTED` 一致；gap register 6 條誠實列出尚未施工、host 不可強制、null 校準、whitelist pending、differential 未跑、optional 非阻斷；沒有把 43 WP 宣稱已實作。 |

---

## 4. 來源反向核對（摘要）

- 兩來源 SESSION 的狀態：政策包 SESSION `SESSION_CLOSED_RESEARCH_AND_PLANNING_ONLY`（R4 ACCEPT 0 blocking＋1 advisory；v0.2 草案 `AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`、effective=false）；convergence SESSION `RESEARCH_DELIVERED_AND_REVIEWED`（29 WPs 全部 `PROPOSED_NOT_IMPLEMENTED`、D1–D6 原為 PENDING）。r21 依 Owner 2026-12-27 新直接授權（`evidence/RAW-OWNER-TURN-2026-12-27.txt`，SHA-256 `9ad70f36…`）升格並以 D1–D6/C-01..16 AI 裁決，該授權本身有效，未越權改 runtime／未宣稱 runtime 已實作。
- `evidence/R21-SOURCE-MANIFEST.json`：31 個來源檔（兩 SESSION 的 HANDOFF、report、RCA、UPGRADE_BACKLOG、policy draft/schema/INTEGRATION_MAP 等）已被 r21 保存；validator 逐檔比對 bytes/sha 通過；政策包升格引用的 draft pack/schema sha 與來源檔一致。來源政策報告所稱「門檻數字 INSUFFICIENT、待 G0 校準、不寫死」與 r21 硬編 30/2 cycles 的張力見 BLK-L2-03；WP 專屬 acceptance 被留在 CR-REGISTER 但未進 AC/oracle 見 BLK-L2-02；OpenFGA/Gatekeeper 被來源排除卻列 CANDIDATE_EVAL 見 NB-L2-02。
- 來源研究報告中 Cedar 引擎已修正為 4.16.0、cedarpy 4.12.3（PyPI 2026-12-21）、OPA 1.23.3、OpenFGA 1.23.1、Gatekeeper 3.24.0；r21 registry 版本字串全部吻合，未沿用 stale 的 4.12.x。

---

## 5. 建議修補順序（Before Re-Submit）

1. **先修 BLK-L2-01**（facts model／PDP-CONTRACT 補 `egress_class`、`audit_core_bypass` 與泛化「policy-referenced 缺欄即 hold」），重建 pack→schema→digest 全鏈。
2. **修 BLK-L2-03**（決定 30/2-cycles 是 null 校準參數或明列已准入預設；統一 GAP-003、AC-362、README/MASTER、POLICY-PACK-ADMITTED、PDP-CONTRACT；把 900s/3/24h 標 provisional 或校準）。
3. **修 BLK-L2-02**（WP 專屬 acceptance → AC/oracle 的機械映射；更新 IMPLEMENTATION-ENTRY 的 per-WP loop；validator 加覆盖檢查；如變動 AC 數同步 sources/oracle/closure/scope/mirror）。
4. 順手修 NON_BLOCKING：NB-L2-04/05 文字、NB-L2-01 `$id`/title、NB-L2-02 工具 disposition/aliases/required_by、NB-L2-03 5 組寫入範圍序列化、NB-L2-06/07/08。
5. 全部重跑：`validate_r21.py`、`validate_r21_negative.py`（新增 mutators 針對本報告三 blocker）、`pytest tests/test_ambp_r21_upgrade.py` 與新增 policy 類測試；重封 model/closure/mirror，再送 fresh independent review。

---

## 6. 本 lane 未判斷／邊界

- 未全面重審 29 個 convergence WP 的技術正確性（屬其他 lane）；本報告僅就其與 policy 交叉部分（policy crosswalk、C-08、gate 對應、write_scope）檢查。
- 未驗證 GitHub push、remote readback、secret scan、manifest、CI logs；未重跑 AES 全套 pytest；本報告只說「本 lane 實際重跑過的 validator／test 檔結果」。
- `validate_r21.py` PASS 與 66 個 negative tests PASS 是受審 snapshot 的結構證據；不代表政策 runtime 已實作；43 WP 仍 `NOT_STARTED`。

---

## 7. 受審 snapshot 指紋（供重現）

| 檔案 | SHA-256 前 16 | bytes |
|---|---|---|
| `policy/policy_pack.v1.0.admitted.json` | `f8e4f6e4f03f29a0`（全 `f8e4f6e4f03f29a09d2df3ef70165c4532737c5af53bb638b88ba0ce813e4234`） | 37521 |
| `policy/policy_pack.schema.json` | `bd7fbae34271dd16` | 28638 |
| `policy/policy_pack.v0.2.draft.schema.json` | `5dccf53396ba293c` | 19102 |
| `policy/PDP-CONTRACT.md` | `d198ecc33e00ad93` | 1591 |
| `policy/POLICY-PACK-ADMITTED.md` | `87de36db8c94b0a0` | 1689 |
| `policy/POLICY-CROSSWALK.tsv` | `a5023401056a77f5` | 5432 |
| `governance/WP-COVERAGE.tsv` | `ec11940c2478e939` | 15498 |
| `governance/CR-REGISTER.tsv` | `76dec56d8acaea1b` | 26759 |
| `governance/GATE-TASKS.tsv` | `251735fd16ecf006` | 1214 |
| `governance/R21-DECISION-RECORDS.json` | `9f3f2e80da04ecfa` | 7689 |
| `dag.tsv` | `a7ed0c0dcb7306f7` | 108265 |
| `TOOLCHAIN-REGISTRY.json` | `c8b066669fda4de8` | 356358 |
| `TOOL-COVERAGE.md` | `4164be0d5513fd44` | 70508 |
| `acceptance/cases.tsv` | `e2eee58a6719397c` | 118216 |
| `sources.json` | `0e4a5ab25f269374` | 637525 |
| `full_scope/FULL-IMPLEMENTATION-CONTRACT.json` | `88f9450055e7cac4` | 2181 |
| `full_scope/scope.json` | `1cfaf2fcf9c904a4` | 95235 |
| `full_scope/oracle-lock.json` | `1562edbf74d97c32` | 19637 |
| `MIRROR-SYNC.json` | `08d2eb4f7e891e46` | 1073 |
| `evidence/R21-AUDIT-REPORT.md` | `4f8432a4eb5352ca` | 2702 |
| `evidence/R21-GAP-REGISTER.json` | `bca4b2878e7781ac` | 2512 |
| `IMPLEMENTATION-ENTRY.md` | `ea52f7d7e24703cd` | 3304 |
| `MASTER-BLUEPRINT.md` | `d0200c8309fd49ad` | 4397 |
| `validation/validate_r21.py` | `555ac88cda6fd373` | 36197 |
| `validation/validate_r21_negative.py` | （存在，21513 bytes，mtime 00:34:57） | 21513 |

唯讀驗證結果：`validate_r21.py --root .` → `ok=true, status=PASS, errors=[], r21_tree_file_count=82, receipt_digest=4962a64e35e48f4d7b7aed0b699253876fe6fe3677071e73da12758a0507d6b7`；`pytest -q -p no:cacheprovider tests/test_ambp_r21_upgrade.py` → 6 passed。

