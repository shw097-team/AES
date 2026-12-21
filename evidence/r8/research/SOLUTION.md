# AES R2-P8 缺口解決方案研究

## 1. 前輪 RCA 收斂

前輪 `research/aes-r2p8-rca-2026-12-21/` 證實 R2-P8 並非全數未實作，而是三類問題疊加：

1. 部分子切片已有程式／測試，但 acceptance 仍停 PLANNED；
2. OIRP、AIKD、SBB、PA RCA、strict trusted root、handoff binding、host lanes、dogfood 等只有 reference 或局部 helper；
3. 測試多只驗文件、skill token 或 digest 自洽，未驗 AC 端到端行為。

因此本輪不新增第四 plugin/runtime/scheduler，而在既有三個 plugin 與既有 CLI 控制面內，將 P8 補成可執行 runtime，並以 exact negative tests 與整合 dogfood 驗收。

## 2. 解法原則

- **Fail-closed**：缺 role、缺 trusted expected IDs、缺 raw root、缺 approved root/state DB、缺 grant/license/smoke、缺 request/plan/task binding、未經 fresh review 一律拒絕。
- **狀態誠實**：本地可執行證據為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；license、外部獨立評測、J5／宿主簽章只列可選待辦，不阻斷本地全功能。
- **可重放**：所有新能力輸出 JSON/TSV/raw artifact，可由 CLI 重跑，不以文件宣告替代。
- **單一 Writer**：Main 整合 canonical 變更；子代理只寫互斥 scope，不 commit/push。
- **不降級**：保留 CEE `DESCRIPTIVE_ONLY`、RoundGuard 3 rounds／2 strategies、UNKNOWN reconcile、舊 tags/receipts 不改寫。

## 3. P8 工作流解法

### P8-A OIRP（PA-ASES）
- `compiler.discover` 強制 role；缺 role 或非法 role 拒絕。
- `oirp.py` 建立 owner intent atoms、role strict projection、AI 建議不得升格 explicit、source→atom→body→REQ→case 反向閉合。
- preview 與 admission 分離；未完整閉合只可 preview，拒絕 blueprint admission。

### P8-B AIKD（CKRS）
- `ckrs_runtime/aikd.py`：DOC-00、EEE、五 route／12-slot、source/semantic/body 分母、capsule+prose、non-AIKD corpus、partial preview/replacement 門檻。
- NRTV 為可選外部簽章介面；無簽章時本地結果不得宣稱 replacement，但不阻斷本地 preview。

### P8-C CEE／evidence-verify
- CEE 維持 `DESCRIPTIVE_ONLY` 與退役 claim 拒絕。
- evidence-verify 對 `VERIFIED` material claim 要求 semantic alignment、至少兩個獨立 origin、triggered challenge 已實際執行；否則不得 VERIFIED。
- AES bridge 對 semantic/independence/challenge 失敗證據 fail-closed。

### P8-D SBB（PA-ASES）
- Named→Selected→Qualified→Active 嚴格狀態機；Selected 需理由，Qualified 需 pin/license/smoke/exit/fallback，Active 需 per-need Owner grant。
- DISCOVER/ADMIT/REASSESS、`SBB-DECISIONS.tsv`／JSON、淘汰與 rollback；禁止自動安裝。

### P8-E RCA Specialist（PA-ASES × CKRS C08）
- `.codex/agents/rca_investigator.toml` + `rca.py`：R0–R3、RCA-01..08、單一變因實驗、negative control、UNVERIFIED、minimal fix handoff、oracle digest 不變。
- CKRS C08 提供可重放材料；PA 端不改 Oracle、不寫 canonical、不開第二完整 workflow。

### P8-F strict gate／Assure／Deliver／evidence
- `validate_assure_receipt(strict=True)` 強制 trusted `expected_exact_ids`、explicit trusted raw root、每案 raw digest，拒絕 fabricated/missing/tamper/semantic failure。
- `paases_bridge.verify_bundle` 版本化 exact-member profile，拒絕未列／重複／cache／symlink／非法成員。
- PA `AesGrantGate` 強制 approved root 與 state DB、ACL/ownership 檢查、lease/fencing，每個 phase 實際 verify-grant。

### P8-G CKRS handoff／tree pin
- `strict_guard.py` 加嚴 exact ledger rows、pre-resolve confinement、duplicate JSON、manifest/hash/extension allowlist，並接入 exporter。
- AES `collect_handoff`／`verify_handoff` 強制查 request、brief、scope、plan revision、task 欄位與 digest；DB 對帳。
- CKRS tree pin 以實際 tree digest 比對，baseline/candidate/remote 差異登錄而不假裝一致。

### P8-H host lanes／CI／dogfood
- Host probe 實際檢查本機工具與 process/git 能力，不再只信 caller 清單；raw export 受 `AES_HOST_RAW_ROOT` 約束。
- `scripts/dogfood_p8.py` 實跑七類 T-G28 情境（greenfield/brownfield/skill/doc/bug/corpus/resume），≤3 rounds、≤2 strategies、fresh subprocess reviewer。
- CI candidate workflow 以 hash-pinned lock 安裝依賴，保持非 required。

### P8-I AMBP／版本／交付
- AMBP 升級 `2026.12.21-r8`：sources、OpenSpec、四 PACK、bundle、acceptance、lock、profile、plugin-dist 同步。
- P8 runtime AC 由 PLANNED 升為 PASS_TESTED（附實際 test node/raw）；外部可選項只列 optional todo。
- 版本化打包、manifest、secret scan、全量回歸、install/readback、GitHub push。

## 4. 驗證設計

- Negative-first：每個新 runtime 先驗缺件／越權／錯誤狀態必拒，再驗合法流程。
- Targeted tests → 三 repo 全量 pytest → dogfood 七情境 → fresh reviewer 反查。
- 最終 `aes verify-manifest`、`secret_scan`、install readback 與 GitHub remote readback 一致才可宣稱完成。

## 5. 限制

- 作品授權維持現狀；不選 license。
- 外部獨立評測、J5／宿主簽章保持可選；本地證據不宣稱 formal qualification 或 host attestation。
- 不改 GitHub ruleset／required checks。
