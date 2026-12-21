# AES v0.7.0 — R2-P8 remediation release (2026-12-21)

- **Version**: `0.7.0`
- **AMBP**: `2026.12.21-r8`（`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）
- **Release tag**: `v0.7.0`
- **Runtime**: `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`；R2-P8 全部 runtime 已實作並本地測試。
- **Rollback LKG**: `v0.6.1`（tag/bytes preserved）

## Highlights

- OIRP role strict projection、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合。
- AIKD bounded runtime（DOC-00/EEE/12-slot/NRTV 介面、partial preview/replacement threshold）。
- CEE 固定 `DESCRIPTIVE_ONLY`；evidence-verify semantic/independence/challenge 加嚴。
- SBB Named→Selected→Qualified→Active 與 per-tool gates；RCA Specialist R0–R3／八責任與 agent config。
- strict gate：trusted expected IDs、explicit trusted raw root、approved root/DB ACL/ownership/fencing、exact member profile。
- CKRS strict_guard 接入 exporter、request/brief/scope/plan/task binding、tree pin 對帳。
- host 本機 process/git probe、host raw root、M2–M4 gating、hash-pinned CI candidate。
- T-G28 七類整合 dogfood 7/7、fresh reviewer、不含未經測試之宣稱。

## Release artifact

- `release/aes-0.7.0-plugin.zip`
- Size: 168,787 bytes; 39 files
- SHA-256: `2e24ed370d6d51e54905a1ed1c6f23ddbc61d55628e3454c8f84d2d125bc772e`
- AMBP bundle digest: `8a149cbdc2e7914fccd727f2732d2eec000a5c763b7b1d68e3e79b80aa4fe551`
- AMBP content digest: `b42639dd512f2d9aaa31551765d7c6114b9923b9d9bd5a378218938128445a54`
- Plugins: Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`、CKRS `0.6.0`
- CKRS tree: `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`

## Verification

- AES full pytest：`evidence/r8/pytest-aes.txt`
- PA full pytest：`evidence/r8/pytest-pa.txt`（750 passed, 1 skipped）
- CKRS full pytest：`evidence/r8/pytest-ckrs.txt`（122 passed）
- Dogfood：`evidence/r8/dogfood/dogfood-report.json`（7/7）
- Official isolated install probe：`evidence/r8/install-probe.json`（installed 0.7.0 tree match；LKG 0.6.1 rollback ok）
- Manifest / secret scan：`DELIVERY-MANIFEST.json` / `evidence/r8/secret-scan.json`

## Boundaries

- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；不是宿主簽章或 formal qualification。
- 作品授權維持現狀；外部獨立評測、J5／宿主簽章為可選待辦，不阻斷。
- 舊 v0.5.0/v0.6.0/v0.6.1 tags／bytes／歷史 evidence 保留；CEE `DESCRIPTIVE_ONLY`；ruleset 未改。
