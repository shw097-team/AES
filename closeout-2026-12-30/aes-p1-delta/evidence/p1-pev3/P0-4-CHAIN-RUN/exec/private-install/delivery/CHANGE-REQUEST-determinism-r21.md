# CHANGE REQUEST · 可重建的 bundle / dist 身分（R21）

> **R23 更新：SUPERSEDED。** 已改用加法式設計：保留既有 `bundle_digest`/`dist_digest`（含 `created_at`，凍結 harness 不變），另加穩定的 `content_digest`（排除時間與 digest 欄位），並移除 `discovery.json` 的 `discovered_at`。以受保護 harness 重跑 **226/226 PASS**，無需修改 harness 或凍結資產。證據：`CONTENT-IDENTITY-R23.json`。以下原 CR 保留為歷史。


狀態：**PROPOSED · 未套用**（需獨立 authority 核准；Maker 不得自行修改受保護 harness 或核心身分語意）。
基準：product `5f09d33`、trust-root `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`、正式 226/291。

## 1. 問題

`bundle_digest` 與 `dist_digest` 都把 `created_at` 納入雜湊，因此同一輸入重跑會產生不同身分：

| 重跑 | 結果 |
|---|---|
| B5 自舉（同一 vN） | 舊 vN+1 `c9a8bf9f…` → 新 `cb8eba15…`，兩次都 PASS_LOCAL |
| `compile` 兩次 | 修正前 digest 不同；修正後 `f36956cc…` 相同 |

影響：功能可重建，但不可宣稱「同 digest 重建」、位元級重現，或以 digest 判斷兩次建置是否等價。

## 2. 提案（content-v2）

新增 `digest_scheme: "content-v2"`：

- digest payload 排除 `bundle_digest`/`dist_digest` 與 `created_at`；
- 無 `digest_scheme` 的舊 bundle/manifest 仍以 legacy 公式驗證（向後相容）；
- 未知 scheme 一律拒收（fail-closed）；
- `revision.json` 不再寫入 `created_at`（時間由 `bundle.json.created_at` 承載，且不參與 digest），使 revision 成員 bytes 可重現。

## 3. 精確變更

產品（3 檔 + 1 測試）：

- `src/pa_ases/bundle.py`：`digest_payload`/`compute_digest`；`build_bundle` 加 scheme；`validate_bundle` 改用 `compute_digest`。
- `src/pa_ases/compiler.py`：`revise` 移除 revision record 的 `created_at`、加 scheme、改用 `compute_digest`。
- `src/pa_ases/deliver.py`：`dist_digest_payload`/`compute_dist_digest`；`build_dist`、`install`、`verify_install` 全部改用 scheme-aware 計算。
- `tests/test_determinism.py`（新）：compile/revise/dist 兩次同 digest、legacy 仍可驗、未知 scheme 拒收、tamper 拒收、created_at 不影響 digest。

受保護 harness（2 處）：

- `qualification/product/harness.py` 約 line 637：手動重算 dist digest 時依 `digest_scheme` 排除 `created_at`。
- 同檔約 line 4083（BX04）：同樣 scheme-aware 重算。

完整 diff：`evidence/HARNESS-R21.diff`、`evidence/PRODUCT-R21.diff`；測試檔：`evidence/test_determinism.py`。

## 4. 相容性與遷移

- 既有 bundle（含 trust-root 內 `e2972882…`）與既有 dist 仍可驗證，不需重封裝。
- 新 bundle/dist 使用 v2；舊證據的 digest 不變。
- 若未來要「同一版本必須同 digest」，需在交付流程額外綁定 scheme 與 digest；本 CR 只讓相同輸入可重現，不改變版本字串。

## 5. 驗證（已實跑）

| 檢查 | 結果 |
|---|---|
| 產品全套測試（含 7 個新測試） | 66 passed, 2 skipped |
| `compile` 兩次 | 同 digest `f36956cc…` |
| 未改 harness + v34 候選 | **FAIL 2/226**（BX04、PB-G06） |
| 改 harness（副本）+ v34 候選 | **PASS 226/226** |

證據：`evidence/DETERMINISM-R21-EXPERIMENT.json`、`repro-226-r21/`、`repro-226-r21b/`。

## 6. 風險與回復

- 風險：身分語意變更；任何依賴「digest 包含時間」的外部流程需確認（目前未發現）。
- 回復：revert 本 CR 兩個 commit；舊格式不受影響；產品可回到 `5f09d33`。

## 7. 核准與執行（必要）

1. 獨立 authority 審查本 CR 與 diffs。
2. 在受保護面套用 harness 變更並更新 freeze/manifest（新的 CR digest）。
3. 以 v34 候選走正式 promotion（規則見 `ACTION-REQUIRED-promotion.md`）。
4. 以正式 run 重新裁定受影響資格；Maker 不以本地 PASS 代替。

## 8. Maker 邊界

本 CR 只存在於工作區與證據目錄；受保護 harness 與產品均未變更。Maker 不自行核准、不自行升格、不以本地 226 PASS 宣稱正式資格。
