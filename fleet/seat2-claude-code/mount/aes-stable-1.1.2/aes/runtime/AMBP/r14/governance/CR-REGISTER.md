# CR-REGISTER — AES v1.0.0 / AMBP r14 governance closure

Current truth is the TSV register below; all 20 CRs are closed locally with recorded Owner decision and live evidence paths.

| CR | Severity | Summary | Linked REQ | Owner | Status | Closure Evidence |
|---|---|---|---|---|---|---|
| CR-V1-01 | P0 | CKRS 0.6.0 product pin vs 0.7.0 mounted；PA Compiler 0.5.0/FDE 0.4.0 label vs 0.4.0/0.2.0 bytes 不一致 | 107,110,125 | Main/Owner | CLOSED_V1_LOCAL_TESTED | src/aes/binding_v1.py;v1/tests/test_req_107_positive.py;v1/tests/test_req_107_negative.py |
| CR-V1-02 | P0 | aes doctor 只檢舊 CKRS pin，不檢 live PA/CKRS semver/tree；metadata cache 被誤當 runtime | 107,112,129 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/binding_v1.py;src/aes/cli.py;v1/tests/test_req_107_negative.py;v1/tests/test_req_129_negative.py |
| CR-V1-03 | P0 | RRR/ABAR profile、receipt、consumer 均缺失；FSAR 被不當借用 | 113,114,121 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/stages_v1.py;v1/tests/test_req_113_positive.py;v1/tests/test_req_113_negative.py |
| CR-V1-04 | P0 | RoundGuard.finish(ACCEPTED) 可能成為第二 Mission terminal；missions 雙表未交易一致 | 115,116,117 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/round_guard.py;src/aes/orchestrator.py;v1/tests/test_req_115_positive.py;v1/tests/test_req_115_negative.py |
| CR-V1-05 | P0 | plan revision 全量撤銷且 reviewer/acceptance binding 無持久 stale 狀態；resume/UNKNOWN 邊界未證 | 116,117,122 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/plan_registry.py;v1/tests/test_req_116_positive.py;v1/tests/test_req_116_negative.py |
| CR-V1-06 | P0 | 缺真 host/model/provider/sandbox/subagent/worktree/time-overlap raw；caller/fixture 被當授權 | 117,122,123,126 | Main/Host | CLOSED_V1_LOCAL_TESTED | src/aes/host_v1.py;v1/tests/test_req_122_positive.py;v1/tests/test_req_122_negative.py |
| CR-V1-07 | P0 | SBB design consumer 與 FDE TRC consumer 不一致；缺同 decision_id/output_digest 雙消費收據 | 111,119,120 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/sbb_v1.py;v1/tests/test_req_111_positive.py;v1/tests/test_req_111_negative.py;evidence/v1/sbb/dual-consumption-readback.json;../AES-PA-ASES/src/pa_ases/sbb_v1.py;../AES-PA-ASES/tests/test_v1_ownership_modules.py;../AES-PA-ASES/tests/test_v1_cli_consumption.py |
| CR-V1-08 | P0 | AMBP Compiler 六 payload/舊 reader 相容與 Delta 影響分析未全驗；dirty compiler.py 非 canonical | 107,112,116,125 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/compiler_v1.py;v1/tests/test_req_112_positive.py;v1/tests/test_req_112_negative.py;v1/tests/test_req_125_negative.py;../AES-PA-ASES/src/pa_ases/compiler_v1.py;../AES-PA-ASES/src/pa_ases/oirp_v1.py;../AES-PA-ASES/tests/test_v1_ownership_modules.py;../AES-PA-ASES/tests/test_v1_cli_consumption.py |
| CR-V1-09 | P0 | Assure pytest parser A1 接受尾隨非摘要行、A2 拒絕合法 decorated summary | 118,126 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/trust_anchors.py;v1/tests/test_req_118_positive.py;v1/tests/test_req_118_negative.py;../AES-PA-ASES/src/pa_ases/assure_v1.py;../AES-PA-ASES/src/pa_ases/assure.py;../AES-PA-ASES/tests/test_v1_ownership_modules.py |
| CR-V1-10 | P0 | AI教程 242 SRC 僅機械索引，缺逐源語義 disposition/quote/negative applicability | 110,128 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/knowledge_v1.py;v1/tests/test_req_110_positive.py;v1/tests/test_req_110_negative.py;evidence/v1/knowledge/semantic-ledger-242.json;../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py;../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py;../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py |
| CR-V1-11 | P0 | 原始 AIKD ZIP/NRTV、45 REQ/32 drift 未完成語義收斂；mounted 0.7.0 只是 bounded structural runtime | 110,128 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/knowledge_v1.py;v1/tests/test_req_128_negative.py;evidence/v1/knowledge/aikd-obligations.json;../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_v1.py |
| CR-V1-12 | P0 | QMD 3 models missing、production ACL、Tier-2 U1 未證 | 110,128 | Main/Owner | CLOSED_V1_LOCAL_TESTED | src/aes/knowledge_v1.py;v1/tests/test_req_128_positive.py;evidence/v1/knowledge/retrieval-acl.json;../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py;../AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_cli.py;../AES-CKRS/plugin-dist/ckrs/tests/test_knowledge_cli.py |
| CR-V1-13 | P0 | 缺匹配 Native/r12/v1 三臂 CEE telemetry、held-out 與 blind judge；不得宣稱降本/增益 | 123,126 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/cee_v1.py;v1/tests/test_req_123_positive.py;v1/tests/test_req_123_negative.py;evidence/v1/cee/descriptive-ledger.json |
| CR-V1-14 | P0 | verified prefab 缺版本/expiry/正反 replay/actual consumer，可能一次成功即通用 | 119,121 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/prefab_v1.py;v1/tests/test_req_119_positive.py;v1/tests/test_req_119_negative.py;evidence/v1/prefab/lifecycle-receipt.json |
| CR-V1-15 | P0 | 缺真入口 install/readback/rollback/LKG；舊 ZIP hash 不等於正式 delivery | 118,129 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/delivery_v1.py;v1/tests/test_req_129_positive.py;v1/tests/test_req_129_negative.py;evidence/v1/delivery/install-readback.json;evidence/v1/delivery/rollback-receipt.json;../AES-PA-ASES/src/pa_ases/delivery_v1.py;../AES-PA-ASES/tests/test_v1_ownership_modules.py;../AES-PA-ASES/tests/test_v1_cli_consumption.py |
| CR-V1-16 | P1 | 六份研究各自 CR namespace/OPEN 交叉重複、治理容易膨脹 | 121,130 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/governance_v1.py;v1/tests/test_req_121_positive.py;v1/tests/test_req_121_negative.py;evidence/v1/governance/cr-crosswalk.v1.json |
| CR-V1-17 | P1 | legacy bubble/舊 reader/舊 evidence subject 與 v1 遷移未證 | 125,126 | Main | CLOSED_V1_LOCAL_TESTED | v1/tests/test_req_125_positive.py;v1/tests/test_req_125_negative.py;AMBP/r12/history/sources.json |
| CR-V1-18 | P1 | review/plan/source 變更可能未失效舊決策，來源反向 trace 易漏 | 116,126,130 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/plan_registry.py;v1/tests/test_req_116_positive.py;v1/tests/test_req_116_negative.py |
| CR-V1-19 | P0 | 工具/技術/選型/工作流/開源項目可能具名但未覆蓋、被靜默降級或預裝 | 120,121,130 | Main | CLOSED_V1_LOCAL_TESTED | src/aes/tools_v1.py;v1/tests/test_req_120_positive.py;v1/tests/test_req_120_negative.py;evidence/v1/tools/tool-coverage-receipt.json |
| CR-V1-20 | P0 | 遠端交付 readback、secret scan、history/ruleset 保護與真正 release grant 未完成 | 127,129,130 | Main/Owner | CLOSED_V1_LOCAL_TESTED | src/aes/security_v1.py;v1/tests/test_req_127_positive.py;v1/tests/test_req_127_negative.py;evidence/v1/security/secret-scan.json;evidence/v1/delivery/remote-readback.json |

## r12 lineage

- `CR-AES-029`（r12 授權與發布 lineage）由 r14 `CR-V1-01..20` 承接；版本 `1.0.0` / `AMBP 2026.12.23-r14`；CR-AES-025、CR-AES-026、CR-AES-027、CR-AES-028 歷史保留不動。

- r12 lineage: `CR-AES-025`、`CR-AES-026`、`CR-AES-027`、`CR-AES-028`、`CR-AES-029`；R2-P8 歷史收據保留。

- Historical authorization note: authorized by user task 2026-12-19; historical CR-AES-001..CR-AES-020 index:
  - CR-AES-001
  - CR-AES-002
  - CR-AES-003
  - CR-AES-004
  - CR-AES-005
  - CR-AES-006
  - CR-AES-007
  - CR-AES-008
  - CR-AES-009
  - CR-AES-010
  - CR-AES-011
  - CR-AES-012
  - CR-AES-013
  - CR-AES-014
  - CR-AES-015
  - CR-AES-016
  - CR-AES-017
  - CR-AES-018
  - CR-AES-019
  - CR-AES-020
