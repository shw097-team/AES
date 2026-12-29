# 信任治理接線 CR（R23，合併 Owner 1/2/6）

目標：一次把「真正獨立管理身分＋固定可信 workflow＋平台 Required Check＋集中升格」接好；Maker 之後只做候選、dispatch、讀回與驗證，不再持有管理秘密。

## 1. 現況（實查）

| 項 | 值 |
|---|---|
| trust-root | `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`（ruleset 28907936 active、bypass []；無 required_status_checks） |
| 已正式合格候選 | v34b `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6`，run `47987479003`（226/226、228 checks、三 job success） |
| Maker token | identity `shw097`；repo admin:true，但 **無 workflow scope、無 checks:write**（實測） |
| environments | `promotion`、`qualification` 已存在 |
| `pa-ase/qualified` | MISSING（checkrun-contract 亦標 MISSING） |

## 2. 目標架構

1. **管理身分**：另一個 fine-grained token（或 GitHub App），僅由隔離管理面持有；權限 `contents:write`、`administration:write`、`workflows:write`（僅部署 workflow 與 ruleset 時使用），短效期。
2. **Maker 身分**：輪替為 `contents:write`、`pull_requests:write`、`actions:read`、`checks:read`，**移除 administration/workflows**。
3. **可信 producer**：trust-root 的受保護 workflow 在 qualification 成功後，對**候選 SHA** 建立 `pa-ase/qualified` check run；`external_id` 綁 repo/subject/scope/run/attempt/manifest/cases/verdict；`app.id` 必為 15368。
4. **Required Check**：main ruleset 要求 `pa-ase/qualified`（`integration_id=15368`、strict up-to-date），Maker 自建 check 不計入。
5. **升格**：僅由 environment `promotion`（reviewers）中的固定程式執行；Maker 只 dispatch 與讀回。

## 3. 一次性 Owner／管理面操作（集中）

1. Settings → Developer settings → Fine-grained tokens：建立 admin token（上述權限、短效期）；另建立新 Maker token（最小權限）替換 `PA-ASES Maker (restricted).txt`。
2. Repo → Settings → Environments → `promotion`：加 required reviewers；於該 environment 新增 secret `PAASES_ADMIN_TOKEN`（admin token）。
3. 部署 workflow：把 `delivery/W1-qualified-check-job.yml` 併入 trust-root 的 `.github/workflows/qualification.yml`（需 `workflow` scope 的管理身分；Maker 不可）。
4. Repo → Settings → Rules → New ruleset：使用 `delivery/W1-ruleset-main.json`（main、required `pa-ase/qualified`、integration 15368、strict）。
5. 讀回：`python delivery/tools/guard_public.py --expect-sha fb7c1a6… --run 47987479003`；`python delivery/tools/qualified_check.py verify ...`。

## 4. 精確綁定

- 升格目標：v34b `78f34ea75fd05ef6dbeccc5710338e05d7fbbca6`（formal run `47987479003`，manifest PASS）。
- trust-root 舊值：`fb7c1a6c18c3cd5935067404e375d32cc0eecdbd`。
- ruleset：`28907936`。
- 只有在新 run 對新 trust-root 成功後，才更新 QUALIFICATION/PROMOTION 收據；不以舊 run 代替。

## 5. 正負校準（已備工具）

`qualified_check.py` 負測：

1. 無 required check → `RULESET_MISSING_REQUIRED_CHECK`
2. integration_id 缺失或非 15368 → `REQUIRED_SOURCE_NOT_ACTIONS`
3. Maker PAT 建立的同名 check（app≠15368）→ `APP_NOT_TRUSTED`
4. neutral／skipped／failure → `NOT_SUCCESS`
5. 錯 SHA／repo／run／attempt → 對應 mismatch
6. external_id 的 manifest/scope 竄改 → `MANIFEST_MISMATCH`／`SCOPE_MISMATCH`

## 6. 安全回復

- 任何 workflow/ruleset 失敗：移除 main ruleset 或停用 required check，保留 trust-root 與 check 歷史；不回退 trust-root。
- admin secret 只在 environment 內使用；輪替時先撤舊 token、再更新 secret，最後讀回失敗即停。
- Maker token 若仍顯示 admin，視為 F1 未解，不得用於升格。

## 7. Maker 邊界

本檔與 `W1-*` 候選、`qualified_check.py` 與負測已完成；Maker 未建立 ruleset、未配置秘密、未修改受保護 workflow、未自簽 `pa-ase/qualified`。

## R24：管理面接線已完成到「只差 Owner 按鈕」

- **Workflow**：`W1-qualified-check-job.yml` 已備（producer 只在 trust-root、app id 15368）。
- **Required Check 校準（v34b 綁定）**：`W1-READY-V34B.json`
  - 正向：subject `78f34ea`、run 47987479003/1、manifest `161fe542…` → `ok=true`。
  - 負向：app 非 15368 → `APP_NOT_TRUSTED`；manifest 不符 → `MANIFEST_MISMATCH`。
- **Ruleset 更新 payload**：`RULESET-UPDATE-PLAN-28907936.json`（`PAYLOAD_VALIDATED`）
  - 保留 deletion／non_fast_forward／update，新增 `required_status_checks`（`pa-ase/qualified`、integration_id 15368、strict）。
  - 對 proposed 驗證 `ok=true`；對現行 ruleset 驗證 `RULESET_MISSING_REQUIRED_CHECK`。
- **升格**：`PROMOTION-CANDIDATE-V34B.json`（target `82afaca`、candidate `78f34ea`、dry-run OK）。
- **Owner 只剩三件事**：套 workflow、PUT ruleset、在隔離管理環境跑 `promote.py`。Maker 不持有管理憑證。
