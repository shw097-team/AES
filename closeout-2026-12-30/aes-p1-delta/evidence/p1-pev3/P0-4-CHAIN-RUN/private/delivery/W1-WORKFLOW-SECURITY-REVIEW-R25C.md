# W1 受保護 Workflow 安全審查（R25C）

日期：2026-12-09（Asia/Taipei）｜對象：`delivery/workflows/qualification.yml`（尚未部署）｜狀態：**PREPARABLE；部署前必須先修正 HIGH**

本審查只針對「可信 producer 能否被候選或不可信 caller 冒用」。不改變已合格主體，也不代表 workflow 已部署或已驗證。

## 1. 發現

| ID | 嚴重度 | 發現 | 影響 |
|---|---|---|---|
| W1-SR-01 | **HIGH** | `publish-qualified-check` 屬於 `workflow_call` 可重用 workflow；任何同 repo 分支的 caller workflow 都可呼叫，且 publish job 取得 `checks: write` 與 `github.token` | 具寫入權的候選分支可自行呼叫 qualification，對自己指定的 `candidate_sha` 發佈 `pa-ase/qualified`，形成自證資格 |
| W1-SR-02 | MEDIUM | `concurrency.group` 含 `${{ github.run_id }}`，每次 run 都不同 | 等於沒有序列化；同時多個 qualification 可並行，競態與資源濫用 |
| W1-SR-03 | MEDIUM | publish 前未核對 `RESULT-MANIFEST.json` 的 `candidate_sha`／`scope`／`run_id`／`run_attempt` 是否等於本次 env 與 evaluate 輸出 | manifest 與被標記 subject 可能不一致，check 的可信綁定依賴上游正確性而非本地交叉核對 |
| W1-SR-04 | MEDIUM | `inputs.scope` 未驗證即寫入 `external_id` | 可注入任意字串到資格 metadata；consumer 若信任格式會被誤導 |
| W1-SR-05 | LOW | `evaluate` 使用 `python` 而其他 job 用 `python3` | 映像差異時可能失敗，非安全問題 |

## 2. 必須的修正（部署前）

1. publish job 加 `if`：僅當 `github.ref == 'refs/heads/trust-root'` 且 verdict PASS 才執行；可再加 `github.workflow_ref` 精確比對可信 caller。
2. concurrency group 移除 `run_id`，改為 `qualification-${{ github.ref }}`（`cancel-in-progress: false`）。
3. publish 前在 Python 內交叉核對：
   - `doc["candidate_sha"] == SUBJECT`
   - `doc["scope"] == SCOPE`
   - `doc["run_id"] == RUN_ID` 且 `doc["run_attempt"] == ATTEMPT`
   任一不符即 exit 1，不發佈。
4. `scope` 以 `^[A-Za-z0-9._-]{1,64}$` 驗證；不符即拒絕。
5. 統一使用 `python3`。

完整建議 diff：`delivery/workflows/qualification-hardening.patch`。

套用後檔案已用 PyYAML 解析並逐項斷言：publish 受 trust-root ref 限制、manifest subject／scope／run／attempt 交叉核對、scope 格式驗證、concurrency 序列化、python3 統一，**9/9 checks PASS**（`evidence/W1-WORKFLOW-PATCH-CHECK-R25C.json`）。

## 3. 部署後負測（有權面）

- 從非 trust-root 分支呼叫 → publish 不執行（job skipped）。
- manifest 的 `candidate_sha` 與 env subject 不符 → 拒絕。
- manifest 的 `scope`／`run_id`／`run_attempt` 任一不符 → 拒絕。
- `scope` 含空白、引號、超長或非允許字元 → 拒絕。
- 兩個 run 同時觸發 → 依 concurrency 序列化。
- 正常 trust-root 呼叫 → check-run 出現，`external_id` 與 manifest 完全一致。

## 4. 限制

- 本審查不能代替實際平台部署與負測；未部署前 `pa-ase/qualified` 仍不存在於 ruleset。
- 即使修正，仍須由真正隔離的 Promotion principal 執行部署與合併；Maker 的 `admin=true` 現況（`evidence/MAKER-IDENTITY-R25C.json`）不是隔離。
- 不把 `github.token` 或任何秘密寫入 artifact；現行 workflow 未要求額外秘密。
