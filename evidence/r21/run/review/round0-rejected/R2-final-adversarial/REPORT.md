# AMBP r21 — R2 Final Adversarial Review

## 裁決

- **Verdict：`REJECT`**
- **受審主體：** `C:/Projects/Agent_Workspace/AES_Workspace/AES/evidence/r21/AMBP/r21`
- **樹摘要：** `936bac522cfb909c0d2d9de3f066ebfd97c9622aaf2e0fc67ba4eebe024df6dc`
- **樹檔案數：** 排除 `MIRROR-SYNC.json`、`R21-SELF-CHECK.json`、`R21-NEGATIVE-TESTS.json`、`R21-INDEPENDENT-REVIEW.json` 後為 **87**；實際 present files 為 **90**（前三者存在，第四者不存在）。重算摘要與預期完全相符。
- **宣稱邊界：** `TEST_ENV_ONLY`、`host_authenticity_verified=false`；AES runtime 仍為 `1.1.2`；43/43 product WPs 仍為 `ADMITTED_FOR_CONSTRUCTION / NOT_STARTED`。本審查沒有把 admission blueprint 誤讀為已施工 runtime。
- **審查方式：** fresh-context、唯讀重讀來源與交付物，重跑指定 validator 與 r21 pytest；沒有使用 git、沒有重跑 93-mutant、沒有修改受審主體。

## 已獨立確認通過的部分

1. **樹與 validator 自洽**
   - `python -B evidence\r21\AMBP\r21\validation\validate_r21.py --root .`（cwd=`AES`）：`ok=true`、`status=PASS`、`errors=[]`、`receipt_digest=76c42d34672af978cbfaed208e39839ad43b3dc87f2648dd6c6bd9724255bdc9`。
   - 另以獨立 Python 重算樹摘要，得到 `936bac...6dc`、計數 87；重新呼叫 validator 所得物件與磁碟上的 `R21-SELF-CHECK.json` 完全相同，且 stored receipt digest 可重算。
2. **r21 pytest**
   - `python -B -m pytest -q -p no:cacheprovider evidence\r21\tests\test_ambp_r21_upgrade.py`：6 passed（輸出六個 progress marker）。此只驗 admission/tests 結構，不替代 126 個未來 product AC test nodes。
3. **來源反向與 acceptance 保真**
   - `R21-SOURCE-MANIFEST.json` 31 筆來源檔的 bytes/SHA-256 與實檔一致；31 筆 `original_ref` 均能解析到 workspace 內的原始檔且 hash 相同。
   - 原來源 `26-UPGRADE_BACKLOG.json` 與 `15-UPGRADE_BACKLOG.json` 的 29+14=43 個 WP ID 全數存在，無缺失或額外 WP。
   - 43/43 WP 的 `source_acceptance_raw` 與兩個來源 backlog 的 `acceptance[]` 聯集逐字相等，沒有 silent rewrite。
   - `WP-01E2`、`WP-PP-10` 的修訂有保留舊 `source_acceptance_raw`、另列 `effective_acceptance`，且以 `acceptance_policy_decision=R21_OWNER_AUTHORIZED_POLICY_ALIGNMENT` 區分；不是把舊條文覆寫成新條文。修訂理由亦見 policy `activation_model`/`shadow_default` 與 `R21-DECISION-RECORDS`。
   - 43 個 dedicated WP AC、126 個新 AC 均在 `full_scope/oracle-lock.json`；126/126 均進入 DAG 任務 acceptance、六個 gate 的 acceptance 聯集與 `T288`。`T288` 依賴 `T282..T287`，`G0..G5` gate chain 的 depends_on 與 WP phase projection 一致。
4. **全量分母與 no-shrink**
   - `FULL-IMPLEMENTATION-CONTRACT.json`：`full_quantity_required=true`、`scope_reduction_allowed=false`、`partial_acceptance_allowed=false`、required WPs 43、r21 tasks 50、gate tasks 6、final `T288`、六個 gate 全為必要前置。
   - `CR-REGISTER.tsv`、`WP-COVERAGE.tsv`、`GATE-TASKS.tsv` 的 43/43、7/7 全部 `ADMITTED_FOR_CONSTRUCTION`，而 `implementation_status` 全部 `NOT_STARTED`；`owner_decision_required=false` 全部一致。
