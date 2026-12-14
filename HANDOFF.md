# HANDOFF — 給全新 Session

你現在接手的是 **CKRS_AMBP 編制交付**，不是產品施工現場。

## 1. 先讀（10 分鐘）

1. `CLOSEOUT.md`（本 Session 做了什麼、升格了什麼、還缺什麼）
2. `STATUS.md`、`RESUME.md`
3. `CONSTRUCTION-GATE.md`（HOLD；override 機械 OPEN）
4. `openspec/changes/build-ckrs/proposal.md`、`design.md`、`tasks.md`
5. `openspec/changes/build-ckrs/specs/**/spec.md`（32 REQ）
6. `cases/cases.tsv`、`cases/expected-case-ids.json`
7. `sources/CR-register.md`

## 2. 現況一句話

32 條需求、C01–C10 任務、64 案與 native Bundle 均已編制並核證；產品未施工、未採納、未發布。

## 3. 先跑這三條（只讀）

```powershell
cd <path-to-CKRS_AMBP>
openspec validate build-ckrs --strict
python support\verify_ambp.py
git -C ..\repo\CKRS log -1 --format="%H %s"
```

預期：`valid`、`"state": "PASS"`、HEAD 指向 `ambp-2026.12.14-r1` 的 commit。

PA-ASES native 讀回（可選）：

```powershell
$env:PYTHONPATH = "<PA-ASES_PRIVATE>\src"
python -m pa_ases bundle-info --bundle bundle
```

## 4. 下一 READY（三選一，不可混做）

### A. 採納規格（Owner 書面批准）

- 凍結 `openspec/changes/build-ckrs/` 與 64 案。
- 記錄批准者、scope、target、日期；不改 expected。
- 採納後 CR03 才可從 PARTIAL 轉 CLOSED；施工閘門仍需其餘條件。

### B. 施工 C01（另立產品 Mission／Grant）

前置：CR03 產品 repo/target、CR11 license/Loader、CR05 安全差量、CR12 權面。

- 建產品 checkout（**不要**在 `repo/CKRS` 交付 repo 上施工）。
- 依 `tasks.md` C01 walking skeleton；一個 Main、互斥寫域。
- C01 不得改 `openspec/` 或 `cases/`；Builder 不改 oracle。

### C. 補研究（不施工）

按 CR04（Hyperresearch）、CR06（QMD/Docling）、CR07（RAGFlow/既有 KB）、
CR08（RLM）、CR09（長程/背景）、CR10（specialists）逐項做隔離實證；
無 trace／無 raw 不升格。

## 5. 絕對不要做

- 不要因 `bundle/scope_state=OPEN` 就 `pa_ases execute`；先看 `construction-gate.json`。
- 不要把 `evidence/candidate-import` 當 activation；它是 `formal=false` 的證據。
- 不要手改 `bundle.json`、`current.json`、digest、cases expected。
- 不要用 `revise` 改 DAG／HOLD／來源；新 COMPILE 到新目錄。
- 不要把 `history/bundle-v1` 的 `50fd…` 當現行版本。
- 不要在 `repo/CKRS` 做產品施工或放私料；它只是公開交付。
- 不要把外部工具「有 repo」當成「已整合／已驗」。

## 6. 檔案層級

| 層 | 位置 | 用途 |
|---|---|---|
| 主用（本 Mission） | `bundle/`、`openspec/`、`cases/`、`packs/`、`dag.tsv` | 唯一規格／投影／Bundle |
| 證據 | `evidence/`、`sources/`、`research/` | 讀回、追溯、研究 |
| 舊版 | `history/` | v1 審計，不再使用 |
| 候選證據 | `evidence/candidate-import/` | native import 讀回，非產品 |
| 交付 | `../repo/CKRS/` | 公開 redacted 交付 |
| 唯讀原件 | `../source/` | 不得修改 |
| 工作區 | `../work/` | 只放未升格草稿 |

## 7. 交接鎖與續行點

- 現行 Bundle：`9d746a446440a6bf35c4557212d385ecc72d9fab7bb7849b0734598b89d3589a`
- OpenSpec：`build-ckrs`，strict valid
- 公開 content commit：`c53a96ab07443ae1b008c990c798a9f883b9f730`
- 公開 tag：`ambp-2026.12.14-r1`
- 下一個決策不是技術問題，而是 **Owner 是否採納**（CR03）。

## 8. 若 Session 中斷

1. 讀 `CLOSEOUT.md` → `RESUME.md`。
2. 跑第 3 節三條；任一失敗先修復，不要繼續施工。
3. 檢查 `evidence/public-readback.json` 與 GitHub tag 是否同件。
4. 從 `HANDOFF.md` 第 4 節選一個 READY；不要重跑已完成編制。
