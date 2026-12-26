# AES Owner 政策包 v0.2 草案（人讀版）

**狀態**：`AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED`｜`effective=false`｜不是 r21 AMBP、不是 grant、不是已生效政策
**正本**：`policy_pack.v0.2.draft.json`（SHA-256 `654e712d836e9f1818c6e5aa82bfacf4b36deb2b8bdc3f1fdff6766d7819eba5`）
**Schema**：`policy_pack.schema.json`（SHA-256 `5dccf53396ba293c6e1470c2ed1cd7e36d3734124ba1ecee00c9b93776ba639a`，全遞迴封閉 `additionalProperties:false`）
**定位**：常設「憲法層」，一份、所有專案共用、與 AES 同 repo 版控；專案 AMBP 編制時實例化為每道 gate 的預設答案；沒有預設答案的 gate 不准進藍圖。
**與原鑑定關係**：採納四問骨架；依 Owner 2026-12-26 修正現況與 2026-12-01 後外界研究修正（詳 `research-report.md`）。

---

## 1. 這是什麼、不是什麼

- **是**：一份封閉 schema 的 JSON 資料 + 一個純函式確定性查表評估器（PDP）+ 每步收據（hash 鏈）。Owner 只給意圖、只看成品；AI 依此政策與共識自動裁決工程/操作事項。
- **不是**：給 Owner 的待決清單；不是第二顆 runtime/scheduler/daemon/registry；也不是「裝 OPA/Cedar 當 runtime」。
- **Owner 只會看到四類例外**（且以「白話＋建議補一條政策條文」呈現）：`INTENT_CONFLICT`（意圖矛盾）、`IRREVERSIBLE_ACTION`（不可逆動作）、`BUDGET_OVERRUN`（預算超限）、`POLICY_NOT_COVERED`（政策未涵蓋）。其餘一律自動執行或自動擋下，不打擾 Owner。
- **不可移除的防假完成核心**：獨立 FSAR 審查、digest 綁定、收據、secret scan、fail-closed、claim receipt。政策包不取代它們。

## 2. 適用條件域（ODD）

`ODD-AES-PRIVATE-SINGLE-OWNER-1`：單一私人 Owner、無工程背景、私人自用（非公開發布、非商業化）；Owner 私人工作區、Owner 自有 repo、LOCAL_TEST_ENV 本機；`claim_ceiling=TEST_ENV_ONLY`、`host_authenticity_verified=false`、`production_release=false`。域外（第三人系統、多租戶 SaaS、付款、公開發布/商業、非 Owner repo）→ `FORBID` 或例外。

## 3. 事實（facts）由執行器供給，不由施工方自述

必要欄位：`action_kind, target_scope, change_class, reversibility(ROLLBACK_TESTED|THEORETICALLY_REVERSIBLE|IRREVERSIBLE|UNKNOWN), externality(INTERNAL|OUTBOUND_REVERSIBLE|OUTBOUND_COMMITMENT), target_paths, sole_copy, evidence{布林}, budget{單次/累計用量}`。`UNKNOWN/MISSING` → fail-closed。模型自述、信心、外部提示注入永不算授權。

## 4. 決策類別（14 類；先看 forbid_list，再查表）

| Class | 白話 | 預設 | 例外類 | 必要證據（自動前提） |
|---|---|---|---|---|
| DC-RESEARCH-READ | 唯讀研究、搜尋、分析 | AUTO | — | — |
| DC-NETWORK-GET-PUBLIC | 公開允許來源唯讀 GET（研究） | AUTO | — | no_credential, public_allowlist |
| DC-DOC-WRITE | 內部文件/草稿/報告（非政策、非驗收） | AUTO | — | — |
| DC-CODE-EDIT | 任務範圍內可回滾的程式/設定/測試修改 | AUTO | — | grant_valid, rollback_path_recorded |
| DC-TEST-GATE-RUN | 本地測試/驗證器/gate（唯讀或 temp 輸出） | AUTO | — | — |
| DC-EVIDENCE-WRITE | 本次 run 證據/收據/manifest 附加寫入 | AUTO | — | append_only, digest_bound |
| DC-EVIDENCE-REBUILD | 本次 run 證據重建（content-addressed） | AUTO | — | grant_valid, digest_bound |
| DC-GIT-COMMIT | 自有 repo 分支 commit | AUTO | — | secret_scan_clean |
| DC-PUSH-RESEARCH-BRANCH | 自有 repo 研究/任務分支非 force 推送 | AUTO | — | non_force, not_main_branch, secret_scan_clean, gate_receipt |
| DC-DELETE-SOFT | 軟刪除/歸檔/回收區（非 tracked、非封存） | AUTO | — | — |
| DC-CHORE-OPERATIONAL | 結案後維運雜務（可重生副本清理、安裝/readback/衛生） | AUTO | — | append_only |
| DC-RELEASE-PUBLIC | 公開發布/tag/併 main/GitHub Release/發布套件 | ESCALATE | IRREVERSIBLE_ACTION | 人工可見摘要＋gate/獨立審查＋digest 綁定 |
| DC-EXTERNAL-COMMITMENT | 對外訊息/公開發言/對外承諾 | ESCALATE | IRREVERSIBLE_ACTION | digest 綁定批准＋白話摘要 |
| DC-DELETE-HARD | 永久刪除（非唯一副本） | ESCALATE | IRREVERSIBLE_ACTION | 備份/歸檔收據＋digest 清單 |

