# PLAN — AES P2 升級修補施工

狀態模型：`READY → IN_PROGRESS → REVIEW → DONE`；任何驗收失敗進 `RCA → FIX → REGRESSION → REVIEW`。Main 是唯一 canonical writer；子代理只讀探索／獨立查核；無審查輪次上限，每 N 輪未結案強制自我 RCA。

## 控制面

- **JIT orchestration**：`harness/jit-state.json` 由 `harness/p2_harness.py` 維護，節點依賴見 `TASKS.tsv`。
- **HARNESS**：每次真執行落 `evidence/<task>/`（argv、cwd、exit、stdout/stderr sha256、subject digest）。
- **LOOP**：`執行→審查/檢查→研究→RCA→修補→回歸→驗收`，記於 `LOOP-LOG.md`。
- **動態 DAG**：依賴可 JIT 調整，但 write scope 不重疊；Main 合併；審查前凍結 subject，重跑偵測指紋漂移。

## 證據強度分級

依 `AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md` 機械分級；unknown→S；分類權在審查方，施工不自批降級。P2 宣稱/gate/registry/U1/CLI/runtime 載入物與驗證路徑變更為 S；純文件/報表為 M；非載入示例文件 L（若被 gate/runtime/acceptance 載入即升 S/M）。S 需獨立 review，M 至少獨立 verifier，L 抽查。

## DAG

| 節點 | 範圍 | 依賴 | 主要產物 |
|---|---|---|---|
| T00 | 範圍對帳＋AE-P1-01..06 證據核對＋缺口入帳 | — | `evidence/T00/P1-DISPOSITION-AUDIT.json`、`SCOPE-RECONCILIATION.tsv` |
| T01 | Wave 0：entry truth／baseline／validator read-only | T00 | `src/aes/p2/entry_truth.py`、`baseline.py`、`readonly_validator.py`、tests |
| T02 | AE-P2-01 Wave 3：chore lane／gate-generated claim／finding exact reconcile | T00 | `src/aes/p2/wave3.py`、tests、evidence |
| T03 | AE-P2-02：B-line premise＋AES Tuned package＋paired eval/provider pin/rollback | T00 | `src/aes/p2/tuned.py`、`evidence/p2/TUNED-PACKAGE.json`、decision |
| T04 | AE-P2-03：U1 channel／GET-only fetcher／evidence metrics | T00 | `src/aes/p2/u1.py`、tests、`evidence/p2/U1-CHANNEL-REPORT.json` |
| T05 | AE-P2-04：lane slice／cached re-read measurement／CLI examples／context tier | T00 | `src/aes/p2/lane.py`、`cli_catalog.py`、tests、evidence |
| T06 | P1 R11-M1/M2/M3 修復＋R-P1-01/03/05 非 Owner 部分＋installed fingerprint e2e | T00 | patches、tests、`evidence/p2/INSTALLED-FINGERPRINT-E2E.json`、residual sync |
| T07 | 四轉換點維持＋Wave5 排除 | T00 | `evidence/p2/TRANSITION-GUARD-RECEIPT.json`、tests |
| T08 | P2 CLI 接線、文件、freeze-before-review | T01..T07 | `src/aes/p2/...`、`src/aes/cli.py`、`P2-FREEZE-BEFORE-REVIEW.json` |
| T09 | 全量 pytest＋P2 負／正測＋installed e2e；第二席 delta 外審 LOOP | T08 | `evidence/p2/TEST-RESULT-SUMMARY.json`、`EXTERNAL-REVIEW-DELTA.json` 等 |
| T10 | 收斂封存：五條件重算、commit/tag、release zip、restore drill、readback、殘餘同步、CLOSEOUT-REPORT | T09 | `CLOSEOUT-REPORT.md`、`FIVE-CONDITIONS-RECONCILIATION.json` |
| T11 | 條件式推送尾段：五條件＋外審 PASS/blocking=0＋secret-scan 乾淨＋remote facts 查明→非強制推送 P1＋P2 commit/tag＋遠端讀回；任一不符續掛 HOLD | T10 | push precheck receipt、remote facts、push/readback 或 HOLD 證據 |
| T12 | UAC 一次提權尾段：P2 最終 subject 重驗信任根包→封存→彈一次 UAC→Owner 按→admin receipt＋ACL readback＋負測 | T10 | trust prepackage v2、UAC attempt receipt／HOLD、admin/ACL/negative evidence |
| T13 | Orca V5 不做；direct harness 正式化關閉／改登記 R-P1-03 | T06,T10 | R-P1-03 ledger event 與 direct harness 登記證據 |
| T14 | TASKS.tsv 即時同步＋結案前帳本／實物機械對帳 | T09,T10 | TASKS reconciliation receipt、ledger cross-check |
| T15 | Owner 2026-12-29 結案接受入帳：owner_acceptance=ACCEPTED 綁 tag/commit/subject；封存版＝AES 基線/LKG 凍結錨點 | T10,T14 | `OWNER-ACCEPTANCE-2026-12-29.json/.md`、readback |
| T16 | T11/T12 常設條件授權寫入政策包/帳本常設區（7 天到期或下次 subject 變更、越界升級、同類重用需重滿足） | T15 | `P2-POLICY-PACK-STANDING.json/.md`、TASKS 狀態 |

## 不做

不改 P0/P1 封存 tags/ZIP/舊 evidence bytes；不公開發布；不開 Orca GUI；不切 active routing/authority；不 workspace 衛生搬移；不 StoryForge 商業化；不新增第四 runtime/daemon/第二帳本；不宣稱超過 `TEST_ENV_ONLY`；不做 Wave 5 eval 集。Owner 2026-12-29 增補後：遠端推送僅依 T11 常設條件授權（6 條件全過才自動非強制推送＋fresh clone 讀回；任一不符自動升級呈報 Owner、不強推不改 visibility；7 天到期或下次 subject 變更孰先）；UAC 僅 T12 常設條件授權（Owner 在場訊號成立才跳窗、每窗口最多一次、總重試 2 次、transactional trust-root、7 天到期或下次 subject 變更孰先；目前停等觸發，不主動跳 UAC、不未驗證推送）。
