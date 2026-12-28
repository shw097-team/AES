# AES-P0-RCA-2026-12-27-01 白話結案報告

> **標示：私人標準收斂交付（Private-Enough Convergence Delivery）**
> 依 Owner 2026-12-28 收斂定案＋`PRIVATE-ENOUGH-STANDARD.md`；**不稱工單結案、不稱 PASS**。
> 宣稱上限 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；
> `production_release=false`。

## 一頁結論

我們把 AES r23 這一票在私人自用標準下收斂交付：候選碼凍結在 subject
`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`（1020 files）；
兩次全量測試各 844 outcomes（**839 passed / 5 skipped**）完全一致；安裝端到端通過；
`P0-9` 三套安裝 cache 與 repo/plugin-dist 逐檔一致（`all_identical=true`）；
L2 fresh-context 對抗預審 7C **FAKE_COMPLETION_LEVEL=0**；L1 red→green mutants 10/10。

外審一輪（SYSTEM guardian）因 guardian 工作 45 分鐘執行上限在 R1 gate timeout（1800s）＋
R2 尚未由 gate 收尾前被中止：**R1 無 signed verdict；R2 僅有 unsigned raw stream，
內容為 REJECT**（3 條 blocking findings，指 P0-6 反模板 near-template／歷史 56-capsule
回歸負例證明不足）。**`aes r23 validate --require-review` 真實結果是 exit 1 / FAIL**
（`INDEPENDENT_REVIEW_MISSING` 等），本報告照實列紅，不改成綠；外審 raw 判定原文保存。

依 Owner 收斂與私人夠用標準：本案沒有在攻擊清單中發現可偽造 ACCEPT、fail-open 信任根、
身分偽造或帳本改寫的新途徑；R2 raw finding 與 L2 嚴密度 findings 全部列入四欄位殘餘
（見第五節），不重凍結、不重跑全量、不追雙 ACCEPT。

## 十項完成狀態

| 項目 | 狀態 | 主要證據 |
|---|---|---|
| P0-0 基線回讀 | 完成（TEST_ENV_ONLY） | 三 repo 基線、sealed r14/r18–r22 pins、`test_p0_00_*` |
| P0-1 行為收據與計數 | 完成（附殘餘 R-04/R-05） | 兩次全量 844 outcomes、subject/runner/collected/test_files/stability 綁定、`R23-PYTEST-*` |
| P0-2 四層標籤＋孤兒 | 完成（TEST_ENV_ONLY） | `R23-REGISTRY*.json`、`test_p0_02_*` |
| P0-3 政策閘主路徑 | 完成（TEST_ENV_ONLY） | 單一 `begin_effect`、14 FORBID/3 ESCALATE/path escape/policy_context 負測、L1 mutant |
| P0-4 PA 九閘真證據 | 完成（TEST_ENV_ONLY） | PA commit `9e1dbb5…` / tag `v0.1.0-r23-20261228-p0r8`、`PA-R23-R8-FREEZE/READBACK.json` |
| P0-5 受保護執行與保管 | 完成（TEST_ENV_ONLY） | 新權威 run `run-20261228T104022Z-1ae6dc7b`、SYSTEM orchestrator＋`AESRunWriter`、Main write denied |
| P0-6 AIKD/CKRS 觸發與反模板 | 行為測試綠；附外審缺口 R-01 | `P0-6-CKRS-EVIDENCE-SUMMARY.json`、`test_p0_06_*`；R2 raw 指 near-template/56-capsule 回歸不足 |
| P0-7 四件最小接線與真唯讀探針 | 完成（附 honest limit） | `P0-7-REAL-PROBES.json`、`test_p0_07_*`（marker fallback 為合成，列殘餘） |
| P0-8 獨立審查 gate | 部分（外審無 signed 雙 verdict；validate 紅） | 兩個 reviewer OS 帳號/CNG/trust-store/guardian、Admin 合併 receipt（pending=0）、`GUARDIAN-VALIDATION-7C`；見 R-02/R-03 |
| P0-9 安裝／版本／安全衛生 | 完成（TEST_ENV_ONLY） | `P0-9-INSTALLED-CONSISTENCY.json`（all_identical=true）、`P0-9-INSTALLED-ONLY-E2E.json` ok、delivery pin/zip |

## 收據與計數對帳

- 全量 run1：`run1-receipt.json`，summary `839 passed, 5 skipped in 509.88s`，
  receipt_digest `7820fb3be841e44518feaf0fbdce6fa71a00513f05f295565b4ee8a891d7dd91`，
  log SHA `9e263a39…c20d`。
