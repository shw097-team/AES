# R57 — 2026-12-12 產品主路徑再基準與首版私人交付

本目錄是去敏的公開投影。私人原件、完整 raw 與本機路徑留在 Mission 私域；
本目錄只放可讓外部工程人員理解與接續的內容。

## 這個切片做了什麼

1. **作用域再基準（ENGINEERING-R4）**：以 Owner 2026-12-12 的 r1 薄 EXECPLAN
   §3–§5、§17 為委派，把 full-291 producer、Publisher／Promotion、required
   check、J5、例行 O5 真人技術見證與五維 JQ 合取退出**私人產品主路徑**；
   spec.md（27 REQ／156 Scenario）與 `acceptance/cases.tsv`（291 case）bytes
   不變。逐列去向見 `scope/`。
2. **技能路由**：`fde-execute` 以宿主 Native Goal/Plan 為主，`pa_ases execute`
   只作 DAG／checkpoint 接縫且不得把 `APPLIED` 當成品；`fde-assure` 以專案
   原生測試＋fresh 反查為主，本地一律 `TEST_ENV_ONLY`；`fde-deliver` 保留
   dist／install／verify／rollback 與繁中讀回。`blueprint-compile` 契約不變。
3. **版本**：產品 `0.2.0`、core `core/2026.12.12-r2`；plugin
   `pa-ases-fde-stack 0.2.0`、`pa-ases-blueprint-compiler 0.3.1`。
4. **V1 真 E2E**：以真 compiler 產生 bundle、真 import、真 DAG execute，
   在隔離根建出 `note-index`（離線 Markdown 索引 CLI）；6 個真測試、真 CLI
   輸出、真 dist、真私裝與 readback。`v1-e2e.json` 是去敏摘要。
5. **V2 負測**：UTF-8 BOM 造成 front matter 失效是**真缺陷**，先 RED
   （`1 failed, 5 passed`）再同 Oracle GREEN（`6 passed`）；tampered bundle
   與 tampered dist 均 exit 2 `DIGEST_MISMATCH`；tampered dist 另確認不建立
   目的目錄（bundle 匯入沒有安裝目錄的概念）；REVISE 產生 v2 而 v1 bytes
   不變；`--stop-after` 後續跑未重做已完成任務。
6. **私人安裝與 LKG**：0.2.0 dist 為 199 檔，加入本 `install.json` 後最終
   build 為 200 檔；安裝、逐檔 readback、繁中入口 200、3 份文件
   backup→restore、rollback 回 0.1.0（177 檔）再安裝 0.2.0。
   安裝 0.2.0 後 dogfood 發現 `snapshot_state` 只看到第一份文件的真缺陷，
   先 RED 再修（commit `1336100`），修後 state／backup／restore 均為 3。

## 如何重跑

```text
# 產品自身
python -m pytest                      # 637 passed, 1 skipped (638 collected)
python scripts/build-packages.py
python scripts/build-plugins.py       # deterministic zips

# V1 E2E（在隔離根；需要 4 PACK 與 dag.tsv）
python -m pa_ases compile --sources sources.json --out bundle
python -m pa_ases import  --bundle bundle --root exec
python -m pa_ases execute --root exec --sources sources.json --bundle bundle \
       --registry registry.py --max-tasks 12
python -m pa_ases deliver build   --root product --out dist
python -m pa_ases deliver install --dist dist --dest install
python -m pa_ases deliver verify  --dest install
```

## 限制與非主張

- 只有 Codex 宿主本輪重跑；Chat 端沿用 R49 的真接收證據，未重跑；Work 仍
  `HOLD`（skills-only plugin，無可呼叫 skill 介面）。
- 這是 agent-run 的私人候選交付，**不是**獨立資格、J5、promotion 或
  `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`。
- `PRODUCT_HOLD` 不變；正式資格只由原權面裁決。
- 本目錄不含憑證、私料、holdout 或完整敏感 raw。

## 檔案

| 檔案 | 內容 |
|---|---|
| `scope/cases-291-dispositions.tsv` | 291 case 逐列去向（RETAIN／REUSE／MERGE／DEFER／RETIRE／HOLD） |
| `scope/scenarios-156.tsv` | 156 scenario（行為不變，全部 RETAIN） |
| `scope/gates-35.tsv` | 35 gate 去向 |
| `scope/requirements-27.tsv` | 27 requirement（行為不變） |
| `scope/summary.json` | 計數、來源 digest、invariants |
| `v1-e2e.json` | compiler／import／execute／dist／install／repair／negatives／resume 的去敏摘要與 digest |
| `install.json` | 0.2.0 私人建置／安裝／verify／rollback／繁中 serve／backup-restore／plugin package 讀回，以及 R57-F01 真缺陷修補 |
| `clean-rebuild.json` | 由 `git archive` 乾淨樹重建、安裝、verify 與 637 passed／1 skipped |
| `domain-slice.json` | `qs-suite` Q01–Q12／S01–S12 的 24/24 合成切片與負向行為；`TEST_ENV_ONLY`，不是 B5 領域結案 |
