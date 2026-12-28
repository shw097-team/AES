# 方法 RCA｜AES-P0-RCA-2026-12-27-01（ROUND6 退件加深）

- 觸發：ROUND5→ROUND6 退件項數 2→4、最高層級由「機制/逾時」加深為
  「身分/行為」；符合「連續兩輪退件未減或最高層級加深」強制方法 RCA。
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
- 本 RCA 不改變工單範圍、不弱化驗收、不改 reviewer prompt/模型/判定條件。

## 1. 方法為何反覆產出「存在性代理」

1. **以欄位存在代替行為重算**：P0-4 的 `fresh_review` 只產生固定 ACCEPT JSON、
   `chain_gates` 只驗欄位與 file hash；SBB/OIRP 被 import 或寫進 trace，但沒有在
   驗證時真正重跑 `assure.consume`、ledger store、SBB dual consumption。
2. **以事後搬移代替執行期受保護**：P0-5 先在 Main `.codex` 跑完，再把 rollout
   複製到 ProgramData 並改寫路徑、重封 receipt；`host --cd` 與
   `session_meta.cwd` 仍指向 Main 可寫 workspace，結構上不可能是真執行證據。
3. **以「存在 / exit 0」代替 fail-closed 判定**：P0-8 gate 無條件 `ok=true`、
   exit 0；guardian 無條件寫入 accepted ledger；builder 從 live `review-output`
   複製 verdict，未綁定該輪 gate receipt 與 archive hash。
4. **以 prompt/路徑宣告代替 OS 身分鏈**：reviewer 仍由 Main 可寫的 npm
   `codex.js` 啟動，Main 可替換該檔並在 reviewer 進程呼叫簽章 oracle。
5. **以單次正向測試代替對抗預審**：修完只跑正向與少量欄位負測，沒有在凍結前
   由 fresh context 子代理按 R2 挖法（改 body、事後搬移、缺判定、偽身分）打自己。

## 2. 方法層修補（已套用）

- **驗收改四軸**：每一項修復都要有 (a) 真路徑行為收據；(b) 負向變異必紅；
  (c) 受保護寫入發生在執行當下；(d) OS 身分鏈與不可冒充證據。預審紀錄落盤
  `PREREVIEW-ROUND7.md`，預審不取代外審，也不宣稱通過。
- **P0-4**：`chain_gates` 實際重跑 `assure.consume`、`assure_v1` parser、OIRP
  ledger/store/route 重算、`sbb_v1.validate_registry` +
  `verify_dual_consumption`，並以 fresh subprocess 重跑；任何 stored ACCEPT
  欄位都不能遮蔽檔案竄改。
- **P0-5**：改成 SYSTEM orchestrator + 低權限 `AESRunWriter` 的受保護 worker；
  oracle 在 host spawn 前由 SYSTEM 凍結，rollout/stdout/stderr/workspace 直接落在
  Main 唯讀的 ProgramData run tree；`run_facade` 不再從 Main `.codex` 找 rollout，
  也不再事後改寫。
- **P0-8**：新增受保護 `gate_verify.py` 驗證簽章/身分/run-binding/Appx runtime；
  ACCEPT/ACCEPT 才 exit 0、合法 REJECT exit 3、缺失/壞簽章 exit 4；REJECT 不寫
  accepted ledger；verdict 只從 immutable archive 讀；reviewer 改用受保護 Appx
  `codex.exe` 並釘 SHA-256。
- **治理**：新增 `DEFECT-TREND.tsv`；每 2 輪或層級加深即更新本方法 RCA；成本門
  依 Owner 規定量測累計牆鐘/token，超門檻先落盤成本報告並續跑。

## 3. 成本與牆鐘（截至 ROUND6）

| 項目 | 實測 |
|---|---:|
| 審查牆鐘合計 | 8048.31 秒（2h 14m 08s） |
| 審查 token 合計（input+output，含 provider cached 計法） | 68,197,517 |
| 退件總數 | 19（R2-R6 合計） |
| 存在性代理退件 | 16 |
| 本指令後重設成本門 | 3 輪或 30,000,000 review tokens，先到者落盤成本報告後續跑 |

## 4. 結論

不收斂的主因不是單一 bug，而是方法論上可接受「有檔案、有欄位、有 exit 0」當
證據。現已把驗收改成真路徑重算、執行期受保護寫入與 OS 身分鏈，並以 fresh
context 對抗預審在凍結前攔截同類問題；後續每輪依趨勢帳驗證邊際收益。