- 全量 run2：`run2-receipt.json`，summary `839 passed, 5 skipped in 506.92s`，
  receipt_digest `8795e6cd4351f512635835428b161cd2bf48e2e189a31371b5bd5fa0af3d23d1`，
  log SHA `0802ddfd…ad7dc`；node set/outcome/counts 與 run1 相同。
- 計數規則：r22 WP 43、r22 new AC 126、r22 unique 234、inherited AC 315
  （full log 覆蓋 303/315，其餘 12 artifact/command/cross-repo）；r23 added 51、
  unique 844；不把重疊當獨立。
- 預審/突變：L1 P0-0..P0-9 10/10 先紅後綠；L2 7C fresh-context 唯讀對抗預審
  FAKE_COMPLETION_LEVEL=0；L0 PS parser 50 檔 0 syntax error、secret scans 三 repo 0 finding。

## 外審判定原文與 validate 真實輸出

- 外審 run：`r23-p0-e087072ecafb`，開始 `2026-12-28T11:01:14Z`。
  - R1：`ROLE_INVALID`，`RUNNER_RECEIPT_MISSING_OR_TIMEOUT`（gate 等待 1800s 屆期）；
    無 signed verdict。
  - R2：模型 raw stream 於 `11:46:36Z` 完成；範圍 `review.stdout.jsonl` 3,501,015 bytes、
    SHA-256 `971bba72…f95a`，決策 **REJECT**（3 條 blocking findings，見
    `round3/EXTERNAL-ROUND7-R2-RAW-RESULT.json` 與封存 CLOSEOUT 副本）。
  - 機制：guardian 排程工作在 PT45M 執行上限被終止（R1 已用 30m，R2 尚未被 gate 收尾），
    因此沒有 `review-gate-r23-p0-e087072ecafb.json` 或
    `guardian-result-r23-p0-e087072ecafb.json`，也**沒有 signed R1/R2 verdict**。
- R2 raw blocking findings 原文摘錄（完整原文見檔案）：
  1. P0-6 item 3 requires anti-template duplication-degree check with a regression negative
     reproducing historical 56-capsule/~10-content corpus; delivered proof is only a 2-cluster
     fixture plus one verbatim clone; no 56-capsule/~10-variant fixture/test/receipt exists.
  2. `aikd.py` only hashes all 8 capsule fields + 12 prose slots and flags exact
     full-fingerprint duplicates; no duplicate-degree/near-template logic; historical
     definition/mechanism duplicate would not be detected when other fields differ.
  3. AES `R23-ACCEPTANCE-MATRIX.json` `AIKD_WIRING` and `R23-NEGATIVE-MUTANTS.json` lack
     duplicate-template/historical-regression negative proof while GAP-R23-006 is marked CLOSED.
- `validate --require-review` 真實輸出：**exit 1 / `ok=false` / `status=FAIL` /
  `structural_ok=true` / `review_gate=null`**，errors 含 `INDEPENDENT_REVIEW_MISSING` 及
  protected review archive 未生成的一串 `PROTECTED_REVIEW:*`；證據
  `round3/VALIDATE-REQUIRE-REVIEW-RESULT.json` 與 `.stdout.json`。不改程式讓它變綠。

## 封存指紋與交付成果

- 候選 subject：`e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`（1020 files）。
- 凍結收據：`AES/evidence/r23/AMBP/r23/R23-FREEZE.json`，SHA-256
  `fe552fb6e0731e08b2d701e282eecaf08fbcdd9a28ba5448cdad9ff46eba511a`；
  pin pre-review self-check SHA-256 `3c5b52a463fa36886b53052d3cf833c45734dfd1ad72c019ae729b70c0a90084`。
- AES package：版本 1.1.2 / r23-20261227；plugin tree SHA `5429be72…b09ac`；
  release ZIP `release/aes-1.1.2-r23-20261227-plugin.zip` SHA
  `fad874388941a5b602153f056ed23b7a717b9fff8c725f84bdb3dec4bbdc0509`（6,450,916 bytes）。
- PA：commit `9e1dbb52908f18f3fdc2515e3a41e01f6e4e1ec4`，tag
  `v0.1.0-r23-20261228-p0r8`，freeze digest
  `bd58f8e49fd8479a292c4b2d49e04330552d36270f81688430b2d649538d2115`。
- CKRS：commit `07f8187bfa73aca9a5e083f69b6c6fbc9e3a0a16`，tag
  `v0.9.0-r23-20261227`，freeze digest
  `16b65261a0e1fa31fa82def5fc2bc8a764b67b90408bf334847c4ed40b3ed0e7`。
