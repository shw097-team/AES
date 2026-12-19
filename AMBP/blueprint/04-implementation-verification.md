# 04 — Implementation & Verification（AES v0.4.0／AMBP 2026.12.20-r4）

## 1. 實施階段

1. **Baseline**：確認 v0.3.0 commit、CKRS v0.5.0 baseline、P-1 snapshots、上游 workspace 唯讀。
2. **Value 變更**：版本 `0.4.0`／r4；profile `claim_status` 縮為兩個 keys；profile validation 拒退役 key；CEE `claim_scope` 固定 `DESCRIPTIVE_ONLY` 並移除退役結果欄位。
3. **AMBP**：sources r4、acceptance 36 案、OpenSpec 25 REQ、CR-AES-018、授權文件、四 PACK。
4. **測試／證據**：更新並擴充 pytest；執行 E2E、doctor live、secret scan、manifest build/verify。
5. **審查／修補**：fresh-context review；RCA 與修复；回歸；fresh re-review。
6. **交付**：wheel／install／rollback drill、commit、push、readback、clean clone 同 digest 重跑。

## 2. 驗收對照

| Cases | 主題 | 主要證據 |
|---|---|---|
| AC-01 | 版本／profile／doctor | `test_cli_version_profile_doctor`、`test_profile_values_and_modes`、doctor raw |
| AC-02, 12, 23 | AMBP bundle／manifest | bundle verify／tamper tests、manifest build/verify |
| AC-03, 04 | host probe、ExecPlan DAG | orchestration tests、E2E host-probe |
| AC-05..08, 29, 30 | rounds、goal_key、策略、effect | round guard tests |
| AC-09, 21, 32 | CEE 描述性、完整性、provenance | CEE tests、synthetic demo |
| AC-10 | legacy 0.6.1 隔離 | `test_ckrs_bridge.py`、activation rejection |
| AC-11, 19, 31 | lanes、activation、CKRS full | orchestration／activation tests |
| AC-13, 14, 33, 34 | 隔離、版本、AMBP r4、pytest | source contract、pytest raw、bundle info |
| AC-15, 25, 28 | E2E、CKRS binding、live doctor | `evidence/e2e/`、E2E summary |
| AC-16 | bounded engineering LOOP | `LOOP-LOG-v0.4.0.md`、log test |
| AC-17, 18, 35 | secret scan、readback、clean clone | `evidence/security/`、`evidence/delivery/` |
| AC-20 | effect mission scope | round guard tests |
| AC-22, 24 | 契約硬化、bundle／CLI 錯誤 | profile／orchestration／manifest tests |
| AC-26 | 最終 v0.4 交付 | manifest、review、delivery evidence |
| AC-27 | P-1 freeze | `evidence/freeze/`、workspace freeze manifests |
| AC-36 | Owner 撤回需求 | profile／CEE／現行文件檢查、fresh review |

完整 36 案與測試節點見 `AMBP/acceptance/cases.tsv`。

## 3. 指令

```powershell
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONPATH = "$PWD\src"
python -B -m aes version
python -B -m aes doctor
python -B -m aes doctor --ckrs-root ..\AES-CKRS\plugin-dist\ckrs
python -B -m pytest -o addopts='' -q -p no:cacheprovider
python -B scripts\e2e_demo.py
python -B scripts\secret_scan.py
python -B -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json
python -B -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

AMBP 重建：修改 `AMBP/sources.json` 後呼叫 PA-ASES Blueprint Compiler `compile --sources ... --out ...`，驗證 bundle 並复制至 `AMBP/bundle`，再更新 `core/AES.lock.json` digest。不要手改 bundle 產物。

## 4. 測試要求

- 所有 pytest 必須真跑、exit 0、無 failed／error；host 不支援 symlink 時以 named skip 記錄。
- Negative tests 必須覆蓋：退役 claim key、錯誤 claim_scope、缺 provenance、tamper、holdout 順序、scope 重疊、activation 缺件、manifest 不安全路徑。
- 不得用 mock 取代未執行的 live CKRS readback；未執行即記實情。
- 測試 raw、exit、版本、時間與 sha256 記於 `evidence/tests/pytest-v04*`。

## 5. E2E 與外部 binding

- host probe 用 caller 工具清單，非 host attestation。
- activation M2、未激活 begin 拒、round 3 EXHAUSTED、第 4 次 begin 拒。
- `bind-ckrs-v050` 對 fresh v0.5 run 成功，activation `--ckrs-full` 接受；doctor live 回 `VERIFIED_READBACK`。
- CEE synthetic demo 固定 `claim_scope="DESCRIPTIVE_ONLY"`，筆記明示 not evidence。
- AMBP r4 bundle 驗證與版本／digest 一致。

## 6. 工程 LOOP

- 上限 5 iterations；成功即停；達 terminal／HOLD／無進展即停。
- 每輪 log 必須包括：execute、review、test、research、RCA、repair、regression、acceptance。
- product L3 delivery rounds 仍 ≤3；與工程 LOOP 分層。

## 7. 證據與交付

- pytest：`evidence/tests/pytest-v04.txt`、`pytest-v04-receipt.json`
- E2E：`evidence/e2e/e2e-summary.json` 與同目錄 receipts
- LOOP：`evidence/loop/LOOP-LOG-v0.4.0.md`、`docs/LOOP-REPORT.md`
- review：`evidence/review/`
- security：`evidence/security/secret-scan-v04.json`
- delivery：`evidence/delivery/`、workspace `upgrade-2026.12.20-v04/delivery-final/`
- manifest：`DELIVERY-MANIFEST.json`（0 mismatch）

## 8. 回滾

- 程式／文件：revert v0.4.0 commit 或回 v0.3.0 `fcf73f6cc510acc05e3bec4a52c5c6f202471603`。
- 安裝：移除／替換私 candidate wheel，保留舊 LKG；rollback drill 記錄於 delivery evidence。
- 狀態：保留 SQLite／CEE raw；不手改 DB；任何不可逆副作用需依 policy reconcile。
- 不得回退至 CKRS v0.6.1／v0.6.2。

## 9. 保留限制

- `TEST_ENV_ONLY`；`host_authenticity_verified=false`；native Plan E2E `LIMITED`。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- CEE 是描述性 harness；無真實效果研究，不產生任何相對優勢 claim。
- v0.3.0 與更早 evidence 保留原樣，作歷史稽核，不作現行需求。
