# Owner 動作清單（R24，一次做完）

> 這三件事都必須在**隔離管理身分**下完成；Maker 不持有管理憑證、不代行。
> 全部做完後，正式狀態會變成「v34b 為 trust-root 且 required check 生效」。

## 1. 部署合格檢查 workflow（trust-root）

- 直接把 trust-root 的 `.github/workflows/qualification.yml` 換成 `delivery/workflows/qualification.yml`（完整檔，已驗 YAML）。
- 差異只有兩處：evaluate 新增 `sha` 輸出；新增 `publish-qualified-check` job（權限 `contents: read`、`checks: write`）。
- 差異檔：`delivery/workflows/qualification.patch`（71 行）。
- 驗證：對 `candidate-v34b-flat` 手動 dispatch；成功後應出現一筆 `pa-ase/qualified`，其 `external_id` 內含 subject/run/attempt/manifest。
- 已用真實 manifest 模擬該 job 的 payload，對 proposed ruleset 驗證 `ok=true`（226 案、manifest `161fe542…`）。

## 2. 把 `pa-ase/qualified` 設成 main 的 required check

現行 ruleset `28907936` 只有 deletion／non_fast_forward／update。body 已備好：`evidence/RULESET-PROPOSED-28907936.json`（保留原三條規則、只新增 required check）。

```powershell
$env:PAASES_ADMIN_TOKEN = '<管理 PAT，勿寫入檔案>'
Invoke-RestMethod -Method Put `
  -Uri "https://api.github.com/repos/shw097-team/PA-ASES/rulesets/28907936" `
  -Headers @{Authorization="Bearer $env:PAASES_ADMIN_TOKEN"; Accept="application/vnd.github+json"} `
  -ContentType "application/json" `
  -InFile "evidence/RULESET-PROPOSED-28907936.json"
```

驗證：`GET /repos/shw097-team/PA-ASES/rulesets/28907936` 應看到
`required_status_checks` 內有 `context=pa-ase/qualified`、`integration_id=15368`。

## 3. 升格 v34b 到 trust-root

```powershell
cd tr-v34b-checkout && PAASES_ADMIN_TOKEN=<admin-env> python -B b2/promotion/promote.py --repo shw097-team/PA-ASES --target 82afacac4c0e8a097738fb64b159565d1f9751dc --candidate 78f34ea75fd05ef6dbeccc5710338e05d7fbbca6 --cr qualification/promotion/CR-TRUST-ROOT.md --manifest qualification/promotion/MANIFEST.json --scope product-thin
```

- 目標 `82afacac4c0e8a097738fb64b159565d1f9751dc`、candidate `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6`、ruleset `28907936`。
- dry-run 已在本機通過（`DRY_RUN_OK`）；正式執行需要 `PAASES_ADMIN_TOKEN`。
- 完成後 main HEAD 應等於 `82afacac4c0e8a097738fb64b159565d1f9751dc`。

## 4. 完成後回報

```
ruleset=required-check-ok
main_head=<40 hex>
qualified_check=<check-run id 或 url>
```

主控收到後會重跑 `guard_public`、`promotion_bindings`、`status_consistency`、`verify_all`，並更新正式 verdict。

## 5. 回復

- required check 誤擋：移除 ruleset 的 `required_status_checks`（其餘規則不動）。
- 升格後要回滾：走 `promote.py` 的回復流程回到 `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`，保留 receipt。