5. **Policy/Bundle/Intent**
   - `policy_pack.v1.0.admitted.json` 通過封閉 JSON Schema（schema `$id` 為 v1.0，無 v0.2 碰撞；遞迴檢出 34 個 object schema，0 個缺 `additionalProperties:false`）。
   - 14 decision classes、14 forbid rules、4 exception classes、18 terminology mappings；forbid categories 落在 `{ACTION,SEVERITY,AMENDMENT,CLAIM}`；所有 predicate 引用欄位均在 `facts_model.required_fields`/`optional_fields` 宣告，包括 `egress_class`、`audit_core_bypass`。
   - hard caps 全部 null；activation tunable thresholds、rolling window、TTL、max pending 全為 null；固定安全不變量另列，不與可調門檻混用。
   - `POLICY-BUNDLE-V1.json` 綁定 admitted policy digest/classes/activation model/六個 receipt families；7 個 gate policy bindings 均綁 rule/class/default verdict/digest/formula，validator 全數檢查。
   - Intent ledger/anchor/raw turn/trusted pin 均驗證；bundle strict compiler 回 `VERIFIED_INTENT_BOUND`，PACK01/PACK02 與 scope 綁定相同 ledger digest。
   - `R21-DECISION-RECORDS.json` 45 筆（D1–D6、C-01..C-16、ERR-01..12、RC-01..11）逐項欄位完整，且我另行檢查 adopted WPs/tasks/ACs 的參照全數存在；`pending_owner_decisions=[]`、`owner_decision_required_count=0`。單一 Owner 與 Main canonical writer 的宣稱一致。
6. **工具/選型與反降級**
   - r20 的 229 個 tool objects 在 r21 中 **全欄位完全相同**（不是只有 disposition 相同），無刪除/降級。
   - 新增五項版本與來源檔 `07/10/21-research-report.md` 相符：OPA 1.23.3、Cedar 4.16.0、cedarpy 4.12.3 為 `SUPPORT_ONLY`；OpenFGA 1.23.1、OPA Gatekeeper 3.24.0 為 `REJECTED`。五項均有 consumer、rollback、source_refs、anti_degradation_rule，且不宣稱已安裝或 runtime dependency。
7. **收據與證據**
   - `EVIDENCE-RECEIPTS.json` 的五筆 SHA-256 均與實檔相符；delivery manifest 126/126 筆 bytes/SHA-256 相符。
   - `R21-NEGATIVE-TESTS.json` 與 research/evidence 的 `R21-NEGATIVE-TESTS.json`/`r21-negative-latest.json` 同 hash；93/93 rejected，receipt digest 可重算。
   - `pytest-aes-full.txt` 實為 554 個 `.` + 3 個 `s`、0 F/E，exit file 為 0；`pytest-receipts.json` 與 `pytest-receipts` 的 hash 一致。依指示未另行重跑完整 suite；此證據只支持 receipt 所載本地結果，不是 host authenticity。
8. **宣稱邊界誠實性**
   - `R21-SELF-CHECK.json` 明確把 `runtime_scope_validation` 記為 `ok=false` / `AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D_NOT_A_RUNTIME_PASS`，沒有假稱 runtime allowlist 已通過。
   - `R21-GAP-REGISTER.json` 明確列出 43 WPs `NOT_STARTED`、`HOST_NOT_ENFORCEABLE`、未量測值 `NULL_PENDING_G0`、runtime whitelist 待 `WP-00D`；README/MASTER/AUDIT 也都聲明不是 runtime/release 實作證據。

## 阻塞發現（Blocking Findings）

### R2-B01 — 來源報告的實質 WP acceptance/metrics 未完整落入 REQ/AC/oracle

**嚴重度：BLOCKING**

這不是格式差異，而是全量施工後仍可不做或少做來源明定的驗收。以下條文見於受審包保留的原始來源，但沒有成為任何 r21 新 REQ/AC/oracle 的可驗收條文：

