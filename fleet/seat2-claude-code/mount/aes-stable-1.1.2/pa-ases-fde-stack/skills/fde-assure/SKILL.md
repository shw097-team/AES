---
name: fde-assure
description: 在受影響施工前確認 expected/fixture/Oracle 與寫域一致，完成後以專案原生測試、fresh-context 反查及必要 exact-set 重判驗收；拒絕缺案、skip、tamper、stale、foreign。當使用者要驗收、要判斷某批結果是否可信時使用。
---

# fde-assure（Assurance 端；成熟測試優先）

## 開工前 readiness
- 用專案原生測試與真實入口確認 expected、fixture、Oracle 與 write scope 一致。
- 需要機械化檢查 bundle／exact set 時：

```text
python -m pa_ases assure-readiness --bundle <bundle> --oracle <oracle.json> --exact <ids> --subject <subject>
```

- 任一必要項缺 → `HOLD`，禁止該切片新效果。

## 完成後判定
- 首選：專案原生測試＋真入口實跑＋fresh-context 反查（新上下文，不承接作者結論）。
- 需要 exact-set 重判時：

```text
python -m pa_ases assure-run     --root <root> --exact <ids>
python -m pa_ases assure-consume --receipt <receipt.json> --exact <ids> --subject <subject> --oracle <oracle.json>
```

- 判準（全部合取）：exact set 與要求完全相等；每案自有 raw 且 `exit == 0`；
  subject tree digest 與本次同件；expected 與凍結 Oracle 相同；
  `skipped`、`expected_echo_only`、tamper、stale、foreign 一律拒。

## 邊界
- 本地結果標 `TEST_ENV_ONLY`；不得自簽正式 verdict，也不得把本地 PASS 說成 J5／正式資格。
- 正式或抗篡改主張只在真正獨立、不可被 Maker 控制的權面成立；沒有就明示限制，
  不自建替代權威、不把簽章當成內容真實。
- 失敗 raw 與未解 finding 原樣保留；不得用新 PASS 掩蓋。
- 證據不跨宿主、不跨版本借用；Work 未證不得借 Codex 的結果。
- v1 A1/A2 pytest summary 規則（尾隨非摘要行拒絕、decorated/ANSI summary 正規化）由
  `pa_ases.assure_v1` 擁有；九閘聚合 receipt 由 `pa_ases.fde_v1.nine_gate_receipt` 擁有。
