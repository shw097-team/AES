# CKRS Web-Muse Profile（CKRS 網頁端 MUSE 專用版）

版本：`0.2.1-web-muse.1`（base CKRS `0.2.1`；`OWNER_AUTHORIZED_AVAILABLE_PROFILE`；Owner 授權發布）

此 profile 已由 Owner 授權升格為可用並發布，但仍是 **additive profile**：
`profile_placement: ADDITIVE_PROFILE_NOT_PRIMARY`。原 CKRS v0.2.1 的主用位格與
`main` 作為 CKRS canonical branch 的位置不變；本 profile 不取代核心 v0.2.1。

此目錄是 CKRS repo 的**新增 profile 與呈現層**，不修改凍結的 `openspec/`、`cases/`、
Oracle、gate 或 `plugin-dist/ckrs` 核心。治理仍直接呼叫 CKRS v0.2.1 CLI：
`brief` 與 `evidence-verify`（含 QueryLedger / SnapshotLedger / DispositionLedger /
CrossReferenceLedger）。`web-muse` 另外提供：

- **檢索腿**：`bridge/ckrs_bridge.py`（由補件 `ckrs-muse-bridge` v0.2 加固而來的
  profile-local 版本）：discover → 批准留痕 → fetch snapshot + receipt。
- **Muse 綜合邊界**：Muse 以 JSON 提交 `conclusion_md`、`claims`、`unresolved_gaps`；
  profile 只做 provenance/定位驗證與送交 CKRS 分級，不替代 Muse 產生結論。
- **六狀態狀態機**：`brief` → `discovery` → `approval` → `fetch` → `grading` → `delivery`，
  狀態由持久化治理／檢索 artifacts 推導，網頁每秒輪詢即時更新。
- **固定交付物**（可下載）：
  - `conclusion.md`：結論 + 主張分級表 + 覆蓋摘要 + 未解缺口 + 追溯
  - `claim-grades-table.md` 與 `claim-grades.json`
  - `coverage-ledger.json`：完整覆蓋帳本與 CKRS ledgers、`decision_digest`
  - `unresolved-gaps.md`
  - `delivery-manifest.json` / `ckrs-web-muse-bundle.zip`

主張分級表每列包含 claim ID、CKRS 分級、獨立支持數、`file:snapshot:line` locator、
快照 SHA-256，以及對應 bridge receipt 路徑與 SHA-256，可逐條回溯到原始快照行。

## 誠實邊界

- 所有 bridge 檢索標 `BRIDGE_RETRIEVAL_NOT_CKRS_U1`，不冒充 CKRS U1 HIT。
- 批准模型：使用者以 `authorized_hosts` 授權任務範圍；agent 只可自動批准範圍內主機；
  範圍外或 redirect 誘導主機必須停下，由使用者明確確認後才批准，並寫入
  `approvals.json` 與 bridge receipt `extra_hosts_approved`。
- bridge 仍維持 U1 契約：GET-only、HTTPS-only、exact-host allowlist、30 秒、
  256 KiB、redirect 逐跳重查、來源站無憑證、TLS 端到端驗證、timeout 重試。
- 覆蓋不足時由 CKRS `evidence-verify` 判 `LIMITED` 或 `BLOCKED`；web-only profile
  不會虛構 knowledge/memory 通道來得到 `COMPLETE`。
- Owner 已授權 `web-muse` profile 升格為可用並發布；此為 additive profile release，
  不取代原 CKRS v0.2.1 的主用位格，也不把 `TEST_ENV_ONLY` 本地證據冒充第三方認證或
  J5 獨立資格。正式核心 v0.2.1 的 primary 狀態仍保持不變。

## Discovery 端點與人工 URL 種子（2026-12-16 修復）

- discovery 先查 `lite.duckduckgo.com/lite/`；0 candidates 或硬失敗時再查
  `html.duckduckgo.com/html/`。兩者都只提供候選 URL，本身不是證據。
- 以 bridge User-Agent 實測：DDG Lite 回 HTTP 200、10 個 `uddg` 結果；
  DDG html 回 HTTP 202 anomaly 頁、0 結果。另以一般瀏覽器型 UA 實測 Bing RSS
  回空 channel（0 `<item>`），故不採用。原始 bytes、sha256 與判定保存在
  `work/web-muse-2026.12.16-r1/reports/discovery-evidence/`。
