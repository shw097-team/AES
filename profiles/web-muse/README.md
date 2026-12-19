# CKRS Web-Muse Profile（CKRS 網頁端 MUSE 專用版）

版本：`0.5.0-web-muse.r4`（base CKRS `0.5.0`；`OWNER_AUTHORIZED_AVAILABLE_PROFILE`）

r4（2026-12-19，Owner 指示升級接線）：profile 治理引擎由 core v0.2.1 升級至
v0.5.0。接線內容：`brief`/`evidence-verify` 的 0.5 receipt stdout 契約
（BriefReceipt/EvidenceVerifyReceipt，含 receipt SHA-256 對檔驗證，legacy
embedded 形式仍相容）、claims 的 `semantic_alignment` 直通四軸 evidence
（quote 須逐字出現在被引 excerpt，否則 fail-closed）、`jit-audit` /
`jit-deliver --audit|--strict-audit` 接入 core `report-audit` 覆蓋閘門
（dimension 預設取 brief OutcomeContract coverage obligations）。
operator-fed intake 保留 profile 實作作為相容層（ledger/snapshot 契約不變）；
core 的 `operator-fed-intake` 指令供 Codex 形態使用。

此 profile 仍是 **additive profile**：
`profile_placement: ADDITIVE_PROFILE_NOT_PRIMARY`，不取代 core plugin。
治理直接呼叫 CKRS v0.5.0 CLI：`brief`、`evidence-verify`、`report-audit`
（含 QueryLedger / SnapshotLedger / DispositionLedger / CrossReferenceLedger）。
`web-muse` 另外提供：

- **檢索腿**：`bridge/ckrs_bridge.py`（由補件 `ckrs-muse-bridge` v0.2 加固而來的
  profile-local 版本）：discover → 批准留痕 → fetch snapshot + receipt。
- **Muse 綜合邊界**：Muse 以 JSON 提交 `conclusion_md`、`claims`、`unresolved_gaps`；
  profile 只做 provenance/定位驗證與送交 CKRS 分級，不替代 Muse 產生結論。
- **六狀態狀態機**：`brief` → `discovery` → `approval` → `fetch` → `grading` → `delivery`，
  狀態由持久化治理／檢索 artifacts 推導，網頁每秒輪詢即時更新。
- ****（可下載）：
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

## JIT 治理模式（--mode jit）

前置治理（先建 task/寫主張/核准主機）改為閘門式 JIT 治理：探索自由，
治理只在 fetch／主張／交付三個時點介入。舊 pipeline 模式不變（預設）。

```bash
# Fetch 閘門：task 延遲建立，第一次 fetch 主機時即時核准+快照/receipt 入帳，
# 同主機後續 fetch 不重複核准
python profiles/web-muse/run.py --data-dir <dir> jit-fetch \
  --url https://example.org/doc --question "<研究問題>" --scope-id <scope>
python profiles/web-muse/run.py --data-dir <dir> jit-fetch \
  --url https://other.example.net/page --task-id <task-id>

# 主張閘門：草稿後登記/抽取主張逐條綁快照；無支撐者開 NEEDS_EVIDENCE
# 標記（append-only，不可刪除，只能補證 RESOLVED 或降級 DOWNGRADED）
python profiles/web-muse/run.py --data-dir <dir> jit-claims \
  --task-id <task-id> --draft draft.md [--claims claims.json]

# 交付閘門：未解 material 標記未降級時 fail-closed 阻擋；
# 通過後跑 CKRS evidence-verify+獨立性分級+對抗 challenge，產七件交付
python profiles/web-muse/run.py --data-dir <dir> jit-deliver \
  --task-id <task-id> --draft draft.md --claims claims.json [--downgrade C2]
```

- 綜合由操作者原生寫作（draft.md），profile 做閘門+分級+ledger，
  JIT 模式不做模板 synthesize。
- 全程事件入 hash-chain append-only ledger（`jit-ledger.jsonl`），
  竄改可偵測且閘門 fail-closed（`JIT_LEDGER_TAMPERED`）。
