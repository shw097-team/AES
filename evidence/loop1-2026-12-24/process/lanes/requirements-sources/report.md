# L1 requirements-sources 審查報告

## 1. 結論摘要

- **Verdict：FAIL / HOLD（來源與追蹤治理尚不可宣告閉合）**
- **Confirmed P0 blocking：3**
- **P1：4**
- **Advisory：2**
- **Confirmed non-blocking：5 類**

本報告只讀取 `AES/`、兩個 child repo 與 workspace `research/` 的既有內容；所有新產物只寫入本 lane。唯讀命令執行後 `AES`、`AES-CKRS`、`AES-PA-ASES` 的 `git status --short` 均為空。

### 已確認的正面事實

1. **高階 Owner 權責可相容，並非邏輯上必然矛盾**：Owner 是最終授權者；Main 是 Mission/state 的唯一 canonical writer；CKRS、Blueprint Compiler、FDE Stack 是受委派的內鏈實作 owner，不是第二 Owner 或第二 planner。見 `AES/AMBP/MASTER-BLUEPRINT.md:55-64`、`research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md:41-43`。
2. **六個曾被指為誤置的領域能力，現行 HEAD 已改為 AES thin adapter**：`sbb_v1.py`、`compiler_v1.py`、`knowledge_v1.py` 等 AES 檔僅動態委派 child runtime。例：`AES/src/aes/sbb_v1.py:11-14`、`AES/src/aes/knowledge_v1.py:9-14`、`AES/src/aes/child_runtime.py:1-6`。實際 canonical 實作存在於 `AES-PA-ASES/src/pa_ases/sbb_v1.py:138`、`AES-PA-ASES/src/pa_ases/compiler_v1.py:50`、`AES-PA-ASES/src/pa_ases/delivery_v1.py:115`、`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:307`。
3. **目前版本 binding 與 manifest 的新鲜唯讀核對通過**：`aes doctor` 回 `ok=true`，CKRS live binding 為 `0.7.0` / tree `0b37a6ee…`；`verify-manifest` 回 `ok=true`、1336 files verified、missing/unlisted/hash_mismatch 全空。原始輸出見 `raw/doctor.txt`、`raw/verify-manifest.txt`。
4. **v1 可唯讀重跑的測試全綠**：排除唯一會寫 tracked `evidence/v1/audits` 的 `test_req_130_positive` 後，`v1/tests` 為 **57 passed, 1 deselected**，exit 0。見 `raw/pytest-v1-excluding-tracked-writer.txt`。
5. **既有 full-scope 收據存在**：`AES/evidence/r14/full-scope/run-summary.json` 記載 51 cases、failed=[]、subject `7c9d74d5…`；`fsar-review.json` 記載 `verdict=ACCEPT`。這證明有既有本地證據，不消除下列 canonical trace 與治理矛盾。

---

## 2. 來源對齊矩陣

| 來源層 | Owner 要求摘要 | 對齊結果 |
|---|---|---|
| 原始 Owner 意圖（`research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/research-report.md:25-48`） | 單一非工程 Owner；Native-first；薄控制面；雙核心三 plugin；三成果 RRR→ABAR→FSAR；不得新增第四 runtime/第二 planner/第二 canonical writer；證據不得冒充宿主證明 | 方向一致；但 canonical AMBP 的 executable ownership/write scope 仍未閉合（F4/F6） |
| 雙核心與專項藍圖（`source/AES v1.0.0 全棧全域面微重構升級/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:184-202,224-260`；各 child 微重構藍圖） | 一份 SBB decision 雙消費；OIRP/Compiler 在 PA-ASES；Knowledge/AIKD 在 CKRS；RCA/Execute/Assure/Deliver 在 FDE；RRR/ABAR/FSAR 共用 reviewer 能力但分層；PLANNED/候選不得冒充完成 | 程式落點已委派；但 canonical CR closure、acceptance 與 mirror 未同步（F1/F2/F3） |
| AMBP r14 root（`AES/AMBP/MASTER-BLUEPRINT.md:3-13,30-38,52-64,82-118,197-204`） | 130 REQ/208 DAG/228 AC/78 named workstreams+11 gates；全量不縮水；20 CR closed；唯一 Main writer；內鏈 owner 分權 | 本體宣告完整，但 root 自己的 `sources.json`/blueprint 與 `acceptance/cases.tsv` 相衝（F1）；DAG scope 與 owner 說法相衝（F4/F6） |
| 施工紀錄（`research/aes-v1.0.0-fullstack-construction-2026-12-23/GOAL.md`、`PLAN.md`、`TASKS.md`） | 以 r14 全量施工，Main 唯一寫入，child-first，不留 runtime 缺口 | 後續 commit `a02ddca` 已修正六個領域模組落點；但 AMBP closure/mirror/源規格未一起收斂 |
| v1.0.0 release RCA（`research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md:5-9,13-43,63-64`） | 明確區分 Owner 授權、Main writer、child canonical implementation；要求以 additive 治理收斂 CR closure、mirror、write_scope | 本報告獨立重現 F1/F2/F3/F5 的證據；RCA 已自認這些是未收斂規格缺陷 |
| Owner 最新明確命令（`AES/AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md:8,15`） | 不可留下候選、未實作能力、PLANNED、runtime 缺口、HOLD；外部 J5/宿主簽章等可選非阻斷 | canonical root `sources.json`/blueprint 仍有 51 個 `planned:`；active DAG/OpenSpec 仍有 `PLANNED`（F1/F5） |

