# BOOTSTRAP-START

目的：讓下一個合法 Codex Session 在 5 分鐘內定位規格、理解邊界、選出下一 READY。

## 1. 硬邊界

- 本目錄是 **編制交付**，不是 CKRS 產品施工現場。C01–C10 尚未執行。
- 不要把 `bundle/scope_state=OPEN` 當成 Owner 授權；它不是。
- 不要改 PA-ASES、FAR 原件、plugin cache 或其他 Repo。
- 不要把 research 子代理的候選文字升為正式規格或 Owner 明示。

## 2. 讀取順序（只讀）

1. `README.md` → `STATUS.md` → `RESUME.md`
2. `MASTER-BLUEPRINT.md` §0、§2、§5.10、§6、§7
3. `openspec/changes/build-ckrs/proposal.md`、`design.md`、`tasks.md`
4. `openspec/changes/build-ckrs/specs/` 的 32 條 REQ
5. `cases/cases.tsv` 與 `sources/traceability.tsv`
6. `sources/CR-register.md`

## 3. 驗證現況（可重跑）

```powershell
cd <path-to-CKRS_AMBP>
openspec validate build-ckrs --strict
python support\verify_ambp.py
```

預期：`Change 'build-ckrs' is valid`、`"state": "PASS"`。

PA-ASES native 讀回（若要做 Bundle 比對）：

```powershell
$env:PYTHONPATH = "<PA-ASES_PRIVATE>\src"
python -m pa_ases bundle-info --bundle bundle
```

## 4. 下一 READY 的選擇規則

- 若 Owner 要 **採納規格**：只凍結 `openspec/changes/build-ckrs/` 與 exact set，記錄批准；不施工。
- 若 Owner 要 **施工 CKRS 產品**：另立產品 Mission／Grant，先讀 CR01/03/05/11/12，建立真 Repo 目標、
  Loader、license、凍結 cases；依 C01→C02→… 單一 Main、互斥寫域。
- 若 Owner 要 **補研究**：先關 CR04/06/07/08/09/10 的具名證據；不可用工具名冒充已跑。

## 5. 停止條件

- 缺有效 Grant／目標 ref／license／必要原件 → 停止相依效果，保留其他合法工作。
- 任何 digest、exact set、DAG 依賴或 HOLD 不一致 → FAIL-CLOSED，不匯入、不施工。
- 無合法 READY 或重複同一阻斷三次 → 記 `BLOCKED/HOLD` 與精準續行點。
