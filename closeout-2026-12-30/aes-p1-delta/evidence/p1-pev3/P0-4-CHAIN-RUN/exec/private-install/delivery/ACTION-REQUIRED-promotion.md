# ACTION-REQUIRED · 下一次受保護升格

## 為何現在不能升格

- trust-root ruleset 28907936：`enforcement=active`、`bypass_actors=[]`、
  規則含 deletion/non-fast-forward/update（2026-12-08 公開唯讀讀回，`GUARD-R20.json`）。
- 依 Owner 規則，Maker 與子代理不得讀取或代用管理憑證，也不得停用 ruleset。
- 因此 R20 沒有新升格；現行正式資格仍是 run 47958454241 / fb7c1a6c18c3cd5935067404e375d32cc0eecdbd。

## 需要的一次性 Owner / 獨立管理面操作（二選一）

### A. 使用既有 promotion workflow（建議）

1. 在 repo 設定 environment `promotion`：限制來源分支、指定 reviewers。
2. 於該 environment 放 `PAASES_ADMIN_TOKEN`（fine-grained；僅此 repo；
   `contents: write` + `administration: write`；短效期）。
3. 確認 `.github/workflows/promotion.yml` 存在（由
   `qualification/promotion/promotion.workflow.yml` 複製）。
4. 以 `workflow_dispatch` 執行：`target_sha=<新 trust-root>`、
   `candidate_sha=<候選>`、`dry_run=false`、`source_ref=trust-root`。
5. 完成後把 run id 與 `RESULT-MANIFEST` 交給主控，執行 §驗證。

### B. 手動（僅在 A 不可用時）

1. 管理面暫停 ruleset 28907936（記錄時間與操作者）。
2. fast-forward push 已審查 commit 到 `refs/heads/trust-root`。
3. **立即**恢復 ruleset，並公開讀回 `enforcement=active`、`bypass_actors=[]`。
4. dispatch `repository_dispatch`：event `ambp-qualify`，payload
   `candidate_sha`（40 hex）與 `scope`。
5. 交回 run id 與 manifest。

## 驗證（Maker 可自行跑，無需管理憑證）

```powershell
python delivery/tools/guard_public.py --repo shw097-team/PA-ASES `
  --expect-sha <新 trust-root> --run <run id> --expect-attempt 1
python delivery/tools/status_consistency.py --root delivery `
  --adjudication ../evidence/REMAINING-ADJUDICATION.json `
  --qualification ../evidence/QUALIFICATION-B7-FORMAL-<N>.json `
  --receipt ../evidence/PROMOTION-RECEIPT-<N>.json `
  --manifest ../evidence/promotion-<N>/RESULT-MANIFEST.json
```

`promotion_bindings.py` 的完整 PASS 需要下載 `candidate-result` artifact；
若本 session 的授權政策仍拒絕憑證下載，請把該 zip 上傳到交付分支的
`product/projection/evidence/promotion-<N>/`，主控即可用 `--artifact-zip` 驗 bytes。

## 失敗與回復

- ruleset 未恢復 → 停止一切升格、保留證據、請 Owner 恢復後再試。
- run 非 success 或 checks 不符 → 不得更新交付文件，保留原 LKG。
- 任何 digest/attempt/head 不符 → `guard_public` / `promotion_bindings` fail-closed。

## 發佈狀態（R20）
- 本輪已在本機 checkpoint commit（product repo 與公開 clone 的 branch session-2026-12-07-product；以 `git log -1` 讀回）。
- `git push` 未完成：本機 git 無已存憑證（`fatal: unable to get password from user`）；
  依政策未讀取 Maker 憑證檔。Owner 可用既有 Maker 流程推送 PR #8，或授權後由主控推送。
- 推送前已掃描：無 token/secret 字串。
