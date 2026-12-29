# HANDOFF｜PA-ASES-NATIVE-CONSTRUCTION（給下一個 SESSION）

更新：2026-12-09（Asia/Taipei）
接手第一步：不要重做已完成項；先依 §1 讀檔，再依 §4 判斷是否有外部變化。

---

## 1. 必讀順序

1. `C:\Projects\Agent_Workspace\PA-ASES_Workspace\控制包 ＋ 薄 PROMPT\PA-ASES_新SESSION_啟動薄PROMPT_r3.1.2-UNIFIED.3.md`
2. 同名 `PA-ASES_施工實作_ODD-SDD_工作流控制包_r3.1.2.md`（舊 `_r3.1.1.md`／`_r3.1.md` 僅為相容指標）
3. `M\RESUME.md`（十九段，最後段落＝本次停點）
4. `M\delivery\CLOSEOUT-R25-CONTINUATION.md`（本檔的結案對照）
5. `M\evidence\MISSION-AUDIT-R25.json`（22 項需求的現況）
6. `M\delivery\ADJUDICATION-SIGNOFF-R25.md`（待簽的 65 案）

`M = C:\Projects\Agent_Workspace\PA-ASES_Workspace\_construction\PA-ASES-NATIVE-CONSTRUCTION`

---

## 2. 目前權威位置

| 項目 | 值 |
|---|---|
| AMBP active | `2026.12.08-local.5-step0a`（spec `7e647814…`） |
| main | `4652d8dd7031fcf6ce9c62fa814868107aa91444`（**無產品**） |
| trust-root | `fb7c1a6c18c3cd5935067404e375d32cc0eecdbd` |
| 合格產品樹 | `a19c5438bedc54a4191604c4f1f229f6e00e6fb0` |
| mainline 候選 | `3743fc746123deb536827c1307eb228a85b9d02b`（run `48127261693` PASS） |
| 交付候選 | `9cdf10a0ad7705671bf6417bafaf0e89b22a71e2`（run `48135657381` PASS） |
| 交付 PR | **#11** open／clean（`delivery-mainline` → `main`） |
| 證據 PR | #8 open（`session-2026-12-07-product` @ `336e22c`） |
| 私人安裝 | `C:\Projects\Agent_Workspace\PA-ASES_Workspace\PA-ASES_PRIVATE`（0.1.0、135 檔） |
| 正式判定 | 226/291、JQ NOT_PASS、PARTIAL_HOLD |

---

## 3. 本 SESSION 已完成（勿重做）

- 65 案卷宗＋簽署表（12/12 自檢）
- 主體 `3743fc7`、交付 `9cdf10a` 兩次受保護 PASS（各 226 案、trace 291、product_subject 全 true、J1–J4 true）
- PR #11（安全交付）、PR #10 關閉（會改 workflow／刪 receipt）
- AC／SBT-IBT／負測／BX／授權鏈／安全／W0／Findings／Slice／台帳
- 私人安裝改建置到 `R\PA-ASES_PRIVATE`
- 工程衛生（`HYGIENE-R25.json`）

---

## 4. 開工檢查（每次新 SESSION 先做）

```
git ls-remote origin refs/heads/main refs/heads/trust-root refs/heads/delivery-mainline
```

- 若 main 已變成 merge commit 且 tree = `cb9f405…` → PR #11 已合併，進入 §5-A。
- 若 main 仍 `4652d8d` → 尚未合併，進入 §5-B。
- 另查 PR #11 狀態與 rulesets 是否新增 `pa-ase/qualified`。

---

## 5. 續工步驟

### A. 若 PR #11 已合併

1. 讀回 main 的 merge commit 與 tree，確認等於 `cb9f405dff4f96f8dcaba898b88b637ed02a0386`。
2. 以 `PA-ASES_PRIVATE` 重裝 main 版本並跑 `install-verify`。
3. 進行 65 案獨立裁決與 J5 簽署；完成後重算 JQ 合取。
4. A08 errata；Chat/Work 外掛安裝與使用見證。
5. 全部成立才可 `PRODUCT_QUALIFIED → DELIVERED → CLOSED`。

### B. 若 PR #11 仍未合併

1. 不要直接改 main，也不要用 Maker 管理權限。
2. 交有權管理面審核 PR #11；若要求先加 required check，先在 ruleset `28904758` 增加 `pa-ase/qualified`（管理面）。
3. 合併後回到 A。
4. 期間可先做不依賴合併的事：65 案裁決包準備、A08 errata、外掛安裝（需 Owner 同意）。

---

## 6. 禁制與陷阱（本 SESSION 實測）

1. **不得使用歷史 `promote.py`**（停保護路徑）；不得停用／降級 ruleset；不得 force-push。
2. **main 由 PR 規則保護**（`28904758`：deletion／non_fast_forward／pull_request），直接 PATCH ref 會被拒；升格一律走 PR 合併。
3. **Maker 憑證**：只用 `R\PA-ASES Maker (restricted)_API.txt`；不得讀 `API KEY\GITHUB-REPO_SHW097-4.txt`。
4. **PowerShell `$HOME` 是唯讀變數**：不可用作自訂路徑變數；刪除前必須驗證絕對路徑前綴。
5. **worktree 的 `.git` 是檔案**：以 robocopy 複製時要用 `/XF .git`，只用 `/XD .git` 會覆寫 worktree 指標。
6. **候選樹與 repo 樹不同構**：合格主體是扁平樹；交付須以「main 為父、保留 main 的 `.github` 與 `receipt-unpacked`」方式建立（即 `9cdf10a` 的做法）。
7. **dist_digest 含 created_at**：跨 build 比對要用 `content_digest`。

---

## 7. 驗證指令

```
python M\worktrees\r25-2026-12-08\product\delivery\tools\verify_all.py --base M
python -m pytest M\worktrees\r25-2026-12-08\product\tests -q
python M\worktrees\r25-2026-12-08\product\delivery\tools\pin_gate.py --pins ... --provenance ... --host-parity ...
```

（`verify_all` 需要 mission layout：`--base M`）

---

## 8. 未完成項與驗收條件

| # | 項目 | 驗收證據 |
|---|---|---|
| 1 | PR #11 合併 | main tree = `cb9f405…`；ruleset 仍 active |
| 2 | 65 案 | 簽署表 65 列；全 PASS 或正式排除；無 FAIL |
| 3 | J5 | 獨立 principal 簽署；JQ 五維合取 PASS |
| 4 | A08 | errata member＋readmission；manifest 159/159 |
| 5 | 宿主 | Chat/Work 外掛 0.1.0 安裝＋版本/來源讀回；Owner 使用見證 |

---

## 9. 檔案地圖

- 證據：`M\evidence\`
- 交付文件：`M\delivery\`
- 公開投影：`M\worktrees\r25-2026-12-08\product\projection\evidence\`
- 續工紀錄：`M\RESUME.md`
- 本次結案：`M\delivery\CLOSEOUT-R25-CONTINUATION.md`
- 本次台帳：`M\evidence\MISSION-AUDIT-R25.json`
