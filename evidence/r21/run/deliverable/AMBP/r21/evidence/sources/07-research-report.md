# AES Owner 政策包研究、鑑定與升級規劃 v0.2

**Goal**：`G-AES-OWNER-POLICY-PACK-20261226`｜**Plan**：`P-AES-PP-20261226-R1`（JIT orchestration × HARNESS × LOOP × dynamic DAG）｜**研究日**：2026-12-26（Asia/Taipei）

**被鑑對象**：《AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26》（SHA-256 `e27d61c3…d299`，19,130 bytes）
**對照基準**：AES `1.1.2` / AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`（main `037a5614…64bd`，worktree clean）；CKRS `0.9.0`（tree `7ed12f86…e6aa`）；PA Compiler `0.6.1`；FDE `0.5.1`；以及「AES 工程收斂 RCA 研究」SESSION（FORMAL-BASIS `FB-AES-CONVERGENCE-2026-12-26`、報告 SHA `c7d512f7…0129b`、HANDOFF SHA `7978ecdc…3b30e`）
**本 SESSION 交付狀態**：`RESEARCH_AND_PLANNING_ONLY`；政策包草案 `AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`；PDP 原型 `RESEARCH_PROTOTYPE_NOT_RUNTIME`；`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`production_release=false`
**授權邊界**：不改 AES/CKRS/PA 任一位元；不編制或准入 AMBP r21；不裁決或改寫 D2–D6；只非 force 推送研究分支 `research/aes-owner-policy-pack-20261226` 到 `shw097-team/AES`。

---

## 0. 白話裁決（先講結論）

**政策包做得成，而且原鑑定的骨架基本正確；但要先修三件事才配得上修正後的 Owner 現況。**

1. **Owner 不再被問工程題。** 原鑑定把「五件內容層」與 D1–D6 列成「待你定版／回放對照」；依 2026-12-26 Owner 修正指示，這全部改由 **AI 依最新社群共識與證據代為採用預設**（`policy_pack.v0.2.draft.json`，狀態 `AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`）。Owner 只給意圖、只看成品；只有四類例外（意圖矛盾、不可逆動作、預算超限、政策未涵蓋）會以「白話 + 建議補一條政策條文」呈現，且同類不再問。**交付物中沒有任何待 Owner 裁決清單。**
2. **三態 verdict 不夠用，改成四路由。** 原文的 `auto / escalate / forbid` 把「證據還沒齊」「事實不完整」也丟進 escalate，會把工程問題誤呈 Owner。v0.2 拆成 `RUN_AUTO`、`STOP_FORBIDDEN`、`ESCALATE_OWNER`（只四類例外、`owner_facing=true`）、`INTERNAL_REMEDIATION`（補事實／補證據後重評，不打擾 Owner）。這正是非工程背景無人值守能成立的最小修正。
3. **裁決引擎：不裝 OPA/Cedar 當 runtime，但用外界標準詞彙與收據欄位；Cedar/OPA 只做 CI/shadow 差異核對。** 2026-12-01 後外界證據支持這個形狀且更嚴格：Cedar 官方語意只有 Allow/Deny、刻意 skip-on-error，**沒有原生三態或義務**；AWS 範例的「escalate」是外部評估兩次合成；OPA 沒有官方文件化的 Python in-process SDK。自建部分因此只有「封閉 schema 查表 + hash 鏈收據」這一小塊，並以 XACML/NIST 的 PDP/PEP/PAP/PIP、deny-overrides、obligations 對齊外部術語。
4. **政策包必須「真跑」才算數，不能只掛載。** 這是「工程收斂 RCA 研究」最大的教訓（CMITP 全程 orchestrate/grant 未跑；AES 從不呼叫 CKRS `jit-advance`；`record-result` 只收純 JSON）。v0.2 因此把落地條件寫死：`verify_grant` 由二元 ALLOW/DENY 擴成三態＋收據；grant 綁 `policy_pack_digest`；`record-result` 無有效 `decision_id` 不得 DONE；CLOSEOUT 呈報治理執行率；並由單一 loop-step wrapper（收斂研究 `WP-04E`）與宿主 pre-tool gate（`WP-JH-01`）執行。
5. **誠實邊界：宿主攔截目前不存在，且 2026-12 文獻顯示 hook 本身會 fail-open。** AES 1.1.2 原始碼與插件包內 `hook / pre-tool / PreToolUse / PEP / PDP / policy_digest / escalat*` 皆 **0 命中**；`policy_ref` 只是 5 處自由字串（`jit_v1.py:277,295,296,749,750`）。即使宿主有 PreToolUse hook（Codex CLI 公開 schema 有 `permissionDecision allow|deny|ask`），arXiv:2612.16477、2612.22175、2612.17987 顯示 hook 崩潰/逾時、guard 自身副作用、parser 掉呼叫都能繞過。故 v0.2 只宣稱「CLI 可管路徑強制 + 收據可事後抓降級」，不宣稱「真不可繞過」；`HOST_NOT_ENFORCEABLE` 必須寫進宣稱。
6. **與工程收斂研究整合：29 個 WP 全映射，25 個延伸、4 個保留；16 條政策規則目錄；3 個真衝突已裁決方向**（見第 5 節）。最重要的三個衝突：① 原文「archive／去重自動」與收斂研究「拒絕對 tracked ZIP／歷史去重」衝突 → **只有非 tracked、可重生、非證據副本可自動；tracked/歷史/唯一副本 → forbid**。② 原文 D2「入口切換條件自動」→ **root 控制檔搬移維持 escalate（Owner 例外），只有 additive `CURRENT.json` 屬自動**。③ 原文 D3「shadow 達標自動啟用」→ 改框成 **政策內的證據閘 predicate（`PP-R-02`）**，不是 Owner 決策清單；收斂紀錄的 PENDING 狀態不改。
7. **D1–D6 是同一組六件事的兩種角色，不是兩套不同清單，但不得混用。** 收斂研究 `OWNER_DECISIONS.md` 的 D1–D6 是「OD 待決」；政策包原文的 D1–D6 是「回放預期（原文自評 INSUFFICIENT）」。另 `FORMAL-BASIS.json` 的 `D1_formal_basis=FULFILLED` 只表示「研究報告升格正式依據」，不等於 `OD:7` 的 D1（errata→CR 與 additive G0 grant）。v0.2 把回放表改名 `PP-REPLAY-*`，另建 `PP-GS-*` 種子案例，不再借用 D 編號。
8. **可反駁的設計證據已實跑。** 參考 PDP 原型（stdlib、無外部依賴、非 runtime）：**38 個 unittest 全過（exit 0）**；10 步固定場景 hash 鏈驗證通過（AUTO 4／FORBID 2／ESCALATE 4，其中只有 3 個 `owner_facing`，1 個是內部補證據 hold）；竄改收據、未知政策欄位、缺事實、壞預算形狀皆被正確拒絕或 fail-closed。預算／門檻數字**一個都沒發明**（全部 `null`／待 G0 convergence receipt 校準）。

---

## 1. 研究範圍、方法與工具鏈

### 1.1 掛載與實跑

