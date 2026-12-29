# CLOSEOUT REPORT — AES P2 升級修補施工（additive）

- 案件：`AES-P2-UPGRADE-2026-12-29-01`
- 狀態：`PRIVATE_STANDARD_CONVERGENCE_DELIVERY_ONLY_OWNER_GATES_REMAIN`；`technical_pass=true`；`owner_acceptance=ACCEPTED`（Owner 2026-12-29 接受入帳，附日期、綁 tag `v1.1.2-p2-20261229`、commit `b21af0e` 與 subject `34feeb09…`）；`private_deliverable_accepted=true`；`public_release=false`；`published=false`；`claim_ceiling=TEST_ENV_ONLY`
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`
- Subject：`34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔）；closure：`f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec`；freeze：`47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa`
- Sealed code commit：`b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`；tag：`v1.1.2-p2-20261229`；後續證據 commit：`678e0bc4d7fb9a90a506311359780555e7e35667`；worktree clean=`true`
- Release ZIP：`release/aes-1.1.2-p2-20261229-plugin.zip` SHA256 `0ea19c24dbee0d881d888fbdbb94656a85497ab9a6009f7ccb045652408ad5c2`；plugin tree SHA256 `99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f`；file_count `901`

## 做了什麼

1. **T00 範圍對帳**：以 `P1-P2-CLASSIFICATION.tsv`、P1-BACKLOG、RESIDUAL-LEDGER、P1 CLOSEOUT 逐項核對。發現 P1 把 AE-P1-01..05 標 `DISPOSITIONED_P1` 但只有 r21 legacy helper／legacy tests，未接 current CLI/gate；已將缺口補入本票 must-pass（`construction/SCOPE-RECONCILIATION.tsv`、`evidence/p2/P1-DISPOSITION-AUDIT.json`）。
2. **Wave 0**：新增 workspace 單一入口真相指標 `CURRENT-STATUS.json`（指向本票 HANDOFF、含 pointer SHA256）；`CONVERGENCE-BASELINE.json` 由真實 session rollout、reseal metrics、review severity 實測（缺值不補 0）；validator 唯讀 wrapper 覆蓋整個 subject 並拒絕 protected output（負測：protected output、result=false、source tree mutation）。
3. **AE-P2-01 Wave 3**：雜務 lane 對 zip/README/closeout 非 shipped 產物不升版、不觸發全封，對 shipped/protected 路徑拒絕 silent downgrade；claim 只接受 Gate-V 重算綁定的 acceptance（caller 自造 acceptance／未綁定 claim／手寫 RELEASED/ACCEPT 負測必紅）；finding set/count/proof exact 對帳（丟項、同量換 ID、假 digest、假 path 必 FAIL）。
4. **AE-P2-02**：因沒有獨立命名 B 線 closure，先以已封存 T02 direct-vs-fallback 真實 paired raw 資料＋模型目錄能力觀測補驗證；AES Tuned 包已落盤（官方 direct、router 只備援、能力准入 model∩provider∩harness∩policy∩health、reasoning 分級、provider pin、paired eval、rollback、獨立外審）；**未切 active routing/authority**，封存時 owner_acceptance=PENDING（Owner 2026-12-29 接受入帳後已 ACCEPTED），不把模型評測當 formal qualification。
5. **AE-P2-03 U1/證據**：正式承認 local CKRS bridge 並標 `u1_hit_claimed=false`（不冒充 U1 HIT）；SafeHttpGetFetcher 做 HTTPS-only GET、無憑證/userinfo/credential header、allowlist、DNS 解析 public IP pin、SSRF/redirect/timeout/256KiB 上限負測；raw receipt+hash 入 hash-chain receipt ledger、persistent evidence store 與證據目錄檔數/重複率/operator-fed 比例量測。
6. **AE-P2-04**：lane 只帶任務切片、回傳精簡摘要、禁主代理讀回全文；context hash 覆蓋工具/約束/來源；least-privilege read_only/write 限制；context sensitivity fail-up（gate/runtime 載入不得 L）；cached 重讀以 440k measured baseline 對真實 review usage 量測下降；CLI 全頂層命令 `--help`＋P2 每命令可執行最小範例與錯誤碼目錄（`aes p2 examples`），smoke 測試考古回合=0。
7. **P1 遺留**：R11-M1（semantic-empty 由 git 內容重算並綁 countersign payload）、R11-M2（AMBP verifier role 釘選）、R11-M3（owner trust store principal/PEM load-time fail-closed）全修＋負測；R-P1-01 形狀硬化、R-P1-03 direct harness 正式登記、R-P1-05 prepackage 重新產生（5 ops、hash、backup、phase0、UAC=0）；installed 指紋＝封存指紋 e2e（doctor、four-component install、P1 LKG rollback、P2 restore、三地版本落差 disposition）全綠可重跑。R-P1-04 不變；UAC/Orca/遠端推送/owner_acceptance 仍 Owner 權限門。
8. **四轉換點**：OPA 只 shadow、Cedar 不裝 runtime、AIKD facts-only M／decision S、Hermes 只提案不寫政策，全部由 `FOUR-TRANSITION-POINTS.json` 與守則函式複驗；跨點啟用未觸發；Wave 5 eval 明示排除留後段。

