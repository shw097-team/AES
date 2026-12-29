# R58 — 2026-12-12 自舉 0.2.1–0.2.3、真中斷對帳與領域切片

去敏公開投影；私人 raw 留在 Mission 私域。產品仍是 `PRODUCT_HOLD`。

## 這一輪做了什麼

1. **v0.2.0 的自舉入口跑出 v0.2.1**：安裝版 0.2.0 的 CLI 執行
   compile→import→execute→build→install。真實失敗：`build_dist` 用「正在執行的
   工具版本」標記 vN+1，於是 0.2.0 把 0.2.1 標成 0.2.0。0.2.1 改為讀 target
   tree 的 `pyproject.toml`／`core/manifest.json`，之後由安裝版 0.2.1/0.2.2
   自建都正確標示。
2. **新增唯讀 `doctor`**：檢查 AMBP（revision／PRODUCT_HOLD／release_allowed／
   manifest sha）、repo（branch／HEAD／tree／dirty）、private install＋LKG
   的實際 tree 重驗、plugin-dist 的 name/version 可讀，以及可選的宿主 plugin
   cache 逐檔 drift。缺路徑或髒狀態
   fail-closed，永不寫入。
3. **新增 plugin cache drift 檢查**：`scripts/check-plugin-drift.py` 以相對路徑
   ＋SHA-256 比較 cache 與 plugin-dist；實測本機 cache 仍是 0.1.0，與 0.2.2
   有 **6 個 changed、0 missing/extra**，exit 2。刷新宿主 cache 是平台動作，
   本輪不代做。
4. **真中斷與對帳**：在 I03（pytest）執行中以 `Stop-Process` 真正殺掉行程；
   續跑正確 `BLOCKED_UNKNOWN`、不盲目重送。當時沒有支援的對帳命令，因此新增
   **0.2.2 `reconcile --task --outcome --evidence`**：要求證據、清 unknown
   marker、`NOT_APPLIED` 後才允許一次真重試、`APPLIED` 會沿用結果。
   對帳後 I01/I02 沿用（attempt 1），I03 重試（attempt 2），I04/I05 完成。
   0.2.3 的 fresh review 再收緊：task id 驗證、checkpoint 身分、unreadable
   marker 保留、reconciled `APPLIED` 跨 digest 仍終止。
5. **領域代表切片**：
   - Quant：point-in-time、universe 排除未上市／已下市、RiskPEP 限量、paper
     ledger＋成本、deterministic digest、RiskPEP live 拒絕、train/valid/
     holdout 的視窗次序檢查（只證互斥，不偵測 cross-tuning）。
   - Semantic：ontology 型別／關係、帶 provenance 的 fact、缺來源拒絕、
     tool/scope 拒絕、version conflict、補償式 label、tombstone（同時隱藏
     facts／labels／aliases）、遷移方向。
   - 跨域：量化 ledger 只以 `SummaryView` 唯讀投影，語意端寫入被
     `DENIED_READONLY` 拒絕。
6. **交付**：0.2.3 dist（211 檔、`d5f0a048…`）安裝、verify、rollback 回 0.2.2
   （204 檔）再安裝；`doctor` 四項核心檢查全綠（cache 另計），private
   install／LKG 是實際重驗 tree，不再只信 receipt。
7. **測試**：674 passed／1 skipped；`git archive e9526fe` 乾淨重建同樣
   674/1，dist install／verify ok。

## 限制與非主張

- 只有 Codex 宿主；Chat 沿用 R49，Work 仍 HOLD。
- 領域切片是 synthetic／paper；不是完整 Quant／Semantic 產品，也沒有 live
  交易或生產 ontology。
- agent-run 證據，不是獨立資格、J5 或 promotion；`PRODUCT_HOLD` 不變。
- 宿主 plugin cache 仍是 0.1.0；drift 已可觀測，但刷新未執行。
- 自舉的程式改動由 host model 撰寫；vN 的角色是執行 compile/import/execute／
  build／install 與真實檢查，不把「模型寫碼」冒充成模型自主生成。

## 檔案

| 檔案 | 內容 |
|---|---|
| `selfhost.json` | 0.2.0→0.2.1 自舉、版本標記缺陷與修正 |
| `recovery.json` | 真 kill → BLOCKED_UNKNOWN → reconcile → COMPLETE，含證據措辭更正 |
| `install.json` | 0.2.2 建置／安裝／verify／rollback、doctor、cache drift |
| `domain.json` | Quant／Semantic 切片與跨域隔離結果 |
| `clean-rebuild.json` | `git archive 01fd8cc` 乾淨重建、660/1、install/verify |
| `multi-agent.json` | 兩個 worker 的互斥寫域與整合 |
