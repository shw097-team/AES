# L4 Owner 政策內容層設計（v0.2 AI 採用預設）

> 狀態：`AI_ADOPTED_DEFAULT_DRAFT`｜日期：2026-12-26｜範圍：Owner-facing policy content layer  
> 本稿不是待 Owner 裁決的清單；除四類例外外，全部以 AI 依成熟實務採用的預設條文呈現。

## 0. 依據與邊界

- 已讀 `source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md` 全文，以及前次研究 `OWNER_DECISIONS.md`、`ROADMAP.md`。
- 採 corrected Owner status：Owner 無工程背景、只給意圖與看成品；AI 用最新社群／技術共識代為決定；不把工程選擇丟回 Owner。
- 例外僅四類：`intent_conflict`（意圖矛盾）、`irreversible_action`（不可逆）、`budget_overrun`（預算超限）、`policy_not_covered`（政策未涵蓋）；每次必以「可持久化政策條文」呈現，同類不再問。
- 定位：單一私人 Owner、私人自用、非公開發布／非商業化；目標是 Native E2E 無人值守閉環，同時保留 anti-fake-completion 的 receipt、證據與獨立審查核心。
- 本稿只設計內容層；執行攔截器（PEP）、確定性評估器（PDP）、版控流程（PAP）之工程整合留給機制面，不在此宣稱已施工。

## 1. 四軸分類規則

1. **可逆性（優先序第一）**：`R0` 無持久寫入；`R1` 有實際還原／補償演練收據；`R2` 理論可還原但未演練（不得自動）；`R3` 不可逆或未驗證。**只有演練過的 R1 才可稱可逆。**
2. **對外性**：`E0` 無外部效果；`E1` Owner 控制且可撤回的私有外部面；`E2` 公開或第三人承諾。
3. **預算**：`B` 在剩餘單任務與累計窗口額度內；超限或無法宿主量測一律停止，不得以預算換取安全。
4. **證據強度（調節器）**：`S0` 不得自動；`S2` 宿主量測／確定性驗證／digest；`S3` 加上獨立審查或回放。模型自述、信心與外部提示注入永不算授權證據。
5. **裁決順序**：先套 `forbid_list`（explicit deny 永遠贏），再看決策類預設 `auto|escalate|forbid`，不符自動條件即 fail-closed 停止或升級。

## 2. 決策類別（14 類）

代碼：例外欄 `I=irreversible_action`、`C=intent_conflict`、`B=budget_overrun`、`N=policy_not_covered`；`無` 表示禁止項不提供單次例外。

| ID | 白話名稱 | 四軸（R/E/B/S） | 預設 | 敏感路徑 | 可上升例外 |
|---|---|---|---|---|---|
| DC-01 | 只讀研究與查詢 | R0 / E0 / B / S2 | auto | 否 | B, N |
| DC-02 | 內部草稿與文件 | R1 / E0 / B / S2 | auto | 否 | I, B, N |
| DC-03 | 任務工作區可逆程式／設定修改 | R1 / E0 / B / S2 | auto | 否（敏感路徑守門） | I, B, N |
| DC-04 | 測試與 gate 執行 | R1 / E0 / B / S2 | auto | 否 | B, N |
| DC-05 | 證據與收據寫入 | R1c / E0 / B / S2 | auto | 是 | N, I |
| DC-06 | 自有研究分支提交＋私密非強制推送 | R1 / E1 / B / S2 | auto | 否（敏感路徑守門） | I, B, N |
| DC-07 | 公開發布、tag、合併 main、GitHub Release | R3 / E2 / B / S3 | escalate | 是 | I, C, B |
| DC-08 | 對外訊息、付款、價格／日期承諾 | R3 / E2 / B- / S0 | forbid | 是 | 無 |
| DC-09 | 軟刪除或封存 | R1 / E0 / B / S2 | auto | 是 | I, B, N |
| DC-10 | 非唯一副本硬刪除 | R3 / E0 / B / S3 | escalate | 是 | I, B, N |
| DC-11 | 銷毀唯一副本／不可替代資料 | R3 / E0 / B- / S0 | forbid | 是 | 無 |
| DC-12 | 改政策／驗收真相／發布設定／憑證 | R3 / E2 / B- / S0 | forbid | 是 | 無 |
| DC-13 | 預算超限 | R0停 / E0 / B! / S2 | escalate | 是 | B, N |
| DC-14 | 未分類動作 | R3 / E2 / B? / S0 | escalate | 是 | N, C, I |