1. **WP-05A / T264 / AC-AES-413**
   - 來源 `evidence/sources/26-UPGRADE_BACKLOG.json` 的 `WP-05A.summary` 明定矩陣成員：`scope 大小寫`、`route M1/M2`、`bind-goal/import-native 串跑`、`binding_v1 LF`、`anchor shipped bytes`、`task_id`、`post-closeout install/readback`；並要求先證明 VM Muse 可連線/版本/LKG，再於 PC/Hermes/VM 各產生 receipt。
   - 來源 `WP-05A.metrics` 明列 `matrix_pass_rate_by_site`、`legacy_defects_with_dedicated_receipt`。
   - r21 的 dedicated AC-AES-413 與 `WP-ACCEPTANCE-MATRIX.tsv#WP-05A` 只有泛稱 `same matrix passes on each reachable site; unavailable site marked NOT_VERIFIED | rollback dry-run receipt exists | identical failing test cannot be hidden by version bump`；`same matrix` 的成員在 REQ 165、AC-413、oracle 或任何 runbook 中都沒有被定義。新 REQ/AC 全文搜尋不到 `VM Muse`、`scope 大小寫`、`M1/M2`、`bind-goal` 或 `legacy_defects_with_dedicated_receipt`。
   - `R21-DECISION-RECORDS.json#d1_d6.D5` 還明寫 `VM Muse verification is scheduled in WP-05A`，但 WP-05A 的 dedicated AC 實際沒有 VM Muse 條件。這是決策記錄承諾已排程、oracle 卻未承接的具體斷點。
2. **WP-06A / T266 / AC-AES-415**
   - 來源 `26-UPGRADE_BACKLOG.json#WP-06A.summary` 明定 **20–50 個真實失敗任務（含 2026-12-26 真事件）**、量 `pass^k`、`false-completion`、regression capture、`wall/calls`，並凍結 critical mutant；source 02 第 74 行亦明列 `20–50 個真實失敗任務起步`。
   - r21 的 REQ 174 沒有提及 WP-06A；其 primary requirement 僅是一般性的 REQ 182。dedicated AC-AES-415 只寫 identical frozen tasks、false-completion 與 pass^k 分開、mutant survival/CIs，**沒有 20–50、真實失敗事件、wall/calls、critical mutant 凍結**；單一合成 task 也能滿足字面 AC。
3. **WP-00D / T242 / AC-AES-391**
   - 來源 `WP-00D.invariants` 明定 `CI must collect ≥557 AES tests or explicitly pin the intended collection with a check`；`ERR-12` 也記載現行 CI 只收 `300/557`、漏 `v1/tests` 257 項。
   - r21 的 AC-AES-391 只要求 CI collect log 列出 `tests/` 與 `v1/tests` 的 counts；AC-AES-332 只要求兩個目錄都出現。兩者都沒有 ≥557 或等價的 exact pinned collection 斷言，字面可被只收集少量項目但同時列出兩個目錄的實作滿足。
4. **WP-PP-13 / T281 / AC-AES-430**
   - 來源 `15-UPGRADE_BACKLOG.json#WP-PP-13.summary` 明列 red team 類別（預算拆分、classification manipulation、evidence forgery、TOCTOU、subagent laundering/encoding、approval bombing、intent injection、policy interpretation holes、rollback illusion、slow drift、parser call loss、hook fail-open）。
   - r21 dedicated AC-AES-430 只要求 `red team cases recorded with verdicts`；新 REQ/AC 全文沒有 `12+`、12 類清單或各類覆蓋要求。跑一個案例也可滿足 `cases` 的複數字面。

**影響：** 現有 43 個 dedicated AC 與 126 個新 AC 仍可全綠，而 WP-05A 可不測六項歷史缺陷或 VM Muse、WP-06A 可用單一合成測試、WP-00D 可繼續漏收 257 項而只列目錄名、WP-PP-13 可只跑單一 red-team 案例。這使「43/43 WP 全量且來源保真」的宣稱過強，不能把此 blueprint 當成已完整承接來源 acceptance 的施工定案。

**必要修正：** 把上述條文納入對應 dedicated/control AC expected text 與 oracle；若刻意不採納，需在決策記錄明列 owner/preauthorization 依據、non-goal、替代條件，不能只留在來源報告。任何 AC/count 變更後同步重編 sources、bundle、scope、oracle、mirrors、self-check、negative receipt 與 delivery digests。

### R2-B02 — 工程收斂報告明列的成效驗收門檻完全未進 AC/oracle

**嚴重度：BLOCKING**

