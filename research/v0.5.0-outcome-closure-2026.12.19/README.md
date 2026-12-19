# CKRS v0.5.0 Outcome-Driven Closure — Candidate Evidence

狀態：**v0.5.0 candidate / 104 tests passed / review P0-P1 closed /
package+LKG rollback passed / public-RFC pilot COST_FAIL（原目標未達）**。

- Product code commit: `d54ab3b6bb69684e973498ca2c909b4fc4caf596`
- Branch evidence commit at execution: `2e682754d7a6c983b83853c46d145f41552ea034`
- Plugin tree SHA-256: `cd64938f76e484c4585b9b1f2d41a2864efcbc476d4dd3b70ac1887d727ae778`
- AMBP v1 digest: `0901a1a64d50e4472f71df797116f9df65c3fc5b3efeb22f8308d6b389497e44`
- Regression: 104 passed (`evidence/full-pytest-final-receipt.json`)
- Candidate package: 48 files / 207,160 bytes / SHA-256
  `69113b831dc95256fc09e567ce0db30d50021827a13daec2371c5e55eb4b9136`
- Audit calibration on v0.4.1 reports: `evidence/audit-calibration/summary.json`

## Public RFC dev pilot（2026-12-19，r3）

4 個既有 formal-v2 dev-split public-RFC 題（S1-02、S2-03、S3-02、S4-03）
× 2 臂 × 1 repeat = 8 格，2 位 fresh-context 盲評。8 格有效、無
sandbox infrastructure 錯誤、runtime probe 通過、CKRS usage 4/4、Native 0/4。

**Pilot verdict：`COST_FAIL`（原目標未達，不能宣稱全面勝過 Native）。**

| Gate | 結果 |
|---|---|
| wall ≤1.5× | **FAIL**：CKRS/Native = 1.7285× |
| main tokens ≤2.0× | **FAIL**：3.0561× |
| aggregate tokens ≤2.0× | **FAIL**：3.1428× |
| 兩裁判平均分皆高於 Native | **FAIL**：J1 31.75 vs 32.0；J2 31.5 vs 31.75 |
| 偏好票數 CKRS > Native | **FAIL**：4 vs 4（tie 0） |
| CKRS critical errors = 0 | PASS：0（Native 亦 0） |
| required points covered | 兩臂兩裁判皆 17/17 |

兩位裁判一致偏好 CKRS 的 S1-02、S2-03，但偏好 Native 的 S3-02、S4-03。
根因主要是 CKRS skill／工具回合數（20–29 次 vs Native 4–16 次）造成累積
輸入 tokens 遠高於預算；S3/S4 另顯示跨 RFC 延伸與負面測試覆蓋不足。

- 完整結果：`ab_rfc_pilot_2026-12-19/results/AB_RESULT.md`、
  `result.json`、`RCA_RESULT_V05.md`
- Pilot 協議與凍結 manifest：`ab_rfc_pilot_2026-12-19/`
- 執行前 RCA（r1/r2 中止與 sandbox 修正）：`results/RCA_PRE_R3.md`
- **v0.6 建議（本次未實作）**：短題 O0–O2 fast path、合併工具呼叫、工具回合
  budget、保持規範強度但減少重讀，並在 false-premise／engineering 題補
  跨 RFC 替代防護與 negative tests。

## 變更

`report-audit`（deterministic dimension/locator/source coverage audit）、
`coverage_obligations` in brief、conditional `--strict-coverage` skill flow、
OpenSpec v0.5 delta、version 0.5.0。

## 不宣稱

- v0.5 未在原定成本預算內勝過 Native；本 pilot 未達效能目標。
- v0.4.1 的 SUNF-VNMCE 單題任務級 PASS 與 v0.5 的 RFC pilot COST_FAIL
  是不同範圍證據，不得互相取代或外推。
- v0.5 不是正式 release；v0.3.0 tag、v0.4.1 證據與凍結 v2 evidence 未改。
