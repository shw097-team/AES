# CKRS v0.4.1 Outcome-Driven JIT — 施工與驗證報告

日期：2026-12-18（Asia/Taipei）  
分支：`feat/ckrs-v0.4.1-outcome-jit-2026.12.18`  
狀態：**V0.4.1_CANDIDATE / REGRESSION_GREEN / SUNF_TASK_GATE_PASS / V0.5_PENDING**
（最終產品 commit：`a640ed49a3b926ef5805e17599408ac38d97b931`，含 fresh review P1/P2 修補）

> 本報告只陳述已實際完成與已驗證的內容。v0.4.1 **尚未**以新的隔離 A/B
> 證明勝過 Native；舊 v0.4.0 clean A/B 的失敗證據保留不動。

## 1. 根因與施工對應

v0.4.0 的失敗 RCA 指出：時間不是瓶頸（1.035×），主要問題是治理成本
錯置（53.4% token 用於治理／證據套件與 companion docs）、預設靜態
`exhaustive` 六檔清單、每個 claim 強制 challenge 導致 sentinel、
provenance 被當語意支撐、summary-only 仍 eager 寫 full findings、
stdout 重複大 JSON、絕對路徑與事後手寫 manifest。

本輪以最小可測試差量修正：

| RCA 缺陷 | v0.4.1 修補 |
|---|---|
| 預設 `exhaustive`、靜態 manifest | `brief` 預設 `adaptive` OutcomeContract；`quick`/`standard`/`exhaustive` 仍可顯式選用；`exhaustive` 才要求完整審計包 |
| 靜態清單冒充 DAG | 新 `jit-init` / `jit-advance` / `jit-status`：O0–O8 狀態機；O4 缺口才建立 O1b/O3b；O6 無 trigger 回 `NOT_TRIGGERED`；真正檢查依賴；budget 失敗時不寫入 state |
| challenge 強制與 sentinel | challenge trigger-only；sentinel 或同 query 多 claim 共用回 `VACUOUS_CHALLENGE`；`tested_candidates` 須 > 0；receipt 可綁 `claim_id`/`claim_digest` |
| provenance 冒充 semantic | `evidence-verify` 拆四軸 `provenance` / `independence` / `semantic_alignment` / `challenge`；material `VERIFIED` 若無 quote-bound semantic alignment 回 `INSUFFICIENT` / `NOT_PERFORMED` |
| 來源分母名詞錯配 | 新增 `locator_count`、`source_file_count`、`same_origin_collapsed_record_count`、`cardinality_note`，保留相容 alias |
| summary-only eager full | `--summary-only` 不落 `findings-full.json`；`--drilldown` 才落；drilldown 總數與 ledger 一致 |
| stdout 重複 JSON | `brief --out`、`search --out`、`evidence-verify --out` 回短 receipt；完整資料只落檔 |
| 絕對路徑／搬移失效 | search ledger 不再持久 `requested_out` 或 registry 絕對路徑；coverage/snapshot/challenge 不持久 resolved 絕對路徑 |
| summary 手寫落後 | 新 `ledger-summary`，從全部 `query-ledger.json` 重算筆數、hits、slug/ref |
| manifest 無自動驗證 | 新 `manifest-build` / `manifest-verify`：相對 POSIX 路徑、SHA/bytes、缺檔、未列、duplicate canonical report、`..`/absolute 拒收 |
| cache 路徑當 identity | `version` 新增 `plugin_tree_sha256` 與 `plugin_identity`（version + content tree）；不把 cache path 當穩定身份 |
| Skill 常駐過重 | `research/SKILL.md` 由 17,160 bytes 精簡至 7,341 bytes（-57.2%）；標準條文詳細規則留在 on-demand references |

## 2. 變更檔案（產品）

- `plugin-dist/ckrs/scripts/ckrs_runtime/brief.py`
- `plugin-dist/ckrs/scripts/ckrs_runtime/jit.py`（新增）
- `plugin-dist/ckrs/scripts/ckrs_runtime/artifacts.py`（新增）
- `plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py`
- `plugin-dist/ckrs/skills/research/SKILL.md`
- `plugin-dist/ckrs/skills/research/references/evidence/ckrs_module.py`
- `plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py`
- `plugin-dist/ckrs/plugin.json`（0.4.1）
- `plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py`（0.4.1）
- `plugin-dist/ckrs/README.md`、`README.md`（候選狀態與功能）
- `evaluation/benchmark/dataset.json`（fixture 補 semantic_alignment 以配合 fail-closed 契約）
- 更新測試：`test_c01.py`、`test_c02.py`、`test_c07.py`
- 新增測試：`tests/evidence/test_v041_evidence_axes.py`、`tests/integration/test_v041_outcome_jit_manifest.py`

未修改：`research/evidence-v2-2026.12.18/`、`v0.3.0` tag、歷史 v0.4.0 證據。

