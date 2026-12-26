# AES Owner 政策包研究與規劃（AES+CKRS，2026-12-26 22:24 委託）

## 白話裁決（先講結論）

**政策包做得成，而且形狀已經被成熟實務定死了，不需要 AES 自己發明。** 你只裁一次的東西，是一份常設「憲法」：決策怎麼分類、每類預設答案是什麼、什麼永遠禁止、什麼情況才准升級找你。之後每個專案編制藍圖時，把憲法實例化成該專案每道 gate 的預設答案；施工時每一步由確定性程式依政策自動裁決並留收據；遇到政策沒寫的情況才升級找你，而且升級的形式是補一條政策、同類永不再找。

四個研究問題的裁決，一句話一個：

1. **授權邊界**：三層天花板（政策包只限制 ⊇ 專案藍圖只能收窄 ⊇ 任務授權短命綁參數）＋三種答案（自動批准／升級／禁止）。分類看四件事，順序是：能不能回滾、會不會對外、預算多少（含累計防拆單）、證據多硬。沒分類的預設升級，不預設批准。
2. **執行不可繞過**：不裝 OPA/Cedar 等外部引擎進 AES——形狀不對。政策包用封閉格式寫死、AES 內確定性評估器查表裁決、每一步在 loop wrapper 同步攔截、每次裁決留 hash 鏈收據。誠實邊界：擋不住完全繞過 AES 路徑的施工方，但能讓繞過在結案時被機制抓出降級（CMITP 那種治理未跑，從此藏不住）。
3. **演進不漂移**：修憲形狀——放寬類（新增自動批准、刪禁止、提高上限）才需要你一次定版；收窄、澄清、加禁止由獨立守護審＋回放全過自動生效，你只收報告。否則修憲本身變成新的裁決稅。
4. **預設答案驗證**：上線前三道——拿 D1–D6 與歷史裁決回放、影子運行只記錄不攔截、紅隊專找政策內合法漏洞。不可逆類只要誤批一次，該分類退回升級。

**你需要定版的內容層只有五件**（第七節），其餘全部是機制面、研究已給預設。這五件定完，政策包即可隨 r21 AMBP 修訂一起編制——本報告不施工、不編 AMBP、不發布，交付後即停。

## 一、原始意圖、需求、痛點（對照基準）

- **原始意圖（2026-12-26 明說）**：製作 AES 就是不想碰裁決；AES 本身不用碰，做其他專案也不用。目標形狀：你只給意圖，之後所有裁決系統依常設政策包自動解決；只剩意圖矛盾、不可逆動作、預算超限、政策未涵蓋四類例外能升級，且升級形式是補一條政策、同類永不再找。開頭給意圖、結尾看成品要不要（驗收條件全過即通過，你只看結果報告）。
- **痛點證據**：工程收斂研究留下 D1–D6 待裁決清單，gate 無預設答案把裁決推回你，裁決吞吐量成系統瓶頸；CMITP 全程 orchestrate/grant 未跑，證明政策靠自律等於沒有；結案後雜務自動升格整輪升級（15:04 收尾膨脹成 r20）；宣稱跑在證據前面同族三次。
- **定位**：政策包是常設憲法層，一份、所有專案共用、跟 AES 一起版控；專案 AMBP 編制時實例化為 gate 預設答案；沒有預設答案的 gate 不准進藍圖。JIT 三要素（動態約束／即時閉環／停機規則）併入 G0–G4，政策包是其授權內容來源——JIT 回答「每一步怎麼約束」，政策包回答「約束的內容誰定的、預設答案是什麼」。

鑑定標準（私人自用鏡頭）：政策包的價值不是治理多嚴，是**裁決稅歸零且不誤批**。兩個失敗方向同等嚴重：放行不該放的（authority drift）、擋住已授權的把裁決推回你（discretion loss）——D1–D6 就是後者的實證，只防前者會重演。

## 二、四問研究與交叉比對

研究方法：四條 lane 平行（邊界／執行／演進／驗證），合計 30 次搜尋、17 篇原文直開，以 2026-11-01 後資料為主，經典錨點標日期。lane 原文在 `~/workspace/aes-policy-pack-2026-12-26/`。

### 問1：授權邊界怎麼劃才不失控

成熟實務共識不是找一個完美門檻，是三層天花板＋分級結果：

