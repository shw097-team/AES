# Lane Integration — 三名並行唯讀子代理 → 單一 v1 AMBP

Main 是唯一 canonical writer；以下三個 lane 只讀研究、不共享可寫狀態。所有 lane 結論均為 SUPPORT/LIMITED，不升格 Owner 明示，不宣稱 v1 已施工或已發布。

| Lane | 子代理交付 | 關鍵統計 | Main 整合落點 |
|---|---|---|---|
| A Requirements | `lane-requirements.md/.json` | 35 來源、65 invariants、86 workpackages（78 領域 + 8 教程 EXT）、214 req rows（r12 106 + v1 108 MUST 候選）、156 OPEN risks、24 conflicts | 收斂為 24 條 additive `REQ-AES-107..130`；r12 106 條全文保留；156 risks → 20 條具名 CR crosswalk + active closure gates |
| B Tools/Workstreams | `lane-tools-workstreams.md/.json` | 189 named tools（67 ACTIVE、56 JIT、36 CANDIDATE、18 SUPPORT、9 REJECTED、3 N/A）、78 workstreams、30 anti-degradation rules、10 not-covered | 合併為 `TOOLCHAIN-REGISTRY.json` 229 項（含 8 mandatory toolchain + custom anti-patterns）、`TOOL-COVERAGE.md`、`WORKSTREAMS.tsv` 78 包 + 11 gates |
| C Reverse/Tutorial/Audit | `lane-reverse-tutorial-audit.md/.json` | 225 unique source paths、10 卷 242 SRC（137,106 行、4,683,839 bytes，10/10 hash）、58 curated（44 adopt/12 support/2 reject）、24 reverse backlog、16 adversarial（12 P0/4 P1） | 16 adversarial → CR-V1-01..20/REQ-107..130/negative self-checks；教程只列 SUPPORT/CANDIDATE，242 機械索引不宣稱語義 PASS |

## 整合後 canonical 數字

- Requirements：**130**（r12 106 verbatim + v1 24 active）
- DAG：**208**（r12 119 verbatim + v1 89 = 78 workstreams + 11 gate/delivery）
- Acceptance：**228**（r12 177 verbatim + v1 48 positive/negative for 24 req + 3 cross-audit cases）
- Tool/technology/method registry：**229** named entries，8 mandatory toolchain（OpenSpec/mise/REA/zizmor/Node/Python/pytest/Git）
- CR register：**20**（all linked to REQ + closure gate + owner + closure requirement；baseline OPEN，addressed by v1 scope）
- Source index：**354** files（核心 21 + 六組前序研究 333）

## 不放進 canonical 的內容

Lane 報告中的 108 條 `V1-MUST-*` 候選、B 的 189 工具/30 ADR、C 的 16 adversarial 均保留為研究證據與 coverage input，不新增第二份行為規格或第二 SSOT。若候選與 canonical 有差異，以 `sources.json`/OpenSpec 為唯一行為規格，差異列入 `governance/CR-REGISTER.md` 或 `TOOL-COVERAGE.md` 的 not-covered/CR_OPEN；需要提升時走 CR/recompile，不由研究代理自行升級。

