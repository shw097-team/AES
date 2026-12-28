# L3 第二席（Claude Code）— 簡易基礎落地

> **交付標籤：第二席簡易基礎收斂交付（2026-12-28 收尾增補）**  
> **宣稱上限：`TEST_ENV_ONLY`**（不高於 AES 元件；`host_authenticity_verified=false`；首演判定為 advisory、未簽章）。  
> 以下六項隔離基線保留原文（撰寫時 Orca 尚未開啟）。首演四項實測、分類 countersign、與 Owner 20:10 定案不一致之事實、brief 綁標準版本教訓及更新後已知限制，見 [`HANDOFF.md`](HANDOFF.md) §9、[`first-show-2026-12-28/`](first-show-2026-12-28/) 與 [`countersigns/`](countersigns/)。

- 狀態：`SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN`（run_id `seat2-20261228T124249Z`，`2026-12-28T12:42:57Z`）
- 白話結論：第二席簡易基礎已就緒：Claude Code 2.1.314 經 OpenCode Go anthropic 端點跑 DeepSeek V4.1 Flash 1214（所有模型槽全釘 deepseek-v4.1-flash；金鑰僅自使用者環境變數 OPENCODE_API_KEY 於執行時注入、未落檔），穩定版 AES 1.1.2 四組 tree 指紋全數相符並以唯讀薄適配掛載（掛載收據已落盤），隔離 headless 唯讀試跑成功回傳探針且未改檔；目前唯一卡點是 Orca 桌面 App 尚未開啟，依邊界本席未啟動也未搶前景，Manual＋唯讀 profile 已備妥靜態驗證通過，待 Owner 開啟 Orca 後按 orca/ORCA-OWNER-OPEN.md 套用並做 live 派工驗證；試跑收據落盤即停，未擴張艦隊、未接 GENIE、未結 P0 案。
- 邊界：只做第二席基礎設施；未干預 P0、未動凍結證據、未擴張艦隊、未接 GENIE、未結 P0 案。
- 停點：試跑收據落盤即停；後續待 Owner 授權。

## 六項驗收逐項結果

| 項目 | 結果 | 通過檢查 | 說明 |
|---|---|---|---|
| `V1_TOOLCHAIN` | **PASS** | 4/4 | Claude Code 2.1.314 / Node v24.19.0 / npm 11.17.0 / Python 3.12.16 |
| `V2_GO_ENDPOINT_1214` | **PASS** | 10/10 | Go /v1/models 列 deepseek-v4.1-flash（DeepSeek V4.1 Flash 1214、canonical deepseek/deepseek-v4.1-flash-1214）；/v1/usage 200 |
| `V3_CLAUDE_CONFIG` | **PASS** | 8/8 | Go anthropic 端點；主模型／opus／sonnet／haiku／subagent 全釘 1214；設定零金鑰 |
| `V4_AES_MOUNT` | **PASS** | 10/10 | 穩定版 AES 1.1.2 四組指紋相符；adapter verify/version/doctor 通過；掛載未漂移 |
| `V5_ORCA_PROFILE` | **BLOCKED_OWNER_MUST_OPEN** | 5/5 | 靜態 Manual＋唯讀＋telemetry off 全過；Orca App 未開啟 → live 套用／派工待 Owner 開啟 |
| `V6_ISOLATED_TRIAL` | **PASS** | 8/8 | 隔離目錄＋唯讀 profile＋僅 Read 工具，經 Go 1214 成功回傳探針，未改檔、無憑證外洩 |

## 版本／模型／指紋申報

