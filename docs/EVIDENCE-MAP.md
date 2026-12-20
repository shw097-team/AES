# AES v0.5.0 Evidence Map

對應 AES `0.5.0`／AMBP `2026.12.20-r5`。所有本地證據為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。v0.1–v0.4 舊路徑保留為歷史，不覆寫。

| Gate / 變更 | 主要檔案 | 範圍與限制 |
|---|---|---|
| Version／profile | `core/profiles/aes-joint.json`、`core/AES.lock.json`、`tests/test_profile_contract.py` | `0.5.0`／r5；claim_status 僅 `native_plan_e2e=LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`、`formal_release=NOT_AUTHORIZED` |
| AMBP r5 | `AMBP/sources.json`、`AMBP/bundle/bundle.json`、`AMBP/bundle/discovery.json`、`AMBP/acceptance/cases.tsv` | 16 turns／36 REQ／38 DAG／58 AC；bundle digest 見 bundle.json／lock |
| OpenSpec | `AMBP/openspec/changes/build-aes/` | REQ-AES-001..036；36 requirements＋scenarios |
| 四份 Blueprint | `AMBP/blueprint/01..04`、`AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md`、`AMBP/README.md` | r2 自足內嵌；狀態分離；PLANNED vs DOC vs TESTED |
| Owner 授權／治理 | `AMBP/OWNER-AUTHORIZATION-2026-12-20-v05.md`、`AMBP/governance/CR-REGISTER.md` | CR-AES-019；Open Owner Decisions 未代決 |
| R2 文件契約 AC | `AMBP/acceptance/cases.tsv` AC-37..47、`tests/test_r5_ambp_upgrade.py` | `DOC_CONTRACT_TESTED`；不是 runtime 驗收 |
| R2 runtime AC | `AMBP/acceptance/cases.tsv` AC-48..58 | `PLANNED`；無 code/test/raw 前不可 PASS |
| CKRS v0.5.0 baseline | `evidence/v05/e2e/ckrs-v050-binding-receipt.json`、既有 `evidence/external/ckrs-v050-run-2026-12-20/` | `LOCAL_TEST_ENV_ONLY_STRUCTURAL`；結構非語義品質 |
| P-1 freeze | `evidence/freeze/BASELINE-FREEZE.json`、`evidence/freeze/*.sha256` | 私人快照；baseline 未動；候選升級另案 |
| Unit／integration tests | `evidence/tests/pytest-v05.txt`、`evidence/tests/pytest-v05-receipt.json` | 真跑 pytest 全綠；symlink named skip |
| E2E | `evidence/v05/e2e/` | 現行 CLI 功能回歸＋bundle；host-probe 僅 fixture 觀測，不證明宿主無 Native Plan；非 R2 完整 E2E |
| Fresh review | `evidence/review/fresh-review-v05-*.md` | 新 context 唯讀；0 P0/P1；非正式 signer |
| Secret scan | `evidence/security/secret-scan-v05.json` | repo 文字掃描；exact token 記憶體比對 |
| Delivery | `evidence/v05/delivery/build-install-rollback.json`、`upgrade-2026.12.20-v05/delivery/remote-readback.json`、`clean-clone.json`、`REPORT.md` | private candidate wheel/install/rollback/readback；非正式資格 |
| Engineering LOOP | `evidence/loop/LOOP-LOG-v0.5.0.md`、`docs/LOOP-REPORT.md` | iterations 1..N ≤5；product L3 ≤3 分層 |

## 明確邊界

- 現行 runtime 是 v0.4 baseline；R2-P0..P8｜P7-PG 全部 PLANNED，無新 runtime 已完成宣稱。
- Native Plan E2E `LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`；fixture 不證明宿主永久無能力。
- PA-ASES `PRODUCT_HOLD`、J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；`host_authenticity_verified=false`。
- CEE 僅描述性；無真實效果研究，不形成相對優勢承諾。
- 歷史 v0.1/v0.2/v0.3/v0.4 evidence 保留原路徑或 git 歷史，作歷史稽核，不作現行需求。
