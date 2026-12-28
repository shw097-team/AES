# Proposal — AES v0.9.0 / AMBP 2026.12.21-r10

## 目標

整合 R2-P8 RCA 與全棧 LOOP，完成 OIRP、AIKD、CEE／evidence、SBB、RCA Specialist、strict gate、CKRS handoff/tree pin、host lanes／CI／dogfood，修補 AMBP、AES、AES-PA-ASES、AES-CKRS 並版本化交付。

## 現行定案

- AES `0.7.0`、AMBP `2026.12.21-r8`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）。
- Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`。
- Runtime：`V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 全部 runtime AC `PASS_TESTED`。
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 可選待辦：作品授權維持現狀、外部獨立評測、J5／宿主簽章；不阻斷，不改 ruleset。

## 範圍

- 修補 AMBP r8 sources/Blueprint/OpenSpec/acceptance/bundle/lock/profile。
- 完成三 repo runtime、負測、全量回歸、dogfood、版本化封裝、install/readback 與 GitHub push。
- 保留舊 tags／bytes／歷史 evidence；原始上游唯讀；CEE 固定 `DESCRIPTIVE_ONLY`。


## r9 FSC 全棧閉環升級（2026.12.21-r9）

整合《AES全棧工程閉環_升級藍圖》(AES-FSC-2026.12.21-r1) 與《AES 全棧閉環_升級_討論》：DOP 用途驅動治理、RCC 全域需求閉合、TRC 工具鏈落地義務、EDL 實質進化閉環、JIT 全能力路由、CI 修補與 closure preflight；同一 AES 控制面投影，不新增第四 runtime。AMBP r9、AES 0.8.0、tag v0.8.0、升格主用＋可執行施工；舊 r8/tags/bytes 保留。


## r10 全棧落地（2026.12.21-r10 / AES 0.9.0）

真實安裝與鑑定工具鏈（OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/zizmor 1.33.1/Node 24.24.0/Python/pytest/Git）、TRC execute_qualification_command、RCC closure strict identity、canonical DAG 修補、loop audit 整合與真實缺陷 EDL；消除現行候選/缺口詞樣；history r9 preserved。

## AMBP r11 Proposal: Full-Scope Evidence-Gated LOOP



## AMBP r11 / AES 0.10.0 — FSCL（SBB-FSOC-FSAR）增量

- **FSOC** (`AES_FULL_SCOPE_CONTRACT`) 凍結 20 個 r11 outcomes 與 exact cases；r10 72 REQ/83 tasks 以 `lineage.authority_ref` 繼承，不以 ID prefix 推斷。
- **Authoritative Oracle Lock** (`AES_ORACLE_LOCK`) 綁定 scope digest、typed metrics/op/value/unit 與非數值 expected；下游降級輸出 `ORACLE_DOWNGRADE_DENIED`。
- **SBB-LI** 保留單一 FDE SBB core，Compiler 設計入口與 Execute 施工入口共用決策記錄；`SBB-DECISIONS.json` 三筆決策投影 PACK03/04。
- **JIT/TRC** 對 14 能力 exact-set 由 task features 推導 trigger，raw/consumption receipt 必須存在且 task/digest/kind/effect 相符；install task 不得自我消費。
- **FSAR** 由 distinct context 讀 immutable snapshot，輸出 `AES_FULL_SCOPE_REVIEW`；僅有 findings/verdict，無寫入/Oracle/終態權。
- **Mission Acceptance** `verify_accept` 分離 TASK/PHASE/MISSION；只有真 `AES_VERIFIED_EXECUTION_LEDGER` + FSAR + binding + CAS 可將 Mission 寫 `ACCEPTED`。
- **EDL/DF**：D3 缺失 JIT evidence refs、D4 資格化自我消費為 r11 真缺陷；DF-01..20、FS-01..12、SBB-01..10 皆為可重跑測試。

詳細契約與變更：`AMBP/r11/SELF-CHECK-REPORT.md`、`AMBP/r11/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r11/DESTRUCTIVE-GAP-TESTS.json`。

## AMBP r12 Proposal


## AMBP r12 Proposal



## AMBP r12 / AES 0.11.0 — 完整檢查與缺口修補

- **REQ-AES-093** — FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。
- **REQ-AES-094** — FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。
- **REQ-AES-095** — Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- **REQ-AES-096** — Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。
- **REQ-AES-097** — 單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。
- **REQ-AES-098** — 動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。
- **REQ-AES-099** — SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。
- **REQ-AES-100** — JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。
- **REQ-AES-101** — TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。
- **REQ-AES-102** — EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。
- **REQ-AES-103** — 文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。
- **REQ-AES-104** — AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。
- **REQ-AES-105** — Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。
- **REQ-AES-106** — 版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。