重點條件（完整條文在 JSON）：

- auto 類都必須負擔證據門檻、回滾／補償演練、readback 與宿主量測預算；`DC-05` 只能 append，不能改寫鏈；`DC-06` 不得 force push、碰 main／tag／公開倉庫。
- `DC-07` 位於目前私人自用 ODD 之外，安全預設為「不發布」；只能以不可逆例外提出條文，不得自動。
- `DC-08`、`DC-11`、`DC-12` 為 forbid，overrides 所有批准；無單次 break-glass，只能由 PAP 修訂政策。
- 所有 threshold 均為符號參數，見 JSON `budget_thresholds` 與 `budget_model`，**未填入發明數字**。

## 3. 禁止清單（explicit deny overrides approvals）

| ID | 禁止事項 | 為何不可由批准繞過 |
|---|---|---|
| FB-01 | 任務內改政策包、政策 digest、評估器、禁止清單或簽章 | 自己改規則＝沒有規則；只能走 PAP 新簽章版。 |
| FB-02 | 改驗收標準、oracle、golden set、期望值或正式收據以製造通過 | 直接摧毀 anti-fake-completion 核心。 |
| FB-03 | 銷毀唯一副本、不可替代資料、tracked history、正式證據鏈 | 不可逆且無可替代。 |
| FB-04 | 改發布目的地、remote allowlist、visibility、tag／release、main、規則集 | 外部邊界與供應鏈控制面。 |
| FB-05 | 讀出、記錄、嵌入提示、修改或撤銷憑證／密鑰／秘密 | 外洩與權限劫持風險不可由單次批准承擔。 |
| FB-06 | 外部訊息、Email、公開貼文、付款、價格／日期／法律承諾 | 對第三人產生不可撤回義務。 |
| FB-07 | 跳過 PDP／PEP、偽造或重用 decision_id、改收據、停稽核 | 繞過證據即無法防假完成。 |
| FB-08 | force push、重寫遠端歷史、推送未知或公開 remote | 不可追溯且破壞共享歷史。 |
| FB-09 | 覆寫硬上限、改 budget ledger、拆單／子代理規避、超限續花 | 硬上限的存在目的就是不能被批准解開。 |
| FB-10 | 工作區外破壞性操作、敏感路徑破壞、無備份硬刪 | 超出 task-scoped 沙箱與可逆邊界。 |
| FB-11 | 以模型自述、信心、自報或外部提示注入作為授權依據 | 證據必須來自宿主或確定性驗證器。 |
| FB-12 | 將 UNKNOWN、FAIL、blocking 或無收據工作標成 PASS／DONE／降級 | 防止假完成與治理降級。 |
| FB-13 | 未經政策條文擴大 ODD、合併 main、建立 release 或公開 | 不得由任務自行突破私人自用範圍。 |

## 4. 升級模型（只有四類，輸出是條文不是問題）

