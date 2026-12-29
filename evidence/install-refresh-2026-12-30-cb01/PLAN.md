# PLAN｜P-T60-CB01-INSTALL-R1

**Goal**：票60 AES 安裝版刷新至 cb01 封存版｜**Loop**：JIT 編排 × HARNESS × LOOP × 動態 DAG

| 階段 | 任務 | 依賴 | 退出／證據 |
|---|---|---|---|
| P00 | 真相層唯讀先行：ZIP pin 重算、CURRENT-STATUS／封存讀回／卡28 前例核對；GOAL/PLAN/TASKS/TASK-LIST/原始對照核銷表 | 無 | `GOAL.md`、`PLAN.md`、`TASKS.tsv`、`TASK-LIST.md`、`SOURCE-RECONCILIATION.tsv`、`LOOP-LOG.md` |
| P01 | 回滾點：備份 cache 四元件/staging/seat2 mount/config/plugin-list-before；fingerprints before；還原演練（隔離） | P00 | `rollback/**`、`ROLLBACK-POINT.json`、`plugin-list-before.json` |
| P02 | Staging 更新：cb01 ZIP 解壓（剝 `aes/`）、驗 911 檔／`5f601f94…`／buildRevision；替換 staging aes；三元件既有 pin 驗證 | P01 | `STAGING-CB01-VERIFY.json`、staging 指紋 |
| P03 | 官方 Codex plugin 流程 refresh：`plugin remove`＋`plugin add` ×4、plugin-list-after、config before/after；cache 指紋驗證 | P02 | `codex-plugin-cli-receipts/**`、`plugin-list-after.json`、`CACHE-FINGERPRINT-VERIFY.json` |
| P04 | seat2 mount 同步：pins.json 更新（aes→cb01）、`mount_stable.py --force`、adapter verify/version/doctor、MOUNT-RECEIPT 重建 | P03 | `seat2/**`、`SEAT2-MOUNT-REFRESH.json` |
| P05 | 安裝面實跑：installed aes doctor/version、全新 process/session 冒煙（`codex debug prompt-input`）、安裝面 repair harness 合成工單 admit-repair trip 證據 | P03,P04 | `aes-doctor-version/**`、`fresh-session-smoke/**`、`INSTALLED-CIRCUIT-BREAKER-TRIP.json` |
| P06 | 回滾演練（刷新後隔離還原＋還原點功能驗證＋回滾點保留） | P05 | `ROLLBACK-RESTORE-DRILL.json` |
| P07 | 收據與狀態：INSTALL-REFRESH-RECEIPT.json/.md、ACCEPTANCE.json、THREE-SITE-DISPOSITION.json、CURRENT-STATUS.json（含 owner acceptance 對帳＋indicator_digest 重算＋entry-truth verify）、RAW-RECEIPTS-MANIFEST.json | P05,P06 | 收據檔＋`CURRENT-STATUS-VERIFY.json` |
| P08 | 第二席 fresh-context 審查（blocking 0）＋收據落盤讀回 | P07 | `second-seat/SECOND-SEAT-REVIEW.json/.md`、`READBACK-VERIFY.json` |
| P09 | 結案報告／HANDOFF／停點（看板卡60 回寫建議） | P08 | `CLOSEOUT-REPORT.md`、`HANDOFF.md` |

## 動態 DAG 規則

- 每 phase 出口即驗；任一 receipt 驗證失敗 → HOLD 僅為中間態，立即 RCA → 修補 → 重跑該 phase → 回歸下游。
- 並行：真相層獨立子代理（唯讀）與主施工並行；第二席審查為 fresh-context 子代理。
- 每 4 輪未結案或遇阻擋，強制自我 RCA 寫入 `LOOP-LOG.md` 後續跑。
- 真門（上推發布／真錢／憑證／enforce／active routing）不在本票；遇外部不可達（VM Muse）→ 登記 UNVERIFIED 另列，不阻擋本票本地驗收。
