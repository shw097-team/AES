---
name: pa-ases-fde
description: PA-ASES 私人自主建置與驗收堆疊（Work/Codex 端）。含 fde-execute、fde-assure、fde-deliver 三技能，以宿主原生 Goal/Plan 施工、成熟測試驗收、真安裝與 LKG 回復。當使用者要在本機自主施工、驗收或交付時使用。
---

# PA-ASES Autonomous Builder / FDE STACK

三技能：
- `fde-execute`：以 Native Goal/Plan 選 READY、實作、真跑、checkpoint。
- `fde-assure`：專案原生測試＋fresh 反查；需要時 exact-set 重判，拒絕缺案/skip/tamper/stale。
- `fde-deliver`：建置、私裝、繁中入口、讀回、LKG 回復。

共用同一版 Portable Core（`core/manifest.json`）。
單一 Writer；本地證據 `TEST_ENV_ONLY`；不得自簽正式 verdict；正式資格只在真正獨立權面。
限域可用不等於完整完工；`PRODUCT_HOLD` 不因私人安裝而改變。
