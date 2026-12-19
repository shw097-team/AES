# AES Reuse-First / Minimal Self-Build Decisions（2026-12-20，v0.3.0）

> 追加原則（Owner）：最大化使用內部／外界既有工具鏈、技術、研究、證據、運行時；只做「必要、最小」的自建設計與工程量，避免重複自造輪子。
> 本表是唯一「重用了什麼／為何仍自建」對照；任何新自建必須先證明既有工具無法滿足且不能以薄 adapter 解決。
>
> **v0.3.0 更新**：CKRS 現行重用對象是 **v0.5.0**（OutcomeContract/JIT/search/report-audit/evidence/manifest）；0.6.1／0.6.2 只作歷史反例，其 `host-activation-probe` 等 v0.6 命令不再列為現行重用。舊列中的 v0.6.1 文字解讀為前版歷史。

| 需求 | 重用的既有資產（不重作） | 最小自建（只做貼合 glue） | 不採用的候選（避免第二權威／自造輪子） |
|---|---|---|---|
| AMBP 四 PACK＋bundle＋dag＋digest | **PA-ASES Blueprint Compiler 0.3.4** `python -m pa_ases compile`（離線唯讀、既有 schema/validator）；`AMBP/sources.json` 用其既有欄位 | 只餵入 AES `sources.json`；`paases_bridge.py` 僅為 **read-only 重驗**（不 import PA-ASES、不改其 repo） | 不自寫第二套 compiler／bundle 格式／digest 規則 |
| 授權研究/證據 gate | **CKRS v0.5.0** 三入口 Skill＋`brief`/`jit-init/advance`/`search`/`report-audit`/`evidence-verify`/`ledger-summary`/`manifest` 既有 CLI | `ckrs_v050_bridge.py` 只讀 v0.5 run 的 brief↔JIT／report-audit／query-summary／delivery-manifest 做 hash 綁定 receipt；`ckrs_bridge.py` 僅 legacy 0.6.1 歷史 reader | 不在 AES 重作研究引擎、web fetcher、QMD/檢索、證據驗證或第二 gate；不回升 0.6.x |
| Goal / Plan / 多子代理 / 隔離 | **Codex 原生** `goals__*`、`multi_agent_v1__*`、既有 worktree/git、檔案 receipts；host 有無 native Plan 以 probe 決定 | GoalCard/ExecPlan/LaneMatrix 的 **薄資料契約與 validator**；portable ExecPlan 只是 fallback 資料檔（LIMITED），不冒充 native plan | 不建第二 scheduler/Goal tracker/agent runtime；不重寫 agents 執行迴圈 |
| 執行與驗收／RCA／交付 | PA-ASES `fde-execute`/`fde-assure`/`fde-deliver` 三 Skill 與既有 policy 概念（單 writer、UNKNOWN、reconcile、rollback）；CKRS `technical-investigation` reference | AES 只保留可執行本版所需的狀態機／validator／bridge；不重寫 PA-ASES CLI 或驗收 Oracle | 不重造 PA-ASES executor/assure/deliver，也不修改 PA-ASES 原 workspace |
| 三輪 round / 兩策略 / effect 狀態 | 標準庫 **SQLite**（交易、`BEGIN IMMEDIATE`、busy_timeout）；沿用既有 round_guard prototype 概念但整合為單一 state DB | `src/aes/round_guard.py`（單檔、stdlib）提供 missions/rounds/strategies/effects 四表與 CLI 子命令 | 不引入 LangGraph/Temporal/Redis/常駐 daemon 或第二 DB；本機鎖不冒稱安全邊界 |
| CEE 預登記/評估 | 既有 `pa_ases.research` 的 preregister/holdout/trial/decision-rule 概念（唯讀参照）；標準庫 `random.Random`+JSON+bootstrap | `src/aes/cee.py`（純 stdlib）提供 paired arms N/P/C/J、G0→G1→G2、規則化 verdict | 不建完整實驗平台／模型評分服務；不用合成 demo 冒充效果證據 |
| 證據/交付 manifest | 既有 `research-closeout`/`manifest-build/verify` 的相對 POSIX、SHA-256 概念；標準庫 hashlib/json | `src/aes/evidence.py` 薄實作（~120 行）＋ CLI | 不引入外部 manifest/attestation SaaS；不把 heuristic 當正式認證 |
| CLI 參數/JSON/測試 | 標準庫 `argparse`/`sqlite3`/`hashlib`/`json`/`subprocess`；**pytest 9.1.1**（已安裝）；既有 `PA-ASES` `pa_ases`/CKRS `ckrs.py` CLI 為外部工具 | `src/aes/cli.py` 薄封裝（全部 JSON stdout） | 不引入 click/typer/pydantic/第三方 runtime 依賴；runtime 0 第三方依賴 |
| CI / repo / 憑證 | GitHub repo（Owner 授權新建 `shw097-team/AES`）、既有 CKRS workflow 用過的 pinned `actions/checkout`/`actions/setup-python` SHA、本機 token helper | 候選 `.github/workflows/validate.yml`（只 `contents: read`、不設 required check）；push 前 `scripts/secret_scan.py` | 不自建 runner/secret manager；不把 token 放 repo/argv/log；不冒充 trust-root/J5 |
| 研究/證據輸入 | `AES_Workspace/source`（前輪藍圖與討論、前輪研究報告副本 `docs/prior-research/`）；本次研究 lanes | 只做摘要/校正在 `AMBP/MASTER-BLUEPRINT.md` 與 `docs` | 不重散布 FDE 教學/第三方課程；不重跑或改寫 PA-ASES/CKRS 歷史 evidence |

