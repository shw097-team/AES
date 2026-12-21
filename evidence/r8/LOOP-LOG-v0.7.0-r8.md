# AES full-stack LOOP log — v0.7.0 / r8

## Iteration 1 — RCA
- 前輪 RCA 確認 P8 缺口：OIRP/AIKD/SBB/RCA runtime、strict trusted root、handoff binding、host/dogfood。
- 執行 read-only probes 與 pytest；結果見 `research/aes-r2p8-rca-2026-12-21/`。

## Iteration 2 — parallel implementation
- PA runtime：OIRP／SBB／RCA／strict gate/assure/deliver。
- CKRS runtime：AIKD／evidence 加嚴／strict_guard／tree pin。
- AES core：expected IDs／raw root／exact member profile／handoff binding／host probe。
- AES dogfood：T-G28 七情境與 hash-pinned CI lock。

## Iteration 3 — integration / repair
- 修正 PA gate 與 AES verify-grant 的 fencing token 契約整合。
- 更新 CKRS tree pin `6ec12a4d…`、PA plugins `0.4.0`/`0.2.0`、CKRS `0.6.0`、AMBP r8。
- 重建 bundle、同步 plugin-dist runtime、fix tests/doc drift。

## Iteration 4 — verification
- 全量 pytest：AES／PA／CKRS；T-G28 dogfood 7/7；fresh reviewer；manifest/secret scan；install/readback。
- 結果見 `evidence/r8/`、`RELEASE-v0.7.0.md`。
