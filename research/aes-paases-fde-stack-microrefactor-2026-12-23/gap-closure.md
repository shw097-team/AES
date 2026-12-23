# FDE Stack R0 JIT O1b／O3b Gap Closure — Targeted Re-read

## Trigger

Strict report audit 通過 11/11 requested dimensions、附件來源 11/11 覆蓋、48 locator matches，但仍有四個實質證據缺口。O4 觸發動態 O1b（定向重讀）與 O3b（補述與再檢查），不將缺口偽裝 PASS。

## Gap 1 — FDE source／version／artifact

- 定向重讀：local `plugin-dist/pa-ases-fde-stack/plugin.json`＝0.2.0；ZIP SHA `8df9…`；AES profile:13／lock:55／AGENTS:14 宣告 0.4.0，而 lock:59 ZIP pin 恰等於 local 0.2.0 ZIP。mounted `created-by-me-remote/.../0.4.0` 只有 11 檔 metadata＋5 skills＋4 refs，skills/refs bytes 全同 local；無 src/scripts/tests。dirty `compiler.py` +6 行未提交、無 digest／consumer／tests。
- 結果：**UNRESOLVED_GAP — FDE01 INSUFFICIENT_OPEN_P0**。需 Owner CR 的版本六欄與完整 0.4.0 source/tests/ZIP，或保留已驗 0.2.0 bytes；dirty 另走 feature review／rollback。

## Gap 2 — CKRS／SBB／RRR／ABAR／FSAR

- 定向重讀：CKRS mounted 0.7.0 tree `5419…` vs AES pin 0.6.0 tree `6ec1…`；doctor 回 `BINDING_MISMATCH`；QMD missing、AIKD partial 仍未解。SBB 同 `decision_id/digest` 於 Compiler PACK03/04 與 FDE TRC 雙 consumer 無 raw；v1 RRR→ABAR→FSAR fresh 分層不存在。r12 FSAR 是舊 subject 且 host false。
- 結果：**UNRESOLVED_GAP — FDE09 BLOCKED**。在解版本／adapter、同 digest readback、fresh review 前不得施工；ABAR 不是 Grant，FSAR 不可借用。

## Gap 3 — Native host／effect／install／rollback

- 定向重讀：AES loop 只 `STRUCTURAL_PASS_ONLY`；無真 Native child session/time overlap/worktree receipt。PA `execution.py`／`recovery.py`／`gate.py`、AES `effects_v2.py`／`orchestrator.py` 有程式接縫，但本輪無 v1 crash window／UNKNOWN reconcile live raw。r12 install-probe 只是舊 local ZIP/LKG；無授權目標真入口／readback／rollback。
- 結果：**UNRESOLVED_GAP — FDE02/04/10 LIMITED/PARTIAL**。需真 host 與 effects 正反例；無即 `PORTABLE_LIMITED`／NO_OUTCOME／INSTALL_HOLD，不可用 Python worker、fixture 或 ZIP hash 代。

## Gap 4 — Assure A1/A2／CEE／fresh FSAR

- 定向重讀：r12 FSAR 的 A1（合法摘要後可混入非摘要尾行）／A2（合法 decorated pytest summary 被拒）仍是 advisory 缺陷；未有候選 parser patch＋正反 raw。AES `cee.py` 是 descriptive；無 matched Native/r12/candidate telemetry／held-out prefab；缺測必須 null。無新 v1 FSAR／release readback。
- 結果：**UNRESOLVED_GAP — FDE08/11/12 PARTIAL_OPEN_P0/OPEN**。先補 A1/A2 正反例與 exact-set，再談 CEE 描述性或 release；不得用 partial checks 宣告 complete。

## Synthesis

四個 gaps 全數仍 OPEN／BLOCKED，已寫入 report 的 Gaps、Conflicts、Limitations 與 CR 表；不阻止只讀 R0 研究交付，但阻止 FDE v1 正式准入、施工與 Release。`research_status=LIMITED`；`construction_authorized=false`；`host_authenticity_verified=false`。
