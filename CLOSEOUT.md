# CLOSEOUT — CKRS v0.6.1 Release, Session Audit, Hygiene & Handoff (2026-12-19)

## 0. 結案摘要

- **Session 狀態：COMPLETE**（v0.6.1 升格、主用發布、main 合併、GitHub Release、GPT zip 上傳、README/AGENTS 重構、工程衛生與移交全部完成）。
- **產品狀態：** CKRS Codex plugin **v0.6.1** — `FORMAL_RELEASED / PRIMARY / CLOSED`，Owner-authorized 2026-12-19。
- **Canonical main commit：** release commit `94fd2956e397abfc0ef6ef06a45bc14b7db0a59a`（tag `v0.6.1` annotated tag object `c592260e4fb7a25575843bc39fdc9b99a0b18fc4`）；後續 readback commit 以 `git rev-parse main` 為準。
- **GitHub Release：** `v0.6.1`，release id `488821603`，https://github.com/shw097-team/CKRS/releases/tag/v0.6.1 ，`draft=false`、`prerelease=false`、Latest。
- **Asset：** `ckrs-0.6.1-skills-plugin.zip`，asset id `904638811`，230,157 bytes，SHA-256 `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad`；下載後 digest/size 驗證通過。
- **Rollback LKG：** 正式 `v0.5.0`（tag/前版 zip/證據保留）；更舊 LKG `v0.3.0` 為歷史。
- **驗證：** product regression **124 passed in 195.83 s**；protocol helpers **6 passed**；fresh review 第 3 輪 **ACCEPT**；official isolated CLI install tree match；LKG v0.5.0 rollback/restore PASS；AMBP compile/selfcheck/import 與 FDE T01–T07 APPLIED。
- **Evidence honesty：** v0.6-vs-Native R1 維持 **`QUALITY_NOT_PROVEN`**（orchestration activation 0/6、contract 0/6、天花板與 5/6 blind leak）；v0.5 public-RFC pilot 維持 **`COST_FAIL`**；v0.3.0 v2 為凍結歷史；v0.4.1 為單任務範圍。**未執行新 held-out Native A/B；不宣稱全球品質、速度或 2–4× 成本優勢。**

## 1. Owner 授權（2026-12-19）

> 你把CKRS v0.6.1的zip產出，供用戶對GPT的CKRS外掛程式進行升級；
> 你使用憑證把CKRS v0.6.1升格為主用並發布，併入MAIN，連帶把zip和相關測試證據也上推；
> 然後把REPO首頁的README和AGENTS，進行CKRS v0.6.1對應的完整重構升級。
> 你必須檢查本SESSION的執行內容，過審的項目是否已經「從候選升格為主用」&「上推、併入主MANI和本地指定資料夾」?或是有被錯誤放進「可棄層 或 候選層」?
> 你必須進行本SESSION的完整本地「工程衛生整理」，對執行過程產生的相關檔案進行適當的歸位，或符合生命週期的刪除。
> 你最後必須進行本SESSION的完整「結案、移交」，並產出完整CLOSEOUT和HANDOFF，讓我能在全新SESSION繼續執行未完的項目。

## 2. Session 內容與升格稽核

