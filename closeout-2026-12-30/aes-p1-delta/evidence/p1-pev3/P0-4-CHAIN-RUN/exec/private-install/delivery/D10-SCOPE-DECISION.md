# D10 範圍裁定（synthetic／paper／live）

依凍結契約（AMBP 2026.12.05-local.4、Spec REQ-016..018），**不新增**任何驗收責任，只確認三層各自地位：

| 層級 | 裁定 | 證據 |
|---|---|---|
| synthetic | **IN_SCOPE**（已完成） | PoC0 P0-01..50、PoC1 AC-Q01..Q12、PoC2 AC-S01..S12 皆正式 |
| paper | **IN_SCOPE_AS_SYNTHETIC_PAPER** | `PaperSession` 拒絕 live 單（NO_LIVE_AUTH）、snapshot 明示 `claims_paper_pass=false` |
| live | **OUT_OF_SCOPE** | 凍結範圍排除實盤、實盤憑證與真市場資料；不要求也不宣稱 live 證據（SRC06:G-LIVE、SRC06:T-Q-PAPER 維持 EXCLUDED_SCOPE） |

殘留：`SRC05:GQ` 仍為 PARTIAL，因「當前批准 scope 的 domain AC 全過」尚未成立；**live 證據不是阻斷**。
