# MASTER-BLUEPRINT — AMBP r16 Full-Stack Intent-Fidelity Construction Baseline

## 1. 方案摘要

AMBP r16 additive 升級 committed r14；整合前次「AES 全棧／全內鏈 RCA 後續完整可執行修復方案」16 REQ/17 tasks/48 AC，與本回合「原意分析/保存」RCA 10 REQ/10 tasks/30 AC。共 **156 REQ / 235 DAG / 306 AC**；r14 130/208/228 與 r12 106 lineage 全文保留。r16 是新 construction baseline，不是已修改產品 runtime；現行 installed runtime 仍 r14。

## 2. Owner 原意與權威

- Owner-authored anchors 共 9 則：前次 remediation session 7 則 + 本次 r16 session 2 則；`evidence/OWNER-INTENT-ANCHORS.json` 保存 locator/raw sha/redacted sha/session/timestamp，credential path 已 redacted。
- `O-R15-01..03` 是模型子代理 prompt，不是 Owner 原話；r16 sources 明確拒絕 `O-R15` 及任何 synthesized Owner explicit。
- Owner priority：完整全量、不可切片、不可只做部分；本回合必須 self-check／fresh review／push/readback；所有產物置 AES_Workspace。
- AI proposal（版本列車/SemVer/配額/gate）不得升格 mandatory；DecisionRecord 保留 PROPOSED/OWNER_APPROVED。

## 3. 原意/需求閉環（r16 新增 10 REQ）

1. **Authority/trusted pin**（REQ-147）：Owner anchor 由 raw transcript + trusted pin + sha/locator/session/turn/speaker 驗證；current Owner prompt missing fail；legacy 只 UNVERIFIED_LEGACY。
2. **Quote-bound atoms + lossy projections**（REQ-148）：Active atom 逐字 quote、modality/priority/authority；PRESERVED exact quote；lossy 需 drift_codes/owner authority；bundle PACK01/02/ledger 對齊。
3. **SemanticDelta**（REQ-149）：same-ID requirement/AC/turn/non_goal/atom/projection 變更自動 stale；unmapped fail；empty REVISE fail。
4. **Goal/Plan/ResearchRequest binding**（REQ-150）：objective/question exact projection；PlanRevision 綁 ledger/delta digest；任意 digest/stale SUPERSEDED fail。
5. **Full-scope/review/doctor/handoff gates**（REQ-151）：intent ledger coverage、intent_fidelity axis、UNVERIFIED_LEGACY、HandoffIntentCapsule；link-only fail。
6. **CKRS persistence & semantic boundary**（REQ-152）：content-addressed/append-only raw store；EvidenceSpan 對 raw bytes/line 驗；semantic_pass 不強制 true。
7. **Legacy/regression/E2E/governance**（REQ-153..156）：legacy migration ceiling、required baseline RED/19-mutant suite、installed-only E2E/handoff roundtrip、trusted authority/DecisionRecord。

## 4. r15 全棧內鏈修復（REQ-131..146）

保留前次方案全部義務：PA runtime 可安裝化、deterministic child resolver/cache、CKRS production CLI consumption、PA CLI canonical v1 consumption、exclusive write scopes、CR closure 指 child、r14/r16 mirror/archive policy、binding/doctor installed cache、installed-only E2E、child-owned reproducible packaging、child remote readback/HOLD、docs sync、anti-regression、CEE/JIT/prefab boundary、release substance gate、WIP 零信用。歷史 r15 candidate 不覆寫，r16 active overlay 重定向至 r16。

## 5. 施工與可追溯

- r14 T01–T208、r15 T209–T225、r16 T226–T235 全 active；無 orphan：156/156 trace、235/235 task、306/306 AC。
- r15/r16 78 新 AC 皆 `PLANNED_FOR_CONSTRUCTION`，verification 指向 planned test paths；不得冒充 `PASS_TESTED`。
- 26 個 R16 CR（CR-R16-01..26）連結 REQ↔task↔AC↔workstream↔owner/auth/rollback；狀態 `OPEN_FOR_CONSTRUCTION`。
- r14 89 workstreams/229 tools/30 ADR/20 legacy closed CR 保留；工具/技術/選型/工作流/開源 registry 不降級。

## 6. 15 類自檢與負測

destructive gap、source reverse、integration regression、drift、requirements coverage、intent fidelity、tool coverage anti-degradation、feasibility、single owner、native E2E autonomy、unattended resume、internal conflict、blocker linkage、governance weight、full-scope no-shrink，全部由 `validation/validate_r16.py` 與 negative harness 驗證；任何缺失 fail-closed。

## 7. 邊界與後續

- 本地證據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 本地獨立非 host attested；CEE descriptive-only。
- 外部評測/J5/作品授權非阻斷可選。
- 本 AMBP 可直接進入 clean worktree 實作施工；需 Owner 另批准產品版本列車/升格/release。無 release grant 只 sealed HOLD_NO_RELEASE。
