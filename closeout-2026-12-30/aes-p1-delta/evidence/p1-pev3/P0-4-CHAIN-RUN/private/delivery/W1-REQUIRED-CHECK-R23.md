# W1 · 平台 Required Check `pa-ase/qualified`（R23）

> **SUPERSEDED（2026-12-11）**：本文的 `app.id=15368`（GitHub Actions）設計已被
> 專用 Publisher App 取代。現行 consumer（`qualified_check.py`、`promote_safe.py`、
> `ruleset_proposal_check.py`）一律拒絕 15368；`W1-qualified-check-job.yml` 與
> `W1-ruleset-main.json` 標為 **NOT_DEPLOYABLE**，只能當歷史。現行做法見
> `OWNER-ACTION-PUBLISHER-APP.md` 與 `make_ruleset_proposal.py`。本文其餘段落
> 保留作 lineage，不可依此部署。

## 1. 現況（實查）

| 項 | 值 |
|---|---|
| `acceptance/checkrun-contract.tsv` | `pa-ase/qualified` status **MISSING**（producer：尚無可信發布身份） |
| ruleset 28907936 | `active`；rules 只有 `deletion` / `non_fast_forward` / `update`；**無 required_status_checks** |
| environments | `promotion`、`qualification` 存在 |
| Maker token | identity `shw097`，repo permissions 仍含 **admin:true**（F1 未解） |

`W1-REQUIRED-CHECK-STATE.json` 由 `qualified_check.py` 對實際 ruleset 判定：
`CONTEXT_NOT_REQUIRED`、`NO_QUALIFIED_CHECK`、`RULESET_MISSING_REQUIRED_CHECK`。

## 2. 目標設計

- **Producer**：trust-root 上的受保護 workflow（GitHub Actions），候選只作不可信資料。
- **Subject**：check run 掛在**精確候選 SHA**（不是 trust-root SHA），`external_id` 綁
  `subject / scope / run / attempt / manifest_sha256 / cases / verdict`。
- **Consumer**：`delivery/tools/qualified_check.py`，要求
  `name=pa-ase/qualified`、`head_sha=subject`、`app.id=15368`（GitHub Actions）、
  `completed/success`、external_id 與 expected manifest 相符。
- **Enforcement**：main 的 ruleset 新增 `required_status_checks`（context `pa-ase/qualified`，
  `integration_id=15368`，strict up-to-date）。Maker 用 PAT 建立的 check 不會被計入。

## 3. Workflow 變更（候選，需受保護升格）

1. `evaluate` job 增加輸出：
```yaml
    outputs:
      receipt_sha256: ${{ steps.hash.outputs.receipt_sha256 }}
      manifest_sha256: ${{ steps.hash.outputs.manifest_sha256 }}
      verdict: ${{ steps.hash.outputs.verdict }}
      sha: ${{ steps.resolve.outputs.sha }}
```
2. 新增 job（完整內容見 `W1-qualified-check-job.yml`）：
   需 `evaluate`、`attest`；`permissions: checks: write`；下載 `candidate-result`；
   以 `github.token` POST `/repos/{repo}/check-runs`；失敗即 job 失敗。

## 4. Ruleset 變更（Owner/獨立管理面）

`W1-ruleset-main.json` 為 `POST /repos/shw097-team/PA-ASES/rulesets` 的完整 payload。
重點：

- target `branch`，include `refs/heads/main`
- `required_status_checks.strict_required_status_checks_policy=true`
- `context=pa-ase/qualified`、`integration_id=15368`

## 5. 負測（必須全部成立）

1. 相同 subject 但無 check → merge 被拒。
2. check 掛錯 SHA → 拒。
3. Maker PAT 建立的同名 check（app.id≠15368）→ 拒。
4. `conclusion` 為 neutral/skipped/failure → 拒。
5. `external_id` 的 manifest 或 scope 被改 → consumer 拒（`MANIFEST_MISMATCH`/`SCOPE_MISMATCH`）。
6. 舊 attempt 或 stale run → external_id 不符 → 拒。
7. ruleset 未含 required check → `RULESET_MISSING_REQUIRED_CHECK`（現況）。

## 6. 身份隔離（Owner 一次性）

1. 輪替 Maker token 為最小權限：`contents:write`、`pull_requests:write`、`actions:read`、
   `checks:read`；**移除 administration/workflows**。現行 token 仍具 admin，不得用於升格。
2. 管理 token 留在真正隔離的管理面/environment `promotion`，設 reviewers。
3. 套用 workflow 變更與 main ruleset；之後 Maker 只需 push/PR/dispatch。

## 7. 回復

- 移除 main ruleset 或停用 required check → 立即回到現況（不改 trust-root）。
- check run 為 append-only；錯誤 check 以新的 failure/neutral 覆蓋顯示，不刪歷史。
- workflow 變更若失敗，保留舊 qualification workflow，不改 trust-root digest。

## 8. Maker 邊界

本輪已提供 producer/consumer 工具與 10 個負測（`qualified_check.py`），並以實際 ruleset
證明尚未強制。未建立 main ruleset、未建立 `pa-ase/qualified` check、未修改受保護 workflow。


## 9. 實測（R23）

1. 以 Maker PAT push 含 workflow 的候選分支 → **被拒**：
   `refusing to allow a Personal Access Token to create or update workflow ... without workflow scope`。
2. 以 Maker PAT `POST /check-runs` → **HTTP 403**（fine-grained token 無 `checks:write`）。
3. 因此正式 producer 只能是受保護 GitHub Actions workflow；consumer 必須要求 `app.id=15368`。

證據：`W1-CHECKRUN-PROBE.json`。Maker token 雖顯示 repo admin:true，仍不能發布 check；更證明不可用於信任面。


## 10. R23 consumer 收緊

- `integration_id` 必須**恰為 15368**；缺少或不同一律 `REQUIRED_SOURCE_NOT_ACTIONS`（不再允許 None）。
- check run 必須同時綁定 `repo`、`subject`、`scope`、`run`、`attempt`、`manifest_sha256`、`cases`、`verdict`；任一不符即拒。
- `conclusion` 只接受 `success`；`neutral`／`skipped`／`failure` 一律拒（平台 skip/neutral 風險）。
- 負測已覆蓋：錯 repo、錯 run/attempt、external manifest 竄改、Maker app id、ruleset 無 integration_id。

## R24 補充：v34b 正向／負向校準與 ruleset payload

- 正向：`W1-READY-V34B.json`（subject `78f34ea`、run 47987479003/1、manifest `161fe542…`）→ 通過。
- 負向：app id 非 15368、manifest 不符皆被拒（`APP_NOT_TRUSTED`／`MANIFEST_MISMATCH`）。
- `RULESET-UPDATE-PLAN-28907936.json`：保留既有三條規則，新增 required check；對現行 ruleset 仍正確回報 `RULESET_MISSING_REQUIRED_CHECK`。
