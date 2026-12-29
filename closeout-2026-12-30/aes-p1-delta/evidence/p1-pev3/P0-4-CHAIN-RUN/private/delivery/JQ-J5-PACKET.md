# JQ 五維獨立裁決包（PA-ASES · R21）

供**與 Maker 分離**之獨立裁決者（Owner 或 IV&V）使用。Maker 不得自核；J1–J5 僅為驗收器自檢，不等於產品資格。

## 1. 受驗對象（固定值）

| 欄位 | 值 |
|---|---|
| Repository | `shw097-team/PA-ASES` |
| Protected ref | `refs/heads/trust-root` |
| Trust-root commit | `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd` |
| Protected run | `47958454241`，attempt `1`，conclusion `success` |
| Workflow | `protected-qualification` / `.github/workflows/qualification.yml`，head `fb7c1a6` |
| Ruleset | `28907936`，`active`，`bypass_actors []` |
| Product candidate | `79850e1ecb96fc270e0a7a1943a74a8954001c34` |
| Exact set | **226**（分母 291，未縮減） |
| product_subject checks | **228**（= 226 + 2），全 true |
| RESULT-MANIFEST sha256 | `733a7c0264352bed6560192c22cceb0bc60d6d5ac63abfdbcfbdf23fcdd15f97` |
| trusted harness sha256 | `8534a4454227e8a6cfa9eb8e0ebf28528ddb6b76f93ccc8eeb5c5b13b69b20ff` |
| trusted workflow sha256 | `147197fac64b2d1e120442cab47df749599c48f641c27da8ded9499475210481` |

- 另有新候選 `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6`（v34b）於受保護 run `47987479003` 取得 226/226 PASS；尚未升格，故本簽署包仍以 `47958454241` 的 trust-root 主體 `79850e1` 為準。

## 2. J1–J5（驗收器自檢，非產品資格）

1. **exact set**：`candidate_map=true`；226 個 case id 與 `RESULT-MANIFEST.product_subject.case_details` 完全一致，無增減重複。
2. **oracle 不可竄改**：`metamorphic.ok=true`，8 項全 `ok`：`control_accepted`、`co_tampered_oracle_known_good_manifest_rejected`、`fixture_missing_rejected`、`fixture_artifact_path_mismatch_rejected`、`freeze_digest_mismatch_rejected`、`tampered_cases_tsv_rejected`、`tampered_exact_set_rejected`、`tampered_spec_rejected`。
3. **raw 獨立重判**：
   - 另以原始 `product-subject` artifact 的 226 份 raw 與本機重判逐案比對，`exit`／`expected`／`observed`／`detail` 全部一致（`RAW-RECOMPARE-R23.json`）。
   - `protected-receipt.json` 的 observed 與 manifest 逐案 verdict 一致；raw 依 run/attempt 保存。本 session 另以受保護 harness 本機重跑 226/226 PASS（`CALIBRATION-R20-LOCAL.json`，TEST_ENV_ONLY）。
4. **required checks**：`candidate_map`、`metamorphic`、`trace_integrity`、`structural`、`behaviour`、`extended_calibration`、`product_subject` 全 true；`trace_integrity`：291 案唯一、324 links、291 phases、6/6 checks（含 `expected_matches_frozen`）。
5. **信任邊界**：`ADMIN-BYPASS-PROBE` 在 `c44da83` 時點以直推 verifier 竄改與 force-push 回捲嘗試寫入，均被 GH013 拒絕。**現行**保護以公開讀回重新確認：`GUARD-R20.json` 13/13 PASS（ruleset active、bypass 空、ref/run/attempt/head/name/path 相符）。Maker 未持有 ruleset 或 secret 權限。

## 3. 取得與重驗（唯讀）

```powershell
# 公開 guard（無 admin token）
python delivery/tools/guard_public.py --repo shw097-team/PA-ASES `
  --expect-sha fb7c1a6c18c3cd5935067404e375d32cc0eecdbd --run 47958454241 --expect-attempt 1

# 升格綁定（32/32；artifact bytes 已驗）
python delivery/tools/promotion_bindings.py --repo shw097-team/PA-ASES `
  --run 47958454241 --trust-root fb7c1a6c18c3cd5935067404e375d32cc0eecdbd `
  --artifact-zip evidence/promotion-226-r2/candidate-result-47958454241.zip