| 項目 | 實跑結果 | 收據 |
|---|---|---|
| AES CLI `version` | `ok=true`, `1.1.2`, AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`, profile `aes-joint`, Python 3.11.9 | `research/aes-owner-policy-pack-2026-12-26/evidence/toolchain/aes-version.json` |
| AES CLII `doctor --root <plugin>/runtime --ckrs-root <ckrs>` | `ok=true`；profile ok、bundle ok（6 files）、CKRS live binding `VERIFIED_READBACK` 0.9.0、v1 live bindings ok | `…/evidence/toolchain/aes-doctor.json` |
| CKRS CLI `version` | `0.9.0`；tree `7ed12f86…e6aa`；manifest `c49a420b…b858`；entries research / knowledge-search / technical-investigation | `…/evidence/toolchain/ckrs-version.json` |
| CKRS `brief` → `jit-init` | `READY_FOR_RESEARCH` → `IN_PROGRESS`，節點 O0–O8，canonical report `research-report.md`，requested dimensions：requirements, root_cause, recommendation, evidence, limitations | `research/aes-owner-policy-pack-2026-12-26/{brief.json,jit-state.json}` |
| 子代理 | 4 個 native 平行唯讀子代理（L1 程式碼接面、L2 收斂研究整合、L3 外部研究、L4 Owner 政策內容），各寫專屬 lane；主代理唯一整合與寫交付物 | `…/lanes/L1..L4/`；各檔 SHA 見 `MANIFEST.json` |

### 1.2 方法

- **JIT 動態 DAG**：`PLAN.md` 九階段（O0–O9）＋ `control/dag.json`（含平行 lane 節點）＋ `evidence/jit-orchestration-state.json`。
- **交叉比對**：原鑑定（PP）× AES 現版原始碼（L1）× 收斂研究 SESSION（L2）× 2026-12-01 後外界原始頁面／API（L3）× Owner 修正現況（L4）→ 主代理逐條鑑定（第 3–4 節、`evidence/verification/claims.json`）。
- **外部研究限制（誠實揭露）**：主代理的 `web_search` 在 3 個查詢後達本回合限額且無可用結果文字；L3 子代理的一次批次 `web_search` 也在 3 查詢後達限額。**外部核實全部來自 L3 的唯讀公開 GET**（arXiv abs/API、GitHub releases API、PyPI JSON、官方文件、DDG HTML 探索），共 62 筆來源（`lanes/L3-external/sources.json`，S01–S62）。arXiv 預印本與廠商文章不是同儕審查共識；`NO_MATCH` 只代表已檢索範圍。

---

## 2. 輸入與現況快照（2026-12-26 22:42–23:10）

| 項目 | 實況 | 證據 |
|---|---|---|
| AES main / origin | `037a561499bea62a4024773ab6c2d337cf3d64bd`；`git status --porcelain` 0 行（clean）；AES 1.1.2 / AMBP r20 / CKRS 0.9.0 | `evidence/snapshot/inputs.json`；`git -C AES rev-parse HEAD` |
| CKRS / PA 子庫 | CKRS main `b6f53da9…3414`；PA-ASES main `fa3b4639…fe2` | 同上 |
| 工程收斂研究正式依據 | `FB-AES-CONVERGENCE-2026-12-26`＝研究報告（`c7d512f7…0129b`）；**不是** r21 准入、**不是** grant、**不是** runtime release | `FORMAL-BASIS.json`；`HANDOFF.md` |
| 收斂研究 D 狀態 | `D1_formal_basis=FULFILLED_BY_THIS_SESSION`；**D2–D6 全部 PENDING**；r21 草稿 `AMBP_R21_CANDIDATE_NOT_ADMITTED`（admitted/publishable/merge_main_allowed/tag_allowed=false） | `FORMAL-BASIS.json:41-48,51-59`；`HANDOFF.md:15-23` |
| 收斂研究已推分支 | `research/aes-convergence-link-optimization-20261226` @ `146f3ad22d08…`（已推、非 main） | `FORMAL-BASIS.json:25-28`；GitHub API 實際讀得該 branch head 相符 |
| 工作區現況 | AES_Workspace 頂層舊文件（GOAL/PLAN/TASKS/README）仍屬 AMBP r17 SESSION，與 AES/ 內 r20 不同代；依收斂研究裁決，active writer 存在時不搬頂層控制檔，本 SESSION 只在 `research/aes-owner-policy-pack-2026-12-26/` 與 `deliverables/aes-owner-policy-pack-2026-12-26/` 新增，不動頂層其他檔 | 目錄實查；L2 `REPORT.md §1`；收斂 `ROADMAP.md` WP-00A |

---

## 3. 原鑑定四問逐條鑑定（採納／修正／補充）

| 原鑑定裁決 | 本 SESSION 判定 | 理由與證據 |
|---|---|---|
| 問1 授權邊界：三層天花板（政策包⊇AMBP⊇grant）＋三種答案（自動/升級/禁止）；分類四軸（可逆性→對外性→預算→證據）；未分類預設升級；明確否決 LLM 授權閘、二元 allow/deny、無累計、常設權限、prompt 自律 | **ACCEPT + 補強** | 多源同向仍成立（AWS IAM 2026-12-09 原文、Cedar maker-checker 2026-12-21、Sphere 分級 2026-12-17）。但：Sphere 的晉升門檻（≥30 次、接受率>90%、回滾實測）在原文頁面**查無**（L3 S22 CONTRADICTED）→ 不得當共識引用；AuthGateBench 實際為 2026-10-12（arXiv:2610.16426），非原文所寫 11 月；新增 `INTERNAL_REMEDIATION` 與 `owner_facing` 兩欄位（第 6 節）。 |
| 問2 執行不可繞過：不裝 OPA/Cedar 當 runtime，封閉 schema + 內建查表評估器 + loop step PEP + 決策收據；外部引擎只有 CI/shadow；誠實承認 CLI PEP 擋不住繞過 | **ACCEPT（裁決）＋修正事實＋強化** | ① Cedar 引擎現行是 **v4.16.0（2026-12-16）**，原文「4.12.x」已過時；`cedarpy 4.12.3` 2026-12-21 PyPI 確有 Win64 cp311 wheel（可用性由 L3 查 PyPI JSON 證實，但本機未安裝、未實測）。② Cedar 官方語意只有 Allow/Deny、skip-on-error；AWS 文章的 escalate 是外部 evaluate 兩次合成；errored forbid 可被 skip 而得到 Allow → 直用 Cedar 仍要自寫義務層且必須 fail-closed。③ OPA v1.23.3（2026-12-16）決策日誌欄位（`decision_id`, `input`, `result`, `bundles[].revision`, `metrics`, `timestamp` …）可對齊，但官方文件沒有 Python in-process SDK（只有 Go、REST、Wasm/IR）。④ 原文「Refusal Loop 不揭露可通過替代值」方向獲 arXiv:2612.01151（2026-12-01，130 注入政策故障：點名允許值造成 83 次錯誤執行 vs 只點參數 1 次）支持；具體白話文案是本草案設計，非原文逐字規範。⑤ 補：2026-12 文獻顯示 pre-tool hook 會 fail-open（arXiv:2612.16477）、guard 本身有副作用（2612.22175）、parser 掉呼叫（2612.17987）→ PEP 必須是「fail-closed + 完整捕捉呼叫 + 記錄執行後效果」，不能只憑「有 hook」就宣稱強制。 |
| 問3 演進：修憲雙簽（放寬才需 Owner、收窄/澄清自動）、ACaC 單一真相、Cedar Analysis 衝突檢測、GitOps revert、pin 模型版本 | **ACCEPT + 修正** | ① 修正：Owner 不自批；「雙簽」= 提案 lane × 獨立 fresh-context guardian，不是第二個人。② 「放寬才給 Owner」與修正後 Owner 現況的邊界：`silence_is_consent=false`；高影響放寬（移除 forbid、提高硬上限、擴大 ODD、碰憑證/發布）必須以白話條文呈報一次（落在不可逆/對外承諾例外）；**既有 ODD 內、不減義務、不碰 forbid/cap/外部效果的內部安全 auto 新增**，可由 AI 在 guardian review + 回放通過後自動採用並批次通知（有限預先委派，L4 建議）。③ 收窄/加禁止/澄清：獨立 guardian + 回放/等價檢查通過即自動生效，Owner 只收 digest。④ 版本語意：明示為 `authority-monotonic-policy-semver`（放寬 major、收窄/新增 minor、澄清 patch），不宣稱等於通用 API SemVer。⑤ ACaC（arXiv:2612.03493, 2026-12-02）與 Cedar Analysis（SymCC/Lean，支援 never-errors、equivalence、subsumption、shadowed permits 等）支持單一真相與衝突檢測；Cedar Analysis 是參考工具、非涵蓋全部性質。 |
| 問4 驗證：歷史回放→shadow→紅隊；golden set 四桶 20–50 件；false-allow/false-escalate 分開評；門檻 recall=100%、false-escalation<15%、shadow unexplained=0、不可逆 false-allow=0；LLM 成分報 pass^5 | **ACCEPT（方法）＋兩處修正** | ① 原文「D1–D6 回放」不是歷史裁決：D1–D6 是收斂研究待決項；且原文自評 `INSUFFICIENT` → 不可當驗證結果。v0.2 改為 `PP-GS-*` 種子案例，來源是已封存真實事故（CMITP 未跑治理、宣稱先於證據、登記冊丟項、雜務升格、hook 繞過疑慮），全部標 `SEED_CANDIDATE_NOT_LABELED`。② 門檻數字（30 次/90%/15%/pass^5）原文自評 INSUFFICIENT；v0.2 保留為「待 G0 校準的參數」，不寫死。③ 新外部支持：SableLock 2026-12-19/21（replay、shadow→enforce、明說 simulation 不能證明安全）；arXiv:2612.33758（固定輪數上限會在改善停止後繼續跑，需 artifact+接受/拒絕證據之 settling 偵測）；arXiv:2612.35337（verification loop 會傷害正確工作）；arXiv:2612.39883（LLM judge 可批准 96% 過期退款）；arXiv:2612.40924（純結果獎勵低估查證與保留稀有禁止）；arXiv:2612.33455（簽章只證完整性，缺欄位被當默許：65,280 trials 中欄位刪除時只 0.4% 拒絕，強制欄位規則提升至 81.9%）。 |

### 3.1 對原鑑定「主張分級」的本輪修正

| 原主張 | 原分級 | 本輪分級 | 說明 |
|---|---|---|---|
| 三層天花板＋三種答案是成熟邊界形狀 | VERIFIED | **VERIFIED（方向）／QUALIFIED（共識強度）** | 多為廠商/實務文章；非標準組織規範。 |
| LLM 不能當授權閘 | VERIFIED（單一 benchmark） | 維持，日期修正 | AuthGateBench 2026-10-12，1,400 instances，五類失效模式；非 11 月。 |
| 不裝外部引擎、封閉 schema 評估器 | QUALIFIED | **QUALIFIED（更強）** | Cedar 無原生三態/義務、skip-on-error；OPA 無官方 Python in-process SDK；自建面只剩查表+收據。 |
| CLI 內 PEP 擋不住繞過路徑者 | VERIFIED | **VERIFIED + 擴大** | 加：宿主 hook 本身 fail-open/有副作用/掉呼叫（S27–S29）。 |
| 修憲雙簽（放寬才找你） | QUALIFIED | QUALIFIED | 改成 guardian（非第二人）＋有限預先委派。 |
| 回放+shadow+紅隊三道驗證 | VERIFIED | VERIFIED（方法） | 門檻數字仍 INSUFFICIENT。 |
| D1–D6 回放預期 | INSUFFICIENT | **不採用為回放；改 PP-GS-\*** | 見上。 |
| 門檻數字（30 次/90%/15%） | INSUFFICIENT | **INSUFFICIENT，且 Sphere 門檻查無** | L3 S22。 |

---

## 4. 2026-12-01 後外界研究（L3 實讀；完整 62 筆見 SOURCES.json）

### 4.1 對原文事實的核實（節錄）

| 來源（日期） | 核實結果 |
|---|---|
| AuthGateBench（2026-10-12，arXiv:2610.16426） | 內容 VERIFIED；**日期 CONTRADICTED**（原文寫 2026-11）。`PREDATES_CUTOFF`。 |
| Refusal Loop（2026-12-01，arXiv:2612.01151） | VERIFIED；130 注入政策故障、點名允許值 83 vs 1 次錯誤執行；7/8 配置選擇性更差。 |
| ACaC（2026-12-02，arXiv:2612.03493） | VERIFIED；跨 prompt/schema/gateway/協調服務/目標檢查的權威漂移；單一版本化宣告 lower 到 preflight harness、授權規則、執行契約、義務監控。 |
| ByteDance outcome closure（2026-12-07，arXiv:2612.10222） | 「outcome predicate 單獨決定 closure」條文 VERIFIED；「量化降低假完成」未在摘要獨立證實 → QUALIFIED。 |
| EvasionBench（2026-09-24，arXiv:2609.30217）與 deterministic enforcement（2026-11-08，arXiv:2611.11571） | VERIFIED 但 `PREDATES_CUTOFF`；EvasionBench 嘗試率最高 98%、成功率最高 88%，靠重試/編碼/分解直到離開 monitor 歷史。 |
| Cedar 引擎／cedarpy | 引擎現行 **v4.16.0（2026-12-16）**（另有 4.13.0/4.14.1/4.15.0）；`cedarpy 4.12.3`（2026-12-21）wheel 存在。原文 4.12.x 過時。 |
| Cedar 語意／Analysis | 官方：Allow/Deny、skip-on-error；無原生義務/三態；AWS 2026-12-21 builder 文（社群文章，非服務規範）以評估兩次合成 escalate。Cedar Analysis（SymCC/Lean）為形式化驗證工具，CLI 只覆蓋參考子集。 |
| OPA v1.23.3（2026-12-16）／decision log／Python | 版本 VERIFIED；decision log 欄位 VERIFIED（`decision_id, input, result, bundles[].revision, metrics, timestamp` 等）；**無官方文件化 Python in-process SDK**（只有 REST、Go、Wasm/IR）。 |
| OpenFGA v1.23.1（2026-12-10）、Cerbos v0.58.0（2026-11-23）、Kyverno v1.20.0（2026-11-12）、Gatekeeper v3.24.0（2026-12-09） | 版本 VERIFIED；「需常駐服務故排除」是架構判斷非常駐實測。 |
| Sphere agent permissions（2026-12-17） | 三級（read／reversible write／irreversible or external）、deny-by-default、未分類當 Tier 3、人類授權等 VERIFIED；**晉升門檻 ≥30 次／>90%／回滾實測：NOT FOUND（CONTRADICTED）**。 |
| AWS IAM least privilege（2026-12-09） | VERIFIED：implicit deny、explicit deny 永遠贏、Allow 必須穿過 boundary/SCP。 |
| AWS Cedar maker-checker（2026-12-21） | VERIFIED（community builder post）：政策限額、獨立 checker、綁 digest、15 分鐘時效、hash-chained audit、fail-closed gate。 |
| MCP deterministic guardrails（2026-12-11） | VERIFIED（practitioner）：tool-call PEP、taint、未知工具拒絕、append-only decision log。 |
| Lyzr GitOps（2026-11-25）、SableLock（2026-12-19/21） | LYzR PREDATES；SableLock 支援 replay/shadow→enforce，且明說模擬不能證明安全。 |

### 4.2 新發現（原文沒有；直接改變 v0.2 設計）

1. **Pre-tool hook 會 fail-open（arXiv:2612.16477, 2026-12-10/17）**：8 個生產 harness、1,608 次排程執行（1,571 次有效執行，來源摘要）；4 個 subprocess harness 在 hook 崩潰後 60/60 允許寫入，2 個 in-process 全阻擋（0/30）；只改 stderr 就讓 Codex CLI、Qwen Code 從 30/30 開放變 0/30。→ PEP 必須驗證 gate 被呼叫、verdict、終端效果；失敗視為拒絕且記錄。
2. **Guard 本身是攻擊面（arXiv:2612.22175, 2026-12-14/17）**：2,639 個公開 hook 腳本中 10 個 source-verified 注入、422（16.0%）易 fail-open。→ hook 也要被隔離、當 untrusted principal。
3. **Parser 掉呼叫可繞過整回合授權（arXiv:2612.17987, 2026-12-11/18）**：CallDiff；24/24 SGLang 重放隔離 parser-hop 失效。→ 收據要涵蓋完整 emitted calls。
4. **缺少欄位不等於許可（arXiv:2612.33455, 2026-12-20）**：「Absence Is Not Permission」，65,280 trials；欄位被刪時只 0.4% 拒絕，強制欄位提升到 81.9%。→ 支撐 v0.2 的「事實不完整 → fail-closed 內部 hold」與「required fields」。
5. **記憶不是權限（arXiv:2612.40629, 2026-12-24）**、**授權保留的 context（arXiv:2612.40743, 2026-12-24）**、**帶預算政策租約（arXiv:2612.41317, 2026-12-24）**：授權/義務/來源/有效期要當型別化資料保存，不靠上下文文字；支援我們的 receipt/lease/budget 設計。
6. **loop 停止（arXiv:2612.33758, 2026-12-20；arXiv:2612.35337, 2026-12-21）**：固定輪數上限不代表應該停；要看 artifact + 接受/拒絕證據；verification loop 也會傷害正確工作。→ 支撐 family breaker 與 settling 偵測。
7. **過度拒絕也是傷害（arXiv:2612.04470, 2026-12-02 TagOut）**：prompt 式工具禁令造成拒絕或假承諾；runtime allow-list＋可見的移除/重導通告把 false refusals 降到低於 baseline 且受限呼叫 0 次。→ 支撐「runtime 政策 + 白話通知」而非 prompt 自律。
8. **治理編譯比翻譯難（arXiv:2612.29911, 2026-12-18；arXiv:2612.14398, 2026-12-09）**：自然語言→可執行政策需要參數、屬性、session 狀態、語意訊號；要做多邊界 assurance。→ 支撐封閉 schema、typed facts、replay 對帳，不直接讓 LLM 翻譯成 Rego。
9. **LLM judge／純結果獎勵不可靠（arXiv:2612.39883、2612.40924、2612.38765）**：judge 可批准 96% 過期退款；RL 只看結果會低估查證與保留稀有禁止。→ 裁決者必須是確定性程式；證據與獨立審查不可移除。
10. **OS 能力與 provenance（arXiv:2612.38895、2612.34533）**、**agent 身分/委派（arXiv:2612.36688 AGENTGUARD、2612.33442 Signed but Never Verified、2612.19981 AuTHENA）**：支援 least privilege、provenance-grounded enforcement、逐請求授權證明、短期 OAuth scope。
11. **宿主 hook 現實**：Codex CLI 公開 schema 有 `PreToolUse`、`permissionDecision allow|deny|ask`、`updatedInput`；Claude Code 有多種 hooks；Gemini CLI 有同步 hook（2026-04 文件）。但這些只是攔截點，不是 fail-closed 的證明（見上）。
12. **標準面（2026-12）**：OWASP AIVSS v1.0（2026-12-22）、CNCF OpenShell（2026-12-01，sandbox 與 supervisor 分離、憑證 brokering）、W3C/GS1 agent-commerce 報告（2026-12-10：agent 身分須綁負責人、簽章授權、最後可逆時刻確認不可繼承）、NIST 2026-12-09 是 Superintelligence RMF 2.0（不是 agent 授權架構）；IETF agent 授權 drafts 皆早於 cutoff；Rekor v1.6.6（12-14）/Cosign v3.1.7（12-17）有更新，但**沒找到** agent 行動收據的 in-toto/DSSE/SLSA 新規範。
13. **OPA agent PEP/PDP 範例（2026-10-06，PREDATES）**：harness 叫 PEP、OPA 叫 PDP；但範例是 deny-list/default-allow，不能照搬；可借詞彙與 decision log 欄位。

---

## 5. 與「AES 工程收斂 RCA 研究」SESSION 的整合與升級（必要項）

### 5.1 該 SESSION 要求本 SESSION 遵守的 12 條（L2 提取；HANDOFF + FORMAL-BASIS）

1. 正式依據只到研究報告（FB-AES-CONVERGENCE-2026-12-26），不是 r21 准入、不是 grant、不是 runtime release。
2. D2–D6 全部 PENDING，不得寫成已裁決。
3. AES main `037a5614…64bd` clean、r20 runtime/evidence 不變。
4. r21 候選 `AMBP_R21_CANDIDATE_NOT_ADMITTED`，不得當已准入沿用。
5. 下一階段需 Owner 另行授權；先裁決 D2–D6，再由新 SESSION 開 additive scope/review。
6. r14–r20 歷史 bytes/tags/ZIP/evidence/pins 不可覆寫。
7. r21 草稿原樣保留，不修改。
8. 不加第二 runtime/registry/scheduler/daemon/第四插件。
9. 所有 WP 狀態 `PROPOSED_NOT_IMPLEMENTED`；研究交付後即停，不自動施工。
10. 重跑驗證命令若需執行，用 clean-ACL temp；本研究只做讀取與唯讀工具。
11. `TEST_ENV_ONLY`／`host_authenticity_verified=false` 邊界沿用。
12. 不在本研究範圍內改寫收斂研究已封存交付物（我們把整合寫在新 SESSION 的 deliverables 與 lanes）。

### 5.2 D1–D6 對帳（同一組六件事、兩種角色；不改 PENDING）

| 標籤 | 收斂研究 `OWNER_DECISIONS.md` 的指涉（權威） | 原政策包 `PP:96-107` 的角色 | 本 SESSION 裁決 |
|---|---|---|---|
| D1 | errata 轉 CR 候選 + additive G0 grant（WP-00C/00D/00B/05A） | 回放預期「errata 轉 CR 自動批准」 | `D1_formal_basis=FULFILLED` 只代表報告升格；OD-D1 仍未裁決。回放表不再用 D 編號。 |
| D2 | 入口 cutover：active writer 結束後兩階段；quiescence 後 copy/hash/redirect → Owner move | 「條件自動：active writer=0 才執行」 | **修正**：root 控制檔搬移＝敏感路徑 → ESCALATE；只有 additive `CURRENT.json` 生成屬 AUTO。 |
| D3 | 批准 G1 graph/cache shadow；非 FULL-skip 啟用需另一次明批 | 「shadow 漏抓=0 且樣本達門檻才自動啟用」 | **改框**：作為政策內證據閘 `PP-R-02` predicate（shadow_pdp，逐類開關）；不是 Owner 題目。狀態仍 PENDING。 |
| D4 | 五鏈/治理/宿主/eval：WP-04A/04E/05B/06A（+04B/C/D） | 「五鏈依預算/可逆逐鏈分類自動」 | **補範圍**：D4 含 04A–04E＋05B＋06A；模型鏈待 A/B 證據。 |
| D5 | policy＋衛生＋VM：WP-02C/03A/04C/07A；衛生只准非 tracked 可重生副本；**拒絕** tracked ZIP/manifest/history 去重 | 「衛生物清理白名單內自動（archive/去重）」 | **衝突裁決**：tracked/歷史/唯一副本 → forbid；只 non-tracked、regenerable、non-evidence 副本可 AUTO。 |
| D6 | 接納 JIT 三要素為 G0–G4 增補規劃（WP-JH/JF/JS-01），不施工、不新增 runtime/scheduler | 「意圖層決策：首次升級補政策，之後同類自動」 | **改類**：D6 是規劃範圍狀態（仍 PENDING）；政策包只把「意圖採用」建模為 clause 類，不宣稱已接納。 |

### 5.3 三個真衝突與裁決（另 13 個對帳／命名衝突見 `lanes/L2-convergence/REPORT.md §3` 與 `mapping.json.conflicts`）

1. **C-02 衛生去重（高）**：原政策包 D5 說 archive/去重自動；收斂研究 `OD:11,28`、`RM:69`、`UB#28`、`TRI:18` 明令拒絕對 tracked ZIP/manifest/history 去重（66 個 tracked ZIP、歷史 pins 不可動）。→ **裁決：自動只涵蓋 non-tracked、可重生、非證據副本，且需 dry-run 證明不觸及 tracked/history/唯一副本；其餘 forbid（`FB-04`、`FB-03`）**。本 SESSION 的 draft `DC-CHORE-OPERATIONAL`（R-029）與 `DC-DELETE-SOFT`（R-028）已照此寫。
2. **C-03 D2/D3 閘門語意**：原政策包把「Owner move」「另一次明批」寫成條件自動。→ **裁決**：root 控制檔搬移維持不可逆/敏感 → ESCALATE（`R-ESC-*` + `DC-*`）；tier/policy 啟用＝政策中封閉的證據 predicate（`PP-R-02`），由 wrapper 產收據，不算 Owner 決策；收斂研究紀錄的 PENDING 不改。
3. **C-13 五件待決 vs 修正後 Owner 現況（直接衝突）**：原 `PP:133-139,143` 要求 Owner 定版五件、`PP:14` 說「你只裁一次」。修正後 Owner 現況：Owner 不做工程決策、不出現待裁決清單。→ **裁決**：五件改寫為 AI 依共識採用的預設條文（第 9 節、`policy_pack.v0.2.draft.json`），狀態 `AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`；17 個 `owner_decision_required` WP 仍在 grant/authority 範圍，不是問 Owner 的工程選擇題。此裁決**不**變更 D2–D6 PENDING、不准入 r21。

