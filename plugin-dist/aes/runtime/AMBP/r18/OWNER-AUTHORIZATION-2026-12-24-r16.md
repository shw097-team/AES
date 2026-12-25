# OWNER-AUTHORIZATION — AMBP r16 construction baseline upgrade (2026-12-24)

Owner 授權來源：本次 SESSION `01a2a774-4b45-7ec1-a860-ef85989263eb` 的真實 Owner-authored anchors `O-CUR-01`（2026-12-24T09:53:20Z）與 `O-CUR-02`（2026-12-24T11:21:49Z）。

## 授權範圍

1. 對目前 committed AMBP r14 作 additive 升級，新增 `AMBP/r16/` construction baseline；不改寫 r14 或歷史 bytes。
2. 保留 r14 130 REQ/208 DAG/228 AC 與 r12 106 lineage；併入 r15 修復方案 16/17/48 與本回合 RCA 10/10/30；總計 156 REQ/235 DAG/306 AC。
3. 授權把工作產物 push/readback 到 `shw097-team/AES`；憑證只可記憶體/子程序 env，不進 argv/log/artifact；不得 force push、改 ruleset 或覆寫舊 tags/ZIP bytes。
4. 新版 AMBP 必須完整全量施工；分階段只是順序，不是 MVP/sample/optionalize；r15/r16 新 AC 目前只能 PLANNED_FOR_CONSTRUCTION，不得冒充 PASS_TESTED。
5. 必须完成 15 類自檢/負測與 fresh independent review ACCEPT 0 blocking 後才可結案。
6. 本授權只涵蓋 AMBP r16 construction baseline 升級與研究交付；不自動代表產品 runtime 已升格、release 已發布或 Owner 核准 AI 提議的 SemVer/版本列車。無另行 release grant 只能 sealed HOLD_NO_RELEASE。

Owner anchor evidence：`AMBP/r16/evidence/OWNER-INTENT-ANCHORS.json`（sha256 `5ccaf639aa11767a80717df6c8dce85e9cabdd81e25af283e518a94d4907a1ec`）
Claim ceiling：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
