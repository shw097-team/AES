# r14 Remediation Log — findings → RCA → patch → negative/regression → recheck

狀態：所有 blocking 已修補並重跑；剩餘本質施工義務屬 CR_OPEN，不由 r14 冒充已實作。

## Findings 來源
- r13 advisories：IR-ADV-008（狀態/文件漂移）、IR-ADV-009（negative receipt 過期且無 generator）、IR-ADV-010（destructive synthetic、AC phase/status、source-index scope、final-gate review binding 過弱）。
- 子代理 A（需求/來源）：A-F1 DAG 倒置（E01 依 G07/T205）；A-F2 T01–T38 無需求反向 trace；A-F3 AC phase/status 被丟/verbatim 過度；A-F4 逐 REQ source_refs 過泛；A-F5 建置非單一 orchestrator/created_at 非穩定；A-F6 相對路徑；A-F7/F8 checker 盲點與 receipt 過期。
- 子代理 B（工具/防降級）：B-F1 r10/r12 具名工具缺漏；B-F2 alias/disposition 衝突與 r12 REJECTED 被升格；B-F3 PACK03 舊基線 drift；B-F4 required_by 只取 workstream 第一 REQ；B-F5 40 tools 無 ADR/雙 SSOT/治理失明；B-F6 PACK04 T75 pipe 破表。
- 子代理 C（可行性/治理/Checker）：C1 keyword-only/hardcode checks；C2 v1 AC 泛用模板；C3 final-gate 宣稱範圍大於實作；C4 GOAL/PLAN 宣稱與邊界衝突；C5 source-reverse 自證；C6 destructive 缺指定負例；C7 generator fallback/PENDING 被當 enforced；C8 admission 硬編碼與 review binding；C9 CR checker 過寬；C10 governance hardcode；C11-C14 證據/readback/timestamp 口徑。
- Fresh Reviewer r1：IR-R14-001 P1 bundle PACK04 T75 仍未轉義；IR-R14-002 P1 pre-review HANDOFF/CLOSEOUT 過度宣稱且 checks/remediation-log.md 缺失。

## 修補（r14 → r14b）
1. DAG 施工順序：E01 T138 依 T204(G06)；G07 T205 依 [T204,T148,T149]；G08 T206 依 [T205,T149]；validate_sources_core 語意檢查 + cycle-in-dag 負例。
2. 雙向 trace：r12 T01–T38 建 REQ owner map；validator 要求 trace task 集合 == DAG 208；orphan-trace-row 負例。
3. AC 專屬 predicate + phase/status：24 v1 REQ 各 1 正例/1 負例、REQ-specific planned test node（另 3 audit AC）；acceptance/cases.tsv 保留 r12 177 phase/status，v1 51 標 V1/PLANNED_V1。
4. PACK03 分區 v1 現行契約/組件/宿主 vs r12 lineage；新增 v1-sole-terminal/v1-bounded-loop/v1-caller-auth；invariant contract validator + second-writer/second-terminal/caller-self-auth 負例。
5. 工具 registry：strict token mapping 無 fallback；workstream required_reqs 全量 union；r10/r12 具名 union 補齊（Beads/Ralph/HarnessFlow/EvoAudit/Harness-of-Harness/Symphony/ARIS/RLM/CRAG/Haystack/Dify/Phoenix-OTel/parsers/lib/installer/gh-cli/github-connector/CKRS specialists 等）；alias map 合併 T-* 重複、r12 disposition override；229 canonical unique id/name、8 mandatory、30 ADR、每列 ADR 綁定、0 alias disposition conflict；TOOL-COVERAGE 229 rows 7 欄同步；71 keyword union 驗證。
6. PACK04：build_ambp 對 blueprint/04 escape；`postprocess_bundle.py` 對 compiler 產生之 bundle PACK04 DAG rows escape unescaped pipes 並重算 member sha/content_digest/bundle_digest；run_checks 驗 bundle+blueprint PACK04 各 208 列且每列 3 欄（replace \| 後 pipe count==4），bundle dag.tsv==root dag.tsv。
7. Source reverse：source-index 驗 354 files/8 roots/containment/hash；v1 REQ source_refs 指核心藍圖+前序 research-report，逐路徑存在；core 21 exact path；A/B/C lane 證據保存。
8. Checker 品質：feasibility/single-owner/native-e2e/unattended/internal-conflict/blocker-linkage/governance 由 contracts/DAG/workstreams/registry 計算 + invariant/CR validator；移除 pass/hardcode；governance ratio 用 78 named workstreams 實算。
9. Final gate/review binding：review 必填 schema_version/kind/context/verdict/blocking=[]/bundle_digest_recomputed/content_digest_recomputed/sources_sha256/revision/reviewed_at/subject/axes≥20/evidence/claim_boundary；negative receipt 必 ok 且 script_sha256 對當前 run_checks；任一缺 fail-closed。delivery manifest/SHA/readback 由 verify_delivery.py 另行驗證。
10. Negative generator：保存 scripts/run_checker_negative_tests.py，於最終 run_checks.py 後重跑，4 main cases × without/with valid review 兩 variants 全 reject；receipt 綁 script sha。
11. 狀態/誠實：finalizer 只在 final-gate PASS + fresh ACCEPT + summary all_ok + negative receipt ok 才寫 admitted；pre 階段 HANDOFF/CLOSEOUT 明示 PENDING、delivery 未完成；remediation-log 落盤；ledger/goal-plan-tasks 在最後 checks 後生成；source-index scope note 與相對路徑修正。
12. 交付/安全：deliver_github.py r14 branch、secret scanner 加版本/patterns/receipt digest、readback 不自指變動（remote-readback.json 本地 remote 一致，最終驗證寫 readback-verification.json）；verify_delivery.py fail-closed。

## 仍 OPEN（不阻斷 AMBP admission；真 runtime 施工前置）
- v1 runtime/Release 未實作；所有 `planned:v1/tests/...` 為施工驗收契約，非已執行 PASS。
- TRC structured fields placeholders：229 tools 共 820 PENDING 欄位；verified_receipts=0。
- 242 教程逐源語義 ledger、AIKD 原 ZIP/NRTV、QMD models/ACL、真 host raw、CEE held-out、真入口 install/readback/rollback：CR-V1-06/10/11/12/13/15/20 OPEN。
- Native E2E/unattended 為 blueprint structural 契約（runtime_native_e2e_executed=false；no live resume）；真 E2E 屬施工 DAG G07（E11/E12 完成後）。
- `created_at` 由 Blueprint Compiler 產生，重編會換 bundle_digest；content_digest/members 穩定；in-subject 重建後必須 fresh review。