- 0 candidates 不再靜默 `ok=true`：回 `DISCOVERY_EMPTY / NO_CANDIDATES`，附
  `search_host`、`http_status`、`response_bytes`、`response_sha256` 與逐端點
  `search_attempts`。若所有端點都是 HTTP／傳輸失敗、沒有任何 2xx 空結果，則回
  `DISCOVERY_FAILED / ALL_ENDPOINTS_FAILED`（含 `primary_failure`），不把故障
  謊報成空索引。
- 只有 discovery 解碼允許 `text/html`（或 `application/xhtml+xml`）的 PUBLIC HTML
  doctype（DDG Lite 的 HTML 4.01 頁）；`<!ENTITY>`、SYSTEM doctype、非 HTML doctype
  仍一律拒絕。`fetch` 的證據快照維持嚴格：PUBLIC doctype 仍會被拒。
- discovery 失敗或空時，操作者可用
  `approve --url https://<已授權主機>/<path>` 直接建立種子批准。host 必須 exact 在
  任務 `authorized_hosts`；範圍外仍走 user-confirmation pending，不能藉此繞過。
  `approvals.json` 與 fetch receipt 會標 `operator_seeded`，coverage ledger 的
  `discovery.effective_state` 誠實揭露 `HIT / EMPTY / FAILED / SEEDED`，種子絕不標成
  discovery HIT。

## 快速啟動

從 CKRS repo 根目錄：

```powershell
python profiles\web-muse\run.py --data-dir work\web-muse-data serve --host 127.0.0.1 --port 8765
```

開啟 `http://127.0.0.1:8765/`。環境需設定 `https_proxy`（或 `HTTPS_PROXY`）指向
HTTP CONNECT proxy；bridge 不會讀取其他來源的憑證，proxy 帳密只會用於 CONNECT，
不會送給 origin 或寫入 receipt。

CLI 也可逐步執行：

```powershell
python profiles\web-muse\run.py --data-dir work\web-muse-data create-task `
  --question "研究問題" --scope-id "my-scope" `
  --authorized-host docs.python.org --authorized-host approved.example.test
python profiles\web-muse\run.py --data-dir work\web-muse-data discover --task-id <task-id>
python profiles\web-muse\run.py --data-dir work\web-muse-data approve --task-id <task-id> `
  --candidate-id cand-001 --actor user
# discovery 失敗/空時的人工種子（host 必須在 authorized_hosts 內）：
python profiles\web-muse\run.py --data-dir work\web-muse-data approve --task-id <task-id> `
  --url https://docs.python.org/3/ --actor user
python profiles\web-muse\run.py --data-dir work\web-muse-data fetch --task-id <task-id>
python profiles\web-muse\run.py --data-dir work\web-muse-data synthesize --task-id <task-id> `
  --synthesis <synthesis.json>
```

## Muse synthesis JSON

```json
{
  "conclusion_md": "Muse 原生綜合結論（以 claim_id 對應 claims）",
  "claims": [
    {
      "claim_id": "C1",
      "text": "主張文字",
      "material": true,
      "challenge_query": "NO-COUNTEREVIDENCE-TOKEN",
      "support": [
        {
          "fetch_id": "fetch-001",
          "line": 8,
          "excerpt": "該快照檔第 8 行的原文片段",
          "authority": "official",
          "freshness": "current"
        }
      ],
      "contrary": [],
      "contrary_disposition": "UNRESOLVED",
      "quantitative": false
    }
  ],
  "unresolved_gaps": ["Muse 認為未解的問題"]
}
```

`support`/`contrary` 可用 `fetch_id` 或唯一 `url` 定位快照；`locator` 與 digest 由
profile 以實際 snapshot 檔案 SHA-256 與行號驗證產生，不信任呼叫端自填 digest。
CKRS `evidence-verify` 仍要求 material claim 有兩個獨立來源與有效 challenge receipt；
profile 只為 Muse 的 `challenge_query` 產生真實 local source scan receipt 並交由 CKRS
裁決，絕不覆寫 CKRS 的 claim 狀態。

## 測試

```powershell
python -B -m pytest -q -p no:cacheprovider profiles\web-muse\tests
```

測試使用本地 fake CONNECT proxy + TLS origin 模擬 fake-IP+proxy 環境，不需外網。
