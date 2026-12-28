#!/usr/bin/env python3
"""Render the Seat 2 README.md from the final receipts (no secrets)."""
from __future__ import annotations

import json
from pathlib import Path

SEAT = Path(__file__).resolve().parents[1]
r = json.loads((SEAT / "receipts" / "TRIAL-RECEIPT.json").read_text(encoding="utf-8"))
m = json.loads((SEAT / "receipts" / "MOUNT-RECEIPT.json").read_text(encoding="utf-8"))

ver = r["versions"]
mod = r["models"]
auth = r["auth"]
fp = r["fingerprints"]

lines: list[str] = []
lines += [
    "# L3 第二席（Claude Code）— 簡易基礎落地",
    "",
    f"- 狀態：`{r['overall_status']}`（run_id `{r['run_id']}`，`{r['created_at_utc']}`）",
    f"- 白話結論：{r['summary_zh']}",
    "- 邊界：只做第二席基礎設施；未干預 P0、未動凍結證據、未擴張艦隊、未接 GENIE、未結 P0 案。",
    "- 停點：試跑收據落盤即停；後續待 Owner 授權。",
    "",
    "## 六項驗收逐項結果",
    "",
    "| 項目 | 結果 | 通過檢查 | 說明 |",
    "|---|---|---|---|",
]
notes = {
    "V1_TOOLCHAIN": "Claude Code 2.1.314 / Node v24.19.0 / npm 11.17.0 / Python 3.12.16",
    "V2_GO_ENDPOINT_1214": "Go /v1/models 列 deepseek-v4.1-flash（DeepSeek V4.1 Flash 1214、canonical deepseek/deepseek-v4.1-flash-1214）；/v1/usage 200",
    "V3_CLAUDE_CONFIG": "Go anthropic 端點；主模型／opus／sonnet／haiku／subagent 全釘 1214；設定零金鑰",
    "V4_AES_MOUNT": "穩定版 AES 1.1.2 四組指紋相符；adapter verify/version/doctor 通過；掛載未漂移",
    "V5_ORCA_PROFILE": "靜態 Manual＋唯讀＋telemetry off 全過；Orca App 未開啟 → live 套用／派工待 Owner 開啟",
    "V6_ISOLATED_TRIAL": "隔離目錄＋唯讀 profile＋僅 Read 工具，經 Go 1214 成功回傳探針，未改檔、無憑證外洩",
}
for it in r["items"]:
    ok = len([c for c in it.get("checks", []) if c.get("ok")])
    total = len(it.get("checks", []))
    lines.append(f"| `{it['id']}` | **{it['result']}** | {ok}/{total} | {notes.get(it['id'], '')} |")

lines += [
    "",
    "## 版本／模型／指紋申報",
    "",
    "| 項目 | 值 |",
    "|---|---|",
    f"| 模型（全釘） | `{mod['primary_model_id']}`（{mod['display_name']}；canonical `{mod['canonical_id']}`） |",
    f"| Claude Code | `{ver['claude_code']}` |",
    f"| AES / AMBP / profile | `{ver['aes_product']}` / `{ver['ambp_revision']}` / `{ver['aes_profile']}` |",
    f"| Orca CLI / App | `{ver['orca_cli']}` / `{ver['orca_app_observed']}` |",
    f"| 金鑰 | 只在環境變數 `{auth['env_var']}`（present={auth['present']}，user_scope={auth['user_scope_persisted']}）；secret scan ok={auth['secret_scan_ok']}（{auth['secret_scan_files_scanned']} files） |",
    "",
    "### AES 1.1.2 四組 tree canonical SHA-256",
    "",
    "| 元件 | 版本 | 檔案數 | SHA-256 |",
    "|---|---|---|---|",
]
for c in fp["components"]:
    lines.append(f"| `{c['name']}` | `{c['version']}` | {c['files']} | `{c['observed_tree_canonical_sha256']}` |")
