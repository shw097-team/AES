# TASKS — AES-PA-ASES Blueprint Compiler R0（研究）

> `DONE_LOCAL`＝本輪有 receipt；`PARTIAL`＝有現況／局部但缺口；`BLOCKED_*`＝需 Owner CR／raw；施工類全部 `BLOCKED_NOT_AUTHORIZED`。不把研究 receipt 當正式 RG／ABAR／FSAR。

## A. 本輪已完成
- [x] `BC-ENV-01` AES/CKRS version、doctor、loop status、manifest verify → `DONE_LOCAL`（CKRS `BINDING_MISMATCH` 保留）
- [x] `BC-ENV-02` PA repo HEAD／status／tags／plugin-dist 版本與 ZIP SHA；PA CLI 0.1.0 → `DONE_LOCAL`
- [x] `BC-ENV-03` mounted PA 0.5.0/0.4.0 與 local 0.4.0/0.2.0 逐檔 bytes 比對、skills/reference 同 hash、metadata-only 判定 → `DONE_LOCAL`
- [x] `BC-ENV-04` pre-existing dirty compiler.py diff／HEAD vs worktree SHA／mtime，不修改 → `DONE_LOCAL`
- [x] `BC-METHOD-01` CKRS exhaustive brief＋jit-init O0–O8；BC12 34 hits／OIRP 721 hits exact ledgers → `DONE_LOCAL`
- [x] `BC-LANE-01` 3 原生唯讀子代理（BC 主計畫／Compiler+完整架構／PA+AES現況）→ `DONE_LOCAL`
- [x] `BC-EXT-01` 2026-11-01 後外部研究增量＋反證（SUPPORT only）→ `DONE_LOCAL`
- [x] `BC-CANON-01` canonical `research-report.md` strict audit → `DONE_LOCAL`
- [x] `BC-EVID-01` evidence-verify 2/2 INSUFFICIENT（7 records→1 origin）、challenge 4 candidates RESISTED → `DONE_LOCAL`
- [x] `BC-GAP-01` O4 4 gaps→O1b/O3b 定向重讀 → `DONE_LOCAL`
- [x] `BC-DELIV-01` PLAN/TASKS/DAG/CSV/ledger/reverse audit/manifest → `DONE_LOCAL`

## B. BC01–BC12 工作包
| ID | 必要 artifact | 依賴 | 本輪狀態 | 下一步 |
|---|---|---|---|---|
| BC01 | capability-map.tsv | 無 | PARTIAL／INSUFFICIENT | 解 version labels vs 0.4.0/0.2.0 bytes；找 0.5.0/0.4.0 source/tests/ZIP；處理 dirty |
| BC02 | responsibility.tsv | BC01 | PARTIAL | 真 host Goal/Plan/lane/worktree raw 與 orchestrator overlap |
| BC03 | intent-atoms.jsonl | BC01,BC02 | PARTIAL | 全 Owner corpus atoms/conflict/retract 語義；角色負例 |
| BC04 | knowledge-handoff.json | BC03,K03,K09 | BLOCKED | CKRS 版本／QMD／NRTV；同 digest OIRP consumer；SUPPORT 不升格 |
| BC05 | sbb-decision.json | BC01,BC04 | PARTIAL | 同一 decision ID/digest PACK03/04/TRC；無 Grant NO_INSTALL |
| BC06 | bundle-diff.json | BC03,BC04,BC05 | PARTIAL | 六 payload／`bundle.json` control／舊 reader／delta／tamper 負例 |
| BC07 | domain-profiles.tsv | BC06 | PARTIAL | CLI/Web/RAG/plugin/brownfield 五 fixture及 MUST/SHOULD/MAY |
| BC08 | context-contract.json | BC02,BC06,BC07,K06 | PARTIAL | JIT 十欄／安全/rollback/AC 漏項負例；Skill progressive |
| BC09 | prefab-register.json | BC08,K08 | OPEN | Prefab lifecycle／跨域 held-out／expiry／真 consumer |
| BC10 | cee-ledger.json | BC08,BC09,K02 | OPEN | 預註冊 Native/r12/candidate 同 task/model/budget；缺測 null |
| BC11 | admission-matrix.json | BC06,BC08,K09 | BLOCKED | ABAR 12 軸／fresh raw reviewer／同 digest／revocation／C08 |
| BC12 | canonical report+handoff | BC01–BC11 | NOT_RUN_FOR_V1 | 合 CR/反證/SBB/TRC/106；fresh RRR；只交 R0-18 |

