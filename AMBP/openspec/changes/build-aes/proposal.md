# Proposal — AES v0.7.0 / AMBP 2026.12.21-r8

## 目標

整合 R2-P8 RCA 與全棧 LOOP，完成 OIRP、AIKD、CEE／evidence、SBB、RCA Specialist、strict gate、CKRS handoff/tree pin、host lanes／CI／dogfood，修補 AMBP、AES、AES-PA-ASES、AES-CKRS 並版本化交付。

## 現行定案

- AES `0.7.0`、AMBP `2026.12.21-r8`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）。
- Plugins：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`。
- Runtime：`V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 全部 runtime AC `PASS_TESTED`。
- 本地證據：`TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 可選待辦：作品授權維持現狀、外部獨立評測、J5／宿主簽章；不阻斷，不改 ruleset。

## 範圍

- 修補 AMBP r8 sources/Blueprint/OpenSpec/acceptance/bundle/lock/profile。
- 完成三 repo runtime、負測、全量回歸、dogfood、版本化封裝、install/readback 與 GitHub push。
- 保留舊 tags／bytes／歷史 evidence；原始上游唯讀；CEE 固定 `DESCRIPTIVE_ONLY`。