lines += [
    "",
    f"- 薄適配 sha256：`{fp['aes_adapter_sha256']}`；pins sha256：`{fp['aes_pins_sha256']}`",
    f"- 掛載來源：封存包 `AES/gpt-upgrade-2026-12-26-v112`（穩定版 1.1.2）；全域 Codex 快取已漂移，**未使用**；候選版 `r23` 未使用。",
    "- 注意：本次環境找不到題定規格包實體（`~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/`），六項清單依 Owner 任務原文＋研究 29 號＋官方文件重建，明記於 `specs/SPEC-PACK-STATUS.md`。",
    "",
    "## 卡點與 Owner 下一步（唯一 blocker）",
    "",
    "- **Orca 未開啟**：`orca status --json` 回 `app.running=false`、`runtime.state=not_running`。依邊界本席未執行 `orca open`、未啟動或聚焦 GUI。",
    "- 已備妥並通過靜態驗證：`orca/seat2-readonly.profile.json`（Manual、無 yolo/bypass、協調者核准關閉、巢狀深度 1、telemetry opt-out、唯讀工具）與 `orca/validate_orca_profile.py`。",
    "- Owner 開啟 Orca 後，請照 `orca/ORCA-OWNER-OPEN.md` 套用 Machine-local 的 Agent Permissions=Manual、Claude Code launch defaults、telemetry off，再跑 live 派工驗證；本席未宣稱已套用到 Orca。",
    "",
    "## 交付物地圖",
    "",
    "- `HANDOFF.md`：第二席派工、唯讀邊界、模型硬門、已知限制（含 Claude Code context 200K）與 AES P1／SWNF GENIE Gen1 消費方式。",
    "- `receipts/MOUNT-RECEIPT.json` / `.md`：AES 1.1.2 薄適配與唯讀掛載收據（四組指紋、來源 ZIP sha、adapter sha、doctor 摘要、全域快取漂移紀錄）。",
    "- `receipts/TRIAL-RECEIPT.json` / `.md`：六項逐項結果、版本／模型／指紋申報、secret scan、JIT 狀態連結。",
    "- `claude/`：Go 端點＋1214 全釘設定模板、seat-local profiles、env-only 金鑰包裝器 `claude-seat2.ps1`（＋`.cmd`）、唯讀 profile、靜態驗證器。",
    "- `aes-adapter/`＋`mount/aes-stable-1.1.2/`：唯讀薄適配、pins、封存包解出的穩定版四元件、Claude skill 指標。",
    "- `orca/`：Manual＋唯讀 profile、驗證器、Owner 開啟後套用清單、telemetry opt-out helper（未執行）、`ORCA-DISPATCH-EVIDENCE.json`（如實記 `dispatch_executed=false`／`BLOCKED_OWNER_MUST_OPEN`）。",
    "- `harness/`：`seat2_harness.py`（JIT 動態 DAG＋LOOP/RCA＋六項 runner）、`jit-state.json`、`DAG.json`、`write_readme.py`。",
    "- `trial/raw/`、`logs/harness-run.log`：逐項 raw 證據與執行日誌。",
    "- `specs/`：規格包缺席紀錄、席位規則重建、設定／唯讀 profile／適配／試跑清單規格。",
    "- `evidence/sources/`：OpenCode Go 與 Orca 官方文件快照、Go 目錄／usage、Orca 狀態、工具版本觀測。",
    "- `review/`：independent fresh-eyes review（`verdict.json`、`REVIEW-REPORT.md`、`DISPOSITION.md`）。",
    "- `MANIFEST.sha256`：封存內容雜湊清單（涵蓋本目錄所有內容檔，排除 manifest 自身與 `seal/**`）；`seal/CONTENT-SEAL.json` 記錄封存指紋，`seal/REMOTE-READBACK.json` 記錄遠端讀回對帳。",
    "",
    "## 重跑方式（不印金鑰）",
    "",
    "```powershell",
    "$py = '<bundled python 3.12>'",
    "$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'",
    "& $py -B -X utf8 harness\\seat2_harness.py",
    "```",
    "",
    "> 需在具 `OPENCODE_API_KEY` 環境變數與網路的前提下執行；harness 只在記憶體讀取金鑰，所有落盤輸出掃描確認零金鑰。",
    "",
]
(SEAT / "README.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("README.md written")