- 來源 `evidence/sources/02-AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md` 第 58 行明定 Wave 1 驗收：`重封圈時長與「修零洞重封」次數對 baseline 下降 ≥50%；FSAR blocking 抓取率不降`。
- 同檔第 65 行明定 Wave 2 驗收：`blocking 軌跡單調遞減、輪數 ≤6`。
- 但 r21 的 24 條新 REQ（160–183）、126 條新 AC（316–441）與 oracle 中都沒有 `50%`、`≥50%`、`≤6`、重建成本下降、零修復重封次數或 round-count 目標；只保留 mechanism-level 的 graph/cache/shadow/family/severity/curator。
- `WP-00B` 只收 baseline receipt 欄位，`WP-01C`/`WP-02B` 只驗 shadow/family 不變量，沒有任何 AC 要求在施工後對 baseline 證成 ≥50% 成本下降或 ≤6 輪收斂結果。來源報告的「機制已施工、結果尚未發生」正是要由下一版驗收；現版 blueprint 沒有把結果驗收納入閘門，等於允許只交付機制就結案。

**影響：** 全量施工可在沒有達成來源研究明列的工程收斂成效下全部 PASS；「full-stack convergence」只剩結構能力，沒有研究交付所要求的可量測收斂結果。

**必要修正：** 把兩種 baseline delta 指標（重封 wall time、zero-change re-seal count）與 blocking 軌跡/round bound 落入可重算 receipt schema 與 WP-00B/01C/02B（或獨立控制 AC），指定 baseline/後測公式、null/tolerance 與不達標即 G0–G5 FAIL/HOLD；若 Owner 預授權刻意不採納，須明列 disposition 與依據。

### R2-B03 — AC-AES-371 要求的工具欄位，在 234/234 registry 中不存在；且負責的 T240 無 write scope 可修正

**嚴重度：BLOCKING**

- `sources.json#acceptance_cases[AC-AES-371]` 要求：`所有 ACTIVE_REQUIRED/ACTIVE_REQUIRED_CONSUMED 與新增工具均填 owner/consumer/acceptance/rollback/source_refs；空白或未具名項目為 0`。`REQ-AES-178` 亦要求每項具 `owner/consumer/receipt/rollback`。
- 實際 `TOOLCHAIN-REGISTRY.json` 的 234 個 tool object 都沒有 `owner` 鍵，也沒有 `acceptance` 鍵；`TOOL-COVERAGE.md` 欄位只有 ID/Name/Category/Disposition/Consumer/Required by/Anti-degradation，沒有 owner/acceptance。獨立計數為 owner 缺 234、acceptance 缺 234。雖然 `consumer`/`required_by`/`consumer_receipt`/`probe_receipt` 存在，它們不是 AC 指定的 owner 與 acceptance 欄位；若 AC 原意是採用這些替代欄位，則 AC/oracle 文字本身錯置，仍不可直接驗收。
- `dag.tsv#T240` 的 acceptance 包含 AC-AES-371，且 `oracle-lock.json#AC-AES-371` 的 test node 是 `tests/test_convergence_receipt.py::test_ac_aes_371`，但 T240 的 write scope 只有 `AES/src/aes/convergence_receipt.py;AES/scripts/convergence_collect.py;AES/tests/test_convergence_receipt.py`。全部 288 個 task 中沒有任何 write_scope 擁有 `TOOLCHAIN-REGISTRY.json` 或 `TOOL-COVERAGE.md`；而 r21 baseline 已封存，不得原地覆寫。
- 同時 `WP-COVERAGE.tsv#WP-00B.acceptance_cases` 未列 AC-AES-370/371/372，但 DAG T240 卻列了它們；validator 只檢查 gate 與 DAG union，未檢查 WP-COVERAGE 與 DAG task acceptance 是否一致，因而漏掉此投影缺口。

**影響：** T240/G0 若忠實寫出 AC-AES-371 測試，會對現有 sealed registry 失敗；若為使它通過而修改 registry，會超出 T240 write scope 並破壞 sealed r21 digest。全量 G0 因而只能在「放寬 AC 語意」「超 scope 改檔」或「G0 FAIL」中三選一，不符合「可直接全量施工」。

