# 落地工單包（WP-PEV3-01～08；提案，不施工）

> 任務：`PRIVATE-ENOUGH-V2-FINAL-CKRS-2026-12-28-01`  
> 狀態：**PROPOSED_NOT_AUTHORIZED**。所有工單都待 Owner 先接受 v3、P0 正式結案後，再明示授權；本輪不落原 repo、不開新票、不干擾 P0 或外審。  
> 原則：每張票只新增「被既有 gate 呼叫的 library／schema／generated artifact」；不得新增第四 runtime、第二 scheduler、daemon、第二 SQLite 狀態庫或第二 intent ledger。宣稱維持 `TEST_ENV_ONLY`。

## 0. 建議次序與停點

1. Owner 先只作一個選擇：**接受 / 拒絕 v3 條款與工單包**（見 `PRIVATE-ENOUGH-STANDARD-v3.md`）。Owner 不需挑技術方案。
2. 接受後，先做 `WP-PEV3-01`（分類表＋fail-up），再做 `WP-PEV3-02/03/04/05`（四門、facts＋殘餘、發布門、Owner/技術分離）；每一票都有獨立停點與負測。
3. `WP-PEV3-06/07` 作第二波（雙 countersign/抽查/四轉換點、e2e 回歸）。
4. `WP-PEV3-08` 只是在 P0 結案且 Owner 另外授權後，依 Gate A 再編 AMBP r23；本包不先建 r23、不改歷史。

## WP-PEV3-01｜v3 條款、受保護分類表生成器與 fail-up 路由（P1／S）

- **目標路徑**：`AES/AMBP/governance/PRIVATE-ENOUGH-v3.md`、`TOUCH-SURFACE.generated.json`、`AES/src/aes/r23/touch_surface.py`、`AES/src/aes/r21/gate_router.py`、`AES/src/aes/r23/effect_policy.py`、`AES/tests/test_pev3_touch_surface.py`；沿用 `AES/core/policies/aes-owner-policy-pack.v1.0.json` 與既有 policy lock，不新增 runtime。
- **內容**：將 v3 分類面採 canonical object ID；由實際 repo manifest＋base/head diff＋reverse import/schema/CLI/plugin/config/cross-repo closure 生成受保護表；未匹配／未知／動態載入／reparse/hardlink/alias → S/FULL；表本身 S；禁止 caller 自報 diff/critical flag；表 digest 入既有 policy receipt。
- **停點**：表生成失敗、digest 不符、caller facts 與實樹不一致、unknown closure、任何 S 面嘗試降級或走 L → 停止，不得進施工／驗收。
- **驗收（正／負）**：
  - 正：乾淨樹生成表；只改一般非載入 doc 的 L 路徑可證明 closed；policy `deny→allow` 一行必被判 S/FULL；receipt 可從 raw manifest 重算。
  - 負：手改表；caller 傳空 diff；symlink/junction/reparse/8.3 alias；改 `.codex/agents`、trust store、scheduler、workflow、plugin manifest、release ZIP；動態 import 不在閉包 → 全拒／全 S。
- **Owner 角色**：Owner 只就 v3 採納與最終成品接受／拒絕；不裁決分類實作。

## WP-PEV3-02｜四階段反儀式、原意保真、CV 分欄與終局完整驗收（P1／S）

- **目標路徑**：`AES/src/aes/r23/validator.py`、`AES/src/aes/r23/intent_constitution.py`、`AES/AMBP/acceptance/`、`AES/tests/test_pev3_gate_antiritual.py`；唯讀重用 PA `intent_projection_v1.py`、`intent_ledger_store_v1.py`、`intent_delta_v1.py` 與 CKRS `r5_contracts.py`、`knowledge_v1.py`、`audit.py`，不複製模組。
- **內容**：
  - Gate R：source/claim/denominator 重算、raw quote hash、decision-flip claim 必真反方查詢。
  - Gate A：Owner 原文逐字、AI 推導不得升 `OWNER_EXPLICIT`、分母凍結、REQ/AC/WP/oracle 落點、自評禁用、每道 gate 專屬 rule。
  - Gate I：逐 REQ entrypoint/trigger/consumer/invocation、正負 mutant、安裝 parity。
  - Gate V：`could_not_verify` 獨立分欄、核心 CV HOLD、impact closure 重審、terminal 完整 subject；不得用舊分項綠拼新主體。
