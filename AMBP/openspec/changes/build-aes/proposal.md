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

