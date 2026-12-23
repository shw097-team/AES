# CR-REGISTER — v1.0.0 AMBP 升級缺口與施工前置

所有列在 baseline 仍為 OPEN；本 AMBP 已將關閉義務納入 active scope/gate，不能說已關閉。P0 必須在對應 Gate/正式施工或 Release 前關閉，P1 可依 CR 安排但不得降級必要義務。

| CR | Severity | Summary | Linked REQ | Closure Gate | Closure Required | Owner |
|---|---|---|---|---|---|---|
| CR-V1-01 | P0 | CKRS 0.6.0 product pin vs 0.7.0 mounted；PA Compiler 0.5.0/FDE 0.4.0 label vs 0.4.0/0.2.0 bytes 不一致 | 107,110,125 | G00/G02/ABAR | 建立單一版本矩陣、live binding/shape 檢查與 Owner CR；保留歷史 bytes，一致後才施工 | Main/Owner |
| CR-V1-02 | P0 | aes doctor 只檢舊 CKRS pin，不檢 live PA/CKRS semver/tree；metadata cache 被誤當 runtime | 107,112,129 | G00/G03 | doctor 增 live binding、tree/ZIP/sha 對照與 fail-closed BINDING_MISMATCH；cache ≠ runtime | Main |
| CR-V1-03 | P0 | RRR/ABAR profile、receipt、consumer 均缺失；FSAR 被不當借用 | 113,114,121 | G02/G06 | 實作三個獨立 profile/admission receipt 與負例；RRR→ABAR→Grant→FSAR 嚴格分層 | Main |
| CR-V1-04 | P0 | RoundGuard.finish(ACCEPTED) 可能成為第二 Mission terminal；missions 雙表未交易一致 | 115,116,117 | G05/G07 | 移除旁路，所有 Mission ACCEPTED 只走 orchestrator.verify_accept(MISSION)；補雙表一致性/scope/terminal 負例 | Main |
| CR-V1-05 | P0 | plan revision 全量撤銷且 reviewer/acceptance binding 無持久 stale 狀態；resume/UNKNOWN 邊界未證 | 116,117,122 | G04/G05/G07 | 實作最早受影響 closure 或 CR 明文全域 fail-closed；persist invalidated；保留 applied effect；UNKNOWN reconcile | Main |
| CR-V1-06 | P0 | 缺真 host/model/provider/sandbox/subagent/worktree/time-overlap raw；caller/fixture 被當授權 | 117,122,123,126 | G04/G07 | 取得真 raw 並綁 digest，或保持 LOCAL/LIMITED 且不得作 host attested PASS；caller 自報一律拒絕 | Main/Host |
| CR-V1-07 | P0 | SBB design consumer 與 FDE TRC consumer 不一致；缺同 decision_id/output_digest 雙消費收據 | 111,119,120 | G02/G04/G05 | 統一 SBB Decision Record，PACK03/04 與 TRC 同 digest readback；無 grant 不安裝 | Main |
| CR-V1-08 | P0 | AMBP Compiler 六 payload/舊 reader 相容與 Delta 影響分析未全驗；dirty compiler.py 非 canonical | 107,112,116,125 | G03/G05 | 以 canonical source 重建並驗六 member、legacy import、衝突/受影響案例負例；dirty 只能另案 | Main |
| CR-V1-09 | P0 | Assure pytest parser A1 接受尾隨非摘要行、A2 拒絕合法 decorated summary | 118,126 | G04/G05 | 修 parser、保留 approved token、exact negative/positive/raw；不得只靠正則截斷 | Main |
| CR-V1-10 | P0 | AI教程 242 SRC 僅機械索引，缺逐源語義 disposition/quote/negative applicability | 110,128 | G01/G02/G04 | 完成 242-row semantic ledger 或明列 OPEN/HOLD；不得宣稱 242/242 PASS | Main |
| CR-V1-11 | P0 | 原始 AIKD ZIP/NRTV、45 REQ/32 drift 未完成語義收斂；mounted 0.7.0 只是 bounded structural runtime | 110,128 | G01/G02 | 取得原始 bytes/NRTV 或保留 NOT_RUN/OPEN；Raw→Structure→Semantics 不可冒充 | Main |
| CR-V1-12 | P0 | QMD 3 models missing、production ACL、Tier-2 U1 未證 | 110,128 | G01/G02 | 不做未授權下載；在授權後 probe/qualify/consumer 或誠實 blocked fallback | Main/Owner |
| CR-V1-13 | P0 | 缺匹配 Native/r12/v1 三臂 CEE telemetry、held-out 與 blind judge；不得宣稱降本/增益 | 123,126 | G02/G04/G08 | CEE 固定 DESCRIPTIVE_ONLY；缺值 null/NOT_MEASURED；不建 superiority gate | Main |
| CR-V1-14 | P0 | verified prefab 缺版本/expiry/正反 replay/actual consumer，可能一次成功即通用 | 119,121 | G02/G04 | 實作 prefab lifecycle、negative replay、consumer、expiry、fallback/rollback | Main |
| CR-V1-15 | P0 | 缺真入口 install/readback/rollback/LKG；舊 ZIP hash 不等於正式 delivery | 118,129 | G06/G07/G08 | 在授權目標做 clean install→readback→故障 rollback/LKG；無 raw 不宣稱 released | Main |
| CR-V1-16 | P1 | 六份研究各自 CR namespace/OPEN 交叉重複、治理容易膨脹 | 121,130 | G02/G04 | 合併單一 CR crosswalk；義務不刪只映射；禁止新增常駐 runtime/daemon；metrics 檢查治理重量 | Main |
| CR-V1-17 | P1 | legacy bubble/舊 reader/舊 evidence subject 與 v1 遷移未證 | 125,126 | G03/G05 | 保留舊 106 REQ/119 DAG/177 AC/歷史 bytes；additive ID、雙向相容/rollback 正反測 | Main |
| CR-V1-18 | P1 | review/plan/source 變更可能未失效舊決策，來源反向 trace 易漏 | 116,126,130 | G04/G05 | persist stale；scope/digest/tree 變更觸發最早階段；reverse/source coverage 自動檢測 | Main |
| CR-V1-19 | P0 | 工具/技術/選型/工作流/開源項目可能具名但未覆蓋、被靜默降級或預裝 | 120,121,130 | G02/G04 | 單一 registry + 具名檢查 + mandatory/JIT/candidate/reject 分類 + 防降級負例 | Main |
| CR-V1-20 | P0 | 遠端交付 readback、secret scan、history/ruleset 保護與真正 release grant 未完成 | 127,129,130 | G06/G08 | manifest/secret scan/remote readback；token 只在記憶體；不改 ruleset；未授權不 push/tag | Main/Owner |


