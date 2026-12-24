---
name: fde-sbb
description: SBB（Search Before Build）runtime：以 Named→Selected→Qualified→Active 分離技術准入，按需評估既有工具與外部替代，不自動安裝、不宣稱全部工具已准入。
---

# fde-sbb（Search Before Build，R2-P8 runtime）

## 原則
- 先找既有 native／已安裝工具／已核准 repo，再考慮外部替代，最小 glue 優先，自建只在有證據缺口時。
- 四狀態嚴格分離：**Named**（被提及）→ **Selected**（候選）→ **Qualified**（通過硬 gate）→ **Active**（已授權使用）；Named ≠ 已安裝，安裝 ≠ 有效。
- 每工具需 per-need grant、版本 pin、license 檢查、smoke／exit 證據與 rollback；禁止自動下載 latest 或全域安裝。

## 流程（DISCOVER / ADMIT / REASSESS）
1. **DISCOVER**：從 mission 約束與 need 出發，列官方版本／release／issue、獨立用例、license、maintainer、security、平台／離線、成本、fit。
2. **ADMIT**：hard gates（授權、license、信任、可運行、可回滾、符合 objective）不過即拒；缺證據標 UNVERIFIED，不自行補。
3. **FAR**：只在重大缺口時做深層查找，保留來源與日期。
4. **REASSESS**：版本／風險／新 native 能力出現時重評，淘汰已冗餘者。
5. 輸出 `SBB-DECISIONS.tsv`（tool、state、version/pin、license、smoke、exit、fallback、decision）；交回 Main 由 grant 決定是否使用。

## Runtime API

`pa_ases.sbb` 提供 `new_ledger`、`discover`、`select`、`qualify`、`activate`、`reassess`、`reevaluate`、`rollback`、`write_decisions`；嚴格拒絕跳階、缺 pin/license/smoke/exit/grant 與任何自動安裝副作用。

v1 shared SBB 決策 registry 與 Compiler/FDE 同 digest 雙消費契約由 `pa_ases.sbb_v1`
擁有（`validate_decision`、`validate_registry_collection`、`verify_dual_consumption`、
`validate_trc_install`）；AES 只保留介面與 release gate。
