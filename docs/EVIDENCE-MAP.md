# AES Evidence Map — current entry (v1.1.2 / AMBP r20)

Current release evidence lives under `AMBP/r20/`, `evidence/r20/`,
`release/aes-1.1.2-plugin.zip`, `gpt-upgrade-2026-12-26-v112/` and
`DELIVERY-MANIFEST.json`; r14/r16/r17/r18/r19 directories and released ZIPs
are immutable historical records. Claim ceiling: `TEST_ENV_ONLY`;
`host_authenticity_verified=false`.

The remainder of this file is the preserved historical v0.5.0/r7 record.

## Historical record — AES v0.5.0 Evidence Map

對應 AES `0.5.0`／AMBP `2026.12.21-r7`。所有本地證據為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。v0.1–v0.5 歷史路徑保留為歷史，不覆寫。

| Gate / 變更 | 主要檔案 | 範圍與限制 |
|---|---|---|
| Version／profile | `core/profiles/aes-joint.json`、`core/AES.lock.json`、`tests/test_profile_contract.py` | `0.5.0`／r6；claim_status 僅 `native_plan_e2e=LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`、`formal_release=NOT_AUTHORIZED` |
| AMBP r7 | `AMBP/sources.json`、`AMBP/bundle/bundle.json`、`AMBP/bundle/discovery.json`、`AMBP/acceptance/cases.tsv` | 20 turns／47 REQ／50 DAG／76 AC；bundle digest 見 bundle.json／lock |
| OpenSpec | `AMBP/openspec/changes/build-aes/` | REQ-AES-001..047；36 requirements＋scenarios |
| 四份 Blueprint | `AMBP/blueprint/01..04`、`AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md`、`AMBP/README.md` | r2 自足內嵌；狀態分離；IMPLEMENTED_LOCAL_TESTED vs DOC vs PLANNED |
| Owner 授權／治理 | `AMBP/OWNER-AUTHORIZATION-2026-12-20-v05.md`、`v06.md`、`AMBP/governance/CR-REGISTER.md` | CR-AES-019／020；P7-PG／P8 等 Open Owner Decisions 未代決 |
| R2 文件契約 AC | `AMBP/acceptance/cases.tsv` AC-37..47、`tests/test_r5_ambp_upgrade.py` | `DOC_CONTRACT_TESTED`；不是 runtime 驗收 |
| R2 runtime AC | `AMBP/acceptance/cases.tsv` AC-48..56 | 本地 `PASS_TESTED`（TEST_ENV_ONLY；exact nodes＋raw） |
| R2 pending AC | `AMBP/acceptance/cases.tsv` AC-57..58 | `PLANNED`；R2-P7-PG Owner gate／R2-P8 separate CR；不得 PASS_TESTED |
| CKRS v0.5.0 baseline | `evidence/external/ckrs-v050-run-2026-12-20/`、`evidence/vnext/e2e/ckrs-v050-binding-receipt.json` | `LOCAL_TEST_ENV_ONLY_STRUCTURAL`；結構非語義品質；v0.6.x 拒 |
| P-1 freeze | `evidence/freeze/BASELINE-FREEZE.json`、`evidence/freeze/*.sha256` | baseline commit/tree/tag 未動；candidate additive 接縫只在 AES-PA-ASES／AES-CKRS candidate branches |
| Unit／integration tests | `evidence/tests/pytest-v06.txt`、`evidence/tests/pytest-v06-receipt.json` | r6 完整 pytest；symlink named skip；r5 與 v0.4 歷史 raw 保留 |
| E2E | `evidence/vnext/e2e/` | v0.5.0/r7 CLI 功能回歸、bundle／CKRS binding、vNext 對照；非 host-attested 完整 E2E |
| Fresh review | `evidence/review/fresh-review-v06-code.md` | 新 context 唯讀；review disposition 見檔內；非正式 signer |
| Secret scan | `evidence/security/secret-scan-v06.json` | repo 文字掃描；exact token 記憶體比對 |
| Delivery | `DELIVERY-MANIFEST.json`、`evidence/vnext/delivery/build-install-rollback.json`、`upgrade-2026.12.20-runtime-v05/REPORT.md` | private candidate wheel／install／rollback drill、readback、clean clone；非正式資格 |
| Engineering LOOP | `evidence/loop/LOOP-LOG-v0.5.0-r6.md`、`docs/LOOP-REPORT.md` | iterations 1..N ≤5；本輪授權 cap 3；product L3 ≤3 分層 |

## 明確邊界

- R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED），無 host attestation 或正式 qualification 宣稱。
- Native Plan E2E `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`；fixture 不證明宿主永久無能力，也不證明 host attestation。
- PA-ASES `PRODUCT_HOLD`、J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；`host_authenticity_verified=false`。
- CEE 僅描述性；無真實效果研究，不形成相對優勢承諾。
- 歷史 v0.1/v0.2/v0.3/v0.4/v0.5 evidence 保留原路徑或 git 歷史，作歷史稽核，不作現行新結果。
| Construction 2026-12-21 | `evidence/construction-2026-12-21/`、`tests/test_vnext_control_seams.py`、`tests/test_vnext_strict_evidence.py` | U02/U02b/U06 實作；AES 158 passed/1 skipped；PA 231 passed/1 skipped；CKRS selected 48 passed；remaining PLANNED 見 CONSTRUCTION-REPORT |