## 3. 測試與回歸

- v0.4.0 基線：**92 passed**（完整 pytest）。
- v0.4.1 完整回歸：**101 passed**（新增 9 個 T1–T11 對應測試），於
  commit `a640ed49a3b926ef5805e17599408ac38d97b931` 上執行；raw log
  SHA-256 `4b7a058bc76eda93c44cc6cfb50cd6c61c30b3ed4b448852f04d3541816646a3`。
- 覆蓋：
  - adaptive 預設與 OutcomeContract；quick/standard/exhaustive 相容
  - O0–O8 依賴、O4 gap → O1b/O3b → O4 recheck、O6 NOT_TRIGGERED、budget fail-closed
  - semantic NOT_PERFORMED fail-closed、sentinel/shared `VACUOUS_CHALLENGE`、真實候選 `RESISTED`
  - 20 records / 3 files / 1 origin / 19 same-origin collapse
  - summary-only 無 full；drilldown 才寫 full；receipt 無重複完整 JSON
  - run 搬移後 portable；21 ledgers 重算 21,131 hits；manifest drift/unlisted/missing/unsafe/duplicate 全部拒絕
  - 既有 C01–C09、r5 contracts、integration 全數通過

原始輸出：`evidence/full-pytest-final.txt` 與
`evidence/full-pytest-final-receipt.json`。

## 4. AMBP 與 FDE 接縫

- Blueprint Compiler v1：`CKRS-V041-OUTCOME-JIT` / `2026.12.18-ckrs-v041-1`，
  digest `9d03672e32ebf25f86b9c2411f780409c6f9c7de76f6da4b9828fbc5824313d7`。
- 自檢修補 1：v1 的 REQ-10/A8 引用未定義 T11 → v2 補明確定義
  （digest `e4351b4dd15105d171a45738eebf7b4cb4d7fbd7cb63ab95f865646975a1981e`）。
- 自檢修補 2：獨立盤點指出 v2 T02 仍寫 v1/拼字錯誤、acceptance 檔未落地與
  OpenSpec delta 缺位 → v3 修正並補齊。
- Blueprint Compiler v3（final candidate）：revision
  `2026.12.18-ckrs-v041-3`，digest
  `51fafdcada09ad71e168877ed598c193c101949496fd9225e572dde7447dd340`；
  四 PACK、dag.tsv、discovery.json、content digest 與 bundle digest 全部重算通過；
  `pa_ases import --candidate` 已匯入 `ambp-v3/`（`formal:false`、`scope_state:OPEN`）。
- 官方隔離 plugin install probe：全新 `CODEX_HOME` 經
  `codex plugin marketplace add` + `codex plugin add ckrs@ckrs-local` 安裝
  `0.4.1`；installed tree SHA-256 與來源同為
  `97eb080f9944b217902ba238ec3bee5f19a7580d4edfa4cfe18ca998a10ff982`。
- 私人候選交付包 `ckrs-0.4.1-skills-plugin.zip`：47 files、200,520 bytes、
  SHA-256 `782926706d1e8510507e4ac179f95340e56e7fbc98806f7c1099c8bfa24a7189`；
  私人安裝版 `/0.4.1/` 與 LKG `0.4.0` 切換 rollback 讀回通過。

## 5. 隔離 A/B：SUNF-VNMCE 任務級 gate PASS

Owner 明示授權在隔離 child process 使用本地 Codex credential、loopback
router 與 OpenCode Go 模型，並明確批准 HQMCF payload 經 loopback router
送往 OpenCode Go。四格 A/B 已實跑完成：

- 2 臂 × 2 repeats，全部 exit 0、無 timeout、四份 auth 複本在執行後移除。
- Wall time ratio：**1.3027×**（≤1.5×）。
- Tokens ratio：main rollout **1.4834×**；含所有新 rollout 的 aggregate
  **1.5537×**（皆 ≤2.0×）。
- 盲評（2 位 fresh-context、neutralized CASE-01..04）：
  CKRS **122/256** vs Native **113/256**；mean/case/judge **30.5/32 vs
  28.25/32**；兩位評審首選皆為 CKRS；兩個 repeat pair 皆 CKRS 勝；
  critical errors **0/0**。
- 裁決：**PASS_SUNF_VNMCE_TASK_GATE**；完整結果見
  `ab_run_2026-12-19_r1/AB_RESULT.md`。

範圍限制：此結果只支持 SUNF-VNMCE 單題 × 2 repeats 的任務級結論，不能
外推所有研究題型「全面勝過」。評審仍指出 v0.4.1 r2 覆蓋廣度不穩、
CASE-02 篇幅密度高、正式 evidence-verify 僅覆蓋 material claims、個別
EB 編號口徑張力等缺口；這些是 v0.5 的 RCA 輸入。