- **停點**：raw/quote/hash 不符、分母被刪、原意非逐字、核心 CV、舊 subject、自評、只有存在性證據 → HOLD／FAIL。
- **驗收（正／負）**：
  - 正：完整證據可通過；CV 只在獨立欄不進 pass；原意可逐條投影；同 subject terminal 重算成功。
  - 負：假 quote；每來源一 hash/一 atom 冒充語義保真；作者自簽 ACCEPT；刪 AC；缺反方查詢；核心 CV；只重跑單項卻宣稱 terminal 綠 → 全紅。
- **Owner 角色**：技術 gate／獨立 verifier 判定；Owner 只接受／拒絕最終成品。

## WP-PEV3-03｜真實 effect facts、全域殘餘帳與事件驅動 preflight（P1／S）

- **目標路徑**：`AES/src/aes/r23/run_facade.py`、`AES/src/aes/r23/residual_ledger.py`、`AES/src/aes/round_guard.py`、`AES/src/aes/r23/validator.py`、`AES/AMBP/governance/RESIDUAL-PREAUTH.json`、`AES/AMBP/governance/RESIDUAL-LEDGER.jsonl`（TSV 只作 generated view）、`AES/tests/test_pev3_residual_ledger.py`、`AES/tests/test_pev3_facts_probe.py`。
- **內容**：
  - 移除 `run_facade._policy_precheck` 對 CODE_EDIT 硬編碼 `ROLLBACK_TESTED/grant_valid=true`；改唯讀 `probe_effect_context` 等 persisted state 真值；`ROLLBACK_TESTED` 須同 subject 還原演出收據。
  - residual ledger append-only hash-chain：`residual_id/opened_at/scope/subject_digest/impact_ceiling(quantity/unit/worst)/level/trigger_events[]/expiry_at/owner_ticket/compensation{ref,verified}/proposer_principal/acceptor_principal/acceptor_role/acceptor_decision_receipt/preauth_policy_digest/status/reopen_history/closure_evidence/last_evaluated_at`。
  - `RESIDUAL-PREAUTH.json` 明列每級上限、可接受 role、禁入項；proposer≠acceptor，Main/Maker/同 key/alias 不得自批；Owner 只在超預授權、S 級後果或 Owner 例外接受／拒絕，不逐條裁決。
  - 到期 S≤30 / M≤90 / L≤180 日（可更短）；event + absolute date 雙寫；在 `round_guard.begin/effect_begin/finish`、`run_facade`、`validator`、`release_gate_r16` 的既有入口呼叫 `residual_preflight(now, scope, subject)`；到期／trigger 即 append `REOPENED`、建立 work item、阻擋受影響 accepted/release。
  - 明記 `reopen_mode=EVENT_DRIVEN_ONLY`；不新增 daemon/scheduler；可選由既有 scheduler 呼叫同一函數。
- **停點**：state DB/grant/lease/activation 缺失/stale、補償失效、proposer=acceptor、逾期仍 accepted、critical/假完成/憑證/私隱/未驗 rollback 進殘餘、想新增 daemon → HOLD/BLOCK。
- **驗收（正／負）**：
  - 正：真實 DB probe 得 facts；L/M 在 preauth 內接受；到期後下一次既有入口自動 REOPENED 並阻擋；補償 evidence 可重算；S 級例外有 Owner 後果卡。
  - 負：caller 自填 facts；self-accept；alias/同 key；改舊 ledger 列；逾期 `still_valid=true`；核心失敗塞 residual；以新 scheduler 假冒事件驅動 → 全拒。
- **Owner 角色**：政策內殘餘不由 Owner 逐條決定；超限／S 禁入例外只讓 Owner 接受／拒絕後果卡。

## WP-PEV3-04｜發布門 objective facts、private/public leak 與 StoryForge POST_BOUNDARY（P1／S）