## 最小自建邊界（Canonical Minimal Set）

只有下列是 AES 真正新增的自建（程式＋測試，全部 stdlib、無第三方 runtime）：

1. `src/aes/round_guard.py` — 單一 SQLite round/strategy/effect 狀態機（既有 runtime 無此介面）
2. `src/aes/orchestration.py` — profile/GoalCard/ExecPlan/LaneMatrix/probe/activation 薄 validator（native 無此 machine contract）
3. `src/aes/ckrs_v050_bridge.py`（現行 v0.5）、`ckrs_bridge.py`（legacy only）、`paases_bridge.py` — 唯讀 file-receipt bridges（維持 CKRS/PA-ASES 零 runtime 依賴）
4. `src/aes/cee.py` — CEE 預登記/評估 small module
5. `src/aes/evidence.py`、`cli.py` — manifest 與 CLI 封裝
6. `core/` profile/schema/policies、`AMBP/` 文件、`tests/`、`scripts/`

其餘（研究 gate、藍圖編譯、原生 Goal/subagent、GitHub、pytest、SQLite/JSON/argparse、前輪研究證據）全部重用既有資產或標準庫。若未來既有工具已直接提供同等能力，優先替換掉對應自建模組（例如 PA-ASES 原生化 `orchestrate` 子命令後，AES 只保留 profile/receipt adapter）。

## 重用但不可被繞過的邊界

- CKRS `--local-test-env-only` 成功＝`STRUCTURAL_ONLY_LOCAL_TEST`，`host_authenticity_verified=false`；AES 的 bridge 保留此標示。
- PA-ASES `PRODUCT_HOLD`、J5 pending、291/226 分母與 trust-root 不屬 AES 可改範圍；AES 只讀其 bundle/receipts。
- 原生 Goal/subagent 可用，但本機無 native Plan：重用 portable ExecPlan fallback 並標 `LIMITED`，不自建 plan runtime。
- 不新增第 4 plugin / 常駐 scheduler / 第二 state DB；`src/aes` runtime 0 第三方依賴、0 `pa_ases`/`ckrs` import。

## v0.2.0 重用決策補充（2026.12.19-r2）

- **PA-ASES Blueprint Compiler runtime（唯讀）**：以 `PYTHONPATH=PA-ASES_Workspace\PA-ASES_PRIVATE\src` 執行 `python -B -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`；未修改 PA-ASES 任何檔案；未新增 compiler。註：runtime 自報 `pa-ases 0.1.0`，與 profile 宣告 plugin `0.3.4` 屬不同版本軸，僅記錄事實不宣稱 0.3.4 live attestation。
- **CKRS 0.6.1 Native Orchestration Gate（唯讀）**：直接呼叫 `ckrs-local\ckrs\0.6.1\scripts\ckrs.py` 的 host-activation-probe/research-bootstrap/host-receipt-verify/research-closeout + 原生唯讀子代理（2 lanes）。未改 CKRS；gate 為 `--local-test-env-only` 結構性。
- **PA-ASES FDE Stack 方法**：以 `fde-execute`（Main 單一 writer、真跑）、`fde-assure`（原生 pytest＋fresh-context reviewer）、`fde-deliver`（manifest、push/readback、clean clone、git revert 回滾）方法落實；runtime 無 `pa_ases` 安裝時不假裝 CLI 可執行，以本專案腳本與 Python stdlib 完成。
- **最小自建**：只新增必要接縫（activation 表/validator、scope tokenizer、CEE lock/holdout check、manifest excluded/structural verify、bridge containment、CLI JSON error）；其餘沿用原有 SQLite/argparse/hashlib、pytest、Git/GitHub、既有 CKRS/PA-ASES runtime。
