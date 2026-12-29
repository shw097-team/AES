# 驗收報告（R20 2026-12-08T11:40:01+08:00）

> **現況（R25C，2026-12-09）**：以下 §1–§3 是 R20 歷史報告，主體 `79850e1`、run `47958454241`。現行正式判定仍為 **226/291**、JQ **NOT_PASS**、tasks **0/12**、`PARTIAL_HOLD`；最近受保護交付主體為 `9cdf10a`（tree `cb9f405…`），run 與其他主體見 `delivery/RESUME.md`。最新狀態與外部阻擋以 `delivery/RESUME.md`、`delivery/ACTION-REQUIRED-R25.md` 與 `delivery/KNOWN-LIMITATIONS.md` 為準；本報告不宣稱 PRODUCT_QUALIFIED。

## 1. 受保護狀態

| 項 | 值 |
|---|---|
| 現行 trust-root | `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`（226 案 exact set） |
| 正式 verdict | run **47958454241** PASS，228 checks（= 案例 226 + 2） |
| 候選 | `79850e1ecb96fc270e0a7a1943a74a8954001c34`（session-2026-12-07-flat-v33） |
| 剩餘 | **65**（0 unresolved） |
| JQ | 五維合取 **NOT_PASS**（J1–J4 true，J5 待獨立簽署） |
| ruleset | 28907936 `active`、bypass_actors `[]` |

## 2. Exact set

完整 226 案清單以 `evidence/promotion-226-r2/RESULT-MANIFEST.json` 的 `product_subject.case_details` 為權威；本檔不複製清單，避免再生漂移。

## 3. 本機重判（TEST_ENV_ONLY）

- `evidence/CALIBRATION-R20-LOCAL.json`：226 案全部 exit 0、PASS；
  harness/observed/oracle 的 SHA256 與受保護 manifest 相同；
  exact set 與 run 47958454241 完全相同；
  限制：raw 為本次新執行，不是 run 47958454241 的 artifact bytes。

## 4. 升格能力

- 本 session **未升格**：ruleset 無 bypass，依 Owner 規則不得由 Maker 使用 admin PAT 停用 ruleset。
- 最後一次合法升格證據：`evidence/PROMOTION-RECEIPT-226-R2.json`（7fff1d5 → fb7c1a6，ruleset finally 恢復）。
- 下一次升格需 Owner 的獨立管理面（見 `ACTION-REQUIRED-promotion.md`）。

## 5. 機器證據（可重跑）

- `GUARD-R20.json`：公開唯讀 guard（ruleset/ref/run/attempt/head/name/path）13/13 PASS
- `BINDINGS-R22.json`：32/32 PASS（artifact bytes verified；digest 與 API 相符）
- `STATUS-DRIFT-R20.json`：修正前 24 findings → 修正後 CONSISTENT
- `SLICE-EXIT-AUDIT.json`：0/12 slice 可退出

## 6. 聲明

- VERIFIED：226/291（run 47958454241，228 checks）
- 未完成：65 案（host/人工/獨立裁決/聚合）、OVE、真宿主、交付
- CLOSED：**未成立**；不得宣稱 PRODUCT_QUALIFIED → DELIVERED → CLOSED。

## 7. vN+1 候選（未升格）

- 候選 `78f34ea` 於受保護 run 47987479003 attempt 1 取得 226 案／228 checks PASS（七 required 全 true）。
- raw 與本機重判 226/226 MATCH；同 digest 重建、pytest、chain、install-verify 8/8 與繁中入口實測全 PASS。
- 尚未升格；正式 verdict 仍以第 1 節的 run 47958454241 與 `79850e1` 為準。
