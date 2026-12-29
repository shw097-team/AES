# 已知限制（R25C，2026-12-09）

1. 正式判定仍為 **226/291**。最近受保護交付主體 `9cdf10a`（tree `cb9f405…`）與 mainline 主體 `3743fc7` 皆 PASS，226 案 0 rejected；run 與 attempt 見 `delivery/RESUME.md`。
2. **main 仍無產品**：PR #11 open、未合併；正式升格需真正隔離的管理 principal 與 `pa-ase/qualified` required check。
3. JQ 五維合取 **NOT_PASS**：J1–J4 true，J5 待獨立簽署；65 案待 Maker 以外身分逐案裁決。docket 工具 15/15 PASS 只證明卷宗一致，不是任何案件的 PASS。
4. Maker 憑證 `shw097` 於 2026-12-09 live 讀回仍 `admin=true`／`maintain=true`，**Maker 與管理面尚未分離**；不得以 Maker 自核升格。
5. A08 原始 ZIP 自我索引過期仍在 HOLD；errata CR 候選已備，待原 CR/ADR 權威批准。
6. Chat／Work 外掛同版安裝與 Owner 實際使用見證未完成；Codex 宿主、Chat 四 PACK＋import、Work bmk 6 tests 已證，但不互相代替。
7. B5（vN `c86e658` → vN+1 `5a4fa07`）與 B6 歷史證據仍綁原主體；R25C 對修改後樹的兩次 build／install／LKG／rollback 是 **PREQUAL**，不是新的受保護資格。
8. Windows MAX_PATH：核心匯入、DAG、admission、compiler、LF hash 已用長路徑安全 IO；其他宿主工具仍可能受 260 字元限制。
9. 身分比較用 `content_digest`；`dist_digest` 含 `created_at`，跨 build 不可直接比較。文字成員以 LF 正規化計算；binary／ZIP／signature 不正規化。
10. 實盤、真資產、Hermes B8 不在本版 scope；D10 真資料另需 qualification。
11. 公開證據分支目前有已審 commit 未推（推送需 Owner 對該 payload 明示核准）；本機提交保留，未 force-push、未改保護。
