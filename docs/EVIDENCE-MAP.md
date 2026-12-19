# AES v0.4.0 Evidence Map

本表對應 AES `0.4.0`／AMBP `2026.12.20-r4`。所有本地證據皆為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。

| Gate / 變更 | 主要檔案 | 範圍與限制 |
|---|---|---|
| Version／profile | `core/profiles/aes-joint.json`、`core/AES.lock.json`、`tests/test_profile_contract.py` | `0.4.0`／r4；claim_status 僅 `native_plan_e2e`、`formal_release` |
| Owner 撤回需求 | `AMBP/OWNER-AUTHORIZATION-2026-12-20-v04.md`、`AMBP/governance/CR-REGISTER.md`、`AMBP/sources.json` r4 | CR-AES-018；現行 normative 不再要求舊比較目標 |
| CEE 描述性 | `src/aes/cee.py`、`tests/test_cee.py`、`evidence/e2e/cee-synthetic-demo.json` | 所有結果 `claim_scope="DESCRIPTIVE_ONLY"`；synthetic 非研究證據 |
| AMBP r4 | `AMBP/sources.json`、`AMBP/bundle/bundle.json`、`AMBP/bundle/discovery.json`、`AMBP/acceptance/cases.tsv` | 15 turns／25 REQ／27 DAG／36 AC；bundle digest 見 bundle.json |
| OpenSpec | `AMBP/openspec/changes/build-aes/` | REQ-AES-001..025；25 scenarios |
| 四份 Blueprint | `AMBP/blueprint/01..04`、`AMBP/GOAL.md`、`AMBP/MASTER-BLUEPRINT.md` | 現行規範；歷史版本在 git |
| CKRS v0.5.0 baseline | `evidence/e2e/ckrs-v050-binding-receipt.json`、`evidence/external/ckrs-v050-run-2026-12-20/` | `LOCAL_TEST_ENV_ONLY_STRUCTURAL` |
| P-1 freeze | `evidence/freeze/BASELINE-FREEZE.json`、`evidence/freeze/*.sha256` | 私人快照；不改 upstream |
| Unit／integration tests | `evidence/tests/pytest-v04.txt`、`evidence/tests/pytest-v04-receipt.json` | pytest 全綠；symlink 無權限為 named skip |
| E2E | `evidence/e2e/e2e-summary.json`、`evidence/e2e/*.json`、`evidence/e2e/e2e-run.stdout.txt` | caller 工具清單；非 host attestation |
| Fresh review | `evidence/review/fresh-review-v04-*.md` | v0.4 新 context review；結果見 review |
| Secret scan | `evidence/security/secret-scan-v04.json` | repo 文字檔；exact token 於記憶體比對 |
| Delivery | `evidence/delivery/build-install-rollback.json`、`evidence/delivery/remote-readback.json`、`evidence/delivery/clean-clone.json` | 私人候選 wheel／install／rollback 演練 |
| Engineering LOOP | `evidence/loop/LOOP-LOG-v0.4.0.md`、`docs/LOOP-REPORT.md` | iterations 1..N ≤5；product L3 ≤3 |

## 明確邊界

- Native Plan E2E：`LIMITED`；本機無 native plan，使用 portable ExecPlan fallback。
- PA-ASES：`PRODUCT_HOLD`、J5 pending；CKRS/AES license：`PENDING`；formal release：`NOT_AUTHORIZED`。
- CEE 僅描述性；無真實效果研究，不形成相對優勢承諾。
- 歷史 v0.1.0／v0.2.0／v0.3.0 evidence 保留在原路徑或 git 歷史，作歷史稽核，不作現行需求。