- **目標路徑**：`AES/src/aes/release_gate_r16.py`、`AES/src/aes/r23/delivery_manifest.py`、`AES/src/aes/r23/run_facade.py`、`AES/AMBP/governance/RELEASE-GATE-PEV3.md`、`AES/tests/test_pev3_release_gate.py`。
- **內容**：
  - 在既有 policy facts schema 增封閉欄位：`destination_class, repository_visibility, remote_owner, audience, is_release_artifact, is_main_or_tag, external_commitment, payment, data_classification, reversibility`；缺值／UNKNOWN→HOLD。
  - 補 private/public repo 漏口：檢查所有 remote、push target、fork、package registry、CI artifact、deployment、release asset、share link；不能只看 origin/branch 名。
  - `private_deliverable_accepted` 對外動作零授權力；public main/tag/package/deploy/share/pay/data upload 一律 Owner 明文 grant＋readback／撤回方案；Owner 私有 remote 非 main/non-force/secret clean/readback 才可政策 AUTO。
  - StoryForge：本地無證據→`UNVERIFIED_CLAIM`；若證實已穿越→`POST_BOUNDARY_EVENT`、停新增外送、保存證據、列補救、不得追認；補齊前只做本地補救。
- **停點**：UNKNOWN visibility/owner/audience、缺 grant、grant 版本不符、公開產物洩私密、缺 readback、未解 POST_BOUNDARY → BLOCK。
- **驗收（正／負）**：
  - 正：無外送維持 `public_release=false`；私有 Owner-only remote 符合全部 facts 才出 receipt；外部發布有 Owner grant 與 readback。
  - 負：public remote 被隱藏；private accepted 當 release grant；public asset 夾私密路徑；StoryForge 轉述當已證；未解 POST_BOUNDARY 仍發布 → 全 BLOCK。
- **Owner 角色**：Owner 只對外部發布後果與 release grant 接受／拒絕；不選實作。

## WP-PEV3-05｜technical_pass／owner_acceptance 分離與八欄後果卡（P1／S）

- **目標路徑**：`AES/src/aes/r23/run_facade.py`、`AES/src/aes/r23/consequence_card.py`、`AES/src/aes/cli.py`、`AES/AMBP/governance/CONSEQUENCE-CARD.schema.json`、`AES/tests/test_pev3_owner_split.py`。
- **內容**：
  - 拆分四狀態：`technical_pass`、`ready_for_owner_acceptance`、`owner_acceptance{PENDING|ACCEPTED|REJECTED}`、`private_deliverable_accepted`（僅 technical pass ∧ Owner ACCEPTED ∧ residual valid）；`public_release_allowed` 另由發布門決定。
  - 停止 `accepted = not errors` 自代 Owner 接受；CLI exit code 只讀 derived state；Owner 卡必須八欄：決策題/選項、最壞可信後果＋量化上限、可逆窗口/補償、接受後果、拒絕後果（不可只寫「停」）、digest/可展開附件、到期/重開/責任、安全預設＋未驗欄。
  - Owner 只 ACCEPT/REJECT 成品與五類例外後果；拒絕若在授權內觸發自動 RCA；工程細節升級記 `owner_intervention_reason` 並開 RCA；無卡不得默認 ACCEPT。
- **停點**：`technical_pass` 缺失/false、Owner 未定/REJECT、卡缺任一欄、digest 不可解析、Main 自簽 technical_pass → 不得 private accepted/release。
- **驗收（正／負）**：
  - 正：technical 綠且 Owner ACCEPTED → private accepted；Owner REJECT → 拒絕；technical false 時 Owner ACCEPT 也不能放行；八欄完整。
  - 負：`errors=[]` 直接 accepted；Main 自簽；Owner 被問架構選型；缺 reject 選項、無量化上限、無到期、摘要遮蔽 critical → 拒收。
- **Owner 角色**：只接受／拒絕後果卡與成品，不做工程裁決。

## WP-PEV3-06｜降級雙獨立 countersign、不可操控抽查與四轉換點守則（P2／S；AIKD facts-only 可 M）

- **目標路徑**：`AES/src/aes/r23/review_gate.py`、`AES/src/aes/r21/gate_router.py`、`AES/src/aes/r21/policy_runtime.py`、`AES/src/aes/r21/governance.py`、`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py`、`AES/AMBP/governance/FOUR-TRANSITION-POINTS.md`、`AES/tests/test_pev3_countersign_sampling.py`、`AES/tests/test_pev3_transition_points.py`。
- **內容**：
  - S→M/L 降級須兩名非提案者、不同 principal/key/nonce 的獨立 countersign，綁 diff/base/head/graph/reason/expiry；真正 S 受保護面不得降級；M→L 一名獨立 countersign；微工單僅 L 且符五條件；抽樣 seed 由 gate 先承諾再由 commit/host entropy 產生，抽中失敗整批重驗。
  - OPA enforce、Cedar runtime、AIKD 供判定、Hermes 寫政策：依 P1-P2 表皆 S（AIKD 僅 facts-only 可 M），不引入新 runtime；AIKD `local_unverified` 永不放行；Hermes 寫 active policy 只准既有 amendment 路徑，AI 不得放寬自身權限。
