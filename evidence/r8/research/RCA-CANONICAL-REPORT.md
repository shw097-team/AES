# AES 0.6.1 的 R2-P8 深度 RCA、交叉比對與鑑定評估

## 摘要（summary）

**Q1：目前是否真的有「R2-P8 未實作能力」的施工／實作缺口？**

**是，但必須分層回答，不能說「R2-P8 全部未實作」。** 最新 AES `0.6.1`（AMBP `2026.12.21-r7`，main `dd71b85`）與配套 CKRS `0.5.2`／PA-ASES candidate 的實際狀態是：

1. **已實作且本地測試通過、但 AMBP 仍列 PLANNED**：AC-AES-60 的同 DB 接縫（goal binding adoption、`binding_json IS NULL` 補寫、activation 單一權威）已有程式與測試；AC-AES-63 的 CEE 退役 claim 寫入邊界硬化已有 0.6.1 程式與 33 個測試；CKRS `evidence-verify` 既有三軸亦存在並有測試。這些是**狀態／驗收簿記落後**，不是完全沒有程式。
2. **部分實作、仍有真實 runtime／信任根缺口**：
   - **AC-61 OIRP**：只有 `SKILL.md` reference，`compiler.py` 仍把缺少 role 的 turn 默認成 `explicit`，沒有 role strict projection、AI 建議不得升格的可執行 admission，也沒有 source→atom→body→REQ→case 反向閉合。這是**真實 runtime 缺口**。
   - **AC-62 AIKD**：只有 `AIKD.md`／`AIKD-DISPOSITION.md` reference pack；沒有 executable runtime、non-AIKD corpus、partial preview/replacement 門檻或 NRTV runtime。屬於**reference 已交付、runtime 未實作**。
   - **AC-64 SBB**：PA 端只有 `fde-sbb/SKILL.md`；`src/pa_ases` 沒有 Named→Selected→Qualified→Active 狀態機、per-tool grant/pin/license/smoke/exit、CLI 或功能測試。**只有 skill/reference，runtime 真正未實作。**
   - **AC-65 RCA Specialist**：CKRS C08 的 `rca-investigate`／`rca-verify-fix` 是真實可執行且有測試；但 PA 端只有 `fde-rca/SKILL.md`，`rca_investigator.toml` 根本不存在，沒有 PA R0–R3／八責任 handoff runtime。**部分實作，PA 整合段缺口。**
   - **AC-66/74 strict gate／evidence／bridge**：已有每 phase verify-grant、lease/fencing 檢查、strict raw hash 強制、bundle 合法成員 allowlist；但 `validate_assure_receipt` 不接受 trusted expected IDs（receipt 自報 `exact_set` 可含 `FABRICATED-CASE` 仍 PASS）、strict 未要求 explicit approved raw root（`raw_root=None` 可利用 receipt 同目錄 raw 通過）、PA `approved_state_db`／`AES_APPROVED_ROOT` 都是 optional、沒有 OS ACL/ownership、`paases_bridge` 對 `__pycache__`／`.DS_Store` silent skip 且 exact-set profile 只硬編碼在程式。**部分實作，信任根與 exact-set 仍未閉合。**
   - **AC-67/75 CKRS handoff／tree pin**：CKRS 兩歷史紅 fixture 已修且有 106 passed；現行正式 CKRS 0.5.2 tree pin 的 `doctor --ckrs-root` 確實 `ok=true`／`VERIFIED_READBACK`。但 `strict_guard.py` 只是未接入 exporter 的兩個 Python helper；`collect_handoff` 的 `request_id`／`plan_id`／`task_*` 沒有與 `research_requests`、`plan_revisions`、task 對帳，`verify_handoff` 只驗自洽 digest，仍接受 `never-issued` request／`mismatch-mission`／不存在的 plan；歷史 baseline／candidate／remote b5a4a6a 三點對帳也未完全閉合。**部分實作。**
   - **AC-68/72 host raw／真 lanes／CI／dogfood**：host raw export、`AES_HOST_RAW_ROOT`、M2/M3/M4 gating、worktree helper 與候選 workflow 已有；但 `probe_host` 只比對 caller 傳入的工具字串、不是真宿主查詢；沒有真 native subagent／worktree/AC08 的實際 receipt 證據；CI 安裝 pytest 仍未 pin hash 且無 lockfile；T-G28 七類整合 dogfood 沒有 runner、fixtures、tests 或 evidence。**部分實作，且 dogfood／CI lock 是真實工程缺口；真宿主簽章另屬外部阻塞。**