| 過審／本 session 項目 | 最終位置與狀態 | 層級判定 | 誤置檢查 |
|---|---|---|---|
| v0.6.1 實作、Skills、gates、protocol、tests | `main`（合併 `feat/ckrs-v0.6.1-gates-2026.12.19`）與 release commit `94fd295` | **主用／正式 release** | 正確；未留在候選/candidate 文件或可棄層 |
| v0.6.0 candidate 實作 | 已包含在 v0.6.1 branch/main 歷史；原 feature branch 保留 git 歷史 | 歷史基線 | 未以 v0.6.0 文件名冒充最新版 |
| v0.6.1 候選 status | 已由 `candidate_release` 升格為 `formal_release` / `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES` | **正式發布** | 正確；plugin/CLI/tests 一致 |
| GPT zip | `releases/ckrs-0.6.1-skills-plugin.zip`、workspace `releases\`、GitHub Release asset `904638811` | **正式交付／公開 asset** | 正確；三處 SHA-256 相同 |
| Release evidence（AMBP、protocol、fresh review、RCA、logs） | `research/v0.6.1-orchestration-gates-2026.12.19/` | **正式 evidence 層** | 正確；RCA/架構報告已由 workdir 複本提升入 repo evidence |
| RCA / arch-fit / control reports | repo `research/v0.6.1-orchestration-gates-2026.12.19/process/` + workspace 研究目錄 | **版本證據／研究歷史** | 不再只留在可棄 workdir；repo 內有正式副本 |
| `README.md` / `AGENTS.md` | 完整重構為 v0.6.1 正式主用版本（含 release 事實、限制、commands、repo map、rules） | **主線文件** | 正確；v0.5 candidate 註記已清除，歷史文件保留 |
| 本地 `ACTIVE-CKRS-AMBP.json` pointer | `current_product_release` 更新為 v0.6.1；`previous_product_release` = v0.5.0 | **本地主用 pointer** | 已校正；不再指向 v0.5.0 |
| v0.6-native / v0.6.1 feature worktrees | 合併入 `main` 後移除；branch/tag/commit/證據保留 | 歷史分支 | 無未合併成果留在 detached/候選 worktree |
| Additive `profiles/web-muse` | 外部 merge 已先存在於 `main`（`124a9b5`）並隨 release main 保留 | 附加 profile | 未覆蓋、未當成 CKRS 核心變更 |
| 本地指定資料夾 | canonical `product\CKRS-c01`、workspace `releases\ckrs-0.6.1-*` / snapshot | **本地主用／交付** | 已複製 zip/receipts/logs/probe/snapshot |

**稽核結論：** 本 session 過審項目已由候選升格為主用並併入 `main`，已推送 GitHub，zip 與證據已進 repo＋GitHub Release＋workspace `releases`；未發現仍只留在可棄層或候選層的必要交付。

## 3. Release 驗證

- `version`：`0.6.1`、`formal_release`、`PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`、`runtime_dependency_on_pa_ases=false`。
- Plugin tree SHA-256：`3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`；source/extracted/installed match。
- Package manifest SHA-256：`400ae96a136b00e7291aa6bbf69540d2dc74ce9d90c7c342f5e36f98e916161f`；package report SHA-256：`e449b479aaabd53509e1b8e8fff5f15cb2a23390084c6e2181049c90b3812537`。
- Pytest log SHA-256：`021cee97f9568d9b71cdc394596063339679de2f1e82000ee10aa26f2f5445c3`（124 passed）。
- `releases/ckrs-0.6.1-release-receipt.json` 內含 artifact、verification、evidence_status、GitHub release/asset 與限制。
- Fresh review：rounds 1/2 的 P1/P2 fail-open 修補並回歸；round 3 ACCEPT。

## 4. 本地工程衛生

- 合併後移除兩個已完成 worktree：
  - `work\ckrs-v061-full-upgrade-2026.12.19\product`（v0.6.1 feature）
  - `work\ckrs-v06-native-orchestration-2026.12.19\product`（v0.6.0 candidate）
- 清理暫存／快取共 **11,041,211 bytes**：session `ptmp`、workspace `ptmp`、release package scratch、isolated install probe runtime、`__pycache__`/`.pytest_cache`/`.search-batch-*` 等。
- 將 pre-release 中間日誌與 feature-branch readback 歸檔至 `work\ckrs-v061-release-2026.12.19\archive\feature-upgrade-session\`；正式證據留在 repo `research/v0.6.1-orchestration-gates-2026.12.19/` 與 `releases/`。
- Release scripts/raw logs 留在 `work\ckrs-v061-release-2026.12.19\`；歷史 v0.5/v0.6 與 frozen evidence 未改動。
- 無 credential、token 或 askpass helper 留在 repo/workdir；目錄樹無 plugin `__pycache__`。
- 詳細報告：workspace `work\ckrs-v061-release-2026.12.19\HYGIENE_REPORT.json` 與 repo `research/v0.6.1-orchestration-gates-2026.12.19/process/release-hygiene-report.json`。

## 5. 未完成事項／下一步

- **無未完成的 v0.6.1 發布、合併或交付項目。**
- 未來若要宣稱品質勝過 Native，需新開版本與 pre-registration：先 E0 4 題 micro-pilot 驗 capability/treatment/blind/budget/ceiling，再 E1 16 題 held-out paired 評測；不得改寫 R1 凍結資料或 protocol。
- License 仍待 Owner 選定；維持 `LICENSE-PENDING.md` / `NOTICE.md`。
- 任何後續功能變更以 `main` 為新基線，另開 feature branch、更新 version/evidence/release docs，不得重寫 tag `v0.6.1`/舊證據。