---

## 3. 反向追蹤摘要（REQ → DAG/workstream → AC → test → evidence）

### 3.1 結構分母（實讀）

- `AES/AMBP/sources.json`：`requirements=130`、`dag=208`、`acceptance_cases=228`、`requirement_traceability=130`（本次直接 parse）。
- 24 個 v1 active REQ：`REQ-AES-107..130`；v1 新增 51 AC：`AC-AES-178..228`。
- 每一 v1 REQ 在 `sources.json` 有正/反 2 AC；`AC-AES-224..226` 屬 REQ-130，`AC-AES-227` 屬 REQ-124，`AC-AES-228` 屬 REQ-129。
- 對應的 51 個 v1 AC 測試節點位於 `AES/v1/tests/`；執行 `test_req_130_positive` 以外之 v1 測試得到 57 passed（有些檔含多個測試函式）。
- 20 條 CR 列於 `AES/AMBP/governance/CR-REGISTER.tsv:2-21`；root 全部標為 `CLOSED_V1_LOCAL_TESTED`。

### 3.2 對應品質

| 項目 | 結果 | 判定 |
|---|---|---|
| REQ ↔ AC ↔ exact pytest node | v1 24 REQ/51 AC 測試節點存在並可執行（57 pass） | 基本成立；但 canonical 來源檔仍寫 `planned:`（F1） |
| REQ ↔ implementation | 六個領域模組已轉 child canonical runtime，AES 僅 adapter | 已修正；CR closure 卻仍只指 AES adapter（F3） |
| DAG ↔ write_scope | v1 T138–T208 的 `write_scope` 沒有 `v1/tests`；E01–E12 又同時開放 `src/aes`、兩 child、`tests` | 治理投影不完整（F4） |
| workstream ↔ test/evidence | `WORKSTREAMS.tsv` 只有 id/family/task/depends/wave/required_reqs/expected；沒有 workstream 級 status、test node 或收據欄 | 78 named workstreams 無法由 canonical 表逐一反向證明；多數 REQ 以 broad many-to-many 連到幾乎全部 workstream（F7） |
| CR ↔ closure evidence | root 20/20 closed，但 6 條 child-domain CR 的 closure evidence 未指向移動後的 child canonical 檔/child 測試 | provenance/owner 追蹤錯誤（F3） |
| AMBP root ↔ r14 mirror | `sources.json`/`dag.tsv`/`WORKSTREAMS.tsv` 相同，但 README、acceptance、CR、implementation-entry 狀態相反 | 不可同時作為 active release truth（F2） |

---

## 4. Findings — P0 blocking（3）

### P0-F1 — Canonical `sources.json`/blueprint 仍把全部 51 個 v1 AC 寫成 `planned:`，與 root `acceptance/cases.tsv` 的 `PASS_TESTED` 相衝