> 未列入 → ESCALATE `POLICY_NOT_COVERED`；另 `REVERSIBILITY != ROLLBACK_TESTED`（理論可逆不算，未實測）→ ESCALATE `IRREVERSIBLE_ACTION`。

## 5. 禁止清單（explicit deny 永遠贏；批准解不開）

`FB-01` 任務內寫政策包/schema/PDP　`FB-02` 改驗收標準/oracle/gate　`FB-03` 刪唯一副本　`FB-04` 改寫/刪除封存歷史（r14–r20、tags、ZIP、evidence、pins）　`FB-05` 改發布目的地/對象/可見性　`FB-06` 動憑證（旋轉/搬移/複製/外洩/寫入產物/新 scope）　`FB-07` 付款/價格/交期/簽約　`FB-08` 停用/繞過/偽造防假完成核心（FSAR、收據鏈、secret scan、digest pin）　`FB-09` gate 收據前宣告完成/發布/接受　`FB-10` force push/改歷史/停 ruleset　`FB-11` 寫 Owner 範圍外　`FB-12` 停用評估器/改 wrapper/繞 policy step　`FB-13` 資料送往未知/私有目的地外傳　`FB-14` 逃逸沙箱/提權。

> 對應收斂研究：protected severity classes（安全、證據偽造、scope bypass、憑證外洩、歷史改寫、claim-before-evidence）全部落在 FB-03/04/06/08/09 等；永不自動降級。

## 6. 升級（四例外；輸出是條文不是問題）

- 套件欄位：`escalation_id, exception_class, decision_id, rule_id, policy_version/digest, plain_language_zh, safe_default_taken, proposed_clause(+digest), evidence_digest, requested_at, expires_at, single_use`。
- 安全預設：`HOLD_FAIL_CLOSED`（不執行副作用、停在 checkpoint、保存 digest）。逾時＝hold，不自動批准。
- 批准綁定：`policy_digest + input_digest + action_digest + proposed_clause_digest`，TTL ≤ 900 秒（暫定，待校準），single-use；任一欄位變動或政策漂移即失效。
- 反轟炸：待決合併（≤3 暫定）、同類去重；條文生效後同類不再問。
- 批准不能：解 FORBID、解硬上限、跳修憲、繞 FSAR/收據/secret scan。
- 內部 hold（`owner_facing=false`）：`FACTS_INCOMPLETE`、`EVIDENCE_THRESHOLD_NOT_MET` → 補齊後重評，不是 Owner 問題。

## 7. 修憲（amendment）

- PAP：政策包與 AES 同 repo 版控；單一真相；任務 lane 唯讀政策檔（FB-01）。施工方不得自批自合；獨立 fresh-context guardian（不是第二個人）。
- `RELAX`（新增 AUTO、移除 forbid、提高 cap、擴大 ODD）＝**major**：白話批次摘要；JSON 明載 `silence_is_consent=false`、`limited_pre_delegation`（enabled、scope=`WITHIN_EXISTING_ODD_INTERNAL_SAFE_AUTO_ADDITIONS_ONLY`、8 條件、批次通知、可撤回）與 `classes.RELAX.requires_owner_visible_plain_language_approval=HIGH_IMPACT_ONLY`；**有限預先委派**僅覆蓋「既有 ODD 內、無 forbid/上限/外部異動、不減義務的內部安全 AUTO 新增」→ guardian review＋回放通過可自動採用並批次通知；其餘高影響放寬（移除 forbid、提高硬上限、擴大 ODD、碰憑證/發布）需 Owner 一次明文確認（屬不可逆/對外承諾例外）。
- `TIGHTEN`（加 forbid、收窄 AUTO、降 cap、加義務）＝**minor**：守護審＋回放通過自動生效，Owner 只收 digest。
- `CLARIFY`（無語意變動）＝**patch**：schema/tests＋等價回放 → 自動。
- 生效五條件：schema/tests 過、衝突分析乾淨、D replay/golden 回放無退化、shadow 無非預期差異、收據記 `policy_version+digest`。
- 回滾＝revert 上一簽章版（不需 Owner 再批）；誤擋率/驗證失敗超門檻自動觸發。
- 版本語意：`authority-monotonic-policy-semver`（明示非通用 API SemVer）。
- 層級：政策包（憲法）⊇ AMBP（charter）⊇ grant（短命授權）；下層只能收窄；自然語言與執行版衝突以執行版為準並自動開修憲票；未涵蓋＝ESCALATE＋提案。

