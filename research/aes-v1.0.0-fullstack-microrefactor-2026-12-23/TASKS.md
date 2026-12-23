# TASKS — AES v1.0.0 R0（可執行清單）

> 狀態用語：`DONE_LOCAL`＝本輪實際完成並有收據；`PARTIAL`＝已有研究但缺 raw/實作；`OPEN`＝未做；`BLOCKED`＝需 Owner CR/外部證據。施工類任務全部 `BLOCKED_NOT_AUTHORIZED`。

## A. 本輪已完成（研究任務）
- [x] `R-ENV-01` 掛載 AES 0.11.0 / CKRS 0.7.0，跑 version/profile/doctor，保存 JSON → `DONE_LOCAL`（doctor 暴露 mismatch）
- [x] `R-ENV-02` `aes loop status`、manifest verify、全量 pytest → `DONE_LOCAL`（277 passed/2 skipped；903 verified）
- [x] `R-METHOD-01` CKRS exhaustive brief + JIT DAG O0–O8 → `DONE_LOCAL`
- [x] `R-SOURCE-01` 建立 11 份來源文件＋10 卷教程 hash/line inventory → `DONE_LOCAL`
- [x] `R-LANE-01` 3 個原生唯讀子代理並行分析（主文件／三核心藍圖／CORE+repo）→ `DONE_LOCAL`
- [x] `R-EXT-01` 2026-11-01～12-23 web_search 外部研究＋反證 → `DONE_LOCAL`（SEARCH_SURFACED only）
- [x] `R-CANON-01` 單一 `research-report.md` → `DONE_LOCAL`（strict audit 通過）
- [x] `R-EVID-01` `evidence-verify`（2 claims → 2 INSUFFICIENT/1 origin, LIMITED）→ `DONE_LOCAL`
- [x] `R-CHAL-01` O6 challenge（release 授權查詢，3 candidates，0 matched → RESISTED）→ `DONE_LOCAL`
- [x] `R-GAP-01` O4 真實缺口觸發 O1b/O3b 定向重讀 → `DONE_LOCAL`（4 gaps 留 OPEN 記錄）
- [x] `R-DELIV-01` PLAN/TASKS/JSON/CSV/evidence-ledger/reverse-audit + manifest verify → `DONE_LOCAL`（待 O8 後最終 manifest）

## B. R0 關閉（優先排序）
| ID | 任務 | 依賴 | 交付／驗收 | 負例 | 狀態 |
|---|---|---|---|---|---|
| R0-01 | 補 Owner chronology/authorization raw | 無 | source-authority-intent register；exact quote+sha | 舊新衝突/撤回混同、缺 raw | PARTIAL |
| R0-02 | 完整 tree/ABI/AC/ruleset/106 outcomes readback | 無 | inventory＋remote readback | 漏 SHA/tree/ruleset/7 advisory | PARTIAL |
| R0-03 | 真 Codex+Flash host/model/provider matrix | 無 | host raw receipt 或明確 LIMITED | fixture 冒充 host | BLOCKED（缺 raw telemetry） |
| R0-04 | Native overlap／責任 audit | 01,02,03 | KEEP/REUSE/EXTEND/REJECT register | 第二 ACTIVE plan／重複 executor | PARTIAL |
| R0-05 | RRR/ABAR/FSAR admission & invalidation graph | 04 | stage admission/invalidation contract | stale receipt 重用 | PARTIAL（待實作） |
| R0-06 | CKRS 六能力/CLI 相容 matrix + pin 裁決 | 02,03 | version/pin/compat receipt；schema 對齊 | 0.6/0.7 雙載、假 fallback | PARTIAL（mismatch OPEN） |
| R0-07 | AIKD raw/NRTV + 45 REQ/32 drift 閉合 | 01,06 | semantic ledger、replacement verdict | 刪源仍命中、PARTIAL 冒充 replacement | OPEN |
| R0-08 | AES-KB/PKW/Code KG ACL/locator | 07,06 | ACL/lineage test + 增益負例 | 越權、無 lineage | PARTIAL |
| R0-09 | AMBP 四 PACK/六 payload/OIRP mapping | 01,05,07 | compatibility+migration design | 缺 payload/破舊 schema | PARTIAL |
| R0-10 | SBB design-time + TRC dual consumer | 02,09 | decision ID/digest 真消費 receipt | 未 qualify 冒充 ACTIVE | PARTIAL |
| R0-11 | Execute/Assure/Deliver 實裝/回滾計畫 | 05,10 | 真安裝/入口/readback/rollback 規格 | package/CI 綠冒充 install | PARTIAL |
| R0-12 | bounded root-cause contract | 11,06 | R0–R3 routing + UNKNOWN matrix | UNKNOWN 盲重試 | PARTIAL |
| R0-13 | JIT Context/Skill/Harness/no-overlap | 04,06,08 | projection/trigger/fallback contract | 裁剪硬約束、假並行 | PARTIAL |
| R0-14 | Verified Prefab lifecycle | 13 | version/expiry/負例/consumer | 一例通用/stale 重用 | PARTIAL |
| R0-15 | FSOC/Oracle/fresh reviewer contracts | 05,11,12 | exact cases+positive/negative+FSAR | self-review/A1A2 偽摘要 | PARTIAL |
| R0-16 | 242 SRC semantic adjudication + 補 4 子義務 | 07,08,10 | 242-row semantic ledger | 漏 disposition、機械覆蓋冒充語義 | OPEN |
| R0-17 | CEE descriptive/held-out/telemetry baseline | 03,13,14,15 | prereg 三臂、raw metrics、null 政策 | 缺測填 0、相對優勢硬門 | OPEN |
| R0-18 | 單一報告 → fresh RRR → Compiler handoff | 09,10,11,12,14,15,16,17 | one canonical report + RRR ACCEPT | 同作者/stale digest | PARTIAL |