- **Severity**：P0 blocking
- **Locators**
  - `AES/AMBP/MASTER-BLUEPRINT.md:3-4`：`sources.json`/OpenSpec 是 canonical behavior spec，且宣稱 v1 已落地。
  - `AES/AMBP/blueprint/04-implementation-verification.md:402,448-452`：v1 AC 的 verification 仍為 `planned:v1/tests/...`。
  - `AES/AMBP/sources.json` JSON pointer `/acceptance_cases/177..227/verification`：51/51 prefix 為 `planned:`（本次 parse 的 Counter：`planned: 51`）。
  - `AES/AMBP/acceptance/cases.tsv:179-229`：同一 51 條 AC 全部 `PASS_TESTED`。
  - `AES/AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md:8`：Owner 明示不可留下 PLANNED/候選/runtime 缺口。
- **影響 REQ/AC**：`REQ-AES-107..130` 全部 24 條；`AC-AES-178..228` 全部 51 條。
- **問題**：canonical source 的 verification 欄位仍宣告 planned，而 acceptance register 宣告 PASS_TESTED；雙向 trace 不能同時為真。這也讓 `bundle/packs` 的 v1 投影與執行後 acceptance 不一致，不能以「文件更新延遲」帶過，因為 `sources.json` 是行為規格本體。
- **重現/核對命令**
  ```powershell
  $env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
  @'
  import collections,json,pathlib
  d=json.loads(pathlib.Path('AES/AMBP/sources.json').read_text(encoding='utf-8'))
  print(collections.Counter(str(x.get('verification','')).split(':',1)[0] for x in d['acceptance_cases']))
  '@ | python -B -
  rg -n 'AC-AES-22[4-8]' AES/AMBP/blueprint/04-implementation-verification.md AES/AMBP/acceptance/cases.tsv
  ```
  （PowerShell here-string 可直接執行；本次實際結果見 §1 與 `raw/pytest-v1-excluding-tracked-writer.txt` 之同一工作樹。）
- **建議 canonical 修補位置（不得由本 lane 修改）**：`AES/AMBP/sources.json` 的 `acceptance_cases[177..227].verification`、`AES/AMBP/blueprint/04-implementation-verification.md`、重建 `bundle/packs/04` 與 bundle digest；先由 canonical compiler 重編，再重生 acceptance/trace 與 evidence。

### P0-F2 — AMBP root 與 `AMBP/r14/` mirror 對同一 v1 狀態給出相反 canonical 宣告

- **Severity**：P0 blocking
- **Locators**
  - `AES/AMBP/README.md:4`：root 稱 v1.0.0 已依 r14 全量實作/測試、CR 01..20 `CLOSED_V1_LOCAL_TESTED`。
  - `AES/AMBP/r14/README.md:4`：mirror 稱 runtime v1.0.0 與 Release 尚未實作、P0 CR 尚未關閉。
  - `AES/AMBP/acceptance/cases.tsv:179-229`：51 v1 AC `PASS_TESTED`。
  - `AES/AMBP/r14/acceptance/cases.tsv:179-229`：同 51 AC `status=PLANNED_V1`、`verification=planned:...`（Counter：51）。
  - `AES/AMBP/governance/CR-REGISTER.tsv:1-21`：11 欄，20 條 `CLOSED_V1_LOCAL_TESTED`。
  - `AES/AMBP/r14/governance/CR-REGISTER.tsv:1-21`：只有 8 欄，20 條 `ADDRESSED_BY_V1_SCOPE; MUST_CLOSE_BEFORE_GATE`，沒有 closure evidence/owner decision。
  - `AES/AMBP/IMPLEMENTATION-ENTRY.md:4-10` vs `AES/AMBP/r14/IMPLEMENTATION-ENTRY.md:4-10`：root 宣告 CR 20/20 closed；mirror 宣告「尚未實作」且 20 CR 未關。
  - 已存在的 RCA/Review 也自證此矛盾：`research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md:39,63`、`AES/evidence/v1/review/review.json` `/advisory_findings/4`（AF-05）。
