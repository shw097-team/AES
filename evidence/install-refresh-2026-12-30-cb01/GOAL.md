# GOAL｜票60 AES 安裝版刷新至 cb01 封存版（AES-CB01 install refresh）

- **Ticket**：票60／`AES-INSTALL-REFRESH-2026-12-30-CB01`
- **Native goal**：`01a2c2a3-0746-7dd3-ab21-4dea0f16bb57`
- **Plan**：`P-T60-CB01-INSTALL-R1`（JIT 編排＋HARNESS＋LOOP＋動態 DAG）
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`public_release=false`；`published=false`
- **Owner authority**：Owner 票60 原文（授權四段）；Owner 2026-12-30 00:20 已接受票48結案（對帳事實，不自簽新接受）
- **Target**：AES 安裝面（Codex plugin cache `aes` 四元件＋seat2 stable mount）由 `p2-20261229`（901 檔／tree `99b32550…`）刷新至 cb01 封存版 `p2-20261229-cb01`（911 檔／tree `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6`）

## 做什麼

1. 留回滾點：刷新前整包備份現行 cache（p2-20261229 四元件）＋plugin list 現況＋staging＋seat2 mount 現況，落 `evidence/install-refresh-2026-12-30-cb01/rollback/`，可還原演練。
2. 官方流程刷新：staging 以 cb01 封存 ZIP 解壓 bytes 為準（含 `aes/` 前綴剝除），驗 tree＝pin（911 檔／`5f601f94…`）後，用 Codex 官方 `codex plugin remove`＋`add` 重建 cache（禁止手改 cache 冒充安裝）；其餘三元件驗 cache 與既有 pin 一致（ckrs 59 檔、compiler 62 檔、fde 64 檔）。
3. seat2 同步：mount 刷新至 cb01，更新 pins 與 MOUNT-RECEIPT；若阻斷則登記具體阻斷與負責工單。
4. 收據與狀態更新：落 `evidence/install-refresh-2026-12-30-cb01/`；更新 `CURRENT-STATUS.json` installed 欄與 `cb01_install_refresh` 指向新收據；三地處置登記（VM Muse 另列 UNVERIFIED，不宣稱一致）；Owner acceptance 欄對帳更新（不自簽）。

## 驗收 (a)–(g)

- (a) plugin list 四元件 installed+enabled
- (b) cache 四元件 plugin.json buildRevision 逐一讀回（aes=`p2-20261229-cb01`）
- (c) 安裝樹指紋對 cb01 pin 全等（911／`5f601f94…`），其餘三元件對既有 pin 全等
- (d) aes doctor/version 從安裝面實跑綠
- (e) 全新 session 冒煙真跑留收據＋安裝面 repair harness 對合成工單實跑 admit-repair 證明 trip 查核點存在（非 workspace 版冒充）
- (f) 回滾演練：p2-20261229 回滾點隔離還原驗證通過、回滾點保留
- (g) 第二席 fresh-context 審查 blocking 0＋收據落盤讀回；私人夠用五條件；宣稱上限 TEST_ENV_ONLY

## 硬約束

- 不施工新功能、不改基線封存內容/版號、不重封存、不上推發布。
- 不碰真錢/憑證、不啟用 enforce/轉換點/active routing。
- 不碰在跑房 subject 與其自有目錄；stale marketplace `pi-oaea-local` 維持不動；`plugin list` 一律 `--marketplace aes-fullstack-v112-20261226` 過濾。
- 本票 session 載入舊版屬正常；刷新後冒煙以全新 session/process 證明。
- 內部處置自決不推 Owner；真門（上推發布／真錢／憑證）不在本票。
- 停止條件：(a)–(g) 全過＋第二席 blocking 0＋收據落盤讀回＋結案報告交付即停。
