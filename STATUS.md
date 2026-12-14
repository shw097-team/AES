# STATUS

更新：2026-12-14（Asia/Taipei）｜Mission：`CKRS-AMBP-REPAIR`

## 判定

| 層 | 狀態 | 說明 |
|---|---|---|
| 本次 Mission | `REPAIR_COMPLETE` | A–F 的檢查、修補、重編、正式匯入與交付讀回 |
| 主用＋可執行施工 | `READY` | 新 Bundle、正式 root、C01 READY；見 `CONSTRUCTION-GATE.md` |
| CKRS 產品 | `PRIVATE_CANDIDATE` | C01–C10 尚未執行 |
| G05–G08 | `NOT_RUN` | 不得宣產品驗收或正式發布 |
| 正式產品發布 | `NOT_APPLICABLE` | CR11/CR12 仍待有權者 |

## 本輪實際完成

| 工作 | 證據 |
|---|---|
| A 基線實跑 | OpenSpec strict valid、`9d746a…` 自檢 PASS、正式／候選狀態辨識 |
| B 三工作面反查 | `work/repair-2026.12.14-r2/audit/B1-intent.md`、`B2-toolchain.md`、`B3-destructive.md` |
| C 最小修補 | 閘門三層化、DAG 寫域互斥、12 條弱覆蓋 THEN 補強、工具 registry/pins、來源反向映射 |
| D 原生重編 | `2026.12.14-ckrs-2`；digest `0bf8feec…8822069`；self-check＋7 負測 PASS |
| E 正式匯入 | 新 formal root；`formal=true`、`scope OPEN`、C01 READY；approval+snapshot 同件 |
| F 升格與交付 | 主用入口、公開投影與遠端讀回（見 `evidence/public-readback.json`） |

## 與 r1 的差異

| 項目 | r1 | r2 |
|---|---|---|
| Bundle | `9d746a44…` | `0bf8feec…` |
| target_ref | delivery branch 字串 | 冷凍主體 SHA-256 `57490ce5…` |
| 閘門 | HOLD／Markdown 勸阻 | READY／JSON＋wrapper 機器檢查 |
| DAG 非祖先寫域重疊 | 4 組 | 0 |
| 自檢 | 固定數量／digest | digest＋語義＋gate/formal＋7 負測 |
| 來源 | N1–N5 摘要標 explicit | 原話節錄＋G02/G03＋反向映射 |

## 未完成（刻意）

| 項目 | 狀態 |
|---|---|
| CKRS 產品 C01–C10 | NOT_RUN |
| G05 研究品質、G06 安全共存、G07 私人交付 | NOT_RUN |
| G08 正式發布 | NOT_APPLICABLE |
| 外部 specialist | UNVERIFIED／NOT_INSTALLED（逐項見 `sources/tooling.candidates.tsv`） |
