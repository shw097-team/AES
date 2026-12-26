# ROADMAP｜先補強制力與量測，再啟用分級與複用

> 本順序是對原鑑定 P0–P3 的修正版。所有項目是 **提案**，不是執行授權。  
> 基準：AES 1.1.2 / AMBP r20 / HEAD `037a561`；不覆寫 r20 及以前證據。

## 執行原則

- **先安全、再省時**：任何會跳過驗證的開關都最後才開；之前先 shadow 並證明不漏。
- **不先搬頂層**：active writer 存在時只新增 `CURRENT` pointer，不移動 `GOAL/PLAN/TASKS` 或 r21 暫存檔。
- **不改歷史 ZIP/manifest**：新能力以 additive r21+ receipt/type 落地；r20 validator/hash 續綠。
- **不以 functional 綠燈代替 operational 成功**：每一波有 paired baseline 指標與退出門檻。

## G0 — Freeze／正確性地基（無行為放寬）

| 工作包 | 內容 | 退出條件 |
|---|---|---|
| WP-00A | generated `CURRENT.json`；freeze list + active-writer lock；archive cutover 草案 | 新 session 1 hop 找到現行 release；移動清單 0 active/tracked 引用 |
| WP-00C | 在**新 additive r21+ 路徑**加唯讀 wrapper/新 validator（`--out`/temp、移除 volatile detail）；`AMBP/r20/**` 一個 byte 都不改 | pre/post r20 tree digest 與 `validate_r20.py` 仍 PASS；sealed tree/hash 不變；兩次 payload digest 相同 |
| WP-00D | CI 真跑 `v1/tests tests` 557 收集；release gate 對 current full-scope/FSAR/anchor 有 fail-closed 檢查 | CI 含 v1/tests 257；「subject 改了但未重驗」negative ⇒ DENY |
| WP-00B | convergence receipt（wall/phase/tier/blocking family/cached/tool/calls/evidence bytes） | 能從 rollout + gate log 重算；未量欄位為 null |
| WP-05A | 三地/多 profile 同一驗證矩陣；先驗 VM 可連線與 rollback | 矩陣每格有 receipt 或 `NOT_VERIFIED`；VM 不以 MEMORY 當證據 |

G0 的唯讀分析不需 Owner 批准；任何寫入 AES repo 的 additive validator/CI/runtime/gate 修改（含 WP-00C/00D）都由 Owner 開 additive revision/grant。**在 G0 前，不可宣稱全量重驗已被自動強制。**

## G1 — Evidence Graph 與 shadow（只量，不跳）

1. WP-01A：生成 source/fixture/contract/tool/policy → oracle/test 圖；unknown 節點明示。
2. WP-01B：content-addressed receipt cache；raw 為權威、semantic 僅非權威索引；key 納入 oracle/test/assertion/fixture/helper/scope/toolchain/runner/platform/Python/dependency/env closure；cache 可清除。
3. WP-01E1：凍結 20–50 個歷史/負向 replay corpus（可與 1/2 並行）。
4. WP-01C：router **shadow only**，照跑全量，同時輸出 proposed subset/exclusions；LIGHT 仍必跑 fresh FSAR。
5. WP-01E2：以 replay corpus 校準 shadow full vs subset；達標才准升級 GATE-G1：
   - high-severity false negative = **0**；
   - shadow 至少 30 samples 或 2 release cycles；
   - 所有歷史高風險洞 replay 100%；
   - unknown/dynamic input 0 次被跳過；
   - Owner 明確授予 feature flag。

> 外部證據（Tuist 2026-12-19）顯示歷史式選測曾省 96% 回饋時間但漏 55% 失敗；所以 G1 的主要 KPI 不是 cache hit，而是 **漏抓=0 與 explainability**。

## G2 — 打地鼠四件套

1. WP-02A 封閉 schema/typed validator generation；禁止 unknown field。
2. WP-02B family breaker：同族第 2 次 blocking → RCA + strategy change，禁止同實例第三補。
3. WP-02C severity 白名單：protected classes 永久 blocking；只有純風格可低於 floor。
4. WP-02D bounded property/fuzz + 最小重現 curation → deterministic regression。

退出：negative/property suite 全綠；同族第 2 次自動升級；protected downgrade 全部被拒；LLM 生成 test-fail 未獨立重現不會 blocking。

## G3 — Claims、Registry 與 Chore Fence

1. WP-03B：gate-emitted `CLAIM_RECEIPT_V1`；文件只引用 digest；不改 tracked 文件避免自參照。
2. WP-03C：ID set + disposition proof 對帳；count 不代替集合。
3. WP-03A：change classes + closeout 後 operational follow-up fence；非 shipped 雜務不升版。

