# TASKS — AMBP r16

- [x] T01 固定 clean worktree、r14/r15/RCA baseline、Owner 證據、PLAN/TASKS/DAG
- [x] T02 Owner 原意來源抽取 + hash/locator/redaction provenance（intent-lane；9/9 anchors）
- [x] T03 r16 additive 設計：16 r15 + 10 RCA REQs/tasks/ACs、scope/CR/ownership/full-scope（design-lane）
- [x] T04 生成 `AMBP/r16` 完整 package 並 compile 六 payload bundle（Main；loop 修補）
- [x] T05 自檢 harness：bundle/完整性/需求覆蓋/意圖保真/漂移/邊界/工具/可行性/治理/21 negative mutants（audit-lane＋Main）
- [x] T06 DONE — Fresh independent review loop：r1 REJECT B1–B3 → 修補 → r2 fresh reviewer Carver ACCEPT 0 blocking（1 non-blocking N2）
- [x] T07 DONE — Secret scan、commit、credential-safe push、remote readback（Main）
- [x] T08 DONE — Final manifest、closeout、handoff、SESSION-STATUS（Main）

## Loop History

- **Round 1 (reviewer r1):** `REJECT` — 3 blocking (B1 owner/scope normalization absent, B2 validator did not detect B1, B3 r15 planned test paths orphaned) + 1 non-blocking (N1 stale progress metadata).
- **Remediation (Main, before r2):** single accountable owner + explicit `owner_repo` + `repo::path` scope on T209–T235; root DAG gained `owner_repo`; bundle DAG uses qualified scope; r16 CR owners normalized; validator now rejects composite owner / missing owner_repo / prefixed & unqualified scope / duplicate repo prefix / orphan or multi-owner planned test path / CR composite or mismatched owner; planned-test exact-one-owner enforced (53 paths, 0 orphan, 0 multi-owner); negative harness expanded 12 → 21; N1 progress metadata updated. New fresh reviewer r2 (different agent) required for ACCEPT.
- **Round 2 (fresh reviewer r2, Carver):** ACCEPT — 0 blocking; B1/B2/B3/N1 all RESOLVED; 1 non-blocking N2 (descriptive docs still say 12 negative mutants while harness has 21; doc-only, to fix at next rebuild).
- [x] T09 DONE — Promotion audit、layers 核對、本地 canonical deliverable、工程衛生清理、follow-up evidence push/readback、top-level CLOSEOUT/HANDOFF（Main）
