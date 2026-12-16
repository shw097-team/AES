# RESUME — Current: CKRS-FINAL-CLOSURE (2026-12-16)

## Current resume point (2026-12-16)

- Candidate: `plugin-dist/ckrs` **v0.2.1**, product branch `product/c01`.
- Acceptance is receipt-bound outside this product tree; treat this tree as a
  private candidate until the external same-subject receipt and independent
  fresh review are read. Formal release remains NOT_AUTHORIZED.
- First checks:

```powershell
python plugin-dist/ckrs/scripts/ckrs.py version
python plugin-dist/ckrs/scripts/ckrs.py capabilities
python -m pytest -q plugin-dist/ckrs/tests/test_c01.py `
  tests/knowledge-search/test_c02.py tests/knowledge-search/parsing/test_c03.py `
  tests/knowledge-search/connectors/test_c04.py `
  tests/research/orchestration/test_c05.py `
  tests/research/specialists/test_c06.py tests/evidence/test_c07.py `
  tests/technical-investigation/test_c08.py tests/integration/test_c09.py `
  tests/integration/test_plugin_self_sufficiency.py
```

- On Windows sandbox where `mklink` is denied, set
  `CKRS_REPARSE_FIXTURE` to an existing real junction path for the reparse test.
- Do not reuse old `formal-roots/.../artifacts/C10` 64/64 receipt as v0.2.1
  acceptance; it is historical evidence only.
- Candidate snapshot/install evidence is external and same-subject; preserve
  the v0.1.0 LKG at `releases/ckrs-0.1.0-lkg`; never hand-edit cache — use
  official `codex plugin` commands and read back same-subject digests.

---

# Historical RESUME — CKRS-AMBP r2 (superseded)

## 本次 Mission 狀態

- Mission：`CKRS-AMBP-REPAIR`
- 狀態：`REPAIR_COMPLETE / PRIVATE_CANDIDATE`
- 完成：A 基線、B 三工作面反查、C 最小修補、D 原生重編、E 正式匯入、F 升格與交付。
- 未完成（刻意）：C01–C10 產品施工、G05–G08、正式產品發布。

## 精準接續點

| 項目 | 位置 |
|---|---|
| 唯一行為規格 | `openspec/changes/build-ckrs/specs/**/spec.md` |
| 施工任務 | `openspec/changes/build-ckrs/tasks.md`、`dag.tsv` |
| 驗收分母 | `cases/cases.tsv`、`cases/expected-case-ids.json` |
| Bundle | `bundle/`（`0bf8feec…8822069`） |
| 冷凍主體 | `evidence/subject-manifest.json`（`57490ce5…`） |
| 正式 root | `私有 formal root（不在此 Repo）`（formal=true） |
| 產品 checkout | `私有 product checkout`（`product/c01`） |
| 施工閘門 | `construction-gate.json`（READY／C01） |
| 未關 CR | `sources/CR-register.md` |
| 公開交付 | `https://github.com/shw097-team/CKRS`（見 `evidence/public-readback.json`） |

## 下一 READY

**C01**：CKRS private plugin walking skeleton。命令：

```powershell
python support\construction_execute.py --product-root 私有 product checkout `
  --registry support\ckrs_registry.py --max-tasks 1
```

`support/ckrs_registry.py` 的 C01–C10 是 fail-closed placeholder；產品 Mission 必須先在
product checkout 實作，再執行。不得把 placeholder 的 FAILED 記成 APPLIED。

## 不可重送／不可盲改

- 不重跑 `compile` 到既有 `bundle/`（`OUT_EXISTS`）；新版本用新目錄。
- 不用 `revise` 改 DAG／HOLD／來源；變更走新 COMPILE。
- 不手改 `bundle.json`、`current.json`、digest、subject、exact set 或 gate。
- 不把 `evidence/candidate-import` 當產品 activation。
- 不直接跑 native `execute/import`；用 wrapper。

## 重新接管檢查

1. `openspec validate build-ckrs --strict` valid？
2. `python support\verify_ambp.py --public` PASS？
3. `python support\verify_ambp.py --selftest` 全拒？
4. `# 私有 AMBP 專用：python support\construction_entry.py --root .` C01 READY？
5. `sources/CR-register.md` 有無新證據可關 CR？

任一失敗：先修復／記錄，再談下一 READY。