退出：unbacked/mismatched claim fail；missing/duplicate/無處置 finding fail；closeout 後 install/readback/cleanup 不產生新版本號；真缺陷另開 CR。

## G4 — 五鏈優化（先實測）

- **模型**：WP-04A 重收 catalog、fixed-corpus A/B；quality/false-completion 先於速度；router fallback 保留。
- **工具**：WP-04B self-explaining CLI、examples smoke、error catalog。
- **證據**：WP-04C 選定 U1 或 local-bridge；AES 實際消費 CKRS knowledge ledger；body 單存。
- **上下文**：WP-04D lane slice + compact return；同時量 fidelity，不接受只降 token 而品質下降。
- **治理**：WP-04E 單一 loop step wrapper（現有 CLI 擴充，非新 runtime/scheduler）；artifact hash + verifier PASS 才可 DONE。

## G5 — 價值證據與宿主

- WP-06A：20–50 私有真實失敗任務，量 pass^k、false-completion、critical mutant kill、wall/turns；CEE 維持 `DESCRIPTIVE_ONLY`，不作相對優勢 release gate。
- WP-05B：HostAdapter 契約；在沒有 `codex` PATH 的乾淨環境做 conformance；在此之前不宣稱 pure Hermes 可跑。
- WP-07A：安全衛生索引；只可清理非 tracked/可重生副本；**拒絕**對 66 個 tracked ZIP/history 去重改寫。

## 主要 KPI 與禁止指標

| 類別 | 指標 | 說明 |
|---|---|---|
| 安全 | high-severity replay recall、false-completion、protected downgrade attempts | 首要門檻；不能為省時交換 |
| 正確性 | affected shadow false-negative by severity、cache false-hit | 0 是高嚴重度門檻 |
| 收斂 | re-seal p50/p95 minutes、zero-change re-seal 次數、post-closeout calls、unplanned version bumps | 對 r20/本次 baseline 比較 |
| 證據 | deterministic reuse ratio、invalidated receipts、manifest leaves rehashed、evidence duplication | cache hit 不是唯一成功指標 |
| 治理 | governance execution rate、third-patch attempts blocked、family repeat rate、manual commands/step | 分開 declared vs executed |
| 上下文 | per-call cached re-read、lane input/return bytes、tool-error turns、CLI archaeology turns | 必須 paired with quality/fidelity |

## 停止／回退條件

- 任一 high-severity mutated/historical case 被 shadow/cache 判 PASS → 立即停用該 tier/cache，開 RCA。
- 任一 subject 變更後 FSAR 未 fresh、claim 仍被接受 → fail-closed，不發 release。
- cache 無法證明 key 完整性或含未知 dynamic input → 清 cache、全量重跑。
- active writer lock 存在 → 禁止 root 移動/archive cutover。
- A/B 的正確性/false-completion 回退 → 回到現行模型路徑。
- 同一 finding family 第 2 次 blocking → 不再逐例 patch，停止直到 RCA/策略變更。

## JIT 三要素增補工作包 → G0–G4 映射

| WP | 要素 | G 映射 | 與既有工作的關係 |
|---|---|---|---|
| **WP-JH-01** | Dynamic Harness：`RuntimePolicyEnvelopeV1` + 宿主 pre-tool PEP + effective surface/action scope/衰減委派/egress | **G0** 量測、**G2** 封閉契約、**G4** 五鏈治理 | 依賴 WP-00B、WP-02A；接到既有 `orchestrate`/grant/loop step，不建新 runtime |
| **WP-JF-01** | Runtime Feedback Loop：`RuntimeFeedbackEnvelopeV1` + deterministic receipt-first + `RepairTicketV1`/`ConstraintSpecV1` + regression ratchet | **G0** baseline、**G1** shadow/回放、**G2** curation/property、**G4** loop step/證據鏈 | 依賴 WP-00B、WP-02A、WP-02D；接 `record_result`/`verify_accept`/CKRS `jit-advance` |
| **WP-JS-01** | Stopping Rules：開跑前封存 `AES_LOOP_POLICY_V1` + `AES_STOP_DECISION_V1` + 原子預算/Family/UNKNOWN/escalation/degrade | **G0** telemetry、**G2** family/severity、**G3** claim/scope、**G4** loop step | 依賴 WP-00B、WP-02B；重用 RoundGuard/effects_v2/CKRS/PA budget |

**交付邊界**：這三項只納入 G0–G4 規劃，不新增 runtime/scheduler/daemon/registry；研究交付後即停，不自動展開施工。任何實作需 Owner 新 grant。詳細高信心裁決、外部交叉與負向驗收見 `deliverables/JIT_CONVERGENCE_ADDENDUM.md`。

