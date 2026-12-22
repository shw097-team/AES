# AES v0.1.0 → v0.2.0 候選升級研究報告（AMBP 2026.12.19-r2）

## Summary

本輪研究以 CKRS 0.6.1 Native Orchestration Gate（`research-bootstrap`、`host-activation-probe`、2 條原生唯讀子代理 lane、`host-receipt-verify --local-test-env-only`）進行，目標是為 AES v0.1.0 升級到 v0.2.0 候選提供 AMBP r2 的可執行增量與反證。核心結論：v0.1.0 是稱職的驗證器骨架，但 activation gate 未接入 CLI/RoundGuard、無單一 active Goal/Plan registry、effect API mission_id 可省略、CEE holdout/digest 完整性不足、manifest/bundle/bridge/CLI 有多個 fail-open 邊界。v0.2.0 以「最小接縫硬化」補齊：新增 `activation validate`/`lanes validate`、RoundGuard `activations` 表（mission_id PK）與 begin/effect 消費、全 effect mission scope、CEE digest/holdout/lock/normalization/synthetic claim_scope、manifest `excluded` 與結構檢查、bundle 必要成員/unique、CKRS bridge dict/containment、argparse JSON error。所有證據僅為 local structural（`host_authenticity_verified=false`）；`1+1>2`、品質/成本優勢、native Plan E2E、正式 release、PA-ASES `PRODUCT_HOLD`/J5、CKRS/AES license 全部維持 `NOT_PROVEN`/`LIMITED`/`PENDING`。

## Findings

1. **Activation 只存在函式與單測**：HEAD `src/aes/cli.py:41-163` 無 activation/execute 命令，`orchestration.py:352-416` 的 `validate_activation` 未被任何 runtime 呼叫；`round_guard.py:34-73` 無 activations 表。v0.2.0 需要 CLI+SQLite+begin/effect 強制消費（見 `lanes/lane-1-evidence.md:1`）。
2. **單一 active Goal/Plan 缺失**：`validate_plan` 容許 DRAFT/ACTIVE/SUPERSEDED，activation 不要求 ACTIVE，且無 registry/CAS 防第二 active plan（`lanes/lane-1-evidence.md:1`）。v0.2.0 以 `activations` 表 mission_id PK + 衝突拒 `ACTIVATION_CONFLICT` + replay 冪等。
3. **HostCapabilityReceipt/CKRS binding 驗證不完整**：HEAD 只驗 host receipt kind/status，CKRS binding 只驗 kind（`lanes/lane-1-evidence.md:1`）；v0.2.0 驗 ok/missing/旗標/plan_mode/host_authenticity_verified 與 parent goal/plan digest/checks/scope。
4. **Effect 操作可繞過 mission 隔離**：`round_guard.py:202-207,238-287` 的 `_effect` 只在 mission_id 非 None 時比對，CLI 亦未強制（`lanes/lane-1-evidence.md:1`）。v0.2.0 全部 effect API/CLI 必填 mission_id。
5. **CEE 完整性缺陷**：`cee.py:231-253` 載入不重算 prereg digest；`cee.py:298-332,415-426` open 不重雜湊、record/evaluate 不要求 holdout；無跨呼叫鎖；confidence/alpha、pair_id、負 cost、synthetic claim_scope 問題（`lanes/lane-1-evidence.md:1`）。v0.2.0 全部修正。
6. **Manifest/Bundle/Bridge/CLI 邊界**：manifest basename 排除、out 自身未排除、verify 無結構檢查（`lanes/lane-1-evidence.md:1`）；bundle 未要求必要 5 成員/unique/role；ckrs_bridge 可回非物件 JSON、未擋 drive/traversal；argparse 錯誤非 JSON（`lanes/lane-1-evidence.md:1`）。
7. **Profile/scope/probe/lanes 硬化**：load_profile 僅驗部分欄位；scope 可被 `src/../core`、絕對、重複斜線繞過；probe substring 誤判；lanes 未驗 multi-lane worktree（`lanes/lane-1-evidence.md:1`）。
8. **工具鏈重用**：PA-ASES_PRIVATE runtime 的 `python -m pa_ases compile` 可唯讀重編 `AMBP/sources.json` → `AMBP/bundle`（4 PACK + dag.tsv + discovery.json + bundle.json），本輪 r2 bundle digest `839ddd3b667cc833c3e2765680d35beb7728b2b6a6c06a8745ee28cba8ec5a91`（`test_manifest_bundle.py` 驗證）。

## Evidence

| 來源 | Locator | 內容 |
|---|---|---|
| CKRS gate probe | `host-activation-probe.json:1` | goal/spawn/send/wait/close 可用、plan_available=false、portable fallback |
| Research brief | `brief.json:1` | adaptive/deep、dims counterevidence/tradeoffs/evidence/limitations |
| Lane 1 報告 | `lanes/lane-1-evidence.md:1` | 20 條 claim＋AES/PA/CKRS locators（Aquinas，唯讀） |
| Lane 2 報告 | `lanes/lane-2-counterevidence.md:1` | 17 條反證/風險/相容性（Darwin，唯讀） |
| Lexical ledgers | `searches/q01/query-ledger.json:1`、`searches/q02/query-ledger.json:1`、`searches/q03/query-ledger.json:1` | ACTIVATION_REQUIRED 57 hits／holdout 339／ACTIVATION_CONFLICT 30（精確字串，非語意） |
| Gate activation | `host-receipt-verify-activation.json:1`、`host-activation.json:1` | `STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`、gate ACTIVE |

