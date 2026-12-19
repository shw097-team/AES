# PACK03 · 架構、契約與宿主（CKRS-V050-OUTCOME-CLOSURE）

## 組件

- **brief runtime**：輸出 coverage_obligations 與建議 audit thresholds。
- **artifacts audit module**：新增 report-audit；重用 path/sha/dimension 驗證。
- **JIT controller**：O4 gap 與 O8 self-check 接受 report-audit 缺口。
- **research Skill**：精簡 final audit / gap loop / 報告結構指引。
- **test suite**：新 audit 正負測與全量回歸。

## 契約

- `ReportAuditV1`：report-audit 輸入 --report --brief-file 或 --dimension、--source-root、--strict-coverage；輸出 missing_dimensions、locator_count、source_coverage_ratio、invalid_file_locators、errors、warnings、ok。
- `CoverageObligationV1`：brief.outcome_contract.coverage_obligations 列出 requested_dimensions、source_inventory_required、later_or_contrary_sources_required、audit_thresholds。
- `FailClosedAudit`：strict-coverage 下 missing dimension / invalid file locator / source coverage 或 locator 低於門檻即 exit 1；非 strict 僅 warnings。

## 宿主角色

- Codex native host：native subagent/exec 與研究工作流（VERIFIED）
- CKRS Python runtime：brief/JIT/evidence/search/manifest/report-audit（VERIFIED）
- PA-ASES private CLI：AMBP compile/import/assure/deliver seam（VERIFIED）
- GitHub authorized repo：v0.5 branch push（UNVERIFIED_UNTIL_PUSH_READBACK）
