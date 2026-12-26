# AMBP r16 Design-Lane（T03）交付報告

> 狀態：**PLANNED_FOR_CONSTRUCTION**；設計交付，不是已實作或已驗收。
> 基線：clean worktree `workstreams/r16ws/AES` HEAD `1d64a46b44dab13e8d39b055da4b687a591efa10`。
> 範圍：只新增 `lanes/design/r16-additive-design.json` 與本報告；未修改其他檔案。

## 1. 計數與整合結果

| 層 | REQ | DAG | AC |
|---|---:|---:|---:|
| r14 committed baseline | 130 | 208 | 228 |
| r15 remediation candidate（唯讀繼承） | 16 | 17 | 48 |
| 本案 RCA 原意保真 additive | 10 | 10 | 30 |
| **r16 預期總計** | **156** | **235** | **306** |

- 新 ID：`REQ-AES-147..156`、`T226..T235`、`AC-AES-277..306`。
- r14／r15 ID 與歷史文字不改；r16 新 AC 全標 `PLANNED_FOR_CONSTRUCTION`。
- 每條新 REQ 均有 positive／negative／audit 各一 AC；audit verification 全指向 `planned:v1/tests/test_ambp_r16_final_audit.py::test_req_aes_<num>_audit`。

## 2. 10 條新 REQ 與來源對應

| REQ | P | Owner repo | 主題 | RCA／IC | Tasks |
|---|---|---|---|---|---:|
| REQ-AES-147 | P0 | AES-PA-ASES | trusted evidence pin 的 verified Owner verbatim anchor、append-only ledger、legacy ceiling | F-01 / IC-01 | T226,T232,T235 |
| REQ-AES-148 | P0 | AES-PA-ASES | IntentAtom／lossy projection ledger、quote-bound REQ、bundle ledger 驗證 | F-02,F-05,F-06 / IC-02 | T227,T228,T232,T235 |
| REQ-AES-149 | P1 | AES-PA-ASES | `semantic_delta`、same-ID 語意變更、REVISE 與 downstream closure | F-04 / IC-03 | T228,T232,T235 |
| REQ-AES-150 | P0 | AES | GoalCard／PlanRevision／ResearchRequest 綁 ledger/projection/delta | F-03,F-08 / IC-04 | T229,T231,T235 |
| REQ-AES-151 | P0 | AES | full-scope、review `intent_fidelity` 軸、doctor、HandoffIntentCapsule | F-05,F-06,F-08 / IC-05 | T231,T235 |
| REQ-AES-152 | P1 | AES-CKRS | EvidenceSpan quote-bound 消費、semantic_pass 不強制 true、append-only store | F-07 / IC-06 | T230,T232,T235 |
| REQ-AES-153 | P1 | AES | required 回歸／19 mutants／6 baseline RED→fixed GREEN、Oracle 不改綠 | IC-07 | T232,T235 |
| REQ-AES-154 | P1 | AES | installed-only E2E、handoff roundtrip、r14/r15 唯讀 retro-audit | F-02,F-08 / IC-07,IC-08 | T233,T235 |
| REQ-AES-155 | P1 | AES-PA-ASES | schema 四格相容矩陣、migration receipt、legacy ceiling、rollback | F-05,F-06 / IC-02,IC-03,IC-08 | T234,T232,T235 |
| REQ-AES-156 | P0 | AES | Owner decision/CR 溯源、freeze/candidate 邊界、衝突 HOLD、15 類 final audit | F-01,F-08 / IC-05,IC-08 | T235 |

所有 REQ 的 `source_refs` 均指到實際存在的 RCA／plan／r15 檔案；Owner anchor 僅以 `planned_owner_anchor://T02/... (PLACEHOLDER_ONLY; no invented Owner quote)` 表示，不聲稱 Owner 原話。r15 的 `O-R15-01..03` 未被當作 Owner 證據。

## 3. 10 個新 tasks 的 ownership 與依賴

- **PA-ASES（AES-PA-ASES）**：`T226`、`T227`、`T228`、`T234`；只寫 `src/pa_ases/**`、`tests/**`。
- **CKRS（AES-CKRS）**：`T230`；只寫 `plugin-dist/ckrs/**`。
- **AES 控制面（AES）**：`T229`、`T231`、`T232`、`T233`、`T235`；只寫 `src/aes/**`、`v1/tests/**`、`tests/**`，沒有 `scripts/`、`AMBP/`、`evidence/` 等跨區 scope。
- 全部 task 都是單一 `owner_repo`、單一 accountable `owner`、repo-relative 且逐檔明列；`T226..T235` 的 `write_scope` 彼此不重疊。
- 依賴：`T226←T209,T211`；`T227←T211,T226`；`T228←T226,T227`；`T229←T227`；`T230←T213,T227`；`T231←T217,T226,T228,T229`；`T232←T226,T227,T228,T230,T234`；`T233←T229,T231,T232`；`T234←T226,T227,T228`；`T235←T230,T232,T233,T234`。無 cycle。
- 重要交集：`T231` 與 r15 `T217` 同涉 `src/aes/cli.py`，已以 `T231 depends_on T217` 序列化，且同一 AES Owner。
- 測試 ownership：AES v1 測試由 `T229`／`T231`／`T232`／`T233`／`T235` 各自持有；共用 `v1/tests/test_ambp_r16_final_audit.py` 只由 `T235` 持有；child tasks 不跨寫 AES 測試。

