# Gates（r2）

只判本 Mission 與施工入口。產品 G05–G08 不因本檔存在而通過。

| Gate | 判準 | 本次結果 | 證據／限制 |
|---|---|---|---|
| G01 source-integrity | 原始附件 bytes/hash、來源清冊、Owner 來源角色 | **PASS（本 Mission）** | 18 附件；ATT-03 漂移已記（CRLF）；FAR 4 ZIP CRC OK。未逐字審計 2,176 原件（CR13 PARTIAL）。 |
| G02 intent-spec | 已採納 DEC/Scope、U1/U2 保留、唯一 spec/tasks、trace/CR 一致 | **PASS（投影與採納）** | 32 REQ／64 scenario／10 Task；strict valid；delegated approval；intent-map 有處置。 |
| G03 toolchain | Codex／PA-ASES／OpenSpec／Git 實際版本與權限 | **PASS（施工入口）** | 版本與 pin 見 `pins.json`；native 接縫缺陷由 wrapper 補。 |
| G04 compile-import | 真 compile、manifest/digest、DAG、candidate/formal import | **PASS** | `2026.12.14-ckrs-2`；formal=true、scope OPEN、C01 READY。 |
| G05 research-quality | 64 required cases、真 research/KB/RCA/RLM、raw same subject | **NOT_RUN** | 產品施工未開始。 |
| G06 safety-coexistence | 零未准外送／越權寫／全域 Hook | **NOT_RUN** | 設計與負測清單有；未跑產品。 |
| G07 private-delivery | 真 loader/installed/entry、LKG 回復 | **NOT_RUN** | C01 才建 Loader。 |
| G08 formal-release | 真批准、獨立權面、同件證據 | **NOT_APPLICABLE** | 施工採納不等於產品發布；CR11/12 待有權者。 |
| G09 dogfood | 真 CKRS 使用與 vN+1 差量 | **NOT_RUN** | 非本輪強制。 |

## 判定

- 施工就緒、切片就緒（C01）、正式匯入：有真檔案與命令輸出。
- 產品驗收與發布：未成立，不得以 gate READY 代替。
- 判定：**REPAIR_COMPLETE（CKRS-AMBP-REPAIR）**；CKRS 產品仍 `PRIVATE_CANDIDATE`。
