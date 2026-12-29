# Ticket 63｜AES 結案 delta 索引（additive-only）

**宣稱上限**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`；`published=false`；`public_release=false`。本 repo 只增加新目錄與新檔，未覆寫、未刪除遠端既有檔，未 force-push，未推 release tag。

## 做什麼／不做什麼

- **做**：新增 P1／P2 全棧 delta 參照（外部 review packet＋原 commit 的 changed-file additive tree＋release ZIP pin）、卡21 B ledger 核心、卡28 P2 安裝刷新核心收據、卡29 211 列普查、卡48 CB01 封存與 additive delta tree、卡60 CB01 安裝刷新收據。
- **不做**：不直接 overlay 既有 `src/`、`tests/`、`plugin-dist/`、`AMBP/` 路徑；不改歷史封存 bytes／版本／已上推檔；不打 tag；不推進行中房、SQS、卡53、卡56；不推真 KEY／課程原文／casting names／個資。P1/P2 原 commit 只是錨點，未 push tag 或改寫歷史。

## 包索引

| 路徑 | 卡／項目 | 原件 manifest SHA-256 | 備註 |
|---|---|---|---|
| `construction/AES-P1-UPGRADE-2026-12-28-01/` | AES P1 全棧 | `b935f9ea2a43b02f4d481ac13054197a6eb85e984bcdd34a93be3ee502aeeaed` | packet 109/109 驗過；`DELTA-TREE...` 另置於 `closeout-2026-12-30/aes-p1-delta/`（880 檔） |
| `construction/AES-P2-UPGRADE-2026-12-29-01/` | AES P2 全棧＋tag 錨點 | `910e2a0a40ca91b259a500b80e19826ecbaf3f2ca7a13e34364964d1fbd8b90e` | packet 125/125 驗過；additive delta tree 131 檔；Owner acceptance=ACCEPTED（`TEST_ENV_ONLY`） |
| `CARD21-B-LEDGER-2026-12-29/` | 卡21 | `INPUT-FREEZE=508118def77e335dbda6c14b0b6108ac3433cb01e92fde44dbc38a9d44550e82`；`ROLLBACK=05d3a71128d6b27fd6e34652fbeef2b67a20fd32ba60c170f79d02c2701342e0`；`QUEUE-SIGNIN=85067eca574edc4f669a92dc0173d3b4cf99258dabd96f44c49a21233737ab53` | 核心 139 檔；全包 manifest 不存於原件，已逐檔重算並列於 repo 根 manifest |
| `evidence/install-refresh-2026-12-29/` | 卡28 P2 安裝刷新 | `0beadf0298009318d6f247bb68336db657959a348a3de29e9ad4218ce9df96c4` | 核心 82 檔；`rollback/` 備份樹不推 |
| `research/aes-half-census-2026-12-29/` | 卡29 211 列普查 | `CENSUS.jsonl=ecb9cb05ad84f4bbe0831a779d8caf1e7e6544b7e199b1f4b51b3072826c585c` | 原件未自載「卡29」字樣；以 211 列普查與卡21 211-ROW-MAP 對應；`tmp/`、stale duplicate、`.qmd/` cache 不推（剪裁版） |
| `construction/AES-CB01-2026-12-29/` | 卡48 CB01 | `EVIDENCE-INDEX=6825594db353339b228e388cf7a4aa131a65e465629249a3f1cc31f86b73fecb` | 159 檔；另置 `closeout-2026-12-30/aes-cb01-delta/` 86 檔（card21+CB01 code delta additive tree） |
| `evidence/install-refresh-2026-12-30-cb01/` | 卡60 CB01 安裝收據 | `INSTALL-REFRESH-RECEIPT=ca6f2f97e078b1539da256f50cf22d4adc85351db8d76c8f21fb69d6871e9d33`；`RAW-MANIFEST=a0c64cb06908475dff523dc19d82eda3057a8a12f233baa1b3c01ac534f4b799` | 核心 147 檔；`rollback/` 3,261 檔不推（只保留本地回滾點） |
| `release/aes-1.1.2-p1-20261228-plugin.zip`、`release/aes-1.1.2-p2-20261229-plugin.zip`、`release/aes-1.1.2-p2-20261229-c21-plugin.zip`、`release/aes-1.1.2-p2-20261229-cb01-plugin.zip` | release pins | 各 ZIP 內附原件收據 | 只作新增 ZIP 檔；未打 release tag |

## 證據與邊界

- 對照不上即不推：P1/P2 packet manifest 全數吻合；卡21 的 `snapshots/`、`install-surface/` 重複樹、卡28/60 的 rollback 備份、卡29 的 `tmp/` 與 stale duplicate 均不列入上推內容。
- P1 的 `owner_acceptance=PENDING`（歷史）與 P2 的 `OWNER_ACCEPTANCE=2026-12-29` 照原件保留；CB01/卡60 的 `UNVERIFIED_NOT_LOCATED` 看板面與 VM Muse `UNREACHABLE_UNVERIFIED` 照實揭露。
- Secret scan：新增內容真命中 0；命中候選判定為測試 placeholder（`example.invalid` 等）與 `build_p2_artifacts.py` 的 `not-a-real-key` fixture 字串。

## 重跑入口

從 repo 根以 `TICKET63-PUSH-MANIFEST.json` 重算全樹 SHA-256；功能測試依各原件 CLOSEOUT（P1/P2/CB01）的重跑入口，在隔離環境解出對應 release ZIP 後執行 `python -B -m pytest`。