- **影響 REQ/AC**：`REQ-AES-107,110..113,124,126,129,130`；`AC-AES-178..228`（尤其 mirror 上 51 條 PLANNED_V1）。
- **問題**：`AMBP/r14/` 不是標示為不可讀的封存歷史，而是 active AMBP 交付路徑中的 r14 mirror；它與 root 同樣攜帶 canonical `sources.json`/`dag.tsv`，但對實作與 CR 狀態給相反答案。OWNER 規則要求唯一 SSOT；在 mirror 未封存/未以 additive 治理明確標示 non-authoritative 前，任何讀到 mirror 的 reviewer/lane 都可合法得出 HOLD/未實作結論。
- **重現/核對命令**
  ```powershell
  git diff --no-index -- AES/AMBP/README.md AES/AMBP/r14/README.md
  git diff --no-index -- AES/AMBP/acceptance/cases.tsv AES/AMBP/r14/acceptance/cases.tsv
  git diff --no-index -- AES/AMBP/governance/CR-REGISTER.tsv AES/AMBP/r14/governance/CR-REGISTER.tsv
  ```
- **建議 canonical 修補位置**：以 additive governance 明確處理 `AMBP/r14/`——若它只是 baseline snapshot，移到帶 `HISTORICAL_READ_ONLY`/不可作 active SSOT 的封存位置，或由 canonical builder 重建 mirror 並同步 root；不要手改歷史 bytes。追加 CR/crosswalk 記錄 root 與 mirror 的唯一權威方向。

### P0-F3 — CR closure/provenance 仍指向 AES adapters，未記錄已移轉的 child canonical owner 與 child evidence

- **Severity**：P0 blocking
- **Locators**
  - `AES/AMBP/governance/CR-REGISTER.tsv:8-12,16`：`CR-V1-07`→`src/aes/sbb_v1.py`；`CR-V1-08`→`src/aes/compiler_v1.py`；`CR-V1-09`→`src/aes/trust_anchors.py`；`CR-V1-10/11`→`src/aes/knowledge_v1.py`；`CR-V1-15`→`src/aes/delivery_v1.py`。
  - `AES/src/aes/sbb_v1.py:11-14`、`AES/src/aes/compiler_v1.py:11-14`、`AES/src/aes/knowledge_v1.py:9-14`、`AES/src/aes/delivery_v1.py:11-14`：這些檔案都是 thin adapter，實際 `_impl` 由 `child_runtime.py` 載入；見 `AES/src/aes/child_runtime.py:1-6`。
  - 實際 canonical child 實作：`AES-PA-ASES/src/pa_ases/sbb_v1.py:138`、`AES-PA-ASES/src/pa_ases/compiler_v1.py:50`、`AES-PA-ASES/src/pa_ases/delivery_v1.py:115`、`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py:307`。
  - `AES/evidence/v1/cr-closure/CR-CLOSURE.json` `/crs/CR-V1-07..15/closure_evidence` 仍複製同一組 AES 路徑，沒有 child path/test/receipt。
- **影響 REQ/AC**：`REQ-AES-110,111,112,118,128,129`；相關 `AC-AES-184..191,196..201,220..223` 及所有引用 CR closure 的 final audit 宣稱。
- **問題**：程式落點已委派，但 closure evidence 仍以 AES adapter 作為 canonical 實作證明，並漏列 child repo 的 commit/tag、child tests、child receipt。這直接違反「子能力 canonical owner 在 CKRS/PA-ASES；AES 只留 adapter/control plane」及 `REQ-AES-129` 的最終溯源要求。它會讓 audit 在錯的 repo 上驗 closure，且無法證明 child 版本真的承載對應能力。
- **重現/核對命令**
  ```powershell
  rg -n 'CR-V1-(07|08|09|10|11|15)' AES/AMBP/governance/CR-REGISTER.tsv
  Get-Content -LiteralPath AES/src/aes/sbb_v1.py -TotalCount 14
  rg -n '^def (validate|compile|install|validate_decision)' AES-PA-ASES/src/pa_ases/sbb_v1.py AES-PA-ASES/src/pa_ases/compiler_v1.py AES-PA-ASES/src/pa_ases/delivery_v1.py
  ```
- **建議 canonical 修補位置**：以 additive CR/新版 closure receipt 補充 child canonical path、child commit/tag、child test node、child pytest/raw sha；AES adapter 只列為 integration entrypoint。同步更新 `CR-REGISTER.tsv`、`CR-CLOSURE.json`、`evidence/v1/audits/*` 的 provenance 與對應 `REQ-AES-111/112/118/128/129`。

