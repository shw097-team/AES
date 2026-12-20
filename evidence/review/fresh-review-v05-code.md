# AES v0.5.0 Fresh-context Code / Evidence Review — Round 1

- **Reviewer context**：fresh-context read-only reviewer（未承接作者結論）
- **Subject**：AES AMBP v0.5.0/r5 code、tests、bundle/lock、evidence、delivery state
- **Mode**：唯讀；可跑唯讀驗證命令，不修改檔案
- **Round 1 verdict**：`HOLD — 0 P0 / 3 P1 / 5 P2`

## Findings（Round 1）

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| C-P1-1 | P1 | AC-18/26/34/35 引用尚不存在的 review／readback／clean clone／REPORT，且 pre-push manifest 尚舊 | 最終交付證據補齊；post-push readback／clean clone 置版本化 workspace 並更新引用；manifest 最終重建 |
| C-P1-2 | P1 | E2E 綁定 old bundle digest，與現行 bundle/lock 不一致 | 以最終 bundle 重跑 E2E；測試新增 E2E↔bundle↔lock digest 一致 assert |
| C-P1-3 | P1 | AC-33 舊計數且 sources↔cases expected 漂移 | AC-33 修正；sources acceptance expected 同步 cases；新增 exact sync test |
| C-P2-1 | P2 | DOC_CONTRACT_TESTED 僅 token 存在，細項未逐項 assert | 新增實質條款 token assertions（migration tables、grant、CAS、receipt fields、telemetry、DoR、trace matrices） |
| C-P2-2 | P2 | e2e demo 缺 CKRS run／sibling 時仍可能 summary ok=true exit 0 | 改為 fail-closed：需求缺失時 summary ok=false、exit 1 |
| C-P2-3 | P2 | secret scan exact-token 缺失時 fail-open；receipt 落後 | 加 `exact_token_check`，token 不可用 fail-closed；最終重跑 scan |
| C-P2-4 | P2 | pytest receipt 未記錄完整命令／skip note | 以 `-rs` 重跑並記錄 command／skip note／raw hash |
| C-P2-5 | P2 | docs/LOOP-REPORT.md 仍為 v0.4 | 更新為 v0.5 最終 LOOP report |

## 已實跑基線（Round 1）

- Python 3.11.9；pytest 128 passed／1 named skip（symlink privilege skip）；exit 0。
- `aes version`：0.5.0／2026.12.20-r5／aes-joint；doctor live CKRS `VERIFIED_READBACK`。
- v0.4 歷史 evidence 未被修改；v0.5 使用新路徑。

## Status

Round 1 findings 進入 Iteration 3 repair；最終 rebuild／回歸／fresh-context re-review 後更新 verdict。
