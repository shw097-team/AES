# CLOSEOUT — CKRS-AMBP-REPAIR（2026.12.14-r2）

狀態：`REPAIR_COMPLETE／PRIVATE_CANDIDATE`
施工閘門：`READY／C01`
產品：`NOT_RUN`

## 1. 實際成果

| 產出 | 位置 | 驗證 |
|---|---|---|
| 三工作面反查 | `work/repair-2026.12.14-r2/audit/B1–B3` | 原意、工具鏈、破壞性 |
| 修補後 OpenSpec | `openspec/changes/build-ckrs/` | 32 REQ／64 scenario；strict valid |
| DAG 與寫域 | `dag.tsv`、`tasks.md` | 10 tasks；非祖先重疊 0；cycle 0 |
| 12 條弱覆蓋補強 | six spec files + `cases.tsv` | spec THEN == case expected |
| 工具 registry／pins | `sources/tooling.candidates.tsv`、`pins.json` | 40 候選；local/upstream 分欄 |
| 來源反向映射 | `sources/source-registry.tsv`、`source-to-requirements.tsv` | 32 REQ 有來源 |
| r2 Bundle | `bundle/` | `0bf8feec…8822069`；6 files |
| 冷凍主體 | `evidence/subject-manifest.json` | `57490ce5…`；target_ref 同件 |
| 正式匯入 | `formal-roots/ckrs-ambp-2026.12.14-r2` | formal=true；scope OPEN |
| 機器閘門 | `construction-gate.json`、`construction_entry.py` | READY；C01 |
| 自檢與負測 | `support/verify_ambp.py` | PASS + 7 negative cases |
| 公開交付 | `repo/CKRS` | 見 `evidence/public-readback.json` |

## 2. 本輪關閉的缺陷

| 缺陷 | 處置 |
|---|---|
| 開工循環／Markdown gate | 三層閘門；JSON＋wrapper；C01 不再等 G05–G08 |
| target_ref 是 delivery ref | 改冷凍主體 SHA-256；approval/snapshot 同件 |
| DAG 四組非祖先寫域重疊 | 縮至互斥子目錄；驗證器重算 |
| 自檢假綠 | 加 spec/case、trace、DAG、gate、subject、MANIFEST 與負測 |
| N1–N5 摘要被當原話 | 改原話節錄；新增 G02/G03；來源 registry |
| tools 只有字面提及 | 40 列 registry＋pins；未安裝標 UNVERIFIED |
| ATT-03 漂移 | 記現地 bytes（CRLF 正規化），不重寫原件 |
| STATUS/MANIFEST/readback 漂移 | r2 重建 |
| native execute/import 接縫 | wrapper 強制 gate、formal、subject、DAG、member bytes |

## 3. 未執行（不得淡化）

- CKRS C01–C10：NOT_RUN。
- G05 研究品質、G06 安全共存、G07 私人交付：NOT_RUN。
- G08 正式發布：NOT_APPLICABLE；license/NOTICE 待有權者。
- 外部 specialist：UNVERIFIED／NOT_INSTALLED。

## 4. 結論

本 Mission 完成「檢查修補、核證、採納、正式匯入、升格與交付」；CKRS 產品本身尚未施工，
不得宣產品完工或正式發布。下一 READY 是 C01。
