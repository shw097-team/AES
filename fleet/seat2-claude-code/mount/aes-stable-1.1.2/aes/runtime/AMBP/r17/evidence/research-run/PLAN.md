# PLAN — AMBP r16 升級施工 LOOP

## 目標

把 r14 的 130/208/228 + r15 remediation 的 16/17/48 + 本 RCA 的 10 條原意保真義務，整合成新的 r16 construction baseline：

- 預期最終：**156 REQ／235 DAG／306 AC**；舊 89 workstream rows、229 tools、30 ADR 保留；CR register 保留 20 個歷史 closed CR + 新增 r16 CR rows。
- 新增 `AMBP/r16/` 完整目錄；不改 `AMBP/r14/`；現行 runtime 仍以 r14 為 installed/current，r16 是下一個 construction baseline，不宣稱已實作或已升格 runtime。
- 全部新 AC 為 `PLANNED_FOR_CONSTRUCTION`，其 planned test path 可尚不存在；不得假造 PASS receipt。

## JIT + HARNESS + LOOP + 動態 DAG

| Task | Depends | Owner | Write scope | 目的 |
|---|---|---|---|---|
| T01 | — | Main | `research/aes-ambp-r16-upgrade-2026-12-24/` | 固定 clean worktree、r14/r15/RCA 基線、Owner intent 原文證據、PLAN/TASKS/DAG |
| T02 | T01 | intent-lane | `lanes/intent/` | 抽取前次 remediation 與本次 Owner 原始訊息；建 hash/locator/redaction provenance |
| T03 | T01 | design-lane | `lanes/design/` | r16 additive REQ/task/AC 設計；merge r15 candidate + 10 RCA REQs；防止 scope/ID 衝突 |
| T04 | T02,T03 | Main | `workstreams/r16ws/AES/AMBP/r16/` | 生成完整 r16 AMBP package、bundle、governance、scope/oracle、docs |
| T05 | T04 | audit-lane + Main | `research/.../evidence/` | 自檢 harness：baseline RED、r16 positive GREEN、negative mutants、13+ audits、intent fidelity |
| T06 | T05 | reviewer-lane | `lanes/reviewer/` | fresh independent adversarial review；blocking → repair loop → round2 |
| T07 | T06 | Main | clean worktree git commit + remote refs | secret scan、commit、credential-safe push、actual readback |
| T08 | T07 | Main | `research/.../{final,CLOSEOUT,HANDOFF,SESSION-STATUS,manifest}` | final manifest、remote readback copy、closeout、handoff |

## 品質閘

1. **G1 原意閘：** R16 Owner anchors 必須有原始 rollout file locator、timestamp、redacted-text sha、raw-text sha、session id；不得把模型 prompt 標 owner。
2. **G2 全量閘：** r14 130 全文不變；新 IDs additive；156/235/306 counts 一致；DAG 無 cycle/未知依賴；所有 REQ↔task↔AC↔workstream 無孤兒。
3. **G3 邊界閘：** 所有 r16 新 task write_scope 有一個 owner；child canonical 在 child repo；AES adapter 不得偷渡實作；r14 files/bytes 不改。
4. **G4 狀態誠實閘：** r14 AC 可保留既有 `PASS_TESTED`；r16 新 AC 只能是 `PLANNED_FOR_CONSTRUCTION`；不得把 planned 當 executed。
5. **G5 自檢閘：** compiler_v1.validate_bundle_v1 exact 6 payload PASS；r16 specific self-check全 PASS；negative mutations（少檔、digest、缺 REQ、scope overlap、fake pass status、fake owner turn）全部 fail。
6. **G6 Review 閘：** 獨立 reviewer ACCEPT、0 blocking；blocking 未清不得 push/close。
7. **G7 Push 閘：** secret scan 0、remote precheck 不衝突、push 成功、ls-remote/commit/tree readback 一致；不得 force push。

## 停止條件

- Clean worktree 被污染或 r14 任何 tracked file 被改 → STOP。
- PA compiler/bundle validate 失敗且不能在不改 baseline 下修 → STOP。
- Fresh review blocking → 只修正 r16／harness；若需改產品 runtime 或 r14 history → STOP/HOLD，不由本研究擅自越界。
- Push 認證失敗／remote conflict → 保留本地 commit 與 readback HOLD，不偽稱已推送。