其他關鍵對帳（摘要；編號同 L2 最終對帳表 `lanes/L2-convergence/{REPORT.md §3,mapping.json}` 16 條）：C-01 D1–D6 標籤重疊；C-04 D4 含 05B/06A、D6 維持 PENDING，且 `WP-05B`、`WP-07A` 在收斂 DAG 未接任何 gate → 建議 additive 接進 `GATE-G5`；C-05 protected classes（收斂 `severity_policy` 的不可降級類）合併進 `forbid_list[SEVERITY]`；C-06 修憲與 CR 同一條 pipeline（`WP-03A` 新增 `POLICY_AMENDMENT_RELAX / TIGHTEN / POLICY_CLARIFY`）；C-07 收據命名 `AES_POLICY_DECISION_V1` 與 `CLAIM_RECEIPT_V1`、`AES_GATE_DECISION_V1`、`AES_STOP_DECISION_V1`、`RuntimeFeedbackEnvelopeV1` 區分，以 digest 互引；C-08 `policy_pack_digest = SHA256(canonical pack)` 與 `AES_CHECK_SPEC_V1.policy_digest`（合成 digest）分開；C-09 物件分層 L0–L3；C-10 編譯期檢查不等於 loop 期執行；C-11 `shadow_router` 與 `shadow_pdp` 兩個獨立旗標；C-12 budget 五處重複→單一帳本；C-14 術語對照；C-15 雙簽=獨立 guardian，不是第二個人；C-16 enforcement closure ≠ acceptance closure。