- AES additive 封存：commit/tag `v1.1.2-r23-20261227` / non-force push `main` /
  remote readback 收據見 `construction/.../freeze/AES-R23-CLOSURE-READBACK.json`；
  本報告於 commit 內以 tag 與上述 subject/zip/freeze 指紋為識別（避免 commit 自引號循環）。
- 三套 plugin-dist/ZIP/installed cache：`P0-9-INSTALLED-CONSISTENCY.json` `all_identical=true`；
  installed-only E2E `ok=true`。

## 缺陷趨勢表（摘要；完整欄位見 `DEFECT-TREND.tsv`）

| 輪 | subject(前12) | R1/R2 | 退件 | 最高層級 | root family / 存在性代理 | reopened | coverage | precheck | escape | wall(s) | review tokens | 邊際判定 |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| R2 | 6bfed4501602 | REJECT/REJECT | 8 | 收據/結構 | EXISTENCE_PROXY_MIXED | 8 | \N | \N | 8 | 2005.9 | 29,372,873 | 首輪 |
| R3 | 55935945aa39 | REJECT/REJECT | 3 | 行為/收據 | CUSTODY/HISTORY_DRIFT | 1 | \N | \N | 3 | 950.3 | 8,326,382 | PARTIAL |
| R4 | 1f1da6865469 | ACCEPT/REJECT | 2 | 收據/結構 | TEST_IDENTITY/CLOSURE_DEFAULT | 1 | \N | \N | 2 | 1194.3 | 11,356,025 | PARTIAL |
| R5 | 2856dc7c5420 | TIMEOUT | \N | 機制/逾時 | MECHANISM_TIMEOUT | \N | \N | \N | \N | 2400.1 | 0 | 非產品 |
| R6 | f1c4159049d5 | ACCEPT/REJECT | 4 | 身分/行為 | STUB/FAIL_OPEN/MAIN_WRITABLE | 3 | \N | \N | 4 | 1497.6 | 19,122,237 | 加深 |
| R7 | e087072ecafb | TIMEOUT/REJECT_UNSIGNED_RAW | 3 | 行為/收據 | AIKD_ANTI_TEMPLATE_NEAR_DUP | 1 | 844 | 10 | 3 | 2700.0 | 5,295,983(partial) | P0-6 gap surfaced |

## 私人夠用五條件逐項對帳

1. **不假完成**：攻擊清單逐項負測/探針見 `round3/ATTACK-LIST-CROSSWALK.tsv`；
   所有 fake-completion 安全類（偽造 ACCEPT、信任根、身分、帳本、fail-open review gate）
   皆有負測/拒絕收據；Main 本身具 Administrators 成員身分為已知天花板，列 R-09。
   私人夠用範圍限非管理員施工者。**符合（附殘餘）**。
2. **功能實測綠**：全量 844 outcomes（839P/5S）×2 一致、installed E2E ok、
   installed 與封存 plugin-dist `all_identical=true`；至少一層施工者不可改檢查＝L2 7C
   fresh-context 唯讀對抗預審（外審一輪機制逾時列 R-02）。**符合（附殘餘）**。
3. **可追溯可回滾**：subject/freeze/rollback 指紋齊、AES commit/tag/push/readback、
   PA/CKRS local freeze/readback，另有實際 tag 還原演練收據
   `freeze/AES-R23-RESTORE-DRILL.json`（tag 還原、subject 重算、restored CLI `aes version`
   成功）。**符合**。
4. **殘餘誠實列清**：四欄位表見下節；原審 finding 原文保存不刪改。**符合**。
5. **宣稱不超標**：全程 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；未宣稱正式資格、
   未公開發布；不可逆／對外發布／花費／憑證類仍需 Owner 明文授權。**符合**。

## 殘餘 UNVERIFIED 清單（四欄位）