- JIT 核准 basis 為 `JIT_FIRST_FETCH_HOST_APPROVAL` 明示入帳，
  不冒充用戶逐主機預授權；bridge U1 政策與 coverage label 不變。
- 主張抽取為確定性規則（數字/量化句）+操作者登記，非語意 entailment。
- pipeline 與 jit 入口互斥（`MODE_MISMATCH`），不得繞過閘門。

### JIT intake 腿（operator-fed，證據分級）

`jit-fetch` 直連外網會觸發平台逐網域核准卡；intake 腿改由操作者以平台
`browser.search`/`browser.open` 抓頁、檔案餵入，profile 不直連、零核准卡：

```bash
# intake.json：單筆物件、清單，或 {"items":[...]}；每筆必填
# url / text（抽取文字）/ retrieved_at / operator_statement，title/source_tool 選填
python profiles/web-muse/run.py --data-dir <dir> jit-intake \
  --file intake.json --question "<研究問題>" --scope-id <scope>
python profiles/web-muse/run.py --data-dir <dir> jit-intake \
  --file more.json --task-id <task-id>
# 之後 jit-claims / jit-deliver 同上，閘門規則不變
```

證據分級（不可移除、不可升級冒充）：

- `DIRECT_FETCH`：bridge 直連 fetch 快照（有 TLS/redirect receipt）。
- `OPERATOR_FED_NOT_DIRECT_FETCH`：intake 快照。hash 綁平台抽取文字而非
  來源原文，無 TLS/redirect receipt，操作者聲明不可由 profile 獨立驗證。
- `LOCAL_SOURCE`：授權本地檔案。

分級標記寫入快照檔頭、receipt（`OperatorFedIntakeReceipt`）、fetch record、
coverage channel 與交付物；每條主張在 claim-grades/conclusion 揭露
`evidence_class_counts`（直連/intake/local 分開計），unresolved-gaps 對
intake 支撐主張加揭露行。竄改快照/receipt/record 或刪除檔案與 ledger
交叉核對不符時 fail-closed（`JIT_LEDGER_TAMPERED`）。關鍵主張建議以
`jit-fetch` 直連補強，intake 只作日常探索與次級證據。

### JIT 操作協定（探索下限與完整性，2026-12-16 驗收教訓）

JIT 閘門只保證證據治理，不保證探索深度。驗收實測顯示：閘門通過即交卷的
操作者投入不足（開頁太少、報告太窄），成果輸給原生研究。以下為 JIT 模式
操作者必須遵守的協定（「做到最好」的可檢查版本）：

1. **探索下限**（交付前逐項核對，未達不得進交付閘門）：
   - 搜尋 ≥20 次、開頁 ≥12 次（intake 來源 ≥15，一手/提交者來源 ≥8）；
   - 每個比較對象至少 3 個一手來源（官方文件/repo/論文/提交者記錄）；
   - 至少 2 個獨立測量或第三方稽核來源；找不到須明示並降級相關主張。
2. **完整性檢查清單**（報告必備章節，缺一不可）：
   架構/機制比較、效能與成本宣稱分級（廠商自測/競品/獨立分開）、
   矛盾與爭議專節、維運與風險、適用場景矩陣、參考架構或決策樹、
   可執行驗證協定（POC/bake-off 與預先寫定的切換門檻）、證據缺口清單。
3. **缺口補查輪**：草稿完成、登記主張之前，強制一輪對抗補查——
   找反證、找更新版本、找獨立測量；補查結果入 intake 並更新草稿，
   才進 `jit-claims`。不得以「閘門已可通過」為由跳過。
4. **篇幅不是目標，覆蓋是**：下限是地板不是天花板；達到下限後仍以
   「讀者能否據此做決定」為準，未答問題寫入證據缺口而非默默省略。

### JIT+ 組合形態（原生探索+本地腿+平行+對抗+補查+程式閘門）

