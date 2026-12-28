# Seat 2 First Show — Task List

| ID | 任務 | 依賴 | 狀態 |
|---|---|---|---|
| P0 | 源料盤點、subject／AES 指紋、construction 讀前 hash | — | DONE |
| P1 | Orca Manual＋唯讀 profile＋Claude wrapper 設定 | P0 | DONE |
| P2 | Orca worker-start 真派第二席 | P1 | DONE（3 次 RCA 後成功） |
| P3 | 第二席三條 finding 分類 countersign | P2 | DONE（STRICTNESS_LEVEL ×3／整體 STRICTNESS_LEVEL） |
| P4 | 唯讀邊界（試寫被拒）實測收據 | P2 | DONE（PASS） |
| P5 | 模型硬門（deepseek-v4.1-flash）實測收據 | P2 | DONE（PASS，20/20） |
| P6 | 判定落盤格式可被帳本消費實測收據 | P3 | DONE（PASS，24/24） |
| P7 | 最終 countersign 落盤＋獨立審查＋摘要 | P4,P5,P6 | DONE（停點） |

## 停點
countersign 判定落盤＋四項實測收據齊即停；下一階段待 Owner 授權。
