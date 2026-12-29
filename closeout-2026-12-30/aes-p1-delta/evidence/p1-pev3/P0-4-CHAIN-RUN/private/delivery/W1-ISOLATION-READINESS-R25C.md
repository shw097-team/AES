# W1 隔離管理就緒包（R25C）

日期：2026-12-09（Asia/Taipei）｜狀態：**PREPARABLE 完成，效果 HOLD_EXTERNAL**

本檔只描述「要讓 Maker 與正式升格真正分離」所需的最小差量、精確權限、部署步驟、成功讀回與回復。Maker 已完成所有無秘密準備；任何 ruleset／environment／secret／promotion 變更必須由真正有權的隔離管理面執行。

## 1. 本次 live 事實

| 項目 | 值 | 證據 |
|---|---|---|
| main | `4652d8dd7031fcf6ce9c62fa814868107aa91444`（無產品） | `git ls-remote` |
| main ruleset | `28904758` active：`deletion`、`non_fast_forward`、`pull_request`（核准 0；允許 merge／squash／rebase）；**無 required_status_checks**；bypass 空 | `evidence/RULESET-28904758-READBACK.json` |
| trust-root ruleset | `28907936` active；bypass 空 | `evidence/RULESET-28907936-READBACK.json` |
| 升格 PR | #11 open／mergeable／head `9cdf10a`／base `4652d8d` | GitHub API 唯讀 |
| Maker 現況 | 歷史實測具 repo admin（F1 未解）；契約禁止用它升格或改信任根 | R23／`FINDINGS-CLOSURE-R25.json` |

兩份 ruleset 快照已存為本機回復基準；任何變更前先重讀並比對，不得用歷史文字取代 live 值。

## 2. 目標身分分離

| principal | 用途 | 必須沒有 | 必須具備 |
|---|---|---|---|
| **Maker**（日常候選／PR／dispatch／讀回） | 產品候選、公開證據、CI 觸發 | Administration、Rulesets、Environments、Secrets、Workflows write、組織層權限 | Contents read/write、Pull requests read/write、Actions read、Metadata read |
| **Promotion principal**（真正隔離） | 只在固定可信程式中升格／改 required check | 日常候選寫入、模型／子代理可讀取的秘密 | 依實際平台：Administration（rulesets）read/write、Actions read/write；Contents 僅必要讀 |

若平台不能建立真正分離的 principal，維持現狀保護並 HOLD 正式升格；不得以「同一個 admin PAT 但不同資料夾」冒充隔離，也不得要求第二位真人。

## 3. 部署順序（有權面）

1. 讀回 live main／rulesets／PR #11，存新快照；確認 `28907936` 仍 active、bypass 空。
2. 建立隔離的 Promotion principal，限定只在此 repo 使用；秘密只進受保護環境，不進模型、命令列、URL、log、Git 或 artifact。
3. 部署固定可信升格程式（`promote_apply.py` 的 PR 流程或等價審核程式），以已核准 subject／run／artifact digest 為輸入；輸入 ref 不得決定持秘密執行的程式。
4. 部署 `delivery/W1-qualified-check-job.yml`，並在 `28904758` 新增 required status check `pa-ase/qualified`；required check 必須綁 exact subject／merge SHA 與可信 workflow identity。
   - 2026-12-09 已將 `delivery/workflows/qualification-hardening.patch` 套入 `delivery/workflows/qualification.yml`（trust-root caller gate、manifest subject/scope/run 交叉核對、scope 驗證、有效 concurrency、python3）；套用後 YAML 9/9 checks PASS。實際部署仍由隔離管理面執行。
5. 以負測逐項驗證：缺 check、錯來源、錯 SHA、skip／cancel、stale、tamper、薄 PASS、App ID 單獨出現，全部拒。
6. 只有在上述成立後，才以 PR #11 合併並讀回 main tree `cb9f405…`。

## 4. 成功讀回

```text
GET /repos/shw097-team/PA-ASES/rulesets/28904758
  → active；required_status_checks 含 pa-ase/qualified；bypass_actors 空
GET /repos/shw097-team/PA-ASES/commits/main
  → merge commit；tree = cb9f405dff4f96f8dcaba898b88b637ed02a0386
GET /repos/shw097-team/PA-ASES/commits/{main}/check-runs
  → pa-ase/qualified：conclusion success；head_sha = merge SHA；app = 可信 producer
git ls-remote origin refs/heads/trust-root
  → 未變（fb7c1a6c…）
```

另需證明：Maker 對 rulesets／environments／secrets 的寫入被拒（403 或等價），且 Maker 不能代用 Promotion principal。

## 5. 回復

- 保留兩份 ruleset JSON 快照；任何變更失敗先還原 ruleset，不以停用保護作回復手段。
- 合併前保留 main 舊 SHA `4652d8d` 與 LKG 安裝；若 required check 或 workflow 部署失敗，維持 PR #11 open，不降級保護、不 force-push。
- 秘密輪替或 principal 撤銷後，重跑讀回；未知效果先 reconcile，不重送。

## 6. 非目標

- 不新增第二個 tracker、scheduler 或驗收引擎。
- 不以 Maker 自核、子代理、兩個 PAT、書面預授權或簽名檔冒充技術隔離。
- 不在本包內執行任何寫入；本包完成不代表 promotion 或 PRODUCT_QUALIFIED。
