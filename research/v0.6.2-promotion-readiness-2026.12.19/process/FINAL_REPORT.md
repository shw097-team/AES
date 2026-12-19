# CKRS v0.6.2 升格前置、獨立審查與 Held-Out 三臂實驗最終報告

日期：2026-12-19（Asia/Taipei）

## 1. 結論摘要

- **已完成升格前置／准升格項目：** 最終程式樹的 fresh-context 獨立審查已
  關閉（兩位最終審查者均 `Verdict: ACCEPT`，無 P0/P1）；完整回歸、未計分
  preflight、pre-registered 12-cell held-out 三臂實測、盲評、候選包隔離
  安裝與 v0.6.1 回滾綵排、證據衛生、manifest 與 feature-branch push
  均已完成。FDE P01–P08 全部 `APPLIED`，終端狀態 `COMPLETE`。
- **Held-out 判決：`INVALID`，不是品質勝出證明。** 兩位盲評者未通過校準
  （`CAL-PAIR-01` 配對偏好錯誤；j1 另有 `CAL-02:normative_precision=0`）；
  j1 `CASE-10` 有 `CHECKLIST_ITEM_SET_MISMATCH`；ceiling gate 飽和
  （`ckrs061` 1/4 滿分，j2 均分 21.75/24）；activation analyzer gate 未過
  （v0.6.2 cell 被偵測到 `NON_RESEARCH_ATOMIC` 字串／事件次序未達嚴格條件）。
  因此不得宣稱品質勝過 Native、優於 v0.6.1 或達成 2–4×成本目標。
- **成本診斷值（非 gate pass）：** `ckrs062 / Native` 的 pooled 比值為
  activity 6.694×、elapsed 6.641×、main tokens 75.637×、aggregate tokens
  83.234×；距離 2–4× 目標甚遠。
- **正式發布邊界未跨越：** `main` 仍 `8ad5a117c35b4d3c55651488fd6599910c5e4138`；
  tag `v0.6.1`=`c592260e4fb7a25575843bc39fdc9b99a0b18fc4`、
  `v0.5.0`=`4673636054ffcda866a26a2bf3874221f654ab8c` 未變。正式 primary
  仍 v0.6.1，rollback LKG 仍 v0.5.0；v0.6.2 仍為未公開發布的 feature-branch
  candidate。

## 2. 最終凍結程式與審查

- Candidate tree SHA-256：
  `8e4ea1df31bcf0635aae915fad092413eb5f810f6dcc1fde44e390e460365394`
- Plugin manifest SHA-256：
  `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`
- 完整產品回歸：**141 passed in 337.26 s**
- Protocol instrument tests：**6 passed in 0.23 s**
- 最終獨立 fresh-context reviews：
  `process/FRESH_REVIEW_R10_A.md`、`FRESH_REVIEW_R10_B.md`，兩者皆
  `ACCEPT`、P0/P1 none。
- 最終修補涵蓋：entry routing 對比較句、多目標、dotfile／目錄目標、
  無空格繁簡連接詞、slash、follow-up；normative audit 的來源／報告對稱
  後置與前置否定、簡繁體否定、插入括號、肯定慣用語與 contrastive；
  以及本機一致性 JIT integrity／brief binding（非密碼學 host attestation）。

## 3. Preflight 與 Held-Out 實驗

### Preflight（未計分）

- Runtime probe `ok=true`；dev tasks `S3-02`, `S4-03`；**2/2 valid**。
- Credentials removed in finally；infrastructure errors 0。
- 兩 cell 均有 CKRS bootstrap/closeout、`research-gate.json`
  `status=COMPLETED`；S3-02 歷時 988.34 s、S4-03 歷時 1375.59 s。
- 詳細：`preflight/PREFLIGHT.md`、`preflight/summary.json`。

### Held-out 三臂實驗（預先註冊）

- 新 corpus：RFC 8628、9126、8705、8693、7662、7009；
  4 任務（H1-01..H4-01）× 3 arms（ckrs062/ckrs061/native）× 1 repeat = 12 cells。