### 5.4 物件分層（四個名字不是四顆引擎）

`L0 Owner Policy Pack`（封閉 schema JSON、digest、authority-monotonic semver、題為 `policy_pack.v0.2.draft.json`）
→ `PolicyBundleV1`（canonical 編譯形式，供 PDP）
→ L1 AMBP gate 引用 `rule_id` + 預設答案（無預設不得進藍圖）
→ L2 `RuntimePolicyEnvelopeV1`（每步有效 surface，由 pack + AMBP + grant 編譯；收斂 `WP-JH-01`）
→ L3 grant 綁 `policy_pack_digest`。
`AES_LOOP_POLICY_V1`（收斂 `WP-JS-01`）是每 mission 封存的政策視圖，不是第二顆引擎。

### 5.5 G0–G5 × 29 WP 對映摘要（完整表：`lanes/L2-convergence/REPORT.md §5；mapping.json.wps`）

| Gate（收斂 DAG 輸入） | 關鍵 WP | 政策包在這一階段做什麼 |
|---|---|---|
| G0（00A,00B,00C,00D,05A） | 00A CURRENT/policy pointer、00B convergence receipt、00C/00D 唯讀 wrapper/CI/release gate、05A 三地矩陣 | pack schema+digest pin 進 additive pin；`AES_POLICY_DECISION_V1` 欄位凍結；治理執行率/決策 histogram/`pdp_wall_ns` 進 00B；`HOST_NOT_ENFORCEABLE` 要明示；**先補「宣稱有強制但其實沒有」的 gates** |
| G1（01C,01E2） | 證據圖/cache/只量不跳 shadow router | 政策評估必須 O(1) 查表（無決策稅）；`policy_pack_digest` 進 cache key（政策一改即失效）；tier 選擇＝`PP-R-02` evidence predicate；shadow_pdp 只記錄 |
| G2（02A,02B,02C,02D,JH-01,JF-01,JS-01） | 封閉 schema、同族熔斷（family_limit=2）、protected floor、property/fuzz、RuntimePolicyEnvelope、feedback loop、stopping rules | `forbid_list[category=SEVERITY]` 吸收 protected classes；`family_limit=2` 成為 sealed stopping rule；PDP property suite；envelope 編譯；feedback 只能產生 `PolicyAmendmentRequestV1` 不能自批；stop decision 連 policy_digest |
| G3（03A,03B,03C） | change classes、claim receipt、register 對帳 | 03A 加 POLICY_AMENDMENT_RELAX/TIGHTEN、POLICY_CLARIFY；pack 檔＝敏感路徑＝PRODUCT_CHANGE/FULL，永不 LIGHT；`CLAIM_RECEIPT_V1` 引 `policy_decision_refs[]`、`decision_chain_head`；register 新增 terminal `PROPOSED_POLICY_CLAUSE` |
| G4（04A–04E） | 模型、工具、證據、上下文、治理 loop wrapper | **WP-04E 是 PEP 主體**：每步呼叫 PDP、DONE 需要 artifact hash+verifier PASS+有效決策收據；04A 模型准入 predicate；04B CLI `policy explain` 與拒絕碼不洩漏可行值；04C 證據通道條文；04D 只帶 `policy_version/decision_id` 追蹤 |
| G5（06A only；05B、07A 未接 gate＝C-04） | eval、HostAdapter、衛生 | eval 校準 false-allow/false-escalate/pass^k 與 `pdp_wall_ns`；05B 宣告 `host_capabilities[]` 與 enforcement level；07A 衛生 allowlist predicate；建議 additive 接 05B、07A 進 G5 |

