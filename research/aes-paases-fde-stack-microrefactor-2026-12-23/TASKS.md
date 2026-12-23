# TASKS — AES-PA-ASES FDE Stack R0（研究）

> `DONE_LOCAL`＝本輪有 receipt；`PARTIAL`＝有現況／局部但缺口；`BLOCKED_*`＝需 Owner CR／raw；施工類全部 `BLOCKED_NOT_AUTHORIZED`。研究 receipt 不當正式 RG／ABAR／FSAR／Grant。

## A. 本輪已完成（DONE_LOCAL）

- [x] `FDE-ENV-01` AES 0.11.0/r12、loop `STRUCTURAL_PASS_ONLY`、manifest 903 verified、doctor 回 CKRS `BINDING_MISMATCH` → `DONE_LOCAL`
- [x] `FDE-ENV-02` PA-ASES HEAD `cca5fbe…`、PA CLI 0.1.0、plugin-dist Compiler 0.4.0／FDE 0.2.0、ZIP SHA `8df9acbd…` → `DONE_LOCAL`
- [x] `FDE-ENV-03` mounted FDE 0.4.0 vs local 0.2.0 逐檔 SHA 比對；skills/refs 同、無 runtime → `DONE_LOCAL`
- [x] `FDE-ENV-04` pre-existing dirty `compiler.py` +6 行、HEAD/worktree hash、保留未動 → `DONE_LOCAL`
- [x] `FDE-METHOD-01` CKRS brief→jit-init O0–O8；FDE-12 27 hits、RCA 1488 hits → `DONE_LOCAL`
- [x] `FDE-LANE-01` 3 原生唯讀子代理（主計畫／藍圖與前案／PA repo＋runtime）→ `DONE_LOCAL`
- [x] `FDE-EXT-01` 2026-11-01 至 12-23 外部研究增量＋反證（SUPPORT only）→ `DONE_LOCAL`
- [x] `FDE-CANON-01` canonical `research-report.md`、strict report audit → `DONE_LOCAL`
- [x] `FDE-EVID-01` evidence-verify 2 claims/8 records→1 origin/2 INSUFFICIENT；challenge 4 candidates RESISTED → `DONE_LOCAL`
- [x] `FDE-GAP-01` O4 四個 gaps→O1b/O3b 定向重讀；殘餘 gaps 保留 OPEN → `DONE_LOCAL`
- [x] `FDE-PLAN-01` FDE01–12 DAG、PLAN/TASKS、coverage/current-state matrices → `DONE_LOCAL`
- [x] `FDE-DELIV-01` source/evidence manifests、ledger、reverse audit、manifest verify → `DONE_LOCAL`

## B. FDE01–FDE12 工作包

| ID | 必要 artifact | 依賴 | 本輪研究狀態 | 下一步 |
|---|---|---|---|---|
| FDE01 | `fde-source-map.tsv`、`baseline-pin.json`、`source-locator-ledger.jsonl` | 無 | PARTIAL_LOCAL／版本 P0 | 六欄釘清；FDE 0.4 exact source/tests/ZIP 或 0.2 label；dirty 不清理 |
| FDE02 | `native-overlap.tsv`、`duplicate-authority-negative.jsonl` | FDE01,Core02 | PARTIAL | 真 host child/time overlap/worktree raw；唯一 writer/terminal 負例 |
| FDE03 | `rca-routing-contract.json`、`case-studies/`、`rca-counterevidence.tsv` | FDE01,K08,BC11 | PARTIAL | typed trigger、unknown→CKRS C08、同 repro 單變因；SPEC/CODE/TOOL/INTENT 分流 |
| FDE04 | `effect-state-machine.json`、`crash-matrix.tsv`、`raw-negative/` | FDE01,Core03 | PARTIAL | Grant/lease/fence 正反例；UNKNOWN reconcile、APPLIED idempotent、NOT_APPLIED once |
| FDE05 | `task-context-contract.json`、`native-host-receipts/` | FDE02,FDE04,BC08 | PARTIAL | JIT 十欄約束零漏；≤3 active child；disjoint worktree；Skill progressive raw |
| FDE06 | `trc-qualification-matrix.tsv`、`tools-register.json` | FDE01,BC05 | PARTIAL | 同 SBB decision digest 於 PACK03/04＋FDE TRC；selected!=installed |
| FDE07 | `execute-case-ledger.jsonl`、`behavior-readback/` | FDE03–06 | PARTIAL | 代表性 business slice RED→GREEN＋真入口 readback；fixture echo 無效 |
| FDE08 | `assurance-tracking.tsv`、`parser-fix-proposal.diff`、`raw-attacks/` | FDE04,FDE07,BC06 | PARTIAL_OPEN_P0 | A1/A2 正反例、exact subject/Oracle/case/raw/exit；保留舊 cases |
| FDE09 | `review-handoff.json`、`review-attacks.jsonl` | FDE08,Core07,BC11 | BLOCKED | 解 CKRS binding；fresh RRR→ABAR 12 軸→Grant；施工後另 FSAR |
| FDE10 | `delivery-trace.jsonl`、`install-readback.json`、`rollback-receipt.json` | FDE07–09 | PARTIAL | 真授權目標 install、入口 invoke、readback、LKG；不用舊 r12 probe |
| FDE11 | `prefab-validity.jsonl`、`cee-descriptive-ledger.json` | FDE03,FDE07,FDE10,K10 | OPEN | 跨域 held-out prefab；matched telemetry；缺測 null、描述性不作 superiority gate |
| FDE12 | `canonical-fde-research.md`、`risk-register.tsv`、`handoff-manifest.json` | FDE01–11,Core12,K12,BC12 | NOT_RUN_FOR_V1 | 上游證據與 Owner CR；本輪僅交 R0 子域輸入 |