目標：一次指令成果勝原生。治理只是門票，增益來自原生沒有的五件事：
本地知識腿、平行多線探索、形式化對抗輪、證據驅動補查迴圈、程式強制完整性。

**受控高容許預算 = 原生研究成本 2~3 倍**（不可無上限）。
原生單次典型成本（實測）：搜尋 25–30、開頁 15–20、耗時 2–5 分鐘。
換算：下限目標 2 倍投入（搜尋 ≥50、開頁 ≥30）；上限 3 倍
（搜尋 ≤90、開頁 ≤60、intake ≤60、牆鐘 ≤15 分鐘）。
平行拆線 ≤4 條；對抗輪 1 輪；補查迴圈 ≤2 輪。超限須停並揭露。
驗收 META 須報告實際成本倍率（對照原生臂同題實測的搜尋/開頁/耗時）。

操作流程：
1. **本地腿先行**：QMD `--mode vsearch` 與 CKRS local/memory search
   各至少 1 輪；命中結果入證據（LOCAL_SOURCE 或 intake 揭露
   `hits_in_intake_disclosed`），無命中須明示 `no_hit_disclosed`。
   帶入過去結論、查與舊結論的矛盾。
2. **平行拆線**：每比較對象/主張群一條子代理線（≤4），各自原生探索
   後合併 intake；主操作者負責綜合寫作。
3. **草稿+八章節+來源 URL 清單**：報告必附來源清單且 URL 與 intake
   來源逐一對應（報告本身可回溯）。
4. **對抗輪**：獨立子代理找反證+逐主張語意 entailment 查核；
   不支撐者補證、改寫或降級。
5. **補查迴圈**：INSUFFICIENT 主張定向補查（≤2 輪），解決或降級。
6. **程式閘門** `jit-check`（或 `jit-deliver --meta` 前置強制）：

```bash
python profiles/web-muse/run.py --data-dir <dir> jit-check \
  --task-id <task-id> --draft draft.md --meta meta.json [--waive <item>]
# meta.json 申報：searches/opens/primary_sources/independent_measurements/
# parallel_lanes/adversarial_rounds/gap_rounds/wall_seconds/
# local_leg{qmd_vsearch_rounds,ckrs_local_search_rounds,local_hits,
# no_hit_disclosed}；intake 數與 URL 由 ledger 交叉核對
```

未達下限/缺章節/來源 URL 不對應/超預算 → fail-closed 列缺項；
`--waive` 逐項豁免入 ledger 揭露，完整性項目（計數不符）不可豁免。
停止條件：預算任一上限觸及即停、揭露超限並以現有證據交付或降級。

**來源品質協定（v4）**：intake 每筆申報 `source_quality`：
`CURRENT_PRIMARY`（現行官方文件/repo/論文/提交者）／`LEGACY`（舊版文件，
僅作歷史對照須標註）／`THIRD_PARTY_SUMMARY`（第三方彙整/SEO 綜述，
僅作線索，不作關鍵主張唯一支撐）／`INDEPENDENT_MEASUREMENT`／
`COMPETITOR`。優先現行一手。`jit-check` 程式閘門：LEGACY+
THIRD_PARTY_SUMMARY 占 intake ≤25%（可豁免揭露）；material 主張
support 至少 1 個 CURRENT_PRIMARY 或 INDEPENDENT_MEASUREMENT
（不可豁免）；部分申報 fail-closed（不可豁免）；URL/標題啟發式
交叉檢查可疑申報並揭露（可豁免接受，不自動改級、不假裝完全驗證）。
全未申報為舊模式相容（閘門未啟用，交付物揭露 UNDECLARED 構成）；
JIT+ 驗收必須全量申報。coverage-ledger/claim-grades/manifest
揭露 source_quality 構成統計。
JIT+ META 必須申報 `"source_quality_gate": true` 且先跑 `jit-claims`
再跑 `jit-check`（無主張登記或草稿已變更時品質閘 fail-closed）；
同 URL re-intake 以最新申報為準（更正路徑）；比例以正規化 URL 去重。
