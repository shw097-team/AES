# TASKS — AES-CKRS 微重構 R0 研究任務

> 狀態：`DONE_LOCAL`＝本輪完成且 receipt 可查；`PARTIAL`＝部分證據；`OPEN_GAP`＝缺口/待做；`BLOCKED_*`＝需 Owner CR/外部 raw。`K02`/`K04`/`K05`/`K11` 維持 OPEN，v1 全部施工類皆 `BLOCKED_NOT_AUTHORIZED`。

## A. 本輪已完成（研究任務）
- [x] `CKRS-ENV-01` 掛載 AES 0.11.0 / CKRS 0.7.0，保存 version/profile/doctor → `DONE_LOCAL`（BINDING_MISMATCH）
- [x] `CKRS-ENV-02` 實跑 capabilities（18 項、PARTIAL_BLOCKED）與 qmd-doctor（models missing）→ `DONE_LOCAL`
- [x] `CKRS-ART-01` 驗 0.6.0 ZIP 實檔 hash/bytes/files：255,955／56／47cdbbcc → `DONE_LOCAL`（抓出 RELEASE-STATUS stale 段）
- [x] `CKRS-METHOD-01` CKRS exhaustive brief + JIT O0–O8 → `DONE_LOCAL`
- [x] `CKRS-LANE-01` 3 個原生唯讀子代理並行（K 計畫／藍圖討論／repo+runtime audit）→ `DONE_LOCAL`
- [x] `CKRS-SEARCH-01` exact search ledgers K12 85 hits、AIKD 963 hits → `DONE_LOCAL`
- [x] `CKRS-EXT-01` 2026-11-01 後外部搜尋增量＋反證 → `DONE_LOCAL`（SEARCH_SURFACED only）
- [x] `CKRS-CANON-01` 唯一 `research-report.md` → `DONE_LOCAL`（strict audit 31 locator matches）
- [x] `CKRS-EVID-01` evidence-verify 2 claims → 2 INSUFFICIENT/1 origin → `DONE_LOCAL`
- [x] `CKRS-CHAL-01` O6 challenge（3 candidates → RESISTED）→ `DONE_LOCAL`
- [x] `CKRS-GAP-01` O4 gap→O1b/O3b targeted reread → `DONE_LOCAL`（4 gaps 留 OPEN）
- [x] `CKRS-DELIV-01` PLAN/TASKS/JSON/CSV/manifest → `DONE_LOCAL`（推送前 verify）

## B. K01–K12 研究包（按主計畫逐包）
| ID | 必要 artifact | 依賴 | 本輪狀態 | 剩餘工作 |
|---|---|---|---|---|
| K01 | version-matrix.json | — | PARTIAL_LOCAL | 單一 pin、0.7 provenance、stale doc、adapter/doctor/tests CR |
| K02 | cee-raw.jsonl | K01 | OPEN | 4 strata×2 repeats 三臂、盲評、真 telemetry |
| K03 | aikd-obligations.tsv | K01 | PARTIAL_LOCAL | 原 ZIP、45/32 逐項、三分母/consent/NRTV |
| K04 | corpus-coverage.tsv | K03 | OPEN_GAP | 242 逐 SRC quote/locator/disposition、shard merge/盲評 |
| K05 | retrieval-trials.jsonl | K01 | PARTIAL_LOCAL | QMD models/index、15s/stale/ACL/真 endpoints/Tier2 U1 |
| K06 | context-contract.json | K03,K05 | PARTIAL_DESIGN | minimal vs full 同約束；移除/過期/錯 scope 負例 |
| K07 | jit-state.json | K01,K02,K05 | PASS_STRUCTURAL_LOCAL | 保留 O0–O8 結構 receipt；不等於語義/RRR |
| K08 | prefab-eval.json | K06,K07 | PARTIAL_DESIGN | qualified prefab、跨域 held-out、ACL/到期/真 consumer |
| K09 | claim-ledger.jsonl | K07 | PARTIAL_LOCAL | 真雙 origin、語義 quote、fresh independent RRR |
| K10 | rca-handoff.json | K07,K09 | PARTIAL_DESIGN | 同 repro 隔離假說、FDE consumer raw、typed routing |
| K11 | consumer-receipts.jsonl | K03,K05,K06,K09 | PARTIAL_STRUCTURAL | adapter 0.7 接受或退回 0.6、OIRP/SBB/FDE same-digest 真消費 |
| K12 | research-handoff.json | K02,K04,K08,K10,K11 | NOT_RUN_FOR_V1 | fresh RRR→R0-18；FSAR/Grant 留施工後 |

## C. P0 CR／先決決策（不完成就 HOLD）
- [ ] `CR-K01-01` 裁決 CKRS product pin 0.6.0 vs mounted 0.7.0；同步 profile/adapter/bridge/tests/doctor（或退回 0.6.0 對齊）→ `BLOCKED_OWNER_DECISION`
- [ ] `CR-K01-02` 修正 `AES-CKRS/RELEASE-STATUS.md:25-26` stale 段（保留歷史、不改 bytes）→ `OPEN`
- [ ] `CR-K01-03` 取 0.7.0 來源 commit／同 tree 回歸；否則不得稱功能新版 → `OPEN`
- [ ] `CR-GATE-01` 建 Gate namespace（K-G／R0-G／B-G／E-G）與開號不互認 → `OPEN`
- [ ] `CR-CROSS-01` 1:1 crosswalk K 36 CR vs R0 15 CR vs 藍圖/CORE CR → `OPEN`
- [ ] `CR-R016-01` 補 R0-16 四項子義務並確認 K04/K 計畫對映 → `OPEN`
- [ ] `CR-RRR-01` 訂 RRR 風險分級（Owner 輕薄 vs 高風險雙源/fresh） → `OPEN`
- [ ] `CR-ROUTE-01` 精化 `engineering_fault` 三路重疊，保留 legacy reader/strict migration → `OPEN`

## D. 後續施工前置（未授權）
- [ ] `V1-PRE-01` K01–K11 必要證據齊、QMD/NRTV/telemetry/consumer 有 raw
- [ ] `V1-PRE-02` K12 research handoff → fresh independent RRR → Owner CR → 唯一 AMBP
- [ ] `V1-PRE-03` 同 subject ABAR（12 軸）→ 施工資格 → 正式 Grant
- [ ] `V1-BUILD-01` FDE Execute/Assure/Deliver（3 rounds／2 strategies／UNKNOWN reconcile）
- [ ] `V1-CLOSE-01` 新 FSOC/Oracle/evidence subject、fresh FSAR、真入口/install/rollback/release readback

## E. DoD
- 研究 PLAN：strict audit、manifest、evidence/challenge、gap closure、外部反證、K DAG 全有。
- R0/K 完成：每個 K 包都有 raw receipt、正負例、同 digest consumer、獨立 reviewer；K02/K04/K05/K11 等不得以文件 PASS 代替。
- v1 發布：Owner CR、AMBP、ABAR、Grant、FSAR、真 install/rollback、remote readback 同 SHA；本輪不宣稱。