## C. 優先 CR／決策

- [ ] `CR-FDE-01` 版本六欄、FDE 0.4.0 label vs local 0.2.0／ZIP bytes；Owner 指定真實 artifact → `BLOCKED_OWNER_DECISION`
- [ ] `CR-FDE-02` 取得 FDE 0.4.0 full source/tree/tests/ZIP/commit，或改回可驗 0.2.0 label → `OPEN`
- [ ] `CR-FDE-03` tag immutable vs force-update 文字衝突；採 no-force/new-version → `BLOCKED_OWNER_DECISION`
- [ ] `CR-FDE-04` typed RCA routing；unknown 根因才 CKRS C08；禁止猜根因 → `OPEN`
- [ ] `CR-FDE-05` SBB 同 `decision_id/digest` 於 PACK03/04 與 FDE TRC readback；legacy consumer 負例 → `OPEN`
- [ ] `CR-FDE-06` FSAR A1/A2 parser 正反例；不更窄 regex、不用摘要冒充完成 → `OPEN`
- [ ] `CR-FDE-07` Grant/lease/fence＋AES 唯一 effect 權威；UNKNOWN crash matrix → `OPEN`
- [ ] `CR-FDE-08` 真 Native host child/worktree/time overlap raw；無即 SERIAL_NATIVE／LIMITED → `OPEN`
- [ ] `CR-FDE-09` RRR/ABAR/FSAR 分層與 fresh reviewer／同 digest／撤銷 → `BLOCKED_OWNER_DECISION`
- [ ] `CR-FDE-10` 106 committed universe＝14 active＋92 inherited；新 v1 REQ mapping 不縮分母 → `OPEN`
- [ ] `CR-FDE-11` 真目標 install/entry readback/LKG；不用舊 r12 probe → `OPEN`
- [ ] `CR-FDE-12` CEE / matched telemetry；缺測 null，非同 task/model/budget/held-out 不比較 → `OPEN`
- [ ] `CR-FDE-13` 保持 GitHub required check identity；不更名、不新增 required → `OPEN`
- [ ] `CR-FDE-14` dirty `compiler.py` 保留；Owner feature CR 或 rollback；不 reset／commit → `BLOCKED_OWNER_DECISION`

完整風險：`FDE-CR01–32`（P0 22／P1 10）＋`FDE-RCR01–09`（P0 5／P1 3／NONBLOCKING 1）＝**27 P0、13 P1、1 非阻斷**；`plan-machine-summary.json` 的 `open_p0` 只列 13，不能漏帳。

## D. 後續施工（全部未授權）

- [ ] `FDE-BUILD-01` Owner CR → 唯一 AMBP → fresh ABAR 12 軸 → AES Grant → `BLOCKED_NOT_AUTHORIZED`
- [ ] `FDE-BUILD-02` bounded Execute/Assure/Deliver（≤3 輪、同根因 2 策略）→ `BLOCKED_NOT_AUTHORIZED`
- [ ] `FDE-BUILD-03` UNKNOWN→readback reconcile、APPLIED idempotent、NOT_APPLIED once → `BLOCKED_NOT_AUTHORIZED`
- [ ] `FDE-BUILD-04` 真產品隔離 install/entry/readback/rollback LKG → `BLOCKED_NOT_AUTHORIZED`
- [ ] `FDE-BUILD-05` fresh FSOC/Oracle/FSAR、唯一 verify_accept(MISSION)、另 release grant → `BLOCKED_NOT_AUTHORIZED`

## E. DoD

- R0 研究：strict audit、manifest、evidence axes、challenge、gap closure、外部反證、FDE01–12 DAG、PLAN/TASKS 齊；狀態可 `LIMITED`，不得假 `COMPLETE`。
- FDE 包完成：每 RG 有 exact raw、source locator、同 subject/digest、正反例、consumer 與獨立 reviewer；不得用 mounted metadata、dirty file 或舊 r12 冒充。
- 施工／Release：Owner CR、唯一 AMBP、ABAR ACCEPT、Grant、fresh FSAR、真 install/rollback/remote readback；本輪未做。
