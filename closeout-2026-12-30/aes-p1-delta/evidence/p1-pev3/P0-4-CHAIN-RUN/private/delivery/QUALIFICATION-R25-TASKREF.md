# R25 TaskRef 完整 Product-Scope 資格（2026-12-09）

## 結果

- Candidate：`candidate-r25-taskref` @ `c86e658234d050f2262f52d8ac030074f9b6503d`
- 受保護 run：`48101949380` attempt 1
- Scope：`product-r25-taskref`
- Verdict：**PASS**；226 案、`product_subject.required=true`、`ok=true`、`required_checks_ok=true`、0 rejected
- JQ：J1/J2/J3/J4 全 true；J5 仍待獨立 authority 簽署

## 新產品接縫

`pa_ases execute --registry <project registry.py>` 讓新專案 DAG 使用專案自帶的 TaskRef，不再被固定 S01-S12 限制。

實際 bmk 新專案：

- bundle `1f743c3b74a9af8d4dfd1aa27ec4e779dad36f7f312a62daf52f0afee5cb6a7e`
- T01/T02/T03 全部 APPLIED
- 產物 `bmk.py`、`tests/test_bmk.py`、`README.md`
- A1-A3 測試 3/3 PASS

證據：`delivery/NATIVE-TASKREF-BMK-R25.json`、`evidence/NATIVE-TASKREF-BMK-R25.json`。

## 未完成

- J5 獨立簽署。
- 226 之外六十五項逐案裁定。
- Chat/Work 真宿主使用。
- `pa-ase/qualified` required check 與正式 promotion。