| ID / 分類 | (a) 影響上限（最壞後果） | (b) 到期日／事件觸發 | (c) 負責工單 | (d) 補償措施 |
|---|---|---|---|---|
| R-01 嚴密度（R2 raw REJECT） | 近似模板（definition/mechanism 重複但其他欄位不同）可能穿過 AIKD 反模板檢查，重現歷史 56/10 缺陷 | 對外分享/他人使用前；宣稱升級前；2027-01-15 | P1 / CKRS AIKD 反模板（待開票） | 精確全模板重複已擋；R2 原文與 raw stream 已封存；不外推私人用途 |
| R-02 機制（外審 timeout） | 本輪無 signed gate verdict，guardian PT45M 短於 R1(30m)+R2；未來外審可能再被截斷 | 下次啟用 guardian 前；2027-01-15 | P1 / guardian任务 timeout (待開票) | 保留 raw R2 stream 與 gate log；L2 7C 替代層已存在；不改 reviewer 條件 |
| R-03 閘門（validate 紅） | `validate --require-review` exit 1，無法以綠燈宣告 closure | 任何以 closure gate 為准入的動作前；2027-01-15 | P1 / 獨立外審路徑（待開票） | 真實輸出已入帳；報告標籤為私人標準收斂交付，不稱 PASS |
| R-04 嚴密度（P0-1 attestation） | 無 OS/獨立 principal 簽章，Main 同權限可理論上合成自洽本地收據/log | 對外分享/主機信任升級前；2027-01-15 | P1 / P0-1 受保護 runner（待開票） | subject/runner/test_files/log/stability 綁定；`TEST_ENV_ONLY` 明示 |
| R-05 嚴密度（F-01 freeze binding） | validate 未把 freeze/pre-review self-check hash 綁入 protected archive，事後改 evidence 可繞開凍結呈現 | 真正 closure/外部稽核前；2027-01-15 | P1 / evidence binding（待開票） | protected review loader 仍要求真簽章 archive；此輪未改 frozen evidence；git commit/readback 為邊界 |
| R-06 嚴密度（F-02 TOCTOU） | reviewer 前後未重算 subject，理論上並發換檔可使簽章對應非受審 bytes | 多人/敵意主機前；2027-01-15 | P1 / review TOCTOU（待開票） | 私人單人施工、review 期間不改工作區；封存 commit 後 readback |
| R-07 嚴密度（F-04 pyc） | subject 排除 `.pyc`，若植入相符 header 的 pyc 可改變執行而不改 subject | 未來加測試/散佈前；2027-01-15 | P1 / subject scan（待開票） | 本樹 pyc=0；`PYTHONDONTWRITEBYTECODE=1`、`-B`；root hash 重算 |
| R-08 嚴密度（F-06 write probe） | 唯讀拒絕以子程序 exit+marker 推論，非 OS audit 事件，模型可假裝 marker | 高保證審查前；2027-01-15 | P1 / reviewer probe（待開票） | 專用 reviewer OS 帳號＋ACL；實際 write probe receipt 已存 |
| R-09 使用天花板 | Main 屬 Administrators（UAC 可提權），可繞過軟體邊界；本標準只對非管理員施工成立 | 持續；Owner 人控 | P1 / 帳號分離（待開票） | Main 目前 medium token；UAC 操作已留記錄；trust-store/signing ACL |
| R-10 外部/主機 | `HOST_ATTESTATION`、`CLEAN_MACHINE_FIRST_INSTALL`、policy hook `HOST_NOT_ENFORCEABLE` 未驗證 | 對外分享/新機安裝前；2027-01-15 | P1/P2（待開票） | Appx codex SHA pin、bootstrap 16 檔樹 pin、`TEST_ENV_ONLY` 明示 |
| R-11 預算校準 | policy hard caps 八值 null（`BUDGET_CAPS_UNCALIBRATED`），無有效預算硬上限 | 下一張施工票前；2027-01-15 | P1（校準，待開票） | loop-to-closure Owner 授權邊界；G0 baseline 收據；soft alert 成本報告 |
| R-12 CLI 表面 | `--structural-only` 與 `review-verify --allow-unprotected-test-store` 可回 ok=true，但非 closure gate | 自動化消費 CLI 前；2027-01-15 | P1 / CLI 命名（待開票） | 預設 `validate` 仍 fail-closed；本報告不引用非 closure ok 當 PASS |
| R-13 P0-4 自包含 | AES 內 P0-4 只存摘要，完整 1,180 檔 chain-run 在 PA repo | 獨立外部稽核前；2027-01-15 | P1 / evidence bundle（待開票） | PA tag/freeze/readback、digest 與路徑已交叉引用 |
| R-14 P0-7/P0-6 其他 honest limit | marker FAIL→fallback 為合成；NRTV 無外部 trust root；部分 CLI 主路徑僅部分靜態覆蓋 | 對外/正式資格前；2027-01-15 | P1/P2（待開票） | 實際 marker PASS/profile/AGENTS/OS-ACL 收據；`report_ceiling` 保持 TEST_ENV_ONLY |

