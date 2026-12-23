# PLAN — AES-PA-ASES Blueprint Compiler 微重構 R0 研究計畫

- 版本：`AES-R0-BC-PLAN-2026-12-23`
- 狀態：`LIMITED`；文件格式 PASS；研究准入／施工／Release `FAIL-CLOSED`；`claim_ceiling=PLAN_ONLY`
- 主計畫：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`（1316 行）
- 唯一 canonical writer：Main；3 個原生唯讀子代理；不改 canonical repo／不授權外效應

## 1. Goal 與非目標
**Goal**：以 Blueprint Compiler 主計畫為主軸，延續前兩回合研究，整合 OIRP／SBB／AMBP／CEE／ABAR、現在 repo／cache／dirty 差分與 2026-11-01 後外部資料，交出 BC01–BC12 動態 DAG、證據、限制與 PLAN/TASKS。

**非目標**：不新增第四 runtime／第二 planner／第二 scheduler；不改 AES-PA-ASES、AES、AES-CKRS 或 `source`；不清理、提交或掩蓋 pre-existing dirty `compiler.py`；不把 0.5.0 metadata cache 當 runtime；不宣稱 v1 施工／Release。

## 2. 執行方法與收據
1. 掛載 AES 0.11.0 / CKRS 0.7.0，實跑 version、doctor、loop status、manifest verify；`BINDING_MISMATCH` 仍存在。
2. 102 個檔案的 source inventory；PA repo、plugin-dist／ZIP、mounted cache、dirty diff、AES profile/lock/接縫與前兩回合報告入帳。
3. CKRS exhaustive brief → O0–O8 dynamic DAG；2 個 exact CKRS searches（BC12 34 hits、OIRP 721 hits）。
4. 3 個原生唯讀子代理並行（主計畫 BC01–12；藍圖／總藍圖／討論／前回合；PA repo+mounted metadata+AES 接縫）。
5. 2026-11-01 後 web_search 增量＋承接前回合 external research；全部只 SUPPORT，無 DIRECT_U1 raw。
6. O4 四個真 gap 觸發 O1b/O3b；報告 strict audit；O5 evidence-verify；O6 challenge；O7 canonical report；O8 audit/manifest/ledger。

## 3. 實測基線與主要發現
| 項目 | 觀測 |
|---|---|
| AES main | `6a11fa9…` 0.11.0/r12；manifest 903 verified；loop `STRUCTURAL_PASS_ONLY`；r12 FSAR 14 active+92 inherited、7 advisory、TEST_ENV_ONLY |
| AES-PA-ASES local | HEAD `cca5fbe…`；plugin-dist Compiler 0.4.0／FDE 0.2.0；ZIP SHA `65202dec…`／`8df9acbd…`；PA CLI 0.1.0 |
| AES 宣告 | profile/lock/AGENTS 寫 Compiler 0.5.0／FDE 0.4.0；lock 的 ZIP SHAs 卻正是 local 0.4.0/0.2.0 bytes → **P0 labels vs bytes 不一致** |
| Host cache | `created-by-me-remote` 有 Compiler 0.5.0／FDE 0.4.0；9 檔對 8 檔只差 plugin.json/.codex-plugin；skills/refs bytes 全同；無 src/scripts/tests；compiler displayName 仍 `-0.4.0` → metadata-only，非 runtime 升級證明 |
| Dirty baseline | `AES-PA-ASES/src/pa_ases/compiler.py` pre-existing uncommitted +6 lines SBB_DECISION→PACK04；HEAD blob SHA `4302b1d8…` vs worktree `a17f9553…`；無 digest/consumer/tests → NOT canonical |
| CKRS | mounted 0.7.0 vs product pin 0.6.0 `BINDING_MISMATCH`；QMD models missing；AIKD default PARTIAL_PREVIEW；前回合 CKRS R0 LIMITED |
| Doctor | AES doctor 不查 PA live plugin semver；只查 profile/既有 bundle/optional CKRS；綠燈不代表 PA 0.5.0 live |
| Evidence | 本輪 evidence-verify 2 material claims/7 records→1 origin/2 INSUFFICIENT；challenge 4 candidates→RESISTED；研究 LIMITED |

## 4. BC01–BC12 動態 DAG
依賴以主計畫為準；W1–W5 為拓撲派生波次，不是新 scheduler 或硬同步。
| Wave | 包 | 依賴 | artifact | 本輪狀態 |
|---|---|---|---|---|
| W1 | BC01 | 無 | capability-map.tsv | INSUFFICIENT_OPEN_P0 |
| W2 | BC02 | BC01 | responsibility.tsv | PARTIAL |
| W2 | BC03 | BC01,BC02 | intent-atoms.jsonl | PARTIAL |
| W2 | BC04 | BC03,K03,K09 | knowledge-handoff.json | BLOCKED_PARTIAL |
| W2 | BC05 | BC01,BC04 | sbb-decision.json | PARTIAL_OPEN_P0 |
| W3 | BC06 | BC03,BC04,BC05 | bundle-diff.json | PARTIAL_OPEN_P0 |
| W3 | BC07 | BC06 | domain-profiles.tsv | PARTIAL |
| W4 | BC08 | BC02,BC06,BC07,K06 | context-contract.json | PARTIAL |
| W4 | BC09 | BC08,K08 | prefab-register.json | OPEN |
| W5 | BC10 | BC08,BC09,K02 | cee-ledger.json | OPEN |
| W5 | BC11 | BC06,BC08,K09 | admission-matrix.json | BLOCKED |
| W6 | BC12 | BC01–BC11 | canonical report+handoff | NOT_RUN_FOR_V1 |

**依賴去循環**：K02 baseline 可先服務 K07/BC10，完整 R0-17 後結算；K09 preliminary evidence subset 可服務 BC04/BC11，但不能自稱 fresh RRR；BC04/BC08/BC11 所需的父 R0 gate 與子產物分欄；不把父包完成當局部輸入前置。

## 5. Gates、CR 與停止規則
- **RG-BC01–12**：每包研究退出；需要 raw receipt、source locator、同 subject/digest、正負例、consumer；缺證 `INSUFFICIENT/BLOCKED`，禁止假 `N/A` 或無證 PASS。
- **G-BC01–14**：工程／施工／驗收邏輯 Gate，非 GitHub 現存 Required Checks；不得更名或新增 required check。
- **BC-T01–36**：每組正例／破壞性負例；依賴 `six payload/old reader`、`SBB double consumer`、`RRR/ABAR/FSAR`、`unknown effect`、`A1/A2`、`host raw` 等反例。
- **BC-CR01–24**：17 P0（01–14、19、22、23）＋7 P1（15–18、20、21、24）；`machine_summary.open_p0` 只列 5 個，需與全表 crosswalk，不代表其餘 P0 已關閉。
- **HOLD 條件**：版本／artifact bytes 不一致、0.5.0 無 source/tests、dirty compiler 冒充、無 ABAR pre-grant、無同一 SBB digest 雙消費、六 payload／舊 reader 未證、CEE 缺測填 0、無真 host/telemetry、未 fresh RRR/ABAR/FSAR、unknown effect 盲重送、任何第二 ACTIVE Plan/SSOT/Reviewer 自簽。

## 6. 後續階段
- **A｜本輪（完成）**：R0 研究整合、BC DAG、三子代理、外部增量、gap closure、evidence-verify/challenge、PLAN/TASKS/證據。狀態 `LIMITED`。
- **B｜BC01 先行（待 Owner CR）**：
  1. 版本矩陣六欄（product/artifact/ZIP SHA/runtime tree/mount cache/AES binding）以實測釘清；0.5.0 需真 source commit/tree/tests/ZIP，或明確回 0.4.0/0.2.0 標籤。
  2. dirty `compiler.py` 保留供審查；由作者／Owner 走 feature＋review 或 rollback；不得直接認可。
  3. 建 ABAR pre-grant、SBB digest 雙消費、六 payload migration 的負例；CKRS 版本 mismatch 先解。
- **C｜工程准入（未授權）**：BC02–BC11 證據齊 → BC12 fresh RRR → Owner CR → AMBP v1 → fresh ABAR → Grant。
- **D｜施工／交付（未授權）**：FDE 有界執行（3 rounds／2 strategies／UNKNOWN reconcile）→ 新 FSOC/Oracle/evidence subject → fresh FSAR → 唯一 verify_accept → 另 release grant／readback。

## 7. 交付與門檻
`research-report.md`、`PLAN.md`、`TASKS.md`、`bc-plan-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`paases-plugin-version-matrix.json`、`current-state-gap-matrix.csv`、`external-research.md`、`gap-closure.md`、`evidence-case.json`／`evidence/evidence-result.json`、`challenge-case.json`／`challenges/o6/challenge-result.json`、`source-manifest.json`／`evidence-ledger.md`／`reverse-audit.md`／`intent-quotes.md`、`report-audit.json`／`query-summary.json`／`delivery-manifest.json`。
