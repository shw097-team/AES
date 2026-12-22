# AES R2-P8 Remediation LOOP — PLAN

## 目標

以 AES 全棧完成 R2-P8 全部 runtime 能力，消除候選、PLANNED 與 runtime 缺口；保留作品授權、外部獨立評測、J5／宿主簽章為可選待辦，不阻斷功能交付。

## 執行架構

- JIT orchestration：Main 建 DAG，按前置結果動態展開切片。
- HARNESS：每個切片固定「實作→實跑→審查／測試→RCA→修補→回歸→驗收」。
- 多子代理：每個子代理有互斥 write scope；Main 為唯一 canonical writer，負責整合、AMBP、release、push。
- 證據：每個切片保留命令、stdout／exit、pytest、manifest、version/install/readback。

## 工作流

### P8-A OIRP
- 修正 PA compiler 缺少 role 不得默認 explicit。
- 實作 role strict projection、AI 建議不得升 explicit、DISCOVERY atoms 與 source→atom→body→REQ→case 反向閉合。
- 提供 CLI／API、負測與 preview 邊界。

### P8-B AIKD
- 實作 CKRS AIKD knowledge runtime：DOC-00、EEE、五 route／12-slot、source/semantic/body 分母、capsule/prose、partial preview 門檻。
- NRTV 保持可選外部簽章介面；本地實作 non-AIKD corpus 與 replacement gate。

### P8-C CEE／evidence-verify
- CEE 保持 DESCRIPTIVE_ONLY，拒絕退役 comparison claim。
- CKRS evidence-verify 加嚴 semantic／independence／challenge。
- AES bridge 真實檢查 expected ids、semantic／independence 失敗證據與結構 digest。

### P8-D SBB
- PA 實作 Named→Selected→Qualified→Active 狀態機、DISCOVER/ADMIT/REASSESS、per-tool grant/pin/license/smoke/exit、rollback，不自動安裝。
- 提供 artifact、CLI 與完整正負測。

### P8-E RCA Specialist
- PA 提供 `.codex/agents/rca_investigator.toml`、R0–R3、八責任 handoff、oracle 不變與 UNVERIFIED 紀律。
- 整合 CKRS C08 可重放材料。

### P8-F strict gate／evidence／bridge
- `validate_assure_receipt` strict 強制 trusted expected ids、explicit raw root、approved root/DB、ACL、fencing。
- `paases_bridge` 使用版本化 exact member profile，拒絕非法／cache 成員。
- PA `AesGrantGate` fail-closed 並每 phase verify-grant。

### P8-G CKRS handoff／tree pin
- `strict_guard` 加嚴 exact ledger rows、pre-resolve path、duplicate JSON、manifest、extension，並接入 exporter。
- handoff 對帳 research_requests／plan_revisions／task／brief／scope hash／snapshot。
- tree pin 對帳與 doctor。

### P8-H host lanes／CI／dogfood
- 本地 host raw export、M2–M4 gating、真 worktree/subagent 能力探測與 AC08。
- hash-pinned CI candidate lock。
- 七類 T-G28 dogfood runner／fixtures／≤3 rounds／2 strategies／fresh review。

### P8-I AMBP／release／install
- 更新 acceptance、OpenSpec、四 PACK、bundle、lock、profile、plugin-dist。
- 重建版本、ZIP、manifest、installed readback、GitHub push。

## 驗證閘門

1. targeted negative-first tests RED→GREEN。
2. 三個 repo 全量 pytest。
3. `aes doctor`、manifest verify、secret scan。
4. fresh reviewer 反查。
5. bundle／acceptance／AMBP 一致性。
6. 本地 install/readback 與 GitHub remote readback。
