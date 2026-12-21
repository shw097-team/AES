# PA-ASES — 私人優先的自主工程堆疊

PA-ASES 是給單一 Owner、私人使用、以自然語言驅動的自主工程堆疊：
以現有 Codex（ES）為永久基座，提供兩個私人 Plugin、四個薄 Skills，
把「原意 → 藍圖 → 真實作 → 驗收 → 私人交付／回復」串成可讀回的閉環。

## 現況（2026-12-12）

| 項目 | 狀態 |
|---|---|
| 產品身分 | `0.1.0`、core `core/2026.12.07-r1` |
| 主用分支 | `main`（受保護；本 repo 的主線） |
| 開發分支 | `engineering-main`（R57–R60 工程線） |
| 受保護 226 | **PASS**：run `48927996759`、226/226、7/7 checks、J1–J4 true |
| J5 | `PENDING_INDEPENDENT_SIGNOFF`（未取得） |
| 本機測試 | 675 passed／1 skipped |
| 私人安裝 | `PA-ASES_PRIVATE` 0.1.0、211 檔、verify ok |
| 產品聲明 | **PRODUCT_HOLD**；不宣 `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED` |
| 宿主範圍 | Native Codex 為唯一正式施工／驗收宿主；Chat／Work 保留定位，未測 |

> 受保護 workflow 的 trust state 是 `GITHUB_HOSTED_UNPROTECTED`、
> `protected_context=false`。226 PASS 是 226 案 product-subject 的真實結果，
> 不是 J5、不是正式 promotion，也不是 Chat／Work 已驗收。

## 兩個私人 Plugin、八個 Skills（2026-12-21 版本化 promotion）

| Plugin | 版本 | Skills |
|---|---|---|
| `pa-ases-fde-stack` | `0.1.1` | `fde-execute`、`fde-assure`、`fde-deliver`、`fde-sbb`、`fde-rca` |
| `pa-ases-blueprint-compiler` | `0.3.5` | `blueprint-compile`、`owner-intent-reconstruct`、`comparative-evaluation` |

主要行為：

- `blueprint-compile`：DISCOVERY／COMPILE／REVISE，四 PACK＋DAG＋bundle。
- `fde-execute`：以 Native Goal/Plan 施工；`pa_ases execute` 只作 DAG／checkpoint 接縫。
- `fde-assure`：專案原生測試＋fresh 反查；exact-set 按需；本地 `TEST_ENV_ONLY`。
- `fde-deliver`：digest 綁定建置、私裝、繁中入口、LKG／rollback。

## 快速開始

需求：Python 3.11+、支援 Plugin 的 Codex、Git。

```text
# 1) 安裝兩個 Plugin（本 repo 已含 local marketplace）
codex plugin marketplace add .
codex plugin add pa-ases-fde-stack@pa-ases-local
codex plugin add pa-ases-blueprint-compiler@pa-ases-local
codex plugin list

# 2) 驗證新 session 真的載入四個 Skills
codex debug prompt-input "PA-ASES skill inventory probe"

# 3) 產品 CLI（原始碼模式）
python -m pip install -e ".[dev]"
python -m pa_ases --version
python -m pytest
```

`codex plugin list` 應顯示：

```text
pa-ases-fde-stack@pa-ases-local           installed, enabled  0.1.1
pa-ases-blueprint-compiler@pa-ases-local  installed, enabled  0.3.5
```

## 私人建置、安裝與回復

```text
python -m pa_ases deliver build   --root . --out <dist> --source-commit <40-hex>
python -m pa_ases deliver install --dist <dist> --dest <private-dir>
python -m pa_ases deliver verify  --dest <private-dir>
python -m pa_ases deliver rollback --dest <private-dir>
```

`doctor` 是唯讀 handoff 健檢：

```text
python -m pa_ases doctor --ambp <AMBP> --repo . --private <private-dir> \
       --plugin-dist plugin-dist [--cache <plugin-cache>]
```

## Repo 結構

| 路徑 | 內容 |
|---|---|
| `core/` | Portable Core、四個 Skills、policies、contracts |
| `plugin-dist/` | 兩個 Plugin 的可安裝封裝與 deterministic zips |
| `.agents/plugins/marketplace.json` | 本 repo 的 local plugin marketplace |
| `src/pa_ases/` | Compiler、executor 接縫、assure、deliver、doctor、reconcile |
| `delivery/` | 私人交付、evidence、release 文件 |
| `acceptance/` | 291 案的去識別投影；權威 ledger 在 AMBP |
| `openspec/` | 唯一 working change 與 tasks |
| `qualification/`、`b2/` | 受保護 harness／baseline（trust-root 消費） |
| `tests/` | 674 個專案測試 |

## 驗收與證據

- 受保護 run：https://github.com/shw097-team/PA-ASES/actions/runs/48927996759
  - candidate `556982b`、226/226、7/7 checks、J1–J4、J5 pending。
- 本 session 證據：
  - `delivery/evidence/R57-2026-12-12/`（首版私人交付）
  - `delivery/evidence/R58-2026-12-12/`（自舉、恢復、領域切片）
  - `delivery/evidence/R59-2026-12-12/`（Codex 單一宿主、226 PASS）
  - `delivery/evidence/R60-2026-12-12/`（官方 plugin 掛載、真使用、衛生）
- 發布摘要：`delivery/RELEASE-2026-12-12.md`

## 分支與工程衛生

- `main`：主用、受保護；只能 PR 合併，不 force-push、不直接 push。
- `engineering-main`：工程開發線；R57–R60 的完整歷史。
- `trust-root`：受保護的信任根；不在此變更。
- 歷史 candidate／session 分支已整理；tips 以 `archive/2026-12-12/*` tag
  保留，長期分支只留 `main`／`engineering-main`／`trust-root`／`research/*`。
- 2026-12-12 主用升格與分支清理：`delivery/REPO-HYGIENE-2026-12-12.md`。
- 不在 repo 放 secrets、私人原話、完整 raw、holdout 或私人 dist。

## 已知限制

- J5 獨立簽署、正式 qualification、promotion 未取得。
- Chat／Work 未測；依 Owner addendum 不是本次完成前置。
- 受保護 workflow 非強隔離（`protected_context=false`）。
- 本 repo 不含 `PA-ASES_PRIVATE` 的私人安裝樹；只提供可重建的 source、封裝與 digest。

## License

見 `LICENSE` 與 `NOTICE`。