## C. 優先 CR／決策
- [ ] `CR-BC01-01` 釘 product/artifact/ZIP SHA/runtime tree/mount cache/AES binding 六欄；修正 0.5.0/0.4.0 vs 0.4.0/0.2.0 錯位 → `BLOCKED_OWNER_DECISION`
- [ ] `CR-BC01-02` 0.5.0/0.4.0 只有 metadata cache：取得真 source/tests/scripts/ZIP/commit 或保留 0.4.0/0.2.0 標籤 → `OPEN`
- [ ] `CR-BC01-03` pre-existing dirty compiler.py 走 Owner 授權 feature＋review＋tests 或 rollback；不得直接認定 canonical → `BLOCKED_OWNER_DECISION`
- [ ] `CR-BC05-01` 版本化 SBB `consumers` 雙寫：Compiler PACK03/04＋FDE TRC same digest；legacy reader → `OPEN`
- [ ] `CR-BC06-01` r12 六 payload exact schema1 相容；`discovery.json` 不 optional 誤判；`revision.json` 不偷塞第七 member → `OPEN`
- [ ] `CR-BC08-01` JIT context 十欄保真；刪 safety/rollback/Oracle 分母負例 → `OPEN`
- [ ] `CR-BC10-01` CEE descriptive/E0–E3；缺 telemetry null；配對 held-out 才量 → `OPEN`
- [ ] `CR-BC11-01` ABAR pre-grant 與同 digest；舊 ABAR 撤；RRR/ABAR/FSAR 分層 → `BLOCKED_OWNER_DECISION`
- [ ] `CR-BC11-02` 106=14 active+92 inherited 口徑；新舊映射不縮分母 → `OPEN`
- [ ] `CR-BC11-03` `K03/K06/K08/K09/K02` 局部 input 與父 R0 gate 分欄；R0-16 子義務補 4 → `OPEN`
- [ ] `CR-BC12-01` Gate namespace：`RG-BCxx` vs `G-BCxx` vs `K-Gxx` vs `R0/R/E`；同號不可互認 → `OPEN`
- [ ] `CR-BC12-02` 17 P0 BC-CR 與 machine_summary.open_p0 5 項 crosswalk → `OPEN`
- [ ] `CR-BC12-03` 保持現有 GitHub required checks 名不變、不新增 required identity → `OPEN`

## D. 後續施工（未授權）
- [ ] `BC-PRE-01` BC01–BC11 必要證據齊＋BC12 fresh RRR
- [ ] `BC-PRE-02` Owner CR → 正式唯一 AMBP → fresh ABAR（12 軸）→ Grant
- [ ] `BC-BUILD-01` FDE 有界 Execute/Assure/Deliver；UNKNOWN reconcile；3 rounds/2 strategies
- [ ] `BC-CLOSE-01` 新 FSOC/Oracle/evidence subject、fresh FSAR、真入口/install/rollback/remote readback

## E. DoD
- R0 研究：strict audit、manifest、证据 axes、challenge、gap closure、外部反證、BC DAG 與 PLAN/TASKS 皆齊；狀態可為 LIMITED，但不假 COMPLETE。
- BC 完成：每 BC 有 raw receipt、source locator、同 subject digest、正負例、consumer、獨立 reviewer；不得使用舊 r12 或 0.5 metadata 當 PASS。
- 施工／Release：Owner CR、唯一 AMBP、ABAR ACCEPT、Grant、fresh FSAR、真 install/rollback/readback；本輪未做。
