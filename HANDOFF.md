# HANDOFF — 給全新 Session

你接手的是 **CKRS_AMBP r2 可施工藍圖**，不是產品完成品。

## 1. 先讀（10 分鐘）

1. `STATUS.md`、`RESUME.md`
2. `CONSTRUCTION-GATE.md`（READY；C01）
3. `openspec/changes/build-ckrs/proposal.md`、`design.md`、`tasks.md`
4. `openspec/changes/build-ckrs/specs/**/spec.md`（32 REQ）
5. `cases/cases.tsv`、`sources/traceability.tsv`、`sources/intent-map.tsv`
6. `sources/tooling.candidates.tsv`、`sources/pins.json`
7. `sources/CR-register.md`

## 2. 現況一句話

檢查修補、r2 Bundle、正式匯入與 C01 READY 已完成；C01–C10 產品未施工，G05–G08 未驗。

## 3. 先跑這四條（只讀）

```powershell
cd <workspace>\CKRS_AMBP
openspec validate build-ckrs --strict
python support\verify_ambp.py --source-root ..\source
python support\verify_ambp.py --selftest
python support\construction_entry.py --root .
```

預期：`valid`、PASS、7 負測全拒、`next_task: C01`。

## 4. 下一 READY：C01

- 寫域：`AGENTS.md; README.md; plugin-dist/ckrs/; .agents/plugins/; config/ckrs/`
- 退出：真私人成員、真 skill invocation、REQ01/02/03/26 初次 raw；不得以 skeleton 為完整產品。
- 使用 `support/construction_execute.py`；`ckrs_registry.py` 先以 fail-closed placeholder 擋住。
- C01 不得改 `openspec/`、`cases/`、`bundle/`、gate 或 expected。

## 5. 絕對不要做

- 不要直接 `pa_ases execute/import`：native 不讀 gate、product_root 預設 PA-ASES、approval-only 也 formal。
- 不要因 `scope_state=OPEN` 就執行；gate 才是授權。
- 不要手改 `bundle.json`、`current.json`、digest、subject、cases。
- 不要用 `revise` 改 DAG／HOLD／來源；新 COMPILE 到新目錄。
- 不要宣 C01–C10、G05–G08 或正式發布 PASS。

## 6. 檔案層級

| 層 | 位置 | 用途 |
|---|---|---|
| 主用 | `bundle/`、`openspec/`、`cases/`、`packs/`、`dag.tsv` | 唯一規格／投影／Bundle |
| 施工 | `construction-gate.json`、`support/construction_*.py` | 機器和入口 |
| 證據 | `evidence/`、`sources/`、`research/`、`approvals/`、`snapshots/` | 讀回、追溯、研究、授權 |
| 舊版 | `history/` | 舊 bundle 審計，不再使用 |
| 公開 | `../repo/CKRS/` | redacted 投影 |

## 7. 交接鎖

- Bundle：`2026.12.14-ckrs-2` / `0bf8feec32e1ee54ae15daade5bb6cfce5eb435b9daf82c6858bbe18a8822069`
- subject：`57490ce5e750dd6eb9e4ffd95ec6cc9db0894f5d22ee8c790fd2d8d79a65d5df`
- formal root：`formal-roots\ckrs-ambp-2026.12.14-r2`（formal=true, scope OPEN）
- product checkout：`product\CKRS-c01`（product/c01, f5299d7 / ffb2e5f）
- 下一 READY：C01

## 8. 若 Session 中斷

1. 讀 `RESUME.md`。
2. 跑第 3 節四條；任一失敗先修復。
3. 檢查 `evidence/public-readback.json` 與 GitHub 是否同件。
4. 從 C01 續行；不要重跑已完成編制。