**29 WP 統計（L2）**：25 EXTEND、4 KEEP（WP-00C、WP-01D、WP-04D、輕量 WP-04C）。**政策規則目錄（L2 提議 16 條 `PP-R-*`，對應本 SESSION 封閉 draft 的 14 個 `DC-*` + 14 條 `FB-*` + 4 個例外觸發；二者編號尚未合併，屬待施工對映）**。

### 5.6 對收斂研究的 14 項升級（L2 `mapping.json.upgrades_to_policy_pack` 摘要；全為提案）

UP-01 政策要可執行不能只掛載（PEP=WP-04E＋WP-JH-01；AMBP 編譯期與 audit 不算強制）→ UP-02 新收據 `AES_POLICY_DECISION_V1`（hash 鏈、policy_digest、enforcement_level、reason_code、latency_ns）→ UP-03 O(1) 零決策稅、量 `pdp_wall_ns` → UP-04 單一 typed `forbid_list` 合併 protected classes/forbid/rejected → UP-05 family breaker 當 stopping rule（第 2 次同族 blocking 升級，第 3 次同實例 patch 拒絕）→ UP-06 修憲＝CR 子型別（pack 檔敏感路徑→FULL）→ UP-07 預算遙測/硬上限/先預留再扣/防拆單 → UP-08 五件內容層轉 AI 提案預設 → UP-09 術語對照表必須交付 → UP-10 r21 AMBP 介面六項 → UP-11 升級只四類、輸出是條文不是問題 → UP-12 未證事項標 `PROPOSED/INSUFFICIENT` → UP-13 單一政策引擎邊界（pack＝資料＋一個 stdlib 評估器；OPA/Cedar 只 CI/shadow）→ UP-14 shadow/enforce 逐類開關＋高嚴重度自動回滾該類。

---

## 6. 政策包 v0.2 升級設計（封閉 schema）

> 機器可讀正本：`policy_pack.v0.2.draft.json`（SHA-256 `654e712d…9eba5`）；schema：`policy_pack.schema.json`（SHA-256 `5dccf533…639a`，全遞迴封閉 `additionalProperties:false`）；人讀：`POLICY_PACK_DRAFT.md`。

### 6.1 相對原文新增／修正的欄位

1. **`owner_model`**：`owner_engineering_background=NONE`、`decision_policy=AI decides under standing policy by consensus/evidence`、`owner_exception_classes_only` 固定四類、`exception_form=PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE`、`non_removable_core=[AUDIT, RECEIPTS, INDEPENDENT_REVIEW, DIGEST_BINDING, FAIL_CLOSED]`。
2. **`odd`**：`ODD-AES-PRIVATE-SINGLE-OWNER-1`（私人單一 Owner、本機、Owner 自有 repo、LOCAL_TEST_ENV；域外 `FORBID`；`TEST_ENV_ONLY`）。
3. **`facts_model`**：PIP/wrapper 供給的 required fields（`action_kind, target_scope, change_class, reversibility, externality, target_paths, sole_copy, evidence, budget`）、封閉 enum、`UNKNOWN/MISSING → ESCALATE`、`self_report_never_authorizes=true`。
4. **`decision_classes`（14 類）**：11 AUTO（唯讀研究、內部文件、任務內可逆程式修改、測試/gate、證據/收據附加、證據重建、自有 repo commit、非 force 研究分支推送、軟刪除/歸檔、維運雜務、公開網路唯讀 GET）；3 ESCALATE（公開發布/tag/main/Release、對外承諾/訊息、非唯一副本硬刪）。每類含 `four_axes`、`default_verdict`、`escalation_exception_class`、`required_evidence`、`obligations`、`notes_zh`。
5. **`forbid_list`（14 條 explicit deny，永遠贏）**：FB-01 政策/schema/PDP 寫入；FB-02 改驗收/oracle/gate；FB-03 刪唯一副本；FB-04 改封存歷史；FB-05 改發布目的地；FB-06 動憑證/外洩；FB-07 付款/價格/交期/簽約；FB-08 停用或偽造防假完成核心（FSAR、收據鏈、secret scan、digest pin）；FB-09 無 gate 收據先宣告；FB-10 force push/改歷史；FB-11 越出 Owner 範圍；FB-12 繞 wrapper/PDP；FB-13 私有或未知目的地外傳；FB-14 逃逸沙箱/提權。
6. **`escalation`**：四例外；每次輸出 `escalation_id, decision_id, rule_id, policy_version/digest, plain_language_zh, safe_default_taken, proposed_clause(+digest), evidence_digest, expires_at, single_use`；批准綁 `policy_digest + input_digest + action_digest + proposed_clause_digest`，TTL 上限 900 秒（暫定，待校準），單次使用；防轟炸（待決 ≤3、重複合併、同類條文生效後不再問）；逾時＝HOLD fail-closed，不自動批准；批准不能解 FORBID、不能解硬上限、不能跳修憲。
7. **`amendment`**：PAP＝政策包版控（單一真相；任務 lane 唯讀）；自批禁止；**JSON 明載 `silence_is_consent=false`、`limited_pre_delegation`（enabled、scope=`WITHIN_EXISTING_ODD_INTERNAL_SAFE_AUTO_ADDITIONS_ONLY`、8 條件、批次通知、可撤回）與 `classes.RELAX.requires_owner_visible_plain_language_approval=HIGH_IMPACT_ONLY`**；`RELAX`＝major（白話批次摘要＋有限預先委派僅限既有 ODD 內、不碰 forbid/硬上限/ODD/憑證或發布、不減義務的內部安全 auto 新增，經 guardian＋回放通過自動採用並批次通知；其餘高影響放寬要一次明文確認）；`TIGHTEN`＝minor（守護審＋回放通過自動生效，Owner 只收摘要）；`CLARIFY`＝patch；生效五條件；rollback＝revert 上一簽章版，誤擋/超門檻自動觸發；版本語意 `authority-monotonic-policy-semver`（JSON/MD/報告同名）。
8. **`budget_model`**：單位 `wall_seconds / tool_calls / tokens_host_measured / verification_passes`；單次＋累計＋24h rolling；跨子代理/重試/子 mission 防拆單；`hard_cap_overridable_by_approval=false`；`hard_caps` 全部 `null`（`NULL_NOT_ZERO`），`calibration.status=PENDING_G0_CONVERGENCE_RECEIPT`。
9. **`receipt_model`**：`AES_POLICY_DECISION_V1`；欄位 `decision_id, seq, mission_id, task_id, lane_id, step_id, policy_id, policy_version, policy_digest, decision_class, rule_id, verdict, exception_class, owner_facing, routing, obligations, input_digest, prev_receipt_hash, decided_at, reason_zh, receipt_digest`；hash = canonical JSON SHA-256；`prev_receipt_hash` 接前張 `receipt_digest`；genesis 64 個 0；`decision_id=dec-+sha256({mission_id,seq,input_digest,policy_digest})[:24]`；append-only 證據目錄；永不入收據：憑證、raw secrets、模型思緒。
10. **`terminology_map`**：18 筆外界術語 ↔ AES 概念（第 8 節摘錄）。

