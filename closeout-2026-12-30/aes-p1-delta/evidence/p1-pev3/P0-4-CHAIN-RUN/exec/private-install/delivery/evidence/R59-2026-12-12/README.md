# R59 — 2026-12-12 Codex 單一正式宿主、凍結身分對齊與受保護 226 PASS

去敏公開投影；私人 raw 與 artifact 留在 Mission 私域。產品仍是
`PRODUCT_HOLD`，不宣正式 promotion。

## Owner 追加裁決（2026.12.12-r1-addendum.1）

Native Codex 是本次唯一正式施工與驗收宿主；Chat／Work 保留產品定位、封裝與
可攜相容性，但取消本次安裝、掛載、操作、驗收、版本一致及跨宿主遙測責任，
也不建 Adapter／RPC／Surface Evidence／跨宿主 Runtime。受影響列
（AC03、AC04、G03、PB-G04、G-HOST、T-SURFACE、R06、R10、P5-13、NEW-E）
由必要改為 `REUSE Codex`／`DEFER`；歷史證據不改判。詳見
`addendum-host-scope.json` 與 AMBP `2026.12.12-local.9-engineering-r5`。

## 受保護 226 驗收

- 初次派送 candidate `70f65cb`：product harness 226 FAIL（6 案因 product 與
  core 版本字面 pin 為 `0.1.0`／`core/2026.12.07-r1`）。
- 第二次 candidate `6bf746e`：product harness **226 PASS**，但 trusted
  evaluation 以 `OBSERVED_REJECTED` 拒絕 2 案（core 版本仍為 r5）。
- 最終 candidate **`556982b`**：產品與 core 身分對齊凍結 observed 後，受保護
  run **`48927996759` PASS**：
  - product subject **226/226 ACCEPTED**（identity、trusted harness、每案 raw
    與 frozen expected/observed 全部通過）。
  - required checks：candidate_map、metamorphic、trace_integrity（291）、
    structural、behaviour、extended_calibration、product_subject 全 true。
  - J1–J4 true；**J5 PENDING_INDEPENDENT_SIGNOFF**。
  - `trust_state=GITHUB_HOSTED_UNPROTECTED`、`protected_context=false`
    （不冒稱強隔離）。
- `RESULT-MANIFEST.json` 與 `protected-receipt.json` 的 SHA-256 見
  `protected-run.json`；attested result artifact 已下載核對。

## 私人交付

- 最終產品身分：`0.1.0`、core `core/2026.12.07-r1`（與凍結 226 一致）。
- dist `922e4068…`、211 檔；install readback ok；verify ok。
- LKG 與 rollback 實跑；再安裝回最終 dist。`PRODUCT_HOLD`、
  `release_allowed=false` 不變。

## 限制

- J5 獨立簽署、正式 qualification 與 promotion 未取得，不主張。
- Chat／Work 未測；依 addendum 不是本次完成前置，也不宣稱已驗收。
- 受保護 workflow 的 trust state 仍是 GitHub-hosted unprotected；
  `protected_context=false`。
- 歷史 run `48926835983` 的 FAIL 與 `70f65cb` 的 226 FAIL 原樣保留，不改判。

## 檔案

| 檔案 | 內容 |
|---|---|
| `protected-run.json` | run 48927996759 的 verdict、7 項 checks、J1–J4／J5、226/226、artifact SHA-256 |
| `addendum-host-scope.json` | Owner addendum 的受影響列與去向 |
| `install.json` | 0.1.0 建置／安裝／verify／rollback 與 LKG |
