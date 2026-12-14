# RESUME

## 本次 Mission 狀態

- Mission：`CKRS-AMBP-COMPILATION`
- 狀態：`COMPILATION_COMPLETE / PRIVATE_CANDIDATE`
- 完成：M01–M15、M16–M17 的編制級反查與修補、M18 本機交付與公開 Repo 讀回。
- 未完成（刻意）：C01–C10 產品施工、G05–G08、正式 activation、獨立正式資格、G09 自舉。

## 精準接續點

| 項目 | 位置 |
|---|---|
| 唯一行為規格 | `openspec/changes/build-ckrs/specs/**/spec.md` |
| 施工任務 | `openspec/changes/build-ckrs/tasks.md`、`dag.tsv` |
| 驗收分母 | `cases/cases.tsv`、`cases/expected-case-ids.json` |
| Bundle | `bundle/`（digest 見 `VERSION.json`） |
| 候選匯入讀回 | `evidence/candidate-import/current.json` |
| 未關 CR | `sources/CR-register.md` |
| 公開交付 | `https://github.com/shw097-team/CKRS`（見 `evidence/public-readback.json`） |
| 結案／交接 | `CLOSEOUT.md`、`HANDOFF.md`、`MANIFEST.json` |

## 下一 READY（依 Owner 指令三選一）

1. **採納**：凍結規格與 64 案，記錄批准與 scope；不改 expected。
2. **施工 C01**：先解 CR01/03/05/11/12 的適用部分，建立真目標與 Loader；C01 只做 walking skeleton。
3. **補研究**：按 CR04/06/07/08/09/10 逐項做隔離實證；無 trace 不升格。

## 不可重送／不可盲改

- 不重跑同件 `compile` 到既有 `bundle/`（`OUT_EXISTS`）；新版本用新目錄。
- 不用 `revise` 改 DAG／HOLD／來源。
- 不手改 `bundle.json`、`current.json`、digest、exact set。
- 不把 `evidence/candidate-import` 當產品 activation。

## 重新接管檢查

1. `git -C repo\CKRS log -1 --format=%H` 與遠端讀回一致？
2. `openspec validate build-ckrs --strict` 仍 valid？
3. `python support\verify_ambp.py` 仍 PASS？
4. `sources/CR-register.md` 有無新證據可關 CR？

四項任一失敗：先修復／記錄，再談下一 READY。