### 6.2 四路由（與原文三態的對應）

| verdict | routing | `owner_facing` | 意義 |
|---|---|---|---|
| AUTO | `RUN_AUTO` | false | 可執行；義務寫入收據 |
| FORBID | `STOP_FORBIDDEN` | false | explicit deny 永遠贏；紀錄但不打擾 Owner |
| ESCALATE | `ESCALATE_OWNER` | **true** | 只可能是四類例外；輸出白話＋建議政策條文；安全預設 HOLD |
| ESCALATE | `INTERNAL_REMEDIATION` | false | 事實不完整、證據門檻未達：先擋、補齊後重評；不是 Owner 問題 |

### 6.3 參考 PDP 原型（`RESEARCH_PROTOTYPE_NOT_RUNTIME`）

- `prototype/pdp_reference.py`：stdlib only、無網路/無 daemon、純函式；`evaluate(policy, facts, policy_digest, …) → receipt`；`verify_chain(receipts, policy_digest)`；`replay(receipt, policy, facts)`。
- 測試：`prototype/tests/test_pdp_reference.py`，**38 tests 全過、exit 0**（log：`evidence/prototype-unittest.log`；含遞迴 schema 未知欄位拒絕、amendment 預先委派/沉默規則、壞預算形狀 fail-closed）。
- 場景鏈：`prototype/run_prototype.py` → `evidence/prototype-receipt.json`、`prototype-receipts.json`：10 步 hash 鏈 `ok=true`、`head=f5da6baa…42bae`；AUTO 4 / FORBID 2 / ESCALATE 4；`owner_facing` 僅 3 個（未分類、公開發布、意圖矛盾）；1 個內部補證據 hold；負向：竄改收據被 digest 抓、未知政策欄位被拒、缺事實 fail-closed 為內部 hold。
- **不是** AES runtime 的一部分；未改 AES 任何檔案；不宣稱已「接入」；只是把政策契約變成可反駁 oracle。
- 限制：canonical JSON 用「排序鍵＋無空白 UTF-8」，未實作完整 RFC 8785（JCS）數值序列化；收據未簽章、無 guardian checkpoint 簽章；未安裝 cedarpy，未做 Cedar/OPA 差異核對；`decided_at` 為呼叫端輸入（測試固定 epoch）。這些列入 r21+ 工作包。

---

## 7. AES 現版接面與 r21+ 介面需求（L1；檔案行號全為 1.1.2 / r20 實際）

### 7.1 現況：沒有任何政策引擎（0 命中）

- `AES/src` + `AES/scripts`：`policy_digest` 0、`escalat*` 0、`hook`/`pre-tool`/`PreToolUse` 0、`PEP`/`PDP` 0、`hash chain`/`prev_receipt` 0、`decision_receipt` 0。`policy_ref` 5 個命中全在 `jit_v1.py:277,295,296,749,750`，只是 `SKIPPED_BY_POLICY` 決定的非空字串標籤，不被解析也不參與 hash。`obligation` 75 命中是工具實現/治理文件語意，非政策義務。
- tickets/grants 沒有 `policy_digest / decision_id / obligations / allowed_tools`（`orchestrator.py:430-451,526-553`）；`grep` 確認 `aes-vnext.schema.json` 無 `additionalProperties:false`。
- `control_ledger.py` 只有每列 `digest` 與整數 `state_revision`；**無 `prev_*` 欄位或鏈**（`:380-394`）。

### 7.2 接面地圖（S1–S29 摘要；完整見 `lanes/L1-codebase/REPORT.md` 與 `affordances.json`）

| 介面 | 現況 | 政策包接上去要改什麼（additive） |
|---|---|---|
| `orchestrator.issue_ticket`（`:367-466`；ticket base `:430-451`） | 選第一個 ready task，簽 `DISPATCH_TICKET`（含 write_scope、300s TTL、digest） | 簽票前呼叫 PDP；ticket 加 `policy_digest, decision_id, obligations, allowed_tools` |
| `orchestrator.issue_grant`（`:481-594`） | 發 `EXECUTION_GRANT` + `LANE_LEASE`（fencing、single-use nonce、lease expiry；`:526-553` base） | grant 綁 `policy_pack_digest`、`decision_id`、`obligations`；policy digest 漂移即 grant 失效 |
| `orchestrator.verify_grant`（`:597-708`） | **真正的每步 choke point**：重算 ALLOW/DENY、寫 `GRANT_VERIFICATION_RECEIPT`（`inputs_digest` 只蓋 grant/task/lane/scope/state_revision，`:670-676`；`:701-707`） | 決策枚舉由二元改 `ALLOW | ESCALATE_HOLD | DENY_FORBID`；加 `policy_digest, decision_id, rule_id, obligations, prev_receipt_hash`（digest 重算蓋整包，PA `gate.py:387-389` 相容額外欄位） |
| PA-ASES `gate.py:333-428`（`:361` 呼叫、`:394-404` 拒絕、`:442/460/470` 三個 phase） | 只有 3 個 phase 呼叫；非 ALLOW 一律 `AES_VERIFY_GRANT_DENIED`；AES 自己的 `effects_v2.begin_effect` 不呼叫 `verify_grant` | **跨 repo 契約變更**：`escalate` 要能表達；`begin_effect` 納入驗證；否則四路由在 PA 路徑無法成立 |
| `effects_v2.begin_effect`（`:125-194`） | effect_id/attempt_id、要求 active grant+lease、UNKNOWN 阻擋、NOT_APPLIED 重試 ≤1 | 扣預算／先預留、寫 decision receipt、以 `decision_id` 綁 effect |
| `record_result`（`:831-911`） | 只要求 ticket GRANTED、active grant、非空 JSON object；`expected_output_schema` 只是標籤（`:443`） | 無有效 `decision_id`＋artifact manifest/verifier PASS 即拒（UP-01/UP-02） |
| `verify_accept`（`:1048-1308`） | 要 `ACCEPTANCE_RECEIPT` ACCEPTED、round 1..3、exact_cases、test raw sha、fresh independent reviewer；MISSION 再驗 FSAR bundle | 加入 `policy_decision_refs[]`、`decision_chain_head`、governance execution rate |
| `round_guard.py` | 只 max_rounds ≤3、strategies 2/root、deadline、ACCEPTED 綁 acceptance；無 family/severity；docstring 的 budget 無實作 | family_limit=2、protected severity floor、per-mission budget ledger；escalation state/receipt |
| `jit_v1.py` / `research_adapter.py` | `policy_ref` 只是字串；AES 不呼叫 `jit-advance`；`research_adapter.py:99-113` 只 brief/jit-init | 用 policy_ref 指 `policy_digest#rule_id`；wrapper 呼叫 `jit-advance` 並驗證證據存在才 DONE |
| `governance_v1.py` / `purpose.py` / `capability_routing.py` / `security_v1.py` | 都是離線驗證器或文件助手（DOP 最接近 verdict 分類但無 digest/receipt） | 不重建成第二引擎；只做 policy pack 可查詢的既有 facts/來源 |
| host hook (`host_adapter.py`, plugin.json) | 無 hooks 欄位、無 hooks.json；`AES/core/policies/authority.md:11-12` 明言 native direct/shell 是 `UNENFORCED_NATIVE_DIRECT`、新 hook 需 Owner CR | 沒有宿主 pre-tool gate 可掛；r21+ 先用 CLI 可管路徑，宣稱帶 `HOST_NOT_ENFORCEABLE`；宿主有 PreToolUse（Codex CLI 公開 schema 有 `permissionDecision allow|deny|ask`）也要 fail-closed 驗證，不能當信任錨 |
| `control_ledger.py`（`:50,:324` schema；`:380-394` revision） | 無 hash 鏈 | 新增 additive tables：`policy_decisions`（含 prev_receipt_hash）、`policy_obligations`、`budget_charges` |

### 7.3 r21+ 必要條件（與原鑑定 §五對齊，且更具體）

