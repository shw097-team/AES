# Scope 與 N/A 裁定（依凍結契約）

本檔只說明「哪些責任不在本版適用範圍」以及依據；不縮減已凍結的必需分母。

| 項目 | 裁定 | 依據 |
|---|---|---|
| 實盤交易、真資產、真 broker credential | **N/A（禁止）** | AMBP 明確排除 live；`REQ-016.PATCH-09` 要求無 live 授權時 adapter 拒絕 |
| Hermes B8 | **DEFERRED** | 原契約列為另案，不屬本版 GPT 首版 |
| PoC1／PoC2 的 live/真資料版本 | **N/A**；僅合成版本 | `REQ-016/017` 允許 synthetic；無真資料時標 `NOT_MEASURED` |
| 公開產品／release | **禁止** | 控制包 §1 與 Owner 授權 |
| 跨宿主 Chat/Work 私裝 | **待 Owner 操作** | 平台 UI 專屬；不得以 Markdown 備援冒充 |

上述 N/A 均不影響已宣告的 291 案分母；對應案例保持 `NOT_EXECUTED`，不以 N/A 記 PASS。
