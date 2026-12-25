# CANDIDATE FREEZE — AMBP additive r15 remediation candidate

- **狀態：** `FROZEN_CANDIDATE_FOR_HANDOFF`（候選，不是 canonical product AMBP；未套用至任何產品 repo）
- **範圍：** additive AMBP r15 candidate：保留 r14 130 REQ／208 DAG／228 AC，additive 16 REQ（REQ-AES-131..146）／17 tasks（T209..T225）／48 AC（AC-AES-229..276）。
- **bundle_digest：** `fac3badc26d912d6540c8b7bfd6351cddda8c28e9f359001628bae5c77bfdf43`
- **content_digest：** `36566c2042dce0c0ab983dff66f4d36e20aea70e5e6b1143a76edbe2d7aa832a`
- **oracle sha256：** `5aae1b22f73e0e90b45dd3d190b70aa046bba804be372010893722fe1525e7a3`
- **exact-set sha256：** `6050d7faf50784c9c77d6d1c86b355acd554c4948f3436f29a2076455ca202f3`
- **凍結語義：** 本 handoff 的 r15 candidate 已凍結供新 SESSION 施工與驗收；不得把本 candidate 當成已升格 canonical 或已修好產品。新 SESSION 必須依 RUNBOOK 在 clean pinned baseline 重跑 preflight/baseline/post，並經 Owner 簽署後才可在 clean branch 套用；發布前另需 Owner release grant。
- **歷史：** `AMBP/r14/**` 不可變；active root/r15 mirror 政策依 `MIRROR-SYNC.json`；本包未修改產品 repo、歷史 tag/ZIP 或 canonical AMBP。