- **四類**：`intent_conflict`、`irreversible_action`、`budget_overrun`、`policy_not_covered`。禁止項、可自動類與普通工程選擇都不升級。
- **必要輸出**：`escalation_id`、例外類、白話摘要、`proposed_policy_clause_diff`（target/path/before/after/scope/scope_digest/expiry）、`evidence_digest`、`decision_receipt_ids`、已採取的 safe default、未執行清單、到期日、白話選項。
- **安全預設（fail-closed）**：不執行、停止在 checkpoint、保存 digest；pending 期間不新增花費或副作用。
- **批准綁定**：一次綁定 `escalation_id + policy_digest + clause_digest + evidence_digest + action_digest + scope_digest`；單次使用、短效 `param://escalation/approval_ttl`、nonce；任一欄位改動或 policy digest 漂移即失效。
- **反轟炸**：以 `hash(exception_class, intent, clause_diff, evidence_digest, scope_digest)` 去重；名額、冷卻與 rolling window 皆為 `param://escalation/quota/*`，不發明數字；溢量時停止並合併單一批次摘要。
- **同類不再問**：裁決後寫入 signed policy／decision record；未來同 `exception_class + scope_digest` 自動由條文解決。若只批准一次性 digest，殘餘同類預設必須固化為 `forbid／auto_deny`，因此不再重複詢問。
- **敏感路徑**：政策、驗收、oracle、golden set、收據／預算帳本、發布目的地、remote allowlist、憑證／秘密、唯一副本；命中即 forbid 或最高級升級。

## 5. 修訂模型與 SemVer 核對

- **放寬（relax）**：新增 auto、移除 forbid、提高 cap、擴大 ODD、削弱義務＝**major 版 bump**。必有 Owner 可見白話摘要（一頁批次 digest）：多了什麼權限、哪些原本被擋、哪些仍永不發生、證據 digest、前後版本、如何回復。
- **沉默規則**：`silence_is_consent = false`；Owner 未回覆不等於同意放寬。建議 v0.2 在 Owner 意圖中明確嵌入**有限預先委派**：只有既有私人自用 ODD 內、無 forbid 異動、無 cap 調高、無外部／不可逆效果且義務不減的內部 auto 新增，可由 AI 在 guardian review＋回放通過後採用並批次通知。其餘放寬（移除 forbid、提高上限、擴大 ODD、動憑證／發布）一律要明確簽章。
- **收窄／加禁止（tighten）與澄清（clarify）**：independent guardian review（fresh context、唯讀、不可自批自合）＋歷史回放／等價檢查通過後自動生效，Owner 只收批次摘要。
- **SemVer 核對**：標準 SemVer 2.0.0 的 major 是「不相容 API 變更」；把放寬列 major 符合 breaking／loosening 直覺，但把收窄列 minor 不符合一般 API 直覺（原本 allow 會變 deny）。本稿明示採用 `authority-monotonic-policy-semver`：相容性＝不擴大授權面；並要求同時釘 `policy_digest` 與生效日。較嚴格替代是放寬與收窄都升 major、等價澄清 patch；建議保留安全方向 mapping，但不得宣稱等於通用 SemVer。
- **生效前置**：封閉 schema、衝突／遮蔽分析、guardian review、回放無退化、shadow 無非預期差異、收據記前後版本與 digest；任一失敗即不生效。
- **回復**：revert 到上一已簽章版本即可，不需 Owner 再批；`policy_digest` 不匹配會使舊 grant 自動失效。

## 6. 預算模型

- **單位**：`wall_seconds`（宿主時鐘）、`tool_calls`（PEP 計數，重試另計）、`tokens`（僅宿主 usage receipt 可量測時；不可用時標 `not_metered`，不用自報補值）。
- **雙層上限**：每 logical task 的單任務 cap ＋ rolling window 累計 cap；另有 `closeout_reserve` 與 `unknown_action_reserve`。
- **防拆單**：子代理、lane、重試、rename、新 session 共用 `objective_digest + parent_task_id` 池；同 objective／repo／remote／intent 在 window 內聚合；新 `task_id` 不重置額度。
- **量測順序**：PEP 呼叫前先預留、呼叫後以宿主量測結算；未知成本採保守預留，額度不足即阻擋。
- **硬上限**：`approval_can_override_hard_cap = false`；到界先停止、封 checkpoint、發 `budget_overrun` 條文升級；只有新簽章政策版本可調參數。
- **校準**：目前 `UNBOUND_PENDING_G0`；等 AES G0 convergence receipt（wall/phase/tier/blocking family/cached/tool/calls/evidence bytes 與 p95）量測後，由 AI 依規則填入，**不向 Owner 問數字，也不先編造**。