## 五條件對帳（`AES/evidence/p2/FIVE-CONDITIONS-RECONCILIATION.json`）

| 條件 | met | 摘要 |
|---|---|---|
| F1 不假完成 | true | 外審 PASS/blocking=0、範圍對帳、Wave3/Tuned/U1/transition/installed e2e 證據與負測齊 |
| F2 真實測試綠 | true | 969 passed / 0 failed / 5 skipped；exit=0；raw log sha256 `e4e739fdd862ec9b55b63dd786fb4b4245f45496d6e5e1b5f348ebdd2d96ef87`；subject-bound |
| F3 可追溯可回滾 | true | subject/closure/freeze/commit `b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`/tag `v1.1.2-p2-20261229`/ZIP/tree/restore drill/installed e2e/local readback 齊 |
| F4 殘餘誠實列清 | true | ledger chain_ok=true，active=['R-P1-01', 'R-P1-03', 'R-P1-04', 'R-P1-05']；Owner gates 另列；無新增 P2 殘餘 |
| F5 宣稱不超標 | true | 封存時 TEST_ENV_ONLY、owner_acceptance=PENDING；Owner 2026-12-29 接受入帳後 owner_acceptance=ACCEPTED、private_deliverable_accepted=true；public_release=false、published=false、formal_qualification=false 不變 |

## 外審判定原文路徑與輪次

- 最新有效判定：第 5 輪 **PASS**（blocking=0、major=1、minor=5）
- 原文：`AES/evidence/p2/EXTERNAL-REVIEW-DELTA-ROUND5.stdout.json`（sha256 `dbf78dacddc1e07d7ef76688e97b5a6e760c390929aa9405a91b066f1ea90f51`）
- 彙總：`AES/evidence/p2/EXTERNAL-REVIEW-DELTA.json`（label=`未簽章外審/異 harness 複核`；signed=false；reviewer=Claude Code 2.1.314 經 OpenCode Go → deepseek-v4.1-flash / DeepSeek V4.1 Flash 1214，唯讀直跑；brief 綁 v3 sha256 與凍結 subject；判定直落不經施工者轉述）
- 成本：全部輪次合計 USD 20.840973

## 全量數字

- 全量 pytest：969 passed / 0 failed / 5 skipped，exit 0；raw `AES/evidence/p2/PYTEST-FULL.log` sha256 `e4e739fdd862ec9b55b63dd786fb4b4245f45496d6e5e1b5f348ebdd2d96ef87`
- 安裝/回復：installed e2e ok=`True`；doctor_ok=`True`；rollback+restore ok=`True`；restore drill ok=`True`
- Wave3/ U1 負測/ transition：全部為 builder 實跑值（見 ARTIFACT-BUILD-SUMMARY.json、U1-CHANNEL-REPORT.json、TRANSITION-GUARD-RECEIPT.json）

## 封存指紋與讀回

