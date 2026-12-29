# CR／ERRATA 候選：A08 B2 READINESS 自我索引過期

狀態：`PROPOSED`｜日期：2026-12-08（Asia/Taipei）｜不得直接套入 active

## 1. 問題

`b2/manifest.json` 的 `files` 自我索引宣告 `b2/READINESS.md` 為 3595 bytes／`b0790608…`；實際檔案、root 投影、`governance/manifest.json` 與原始 local.4 正文 ZIP 內的同一 member 均為 3658 bytes／`b305fcff…`。

## 2. 根因

原始 local.4 封裝時，READINESS 最後修訂後未重算 `b2/manifest.json` 的自我索引；不是工作副本漂移、不是 STEP 0A 造成、也沒有找到 3595 bytes 的存活副本。

## 3. 影響面

- canonical spec、291 exact set、oracle、cases、fixtures：未變。
- `b2-freeze.json` 不直接綁 READINESS。
- `b2/runner/run_acceptance.py` 與 `protected_qualify.py` 消費 manifest 的 exact/oracle 等 digest，不讀 READINESS 的 `files` 項。
- `b2/manifest.json` 本身已封裝在原始 ZIP，且其 digest 在 freeze/attestation lineage；不得重寫。

## 4. 提議變更（需原 CR/ADR 與有權批准）

1. 由唯一 OpenSpec Writer 在 active revision 新增 `b2/ERRATA-READINESS-2026-12-08.json`，內容綁：
   - 原始 ZIP member bytes／SHA-256
   - 實際 revision member bytes／SHA-256
   - `governance/manifest.json` 的相同值
   - consumer 不讀該索引項的證據
2. 更新 `governance/manifest.json` 加入 errata member（158→159），重算 payload hash；不改 `b2/manifest.json`、不改 READINESS bytes、不改 canonical spec。
3. 由有權面批准 errata 及 A08 readmission；Maker 不自核。

## 5. 驗收

- OpenSpec `validate --strict` PASS。
- 原 ZIP／原 manifest／READINESS bytes 未變。
- governance manifest 159/159、payload hash 重算、root 投影同步。
- 受保護 qualification 對新 revision 的必要回歸 PASS。

## 6. 回復

移除 errata member、還原 governance manifest bytes 與 payload hash；原 ZIP、原 manifest、READINESS 不動。

## 7. 非主張

本 CR 不宣告 A08 已閉合、不宣告 PRODUCT_QUALIFIED，也不代替獨立裁決。