## C. P0 先決決策／CR（先於任何 v1 施工）
- [ ] `CR-01` 裁決 CKRS 0.6.0 product pin vs 0.7.0 mounted；更新 profile／adapter／bridge／doctor／tests（不得只改 README）→ `BLOCKED_OWNER_DECISION`
- [ ] `CR-02` 建立 Gate namespace（R0/R/B/E 分開）→ 解 G01–G12 同號不同義
- [ ] `CR-03` 做 15 項 `CR-R0` vs 20 項 `CR_OPEN` vs CORE 22 項 crosswalk；指定 owner/deadline
- [ ] `CR-04` 補 R0-16 四項子義務 ID（K/BC/FDE/CORE 各一），維持 18×4 守恒
- [ ] `CR-05` 明文口徑：106 committed universe=14 active+92 inherited；不寫「本輪 FSAR 逐條審 106」
- [ ] `CR-06` 明定 RRR 輕重分級（Owner 要求輕薄研究 vs 高風險雙源／反證）
- [ ] `CR-07` R0-03/07/16/17 缺件包對應 consumer 封鎖清單與可降級範圍

## D. 後續工程（唯讀研究授權範圍外；全部等待 Owner CR + ABAR）
- [ ] `V1-CORE-01` 實作 RRR／ABAR stage admission 與 grant 前置（先測試 fail-closed）
- [ ] `V1-CORE-02` 同一 Reviewer capability 四 profiles（RRR/ABAR/TASK_PHASE/FSAR）
- [ ] `V1-CORE-03` Thin Commander adapter（不建第二 planner/scheduler）
- [ ] `V1-CORE-04` Plan proposal-only L2 role；`aes_plan_author.toml` 最後才條件式加入
- [ ] `V1-CKRS-01` K01–K12 相容矩陣與版本單一 pin
- [ ] `V1-BC-01` BC01–BC12；OIRP/AMBP 六 payload/delta/impact/traceability
- [ ] `V1-BC-02` SBB 一份決策雙 consumer（版本化，不破舊 reader）
- [ ] `V1-FDE-01` FDE-01–FDE-12；Execute/Assure/Deliver/RCA 九閘門
- [ ] `V1-EVID-01` 新 AMBP r13、FSOC/Oracle、v1 evidence、fresh FSAR、真安裝/回滾/readback
- [ ] `V1-RELEASE-01` 只有全部 release gate PASS + Owner release grant 才 tag/release

## E. 完成定義（DoD）
- 研究 PLAN：唯一 canonical report + audit + manifest + evidence/challenge + gap closure。
- R0 完成：R0-01..18 全數有 raw/負例/consumer/fresh RRR，無 OPEN blocking CR。
- v1 施工：AMBP r13 + fresh ABAR + Grant + 新 FSOC/Oracle + fresh FSAR + 真宿主證據。
- Release：Owner 另行 release grant；remote tag/release/assets/CI readback 同 SHA；不由本研究預先宣稱。