- Subject `34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1`（1118 檔）、closure `f33ef21a0965b1ae8d9d7a626a426d3878dab44571058628d46fda34414ce6ec`、freeze `47d2c1df1a312cb1d7d6af1e0e01c18250bac13c699a896a6caa518d6fa716aa`
- 封存 code commit `b21af0ed2a2554ba186b1cab2a4f4b4900dbc223`、tag `v1.1.2-p2-20261229`、最終證據 commit `678e0bc4d7fb9a90a506311359780555e7e35667`、worktree clean=`true`
- ZIP `release/aes-1.1.2-p2-20261229-plugin.zip` SHA256 `0ea19c24dbee0d881d888fbdbb94656a85497ab9a6009f7ccb045652408ad5c2`；plugin tree `99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f`；bytes `6715564`；files `901`
- 還原演練 ok=`True`（解壓樹重算=pin、暫存已刪）；installed root 樹=pin
- local readback：`construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T10/LOCAL-SEALED-READBACK.json`（另 commit B 前在 AES evidence 留同名 receipt）
- 結案定案（Owner 2026-12-29）：Owner 接受 `AES-P2-UPGRADE-2026-12-29-01` 結案，`owner_acceptance=ACCEPTED`、`private_deliverable_accepted=true`、日期 2026-12-29、綁 tag `v1.1.2-p2-20261229` / commit `b21af0e` / subject `34feeb09…`；封存版為 AES 基線／LKG 凍結錨點，未來能力擴張走 MAKER 角度，僅假完成級缺陷才 patch 基線並 delta 重驗。記錄：`AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json`、`construction/AES-P2-UPGRADE-2026-12-29-01/OWNER-ACCEPTANCE-2026-12-29.md`。
- 常設條件授權（Owner 2026-12-29）：T11 推送（6 條件全過才自動非強制推送＋fresh clone 讀回；任一不符自動升級呈報 Owner，不強推/不改 visibility/不改目的地/不動憑證；公開 release 永遠升級）與 T12 UAC（Owner 在場訊號成立才跳窗；跳前重驗 subject+phase0；每窗口最多一次、總重試上限 2；未按退回排隊；transactional trust-root；admin receipt）已寫入政策包／帳本常設區：`AES/evidence/p2/P2-POLICY-PACK-STANDING.json`、`construction/AES-P2-UPGRADE-2026-12-29-01/POLICY-PACK-STANDING.md`。到期 `2027-01-05T00:00:00Z` 或下次 subject 變更孰先；到期未觸發主動呈報 Owner 一次、不靜默續延；同類尾段沿用須重新滿足全部條件。**目前停等觸發，不主動跳 UAC、不未驗證推送**；`public_release=false`、`published=false`。
- 前次觸發嘗試歷史：T11 HOLD（remote facts 因 gh 未登入無法查明，未推送）；T12 HOLD（單次 UAC 已嘗試、Owner 未在窗內按，admin receipt 未產生）。證據：`evidence/T11/CONDITIONAL-PUSH-RESULT.json`、`evidence/T12/UAC-TAIL-RESULT.json`。

## 殘餘增減與到期

- Active 殘餘（effective after Owner 2026-12-29 amendment）：R-P1-01, R-P1-04, R-P1-05；P1 簽章帳本原文仍列 R-P1-01, R-P1-03, R-P1-04, R-P1-05（ledger bytes 未改；R-P1-03 已由 Owner 指示以 direct harness 正式化關閉／改登記，Orca V5 不做；因 P1 ledger event 私鑰為 ephemeral 未留存，未偽造 ledger append）。
- 本輪非 Owner 部分已推進：R-P1-01 verifier 形狀硬化、R-P1-03 direct harness 登記、R-P1-05 prepackage 刷新；其真正獨立 OS principal／Orca live／UAC 提權仍為 Owner 權限門。
- Owner 權限門／常設授權狀態：V5 Orca 不做（T13 direct harness 登記）；T11/T12 已入常設條件授權、目前 `WAITING_TRIGGER_AUTHORIZED`（不主動跳 UAC、不未驗證推送；到期或下次 subject 變更即失效）；owner_acceptance 已於 2026-12-29 ACCEPTED（chat acceptance 入帳，未偽造簽章）；public release 仍未授權。
- 新增 P2 殘餘：0；Wave 5 eval 明確排除留後段。

## 成本

- 本次 Codex session（以 rollout 實測）：wall 19481.739 秒、tool calls 626、tokens {"input_tokens": 270608715, "cached_input_tokens": 268285952, "cache_write_input_tokens": 0, "output_tokens": 624136, "reasoning_output_tokens": 269352, "total_tokens": 271232851}；token/時間未設額度，範圍未因成本縮小。
- 外部審 API：20.840973 USD（round1-5 合計；raw stdout `total_cost_usd`）；另真實 provider lane 量測 0.049447 USD。

## 這次放掉的東西最壞會怎樣

放掉的仍是 Owner 授權尚未觸發／未行使的部分（Orca V5 不做、T11 推送與 T12 UAC 目前 waiting trigger 不主動觸發、Owner acceptance 已於 2026-12-29 接受入帳）與 P1 簽章帳本 4 筆、effective active 3 筆有期限殘餘（R-P1-03 已由 Owner amendment 以 direct harness 關閉／改登記，但 P1 ledger bytes 未改）；最壞是這些未演練／未簽章事項若被誤當成已正式上線、已推送或已提權，可能在真實主機安裝、外部審查簽章、遠端發布或商業使用時出現未驗證風險。本輪全程 TEST_ENV_ONLY、未提權、未推送、未公開發布、零外部承諾，所有變更本地 commit/tag/zip 可回滾，立即對外與金錢損失上限為零。

## 第二席外審非阻斷建議（PASS/blocking=0；未動已封存 subject）

- Round5 PASS 另列 6 項非阻斷 hardening 建議（major 1、minor 5）：provider pin 與 capability_inputs 再綁來源檔 hash、build_tuned_package 內先重算 paired eval、把 transition_points.py/producer 放入 packet、tuned-build 移除 caller subject override、severity 大小寫無關計數、P1 disposition 行綁 test node/log digest。
- 這些均為非 blocking advisory；依 Owner 停點「外審 PASS/blocking=0」已完成封存，未再變更 frozen subject，保留作後續 additive hardening。
