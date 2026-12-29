# 冒充 22 列宣稱降級公告（卡21）

本表把 CENSUS 中 22 列 `HALF_SET_MASQUERADING` 明確降級為「不得宣稱 PASS／已完成」，
並連結至 211 對帳映射與帳本規則。

| stable_id | 原宣稱位置 | 降級後去向 | 規則 |
|---|---|---|---|
| HCS-S1-002 | `receipts/ckrs-capabilities-pinned.stdout.txt (capability=advanced_parser_mature_equivalent)` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S1-003 | `receipts/ckrs-capabilities-pinned.stdout.txt (capability=hybrid_semantic_qmd)` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S1-023 | `AES-CKRS/plugin-dist/ckrs/scripts/ckrs.py` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S2-001 | `codex-local-plugins/fullstack-v112-20261226/aes/plugin.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 SUPERSEDED_BY_REFRESH，規則 C21-R-REFRESH-SUPERSEDED | C21-R-REFRESH-SUPERSEDED |
| HCS-S2-002 | `codex-local-plugins/fullstack-v112-20261226/ckrs/plugin.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 SUPERSEDED_BY_REFRESH，規則 C21-R-REFRESH-SUPERSEDED | C21-R-REFRESH-SUPERSEDED |
| HCS-S2-010 | `receipts/git-state.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S3-001 | `AES/README.md:7-9` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S3-002 | `AES/README.md:13-16` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S3-006 | `AES-CKRS/README.md:3-12` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S3-007 | `AES-CKRS/STATUS.md:1-12` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S3-008 | `AES-CKRS/VERSION.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S4-001 | `C:/Users/user/.codex/config.toml; receipts/aes-doctor.stdout.txt` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 SUPERSEDED_BY_REFRESH，規則 C21-R-REFRESH-SUPERSEDED | C21-R-REFRESH-SUPERSEDED |
| HCS-S6-012 | `AES/core/policies/aes-owner-policy-pack.v1.0.json:575` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 PATCH_BASE，規則 C21-R-PATCH-BASE | C21-R-PATCH-BASE |
| HCS-S6-040 | `AES/AMBP/governance/P1-BACKLOG.tsv:12` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 PATCH_BASE，規則 C21-R-PATCH-BASE | C21-R-PATCH-BASE |
| HCS-S7-027 | `AES/AMBP/governance/P1-BACKLOG.tsv` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S7-028 | `AES/AMBP/governance/P1-P2-THREE-AXIS.tsv` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S7-031 | `AES/evidence/p2/P2-POLICY-PACK-STANDING.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-BOUNDARY-NO-RECLASSIFY | C21-R-BOUNDARY-NO-RECLASSIFY |
| HCS-S7-047 | `construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T11/CONDITIONAL-PUSH-RESULT.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 OWNER_TRUE_GATE，規則 C21-R-OWNER-TRUE-GATE | C21-R-OWNER-TRUE-GATE |
| HCS-S7-048 | `construction/AES-P2-UPGRADE-2026-12-29-01/evidence/T12/UAC-TAIL-RESULT.json` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 OWNER_TRUE_GATE，規則 C21-R-OWNER-TRUE-GATE | C21-R-OWNER-TRUE-GATE |
| HCS-S1-043 | `AES/core/profiles/aes-joint.json:203` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
| HCS-S6-046 | `AES/src/aes/r21/policy_runtime.py:2475` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 PATCH_BASE，規則 C21-R-CONDITIONAL-UPGRADE-GUARDIAN-FORGERY | C21-R-CONDITIONAL-UPGRADE-GUARDIAN-FORGERY |
| HCS-S6-048 | `AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv:12` | 宣稱降級：此列不得宣稱 PASS／已完成；僅列 RESIDUAL_LEDGER，規則 C21-R-RESIDUAL-ENTRY | C21-R-RESIDUAL-ENTRY |
