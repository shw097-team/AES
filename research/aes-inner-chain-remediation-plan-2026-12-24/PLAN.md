# PLAN — 可執行修復方案

## 原則

- Main 唯一 canonical writer；四 research lanes 只讀產品、各寫自己的 lane。
- JIT + HARNESS + LOOP + dynamic DAG。
- 規格以 additive CR 表達；不篡改 r14 歷史，不能以「document only」或「PLAN」冒充施工。
- 把「最新 committed 狀態」與「工作區 active WIP」分開；preflight 必須要求 clean tree 或另開 worktree/commit。

## 動態 DAG

| Task | 依賴 | Owner | 工作 |
|---|---|---|---|
| T01 | — | Main | 固定 committed baseline、AMBP r14 inventories、current WIP boundary |
| T02 | T01 | ambp-spec | 設計 REQ-AES-131..、ownership/write-scope、DAG tasks、CR/Owner auth、r15 source/traceability；必要時與 Main 編譯 candidate bundle |
| T03 | T01 | implementation-blueprint | 逐 repo/file-level 修復設計：PA runtime packaging、resolver/cache、CKRS/PA CLI、binding/doctor、docs/tests、remote/rollback |
| T04 | T01 | validation-harness | 設計 exact-set Oracle、preflight/post-check harness、negative controls、acceptance command/raw 規則 |
| T05 | T01 | baseline-review | 最新 committed AMBP/程式與 active WIP 差距對照；列出未在前輪 RCA 的新 gap/衝突，確保方案覆蓋全部 |
| T06 | T02..T05 | Main | 整合：候選 AMBP r15 編譯/驗證、gap→REQ→task→AC/Oracle matrix、runbook、new-session prompt |
| T07 | T06 | reviewer | fresh adversarial review：可執行性、完整性、scope、Oracle、rollback、無再次吸收漏洞 |
| T08 | T07 | Main | Harness self-test、JSON/secret/manifest、GitHub push、remote readback |

## Dynamic gates

- G1 若最新 WIP 已覆蓋某 gap，方案仍需 fail-closed acceptance，且不得把 WIP 當 committed。
- G2 若 Blueprint Compiler 對 sources schema 有額外要求，Main 必須以實際 CLI 驗證而非手寫宣稱。
- G3 若某些 gap 需 Owner 決策（CEE/JIT/prefab owner、runtime packaging 路線），方案必須把決策預設與可接受分支明文列出，不留模糊 HOLD。
- G4 若新需求與既有 r14 130 REQ 衝突，以 additive supersede/clarify 命名保留歷史 trace。

## 驗證

- Candidate bundle：compiler parse/validate、6 members sha、bundle/content digest、四 PACK/dag/discovery。
- Solution harness：對 committed baseline 必須報 FAIL（red），對 synthetic fixed fixture 必須 PASS（green），negative mutants 必 FAIL。
- JSON parse、secret scan、manifest、remote readback。