3. **外部／Owner 阻塞不是實作缺口但也不能冒充完成**：宿主簽章 native plan、PA J5、license、獨立 NRTV/CEE 人評、SBB 外部工具 Active grant、remote required-check/ruleset。

**Q2：若「有」，為何本 SESSION 的實作、施工、升級沒有把 AES R2-P8 缺口完善修補？**

**不是單純「沒有做任何事」，而是治理範圍＋切片優先序＋驗證假綠＋把部分實作誤當已收斂的複合根因：**

1. **治理閘門**：AMBP r7 把 R2-P8 定義為 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`，且明確寫「runtime 未實作前仍 PLANNED」；Owner 授權 r7 本身也保留這個邊界，且 `test_ambp_r7_upgrade.py` 強制要求 AC-60..68、72、74、75 維持 `PLANNED`。在沒有另案 P8 promotion CR 前，不能把 AC 改 PASS_TESTED；可是這只限制「狀態升格」，**不禁止在 candidate 分支完成 runtime**，因此不能成為所有缺口未修補的理由。
2. **SESSION 只做了選定切片**：commit `af5f365` 只落同 DB 接縫／adaptive route／strict evidence／CKRS pin；`0fee2b3` 只落 host raw export／legal bundle members／compatible tree／AIKD disposition／P8 CI workflow；最後 `023d5b9` 只先修 CEE 退役 claim 寫入邊界，接著 `dd71b85` 是版本化 promotion，沒有再新增 OIRP／AIKD runtime、SBB 狀態機、RCA 整合、dogfood 或信任根。session 的 PLAN 只選「最小 additive 切片」，而 P8 有 12 個 RUNTIME AC；沒有逐項建立實作任務與負測。
3. **測試／證據把「有檔案／有文件」誤當「runtime 實作」**：`test_aes_r7_candidate.py` 只檢查 AIKD Markdown tokens；PA `test_plugins.py` 只檢查 8 個 skill 名稱；`test_ambp_r7_upgrade.py` 只檢查狀態紀律與 PLANNED。這些測試全綠，但不會執行 OIRP role admission、SBB 狀態轉移、RCA config、dogfood 或 strict root 缺省。`HOLD-RESOLUTION.md` 把「RCA full workflow」標成 `LOCAL_STRUCTURAL_IMPLEMENTED`，實際只有 CKRS C08 provider 與 PA skill，沒有 `rca_investigator`；`CONSTRUCTION-REPORT.md` 則還誠實寫 `references/candidate scaffolding only`。這是**證據分級過寬**。
4. **上層藍圖與現行 AMBP 的「optional/reference」定位使得 P8 被排在 promotion 之後**：三藍圖將 OIRP／AIKD／CEE／SBB／RCA 設計為可選 sibling skills／reference packs，且不新增第四 plugin/runtime/scheduler；在有限 SESSION 內先確保 P0–P7、安裝、readback、0.6.0/0.6.1 release 與 CEE 最小修補，P8 runtime 自然被延後。這是**優先序選擇**，不是外部能力不足。
5. **最後一輪 promotion 邊界**：Owner r9 授權是「把已測試候選升格＋發布」，r9 也明示 R2-P8 未實作 runtime 仍 PLANNED；因此 promotion commit 只同步 CKRS 0.5.2 pin、版本與證據，沒有擴張到 P8 完成。這解釋為何升級沒有順手補完，但不應把「PLANNED」寫成「只剩外部 HOLD」。

## 定位（positioning）

以 **AMBP r7 的版本契約**來看，AES 0.6.1 是「已授權 package release；R2-P8 仍 optional／candidate PLANNED」。因此：

- **不是 release regression**：AES 0.6.1 沒有宣稱完成 R2-P8；README、AGENTS、HANDOFF、CLOSEOUT 與 `amBp-r7-self-check-report.md` 都明示 P8 runtime 仍 PLANNED。
- **是 roadmap／candidate implementation gap**：若以「R2-P8 12 個 RUNTIME AC 應被實作並驗收」為目標，缺口真實存在，且不是所有缺口都可用「外部簽章」解釋。
- **是狀態不一致**：AC-60 與部分 AC-63／AC-67／AC-68 已有可執行子切片與綠測，但仍一律記為 PLANNED；這不是假 PASS，但讓「已有實作」與「完全未做」在文件上無法分辨，應在另案 CR 中把它們拆成「已實作候選／待 Owner 升格」與「真正未實作」。

## 主要發現（findings / functions / root_cause / recommendation / counterevidence）

### 1. 逐 AC 交叉比對表

| AC | 實際功能盤點 | 判定 | 關鍵證據 |
|---|---|---|---|
| AC-60／REQ-038 | RoundGuard 沿用 goal_bindings；plan_registry 補寫 NULL binding；activation 單一權威 `AES_ACTIVATION_RECEIPT_V2` | **已實作＋本地測試；狀態仍 PLANNED** | `file:aes-test-control-seams.py:36-118`、`file:aes-round-guard.py:235-283`、`file:aes-plan-registry.py:150-168`、`file:amBp-acceptance-cases.tsv:61` |
| AC-61／REQ-039 | 只有 `owner-intent-reconstruct/SKILL.md`；compiler 缺 role 默認 explicit，沒有 role admission／反向閉合 | **部分實作；runtime 真正缺口** | `file:pa-skill-owner-intent-reconstruct.md:6-16`、`file:pa-compiler.py:11-21`、`file:amBp-acceptance-cases.tsv:62` |
| AC-62／REQ-040 | AIKD 只有 Markdown reference pack／disposition；無 runtime、corpus、門檻狀態機、NRTV | **reference 已交付；runtime 未實作** | `file:ckrs-aikd.md:1-23`、`file:ckrs-aikd-disposition.md:1-7`、`file:amBp-acceptance-cases.tsv:63` |
| AC-63／REQ-041 | CEE 退役欄位／scope fail-closed 已修且 33 passed；CKRS evidence-verify 三軸 baseline 已存在，但 0.5.2 無 P8 加嚴新增；AES bridge 只做結構布林 | **部分實作；CEE 子切片完成、整合加嚴未閉合** | `file:aes-cee.py:109-125`、`file:aes-test-cee.py:520-567`、`file:ckrs-evidence-module.py:305-517`、`file:amBp-acceptance-cases.tsv:64` |
| AC-64／REQ-042 | 只有 `fde-sbb/SKILL.md`；無 SBB runtime/CLI/狀態機/per-tool qualification | **只有 skill/reference；真正未實作** | `file:pa-skill-fde-sbb.md:6-18`、`file:amBp-acceptance-cases.tsv:65` |
| AC-65／REQ-043 | CKRS C08 `rca-investigate`／`rca-verify-fix` 可執行且 14 passed；PA 只有 skill，無 rca_investigator.toml／PA R0–R3 八責任 handoff | **部分實作；PA 整合缺口** | `file:ckrs-technical-investigation-module.py:188-251`、`file:pa-skill-fde-rca.md:6-20`、`file:amBp-acceptance-cases.tsv:66` |
| AC-66／AC-74 | 每 phase AES verify-grant、lease/fencing、strict raw hash、bundle legal member 已實作；缺 trusted expected IDs、explicit strict raw root、mandatory approved root/DB、ACL，bundle 掃描跳過 cache | **部分實作；信任根／exact-set 真正缺口** | `file:aes-paases-evidence.py:44-87`、`file:aes-paases-bridge.py:13-108`、`file:pa-gate.py:36-104`、`file:aes-test-strict-evidence.py:22-59`、`file:aes-test-pa-integration.py:113-166`、`file:amBp-acceptance-cases.tsv:67,75` |
| AC-67／AC-75 | CKRS 兩紅 fixture 已修、106 passed；doctor 正式 pin 0.5.2 `VERIFIED_READBACK`；但 strict_guard 未接入、handoff 未強制 request/task/plan binding、歷史三樹未完全對帳 | **部分實作** | `file:ckrs-strict-guard.py:1-55`、`file:aes-research-adapter.py:165-273`、`file:ckrs-handoff-module.py:221-254`、`file:amBp-acceptance-cases.tsv:68,76` |
| AC-68／AC-72 | host raw export／M2-M4 gating／worktree helper／P8 workflow 已有；probe 只是 caller list、無真 AC08/宿主 receipt、CI pip 未 hash-pin、T-G28 dogfood 無 runner/fixtures/tests | **部分實作；真宿主外部阻塞＋dogfood/CI 真正缺口** | `file:aes-host-adapter.py:114-215`、`file:aes-test-host-native-m2.py:35-89`、`file:aes-test-vnext-parallel.py:50-97`、`file:amBp-acceptance-cases.tsv:69,73` |

### 2. 真正未實作／部分實作的直接重現

- **OIRP role admission 反向證明**：對無 role 的 turn 呼叫 `compiler.discover`，實際得到 `role="explicit"`，與 `owner-intent-reconstruct` 要求的「缺 role 一律 missing／拒 formal admission」相反（`file:pa-compiler.py:21`；`file:pa-skill-owner-intent-reconstruct.md:15-16`；Main probe `probe-results.json`）。
- **strict assure root 反向證明**：對放在 receipt 同目錄的 raw 傳 `raw_root=None, strict=True, expected_subject_digest=...`，實際回 `{"ok": true, "strict": true}`；證明 strict 沒有要求 explicit trusted raw root（`file:aes-paases-evidence.py:44-87`）。
- **handoff 綁定反向證明**：以 `request_id="never-issued"`、`mission_id="mismatch-mission"`、`plan_id="no-such-plan"`、`plan_revision=99`、無 task 欄位呼叫 `collect_handoff`／`verify_handoff`，實際接受 self-consistent handoff；`verify_handoff` 只驗 kind／digest／host false／semantic status，未對帳 request/task（`file:aes-research-adapter.py:165-273`；`file:ckrs-handoff-module.py:221-254`）。
- **CEE 反向已關閉**：`Study.preregister` 帶 `synergy` 被 `CeeError: record.synergy is a retired comparative claim field` 拒絕；代表 0.6.1 真的補上了這一子切片（`file:aes-cee.py:109-125`；probe 程式 `file:aes-test-cee.py:520-567`）。
- **不存在的 executable 區塊**：工作區無 `rca_investigator.toml`、無 `pa_ases/sbb.py`、`pa_ases/rca.py`、`pa_ases/oirp.py`、`aes/aikd.py`；`src/pa_ases`、`src/aes`、`ckrs/scripts` 搜尋 `fde-sbb`／`Named→Selected`／`Qualified`／`rca_investigator`／`OIRP-ATOMS`／`AIKD-COVERAGE`／`NRTV` 全 0 命中。CKRS capabilities 清單也沒有 AIKD／OIRP／SBB 專用 runtime command。

### 3. 根因樹（root_cause）

| 根因 | 類型 | 證據 | 影響 |
|---|---|---|---|
| RC-01 政策把 P8 runtime 保持 PLANNED，要求另案 CR | 治理／狀態分離 | `file:aes-agents.md:19,84`、`file:amBp-r7-self-check-report.md:3,24`、`file:aes-test-ambp-r7.py:100-102` | 阻止狀態偷升，但不等於禁止實作；造成「只做候選切片、不完成 runtime」的誘因 |
| RC-02 SESSION scope 只做選定 additive 切片 | 規劃／優先序 | commit `af5f365`／`0fee2b3`／`023d5b9`／`dd71b85` 的 diff；`file:aes-handoff.md:43` | P8 多數 runtime 無 T39–T50 實作節點，last turn 只在 CEE 子切片與 promotion |
| RC-03 測試只驗文件存在／狀態／helper，不驗 AC 端到端行為 | 驗證設計 | `file:pa-skill-fde-sbb.md:6-18`、`file:aes-test-ambp-r7.py:39-73,100-102`、`test_aes_r7_candidate.py` 只驗 Markdown token；PA 測試只驗 8 skill 名稱 | 全量綠燈（AES 160／PA 675／CKRS 106）製造「已收斂」錯覺 |
| RC-04 HOLD-RESOLUTION 將局部 provider 標為完整 workflow | 證據分級／報告過寬 | `HOLD-RESOLUTION.md:16` 將 RCA full workflow 標 `LOCAL_STRUCTURAL_IMPLEMENTED`；實際只有 C08 + skill、無 agent config | 使後續 session 以為只剩外部 HOLD，漏掉 PA runtime 與 OIRP/AIKD/SBB 缺口 |
| RC-05 外部阻塞與內部實作缺口混在一起 | 根因分類 | `file:amBp-acceptance-cases.tsv:61-76` 全部 PLANNED；README 也統稱 runtime 未實作 PLANNED | 掩蓋「哪些已做、哪些部分做、哪些真沒做」，不能正確排程 |
| RC-06 架構要求不新增第四 runtime/scheduler，P8 以 reference/skill 候選承接 | 架構限制／範圍膨脹 | `file:amBp-sources.json:287,299-327`；PA 僅 8 skill，無新 runtime 模組 | 有 reference 不等於有 executable runtime；若未明確拆出最小 runtime 介面，實作被延後 |

### 4. 交叉比對與反證（counterevidence）

- **反證「R2-P8 全部未實作」**：AC-60 的 49 個 AES／PA／CKRS targeted tests 全綠（`pytest/aes-p8-targeted.txt`；`file:aes-test-control-seams.py:36-118`），CEE 33 passed，CKRS C08 14 passed，`doctor` 0.5.2 tree `VERIFIED_READBACK`；所以不能說 P8 完全沒進展。
- **反證「本 SESSION 完全忽略 P8」**：`af5f365`／`0fee2b3` 確實新增同 DB seam、adaptive route、host raw export、M2/M3 gating、AIKD disposition、strict_guard helper、CI candidate workflow；`HOLD-RESOLUTION.md` 也有部分切片收據。根因是**切片覆蓋不完整＋證據分級過寬**，不是零工作。
- **反證「所有剩餘都是外部 HOLD」**：OIRP missing role 默認 explicit、strict evidence 缺 trusted expected IDs／explicit root、handoff 未綁 request/task、SBB 無狀態機、AIKD 無 runtime、dogfood 無 runner，均由本輪唯讀 probe／檔案盤點直接重現，屬本地可施工工程缺口。這句話與 `CONSTRUCTION-REPORT.md:46` 的「references/candidate scaffolding only」一致，但與 `HOLD-RESOLUTION.md` 的最終標籤有張力，需以本報告的 executable 證據為準。
- **反證「測試綠就等於 AC 完成」**：`test_r7_sources_and_acceptance` 與 `test_r7_anti_downgrade_and_status_discipline` 明確要求 P8 AC 保持 PLANNED（`file:aes-test-ambp-r7.py:60-65,100-102`）；PA plugin 測試只驗 ZIP skill 名稱；這些測試只能證明「沒有偷升狀態」，不能證明 runtime 功能。

### 5. 建議（recommendation）：以既有 AES thin control plane 切五個 P8 candidate 切片，不新增第四 runtime

1. **P8-A（OIRP admission，最高優先）**：修正 `compiler.discover` role 缺失默認 explicit；新增 `owner_role` 必填／missing 拒、AI 建議不可升格、source→atom→body→REQ→case 反向閉合與 `OIRP-ATOMS.jsonl`／`OIRP-COVERAGE.json` neg/pos 測試。這是最小且可直接把 AC-61 從「reference」推進入 runtime 的切片。
2. **P8-B（strict gate／evidence 信任根）**：`validate_assure_receipt(strict=True)` 新增 `expected_exact_ids` 參數與比對；strict 必須 explicit raw_root（拒絕隱式 receipt 同目錄 fallback）；PA `AesGrantGate` 未設 approved root/DB 時 fail-closed；`paases_bridge` 明確 profile version／trusted member allowlist，不再 silent skip；補負測（fabricated case、unapproved root、missing raw、duplicate ledger）。
3. **P8-C（CKRS handoff binding）**：`collect_handoff` 強制查 `research_requests`／`plan_revisions` 與 task/brief/scope hash；`strict_guard` 正式接入 exporter `cmd_aes_handoff`；修先 resolve 再 symlink 檢查；補 foreign request/task/plan 與 tree pin 對帳；分離 baseline／candidate／remote 三個 pin。
4. **P8-D（SBB／RCA／AIKD 的最小 executable contracts）**：若 Owner 要 runtime，則新增純標準庫狀態／決策 artifact 與 CLI 薄介面（SBB Named→Selected→Qualified→Active、per-tool grant/pin/license/smoke/exit；PA `rca_investigator.toml` + R0–R3／八責任 handoff；AIKD non-domain corpus、partial preview、NRTV 僅外部簽章）；不得新增 plugin/runtime/scheduler，只接現有 PA/CKRS/AES 控制面。若 Owner 不要 runtime，則把 AC-61/62/64/65 明確降為 reference/skill contract，而不是留在含糊 PLANNED。
5. **P8-E（dogfood／CI lock）**：補 T-G28 七類 dogfood runner/fixtures/≤3 rounds／2 strategies／fresh review；workflow 安裝依賴改為 hash-pinned requirements lock；真 host-attested native plan 與 AC08 仍需宿主簽章／真 child receipt，保持外部 HOLD，不以 caller fixture 代替。
6. **治理關閉順序**：先以 candidate branch 完成各切片與 exact negative tests → AES/PA/CKRS 完整回歸 → 獨立 fresh review → 另案 Owner CR 更新 `AMBP/sources.json`、四 PACK、OpenSpec、acceptance 具體 AC（不要把未做項批次升格）→ 版本化 promotion。在此之前維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、`LICENSE-PENDING` 與 `PLANNED` 誠實標記。

## 證據（evidence）

- 狀態與驗收：`file:amBp-acceptance-cases.tsv:61-76`、`file:amBp-sources.json:290-330,1486-1571`、`file:amBp-r7-self-check-report.md:3,24`、`file:aes-readme.md:127,144`、`file:aes-agents.md:19,84`、`file:aes-handoff.md:43`、`file:aes-closeout.md:37`。
- 測試與狀態紀律：`file:aes-test-ambp-r7.py:39-73,100-102`、`file:aes-test-control-seams.py:36-118`、`file:aes-test-strict-evidence.py:22-59`、`file:aes-test-host-native-m2.py:35-89`、`file:aes-test-vnext-parallel.py:50-97`、`file:aes-test-pa-integration.py:113-166`、`file:aes-test-cee.py:520-567`。
- 實作落點：`file:aes-round-guard.py:235-283`、`file:aes-plan-registry.py:150-195`、`file:aes-host-adapter.py:114-215`、`file:aes-paases-evidence.py:44-87`、`file:aes-paases-bridge.py:13-108`、`file:aes-research-adapter.py:165-273`、`file:aes-cee.py:109-125`、`file:pa-gate.py:36-104`。
- P8 候選 references：`file:pa-skill-owner-intent-reconstruct.md:6-16`、`file:pa-skill-fde-sbb.md:6-18`、`file:pa-skill-fde-rca.md:6-20`、`file:ckrs-aikd.md:1-23`、`file:ckrs-aikd-disposition.md:1-7`、`file:ckrs-strict-guard.py:1-55`、`file:ckrs-technical-investigation-module.py:188-251`、`file:ckrs-evidence-module.py:305-517`。
- 重現 probe（本地唯讀）：`probe-results.json`（OIRP role 缺省、strict root fallback、handoff self-consistency、CEE reject）；`inventory-probe.txt`（無 SBB/RCA/AIKD/OIRP executable files／0 hits）；`pytest/aes-p8-targeted.txt`（49 passed）；`pytest/pa-p8-targeted.txt`（54 passed, 1 skipped）；`pytest/ckrs-p8-targeted.txt`（14 passed）。
- `evidence-verify`：3 條 material claims（AC-61 PLANNED 狀態、compiler role 缺省、AC-64 SBB 仍 PLANNED）均 `VERIFIED`、challenge `NOT_TRIGGERED`（未觸發）；整體 `research_status=BLOCKED` 僅因 memory/web tri-source channels `NOT_CONFIGURED`，不是 claim 失敗（`evidence-result.json`）。
- 版本事實：`file:aes-release-v061.md:1-10`；本輪 AES main `dd71b85`、CKRS main `cc6cb2c`、PA main `b891ff4`。

## 限制（limitations）

- 本報告是本地唯讀 RCA／交叉比對，不修改任何產品碼、tag、release 或規則；所有結論為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`，不是宿主簽章或正式 qualification。
- 沒有進行外部獨立 NRTV／CEE 人評、真宿主簽章 API、遠端 required-check 套用；真 host-attested native plan、PA J5、license、外部工具 Active grant 維持外部 HOLD。
- 部分 AC 的「已實作」僅代表程式與 targeted 測試存在，尚未經另案 Owner CR 升格；本報告不是 promotion 宣告。
- CKRS evidence-verify 的既有三軸是 v0.5.0 baseline 已有，不能記成 0.5.2 新增 P8 加嚴；本報告只把 CEE 0.6.1 子切片列為新增完成。