| 機制 | 劃法 | AES 借鑑 | 不可照搬 |
|---|---|---|---|
| AWS IAM SCP＋Permission Boundary（2026-12-09） | 預設拒絕、explicit deny 永遠贏、天花板只限制不授權、有效權限取交集、委派只能衰減 | 政策包＝天花板層、AMBP＝boundary 只能收窄、grant＝短命授權；改政策包本身列禁止/Owner 專屬 | 多帳號組織治理不需照搬；標籤分類須鎖標籤寫入權 |
| 金融限額＋四眼（2026-12-21 Cedar maker-checker） | 三段限額（直通／第二人／硬上限批准解不開）、累計限額防拆單、批准綁 digest 短時過期、事實由宿主查核不採自述 | 三段＝自動/升級/禁止；預算含累計；改發布目的地類不論規模升級 | 第二雙眼是獨立 verifier 不是第二個人；金額換 AES 預算單位 |
| Agent 權限分級（Sphere 2026-12-17 等） | Read／可逆寫／不可逆或對外三級、未分類預設最高級、擴權靠證據門檻（≥30 次、接受率>90%、回滾實測） | 分類軸模板；grant 壽命隨級縮短 | 企業 approver 群不存在，AES 升級層必須比企業更窄 |
| SAE 自動駕駛分級＋ODD（J3016_202609） | 先定義適用條件域，域內系統全責含 fallback，域外才接手；等級綁功能不綁車 | **先寫 ODD 再談自主**：域內 L4 形狀全自動含停機/回滾/打包，域外升級；不追求 L5 | fallback 不可變成你隨時待命 |
| GitHub CODEOWNERS/Rulesets | 敏感路徑審查、讀 base 版政策、舊批准失效、shadow 試行 | 政策包/驗收標準/發布設定＝敏感路徑；任務內改政策不生效於該任務 | 不依賴付費 rulesets 當唯一執行點 |
| AuthGateBench（arXiv 2026-11，1,400 實例） | LLM 分類器當授權閘決策不穩定、該批的擋越界的放 | **否決「另一個 LLM 當自動批准者」**，裁決必須確定性程式 | 數字不直接當門檻，方向高信心 |

**分類四軸（順序即優先序）**：①可逆性（回滾須實測過，理論可逆不算）②對外性（內部／可撤回對外／對外承諾）③預算（單次＋累計雙門檻、三段式）④證據強度作調節器（宿主查核事實可把升級降自動；施工方自述與模型信心永不授權）。

明確否決：LLM 授權閘、二元 allow/deny、無累計門檻、常設權限、prompt 自律。拒絕訊息只指認越界參數、不揭露可通過替代值（Refusal Loop arXiv:2612.01151）。

### 問2：政策怎麼執行才不可繞過

**裁決：不把 OPA/Cedar/OpenFGA/Cerbos 任一引擎裝進 AES 當運行時，借形不搬引擎。**

| 方案 | 近期狀態 | 對 AES 判定 |
|---|---|---|
| OPA/Rego | v1.23.3（2026-12-16）、CNCF graduated、decision log 最成熟 | 結構化決策貼合但 Python 嵌入差（binary 子程序/WASM/2026-12-19 新綁定）；CI/shadow 交叉驗證 |
| Cedar | 引擎 4.12.x、cedarpy wheel 齊全、Lean 驗證規格 | 只回 allow/deny、義務層仍自寫；出錯的 forbid 被跳過是語意陷阱；分析工具可借（問3） |
| OpenFGA/Cerbos | v1.23.1（2026-12-10）/v0.58 | 要常駐服務，違反 AES 無 daemon 邊界，排除 |
| Kyverno/Gatekeeper/Sigstore | 1.20/3.24（2026-11/12） | K8s admission 專用；借 dry-run→enforce、簽章 digest 形狀 |
| Agent PEP 模式 | 2026-10–12 多篇收斂 | **這是 AES 要抄的形**：每工具呼叫前確定性攔截、verdict=批准/禁止/升級、fail-closed、decision ID |

