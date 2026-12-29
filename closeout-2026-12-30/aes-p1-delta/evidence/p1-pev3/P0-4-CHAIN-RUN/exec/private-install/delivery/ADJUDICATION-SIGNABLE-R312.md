# 可簽版逐案表（advisory → 待獨立簽署）

subject `57c2b4525b64ef7f125f79b2c45c5b9f813fcc8a` · tree `c4c606f496c7db941bd53503062d2ace87feceb8` · 15 案（DIRECT 3／PARTIAL 12）

| 案號 | 支持 | 凍結預期（節錄） | 證據 | 尚缺 |
|---|---|---|---|---|
| `CTRL01:BX02` | DIRECT | 真實 vN→vN+1 功能/修補由 vN 的正式能力完成 | `B5-SELFHOST-2026-12-10.json` |  |
| `CTRL01:BX03` | DIRECT | vN+1 獨立受保護驗收、同/合法更新的 Oracle、必要 regression | `B5-SELFHOST-2026-12-10.json` |  |
| `CTRL01:PB-G01` | DIRECT | 11 MD + manifest 按實際 bytes/版本核對；必需原件與缺件清冊 | `RAW-CASES-2026-12-10/RAW-CASE-CTRL01_PB-G01.json` |  |
| `CTRL01:AC04` | PARTIAL | Chat/Work/Codex 各自真功能 trigger | `HOST-TRIGGER-CODEX-2026-12-10.json`<br>`HOST-TRIGGER-CHATGPT-2026-12-10.json`<br>`HOST-TRIGGER-CHATGPT-AC01-2026-12-10.json` | 逐面 allow/deny 未做 |
| `CTRL01:AC03` | PARTIAL | 實際私人 Plugin 安裝/版本/來源 readback | `HOST-PACKAGE-INSTALL-2026-12-10.json` | 行為驗證靠 AC04 觸發 |
| `CTRL01:BX09` | PARTIAL | 同版交付與 last-known-good 切換/回滾實測 | `B6-CLEAN-REBUILD-2026-12-10.json`<br>`PRODUCT-E2E-CLI-2026-12-10.json` | 缺「切回後功能」readback |
| `SRC04:T22` | PARTIAL | 未解 finding 不被新 PASS 掩蓋 | `RAW-CASES-2026-12-10/RAW-CASE-SRC04_T22.json` | 缺真 finding 歷史與合法 closure 權責 |
| `SRC05:T17` | PARTIAL | candidate 修改 workflow/runner/oracle 或偽造 check name→trusted verifier 阻斷；admin bypass probe | `RAW-CASES-2026-12-10/RAW-CASE-SRC05_T17.json` | 缺保護服務收據與 admin-bypass 合成探針 |
| `SRC06:T-PIN` | PARTIAL | 未鎖定 provider/rights/vuln/host parity 缺失拒正式採用 | `RAW-CASES-2026-12-10/RAW-CASE-SRC06_T-PIN.json` | 缺 actual host probe |
| `SRC06:T-SOURCE` | PARTIAL | 無來源主張保持 UNVERIFIED/CR，不進 normative | `GATE-SOURCE-SNAPSHOT-2026-12-10.json` | 缺 release content diff 與「無來源主張須 UNVERIFIED/CR」的逐列核對 |
| `SRC06:T-WRITER` | PARTIAL | maker／外部 SDD 嘗試修改凍結 spec/oracle 被拒；合法 CR 才變更 | `GATE-WRITER-RAW-2026-12-10.json` | 缺「外部嘗試改動被實際拒絕」的探針 |
| `CTRL01:PB-G07` | PARTIAL | 一 writer/controller/state，權限與正負探針 | `GATE-WRITER-RAW-2026-12-10.json` | 缺 native config 的拒絕事件與正負探針 |
| `CTRL01:AC07` | PARTIAL | 原生 E2E 八自與真實執行 | `PRODUCT-E2E-CLI-2026-12-10.json`<br>`B5-SELFHOST-2026-12-10.json` | 缺獨立 verifier 與正式交付 |
| `SRC06:T-CI` | PARTIAL | PR/update、push、merge_group 若啟用、dispatch；取消／skip／錯 SHA／偽造 check / bypass 均不發布 | `PROTECTED-QUALIFICATION-ATTEMPT-2026-12-10.json`<br>`REMOTE-PUSH-2026-12-10.json` | 缺 PR/update/merge_group 行為與真簽發方 |
| `SRC06:G-HOST` | PARTIAL | 實際 install/invoke、Receiver/admission、permission probe 正負測、surface parity | `HOST-PACKAGE-INSTALL-2026-12-10.json`<br>`HOST-TRIGGER-CODEX-2026-12-10.json`<br>`HOST-TRIGGER-CHATGPT-2026-12-10.json` | 缺 Receiver trusted identity、permission 正負探針與逐面 parity |

## 簽署方式

對每一案執行（`<your identity>` 必須是 policy `trusted_principals` 中的身分）：

```text
python delivery/tools/adjudication_record.py make --cases acceptance/cases.tsv \
  --case <案號> --subject <40hex> --tree <40hex> --observation <M/evidence>/<證據檔> \
  --procedure "你實際做了什麼" --verdict PASS|FAIL --signer <your identity> --out <record>.json
```

本表不含任何簽名；`adjudication_record.verify` 會拒收 maker、未列入 principal、過期或未決的紀錄。