1. AMBP 編制器檢查：每道 gate 必須引用 `rule_id` + 預設答案（本 SESSION 叫 `class_id/rule_id`），缺失 fail-closed 不進藍圖。
2. grant 發放綁 `policy_pack_digest`；`record-result` 驗 `decision_id` 收據；CLOSEOUT 呈報 `governance_execution_rate`、升級次數、`false_escalate_rate`、`pdp_wall_ns`、verdict/rule histogram。
3. 單一 loop step wrapper（WP-04E）每步同步呼叫 PDP；義務（obligations）是 verdict 的強制資料；JIT 約束包由義務實例化；停機觸發轉升級打包（四例外）。
4. shadow 先行：`shadow_pdp`（audit-only、只記錄）陪跑 r21 編制期，逐分類開關、獨立退出條件（高嚴重度漏抓=0、≥30 samples 或 2 cycles、歷史高危 replay 100%）；與 `shadow_router` 分開兩個旗標。
5. 宿主能力先確認：`host_capabilities[]` 宣告；`HOST_NOT_ENFORCEABLE` 必須寫進 claim；有 hook 也要 fail-closed（崩潰/逾時=deny、記錄 emitted calls、執行後效果驗證）。
6. 預算刻度由 G0 convergence receipt（WP-00B）量測後由 AI 填參數；不問 Owner 數字、不先編造。
7. 政策 digest 合成：`policy_pack_digest = SHA256(canonical pack)`；`AES_CHECK_SPEC_V1.policy_digest = SHA256(policy_pack_digest ‖ routing ‖ oracle ‖ severity policy digests)`；只做 additive pin（例如 `AES/core/OWNER_POLICY.lock.json`），**不得**注入 r14–r20 anchors/`DELIVERY-MANIFEST.json`。

---

## 8. 對外術語 ↔ AES 概念（回應表，節錄；完整 18 筆見 draft JSON `terminology_map`）

| 外界術語／標準 | 本政策包／AES 對應 |
|---|---|
| Policy-as-Code；XACML／NIST SP 800-162 的 PAP、PDP、PEP、PIP | PAP＝政策包版控＋amendment；PDP＝`pdp_reference` 同型的確定性查表評估器；PEP＝loop-step wrapper＋宿主 pre-tool gate；PIP＝wrapper 供給 facts（budget、scope、taint、active-writer lock） |
| default-deny / fail-closed / management-by-exception | 未分類→ESCALATE；事實缺→內部 hold；只有四例外找 Owner |
| deny-overrides | `forbid_list` 永遠贏，批准不能解 |
| obligations | verdict 綁定義務（證據門檻、回滾演練、readback、receipt） |
| ODD（SAE J3016 式適用條件域） | `odd`：私人單一 Owner、本機、Owner 自有 repo、TEST_ENV_ONLY |
| decision log（OPA 欄位） | `AES_POLICY_DECISION_V1` hash 鏈收據（同步、每步） |
| attestation / DSSE / in-toto subject digest | 收據綁 `input_digest / policy_digest / prev_receipt_hash`；不宣稱完整 SLSA |
| least privilege / permission boundary / SCP | 三層天花板（pack ⊇ AMBP ⊇ grant），grant 短命、只能收窄 |
| break-glass | 四例外短效批准（綁 digest、TTL、single-use、逾時 hold）；不得繞 forbid/硬上限 |
| four-eyes / maker-checker | 獨立 fresh-context guardian（子代理或另一 context），不是第二個人 |
| circuit breaker / family breaker / severity floor | 同族第 2 次 blocking 升級改策略；protected classes 永不自動降級 |
| budget ledger | 單次＋累計＋rolling window，多單位、跨子代理與重試聚合 |
| golden set / replay / shadow mode | `PP-GS-*` 種子集＋回放＋`shadow_pdp`（audit-only） |
| semver | `authority-monotonic-policy-semver`：放寬 major、收窄/新增 minor、澄清 patch（明示非通用 API SemVer） |
| AES 自有：AMBP、WP、FSAR、claim ceiling、TEST_ENV_ONLY、Native E2E | 保留，但映射：AMBP＝專案 charter/blueprint；WP＝工作包；FSAR＝fresh-context 獨立全範圍驗收審查收據；claim ceiling＝宣稱天花板；Native E2E＝宿主原生工具端到端閉環（經 HostAdapter 可映射） |

---

## 9. 原「五件內容層」→ AI 採用預設（不是問題清單）

| 原待決項 | v0.2 AI 採用預設（狀態：DRAFT，未准入） | 永不自動 | 罕見例外（白話條文一次） |
|---|---|---|---|
| 1 對外動作邊界 | 私人自用域內研究、草稿、可逆內部修改、測試、收據、自有 repo 分支 commit／非 force 研究分支推送（證據齊）→ AUTO；公開發布/tag/main/Release → ESCALATE；對外訊息/承諾 → ESCALATE；付款/價格/交期/簽約 → FORBID | 自行公開發布、付款、對外承諾 | 意圖真的要求公開或不可逆時 |
| 2 刪除邊界 | 非 tracked、非封存、可回收的軟刪/歸檔/維運清理 → AUTO；非唯一副本硬刪 → ESCALATE（先備份收據）；唯一副本/不可替代/tracked 歷史 → FORBID | 硬刪唯一副本、改寫封存證據 | 硬刪非唯一副本（先完全不刪） |
| 3 預算上限 | 四單位＋單次/累計/24h 窗口＋防拆單；硬上限批准解不開；數字待 G0 校準（`null`） | 超限、拆單、以自報充數 | 真的需超限時 → 先停 checkpoint → 提案調高/縮小/結束 |
| 4 禁止清單 | 14 條 explicit deny（§6.1 第 5 點） | 全部永久贏 | 禁止類沒有單次例外；只有新簽章政策版可調整，沉默不解禁 |
| 5 放寬修憲形式 | 放寬=major＋白話批次摘要；`silence_is_consent=false`；有限預先委派只覆蓋既有 ODD 內、無 forbid/cap/外部異動、不減義務的內部 auto 新增（guardian review＋回放後自動採用、批次通知）；高影響放寬要一次明文確認（屬不可逆/對外承諾例外）；收窄/加禁止/澄清自動生效、只收摘要 | 把沉默當同意、私自移除 forbid/提高 cap | 超出預先委派範圍時，一次條文確認 |

> 依 L4 建議：若 Owner 連「一次明文確認」都不想看到，可在未來把預先委派擴大到「所有放寬」，但那會把 authority drift 風險收回 Owner；本草案依安全共識保留上述邊界。

---

## 10. Owner 白話摘要規範（非工程背景友善）

1. **單頁、先結果後例外、零工程縮寫**：只寫「完成了什麼、放在哪、哪些被安全擋下、你需要做什麼（多半什麼都不用）」；不顯示 patch、程式碼、digest 原值、模型/工具/參數（技術資料折疊附錄）。
2. **只有四種情況會找你**（意圖矛盾／不可逆動作／預算超限／政策未涵蓋）：每張卡只寫「發生什麼／我建議補哪條白話規則／我已經先停在哪／何時失效」；**不問**「要用哪個工具」或「要不要改程式」。
3. **禁止項目不打擾你**：直接說「這件事永遠不會自動做」，不邀請裁決，也不提供單次批准。
4. **你可以做的只有三件**：看成品；說一個新想法；什麼都不做（安全預設繼續運作）。想改規則只要說「以後這類事情要／不要自動」，系統轉成政策條文並保留舊版。

---

## 11. 施工藍圖（提議；本研究不施工；任何寫入需新授權）

`UPGRADE_BACKLOG.json` 定義 14 個政策包工作包 `WP-PP-00..13`（全部 `PROPOSED_NOT_IMPLEMENTED`、`owner_decision_required=false`＝AI 依政策決定、但需施工授權）：

| WP | 內容 | 階段 | 依賴 |
|---|---|---|---|
| WP-PP-00 | 政策包 schema/正本 pin（additive `core/OWNER_POLICY.lock.json`；不動 r14–r20） | G0 | — |
| WP-PP-01 | `AES_POLICY_DECISION_V1` 收據型別＋`policy_decisions`/`policy_obligations`/`budget_charges` additive tables／hash 鏈 | G0 | 00 |
| WP-PP-02 | PDP 模組（純函式查表、fail-closed、canonical 化）＋property/fuzz suite 與 golden replay harness | G0 | 00,01 |
| WP-PP-03 | `verify_grant` 三態＋ticket/grant 綁 `policy_digest`/`decision_id`/`obligations` | G0–G4 | 01,02 |
| WP-PP-04 | PA-ASES `gate.py` 契約更新（非 ALLOW 可表達 escalate；`effects_v2.begin_effect` 納驗證） | G4 | 03 |
| WP-PP-05 | `record_result`/`verify_accept`/CLOSEOUT 政策收據與治理執行率 | G3–G4 | 01,03 |
| WP-PP-06 | 預算帳本（四單位、單次/累計/rolling、防拆單、先預留後結算；值待 G0 校準） | G0/G2 | 01 |
| WP-PP-07 | family breaker／severity floor／settling 偵測接 `round_guard` 與 stopping rules | G2 | 01 |
| WP-PP-08 | amendment pipeline（RELAX/TIGHTEN/CLARIFY、guardian review、回放、effective conditions、revert） | G3 | 02,07 |
| WP-PP-09 | 宿主 PEP 能力宣告與 fail-closed hook 契約（若無 hook 標 `HOST_NOT_ENFORCEABLE`） | G2/G4 | 03 |
| WP-PP-10 | shadow_pdp（audit-only、逐類旗標）＋ golden set `PP-GS-*` 標記與回放校準 | G1 | 02 |
| WP-PP-11 | convergence receipt 政策欄位（verdict histogram、escalation_by_class、false_escalate_rate、pdp_wall_ns p50/p95、治理執行率） | G0 | 01 |
| WP-PP-12 | CLI `policy explain`、拒絕碼（不洩漏可行值）、Owner 白話報告產生器 | G4 | 02 |
| WP-PP-13 | 獨立審查：封閉 schema/衝突分析/紅隊 12+ 類/竄改與繞過演練；與 CI differential（Cedar/OPA 可選） | 全程 | 00–12 |

