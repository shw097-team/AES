# CKRS v0.5 Outcome-Driven Closure Goal

## 目標

以 v0.4.1 SUNF-VNMCE 任務級 A/B 通過證據與盲評弱點為基礎，在不改
v0.3.0 凍結證據與 v0.4.1 成果下，補齊報告引文／來源覆蓋稽核與缺口
閉環，形成 v0.5 candidate；完成 AMBP、實作、回歸、獨立審查、交付與
隔離 A/B，並將全部證據推送 GitHub。若未達預算／品質目標，保留反證與
限制，不假稱成功。

## 最終狀態（2026-12-19）

- **交付／工程驗收：COMPLETE** — v0.5 AMBP、104 tests passed、fresh
  review P0/P1 closed、native install 讀回與 LKG 0.4.1 rollback 通過。
- **公開 RFC 多題 pilot：`COST_FAIL`（原效能目標未達）** —
  4 dev tasks × 2 arms × 1 repeat、2 位 blind judges；所有有效性 gates
  通過（8/8 valid、無 infrastructure errors、runtime probe ok、usage
  audit CKRS 4/4 / Native 0/4）。
  - wall 1.7285×（門檻 1.5×）→ FAIL
  - main tokens 3.0561×（門檻 2.0×）→ FAIL
  - aggregate tokens 3.1428×（門檻 2.0×）→ FAIL
  - 兩裁判平均分：J1 CKRS 31.75 vs Native 32.0；J2 31.5 vs 31.75 → FAIL
  - task preferences：CKRS 4 / Native 4；critical errors 0/0
- **結論**：v0.5 不能宣稱在極簡短 prompt 下全面勝過 Native；已保留全部
  反證、RCA 與 v0.6 建議，並封存／推送證據。

## 非目標

- 本輪不實作 v0.6，也不修改 v0.3.0 tag、v0.4.1 結果或凍結 v2 evidence。
- 不把單題 SUNF pass 或本次 4 題 dev pilot 外推為正式 held-out benchmark。