# 文件現況一致性
python delivery/tools/status_consistency.py --root delivery `
  --adjudication evidence/REMAINING-ADJUDICATION.json `
  --qualification evidence/QUALIFICATION-B7-FORMAL-226-R2.json `
  --receipt evidence/PROMOTION-RECEIPT-226-R2.json `
  --manifest evidence/promotion-226-r2/RESULT-MANIFEST.json
```

```powershell
# 簽署包自身綁定（17 項）
python delivery/tools/jq_packet_check.py --packet delivery/JQ-J5-PACKET.md `
  --qualification evidence/QUALIFICATION-B7-FORMAL-226-R2.json `
  --manifest evidence/promotion-226-r2/RESULT-MANIFEST.json `
  --receipt evidence/PROMOTION-RECEIPT-226-R2.json
```

```powershell
# 一次跑完本機檢查（status/JQ/dossier/provenance/guide）
python delivery/tools/verify_all.py --base <PA-ASES-NATIVE-CONSTRUCTION> --raw-dir <local raw>
```

`gh run download 47958454241 -n candidate-result` 需要具權限的認證；本 session 未下載 artifact bytes（見 §6）。

離線副本：`evidence/promotion-226-r2/{RESULT-MANIFEST.json,protected-receipt.json,CALIBRATION-EXTENDED.json}`、`evidence/QUALIFICATION-B7-FORMAL-226-R2.json`、`evidence/PROMOTION-RECEIPT-226-R2.json`、`evidence/GUARD-R20.json`、`evidence/BINDINGS-R20.json`、`evidence/CALIBRATION-R20-LOCAL.json`。

## 4. 五維合取（真正的產品資格）

| 維度 | 現況 | 裁決者需確認 |
|---|---|---|
| OVE | NOT_MEASURED | 同 fixture/model/oracle/權限/預算的 A/B（必要時 C）配對，每組原定 3 次、AMBP 12 指標；未量即 NOT_MEASURED |
| RCV | PARTIAL（226/291） | 每案 expected 與凍結表一致、raw 可重判、無未解 blocking finding |
| IAQA | PARTIAL | 獨立架構/實作審查、per-host surface 實證 |
| GACA | PARTIAL | 獨立 admin 身分、environment reviewers、升格路徑不使用同一帳號 |
| EIFS | PARTIAL | 逐 run raw/digest/綁定在新鮮時點可重判；artifact bytes 需實際下載 |

## 5. 簽署模板（填妥後放回 `delivery/`）

```
JQ SIGN-OFF（五維合取）

簽署者：____________________（角色：Owner / IV&V；與 Maker 分離）
日期：______________________
受驗 run：47958454241   attempt 1   trust-root：fb7c1a6c18c3cd5935067404e375d32cc0eecdbd
RESULT-MANIFEST sha256：733a7c0264352bed6560192c22cceb0bc60d6d5ac63abfdbcfbdf23fcdd15f97
Exact set：226（分母 291）   checks：228（=226+2）

[ ] J1 exact set = 226，與 case_details 一致
[ ] J2 八項 metamorphic 全拒
[ ] J3 raw 重判一致、per-run 保存
[ ] J4 七項 required checks 全 true；trace_integrity 291/324/291、6/6
[ ] J5 現行保護讀回 active、無 bypass；Maker 未能寫入 trust-root/oracle

五維：
[ ] OVE  [ ] RCV  [ ] IAQA  [ ] GACA  [ ] EIFS   （每項各寫 PASS / PARTIAL / NOT_MEASURED）

合取：PASS / NOT_PASS（劃除一項）
備註：__________________________________________
簽章：______________________
```

## 6. 裁決者必讀限制

- 平台 `pa-ase/qualified` 尚未強制（W1）：ruleset 無 required check、Maker 無 checks/workflow 權限。PRODUCT_QUALIFIED 前必須成立，見 `W1-REQUIRED-CHECK-R23.md`。

- run `47958454241` 的三個 artifact 已下載並核對 SHA256（見 `ARTIFACT-CONSUME-R22.json`）；`BINDINGS-R22.json` 為 **32/32 PASS**，artifact digest 與 GitHub API 一致。
- bundle/dist digest 目前含 `created_at`，兩次建置身分不同；修正 CR 已備（`CHANGE-REQUEST-determinism-r21.md`），未套用。
- `main@4652d8d` tasks.md 勾 9/12，但工作副本與稽核為 0/12；不得以勾選代替退出證據。
- 本包不代替 D01–D18、真宿主使用見證或交付驗收。
