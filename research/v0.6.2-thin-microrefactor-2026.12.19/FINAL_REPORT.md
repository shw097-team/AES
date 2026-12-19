# CKRS v0.6.2 Thin Orchestration / Micro-Refactor — Final Report

> **Revision note (R3 repair):** this report records the original v0.6.2
> candidate implementation. Independent review R3 subsequently found and drove
> repairs for entry routing, alternate-brief closeout binding, JIT state
> integrity, normative-strength edge cases, judge-bundle validation and
> evidence hygiene. The repaired plugin tree after R3/R4/R5/R6 closure is
> `8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`;
> authoritative post-repair evidence is under
> `research/v0.6.2-promotion-readiness-2026.12.19/`. Test counts below (135/6)
> refer to the pre-repair revision; final post-R10 counts are 141/6.

Date: 2026-12-19  
Scope: `LOCAL_TEST_ENV_ONLY_CANDIDATE_FEATURE_BRANCH`  
Release status: **CANDIDATE / NOT FORMALLY RELEASED / NOT MERGED TO MAIN**

## 1. 任務與結論

本輪依前輪決策，對 CKRS v0.6.2 進行「薄化、聚焦 full orchestration path、
微重構」：不改寫原生研究核心或既有研究契約，只在現有接縫上加強入口路由、
full path 成本治理、交付前 normative-strength 檢查與可鑑別評測工具。

**已完成：**

- 以 CKRS + PA-ASES Blueprint Compiler 編制、自檢、修補 AMBP（最終 r3），
  並完成 candidate import。
- 以 PA-ASES FDE Stack 落地實作與驗收；V62-T01..T08 全部 `APPLIED`，
  terminal FDE output 為 `COMPLETE`、`remaining_tasks: 0`。
- 產品測試 **135 passed**（266.72 s）與 discriminating protocol 測試
  **6 passed**；candidate version readback 為 `0.6.2` /
  `candidate_release` / `CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR`。
- 隔離 `CODEX_HOME` install probe 通過；plugin tree / manifest 與 readback
  一致，global plugin cache 未被修改。
- Feature branch `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19` 已推送；
  首個實作＋證據 commit `0677e9d81c64f8660f28c26fb800a1b2fa808b7e`
  的 remote branch head 已核對相符。後續 evidence-only commit 的最終
  remote readback 記錄於 workspace
  `PUSH_FINAL_READBACK_2026.12.19_CKRS-v0.6.2.json`。

**沒有達成／沒有宣稱：**

- 沒有執行新的 held-out A/B 或三臂品質實測；沒有宣稱 v0.6.2 在品質上勝過
  Native，或達成 2–4× token 成本目標。
- 沒有把 v0.6.2 升格為正式 release、合併 `main`、建立 tag／ZIP／GitHub
  Release。`main` 與 tag `v0.6.1` 仍是正式 primary；rollback LKG 仍是
  `v0.5.0`。
- Fresh review 只實際執行了 round 1 與 round 2 兩次 fresh-context review，
  兩次均為 `CHANGES_REQUIRED`（無 P0）。所列 P0/P1 與重要 P2 已修補、
  最終回歸轉綠；因使用者規定全棧 LOOP 最多三輪，**第三次獨立 fresh
  review 未再執行**，最終 disposition 為 `CHANGES_RESOLVED_LOOP_CAP`，
  不是獨立 `ACCEPT`。
- 本輪是本機候選版本的工程交付與驗證，不宣稱獨立品質認證、可信硬體
  真實性（local receipts 為 TEST_ENV_ONLY）或獨立裁判權威。

## 2. 實作範圍

### 2.1 Entry routing

- `brief.py` 新增 `CKRS_ENTRY_ROUTE_V1`／`EntryRouteCertificate`：
  多子問、跨文件／RFC／規範綜合、假前提更正、設計／控制／測試、反證、
  RCA、調查／除錯／定位／因果分析等保守判 `FULL_RESEARCH_GATE`。
  只有明確單一授權 locator lookup 才可 `NON_RESEARCH_ATOMIC`；不明確時
  預設 full gate。
- `research-bootstrap` 強制 full route 並記錄 `forced_by_bootstrap` 與
  `classified_mode`；`research-closeout` 嚴格驗證 route certificate 的
  schema、rule、non-empty reasons、top-level 與 contract 相等、重新分類
  一致，拒絕 atomic／未認證／遭篡改的 route。