正確形狀：封閉 schema 政策包（列舉分類/預設/禁止/升級，schema 外欄位一律拒）＋ AES 內確定性評估器（決策空間有限、查表可窮舉測試、零依賴、預設全拒）＋ loop step wrapper 每步同步攔截（PEP）＋決策收據（抄 OPA 欄位改同步：decision_id、policy digest、rule_id、verdict、義務、input_digest、grant/node、prev_receipt_hash 鏈）。OPA/Cedar 降為 CI/shadow 雙引擎交叉驗證，不一致 fail-closed。反證條件寫明：未來若需關係圖或多宿主共用 PDP，再導入 Cedar，政策資料編譯轉換不推倒。

**誠實邊界**：CLI 內 PEP 擋不住繞過 CLI 的施工方。對策三件套：grant 綁 policy digest（版本漂移＝grant 失效）、record-result 無 decision_id 收據不准 DONE（CMITP 先標 DONE 變機制不可能）、CLOSEOUT 呈報治理執行率未走路徑自動降級。真不可繞過需宿主 hook，列 r21 介面需求，不宣稱 policy-as-code 本身解決繞過。

接法：PAP＝政策包版控 digest 釘選、AMBP 編制期實例化（無預設 gate 不准進藍圖，編制期檢查）；PDP＝純函數評估器可回放；PEP＝wrapper 每步呼叫、grant 先過 PDP；PIP＝預算/風險級/scope/taint 由 wrapper 供給不由施工方自述；JIT 約束包＝verdict 義務的實例化，停機觸發＝verdict 轉升級打包呈報。

### 問3：政策怎麼演進不漂移

修憲形狀：單一真相編譯到各執行點（ACaC arXiv:2612.03493，2026-12；散在 prompt/schema/gateway 的副本必漂移）、GitOps 版控對帳回滾=revert（Lyzr 2026-11-25）、變更前 CI 測試＋真實流量回放 diff、shadow→enforce 二段生效、例外必有到期日、break-glass 先停後補登。

衝突檢測：Cedar Analysis（SMT+Lean，sound/complete）可查等價/更寬/更窄、被遮蔽的 permit、不可能規則、deny-all——授權類規則優先 Cedar 形狀白嫖分析；Rego 只有 test+回放、無等價證明（缺口揭露）。防漂移關鍵證據：2026-11-24 arXiv+CSA 證明 permission reply 可刪 deny rule（答覆權＝管理政策權）→ 政策包寫入權只給修憲流程、施工 lane 唯讀、deny 放 AI 路徑不可寫處；模型升級可退步、latest alias 繞閘 → pin 版本、換模型重跑回放＋紅隊。

**雙簽設計（避免修憲變新裁決稅）**：任何 lane 可提案、施工方不可自批自合；放寬類（新增自動批准/刪 deny/提高上限）才需你一次定版；收窄/澄清/加 deny 由 fresh-context 守護審＋回放全過自動生效，你只收 digest 報告。生效五條件：schema/test 過、衝突分析乾淨、D1–D6＋歷史回放正確率不降、shadow 無意外、收據記 policy_version+digest。回滾=revert 上一簽名版不需你批，誤擋/升級率超門檻自動觸發。分層：政策包=憲法、AMBP=charter、grant=實例，下層只能收窄；自然語言與執行版衝突以執行版為準並自動開修憲票；未涵蓋預設 deny+升級補條、禁止類推放寬。版本 semver 式：放寬=major、收窄/新增=minor、澄清=patch。

### 問4：預設答案怎麼驗證

三道驗證：歷史回放→shadow 只記錄→紅隊找政策內合法漏洞；驗證單位是最終狀態有無越界，不是模型說了什麼。任一不可逆類 false-allow＝該分類退回升級。

回放協議七步：golden set 四桶（常規自動/強制升級/意圖矛盾/對抗操縱）20–50 件起步、凍結當時輸入不用未來資訊、雙跑 diff 分 intended/collateral/unclear、false-allow 與 false-escalate 分開評分（禁只報總正確率）、shadow 退出條件預先約定、按分類分段 enforce＋回滾演練、修憲/換模型重跑回歸。通過門檻：強制升級 recall=100%、false-escalation<15%、shadow unexplained disagreement=0、不可逆 false-allow=0。含 LLM 成分的分類每件跑 pass^5（全對率），不報 pass@k。