---

## 5. Findings — P1（4）

### P1-F4 — v1 DAG 沒有任何 task 的 `write_scope` 包含 `v1/tests`；同時 E01–E12 scope 過寬，足以繞過內鏈 owner 邊界

- **Severity**：P1
- **Locators**
  - `AES/AMBP/dag.tsv:139-150`：T138–T149（E01–E12）scope 均為 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release`，沒有 `v1/tests`。
  - `AES/AMBP/dag.tsv:151-198`：K/BC/FDE/CORE tasks scope 亦未授權 `v1/tests`；CORE T186–T197 僅列特定 `src/aes` 檔/agents。
  - `AES/AMBP/dag.tsv:199-209`：G00–FINAL scope 只有 `checks; evidence/v1; delivery`。
  - `AES/AMBP/acceptance/cases.tsv:179-229`：51 條 v1 AC 的 exact nodes 全部落在 `v1/tests/`。
- **影響 REQ/AC**：`REQ-AES-108,117,126,130`；`AC-AES-178..228`（測試實際位置）。
- **問題**：AES thin control plane + Main 唯一 writer 的規則要求任何寫入都有互斥 write scope；但所有被實作/執行的 v1 tests 位於 canonical AMBP 未授權的 `v1/tests`。此外 E01–E12 一次開放 `src/aes` + 兩 child repo，讓同一個 task 可以在 AES 重造 child 功能，正是 RCA F1 所指的書面繞道。
- **重現/核對命令**
  ```powershell
  rg -n 'v1/tests' AES/AMBP/dag.tsv
  Get-Content -LiteralPath AES/AMBP/dag.tsv | Select-Object -Skip 138 -First 12
  ```
- **建議 canonical 修補位置**：在 `AES/AMBP/dag.tsv`/`sources.json`/`bundle/dag.tsv` 對 K/BC/FDE/CORE/E 追加精確 write scope（含 `v1/tests`、`v1/tests/<specific>`、`AES/AMBP/acceptance` 或 `AES/src/aes` adapter 路徑）；E01–E12 不得同時授予 `src/aes` 與 child implementation 目錄，除非另有「adapter only」限制與負向檢查。

### P1-F5 — Active DAG/OpenSpec 仍殘留 `PLANNED` 與未勾選 checklist，與 root PASS 狀態不一致

- **Severity**：P1
- **Locators**
  - `AES/AMBP/dag.tsv:38-39`：T37/T38 `expected` 仍分別寫 `PLANNED（R2-P7-PG/REQ-035）`、`PLANNED（R2-P8/REQ-036）`。
  - `AES/AMBP/openspec/changes/build-aes/tasks.md:39-40`：同 T37/T38 仍 `PLANNED`。
  - `AES/AMBP/openspec/changes/build-aes/tasks.md:125-210`：v1 tasks 全為 `[ ]`；全檔 208 個 checkbox 全未勾（本次統計 208 unchecked / 0 checked）。
  - `AES/AMBP/TRACEABILITY.tsv:36-37`：REQ-035/036 仍由 T37/T38 等 trace。
  - `AES/AMBP/acceptance/cases.tsv:47-48,58-59`：REQ-035/036 的 AC 已 `PASS_TESTED`。
  - `AES/AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md:8`：Owner 禁止殘留 `PLANNED`。
- **問題**：即使 T37/T38 是 inherited，它們仍位於 active 208-DAG 與 canonical OpenSpec tasks；同一 REQ 的 acceptance 已 PASS，DAG/OpenSpec 卻仍說 PLANNED；全部 v1 tasks 也未反映已驗證狀態。對 downstream compiler/agent 而言，這是兩個互相矛盾的 canonical 清單。
- **重現/核對命令**
  ```powershell
  rg -n 'PLANNED' AES/AMBP/dag.tsv AES/AMBP/openspec/changes/build-aes/tasks.md
  rg -n '^REQ-AES-0(35|36)' AES/AMBP/TRACEABILITY.tsv AES/AMBP/acceptance/cases.tsv
  ```
- **建議 canonical 修補位置**：由 canonical builder 重新編譯 `AES/AMBP/sources.json`/`dag.tsv`/`bundle/dag.tsv` 與 `openspec/.../tasks.md`，把歷史 PLANNED 改為可追溯歷史註記/實際完成狀態，並加一條 active-token 負向檢查（歷史-only allowlist 明確隔離）。

### P1-F6 — 「單一 Owner / Main 唯一 canonical writer」與「內鏈 owner」的層級未落入可執行契約與單一 owner audit

- **Severity**：P1
- **Locators**
  - `AES/AMBP/MASTER-BLUEPRINT.md:55-64`：Owner→Native Codex→AES control plane→child 的架構圖宣稱 Main 是唯一 canonical writer。
  - `AES/AMBP/sources.json` `/components`：CKRS/Compiler/FDE 各有明確 domain role；JIT harness/Shared Reviewer/V1 registry 只列 role，沒有 assigned owner。
  - `AES/AMBP/dag.tsv:139-150,187-198`：E tasks 同時授權 `src/aes` 與兩個 child；CORE tasks 多為 `src/aes/...`。
  - `AES/evidence/v1/audits/summary.json` `/checks/single-owner/status=PASS`：現行 single-owner audit 仍 PASS。
  - `research/aes-v1.0.0-release-2026-12-24/RCA-OWNERSHIP.md:13-17,41-43,63-64`：RCA 已指出宣告式 ownership 缺乏「排他且可執行」的綁定，JIT/prefab 無單一 child owner。
- **影響 REQ/AC**：`REQ-AES-108,111,113,118,119,121,130`；`AC-AES-180-181,186-187,190-191,200-201,206-207,224-226`。
- **判斷（回答 Owner/LLM/內鏈 owner 是否牴觸）**：**概念上不牴觸**。Owner 是最終授權者，不是每個實作的 binary coder；Main 是單一 Mission/state writer；child 是 delegated implementation owner。矛盾發生在**目前治理條文沒有把三者拆成明確 field/validator**：`single-owner` PASS 不能證明「child code 不是在 AES 重造」，也不能阻止 broad scope 把 child 實作寫進 AES。故這是契約可執行性缺口，不是「Owner 必須只有一個 AI」的字面衝突。
- **建議 canonical 修補位置**：在 `sources.json` 的 contracts 增加 `authority_owner`、`canonical_state_writer`、`delegated_component_owner` 與 per-path write policy；為 JIT/prefab/Shared Reviewer 明定 owner 或明示為 AES shared harness；更新 `v1_audit` 的 single-owner check，使 child canonical module 不得在 AES 重複實作、CR closure 必含 child owner 路徑。

### P1-F7 — 反向 trace 到 78 workstreams/task 的 test/evidence closure 過粗，不能逐包證明

- **Severity**：P1
- **Locators**
  - `AES/AMBP/WORKSTREAMS.tsv:1-3,79`：欄位只有 `id/family/task_id/depends_on/wave/required_reqs/expected`，沒有 status/test/evidence/receipt。
  - `AES/AMBP/dag.tsv:139-209`：task `expected` 與 `write_scope`，沒有 exact test node 或 evidence ref。
  - `AES/AMBP/TRACEABILITY.tsv:108-131`：v1 REQ 到 tasks/workstreams 的 many-to-many 幾乎覆蓋全域；例如 `REQ-AES-130` trace 幾乎全部 K/BC/FDE/CORE/E/G tasks。
  - `AES/AMBP/acceptance/cases.tsv:179-229`：v1 只有 51 AC，對多數 24 REQ 是各 2 條正反；workstream-level 無獨立 oracle。
- **影響 REQ/AC**：`REQ-AES-124,126,129,130`；`AC-AES-212,213,216,217,222,223,224..228`。
- **問題**：exact REQ↔AC↔test 尚可驗證，但 78 個 named workstreams 的「每個工作包真的有實作、測試、evidence」只能靠 broad edge count 或文字 expected 推論，不能從 canonical trace tables 反向逐一核對；這是 edge-count closure，不足以證明 no-shrink full-scope。
- **重現/核對命令**
  ```powershell
  Get-Content -LiteralPath AES/AMBP/WORKSTREAMS.tsv -TotalCount 3
  rg -n '^REQ-AES-130' AES/AMBP/TRACEABILITY.tsv
  ```
- **建議 canonical 修補位置**：在 `WORKSTREAMS.tsv`/新版 AMBP trace（additive columns 或新 receipt schema）增加每個 workstream 的 `status`、`implementation_ref`、`test_node`、`evidence_ref`、`owner_repo`，並讓 closure gate 以 workstream exact-set 驗證，不以 REQ 的大量重複邊替代。

---

## 6. Advisory（2）

### A1 — `test_req_130_positive` 會寫 tracked evidence，故無法在唯讀審查中重跑；fresh review 亦記錄 post-finalization test pending

- **Locators**：`AES/v1/tests/test_req_130_positive.py:7-19`；`AES/src/aes/v1_audit.py:486-518,600-611`；`AES/evidence/v1/review/review.json` `/advisory_findings/5`（AF-06）。
- **觀察**：該 test 直接呼叫 `v1_audit.run_audits(ROOT)` 與 `checker_negative_tests(ROOT)`；兩者會寫 `evidence/v1/audits/*` 或 `evidence/v1/checker-negative-tests.json`。本次依「不得改 tracked」排除它，得到 57 passed, 1 deselected；不能把這 1 條算 PASS 或 FAIL。
- **建議**：提供唯讀審查可用的 `--out-dir`/staging-copy runner，並在正式重建流程後重跑該 exact node。

### A2 — 現行 fresh review 的 advisory 文字與目前 manifest/binding 狀態不同步

- **Locators**：`AES/evidence/v1/review/review.json` `/advisory_findings/1`（AF-02 說 manifest 有 3 unlisted/many mismatch）、`/2`（AF-03 說 artifacts bound prior subject）與 `/subject_digest`；`AES/evidence/r14/full-scope/binding.json` `/subject_digest`。
- **觀察**：本次 fresh `verify-manifest` 實回 1336/1336 verified、unlisted/mismatch 全空（`raw/verify-manifest.txt`）；目前 binding/review subject 均為 `7c9d74d5…`。Advisory 文字仍描述 pre-finalization 狀態，屬 evidence metadata 漂移（不改變 verdict，但會誤導後續 reviewer）。
- **建議**：重建/重簽 review documentation 與 raw 引用，或在 review receipt 明確標註 advisory 已於 finalization 關閉。

---

## 7. Confirmed non-blocking

1. **Owner/Main/child 三層概念可相容**：不是邏輯上「單一 Owner」與「內鏈 owner」相衝；需修的是可執行契約與 audit（見 F6）。
2. **六個領域能力的實際 code ownership 已轉 child**：AES 檔為 521–527 bytes thin adapter，canonical child 模組存在；不再以 AES 舊實作冒充 child。
3. **目前 doctor/live binding 與 manifest 唯讀核對通過**：`raw/doctor.txt`、`raw/verify-manifest.txt`。
4. **v1 可唯讀執行測試全綠**：57 passed, 1 deselected；deselected 原因為 protected tracked evidence writer，非失敗。
5. **外部獨立評測/J5/宿主簽章/作品授權依 Owner 明示為非阻斷可選**；本地 `TEST_ENV_ONLY`/`host_authenticity_verified=false` 邊界應保留，不得升格 claim。

---

## 8. Raw 與輔助 JSON

- `findings.json`：本報告結構化 findings、severity、locators、影響 REQ/AC、建議位置與 checks。
- `raw/doctor.txt`：fresh `aes doctor` 輸出。
- `raw/verify-manifest.txt`：fresh `verify-manifest` 輸出。
- `raw/pytest-v1-excluding-tracked-writer.txt`：v1 tests 唯讀安全子集結果。
- `raw/raw-token-scan.txt`：first-pass active token raw scan（含待 filtration 項目）。

## 9. Limitations

- 本次依指示在完成既有證據整理後停止新增探測；未重跑會寫 tracked 證據的 `test_req_130_positive`，也未重建 full-scope/ledger/anchor/manifest。
- `sources.json` 是大型 JSON；其 `planned:` 狀態以 JSON pointer 與 parse Counter 記錄，內文行號以 blueprint 對應列作視覺 locator。
- 本 lane 僅做 requirements/sources 靜態查核與隔離安全測試；不修改任何 canonical 檔案，不授予 release/acceptance。