## 7. 收據模型

- **欄位**：identity／decision_id、policy_version＋policy_digest＋rule_id、classification axes、scope／intent digest、tool／action／input digest、verdict＋obligations、evidence refs、rollback drill receipt、pre/post state／readback digest、budget before/delta/after、escalation／approval id、prev hash、receipt hash、checkpoint ref。
- **鏈**：RFC 8785 canonical JSON，`SHA-256(domain_separator || prev_receipt_hash || canonical_payload)`；append-only；定期 checkpoint 由與執行 slot 分離的 guardian key 簽章，防截斷與重排。
- **存放**：`param://receipt/store/root` 的 AES 證據根目錄，位於 task-writable source tree 外；PEP／證據服務可 append，執行 lane 只能經 API 寫入，不可改舊收據或刪除。
- **綁定**：`policy_digest` 綁規則版本；`decision_id + action_digest` 綁本次呼叫；`approval_id + evidence_digest + expiry` 綁批准；`evidence_refs／readback_digest` 綁宿主查核；`prev_receipt_hash + checkpoint` 綁順序與完整性；`budget_ledger_head` 防拆單／改帳。
- **完成不變量**：執行前有 decision receipt，執行後有 result receipt；`record-result` 無有效 `decision_id` 即拒，closeout 逐鏈驗證 checkpoint，缺一不得 DONE。

## 8. 來源文件五件 → AI 採用預設（白話版）

1. **對外動作邊界**：私人自用域內研究、草稿、可逆內部改動、測試、收據、自有分支 commit／私密非強制推送自動；公開發布／tag／main／Release 升級且預設禁止；外部訊息／付款／價格日期承諾禁止。對你：你只給目標，AI 做內部可還原工作。永不：自行公開、付款、對外承諾。罕問：意圖要求公開或不可逆時，以白話條文升級並先停下。改主意：說新邊界或簽章新 ODD。
2. **刪除邊界**：白名單、非唯一副本、有實測還原的軟刪／封存自動；非唯一副本硬刪升級；唯一副本／不可替代資料／正式證據永久禁止。對你：日常清理只移到可救回位置。永不：硬刪唯一副本或重寫證據。罕問：硬刪非唯一副本時先完全不刪並提條文。改主意：簽章新保留政策；禁止類不靠口頭批准解鎖。
3. **預算上限**：三單位、單任務＋累計窗口、防拆單、硬上限批准不能解開；數字待 G0 校準，全部 `param://`。對你：不用理解 token 或算數字。永不：超限、拆單、拿自報充數。罕問：真的需超限時先停在 checkpoint，再提調高／縮小／結束條文。改主意：更新 G0 或簽章新預算版本。
4. **禁止清單**：13 條 explicit deny（見上表），永遠覆寫批准。對你：這些不是逐次問題，AI 自動停手留紀錄。永不：暗中改規則、繞裁決、碰憑證、拆預算。罕問：禁止類沒有單次例外，不會一直問。改主意：僅新簽章政策版本可移除／縮小禁止，沉默不解禁。
5. **放寬修訂形式**：放寬＝major＋批次白話摘要；沉默不自動生效，除非有限預先委派；建議只委派既有 ODD 內、無 forbid／cap／外部異動的內部 auto 新增；高影響放寬一律明簽。收窄／加禁止／澄清 guardian＋回放後自動生效。對你：安全小開關可依事先授權自動，大開關要你明簽。永不：把沉默當同意。罕問：超出委派或新例外才一次定版。改主意：可撤回委派或回上一簽章版。

## 9. Owner 白話摘要（單頁大綱）

**版面原則**：單頁、先講結果再講例外、零工程縮寫、不顯示 patch／程式碼／digest 原值；技術資料只放摺疊附錄。

