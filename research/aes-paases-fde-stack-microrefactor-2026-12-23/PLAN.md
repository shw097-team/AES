# PLAN — AES-PA-ASES FDE Stack 微重構 R0 研究計畫

- 版本：`AES-R0-FDE-RESEARCH-2026.12.23-plan.1`
- 狀態：**`LIMITED`**；文件格式 PASS；研究／施工／Release `FAIL-CLOSED`；`claim_ceiling=PLAN_ONLY`
- 主計畫：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`（2347 行；SHA256 `e2a6df11d89a9851ad278db564cce90363eb41b6097a937eaeae842dca77489a`）
- 唯一 canonical writer：Main；3 個原生唯讀子代理；不改 AES、AES-PA-ASES、AES-CKRS、`source` 或歷史 tags／ZIP／evidence

## 1. Goal 與非目標

**Goal**：以 FDE Stack 主計畫為主軸，延續前三回合研究，整合 RCA Specialist→Execute→Assure→Deliver、Native-first、JIT、Grant/effect、SBB/TRC、RRR/ABAR/FSAR、A1/A2、Deliver/LKG、CEE 與 2026-11-01 後外部資料，交出 FDE01–FDE12 動態 DAG、證據、限制、反證與 PLAN/TASKS，並誠實標示 `LIMITED`。

**非目標**：不新增 FDE Executor、第二 Planner／Scheduler、第四 Runtime 或第二 canonical writer；不清洗、提交或掩蓋 pre-existing dirty `AES-PA-ASES/src/pa_ases/compiler.py`；不把 mounted metadata 0.4.0 當新版 runtime；不改 GitHub Ruleset／required check identity；不發 Grant、不宣稱 ABAR/FSAR／v1 施工／Release。

## 2. 執行方法與收據

1. 掛載 AES 0.11.0／AMBP r12、CKRS 0.7.0、PA-ASES FDE plugin 與對應工具鏈；實跑 AES version、doctor、loop status、manifest verify、PA CLI version、CKRS version；CKRS 0.7.0 vs product pin 0.6.0 仍回 `BINDING_MISMATCH`。
2. 建 78 檔授權來源 inventory（11 附件／研究計劃、10 教程、19 PA repo、5 FDE plugin、7 PA tests、14 AES repo、12 前回合 R0）；每檔記 bytes、lines、SHA256。
3. CKRS exhaustive brief（SHA256 `571248e9…`）→ `jit-init` O0–O8；2 個 exact search ledger：`FDE-12` 27 hits、`RCA` 1488 hits；只作 lexical surface，不是語義／全網證明。
4. 3 個原生唯讀子代理並行：lane-1 FDE 主計畫、lane-2 FDE／全域藍圖／討論／前三回合、lane-3 PA repo／mounted cache／AES 接縫與 runtime；子代理不寫 canonical。
5. 2026-11-01 至 2026-12-23 外部資料增量：feedback、verification-to-guidance、partial checks、mutation testing、HarnessTax、SpecEngineeringBench、LLM Wiki vs Raw、Thoughtworks Radar Vol.35、OpenSpec Trial、AWS SpecLens；全部 `SUPPORT`／`SEARCH_SURFACED + ATTACHMENT_CITED`，無 DIRECT_U1。
6. O4 四個真 gap 觸發 O1b/O3b；報告 strict audit；O5 evidence-verify；O6 triggered challenge；O7 canonical report；O8 audit／ledger／manifest。

## 3. 實測基線與主要發現

| 項目 | 觀測 |
|---|---|
| AES main | `6a11fa9870a674c336712f65616215bf11c6e196`；0.11.0／AMBP 2026.12.22-r12；manifest 903 files verified；loop `STRUCTURAL_PASS_ONLY` |
| AES-PA-ASES | main `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`；PA CLI `pa-ases 0.1.0`；plugin-dist Blueprint Compiler 0.4.0／FDE Stack 0.2.0 |
| FDE artifact | `AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json:4`＝`0.2.0`；ZIP SHA256 `8df9acbd03c121294c5c2f0a6ee33880c3b9ba5302d19a3fbdfb5395c7579dc4` |
| AES 宣告 | profile:13／lock:55／AGENTS:14 標 FDE 0.4.0；lock:59 ZIP pin 卻等於 local 0.2.0 ZIP → **P0 label vs bytes 不一致** |
| mounted cache | `created-by-me-remote/pa-ases-fde-stack/0.4.0` 11 檔 vs local 10 檔；只差 plugin.json／.codex-plugin/plugin.json；5 skills＋4 references SHA256 全同；無 src/scripts/tests；displayName 仍 -0.2.0 → metadata-only |
| dirty baseline | `src/pa_ases/compiler.py` pre-existing uncommitted +6 行 SBB_DECISION→PACK04；HEAD blob `4302…` vs worktree `a17f…`；無 digest/consumer/tests → 非 canonical，保留 |
| CKRS | mounted 0.7.0 tree `5419ce27…` vs pin 0.6.0 tree `6ec12a4d…`；doctor `BINDING_MISMATCH`；QMD missing、AIKD PARTIAL_PREVIEW 在前回合仍 OPEN |
| r12 與 v1 | r12 FSAR 舊 subject、`TEST_ENV_ONLY`、14 active＋92 inherited、7 advisory、host false；不得借作 v1 |
| Assure/Deliver | A1（尾隨非摘要行可被接受）／A2（合法 decorated pytest summary 被拒）仍是 P0；未有 v1 真入口 install/readback/rollback |
| Evidence | evidence-verify 2 claims／8 records→1 origin／2 `INSUFFICIENT`；challenge 4 candidates `RESISTED`；研究 `LIMITED` |

## 4. FDE01–FDE12 動態 DAG

以下依主計畫 §5 依賴與 §5.1 候選波次（《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:219-449）。波次只是拓撲說明，不是新 scheduler；任何外部 Core／K／BC 輸入未滿足時，相關包記 `BLOCKED_DEPENDENCY`，不得假 PASS。

| WP | 對應 R0／依賴 | 必要 artifact | 研究狀態 | 下一步 |
|---|---|---|---|---|
| FDE01 | R0-02／無 | `fde-source-map.tsv`、`baseline-pin.json`、`source-locator-ledger.jsonl` | PARTIAL_LOCAL | 先釘版本六欄，找 0.4.0 exact source/tests/ZIP 或保留可驗 0.2.0 label；dirty 不動 |
| FDE02 | R0-04／FDE01,Core02 | `native-overlap.tsv`、`duplicate-authority-negative.jsonl` | PARTIAL | 真 Native host child/time overlap/worktree raw；唯一 writer/plan/terminal 負例 |
| FDE03 | R0-08／FDE01,K08,BC11 | `rca-routing-contract.json`、`case-studies/`、`rca-counterevidence.tsv` | PARTIAL | typed RCA、unknown→C08 可逆單變因；SPEC/CODE/TOOL/INTENT 分流 |
| FDE04 | R0-03／FDE01,Core03 | `effect-state-machine.json`、`crash-matrix.tsv`、`raw-negative/` | PARTIAL | AES 唯一 grant/lease/fence、UNKNOWN reconcile、APPLIED idempotent crash matrix |
| FDE05 | R0-13／FDE02,FDE04,BC08 | `task-context-contract.json`、`native-host-receipts/` | PARTIAL | JIT 十欄約束 equality、≤3 active child、disjoint worktree、Skill progressive raw |
| FDE06 | R0-10／FDE01,BC05 | `trc-qualification-matrix.tsv`、`tools-register.json` | PARTIAL | 同一 SBB decision ID/digest 的 PACK03/04＋FDE TRC readback；未 qualify 不裝 |
| FDE07 | R0-11／FDE03,04,05,06 | `execute-case-ledger.jsonl`、`behavior-readback/` | PARTIAL | 代表性 business slice RED→GREEN、真入口行为 readback；fixture echo 無效 |
| FDE08 | R0-12／FDE04,FDE07,BC06 | `assurance-tracking.tsv`、`parser-fix-proposal.diff`、`raw-attacks/` | PARTIAL_OPEN_P0 | A1/A2 正反例、exact Oracle/subject/case/raw/exit；保留既有 cases |
| FDE09 | R0-05／FDE08,Core07,BC11 | `review-handoff.json`、`review-attacks.jsonl` | BLOCKED | 解 CKRS binding、fresh RRR→ABAR 12 軸→Grant；施工後另 FSAR |
| FDE10 | R0-15／FDE07,08,09 | `delivery-trace.jsonl`、`install-readback.json`、`rollback-receipt.json` | PARTIAL | 真授權目標 install/entrypoint/readback/LKG；不得以舊 r12 probe 代 |
| FDE11 | R0-14,R0-17／FDE03,07,10,K10 | `prefab-validity.jsonl`、`cee-descriptive-ledger.json` | OPEN | 跨域 held-out prefab lifecycle；matched telemetry；缺測 null，CEE 描述性 |
| FDE12 | R0-18／FDE01..11,Core12,K12,BC12 | `canonical-fde-research.md`、`risk-register.tsv`、`handoff-manifest.json` | NOT_RUN_FOR_V1 | 待 FDE01–11 與上游證據，另走 Owner CR；本輪僅交 R0 子域輸入 |

**依賴與分層**：RRR＝研究充分；ABAR＝施工前 fresh 獨立審查；FSAR＝施工後精確成果審查。三者不可互簽或互代；ABAR 不是 Grant，FSAR 不推翻舊 r12 合法 scope。106 committed universe＝14 active＋92 inherited，新增 v1 REQ 必須依法 mapping，不得縮分母。

## 5. Gates、Tests、CR 與停止規則

- **RG-FDE-01..12**：每包正式研究退出；需 source locator、exact input/version、實驗正反例、raw、consumer digest、reviewer 與 rollback。本輪 12/12 皆非正式 `PASS`；上表狀態是 Main 研究盤點。
- **FDE-G01..18**：候選工程准入邏輯 Gate，不是 GitHub required check。18/18 `NOT_RUN`。分組：G01–G05 權威／source／Native overlap／RCA／ABAR；G06–G11 Context／Grant／effect／parallel／SBB-TRC／Execute；G12–G14 Assure／A1-A2／Reviewer；G15–G18 Deliver install／LKG／FSOC-CEE／CI-release。
- **FDE-T01..54**：候選正反例（RCA 01–10、Execute 11–30、Assure 31–42、Deliver 43–54），不是 54 個現有 pytest nodeid；54/54 `NOT_RUN`。
- **Risk register**：`FDE-CR01–32`＝P0 22（01–20、27、28）＋P1 10（21–26、29–32）；`FDE-RCR01–09`＝P0 5（01–04、07）＋P1 3（05、06、08）＋NONBLOCKING_OPTIONAL 1（09）。合計 **27 P0、13 P1、1 非阻斷**；machine summary `open_p0` 只列 13，是子集，不可當其他 P0 已關。
- **HOLD 條件**：FDE 0.4.0 無 source/tests/ZIP 或 label 與 bytes 不一致；dirty compiler 冒充 canonical；CKRS BINDING_MISMATCH；無真 host raw 卻宣稱 Native；Grant/lease/fence 缺或雙 writer；UNKNOWN 盲重送；SBB 無同 digest 雙 consumer；六 payload／legacy 未證；A1/A2 未補正反例；無 fresh ABAR/FSAR；install/entry/rollback 未 raw；缺 telemetry 填 0；縮 106 分母；force-update 舊 tag。

## 6. O4 缺口與 JIT 觸發

O4 strict audit 通過後仍發現四個實質證據缺口，已在動態 JIT 中以 O1b/O3b 定向重讀，殘餘保留 OPEN：

1. `FDE_SOURCE_VERSION_AND_ARTIFACT`：local 0.2.0 bytes、AES 0.4.0 label、mounted metadata 0.4.0 與 dirty compiler 不一致。
2. `CROSS_CORE_CKRS_SBB_ABAR_RRR_FSAR`：CKRS 0.7 vs pin 0.6 mismatch；SBB 同 digest 雙 consumer、RRR/ABAR/FSAR 分層尚無真證據。
3. `NATIVE_HOST_EFFECT_INSTALL_ROLLBACK`：無真 host child/worktree/time overlap、v1 crash/UNKNOWN 與授權目標 install/rollback raw。
4. `ASSURE_A1_A2_CEE_TELEMETRY_FRESH_FSAR`：A1/A2 parser 尚未 patch/重驗，無 matched CEE telemetry／held-out prefab／fresh FSAR。

## 7. 後續階段

- **A｜本輪（完成）**：R0 研究整合、FDE01–12 DAG、三子代理、2026-11-01 後外部增量、gap closure、evidence-verify/challenge、PLAN/TASKS/證據。狀態 `LIMITED`。
- **B｜前置 Closure（待 Owner CR）**：
  1. 建 version-resolution 六欄，Owner 明文裁決 0.4.0 source／0.2.0 label 與 ZIP bytes；不得逕改鎖檔或歷史 bytes。
  2. 解 CKRS binding 與 provider/consumer 版本；對 SBB 同 decision digest 建 PACK03/04＋FDE TRC readback；保留 legacy consumer 負例。
  3. 由作者／Owner 處理 dirty `compiler.py`：保留 diff，另 feature review 或 rollback；不在 dirty tree 跑正式驗收。
  4. 建 FDE-T01–54 的 exact test node 與正反 raw；先處理 FDE-R01／R08／R09，其他未知根因維持 hypothesis。
- **C｜工程准入（未授權）**：FDE01–11、Core/K/BC 輸入達同 subject 證據 → FDE12 fresh RRR → Owner CR → 唯一 AMBP → fresh ABAR 12 軸 → AES Grant。
- **D｜施工／交付（未授權）**：依 Grant 做 bounded RCA/Execute/Assure/Deliver（3 rounds／2 strategies／UNKNOWN reconcile）→ 新 FSOC/Oracle/evidence subject → fresh FSAR → 唯一 `verify_accept(MISSION)` → 另 release grant／新 immutable tag／remote readback。

## 8. 交付物

`research-report.md`、`PLAN.md`、`TASKS.md`、`fde-plan-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`fde-plugin-version-matrix.json`、`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`external-research.md`、`gap-closure.md`、`evidence-case.json`／`evidence/evidence-result.json`、`challenge-case.json`／`challenges/o6/challenge-result.json`、`source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json` 與 sanitized 本地收據。