- Protocol lock manifest SHA-256：
  `44332742553d0f06a64ed9240bd04da5f4d6b6d9066b11b1cb3f412acca99e7d`；
  preregistration 5/5 檔校驗通過。
- `cell-07`（H3-01/ckrs061）首次因 `Failed to create unified exec process` 1 次
  而 invalid；依協議 §7 僅對該 failed cell 以相同輸入重試一次，attempt 2
  valid=true。失敗 raw 保留在 workspace 的
  `measurement_r1/cells_failed_infra/cell-07_attempt1/`；合併後 12/12 valid。
- Blind audit：j1/j2 均 pass（36 files each、0 findings）。
- 判決：**`INVALID`**。根因包括：
  1. j1/j2 calibration 未過（CAL-PAIR-01 均選 CAL-01，key 期待 CAL-04；
     j1 另有 CAL-02 normative_precision=0）；
  2. j1 CASE-10 `CHECKLIST_ITEM_SET_MISMATCH`；
  3. ceiling gate：ckrs061 ceiling_rate=0.25（門檻 >=0.25 即失敗），
     j2 mean 21.75/24 超過 21.6 guard；
  4. activation analyzer gate 0/4：其字面計數把 SKILL/CLI 出現的
     `NON_RESEARCH_ATOMIC` 文字當作 atomic 活動，且部分 cell 的
     closeout/retrieval 事件次序或 spawn 前置未滿足 analyzer 嚴格條件。
- 描述性 judge arm means（0–24）：j1 = ckrs062 20.00、ckrs061 21.25、
  Native 20.25；j2 = ckrs062 20.50、ckrs061 21.75、Native 20.00。
- 描述性 forced pairwise ballots：ckrs062 vs Native 6/8；ckrs062 vs ckrs061
  2/8。但因上述 gates 失敗，不能作為品質結論。
- 成本 pooled ratios（ckrs062/Native）：activity 6.694×、elapsed 6.641×、
  main tokens 75.637×、aggregate tokens 83.234×；與 ckrs061 比為 activity
  2.116×、elapsed 2.113×、main tokens 3.663×、aggregate tokens 3.392×。
- 完整細節：`heldout/RESULT_SUMMARY.md`、`heldout/result.json`、
  `heldout/RESULT_INTERPRETATION.md`。

## 4. 升格前置與發布綵排

- Release rehearsal（只做 local rehearsal）：extracted ZIP tree 與 source tree
  相符；候選 ZIP 240,908 bytes、50 files、SHA-256
  `76342ae7f1a88e2bb9f6eba7dfb3f96feae755d946cb4b37f307e47df208004b`；
  isolated install 062 與回滾到 v0.6.1 snapshot 均 ok。
- **未執行：** merge `main`、建立 v0.6.2 tag／正式 release ZIP／GitHub
  Release、改 active pointer／正式 release status。這些仍需 Owner 另一次
  明確授權。
- FDE：P01–P08 APPLIED；證據複製 sanitization／hygiene／manifest 完成；
  126+ 檔 manifest 無 secret／machine-path hit（依最終 refresh 結果）。
- Feature branch push readback 見 `process/PUSH_READBACK.json`；正式分支與
  tags 未變。

## 5. 後續建議（不變更本次已凍結結果）

1. 不得在看到結果後修改本次 anchors、judges、checklist、ceiling 或 verdict；
   若要重測品質，建立新 revision 與新 preregistration。
2. 修正未來 protocol：明確校準指令與錨點判定；確保 checklist item set
   精確；避免小樣本 ceiling guard 過度敏感或事先定義處理；activation
   analyzer 不應以全文包含 `NON_RESEARCH_ATOMIC` 當作 atomic lookup，
   應以結構化 CLI 回傳欄位與事件序判定。
3. 成本仍是主瓶頸（對 Native 約 75× main tokens、83× aggregate tokens，
   wall 6.6×）；在品質有效證實前不宣稱 2–4× 成本目標。
4. 正式升格 v0.6.2 不在本次授權內；維持 v0.6.1 primary 與 v0.5.0 LKG
   直到 Owner 明確批准正式發布步驟。