- 移除過寬的裸 `查`／`定位` atomic marker，補上 CJK 列舉（含 `第一、`、
  `（一）`）與英文 debug／premise／investigation 觸發詞。

### 2.2 Full orchestration 薄化與成本治理

- `short_fast` 與 `standard` 的 `max_gap_rounds=1`；`deep` 維持 2。
- Native orchestration contract 固定 `max_initial_lanes=2`、
  `max_total_lanes=4`；brief 的 contract 值若被改大，fail-closed 為
  `ORCHESTRATION_CONTRACT_TAMPERED`；移除未使用的死欄位
  `max_waves`。
- 超過 2 個子代理 lane 時，必須有 brief-bound `OutcomeJitDag`，且
  `gap_rounds>=1`、非空 `gaps`、並在 events 中有帶 gaps 的 O4 事件；
  `jit-state.json` 另含 `integrity_sha256` 一致性摘要且須與 gap 事件數、
  gaps 集合及 brief 相符。此為本機結構性 gate，**不是**密碼學 host
  attestation；能同時重寫狀態與摘要的惡意 Main 仍可偽造（見限制）。
- `research-closeout` 內建 completion transition；三個 Skills 不再要求
  重複的 explicit completion verify。
- Tool budget v2 新增 `search_batches` 與 `evidence_verify_calls`
  counters；`search-batch` 先做 case-insensitive 去重再執行，保留
  submitted／executed／collapsed 計數；預算耗盡時不寫 output。

### 2.3 Normative-strength 交付前檢查

- `audit.py` 對含 formal modal（`MUST`／`MUST NOT`／`SHOULD`／
  `SHOULD NOT`／`MAY`／`OPTIONAL`，以及 `SHALL`／`REQUIRED` 等別名）
  與 explicit locator 的報告句，比對 report modal 是否為 cited source
  excerpt 的 modal union 子集。
- 支援 contrastive 句子（如 `MUST, not SHOULD`）不誤判；有 modal 時
  source root 必須存在；locator 以同句／後兩行解析，未解析或無 locator
  的 modal claim fail-closed；heading、CJK 相鄰 modal、否定式 modal
  與含路徑 locator 均納入檢查，路徑穿越或錯誤目錄不再以 basename
  冒充有效 locator；移除 locator 500 筆截斷。
- `MUST→SHOULD` 降級或 `MAY→MUST` 升級等回傳
  `NORMATIVE_STRENGTH_MISMATCH`，使 `report-audit` 與 `research-closeout`
  在 manifest 與 completion 之前失敗，gate 保持 ACTIVE。

### 2.4 可鑑別評測工具（僅工具，未跑新品質實驗）

- 新增獨立目錄 `research/v0.6.2-discriminating-eval-2026.12.19/`：
  frozen checklist、0–3 anchored rubric（max 24）、calibration anchors、
  forced pairwise（不得 tie）、conditional `trigger_regex` fail-closed、
  ceiling gate v2（空／不完整／arm 不符拒絕）、judge bundle allowlist／
  strict tree/manifest digest 檢查、calibration key 隔離、atomic raw
  output write-once 與包含 `instrument.py` 的 pre-registration digest。

### 2.5 版本、文件與治理

- `plugin.json`／`VERSION.json`／README、AGENTS、RELEASE-STATUS、
  STATUS、HANDOFF、RESUME、plugin README 與
  `V0.6.2-THIN-MICROREFACTOR.md` 明確分離：feature-branch candidate
  v0.6.2 與 `main` 上正式 primary v0.6.1；沒有 v0.6.2 tag／release。
- 新增／調整產品測試：
  `tests/integration/test_v062_routing.py`、
  `test_v062_cost.py`、`test_v062_normative_strength.py` 與既有版本／
  orchestration 測試；PA-ASES 仍不是 CKRS runtime dependency。

## 3. AMBP 與 FDE 結果

- AMBP revision：`2026.12.19-ckrs-v062-3`。
- bundle digest：`6a436fa3ca7ae0400ba4afbbe21b21099dae6f8d7ac07c52b8d3423fe8fec3f6`。
- content digest：`eedc23e8a98b0e5d36d19959a3d072b2d075c4fe8823ec22f2c227a5139b0091`。
- `AMBP_SELFCHECK.json`：`ok: true`, `errors: []`，scope `OPEN`；
  candidate import `formal: false`。
