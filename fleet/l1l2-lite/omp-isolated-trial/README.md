# OMP（Oh My Pi）隔離試跑

> **定位**：只驗一條接線；不是 L2 調度器啟用、不是常駐、不是 runtime、不是第二帳本。  
> **宣稱上限**：`TEST_ENV_ONLY`；`trial_pass != enabled`。正式以 omp 頂 L2 調度另待 Owner 授權。

## 本試跑驗什麼

1. 在 Windows 上以 headless `omp -p` 程式化喚出。
2. 載入**假契約**與實際 L1 薄投影（`fleet/l1l2-lite/projection/CURRENT.json`）。
3. 以受限工具面（只 `read,write`；無 bash/task/eval/web）讀契約與投影，寫回 typed `HANDOFF.typed.json`。
4. 程序乾淨退出（exit 0、無殘留背景程序）。
5. 收據記成功／失敗原因與耗時；失敗照實降級，不假完成。

## 設定小改（只在本目錄）

- `approvalMode: write`（關掉預設 yolo；因 bash 不在工具面，write 只覆蓋本 run dir 的 HANDOFF 寫入）。
- `task.maxConcurrency: 1`（壓低並發；且 `task` 工具本身未暴露）。
- 工具面只 `read,write`（`--no-tools --tools read,write`）；投影／契約檔在 run dir 內為唯讀，run dir 只有契約、投影、schema 與允許的 HANDOFF 輸出。

## 模型供應

此試跑只驗接線，**不呼叫 Go／第二席 checker、不呼叫外部模型 API**。它啟動一個短命 `127.0.0.1` OpenAI-compatible mock provider，回傳固定 thinking-probe 與 scripted `read`/`write` tool calls；OMP 本身是真 CLI（`@oh-my-pi/pi-coding-agent@19.8.15`），經 Bun `1.5.0` 執行。所有請求只到 localhost，程式中移除 `OPENCODE_API_KEY` 等模型金鑰環境變數。

## 釘版

- `@oh-my-pi/pi-coding-agent`：`19.8.15`
- `bun`：`1.5.0`
- 安裝鎖檔：`vendor/omp/package-lock.json`（vendor 執行檔不入 git；有 pinned integrity）

## 執行

```powershell
$py = '<bundled python 3.12>'
& $py -B omp_headless_trial.py --receipt-out <path\to\receipt.json>
```

試跑通過只代表 `WIRING_ONLY_COMPLETE`；`formal_l2_use_enabled=false`、`awaiting_owner_authorization=true`。