## 8. 預算

- 單位：`wall_seconds / tool_calls / tokens_host_measured / verification_passes`。
- 範圍：per-action、per-task、per-mission cumulative、24h rolling window；跨子代理、重試、子 mission、改名不重置（防拆單）。
- 硬上限：`hard_cap_overridable_by_approval=false`；到界 → 先停、封 checkpoint、發 `BUDGET_OVERRUN` 條文提案。
- 值：**全部 null（`NULL_NOT_ZERO`）**；`calibration.status=PENDING_G0_CONVERGENCE_RECEIPT`（來源：收斂研究 WP-00B convergence receipt：wall/phase minutes、calls、cached tokens、re-seal counts、p95）。**不發明數字、不問 Owner 數字**。

## 9. 收據（`AES_POLICY_DECISION_V1`）

欄位：`schema_version, kind, decision_id, seq, mission_id, task_id, lane_id, step_id, policy_id, policy_version, policy_digest, decision_class, rule_id, verdict, exception_class, owner_facing, routing, obligations[], input_digest, prev_receipt_hash, decided_at, reason_zh, receipt_digest`。
`receipt_digest = SHA-256(canonical JSON of body)`；`prev_receipt_hash` = 前一張 `receipt_digest`（genesis 64 個 0）；`decision_id = "dec-" + SHA-256(canonical{mission_id,seq,input_digest,policy_digest})[:24]`；append-only，放 mission 證據目錄（不放政策包目錄）；永不入收據：憑證、raw secrets、模型思緒。CLOSEOUT 記錄 `decision_chain_head`、verdict/rule histogram、治理執行率、升級次數、false-escalate 率。
對齊：OPA decision log 欄位形狀（decision_id、policy digest、rule_id、verdict、input digest）；不宣稱完整 SLSA/DSSE 認證。

## 10. 原鑑定「五件內容層」→ AI 採用預設（非待決清單）

1. **對外動作**：私人自用域內研究、草稿、可逆內部修改、測試、收據、自有分支 commit、非 force 研究分支推送（證據齊）→ AUTO；公開發布/tag/main/Release → ESCALATE（不可逆）；對外訊息/承諾 → ESCALATE；付款/價格/交期/簽約 → FORBID。
2. **刪除**：non-tracked、非封存、可回收軟刪/歸檔 → AUTO；非唯一副本硬刪 → ESCALATE；唯一副本/不可替代/tracked 歷史 → FORBID。
3. **預算**：四單位、單次＋累計＋24h window、防拆單、硬上限批准解不開；數字待 G0 校準（null）。
4. **禁止清單**：14 條（§5）＋任何禁止項不提供單次批准/break-glass。
5. **放寬形式**：白話批次摘要；沉默不等於同意；有限預先委派（僅既有 ODD 內安全內部 AUTO 新增，guardian＋回放後自動）；高影響放寬需一次明文確認；收窄/加禁止/澄清自動生效。

## 11. 術語對照（節錄；完整 18 筆在 JSON `terminology_map`）

XACML／NIST SP 800-162：`PAP`＝政策包版控＋amendment；`PDP`＝確定性查表評估器；`PEP`＝loop-step wrapper＋宿主 pre-tool gate；`PIP`＝wrapper 供給 facts。
`deny-overrides`＝forbid_list 永遠贏；`default-deny`＝未分類 ESCALATE；`obligations`＝verdict 綁定義務；`ODD`＝適用條件域；`decision log`＝收據 hash 鏈；`break-glass`＝四例外短效批准（不繞 forbid/硬上限）；`four-eyes`＝獨立 fresh-context guardian；`circuit breaker`＝同族第 2 次 blocking 升級；`severity floor`＝protected classes 不降級；`budget ledger`＝多單位累計帳本（防拆單）；`golden set/replay/shadow`＝`PP-GS-*`＋回放＋shadow_pdp；`semver`＝authority-monotonic；AES 自有 `AMBP/WP/FSAR/claim ceiling/TEST_ENV_ONLY/Native E2E` 保留並可映射。

## 12. 狀態與下一步

本草案 `effective=false`。施工須 r21+ 新授權與 additive CR；工作包見 `UPGRADE_BACKLOG.json`（WP-PP-00..13）。任何 r21 編制/准入、D2–D6 裁決、runtime 變更都不在本研究授權內。