- FDE checkpoints：`V62-T01..T08` 全部 `APPLIED`（`fde/task-V62-T08.json`、
  `fde/events.jsonl`）；terminal output `COMPLETE`、remaining 0。
- 注意：`fde/partial.json` 是 T08 前既有 interrupt 快照（T01–T07、
  1 remaining）的原始保留；T08 實際結果以 task-T08 與 events 為準，
  已在 `FDE_STATE.json` limitations 說明。
- 證據索引：`EVIDENCE_MANIFEST.json`；衛生報告：
  `process/HYGIENE_REPORT.json`。

## 4. 實跑與回歸

| 驗證 | 結果 | 證據 |
|---|---|---|
| Routing targeted | 3 passed | `fde/V62-T02.txt` |
| Cost targeted | 3 passed, 1 deselected | `fde/V62-T03.txt` |
| Normative targeted | 4 passed | `fde/V62-T04.txt` |
| Discriminating protocol | 6 passed | `fde/V62-T05.txt` |
| Product full pytest | **135 passed in 266.72 s** | `pytest-full.txt` |
| Protocol full pytest | **6 passed in 0.14 s** | `pytest-protocol.txt` |
| Version CLI readback | `0.6.2` candidate、tree `26aa9027…5320d`、manifest `43c7c5a2…0af6fa` | `version.json` |
| Isolated install probe | ok=true，isolated CODEX_HOME，global cache untouched | `process/install-probe.json` |
| Remote push readback | feature branch head match；main/tag 未變 | `process/PUSH_READBACK.json` |

早期 full run 的環境失敗 raw log 保留在 `process/pytest-full-loop1*.txt`，
沒有隱藏；後續以短 `TEMP/TMP`、reparse fixture 與 config 同步修復後
得到最終綠燈。

## 5. Fresh review、RCA 與限制

- Round 1：兩位 fresh-context reviewers 均 `CHANGES_REQUIRED`，無 P0；
  findings 與修補見 `process/FRESH_REVIEW_R1.md`。
- Round 2：兩位 reviewers 均 `CHANGES_REQUIRED`，無 P0；包含 entry
  分類、`NOT RECOMMENDED`、contrastive、brief lane contract、conditional
  trigger、protocol 過期數字等，已修補並重跑；見
  `process/FRESH_REVIEW_R2.md` 與 `process/RCA_FIX_REGRESSION.md`。
- Final `process/FRESH_REVIEW.md`：`FINAL_REVIEW_STATUS:
  CHANGES_RESOLVED_LOOP_CAP`、`OPEN_P0_P1: none`、
  `INDEPENDENT_ACCEPT_AFTER_LOOP3: NOT_RUN_DUE_TO_3_ITERATION_CAP`。
- 因此本輪不宣稱「review ACCEPT」或「品質勝出」；V62-A8 在
  `process/FDE_ACCEPTANCE.json` 標為
  `PARTIAL_LOCAL_TEST_ENV_ONLY_LOOP_CAP`，其餘 A1–A7 為 local pass。

## 6. 後續建議（需新授權）

1. 若要驗證「勝過 Native」：另立新版本與 pre-registered held-out／paired
   協議（含 blind audit、critical checklist、ceiling gate、subagent／
   Orchestration activation 指標），不得重用或改寫已凍結證據。
2. 若要正式升格 v0.6.2：先處理 fresh review loop-cap 留下的獨立審查缺口，
   再經 Owner 明確授權做 merge main、tag、release ZIP、GitHub Release 與
   GPT 外掛更新；本輪未執行。
3. 若要收斂 2–4× 成本：需要實測三臂（Native／v0.6.1／v0.6.2 candidate）
   的 wall、main tokens、aggregate tokens 後，才有基礎調整 budget／wave
   政策。

## 7. 主要檔案

- `research/v0.6.2-thin-microrefactor-2026.12.19/`（本報告、AMBP、FDE、
  review、RCA、acceptance、install probe、hygiene、manifest、readback）
- `research/v0.6.2-discriminating-eval-2026.12.19/`（評測工具與 protocol）
- `plugin-dist/ckrs/scripts/ckrs_runtime/{brief,orchestration,audit}.py`、
  `plugin-dist/ckrs/skills/*/SKILL.md`、
  `plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py`
- workspace work dir：`work/ckrs-v062-thin-microrefactor-2026.12.19/`