## r12 lineage

- `CR-AES-029`（r12 授權與發布 lineage）由 r14 `CR-V1-01..20` 承接；版本 `1.0.0` / `AMBP 2026.12.23-r14`；CR-AES-025、CR-AES-026、CR-AES-027、CR-AES-028 歷史保留不動。

- r12 lineage: `CR-AES-025`、`CR-AES-026`、`CR-AES-027`、`CR-AES-028`、`CR-AES-029`；R2-P8 歷史收據保留。

- Historical authorization note: authorized by user task 2026-12-19; historical CR-AES-001..CR-AES-020 index:
  - CR-AES-001
  - CR-AES-002
  - CR-AES-003
  - CR-AES-004
  - CR-AES-005
  - CR-AES-006
  - CR-AES-007
  - CR-AES-008
  - CR-AES-009
  - CR-AES-010
  - CR-AES-011
  - CR-AES-012
  - CR-AES-013
  - CR-AES-014
  - CR-AES-015
  - CR-AES-016
  - CR-AES-017
  - CR-AES-018
  - CR-AES-019
  - CR-AES-020


## Closure receipt (v1.0.0 local test)

- `CR-CLOSURE-RECORDED`: 20/20 CR-V1 rows `CLOSED_V1_LOCAL_TESTED`; owner decision `OWNER_DECISION_RECORDED` via `AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md` (sha256 `3f9378cdd5a6c395397f68f8ea9826c2287e8f263ac01cbddcf4b6928f3a42db`); closure evidence `evidence/v1/cr-closure/CR-CLOSURE.json`.
