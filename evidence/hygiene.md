# Engineering Hygiene — 2026-12-14

範圍：本 Session 在 `<workspace>` 產生的檔案。

## 1. Before → After

| 位置 | Before | 判定 | After |
|---|---|---|---|
| `work/scratch-openspec/` | OpenSpec 格式 test fixture（17 檔） | 可重建、無證據價值 | **刪除** |
| `work/build/gen_ambp.py` | 產生器本體 | 可重現交付，應保留 | **升格**至 `CKRS_AMBP/support/generate_ambp.py` |
| `work/build/__pycache__/` | bytecode | 可重建 | **刪除** |
| `work/research/` | 空目錄 | 無內容 | **刪除** |
| `work/` | 只剩空殼 | 保留為未來工作區 | 新增 `work/README.md` |
| `CKRS_AMBP/candidate-root/` | candidate import | 證據，不是產品 | **歸位**至 `evidence/candidate-import/` |
| `repo/CKRS/candidate-root/` | 同上 | 同上 | **歸位**至 `evidence/candidate-import/` |
| `CKRS_AMBP/history/` | v1 bundle + import | 舊版審計 | **保留**（不再使用） |
| `%TEMP%\ckrs-*` | askpass/cred helper | 生命週期已結束 | 無殘留 |
| `source/` | 原件 | 唯讀 | **未變更** |

## 2. 升格與層級

```text
主用：bundle/ (9d74…), openspec/, cases/, packs/, dag.tsv
舊版：history/bundle-v1 (50fd…), history/candidate-root-v1
證據：evidence/, sources/, research/
候選證據：evidence/candidate-import/ (formal=false)
公開：../repo/CKRS/ (tag ambp-2026.12.14-r1)
唯讀：../source/
工作：../work/ (只放未升格草稿)
```

機器可讀版：`MANIFEST.json`。

## 3. 檢查清單

| 檢查 | 結果 |
|---|---|
| 無 `__pycache__`／`.pyc` 留在交付樹 | PASS |
| 無 scratch／test fixture 留在 `work/` | PASS |
| 無 askpass／token 暫存 | PASS |
| `bundle/` 只有 6 個 native 宣告檔 | PASS |
| `packs/`、`dag.tsv` 與 bundle 逐 byte 相同 | PASS（`verify_ambp.py`） |
| 舊版 v1 未被覆寫 | PASS（`history/bundle-v1` digest `50fd…`） |
| 公開 repo 無未提交變更 | 由 closeout commit 驗證 |
| 公開 master 無逐字 prompt／附錄 A–C | PASS |

## 4. 未刪除及理由

- `history/bundle-v1`、`history/candidate-root-v1`：審計與「不得重用」證據，刪除會失去 review 可追溯性。
- `evidence/candidate-import/`：native import 的真讀回；刪除會讓 `verify_ambp.py` 失去證據。
- `source/`：Owner 原件，唯讀，不屬本 Session 產物。
- `repo/CKRS/.git`：公開交付歷史，必須保留。

## 5. 可重現性

`support/generate_ambp.py` 可从 `source/` 重建 OpenSpec、sources、cases、DAG（私有）。
`support/verify_blueprint_inputs.py`、`support/verify_ambp.py` 可獨立重算。
產生器不進公開 Repo（含私有路徑假設）。

## 6. 來源完整性事件（已復原）

- 本次在 W 根建立 EP 副本時，`source/EP & GOAL/CKRS_AMBP_EXECPLAN_2026.12.14-r1.md` 一度與根副本內容同步，出現 `[x]` 與進度文字。
- 已於結案前把 source 原件還原為未勾選原文（`- [ ]`、無「成果：」、Living Notes 原句），根副本保留本次進度。
- 驗證：source 的 `[x]`／`成果：` 計數為 0；root 為 7 個 `[x]` 與進度。GOAL 兩份 hash 相同。
- 這是本次唯一的來源寫入事件；未改其他 source 檔案。後續 Session 不得再對 `source/` 寫入。