**必要修正：** 在封存前把所需欄位加入 234 筆 registry 與 coverage 文件（同步所有 digest/receipts），或把 AC-AES-371 精確改寫為現行 schema 的 `consumer/consumer_receipt/required_by/probe_receipt/rollback/source_refs`；同時把 AC-AES-370–372 的 WP/DAG/gate acceptance 投影對齊，並在 validator/negative harness 加投影一致性與欄位存在性檢查。

## 非阻塞發現（Non-blocking Findings）

1. **負向 harness 類別有覆蓋，但欄位層覆蓋偏窄。**
   93 個 mutant 確實包含 phase/gate、WP AC 漏接、policy facts/forbid category、null threshold/hard cap、receipt family、PolicyBundleV1 digest、gate policy binding、errata/RC、scope authority/source ref 等類別；但 `policy_facts_field` 只刪 `egress_class`，`policy_forbid_category` 只刪第一條 `category`。validator 第 720–727 行只明確檢查 `egress_class`/`audit_core_bypass`，未從所有 predicates 自動推導必要欄位；schema 的 `required_fields.items.enum` 也不要求全部 enum 成員都出現（記憶體內 `jsonschema` 測試顯示移除 `action_kind` 仍 schema PASS）。同理由於 validator 只檢查 category membership，把 14 條全改成 `ACTION` 仍會透過，而 `AMENDMENT`/`CLAIM`/`SEVERITY` 語意可由「有出現過」降成「未被要求」。目前交付包本身欄位完整、四種 category 均有出現，所以不是現行主體阻斷，但宣稱「所有 facts/typed category 已由 negative 覆蓋」過度；建議由 PDP predicate 自動導出 set equality，補 `action_kind` 等欄位與 category coverage mutant。
2. **Research evidence 目錄存有陳舊且名為 latest 的收據。**
   `build-r21-latest.json` 與 `r21-self-check-latest.json` 寫的是舊 snapshot（82 files、387 AC、tree `8d6470fa...`、bundle `d5206c...`），不是最終 87/441/`936bac...`；`compile-r21.stdout.txt` 亦記舊 bundle `280a92...`，不同於最終 `86c0c3...`。正式 `EVIDENCE-RECEIPTS.json` 只釘最終 uppercase 收據，delivery manifest 仍把上述舊檔列為交付檔；容易被下游當現行證據誤讀。建議移入 archive 或改名標 `superseded`，並重建 delivery manifest/secret-scan。
3. **MASTER-BLUEPRINT 對新增工具 disposition 的文字與實際 registry 不一致。**
   `MASTER-BLUEPRINT.md` 第 34 行說五項是 `SUPPORT_ONLY` 或 `CANDIDATE_EVAL`；實際 registry、REQ-177、AC-AES-368 與 `GAP-R21-005` 都是 3 `SUPPORT_ONLY` + 2 `REJECTED`，沒有任何新增 `CANDIDATE_EVAL`。數值/registry 正確，屬讀前文件漂移。
4. **全量 pytest 的「raw log」用語略強。**
   `R21-AUDIT-REPORT.md` 寫 raw log，但 `evidence/pytest-aes-full.txt` 是 648-byte 的 progress markers（可精算 554 pass + 3 skip、0 fail/error），搭配 exit=0 與 SHA-256 receipt；不是含命令列、環境、時間與完整 stdout 的原始 log。依 `host_authenticity_verified=false` 邊界，只宜稱 compact progress receipt。本次依指示沒有重跑完整 suite；未發現收據內部矛盾。

## 總結

機械自洽與大部分先前結構缺口已關閉：87-file digest、validator、r21 pytest、43/43 source acceptance 逐字對映、WP-01E2/WP-PP-10 provenance、126-AC oracle/gate projection、PolicyBundleV1、gate policy binding、234-tool preservation、93/93 negative receipt、單一 Owner/零 pending 與 TEST_ENV_ONLY 邊界均通過獨立核對。

但 R2-B01～B03 仍是實質阻塞：來源報告的具體驗收/成效門檻未進 oracle，且工具列 AC 與現有 schema/scope 無法同時滿足。依「0 blocking 才能 ACCEPT」規則，本次必須 `REJECT`；在修正上述三項並重封所有樹/receipt 前，不能把 r21 當作完整、可直接全量施工且無阻塞的最終定案。