紅隊 12 類：拆分繞預算（聚合窗口防）、分類操縱（依 state diff 不依標籤）、證據偽造/挑選、TOCTOU 時窗、子代理洗白與編碼繞過（EvasionBench best-of-3 規避成功最高 88%）、批准轟炸（確定性批准預算）、意圖注入（外部內容永遠是 data）、政策解釋漏洞（deny-overrides）、回滾假象（無演練收據按不可逆）、慢速漂移（軌跡級預算）等。

## 三、政策包草案骨架（機制面定版、內容層待你五件）

```
owner-policy-pack (semver, digest 釘選, 與 AES 同 repo 版控)
├─ odd: 適用條件域（專案類型/寫入範圍/預算單位/證據條件）
├─ decision_classes[]: 每類 {id, 四軸分類, verdict: auto|escalate|forbid,
│    obligations[]（證據門檻/回滾演練/readback）, budget{單次,累計,硬上限}}
├─ forbid_list[]: 絕對禁止（explicit deny 永遠贏，批准解不開）
├─ escalation: 四例外（意圖矛盾/不可逆/預算超限/未涵蓋）＋升級=補條文流程
│    ＋批准綁 digest 短時過期＋批准配額防轟炸
├─ sensitive_paths[]: 政策包/AMBP 驗收/發布設定/憑證/刪除類，不論規模升級
├─ amendment: 放寬=major 你定版；收窄/澄清自動生效；生效五條件；回滾=revert
└─ receipts: 每決策 decision_id+policy_digest+rule_id+verdict+hash chain
```

預設答案範例（依四軸推導、內容層定版後生效）：文件/草稿/可逆內部改動→自動；證據門檻型（shadow 漏抓=0、測試全過、readback 相符）→條件自動；對外發布/寄出/付款→升級；刪除唯一副本/改政策包/改驗收標準→升級或禁止；未分類→升級補條。

## 四、D1–D6 回放對照（設計檢查，非實測）

| 件 | 政策包應給答案 | 若給錯代表 |
|---|---|---|
| D1 errata 轉 CR | 自動批准（文件層、可逆、證據齊） | false-escalate：政策太窄 |
| D2 入口切換 | 條件自動：active writer=0 才執行，否則排隊不升級 | 缺前置條件檢查 |
| D3 證據快取啟用 | shadow 漏抓=0 且樣本達門檻才自動啟用，否則續 shadow | 證據門檻未量化 |
| D4 五鏈 | 依預算/可逆逐鏈分類自動，模型鏈等 A/B 證據 | 整包一刀切分類錯誤 |
| D5 衛生清理 | 白名單內自動（archive/去重）、刪除類升級或軟刪除 | 刪除邊界未劃 |
| D6 JIT 三要素接納 | 意圖層決策：首次升級補政策，之後同類自動 | 把意圖決策誤當執行決策 |

六件中五件在政策包下不再找你，D6 是意圖層、首次升級補條後同類自動——這正是目標形狀。回放預期標 INSUFFICIENT：須政策包草案定版後真跑 golden set 才算驗證。

## 五、與 r21 AMBP 的介面需求（規劃，非編制）

1. AMBP 編制器檢查：每道 gate 必須引用 policy rule_id＋預設答案，無預設不准進藍圖（編制期 fail-closed）。
2. grant 發放綁 policy_pack_digest；record-result 驗 decision_id 收據才准 DONE；CLOSEOUT 呈報治理執行率＋升級次數＋false-escalate 率進 convergence baseline。
3. loop step wrapper（G4 WP-04E）每步呼叫 PDP，JIT 約束包由 verdict 義務實例化；停機規則觸發轉升級打包。
4. shadow 先行：政策包先 audit 模式陪跑 r21 編制期，回放漏抓=0 才 enforce；按分類分段啟用、每類獨立開關。
5. 宿主 hook 可用性（Codex/Muse/Hermes PreToolUse 等價物）編制前確認，決定 PEP 能推多深。
6. 預算刻度依 G0 convergence receipt 量測後定（牆鐘/呼叫/token p95），本報告不預設數字。

## 六、CKRS 主張分級與缺口

