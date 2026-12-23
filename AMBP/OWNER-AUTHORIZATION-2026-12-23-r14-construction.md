# OWNER-AUTHORIZATION — AES v1.0.0 AMBP r14 施工授權（2026-12-23）

## 權威來源（Owner 本次對話最新明確指令，逐字引用）
> 用戶授權：
>
> 你使用憑證把「升級新版AMBP」升格為授權可施工，連帶把相關測試證據也上推；
>
> - 你必須進行本SESSION的完整本地「工程衛生整理」，對執行過程產生的相關檔案進行適當的歸位，或符合生命週期的刪除。
>
> - 你最後必須進行本SESSION的完整「結案、移交」，並產出完整CLOSEOUT和HANDOFF，讓我能在全新SESSION繼續執行未完的項目。

## 授權決議
- 將 AES v1.0.0 AMBP r14 由 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` 升格為 **`AMBP_AUTHORIZED_FOR_CONSTRUCTION`**。
- Owner 授權下一 SESSION 的 Main 以本 r14 AMBP 為唯一施工定案，依 `WORKSTREAMS.tsv`/`dag.tsv` 進入 AES v1.0.0 全量施工（不可 MVP／sample／切片／縮 scope）。
- 授權使用本機 GitHub repo 憑證，把本次升格、相關測試證據、delivery receipts、CLOSEOUT/HANDOFF 上推至 `https://github.com/shw097-team/AES` 的 research 分支 `research/aes-v1.0.0-ambp-r14-2026-12-23`。

## 施工授權範圍與不可變量
- 全量 obligators：130 REQ（r12 106 + v1 24）、208 DAG、228 AC、78 具名工作包（R0 18、E/K/BC/FDE/CORE 各 12）+ 11 gates、229 canonical tools、30 ADR、20 CR。不得縮減、移除、降級為 optional。
- 單一 Owner／Main 唯一 canonical writer；唯一 Mission terminal = `orchestrator.verify_accept(MISSION)`；No fourth runtime/planner/scheduler/daemon；resume 不重置；UNKNOWN 先 reconcile；3 rounds／同根因 2 strategies。
- 施工順序：G00..G06（藍圖編譯/審查/准入）→ E01..E12（工程實作，E01 依 G06/T204）→ G07（Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E；依 G06+E11+E12）→ G08 → G09 → FINAL。
- 施工前仍須依 AMBP 流程取得/留存正式 ABAR／Mission Grant／Lease／Effect 收據與 P0 CR gate 關閉證據；不得以本授權跳過 CR-V1-01..20 的 gate 義務。
- 不改歷史 tags／ZIP bytes／evidence，不改 main，不建 tag/Release，不改 ruleset；憑證僅記憶體使用，secret scan 0 findings。

## 誠實邊界
本授權只代表 Owner 授權「以 r14 AMBP 進行全量施工」。**不代表 v1.0.0 runtime 或 Release 已實作、已完成或已發布，也不是 host attestation**。本地一切收據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。
