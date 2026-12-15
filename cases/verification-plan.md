# 驗收計畫（64 exact set）

狀態：**NOT_RUN**。本檔定義後續產品施工的 oracle 與證據格式；本 Mission 只凍結分母，不執行產品案例。

## 1. 分母與身分

- `cases.tsv`：64 案（32 REQ × POS/NEG），欄位 `case_id, requirement_id, kind, expected, task_ids, required`。
- `expected-case-ids.json`：exact set；不得少、不得多、不得改名。
- 每個 case 必須綁定 `subject_digest`（被測產品 tree）、host/version、時間、exit、raw_ref。
- `SKIP`／`NOT_RUN` 不作 PASS；required skip 直接 FAIL。

## 2. Oracle 原則

1. Oracle 由 `openspec/changes/build-ckrs/specs/**/spec.md` 的 THEN 衍生；Maker 不得改 expected。
2. 正向案必須經真入口（Loader／Skill／connector／task），不得只驗 JSON schema。
3. 負向案必須證明「正確拒絕＋無副作用」；命令可非零，但 harness 要保留真被測 exit。
4. 同源轉載／衍生索引只算一個 origin；重大 claim 需兩個獨立真來源。
5. 缺 DB／query error／越權不得記 ZERO 或 PASS；用 `NO_MATCH`／`UNAVAILABLE`／`ACCESS_DENIED` 等明確狀態。

## 3. 執行骨架（後續）

```powershell
# 1) 凍結 subject
$subject = "<CKRS product checkout>"
git -C $subject rev-parse HEAD

# 2) 每個 case 一個 raw 目錄；runner 回傳 JSON
# {case_id, verdict, exit, expected, observed, raw_ref, subject_digest, host, version, ts}

# 3) 逐案核對；任何 FAIL/NOT_RUN/SKIP 進入 CR，不以平均分掩蓋
```

建議 runner 介面（薄；不自建第二研究 runtime）：

```text
run_case(case_id, subject, workdir) -> result.json + raw/
```

## 4. 分組與重點

| 群組 | 案例 | 重點 |
|---|---|---|
| 產品獨立／宿主 | CKRS-01/02/03/26/30/31 | 無 PA-ASES 仍可跑；真 Loader；版本同件 |
| 來源與檢索 | CKRS-04–10/14/23 | 三類來源、Session／本地／專案、ACL、頁碼、Web 安全 |
| 多代理／長程 | CKRS-15–18/24 | 真平行、取消、budget、RLM trace、日期窗 |
| 證據 | CKRS-11–13/21/22/29 | 同源、雙獨立、反證、Vault、品質比較 |
| 工程／RCA | CKRS-19/20/32 | 非 PA-ASES 專案、真根因、交接、Dogfood 分離 |
| 交付／治理 | CKRS-25/27/28 | 共存、LKG、候選 vs 正式 |

## 5. 本次不做的理由

EP 明定 C01–C10 不在本 Mission；沒有產品程式、Loader 安裝、真實 KB 或正式 Grant，
執行 64 案只會產生假 PASS 或必然 NOT_RUN。故本檔只交付可施工的 oracle 與 harness 契約。