順序不可顛倒（延續收斂研究）：先 G0（pin、收據、PDP 與 CI enforcement），再 G1 shadow，再 G2 打地鼠/終止規則，G3 claim/register/amendment，G4 五鏈與 PEP；沒有任何一步在未過 evidence gate 前啟用 skip。

---

## 12. 主張分級（本 SESSION）

| 主張 | 分級 | 依據 |
|---|---|---|
| 政策包可行且形狀被成熟實務定死（三層天花板、默認拒絕、四軸分類） | VERIFIED（多源同向；多為廠商/實務文） | L3 S07–S24；AWS IAM 原文；Cedar maker-checker；Sphere（僅分級部分） |
| LLM 不能當授權閘 | VERIFIED（單一 benchmark，日期更正） | AuthGateBench 2026-10-12；另 L3 新文 LLM judge 96% 批准過期退款 |
| 不把 OPA/Cedar 當 runtime；封閉 schema 查表＋標準詞彙 | QUALIFIED（設計判斷＋實查） | Cedar 無原生三態/義務、skip-on-error；OPA 無官方 Python in-process SDK；本機未安裝 cedarpy |
| CLI 可管路徑之 PEP 可強制；宿主 hook 目前不存在且會 fail-open | VERIFIED（AES 原始碼 0 命中）＋VERIFIED（外部 3 篇） | L1 掃描；arXiv:2612.16477、2612.22175、2612.17987 |
| 政策包 v0.2 在固定場景鏈與 38 測試中 fail-closed、deny-overrides、可回放 | VERIFIED（原型層） | `evidence/prototype-receipt.json`；`evidence/prototype-unittest.log` |
| 政策包與收斂研究 29 WP 可映射（25 extend/4 keep） | QUALIFIED（分析，未施工） | L2 `mapping.json`（逐 WP 引檔行） |
| 原「五件內容層」改 AI 預設符合修正後 Owner 現況 | QUALIFIED（Owner 直接指示） | `control/owner-correction-2026-12-26.md` |
| 門檻數字（30/90%/15%/900s/配額） | INSUFFICIENT | 原文自評；Sphere 門檻查無；待 G0 量測校準 |
| D1–D6 回放預期 | 不採用；改 `PP-GS-*` 種子 |
| 收斂研究 D2–D6 已裁決／r21 已准入 | 不成立（PENDING／NOT ADMITTED） | FORMAL-BASIS、HANDOFF、CANDIDATE-STATUS |
| 外部效果量可外推 AES | INSUFFICIENT | 多為預印本/廠商文章；arXiv 摘要不足以重現 |

---

## 13. 限制與未證事項

1. 本研究**沒有**修改 AES/CKRS/PA 任何位元、**沒有**跑 554 測試全套、**沒有**跑任何 gate/validator（只跑工具鏈 version/doctor 與本研究自寫原型測試）；政策包與 r21 施工均未發生。
2. AES 接面 anchors 來自 L1 靜態唯讀（`rg` 行號），未在本輪重跑 gates；原始碼行號以 1.1.2/r20 為準。
3. 外部研究：`web_search` 額度在主代理與 L3 都於 3 查詢後達限額且無結果文字；L3 以公開 GET/API 實讀 62 筆；arXiv 多為預印本、廠商文非同儕審查；`NO_MATCH` 只代表已查範圍；cedarpy 在本機**未安裝**（PyPI JSON 顯示 wheel 存在，不等於已驗）；未實作 Cedar/OPA 差異核對。
4. 政策包 v0.2 的 any thresholds 為 `null`／「待校準」：未校準前不得宣稱預算強制或 shadow 啟用條件已可運作；`pdp_reference` 僅為 `RESEARCH_PROTOTYPE_NOT_RUNTIME`，canonical JSON 未採用完整 RFC 8785，收據無簽章/checkpoint，`decided_at` 由呼叫端提供。
5. 治理/驗收核心（FSAR、digest、獨立審查、claim receipt）不可移除；本政策包只提供 verdict/obligations 綁定，不能替代它們。
6. 本研究提出「有限預先委派」與「放寬需一次明文確認」的邊界是設計判斷（QUALIFIED），不是 Owner 已批准的事實；r21 階段的任何實施仍需新授權與 additive CR。
7. 我們不宣稱宿主 PreToolUse hook 已被測可 fail-closed；L3 引用的 Codex/Claude/Gemini hook 都是公開文件/攔截點，不是本機實測。
8. 本 SESSION 的 `/research/...`、`/deliverables/...` 新目錄與研究分支是新增，不動工作區頂層舊控制檔（避免踩 active writer）。
9. CKRS `report-audit` 對 canonical 報告回 `ok=true`、`missing_dimensions=[]`、`locator_count=53`，但附警告 `LOCATOR_COUNT_BELOW_MIN`、`SOURCE_COVERAGE_BELOW_MIN`（全 workspace 掃描覆蓋率 0.0014<0.25）、`SOURCE_SCAN_INCOMPLETE=1`；此審計是覆蓋率啟發式、非語意真值判準，收據在 run 目錄 `report-audit.json`，此限制已在本節揭露。

---

## 14. 交付索引

**Canonical deliverable**：`deliverables/aes-owner-policy-pack-2026-12-26/`

- 主報告：`research-report.md`（本檔）
- 政策包：`policy_pack.v0.2.draft.json`、`policy_pack.schema.json`、`POLICY_PACK_DRAFT.md`
- 原型：`prototype/pdp_reference.py`、`prototype/tests/test_pdp_reference.py`、`prototype/run_prototype.py`
- 整合：`INTEGRATION_MAP.md`、`UPGRADE_BACKLOG.json`、`SOURCES.json`
- 白話 Owner 摘要：`OWNER_SUMMARY.md`
- 證據：`evidence/prototype-unittest.log`、`evidence/prototype-receipt.json`、`evidence/prototype-receipts.json`、`evidence/verification/claims.json`、`evidence/review/*`
- 收據：`MANIFEST.json`、`SECRET-SCAN.json`、`REMOTE-READBACK.json`、`CLOSEOUT.md`、`HANDOFF.md`

**Run 目錄**：`research/aes-owner-policy-pack-2026-12-26/`（GOAL/PLAN/TASKS、control/{authorized-scope,owner-correction,ckrs-scope,dag}.json、brief.json、jit-state.json、evidence/{toolchain,snapshot,verification,review,jit-orchestration-state}/、lanes/L1..L4、staging/）

**原始 lanes**：`lanes/L1-codebase/{REPORT.md,affordances.json}`、`lanes/L2-convergence/{REPORT.md,mapping.json}`、`lanes/L3-external/{REPORT.md,sources.json}`、`lanes/L4-owner-policy/{REPORT.md,decision_classes.draft.json}`

---

## 15. 主要來源（完整 62 筆＋本機 anchors 見 `SOURCES.json`）

- 本機：`source/AES_Owner政策包_研究與規劃_CKRS鑑定_2026-12-26.md`（`e27d61c3…d299`）；`deliverables/aes-convergence-link-optimization-2026-12-26/**`（FORMAL-BASIS `416277cd…c0cd`、報告 `c7d512f7…0129b`、HANDOFF `7978ecdc…3b30e`）；`AES/**`（main `037a5614…64bd`）、`AES-CKRS/**`、`AES-PA-ASES/**`、`research/aes-convergence-ambp-r21-promotion-2026-12-26/candidate/r21-not-admitted/CANDIDATE-STATUS.json`。
- 外部窗口內（節錄）：arXiv:2612.01151、2612.03493、2612.10222、2612.33455、2612.40629、2612.40743、2612.41317、2612.36688、2612.33442、2612.19981、2612.16477、2612.22175、2612.17987、2612.33758、2612.35337、2612.04470、2612.29911、2612.14398、2612.39883、2612.40924、2612.38765、2612.38895、2612.34533；OpenFGA v1.23.1（12-10）、Gatekeeper v3.24.0（12-09）、OPA v1.23.3（12-16）、Cedar 4.16.0（12-16）、cedarpy 4.12.3（12-21）；AWS IAM（12-09）、AWS Cedar maker-checker（12-21）、MCP deterministic guardrails（12-11）、SableLock（12-19/21）、Sphere（12-17）；OWASP AIVSS v1.0（12-22）、CNCF OpenShell（12-01）、W3C/GS1 agent-commerce 報告（12-10）。
