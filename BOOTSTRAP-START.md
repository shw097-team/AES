# BOOTSTRAP-START

目的：讓下一個合法 Codex Session 在 5 分鐘內定位規格、理解邊界、選出下一 READY。

> **Historical AMBP r2 bootstrap (read-only).** C01–C10 were APPLIED and the
> current product is `plugin-dist/ckrs` v0.2.1. `construction-gate.json`,
> `support/`, C01 READY text and `CONSTRUCTION-GATE.md` below are retained as
> history only; they are not the current execution entry. Current entry:
> `STATUS.md`, `README.md`, `HANDOFF.md`, `RESUME.md`.

## 1. 硬邊界

- 本目錄是 **可施工 AMBP**，不是產品施工完成品。C01–C10 尚未執行。
- `bundle/scope_state=OPEN` 只是機械編譯；施工授權看 `construction-gate.json`（READY）。
- 不要直接跑 `pa_ases execute`／`import`；用 `support/construction_execute.py`／`formal_import.py`。
- 不要把 `evidence/candidate-import`（formal=false）當 activation。
- 不改 PA-ASES、FAR 原件、plugin cache 或其他 Repo。

## 2. 讀取順序（只讀）

1. `README.md` → `STATUS.md` → `RESUME.md`
2. `CONSTRUCTION-GATE.md`、`construction-gate.json`
3. `openspec/changes/build-ckrs/proposal.md`、`design.md`、`tasks.md`
4. `openspec/changes/build-ckrs/specs/` 的 32 條 REQ
5. `cases/cases.tsv`、`sources/traceability.tsv`、`sources/intent-map.tsv`
6. `sources/tooling.candidates.tsv`、`sources/pins.json`
7. `sources/CR-register.md`

## 3. 驗證現況（可重跑）

```powershell
cd <path-to-CKRS_AMBP>
openspec validate build-ckrs --strict
python support\verify_ambp.py --public
python support\verify_ambp.py --selftest
# 私有 AMBP 專用：python support\construction_entry.py --root .
```

預期：`valid`、`"state": "PASS"`、`negative_cases` 全拒、`next_task: C01`。

## 4. 下一 READY

- **C01**：建 CKRS private plugin walking skeleton（manifest、marketplace、Loader、Skill invocation）。
- 寫域與退出見 `openspec/changes/build-ckrs/tasks.md` C01。
- C01 不得改 `openspec/`、`cases/`、`bundle/` 或 gate；Builder 不改 oracle。
- 產品 Mission 另立；本 AMBP 不代跑 C01。

## 5. 停止條件

- 缺有效 approval／formal root／subject 同件 → 停止相依效果。
- 任何 digest、subject、exact set、DAG、gate 不一致 → FAIL-CLOSED，不匯入、不施工。
- 無合法 READY 或同一阻斷三次 → 記 `BLOCKED/HOLD` 與精準續行點。
