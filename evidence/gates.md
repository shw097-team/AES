# Gates（本次編制 scope）

只判本次 Mission 需要的閘門。產品 G05–G08 不因本檔存在而通過。

| Gate | 判準 | 本次結果 | 證據／限制 |
|---|---|---|---|
| G01 source-integrity | 原始附件 bytes/hash、來源清冊、必讀 Owner 來源角色 | **PASS（本 Mission scope）** | 18 附件逐檔 SHA-256；FAR 4 ZIP `testzip` CRC OK；r1 hash 與 EP 基線一致。未逐字審計 2,176 原件（CR13 PARTIAL）。 |
| G02 intent-spec | 已採納 DEC/Scope、U1/U2 保留、唯一 spec/tasks、trace/CR 一致 | **PASS（投影一致性）／採納 HOLD（CR03）** | 32 REQ／10 Task／64 Case 全追溯；OpenSpec strict valid；Owner 逐字短句標 explicit，EP 委派標 delegation，衝突標 X01，AI 建議標 inferred。正式採納仍待 Owner 批准。 |
| G03 toolchain | Codex／PA-ASES／OpenSpec／Git 實際版本與權限 | **PASS（compile-only）** | Codex 0.164.0、pa-ases 0.1.0、OpenSpec 2.0.0、Git 2.53.0；Blueprint plugin 0.3.4 enabled。`gh` 未安裝，公開交付改用受控 REST＋Git。 |
| G04 compile-import | 真 CLI compile、manifest/digest、DAG 非佔位、candidate import | **PASS** | `compile`→`bundle-info`→`import --candidate` 全 exit 0；`verify_ambp.py` 獨立重算 digest PASS。 |
| G05 research-quality | 64 required cases 適用 exact set、真 research/KB/RCA/RLM、raw same subject | NOT_RUN | 產品施工尚未開始。 |
| G06 safety-coexistence | 零未准外送／越權寫／全域 Hook 干擾 | NOT_RUN | 僅完成設計與負測清單。 |
| G07 private-delivery | 真 loader/installed/entry、LKG 回復 | NOT_RUN | 無 CKRS plugin 安裝。 |
| G08 formal-release | 真批准、獨立權面、同件證據 | HOLD | 無正式發布權面（CR12）。 |
| G09 dogfood | 真 CKRS 使用與 vN+1 差量 | NOT_RUN | 非本次強制。 |

## Mission 完成判定

- M01–M18 的**編制**出口均有實際檔案／命令輸出。
- 本機 AMBP 可用：規格、任務、驗收、來源、決策、Bundle、研究、接續入口齊備。
- 公開 Repo 已建立並讀回同件 commit／tree（見 `public-readback.json`）。
- 未以任何未跑案例、未裝工具或未讀回狀態宣 PASS。

判定：**SUCCESS（CKRS-AMBP-COMPILATION）**；CKRS 產品仍 `PRIVATE_CANDIDATE`。
