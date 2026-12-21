# AES R2-P8 深度 RCA／交叉比對／鑑定評估（2026-12-21）

## 範圍與成果

- 研究對象：AES 0.6.1（AMBP r7）、AES-PA-ASES、AES-CKRS 0.5.2。
- 方法：AES 控制面任務綁定 + CKRS JIT DAG（O0–O8）研究、10 條授權檢索、55 份來源 corpus、strict report audit、evidence-verify、本地重現 probes、targeted pytest。
- 邊界：唯讀 RCA，不修改產品 repo、release、tag 或規則；全部為 `TEST_ENV_ONLY`／`host_authenticity_verified=false`。
- 規範版報告：`ckrs-run/research-report.md`（sha256 `5b614a4a371242d33bc15720513ce4be33b53fc40757f66dbb43c08235b8e477`）。

## Q1：目前是否真的有「R2-P8 未實作能力」缺口？

**是，但不是整包 R2-P8 都未實作。**

1. **已有程式／測試、但 AMBP 維持 PLANNED**
   - AC-60 同 DB 接縫：RoundGuard goal binding adoption、`plan_registry` 補寫 `binding_json IS NULL`、activation 單一權威。
   - AC-63 CEE 退役 comparative claim 寫入邊界已修，CEE 33 passed；CKRS evidence-verify 三軸為既有 baseline。
2. **部分實作、仍有真實 runtime／信任根缺口**
   - AC-61 OIRP：只有 skill；`compiler.py` 缺 role 默認 `explicit`，無 role strict admission／AI 建議不得升 explicit／來源反向閉合。
   - AC-62 AIKD：只有 reference pack；無 runtime、non-AIKD corpus、partial preview／replacement 門檻、NRTV runtime。
   - AC-64 SBB：只有 `fde-sbb` skill；無 Named→Selected→Qualified→Active 狀態機、per-tool grant/pin/license/smoke/exit、CLI。
   - AC-65 RCA：CKRS C08 `rca-investigate`／`rca-verify-fix` 可執行且 14 passed；PA 端只有 skill，無 `rca_investigator.toml`／R0–R3 八責任 handoff runtime。
   - AC-66/74 strict gate：已有 verify-grant、lease/fencing、strict raw hash、legal bundle member；但缺 trusted `expected_exact_ids`、strict explicit trusted raw root、mandatory approved root/DB、ACL；`paases_bridge` 對 `__pycache__`／`.DS_Store` silent skip。
   - AC-67/75 CKRS handoff：CKRS 0.5.2 doctor `VERIFIED_READBACK`；但 strict_guard 未接入 exporter、handoff 未綁 `research_requests`／`plan_revisions`／task／brief／scope hash，歷史三樹對帳未完全閉合。
   - AC-68/72 host raw／CI／dogfood：已有 host raw export、`AES_HOST_RAW_ROOT`、M2–M4 gating、worktree helper、候選 workflow；但 `probe_host` 只是 caller 工具清單、無真 AC08 receipt、CI pytest 未 hash-pin／無 lockfile、T-G28 七類 dogfood 無 runner／fixtures／tests／evidence。
3. **外部／Owner HOLD（不能冒充完成，也不是本地缺口）**
   - 宿主簽章 native plan／host authenticity、PA J5、license、外部 NRTV/CEE 人評、SBB 外部工具 Active grant、remote required-check/ruleset。

## Q2：為何本 SESSION 沒有完善修補？

**不是完全沒做，也不是單純被外部 HOLD 擋住；是治理邊界、切片優先序、測試假綠與證據分級過寬的複合根因。**

1. AMBP r7 把 P8 定義為 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`，測試強制 AC 維持 PLANNED；但這只禁止狀態偷升，未禁止 candidate 分支完成 runtime。
2. Session 只選擇最小 additive slices（同 DB 接縫、adaptive route、strict evidence、host raw export、AIKD disposition、strict_guard helper、CEE 寫入邊界、P8 workflow），未逐項建立 runtime 實作任務與負測。
3. 測試偏重檔案／skill／Markdown token／狀態紀律／self-consistent digest，未驗 OIRP admission、SBB 狀態機、RCA config、strict trusted root、handoff binding 或 dogfood；全量綠燈不等於 AC 完成。
4. `HOLD-RESOLUTION.md:16` 將 RCA full workflow 標成 `LOCAL_STRUCTURAL_IMPLEMENTED`，但實際只有 CKRS C08 + PA skill；證據分級過寬，掩蓋 PA runtime 缺口。
5. 最後 promotion 只同步 CKRS pin、版本與證據，沒有擴張 P8 範圍；再加上外部 HOLD 與本地缺口混寫，使後續看起來像「只剩外部 HOLD」。

## 建議

- 另案 candidate CR 依序補：P8-A OIRP admission → P8-B strict evidence 信任根 → P8-C CKRS handoff binding → P8-D SBB／RCA／AIKD 最小 executable contracts（不新增第四 plugin/runtime/scheduler）→ P8-E dogfood／CI lock。
- 每個 slice 先做 negative-first tests，再完整回歸、fresh review、更新 AMBP／OpenSpec／acceptance，最後才談 promotion。
- 真宿主簽章、PA J5、license、外部人評維持外部 HOLD，不以待簽 receipt 冒充完成。

## 驗證與限制

- CKRS run 狀態：`COMPLETE`（O0–O8；O6 `NOT_TRIGGERED`），`report-audit` `ok=true`、`missing_dimensions=[]`、`locator_count=83`。
- CKRS manifest：96 files，`manifest-verify` `ok=true`，無 missing／unlisted／hash mismatch。
- 3 條 material claims 均 `VERIFIED`；overall `research_status=BLOCKED` 僅因 memory/web tri-source channels `NOT_CONFIGURED`。
- 綁定收據：`aes-binding-receipt.json` `ok=true`（plugin CKRS 0.5.2、tree `1ba016ff…`），屬 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`；不是宿主簽章或正式 qualification。

## 主要產物

- `ckrs-run/research-report.md`：規範版完整報告
- `ckrs-run/report-audit.json`：strict 覆蓋稽核
- `ckrs-run/evidence-verify-out/evidence-result.json`：證據三軸驗證
- `probes/probe-results.json`、`inventory-probe.txt`：本地重現
- `pytest/aes-p8-targeted.txt`、`pa-p8-targeted.txt`、`ckrs-p8-targeted.txt`：targeted pytest
- `aes-binding-receipt.json`：AES↔CKRS 任務綁定收據