## Counterevidence & Tradeoffs

- **Holdout 時序（採納反證）**：lane 2 指出若要求 `record_trial` 前 holdout 已 open，等於提前開封、破壞盲測；v0.2.0 因此調整為「`record_trial` 前需 sealed（重雜湊可讀）；`evaluate` 前需 `open_holdout` 且 open/evaluate 均重雜湊」。此偏離前輪報告字面「record 前必須已開封」，但更符合 holdout 原始意圖（`lanes/lane-2-counterevidence.md:1`）。
- **M0/M1 例外**：profile 保留 M0 native direct 與 M1 thin single-lane；M2–M4 需 2–4 read-only lanes + worktree。未將「每次啟用皆多子代理」絕對化為 M0/M1，避免破壞原設計按需路由（`lanes/lane-2-counterevidence.md:1,17`）。
- **Schema 不一致（採納）**：舊 schema HostCapabilityReceipt 要求 `requirements` 但 probe 輸出 `required_tool_groups`；ActivationReceipt 把 goal/plan digest 設為必填 sha256 但 M0/M1 可為 null。r2 同步更新 schema（`required_tool_groups`、nullable digests、lane_matrix_digest、ok/status）避免自拒合法 receipt。
- **Bundle 不可硬性「恰 6 成員」**：PA-ASES revise 可追加 `revision.json`。r2 要求必要 5 成員（4 PACK + dag.tsv）+ unique + role + 安全路徑，允許已驗證 optional revision.json（`lanes/lane-2-counterevidence.md:1`）。
- **Plugin 身分軸**：PA-ASES_PRIVATE runtime 自報 `pa-ases 0.1.0`，profile 宣告 Blueprint Compiler `0.3.4` 是不同版本軸；本輪只證「唯讀 runtime 可編譯並驗 bundle」，不宣稱已取得 0.3.4 live attestation（`lanes/lane-2-counterevidence.md:1`）。
- **外部 HOLD**：PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license、AES LICENSE、remote CI required check、真 CEE 預算與效果皆非程式可解，維持 HOLD（`lanes/lane-2-counterevidence.md:1`）。

## Limitations

1. 本 run 的 gate 為 `--local-test-env-only`：`STRUCTURAL_ONLY_LOCAL_TEST`、`host_authenticity_verified=false`；receipt 為 unsigned 本地事件結構，不是 host attestation。
2. 2 條 lane 為唯讀子代理分析；引用 AES HEAD 1d96b51 行號，但取證期間 Main 正在同一 worktree 實作 v0.2.0（dirty），lane 不以 mutable worktree 作已驗證據；最終驗證以真跑 pytest/E2E 為準。
3. lexical search 為精確字串比對（57/339/30 hits），非語意理解，亦未對外部網路重新查證。
4. 真 CEE 未執行；`1+1>2`、品質/成本優勢維持 NOT_PROVEN；native Plan E2E 因 plan_available=false 僅 portable fallback LIMITED。
5. 單機 SQLite 非 production fencing/受信時鐘；activations 僅單一 active + 衝突拒（尚無 supersede history/CAS 版本鏈）；symlink 測試在無權限主機為 skip 具名。

## Method & ledgers（附錄）

- 流程：CKRS 0.6.1 host-activation-probe → research-bootstrap → 2 原生唯讀子代理（Aquinas `01a28db2-51e4-79c2-a3a0-d465b8218220`、Darwin `01a28db2-5234-79b2-aaaa-2adb0ea559dc`）→ host-receipt-verify activation → 3 lexical search → JIT O0–O8 → host-receipt-verify completion → research-closeout。
- 主要檔案：`brief.json:1`、`goal-card.json:1`、`execplan.json:1`、`lane-1.md:1`、`lane-2.md:1`、`lanes/lane-1-evidence.md:1`、`lanes/lane-2-counterevidence.md:1`、`host-receipt-activation.json:1`、`host-receipt-completion.json:1`、`host-receipt-verify-activation.json:1`、`registry.json:1`、`scope.json:1`、`host-activation-probe.json:1`、`host-tools.json:1`、`jit-state.json:1`、`research-report.md:1`。
- 檢索帳本：`searches/q01/query-ledger.json:1`、`searches/q01/roots-snapshot.json:1`、`searches/q02/query-ledger.json:1`、`searches/q02/roots-snapshot.json:1`、`searches/q03/query-ledger.json:1`、`searches/q03/roots-snapshot.json:1`。
- 本 run 檔案清單（產生報告時 26 檔）：`bootstrap-receipt.json`、`brief.json`、`execplan.json`、`goal-card.json`、`host-activation-probe.json`、`host-activation.json`、`host-capabilities.json`、`host-receipt-activation.json`、`host-receipt-completion.json`、`host-receipt-verify-activation.json`、`host-tools.json`、`jit-state.json`、`lane-1.md`、`lane-2.md`、`lanes/lane-1-evidence.md`、`lanes/lane-2-counterevidence.md`、`registry.json`、`research-gate.json`、`scope.json`、`searches/q01/query-ledger.json`、`searches/q01/roots-snapshot.json`、`searches/q02/query-ledger.json`、`searches/q02/roots-snapshot.json`、`searches/q03/query-ledger.json`、`searches/q03/roots-snapshot.json`、`tool-budget.json`