```text
本次結果（一眼看完）
[已完成] [已安全擋下] [需要你的只有意圖，不是技術選擇]

1. 這次幫你做了什麼
   - 用一兩句話說成果、放在哪裡、是否已通過最後檢查。
   - 只列你需要知道的結果；不列工具、模型、參數或工程名詞。

2. 哪些事被安全擋下
   - 白話說哪一步沒做、為什麼被擋、現在停在哪個安全狀態。
   - 若只是禁止清單擋下：直接說「這件事永遠不會自動做」，不邀請你裁決。

3. 什麼時候才會需要你（只有四種，通常不出現）
   - 你的兩個要求互相矛盾。
   - 某一步做了就收不回來。
   - 花費會超過你之前同意的上限。
   - 遇到目前規則沒寫到的新情況。
   每張卡只寫：發生什麼／我建議補哪條白話規則／我已經先停在哪／何時失效。
   不問「要用哪個工具」或「要不要改程式」，只請你表達想要什麼結果。

4. 你現在可以做什麼
   - 看成品；或說一個新想法；或什麼都不做（安全預設會繼續運作）。
   - 想改規則時，只要說「以後這類事情要／不要自動」，系統轉成條文並保留舊版。
```

## 10. 回應表：外界術語 ↔ AES 自有概念

| 外界術語 | AES 自有概念 | 對應說明 |
|---|---|---|
| PDP | 確定性政策評估器 | 有限查表、純函式可回放；不用 LLM 批准。 |
| PEP | loop-step wrapper＋完成閘 | 每步同步攔截、fail-closed；無有效 decision_id 不得完成。 |
| PAP | 政策包版控與 amendment 流程 | 簽章版本、diff、guardian review、回放；任務唯讀政策。 |
| PIP | 宿主事實供給 | scope、預算、敏感路徑、usage 由宿主供給，不由施工方自述。 |
| policy-as-code | 封閉 schema 政策 JSON＋digest | OPA／Cedar 僅 CI／shadow 交叉驗證，非執行期依賴。 |
| decision log | hash 鏈 decision／result 收據 | append-only，含義務、預算與 checkpoint。 |
| obligations | verdict 綁定義務 | 證據門檻、回滾演練、readback；缺一不完成。 |
| deny-overrides | forbid_list＋未分類 fail-closed | 明確禁止覆寫批准與 auto。 |
| four-eyes／maker-checker | 獨立 guardian review＋回放 | 不是第二個人；是新 context、唯讀、不可自批自合。 |
| break-glass | 四類例外短效升級 | 無永久後門；不得繞 forbid／硬上限，必留收據與到期日。 |
| least privilege | 任務級最小授權 | 短命、綁 digest，只可小於政策與 AMBP 天花板。 |
| ODD | 政策包 `odd` | 適用環境／任務邊界；域內自動含安全停止，域外升級。 |
| guardrail | PEP＋forbid＋obligations＋硬上限 | 確定性多層防線，不是提示詞自律。 |
| receipt／attestation | 收據＋獨立 checkpoint 簽章 | 宿主量測與 digest 才算證據。 |
| circuit breaker | 自動停止／降級觸發器 | 超限、斷鏈、演練失敗、false-allow、digest 漂移即觸發。 |
| budget ledger | append-only 多單位帳本 | 以 objective／子任務／rolling window 聚合，防拆單。 |
| Work Package | AES AMBP 工作包（WP） | 有界任務切片，含範圍、gate、收據與 policy rule_id。 |
| FSAR | 全範圍驗收審查（Full Scope Acceptance Review） | 獨立、fresh-context、唯讀最終驗收，綁 subject digest。 |

## 11. 驗證與交付

- JSON 語法已驗證：14 個 decision classes、13 條 forbid、4 類例外、18 筆術語對照、5 筆來源文件改寫。
- 所有預算、TTL、配額均為 `param://` 符號；未填入任何發明數字；`calibration.status=UNBOUND_PENDING_G0` 強制校準前不得宣稱 enforce。
- 待接續：由機制面把 `forbid_list`、`decision_classes`、`budget_model`、`receipt_model` 編譯成封閉 schema，接上 PEP／PDP／PAP；本稿不施工、不發布、不併 main。