| 項目 | 值 |
|---|---|
| 模型（全釘） | `deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214；canonical `deepseek/deepseek-v4.1-flash-1214`） |
| Claude Code | `2.1.314` |
| AES / AMBP / profile | `1.1.2` / `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` / `aes-joint` |
| Orca CLI / App | `1.4.321` / `not_running` |
| 金鑰 | 只在環境變數 `OPENCODE_API_KEY`（present=True，user_scope=True）；secret scan ok=True（1019 files） |

### AES 1.1.2 四組 tree canonical SHA-256

| 元件 | 版本 | 檔案數 | SHA-256 |
|---|---|---|---|
| `aes` | `1.1.2` | 766 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` |
| `ckrs` | `0.9.0` | 58 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` |
| `pa-ases-blueprint-compiler` | `0.6.1` | 60 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` |
| `pa-ases-fde-stack` | `0.5.1` | 62 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` |

- 薄適配 sha256：`10efa3da8f128035a2996f50f587d14e4c7842a402b68de81ca6cc4559c40ce2`；pins sha256：`58693b25dcbcddd2fabdefac78f394147a8ef2d87c2efc55bf666a4b556b2309`
- 掛載來源：封存包 `AES/gpt-upgrade-2026-12-26-v112`（穩定版 1.1.2）；全域 Codex 快取已漂移，**未使用**；候選版 `r23` 未使用。
- 注意：本次環境找不到題定規格包實體（`~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/`），六項清單依 Owner 任務原文＋研究 29 號＋官方文件重建，明記於 `specs/SPEC-PACK-STATUS.md`。

## 卡點與 Owner 下一步（唯一 blocker）

- **Orca 未開啟**：`orca status --json` 回 `app.running=false`、`runtime.state=not_running`。依邊界本席未執行 `orca open`、未啟動或聚焦 GUI。
- 已備妥並通過靜態驗證：`orca/seat2-readonly.profile.json`（Manual、無 yolo/bypass、協調者核准關閉、巢狀深度 1、telemetry opt-out、唯讀工具）與 `orca/validate_orca_profile.py`。
- Owner 開啟 Orca 後，請照 `orca/ORCA-OWNER-OPEN.md` 套用 Machine-local 的 Agent Permissions=Manual、Claude Code launch defaults、telemetry off，再跑 live 派工驗證；本席未宣稱已套用到 Orca。

## 交付物地圖

- `HANDOFF.md`：第二席派工、唯讀邊界、模型硬門、已知限制（含 Claude Code context 200K）與 AES P1／SWNF GENIE Gen1 消費方式。
- `receipts/MOUNT-RECEIPT.json` / `.md`：AES 1.1.2 薄適配與唯讀掛載收據（四組指紋、來源 ZIP sha、adapter sha、doctor 摘要、全域快取漂移紀錄）。
- `receipts/TRIAL-RECEIPT.json` / `.md`：六項逐項結果、版本／模型／指紋申報、secret scan、JIT 狀態連結。
- `claude/`：Go 端點＋1214 全釘設定模板、seat-local profiles、env-only 金鑰包裝器 `claude-seat2.ps1`（＋`.cmd`）、唯讀 profile、靜態驗證器。
- `aes-adapter/`＋`mount/aes-stable-1.1.2/`：唯讀薄適配、pins、封存包解出的穩定版四元件、Claude skill 指標。
- `orca/`：Manual＋唯讀 profile、驗證器、Owner 開啟後套用清單、telemetry opt-out helper（未執行）、`ORCA-DISPATCH-EVIDENCE.json`（如實記 `dispatch_executed=false`／`BLOCKED_OWNER_MUST_OPEN`）。
- `harness/`：`seat2_harness.py`（JIT 動態 DAG＋LOOP/RCA＋六項 runner）、`jit-state.json`、`DAG.json`、`write_readme.py`。
- `trial/raw/`、`logs/harness-run.log`：逐項 raw 證據與執行日誌。
- `specs/`：規格包缺席紀錄、席位規則重建、設定／唯讀 profile／適配／試跑清單規格。
- `evidence/sources/`：OpenCode Go 與 Orca 官方文件快照、Go 目錄／usage、Orca 狀態、工具版本觀測。
- `review/`：independent fresh-eyes review（`verdict.json`、`REVIEW-REPORT.md`、`DISPOSITION.md`）。
- `MANIFEST.sha256`：封存內容雜湊清單（涵蓋本目錄所有內容檔，排除 manifest 自身與 `seal/**`）；`seal/CONTENT-SEAL.json` 記錄封存指紋，`seal/REMOTE-READBACK.json` 記錄遠端讀回對帳。

## 重跑方式（不印金鑰）

```powershell
$py = '<bundled python 3.12>'
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
& $py -B -X utf8 harness\seat2_harness.py
```

> 需在具 `OPENCODE_API_KEY` 環境變數與網路的前提下執行；harness 只在記憶體讀取金鑰，所有落盤輸出掃描確認零金鑰。
