# T05 baseline / gap register（Main 代為完成）

原 baseline-review subagent 已做 committed 與 loop1 artifact hashes / runtime probes，但在提供摘要前停滯；Main 以已落盤證據與前兩輪 RCA 完成本 register。此檔不是把 WIP 當完成，而是界定新 SESSION 應關閉的全部 gap。

## 基準與漂移

- 本輪 additive candidate 的 pinned construction baseline：AES `6d38d96`、CKRS `7104d26`（v0.7.0）、PA `6333584`（Compiler 0.5.0/FDE 0.4.0）；r14 bundle `3bfb…`。
- 研究期間另一 active session 已提交 child loop1：CKRS `426ca61`／tag `v0.7.0-loop1-20261224`；PA `e8c2fa3`／tags `0.5.0-loop1-20261224`、`0.4.0-loop1-20261224`，並持續有 AES dirty WIP。
- 這些 live 變更只能列 potential overlap；未經 plan 的 T209 clean-branch preflight、replay、fresh tests 與 receipt，不得算 accepted。證據見 `lanes/ambp-spec/evidence/baseline-wip-snapshot.json`、`lanes/baseline-review/evidence/*`、`lanes/validation-harness/raw/preflight-baseline.json`。

## Gap counts

- 18 gaps：P0=10、P1=7、P2=1。
- 全部 mapped 到 `REQ-AES-131..146` / `T209..225` / `AC-AES-229..276` / harness `R-01..R-25`。
- 主要 P0：PA runtime packaging（G-01）、resolver stale cache（G-02）、CKRS/PA production consumer（G-03/04）、binding fail-open（G-08）、installed-only E2E（G-09）、package identity（G-10）、remote provenance（G-11）、anti-regression（G-13）、release gate substance（G-15）、WIP baseline hygiene（G-16）。
- 未解治理：AMBP wide write_scope（G-05）、CR closure citations（G-06）、root/r14 mirror（G-07）、CEE/JIT/prefab boundary（G-14）、legacy isolation test（G-17）、receipt EOL（G-18）。

## 判定

最新 state 是「S1 code location 修正 + 進行中的 loop1 補做」，不是已完成 remediation。完整修復必須以 additive r15 clean branch 重新套用波次，所有 dirty WIP 零信用；最後以 harness baseline RED → post GREEN 與負向 mutants 全 FAIL 驗收。