**RoundGuard 當票查證**：`round3/ROUNDGUARD-VERIFICATION.json` 結論
`VERIFIED_NO_CONSUMPTION`（review 執行不消耗 delivery round、無需 adapter、未另造 mission id）；
制度化列 P1（待開票）。

**預算校準**：policy hard caps 八值 null，標 `BUDGET_CAPS_UNCALIBRATED`；本輪新增 1 輪
（R7）、partial review tokens 5,295,983；累計 review tokens 73,493,500、累計 wall 10,748.31s；
3 輪／3,000 萬門檻未達，成本報告列後續必要時落盤，不自填 cap。校準列 P1（待開票）。

## KPI（量測，不作結案門檻）

| KPI | 量測值 |
|---|---|
| 安全逃逸（偽造 ACCEPT／身分／帳本／信任根） | 0（L2 7C fake-completion=0；攻擊清單負測/探針無突破） |
| AC 覆蓋 | 14/14 = 100%（13 項 PASS_TEST_ENV_ONLY/with honest limit；FRESH_REVIEW_GATE 外審未 signed，列 R-02/R-03） |
| 同根因重開 | 1（P0-6 於 R7 外審 raw 重開/新增 near-template 證明缺口） |
| 預審攔截率 | R7：預審抓到 10 blockers /（10 + 外審 raw 3）= 76.9% |
| 外審逃逸 | 3 條 raw blockers（R2，全部 P0-6；未 signed） |
| 成本／收斂交付 | 累計 review tokens 73,493,500（R7 partial 5,295,983）；累計 wall 10,748.31s；本次收斂交付 1 件 |

## Bootstrap 佈建包（已入安裝包）

- `AES/evidence/r23/AMBP/r23/evidence/P0-8/BOOTSTRAP-PACKAGE.json`：repo bootstrap 16 檔、
  tree SHA `f452223a7560afb3fb87a7ace709bfc5e67c8bf4477f9173226c680dbd502649`，
  `AES/plugin-dist/aes/runtime/bootstrap` 與 repo 逐檔相同（`plugin_dist_matches_repo=true`）。
- 入口 `aes bootstrap-reviewers`；doctor `reviewer_gate` ok；Appx codex.exe SHA
  `354298e06c4272b6e5413bfd0554bc8f35e7862bc0dabe432909948964751beb`；
  bootstrap idempotent rerun `run2_ok=true`、`uac_elevations_this_invocation=1`、
  金鑰/密碼未重設。Admin 合併收據：`CONSOLIDATED-ADMIN-RECEIPT-ROUND7B-SECOND.json`。

## AMBP r23 必列 bootstrap 需求（未編譯，待下階段授權）

下一版 AMBP r23 必須在 bootstrap 章節列出：`aes bootstrap-reviewers` 安裝入口、
reviewer 兩個獨立 OS 帳號與不可匯出 CNG 金鑰、protected trust-store/pin、
SYSTEM `AES-ReviewGate-Guardian` 與 reviewer tasks、`bootstrap-config.json` schema 2
＋Appx `codex.exe` SHA pin、custody worker tasks、UAC 一次提權與 `doctor reviewer_gate`
檢查、reviewer 移除/清理流程、殘餘到期 2027-01-15。本次未編譯 AMBP r23。

## 落盤路徑

- 本報告與證據：`construction/AES-P0-RCA-2026-12-27-01/CLOSEOUT-REPORT.md`、
  `FINAL-RCA-REPORT.md`、`PRIVATE-ENOUGH-STANDARD.md`、`OWNER-SUPPLEMENT-FINAL.md`、
  `OWNER-CONVERGENCE-DECISION-2026-12-28.md`、`DEFECT-TREND.tsv`。
- repo 封存副本：`AES/evidence/r23/AMBP/r23/evidence/CLOSEOUT/`（含治理文件、外審 raw
  判定、趨勢帳、KPI、`EVIDENCE-MANIFEST.json`）。
- 預審/L1/L2/驗證：`round3/PREREVIEW-ROUND7C*`、`L1-MUTANTS-REDGREEN.json`、
  `round3/VALIDATE-REQUIRE-REVIEW-RESULT.json`、`round3/EXTERNAL-ROUND7-*`。
- 封存/讀回：`construction/.../freeze/AES-R23-CLOSURE-READBACK.json`、
  `AES-R23-DELIVERY-MANIFEST.json`（若外部交付 manifest 生成）、
  `AES-R23-RESTORE-DRILL.json`；PA/CKRS freeze/readback 見 `freeze/`。