- **停點**：自簽／同 key／alias、作者選樣/改 seed、單行 policy 判 L、AIKD local_unverified→PASS、OPA/Cedar/Hermes active write 無 pin/parity/rollback/授權 → 拒/停。
- **驗收（正／負）**：
  - 正：合法雙 countersign 收據可重算；抽樣失敗正確升級；OPA/Cedar 只 shadow；AIKD facts 分層；Hermes 只提案不 promote。
  - 負：同 key 簽兩次；proposer countersign；作者指定樣本；一行 policy 判 L；local_unverified→PASS；Hermes 自寫 active policy → 全紅。
- **Owner 角色**：技術 gate 判定；若真成為外部 authority 或超殘餘上限，Owner 只接受／拒絕後果。

## WP-PEV3-07｜既有 runtime e2e 回歸、P1/P2 三軸讀回與 manifest（P2／M；改共用受保護件即 S）

- **目標路徑**：`AES/AMBP/governance/P1-P2-CLASSIFICATION.tsv`、`AES/AMBP/governance/EVIDENCE-INDEX-PEV3.tsv`、`AES/tests/test_pev3_e2e.py`；唯讀重用 PA/CKRS 既有模組。
- **內容**：以端到端案例跑研究→AMBP→實作→驗收→殘餘重開→發布門；驗證所有 raw/receipt/manifest 可重算；確認沒有第四 runtime/第二 scheduler/第二狀態庫；P1/P2 三軸（priority／risk／residual status）齊；產出 readback。
- **停點**：任何新 daemon/runtime、負測未紅、跨 repo pin 漂移、P1/P2 三軸混淆、同 subject/manifest 失敗 → 不關閉。
- **驗收（正／負）**：
  - 正：完整 e2e 成功只在全部必要條件成立時通過；manifest/readback 對帳；P2 不會降 proof ceiling。
  - 負：注入第二 scheduler；舊 subject 綠；核心 CV；逾期 residual；public leak；P2 doc 被當 gate 真相 → 全紅。
- **Owner 角色**：只接受／拒絕最終整合成品。

## WP-PEV3-08｜AMBP r23 編制（條件式；P1／S）

- **目標路徑**：待 P0 結案且 Owner 明示授權後，由 Owner 指定 canonical owner path（提案：新建 `AES/AMBP/r23/`，不得覆寫既有 r14–r20 或 construction 的 r23 evidence snapshot）。
- **內容**：按 Gate A 編制 v3 生效版 AMBP：Owner 原意逐條投影、分母凍結、REQ/AC/WP/oracle/policy binding 落點、每 gate 專屬 policy rule/negative fixture、獨立 spec verifier、無自評。
- **停點**：P0 未結案或 Owner 未授權不開；原意非逐字、分母未凍結、orphan/循環、全閘共用 generic AUTO、缺 negative fixture、作者自評 → 拒編。
- **驗收（正／負）**：
  - 正：Gate A 全通過，所有 active REQ/AC/WP 映射可解析；獨立 verifier ACCEPT；未超過已授權範圍。
  - 負：AI 推導升 Owner 明文；縮 scope/optional 偷降；共用 generic AUTO；無 executable AC；自簽 → 全紅。
- **Owner 角色**：Owner 只接受／拒絕 AMBP r23 最終交付；不裁決技術細節。

## 共通證據與停點

- 每個 WP 的 final receipt 必須引用：`subject_digest`、`base_tree_digest`、`policy_digest`、`touch_surface_manifest_digest`、`negative_fixture_results`、`verifier_principal`、`residual_preflight_receipt`（如適用）、`claim_receipt_digest`、`TEST_ENV_ONLY`。
- 任一 WP 被 blocking finding 擋住：不得以「先交付再補」；依 CF4 fail-closed 保存 checkpoint，AES 自動 RCA／修補／回歸；只有意圖矛盾、不可逆、預算超限、對外發布/花費、Owner 權限門或超殘餘預授權上限，才出後果卡給 Owner。
- 全部工單皆為提案，**本輪不施工、不修改任一原 repo、不呼叫 P0 或外審**。
