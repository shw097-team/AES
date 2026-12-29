# Chat／Work 同件功能測試（R24 前置，待 Owner 執行）

> 現況：Chat 與 Work 的 plugin 已私人安裝並完成**唯讀**觸發（見 `CHAT-WORK-INSTALL.json`）。
> 缺的是**真功能**：Chat 實際產出四 PACK、Work 實際跑一輪 fde-execute。
> 這一步必須由 Owner 在已登入的帳號操作；主控負責驗收與落證，不代替登入或同意。

## 0. 共同輸入

一律使用 `delivery/chat-work-fixture.md` 的需求段（原樣貼上）。兩個宿主用同一份，才叫同件。

## 1. Chat：Blueprint Compiler 真功能

1. 新開一個 Chat 對話（私人），確認 `pa-ases-blueprint-compiler` 已掛載。
2. 貼上 fixture 的「需求」段，並加一句：
   `請用 pa-ases-blueprint-compiler 依 DISCOVERY → COMPILE 產出四個 PACK 與 bundle.json，並把五個檔案打包成 zip 給我下載。`
3. 下載 zip，回報檔名與大小。

**驗收（主控在本機跑，不看聊天文字）**

```powershell
# 解壓到隔離目錄後
python -m pa_ases import --bundle <解壓後的 bundle 目錄> --root <新的工作根>
python -m pa_ases status --root <新的工作根>
Get-Content <新的工作根>\imports\<bundle-digest前8碼>\dag.tsv
```

- `import` 必須成功且 digest 自洽（重算四個 PACK 的 sha256 與 `bundle.json` 相符）。
- `status` 必須可讀回 state；`dag.tsv` 必須有切片列。
- A1/A2/A3 三個 atom 必須能在 PACK 內逐字找到（`Select-String` 三個 id）。

## 2. Work：FDE Stack 真功能

1. 在 Work 匯入同一份 bundle（或由主控提供 `import` 後的 bundle 目錄）。
2. 貼上：
   `使用 fde-execute 執行這個 bundle 的 READY 切片，做到 checkpoint；中途停止後再續跑一次。`
3. 完成後回報：切片 id、`current.json` 路徑、續跑前後的事件數。

**驗收（主控在本機跑）**

```powershell
python -m pa_ases status --root <Work 回報的工作根>
```

- `status` 必須顯示該切片 checkpoint 與續跑後狀態；事件不得重複套用（比對 `events.jsonl` 的 id）。
- 若 Work 只回文字、沒有可讀回的 state 檔，一律記 `PARTIAL`，不得記 PROVEN。

## 3. 回報格式（Owner 只需回這三行）

```
host=chat|work
artifact=<zip 或目錄路徑>
result=<成功|錯誤碼>
```

## 4. 判定

| 情況 | D01/D02/D05 |
|---|---|
| 只完成唯讀觸發 | PARTIAL（現況） |
| 回傳可 `import` 的 bundle | Chat 可記 PROVEN（D01） |
| 回傳可 `status` 讀回的 state 且續跑無重複 | Work 可記 PROVEN（D02） |
| 兩者用同一 fixture | D05 可記 PROVEN |

PROVEN_LOCAL 不得冒充正式宿主資格；正式 BX 仍以受保護 qualification 為準。
