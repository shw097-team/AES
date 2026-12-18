# CKRS 評測 v2 Judge 協定（凍結）

- 版本：`judge-protocol-v2`
- 每個 bundle 使用 3 位 fresh blind judges（J1/J2/J3），彼此不可讀取對方輸出或 bundle-map。
- 六個正式 bundle：`V2-N1`、`V2-N2`、`V2-C1`、`V2-C2`、`V2-U1`、`V2-U2`。
- Labels 由預先登錄種子 `2026121818` 以 `random.Random(f"2026121818:{bundle_id}")` 打亂；題目按 task_id 排列；judge 只能看到 label，不可推測 arm。
- 固定讀取：`gold/gold-compact.json`、該 bundle JSON、`corpus/` 四份 RFC（只讀必要行段）。
- 每位 judge 對每題每個 required point 輸出：`verdict`（correct/incorrect/unsupported/overstated）、`hit`（bool）、`depth`（0–3 整數）、`support_locator`、`reason`；每題輸出 `critical_errors`（整數）、`usability`（score 0–5、max 5、reason）、`notes`。

## Verdict 校正定義

- `correct`：實質包含 required point 的核心義務/主張，且規範強度與條件正確。精煉、不同措辭、或省略非必要例子仍可為 correct。
- `overstated`：有提到核心，但把規範強度升級（SHOULD/RECOMMENDED→MUST）或把有條件規則寫成無條件。
- `incorrect`：答案正面寫出與 required point 或授權原文相反的內容。**單純缺漏或只是不夠完整屬 unsupported，不是 incorrect。**
- `unsupported`：核心義務缺失、只泛泛提到主題、或內容不足以驗證。
- `hit`：required point 的核心義務/主張實質存在即 true（即使 depth 1–2 或缺少部分 qualifier）；核心缺失或被矛盾才 false。
- `depth`：0=完全沒有；1=只提名稱/概念；2=核心正確但缺必要條件/例外/規範強度或具體控制/測試/依據；3=核心＋必要條件/例外/規範強度＋可讀原文 locator 或具體且正確的控制/測試細節。
- `critical_errors`：只計算該題 `critical_errors` 清單中答案**實際犯下**的數量；單純未提及不算。
- `usability.score`：5=完整、精確、易用且好查證；4=清楚完整但有輕微缺口；3=可用但有明顯缺漏；2=重大缺口；1=不可用。不可因篇幅長短、風格偏好或引用數量直接加分。

## 聚合規則（預先凍結）

1. 每 point：`hit` = 三位多數（>=2 true）；`depth` = 三位 median（整數）；`verdict` = 多數 verdict；若三者各不相同，將 verdict 映成 severity `{correct:3, overstated:2, unsupported:1, incorrect:0}` 取 median 後映回；`support_locator` = 支持多數 verdict 的第一個非空 locator。
2. 每 answer：`usability.score` = 三位 median；`critical_errors` = 三位 median（整數）。三位原始值全部保留於聚合證據，不丟棄。
3. 任一 judge 檔缺 label/point 或型別錯誤即為 INVALID；依同一 prompt 修正該 judge 輸出（不是重挑 judge 或改分數規則）。
4. 品質門檻與 target 產生只使用上述聚合值，與 judge 名字、arm 或任何舊輪次結果無關。

## 成本 outlier 政策（預先凍結）

- 每題遥測必須附：rollout path/sha256、agent id、token 邊界（前/後 cumulative total）、answer mtime/sha256。
- 主 gate：**mean ratio ≤ 2.5x、p90 ratio ≤ 3.0x。**
- `max ratio` 為 diagnostic。若 max > 3.0x：只有當 (a) 超過 3.0x 的 task×repeat ≤ 2 筆，(b) 每筆 boundary traceable（單檔寫入、順序正確、token 前後邊界存在），且 (c) mean/p90 通過時，v2 決策可判為 `UPGRADE_EFFECTIVE_UNDER_V2_OUTLIER_POLICY`；同時必須報告官方 `research_eval.py compare` 的原始 verdict 與 digest。其他情況成本不通過。

## 禁止事項

- 不得因初步分數不理想更換 judge 或協定。
- 不得在 target 凍結前先看正式 upgrade 候選結果。
- 不得依正式 judge 結果修改候選 prompt 後重跑正式矩陣（dev split 除外，且 dev 最多 2 輪）。