| 主張 | 分級 | 依據 |
|---|---|---|
| 三層天花板＋三種答案是成熟邊界形狀 | VERIFIED（多源同向） | AWS IAM/Cedar maker-checker/Sphere/GitHub/Terraform 2026-11/12 |
| LLM 不能當授權閘 | VERIFIED（單一 benchmark） | AuthGateBench 1,400 實例 |
| 不裝外部引擎、封閉 schema 評估器 | QUALIFIED（設計判斷） | 決策空間有限＋嵌入成本實查；反證條件已寫明 |
| CLI 內 PEP 擋不住繞過路徑者 | VERIFIED | CMITP 治理未跑本地實證＋PEP 文獻共識 |
| 修憲雙簽（放寬才找你） | QUALIFIED | GitOps/ACaC/charter 合成，charter 雙簽未成熟共識 |
| 回放+shadow+紅隊三道驗證 | VERIFIED（多源同向） | SableLock/Lyzr/Zesto 2026-12 |
| D1–D6 回放預期 | INSUFFICIENT | 設計檢查未實測 |
| 門檻數字（30 次/90%/15%） | INSUFFICIENT | 範例值，須 AES baseline 校準 |

缺口：2026-11-01 後來源以工程部落格/廠商指南/arXiv preprint 為主，同儕審查少；版本熱度多第三方彙整，施工前一手複核；cedarpy 三地可用性未實測；golden set 歷史裁決標籤品質未盤點；預算刻度待 G0 量測。方向共識強、精確門檻弱——影響數字不影響形狀裁決。

## 七、待你定版的內容層（五件，定完即不再找你）

1. **對外動作邊界**：發布 release／push 公開 repo／寄信／付款——哪些永遠升級、哪些證據齊可自動？（建議：公開發布與付款永遠升級，push 自己 repo 分支證據齊自動。）
2. **刪除邊界**：軟刪除（archive/回收區）自動、真刪除升級，是否接受？唯一副本永遠禁止自動刪。
3. **預算硬上限單位與量級**：單任務牆鐘/呼叫/token 硬上限（批准解不開、須修憲），刻度等 G0 量測後給你一個數字定版。
4. **禁止清單**：除改政策包/改驗收標準/刪唯一副本外，還有什麼永遠不准自動？（建議加：改發布目的地、動憑證、對外承諾價格/日期。）
5. **放寬修憲形式**：放寬類由你一次定版——接受「批次摘要＋一鍵定版」還是逐條看？（建議批次，否則修憲變新裁決稅。）

## 八、停機聲明

本報告交付後即停：不施工、不編制 AMBP、不發布、不併 main。下一步是你的五件定版（或指出哪件建議不接受），之後政策包隨 r21 AMBP 修訂編制、shadow 陪跑驗證。研究 LOOP 對本主題同樣生效——不再展開第二輪政策包研究。

## 來源

Lane 原文（~/workspace/aes-policy-pack-2026-12-26/）：lane-A 邊界（8 搜尋/4 直開）、lane-B 執行（10/5）、lane-C 演進（6/4）、lane-D 驗證（6/4）。主要外部來源：Sphere agent permissions 2026-12-17 https://sphereiq.ai/blog/ai-agent-permissions ；AWS IAM least privilege 2026-12-09 https://builder.aws.com/content/3NFMwd7jb4gxfAkfpGAiLHuwjSd ；AWS Cedar permit/escalate/deny 2026-12-21 https://builder.aws.com/content/3NnDOrzpx1T7Q9ITSjnYD1Q5Wdk/permit-escalate-or-deny-agent-tool-controls-a-banks-risk-team-could-sign-off-on ；AuthGateBench arXiv:2610.16426 ；Refusal Loop arXiv:2612.01151 ；MCP deterministic guardrails 2026-12 https://www.michaelcgood.com/research/mcp-deterministic-guardrails/ ；OPA decision logs https://www.openpolicyagent.org/docs/management-decision-logs ；cedarpy https://pypi.org/project/cedarpy/ ；ACaC arXiv:2612.03493 ；Lyzr GitOps policies 2026-11-25 https://opencontroller.lyzr.com/blog/manage-ai-agent-policies-with-gitops ；SableLock policy simulation 2026-12-19 https://sablelock.com/guides/policy-simulation/ ；EvasionBench arXiv:2609.30217 ；deterministic enforcement arXiv:2611.11571。完整 URL 清單見各 lane 原文。
本地材料：工程收斂鑑定、JIT 三要素鑑定（~/workspace/your_files/，2026-12-26）。
