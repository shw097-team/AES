# Owner Authorization — AES AMBP v0.5.0 / 2026.12.20-r5

| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-20（Asia/Taipei） |
| 授權對象 | `AES_Workspace/AES` 的 AMBP 主用基線與候選交付 |
| 授權依據 | Owner 2026-12-20 本回合直接指示：依前回合 r2 方案升級、自檢、修補 AMBP，並將修補後新版 AMBP 直接升格／授權／宣達為「主用＋可執行施工」；授權憑證推送 `shw097-team/AES` |
| Product version | `0.5.0` |
| AMBP revision | `2026.12.20-r5` |

## 1. 狀態語義（不得合併）

| 欄位 | 裁定值 |
|---|---|
| Governance / AMBP status | `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` |
| Runtime implementation status | `V040_RUNTIME_BASELINE_R2_TARGET_PLANNED` |
| Qualification / evidence scope | `TEST_ENV_ONLY`；`host_authenticity_verified=false` |
| Formal release | `NOT_AUTHORIZED` |
| PA-ASES | `PRODUCT_HOLD`／J5 pending |
| CKRS / AES license | `PENDING` |

本授權只把 **AMBP 規範、契約、施工階段與驗收計畫**升格為主用定案，讓工程團隊可直接施工；它不把 `R2-P0..R2-P8` runtime 宣稱已完成，不把 `aes version=0.5.0` 當作 native E2E 已通過，也不授權正式 release、解除 HOLD/license 或更改原始上游。

## 2. 授權範圍

1. 依 `research/aes-global-integration-2026.12.20-r2/research-report.md` 更新 AES AMBP：版本 `0.5.0`／`2026.12.20-r5`、`sources.json`、四份 Blueprint、OpenSpec、acceptance、CR register、Owner authorization 與現行文件。
2. AMBP 必須自足內嵌 r2 的原始意圖、設計原意、R1–R14、全部 vNext 契約、狀態權威、命令介面、enforcement matrix、R2-P0..R2-P8 與 P7-PG 施工計畫、驗收門檻、限制與 Open Owner Decisions；外部研究連結只作 provenance，不承載唯一規範內容。
3. 以 PA-ASES Blueprint Compiler 重編 `AMBP/bundle` 並更新 `core/AES.lock.json` digest；更新 profile 版本與 native-plan claim 的誠實邊界，但保留既有 v0.4 可執行契約與全部測試回歸。
4. 保留 v0.3.0／v0.4.0 的歷史 commits、授權與 evidence 不改寫；本輪產物另存於版本化 evidence／`upgrade-2026.12.20-v05/`。
5. 執行完整 pytest、E2E、doctor、manifest、secret scan、fresh-context review、RCA／修補／回歸；驗證後 commit 並以 Owner 既有本機憑證推送 `shw097-team/AES` main，憑證只在本機 helper 記憶體使用，不入 repo、log、argv 或報告。

## 3. 不變邊界

- 單一 Owner；Main 是唯一 canonical writer；Maker／fresh reviewer／protected verifier 分離；不新增第四 plugin、runtime、常駐 scheduler、第二 Goal/Plan 或第二 canonical writer。
- 原始 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 永遠唯讀。`AES-PA-ASES` 與 `AES-CKRS` 已完成 P-1 凍結，保留 baseline commit/tree/tag/inventory；後續升級只能在副本另開 candidate branch／candidate version，不改原始上游、plugin identity、baseline tag 或公開散布。
- CKRS `v0.5.0` 是唯一整合基線；`v0.6.1`／`v0.6.2` 只作失敗反例與 legacy 稽核，不得作 active baseline／fallback／部署候選。
- Owner 已撤回前版相對優勢比較需求與原意；AMBP、profile、CEE 與現行文件不得恢復該需求；CEE `claim_scope` 固定 `DESCRIPTIVE_ONLY`。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、formal release `NOT_AUTHORIZED` 全部保留。
- R2-P0..R2-P8 的實作、原生 adapter／worktree／grant gate、真 E2E、promotion、P8 方法與 CI 硬化均為 `PLANNED` 或另案，不得因本 AMBP 授權而宣稱 DONE／PASS_TESTED。

## 4. Open Owner Decisions（r2 §8；本輪未代決）

1. 是否啟動 R2-P0..R2-P7 runtime 施工、candidate branch／version 命名與預算。
2. 是否接受 CLI-mediated 為 machine-enforced、native direct 為 `UNENFORCED_NATIVE_DIRECT`；若要不可繞過，是否另案核准既有 host/plugin hook 或 sandbox。
3. Promotion Gate：何時、以何證據由 Owner 明示更新 main pin／profile／lock／baseline tag；本授權不自動通過。
4. R2-P8（OIRP／AIKD／SBB／RCA／CEE 強化、hash-pinned CI）是否納入後續施工；不阻擋核心 P0–P7。
5. 真 E2E 的授權任務、來源、時間與成本上限；缺 host telemetry 時記 `UNKNOWN`，不補 0。

## 5. 證據與簽章

本檔記錄 Owner 指示與 AMBP 主用授權，不偽造密碼學簽章；不代替 PA-ASES/CKRS 原權面、J5、license 或正式 release 裁決。
