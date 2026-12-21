# CLOSEOUT — AES v0.7.0 / R2-P8 remediation（2026-12-21）

## 完成事項

1. R2-P8 全量 runtime：OIRP、AIKD、CEE/evidence、SBB、RCA Specialist、strict gate/evidence、CKRS handoff/tree pin、host/dogfood。
2. AMBP `2026.12.21-r8`：sources 21 turns／48 REQ／51 DAG／77 AC；P8 runtime AC 全數 `PASS_TESTED`；無待實作項目。
3. 版本：AES `0.7.0`、CKRS `0.6.0`、Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`。
4. 版本化封裝、manifest、dogfood、secret scan、install/readback 與 GitHub push。

## 驗證摘要

- AES 全量 pytest、PA 全量 pytest、CKRS 全量 pytest（詳見 `evidence/r8/`）。
- T-G28 七類 dogfood：7/7、fresh reviewer、≤3 rounds／≤2 strategies。
- `aes doctor --ckrs-root`：`VERIFIED_READBACK`；bundle/manifest 驗證通過；secret scan 0。

## 邊界

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不是宿主簽章或 formal qualification。
- 作品授權維持現狀；外部評測、J5／宿主簽章列可選待辦，不阻斷；CEE `DESCRIPTIVE_ONLY`。
- 舊 tags／ZIP bytes／歷史 evidence 保留；原始上游唯讀；ruleset 未改。

詳見 `HANDOFF.md`、`AMBP/r8/SELF-CHECK-REPORT.md` 與 `evidence/r8/`。
