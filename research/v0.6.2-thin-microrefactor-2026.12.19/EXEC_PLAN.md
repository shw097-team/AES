# Exec Plan — CKRS v0.6.2 薄化與微重構

狀態：COMPLETE（V62-T01..T08 APPLIED；LOOP 3 上限；詳見 evidence process）

## 核心 DAG

| ID | 任務 | 依賴 | 寫入範圍 | 驗證 |
|---|---|---|---|---|
| T00 | 基線調查、既有 evidence/AMBP/FDE 工具與 seam 盤點 | - | 本 work dir only | baseline facts + commands |
| V62-T01 | 以 CKRS + Blueprint Compiler 編譯 AMBP 並自檢修補 | T00 | `sources.json`, `ambp/`, `ambp-root-final/` | bundle digest、四 PACK、selfcheck |
| V62-T02 | FDE routing atomic→research gate | V62-T01 | brief/orchestration route seam + Skills + `test_v062_routing.py` | targeted tests + real CLI |
| V62-T03 | full orchestration 成本治理與 closeout 去重 | V62-T02 | brief/orchestration cost seam + search-batch + config + `test_v062_cost.py` | budget/wave/closeout tests |
| V62-T04 | normative-strength 交付前檢查 | V62-T03 | audit seam + `test_v062_normative_strength.py` | adversarial modal tests |
| V62-T05 | 可鑑別評測協議/tools 更新 | V62-T04 | `research/v0.6.2-discriminating-eval-2026.12.19/` | calibration/ceil/judge-bundle tests |
| V62-T06 | 文件、版本候選、完整回歸與真實入口 | V62-T05 | docs/version/metadata + existing test adjustments | full pytest + protocol tests + CLI version |
| V62-T07 | fresh-context review → RCA → 修補 → 回歸 | V62-T06 | review/RCA/acceptance evidence | round1/round2 + final regression |
| V62-T08 | 證據封存、hygiene、push/readback | V62-T07 | `research/v0.6.2-thin-microrefactor-2026.12.19/` + push | remote branch match |

## Loop policy

- Loop 1：實作與 targeted tests，先取得真實 RED→GREEN。
- Loop 2：fresh review findings 的 RCA／修補，最多處理同根因兩種策略。
- Loop 3：最終回歸／驗收／push；仍失敗則 HOLD 並保存 raw，不超過 3 輪。