## 4. r15 additive tasks 的 write_scope／owner 檢查與 merge 建議

1. **路徑前綴不可直接解析**：`T209..T225` 的 scope 均以 `AES/`、`AES-CKRS/`、`AES-PA-ASES/` 開頭。以 `workstreams/r16ws` 為 cwd 才可解析；若放到 AES repo root 會變成不存在的巢狀路徑，若以 workspace root 解析則 `AES/` 指到 dirty main worktree，不是 clean r16 worktree。  
   **建議**：r16 overlay 增加 `owner_repo` 欄，`write_scope` 改成各 owner repo 相對路徑（去掉首段 repo 前綴）；schema 不加欄時使用明示 `repo::path`。例如 `T210`：`owner_repo=AES-PA-ASES`、`scripts/build-plugins.py`…；`T216`：`owner_repo=AES`、`src/aes/child_runtime.py`…。
2. **owner 複合字串**：r15 多為 `PA-ASES Owner+Main`、`CKRS Owner+Main`、`Main+Governance`、`Validation+Main`。  
   **建議**：T210–212→`PA-ASES Owner`；T213–214→`CKRS Owner`；AES code/tests T216–217、T220–223→`AES Owner`；AMBP/governance/evidence/docs/final T209、T215、T218–219、T224–225→`Main`；原 Governance/Architecture/Reviewer 留作 review role，不作共同 writer。
3. **r15 當期輸出路徑**：`T209/T218/T219` 原寫 `AMBP/r15/...`。  
   **建議**：保留 r15 candidate 文字與 ID，但 r16 active overlay 指向 `AMBP/r16/...`；`AMBP/r14` 與 `research/.../handoff/ambp-r15` 唯讀，不把 r15 當可覆寫目錄。
4. **r15 v1 測試 ownership 缺口**：r15 48 個 AC 指到 33 個 AES `v1/tests/test_req_131..146_*.py` 與 `test_ambp_r15_final_audit.py`，但 T209–T225 無任何 scope 明列它們。  
   **建議**：r16 overlay 將這些測試檔明確加給 AES validation task `T223`（或既有 task overlay），不得留下 orphan verification。
5. **r15 traceability 的 GATE workstream IDs**：r15 traceability 使用 `G00/G01/G02/G03/G04/G05/G08/G09/FINAL`（GATE family；WORKSTREAMS.tsv 共 89 列），本案新 10 列只使用指定 78 個 `R0/E/K/BC/FDE/CORE` IDs。若 r16 checker 限定 78 IDs，需保留 r15 歷史 TSV，另在 r16 overlay 建可追蹤 remap 或明示 GATE allowlist；不可靜默丟列。

## 5. 30 個 AC 的驗證命名

- Positive：`planned:v1/tests/test_req_<num>_positive.py::test_req_<num>_positive`
- Negative：`planned:v1/tests/test_req_<num>_negative.py::test_req_<num>_negative`
- Audit：`planned:v1/tests/test_ambp_r16_final_audit.py::test_req_aes_<num>_audit`
- 範圍：`AC-AES-277`（147 positive）依序至 `AC-AES-306`（156 audit）；每個 REQ 恰三個 kind，JSON 中已逐筆檢查。

## 6. r16 自檢的 15 類（已寫入 validation_risks）

1. destructive gap：檢查 r14/r15 未刪改、156/235/306 計數與新 AC planned 狀態。
2. source reverse：source_refs 存在性、placeholder 隔離、O-R15 不得升 Owner explicit。
3. integration regression：r14/r15 suites、新 30 AC、shared `cli.py` 順序整合與 installed-only E2E。
4. drift：sources/dag/acceptance/traceability/mirror/digest 一致；r15 GATE 與歷史文字不動。
5. requirements coverage：10 REQ 各有 task、3 AC、traceability、78 IDs 內 workstream、無孤兒測試檔。
6. intent fidelity：B01–B06 baseline RED、19/19 mutants、trusted pin、quote 精確性、semantic axis 不假 PASS。
7. tool coverage anti-degradation：229 tools、既有 plugins/CLI/suites 不減、0 skip。
8. feasibility：DAG 無 cycle、單 repo scope、分階段可回滾、planned 不冒已實作。
9. single owner：r15 overlay 單 owner、repo-relative scope；新 10 task 單 repo 且 scope 不重疊。
10. native E2E：clean temp HOME、非 workspace、installed-only、真實 child CLI 與手交接讀回。
11. unattended：無互動可重跑、append-only／冪等、中斷與逾時保留 HOLD。
12. internal conflict：r15 歷史與 r16 overlay、T217/T231 交集、角色分離、無第二 planner/ledger/runtime。
13. blocker linkage：每個 HOLD/FAIL 綁 task、owner、error code、補件路徑與 receipt。
14. governance weight：PA 唯一 intent ledger owner；AES/CKRS 只消費契約；無新 runtime/scheduler。
15. full-scope no-shrink：156/235/306 全 active，禁 MVP/sample/optionalize 或刪減 workstream/tool。

## 7. 交付檔案

- `research/aes-ambp-r16-upgrade-2026-12-24/lanes/design/r16-additive-design.json`
- `research/aes-ambp-r16-upgrade-2026-12-24/lanes/design/report.md`
