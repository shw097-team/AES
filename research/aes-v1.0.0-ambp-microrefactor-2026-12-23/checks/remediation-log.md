# Remediation Log — Detect → RCA → Patch → Recompile → Regression

## Loop 0 — 初始自檢

- 初次 compile 成功（bundle 6 payload、scope OPEN），但 `run_checks.py` 首跑得到 **105 blocking findings**。
- 分類：
  1. 檢查器假陽性：r12 DAG 多依賴分隔符是 `;`（新任務用 `,`），檢查器只切 comma，誤報 10 個未知依賴與 95 個不可達任務。
  2. 檢查器 ID 命名假設：workstream ID 實際為 `K01/BC01/FDE-01/CORE-01`，檢查器誤期望 `K-01/BC-01/FDE01/CORE01`。
  3. 真覆蓋缺口：新 `REQ-AES-120`、`REQ-AES-127` 未被任何 workstream `required_reqs` 明示映射。
  4. Registry 對齊：工具 `required_by` 用短前綴 `REQ-109`，與 canonical `REQ-AES-109` 不一致；檢查器 regex 亦假設短格式。
  5. 檢查器措辭/數字判斷：以字面子串查找 `max_*` 與裸 `236`（被 hash 命中），造成假陽性。

## Loop 1 — 修補

- 修正檢查器：依賴按 `[,;]` 切分；workstream 命名對齊；REQ regex 改 `REQ-AES-\d+`；計數衝突改 token regex；invariant phrase 對齊 canonical 文句。
- 修正 canonical 生成器：E 工作包 `required_reqs` 補入 `120,127`（E07 SBB/TRC 與 E12 packaging 亦於 expected 明列），確保 REQ-120/127 被多個 active workstream 覆蓋。
- 修正工具 registry 生成器：`REQ-109` → `REQ-AES-109`（全 189 lane tools 映射），並修正檢查器只接受完整 canonical ID。
- 重編（bundle digest 更新）並重跑：findings **105 → 29**；剩餘為 FDE/CORE ID 假設（24）＋1 個措辭＋final gate pending review。

## Loop 2 — 修補

- 修正 FDE/CORE workstream ID 期望為 `FDE-01..12`、`CORE-01..12`；單一 writer invariant phrase 對齊「唯一 canonical writer」。
- 重跑：17 個結構/防禦/覆蓋檢查全部 PASS，**0 blocking**；final gate 只因 fresh independent review PENDING 而 FAIL_CLOSED（預期，不是缺陷）。

## Loop 3 — 研究 lane 合併

- 合併 A/B/C 並行 lane（214 requirement candidates、189 tools、78 workstreams、16 adversarial、24 backlog）。
- 將 B 的 189 named tools + 30 anti-degradation rules + 10 not-covered 合併入單一 `TOOLCHAIN-REGISTRY.json`（229 entries total，含 8 mandatory）；所有 required_by 對齊 canonical REQ。
- C 的 242 教程語義限制、AIKD/NRTV/QMD/host/CEE/A1-A2/version/SBB/terminal/治理過重等 16 adversarial 全部對應到 20 CR 與新 REQ/negative checks；不將 242 機械索引或 58 curated 升格為語義 PASS。
- 重跑：仍 0 structural blocking；待 fresh independent review → final gate。

## 待續

- Independent fresh Reviewer 審查後如有 blocking finding，依同流程再開 Loop 4，不得只改摘要；若 ACCEPT，更新 final gate、SELF-CHECK-REPORT、manifest 與遠端 readback。

## Loop 4 — 晚到 fresh Review REWORK：工具 required_by 非 canonical token

- 觸發：一輪較晚回傳的獨立審查（已封存於 `checks/reviews/round3-late-reworks-tool-canonical-ids.json`）指出 `TOOLCHAIN-REGISTRY.json` 有 31 entries／42 個 token 不是 canonical `REQ-AES-NNN`（例如 `REQ-AES-108,114,122` 中的裸 `114`、`122`），而 `run_checks.py` 只用 regex 抽取 canonical prefix，會默默忽略裸數字，誤判 PASS。
- RCA：舊正規化只把 `REQ-109` 轉成 `REQ-AES-109`，沒有把逗號後裸數字逐 token 正規化；檢查器未斷言 `required_by` 全部 token 的格式與存在性，屬真正的 checker gap。
- 修補：
  1. `build_docs.py` 對全部 229 個工具逐 token 抽取 1..130 數字並輸出唯一、排序的 `REQ-AES-NNN`；重建 `TOOLCHAIN-REGISTRY.json` 與 `TOOL-COVERAGE.md`。
  2. `run_checks.py` 改為逐 token `fullmatch(REQ-AES-\d{3})`、要求非空、必須存在於 canonical REQ；拒絕任何裸數字/舊前綴。
  3. 將 late REJECT 與前三輪 review 全數封存在 `checks/reviews/round1..3-*`；不刪除反證。
  4. 重跑後 structural 17/17 PASS，`bad_required_by_tokens=0`；fresh Reviewer 重新核對後才標 final ACCEPT。
- 升格：AMBP 狀態由「等待 admission」更正為 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`；v1 runtime/Release 仍未執行。
- 衛生：移除本輪誤建的空目錄 `ambp/`，封存舊 review 到 `checks/reviews/`，見 `CLEANUP-MANIFEST.json`。

