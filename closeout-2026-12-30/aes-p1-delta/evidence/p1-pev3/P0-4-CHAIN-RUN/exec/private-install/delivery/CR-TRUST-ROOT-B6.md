# CR · Trust-root 受控升格（e15c284 → ea7f9a9）｜192 案 + 產品修補

## 1. 差量（固定 SHA）

| 項 | 值 |
|---|---|
| 現行 trust-root | `e15c28432887607878e10ef1fea9e37f8f758422`（86 案，run 47834842228 PASS） |
| 候選 trust-root | `03035379407ed3d0504c76127ec7cbd9b026dfa0`（分支 `tr-product-subject-b5`） |
| 父提交 | `e15c284…`（合法 fast-forward，無 merge） |
| 對應產品候選 | dispatch 時以 flat 分支 head 指定（`session-2026-12-07-flat-*` 的 head；權威值見 dispatch payload 與 manifest）；權威值見 `RESULT-MANIFEST.candidate_sha` |
| 變更 | `qualification/product/{harness.py,oracle.json,observed.json}`、`b2/runner/protected_qualify.py` 的 `PRODUCT_THIN` 由 86 擴至 185 |

產品側（候選 commit 內）：
- `assure.consume` 拒收空 expected exact set（`EXPECTED_EXACT_EMPTY`）。
- `assure.run_exact_set` 將 raw 寫入 `raw/<run_id>/`，後續 run 不得覆寫先前（含失敗）raw。

## 2. 校準（本機，全部以新版程式）

- Harness：**2 次全量 192/192 PASS**；獨立重跑 `observed` **0 差異**。
- Flat 候選模擬（LF、CI 結構）：harness PASS；受保護入口 verdict=PASS。
  - required_checks：candidate_map / metamorphic / structural / behaviour / extended_calibration / product_subject 全 True。
- 驗收器負測（前批已建立）：control 接受、9/9 攻擊全拒。
- 產品測試：59 passed / 2 skipped。
- 明細：`evidence/CANDIDATE-150-CALIBRATION.json`。

## 3. 影響

- 升格後正式覆蓋 **192 / 291**；其餘 **99** 案維持 NOT_EXECUTED（清冊 `delivery/REMAINING-COVERAGE.md`）。
- 舊 86 案 summary 會被新 exact-set 正確拒絕（fail-closed）。

## 4. 回復

- trust-root 退回 `e15c284…` 即完全復原；候選分支與 commit 全部保留。

## 5. 執行狀態

**未執行。** 本無人值守 session 沒有「真正隔離且具平台權限的管理面」，
依 Owner 預授權條款不得自行解除信任根；已保留現行保護，改以
`delivery/ACTION-REQUIRED-trust-root-b6.md` 交付受控升格步驟。
