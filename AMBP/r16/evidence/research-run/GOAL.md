# GOAL — AES AMBP r16 全棧全內鏈升級定案

## 任務

整合前回合「分析、保存用戶原意」RCA 與前次「AES 全棧／全內鏈 RCA 後續完整可執行修復方案」，對 AES 目前最新 committed AMBP（r14）作完整升級、修補、擴充與自檢修補，產出可直接進入實作施工的新版定案 **AMBP r16 construction baseline**，並依 Owner 授權 push/readback 到 `shw097-team/AES`。

## 唯一基線

- Clean worktree：`workstreams/r16ws/AES`（branch `ambp-r16-20261224`；HEAD `1d64a46b44dab13e8d39b055da4b687a591efa10`）
- Read-only sibling snapshots：`workstreams/r16ws/AES-CKRS`（`426ca61…`）、`workstreams/r16ws/AES-PA-ASES`（`da459e5…`）
- 被升級 canonical baseline：`AMBP/`（r14：130 REQ／208 DAG／228 AC）與 `AMBP/r14/` 歷史快照；r14 bytes 不改。
- 前回合資料：`research/aes-intent-preservation-rca-2026-12-24/`、`research/aes-inner-chain-remediation-plan-2026-12-24/`
- Worktree 外的 dirty main worktree 是其他 active session WIP；不讀作基線、不 reset、不覆蓋。

## 不可違反

- 單一 Owner／Main 唯一 canonical writer；多子代理為唯讀 lanes，Main 整合。
- 新版 AMBP 不可縮成 MVP／sample／切片；分階段施工，但所有 r16 REQ／tasks／AC 都是 active 全量義務。
- 保留 r14 130 REQ／208 DAG／228 AC 與 r12 106 lineage／歷史 bytes；r16 additive REQ 不重用或改寫歷史 ID。
- 保留三個既有 runtime/plugins；不新增第四 runtime／scheduler／daemon／第二 planner／第二 Goal-Plan ledger。
- 對新 requirement 誠實標 `PLANNED_FOR_CONSTRUCTION`；不得把尚未實作的新 test 寫成 `PASS_TESTED`。
- 不得把 `O-R15-01..03` 等模型 prompt 當 Owner 原話；r16 的 Owner anchor 必須有原始 rollout locator／hash／去敏記錄。
- 所有本地 receipt 為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`。外部評測／J5／作品授權維持非阻斷可選。
- 憑證不進 repo/log/argv/artifact；push 前 secret scan 0 findings。
- 必須 fresh independent review ACCEPT 0 blocking後才可宣告完成；若有 blocking，LOOP 修正重驗。

## 完成判準

- `AMBP/r16` 完整 six-payload bundle、四 PACK、dag、sources、acceptance、traceability、workstreams、governance、scope/oracle-lock、Owner authorization、self-check/audit receipts、fresh review、handoff。
- 10 條新原意保真 REQ＋16 條內鏈修復繼承 REQ 全數有 task、AC、workstream、owner、scope、source refs、rollback；不孤兒、不重疊 ownership。
- Baseline 對 r16 的 required 壞例／缺漏必 fail-closed；修補後 positive PASS；negative mutants 被正確抓取；不得改 Oracle 變綠。
- `AMBP/r16` 自檢、full-scope schema check、r16 bundle validate、source reverse、coverage、tool anti-degradation、intent fidelity、drift、feasibility、owner、E2E/unattended/conflict/blocker/governance 全 PASS；任何未實作項目只以 planned/contract ceiling 呈現。
- AMBP r14 與歷史 bytes 不變；committed diff 僅包含 r16 additive files、必要 r16 validation docs 與受控更新。
- 成功 push `shw097-team/AES` 並有實際 remote readback；無 username/token 外洩。
