# RCA｜由症狀到機制，再到可施工的不變量

> 完整逐欄矩陣：`deliverables/RCA_MATRIX.json`。原始證據：`lanes/L2-codebase/source_map.json`、`lanes/L3-audit-recheck/claim_audit.json`、`lanes/L1-session/metrics.json`、`lanes/L4-external/sources.json`。

## 一句話根因

**AES 的宣稱原則是對的，但驗證成本被綁在「整棵 subject」而不是「受影響的證據單元」；同時 acceptance oracle 比 requirement 窄，於是『機制已施工』可與『結果未發生』同時 PASS。**

## 主要因果鏈

### RC-01/02/03：為何改一行仍全價，且 PASS 遮蔽缺口

1. 政策要求任何 subject byte 變更 → fresh FSAR/full-scope/anchor/manifest/secret scan（`AES/AGENTS.md:25`）。
2. `full_scope_gate.py:151-195` 對 87 case 沒有 skip 分支；subject digest 覆蓋全 tracked tree。
3. `plan_registry._invalidated_tasks` 的 BFS 只作用 task definition/dependency 與 task_results，不接 file→test/oracle。
4. `manifest-build` 與 `secret_scan` 也全樹；沒有 content-addressed cache。
5. 更關鍵：REQ-AES-116 的 AC 只測 plan 任務級 invalidation；REQ-AES-121 的 overhead 是 `(REQ+CR)/workstreams` 比率；release gate 不直接驗 r20 full-scope；CI 因 `testpaths=["tests"]` 只收 300/557。
6. **結果**：局部缺口可在 `PASS_TESTED` 下存活；真正的成本与 enforcement 都未被 acceptance 量測。

**對策**：`AES_EVIDENCE_GRAPH_V1` + content-addressed receipt + shadow tiered gate + periodic full backstop；把「漏抓=0」放在 cache hit 之前。

### RC-04：為何七輪以上打地鼠

1. 驗證器面對自然語言/格式的開放寫法，靠規則黑名單逐例修。
2. FSAR blocking 只是陣列真值；`validate_fsar_findings` 存在但沒有生產 caller；沒有 family ID/breaker/severity policy/property campaign。
3. `round_guard` 只限每 mission 總輪數；同族問題每輪可換一個 ID 重現。
4. L1 快照：雙 AMBP thread 至 20:33 已有 R1–R20 blocking/reject 通知線索，R21 才啟動未判；這證明輪次成本，但不單獨證明比例歸因。

**對策**：封閉 schema、family 第 2 次 blocking 即 escalate、protected severity floor、curated property/fuzz→deterministic regression。

### RC-05/06：為何治理掛載≠執行、宣稱跑在證據前

1. `research_adapter` 只呼叫 CKRS `brief`/`jit-init`，AES 不呼叫 `jit-advance`。
2. orchestrate 16 子命令全需手動 `--state`；record-result 可收純 JSON；CKRS 的 DONE 也不強制 artifact。
3. `RELEASED_*` 是人工/常數/模板；只有 `FULL_SCOPE_ACCEPTED` 由 finalize 寫。
4. register 37 筆可手動對齊，但沒有 gate 讀取，status 也沒有逐筆證據欄。
5. **結果**：事後 FSAR 可抓到，但不是事前不變量。

**對策**：單一 loop step wrapper（現有 CLI，不新 runtime）；DONE 綁 artifact hash+verifier PASS；gate-emitted claim receipt；registry ID set + disposition proof。

### RC-07/08/09/10/11：範圍、上下文、入口、鏈路與價值

- **Range**：closeout 後 installer/uninstall/cleanup 等 operational follow-up 沒有 fence，會拉長 thread；但其中 CKRS 版本不一致確是真缺陷，不能把全部後續都當浪費。
- **Context**：子代理帶全 context、長回傳、CLI 缺 help/example；但 cached tokens 99%+ 不自動等於浪費，需量 repeated read / bytes moved / turns。
- **Entry**：r17 README/CLOSEOUT/HANDOFF 與 r20/active loop 並存；root 被並行 writer 改動；所以任何 archive cutover 必須 active-writer lock + copy/hash/redirect。
- **Link**：host 檢查 codex 執行檔、cache path 硬寫 `~/.codex`；model catalog 說法矛盾且無 A/B；治理命令 friction 高。
- **Value**：loop_audit 的 EDL 可 `ok` 而 cost/tokens `NOT_MEASURED`；無私有 eval、pass^k、false-completion。

## 與原鑑定不同、必須採用的更正

1. 14:58:35→19:45:06 是 **+564 calls**（1,202→1,766；到 20:05 最後 +53，總 1,819）；不是 +346。
2. r20 subject 是 **911 files**，不是 910。
3. r19 round1 findings **55 / register 47 / 8 missing**，後補 62；不是 53/47/9。
4. 「任何改動都自動強制全量」不成立：是 **政策/Handoff**，CI/release gate 未自動串起。
5. 「舊缺陷從未複測」不成立：多個測試已存在；缺的是**逐缺陷專屬 receipt 與三地矩陣**。
6. 「372 ZIP 全部內容定址去重」**不可做**：含 66 個 tracked ZIP/pins；只可清非 tracked/可重生副本。
7. 模型 catalog `parallel=False/text-only` 與 L3 所讀 wired catalog 相反；這項以 **UNKNOWN/需重收** 處理，不可當已證。
8. `validate_r20_negative.py` 才覆寫封存；`validate_r20.py` 預設 stdout，修補範圍要精準。
9. 「收斂結果尚未發生」不能只因量測缺席就判 VERIFIED；應說 **未證明**，並用 convergence receipt 補量。

## 外部三角驗證

- **支持**：affected/hash cache、adaptive/tiered review、outcome-predicate closure、closed schema、dynamic model routing、context slicing、attestation 均有 2026-12 窗口內資料。
- **反駁天真版**：Tuist 12-19 的歷史式選測曾省 96% 時間但漏 55% 失敗；LLM-generated test-fail 多不可靠；同一模型重試相關錯誤；固定 artifact attestation 管不到解析後 skill/工具指令面。
- **無直接新證據**：flaky quarantine 直接流程、failure-family circuit breaker 直接軟體研究、DORA/Google Testing 12 月新文、精確 `--help` 自解釋格式 → 標 `NO_MATCH_AFTER_CUTOFF`／本地設計假設，不假借外部背書。

