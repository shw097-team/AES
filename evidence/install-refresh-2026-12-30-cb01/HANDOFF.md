# HANDOFF｜票60 AES 安裝版刷新至 cb01 封存版

- **Ticket**：`AES-INSTALL-REFRESH-2026-12-30-CB01`｜**Native goal**：`01a2c2a3-0746-7dd3-ab21-4dea0f16bb57`｜**Plan**：`P-T60-CB01-INSTALL-R1`
- **Claim ceiling**：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`public_release=false`
- **Status**：`COMPLETE_SECOND_SEAT_ACCEPT_BLOCKING_0`（`ok=true`）— 驗收 (a)–(g) 全過、第二席 ACCEPT/blocking 0、收據落盤讀回、CURRENT-STATUS 更新完成；到此即停。

## 已完成

1. 回滾點：`evidence/install-refresh-2026-12-30-cb01/rollback/`（cache p2 四元件＋staging＋seat2 mount＋pins＋config）＋ `ROLLBACK-POINT.json`；隔離還原演練 `ROLLBACK-RESTORE-DRILL.json`（功能綠、回滾點保留）。
2. 官方流程：staging 更新至 cb01（ZIP bytes、911 檔、tree `5f601f94…`）→ `codex plugin remove`/`add` ×4 → cache aes=`p2-20261229-cb01`（911/`5f601f94…`），其餘三元件對既有 pin 全等；`CACHE-FINGERPRINT-VERIFY.json`、`codex-plugin-cli-receipts/**`。
3. seat2 mount：pins 更新 cb01、mount 總檔數 1096、adapter verify/version/doctor 綠、`MOUNT-RECEIPT` `STABLE_THIN_ADAPTER_MOUNT_VERIFIED`；`SEAT2-MOUNT-REFRESH.json`。
4. 安裝面實跑：`aes-doctor-version/**`（version/doctor 綠）、`FRESH-SESSION-SMOKE.json`（新 process codex debug prompt-input 四 plugin skills）、`INSTALLED-CIRCUIT-BREAKER-TRIP.json`（安裝面 harness admit-repair 合成工單 trip：exit 3、`CIRCUIT_BREAKER_TRIPPED`、reasons 含 `SAME_BLOCKING_ID_GE_3_ROUNDS`；allow path exit 0；blocked target 未寫入）。
5. 狀態與收據：`INSTALL-REFRESH-RECEIPT.json/.md`、`ACCEPTANCE.json`、`THREE-SITE-DISPOSITION.json`（VM Muse `UNREACHABLE_UNVERIFIED`，不宣稱一致）、`CURRENT-STATUS.json`（installed→cb01、`cb01_install_refresh=REFRESHED_TO_CB01`、owner acceptance 對帳入帳非自簽）＋`CURRENT-STATUS-VERIFY.json`（entry-truth 綠）、`SEALED-BASELINE-UNTOUCHED.json`、`READBACK-VERIFY.json`。
6. 第二席 fresh-context 審查：`second-seat/SECOND-SEAT-REVIEW.json/.md`（verdict=`ACCEPT`、blocking_count=0）。
7. 結案報告：`CLOSEOUT-REPORT.md`（含白話結論、前後對照表、回滾點、殘餘落差、看板卡60回寫建議）。

## 下一階段（不在本票）

待 Owner 授權；真門（上推發布／真錢／憑證／enforce／active routing）未開；stale marketplace `pi-oaea-local` 未清（另行授權）；VM Muse 待有授權遠端通道時 event-driven 重查。
