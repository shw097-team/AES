# PACK03 · 架構、契約與宿主（CKRS-V041-OUTCOME-JIT）

## 組件

- **brief runtime**：產出 OutcomeContract、預設 adaptive、保留 quick/standard/exhaustive 相容。
- **jit runtime**：管理 O0–O8 動態 DAG、gap-triggered 再讀、預算與 canonical report 狀態。
- **evidence verify module**：四軸證據、triggers、vacuous challenge 拒收與來源分母修正。
- **knowledge-search module**：summary-first、lazy drilldown、短 stdout receipt、ledger 重算。
- **delivery manifest module**：相對路徑 manifest 自動產生、hash 與漂移/漏列/越界驗證。
- **research/knowledge-search Skills**：精簡常駐指南與可執行 CLI 範例，降低上下文負荷。
- **test suite**：T1–T11、舊回歸與真入口實跑。
- **PA-ASES FDE seam**：AMBP compile/import/checkpoint/assure/deliver 候選證據；不改 CKRS runtime 依賴。

## 契約

- `OutcomeContractV1`：brief 預設 adaptive；adaptive/quick/standard/exhaustive 皆有 requested_dimensions、minimum_depth、evidence_policy、budget_profile、lazy_artifacts、canonical_report、dag_nodes；未知欄位 fail-closed。
- `DynamicResearchDAGV1`：state.json 追蹤節點/狀態/依賴/trigger；O4 缺口可建立 O1b/O3b 再讀；未觸發節點不強制執行；Main 單一 writer。
- `BudgetProfileV1`：default_ratio wall 1.5/token 2.0；recommended token allocation core 0.60/evidence 0.15/verify 0.10/governance 0.10；soft caps 不冒充硬體計量。
- `EvidenceAxesV2`：四軸分開，semantic_alignment 無實查即 NOT_PERFORMED；challenge 無 trigger 即 NOT_TRIGGERED；RESISTED 需 tested_candidates>0 且非 vacuous；same-origin collapse 正確計數。
- `SearchLazyLedgerV2`：summary-only 不寫 findings-full；drilldown 才寫；query summary 由全部 ledger 重算；--out stdout 僅短 receipt。
- `DeliveryManifestV2`：由 run 目錄自動建立相對 manifest；驗 SHA、缺檔、未列、重複與路徑越界；搬移後仍可驗；禁止絕對/../舊路徑。
- `SlimSkillAndIdentity`：常駐 Skill 精簡；標準/安全深度指向 reference；version 回 plugin_tree_sha256 而非以 cache 路徑為 identity。
- `FairABV1`：兩臂只差指定掛載前綴與同一任務句；隔離 cwd/CODEX_HOME/plugin mount；凍結 protocol/rubric 後實跑；盲評與 telemetry 保存。

## 宿主角色

- Codex native host：Native Goal/Plan/subagent、隔離 rollouts 與 A/B 實跑（VERIFIED）
- CKRS Python runtime：CLI、pytest、jit state、manifest 與 evidence 模組（VERIFIED）
- PA-ASES private CLI：Blueprint Compiler/FDE Stack 的 compile/import/assure/deliver（VERIFIED）
- GitHub authorized repo：候選分支與證據推送（UNVERIFIED_UNTIL_PUSH_READBACK）
