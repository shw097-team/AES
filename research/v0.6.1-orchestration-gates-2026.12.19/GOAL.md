# Goal — CKRS v0.6.1-gates

依前輪 RCA 對 CKRS 做控制面薄接縫升級：三入口同源 guard、host capability probe、run-dir activation 閘門、唯讀 lane 角色、硬工具預算、fail-closed closeout，以及新回歸／評測防護。

## Done When
- v0.6.1-gates 候選在獨立 worktree 完成，`0.6.1` version readback 正確。
- 新增 gates 正負測試通過，原回歸不被削弱，full pytest GREEN。
- AMBP 已編譯、自檢、FDE 匯入，RCA／修補／獨立複查證據完整。
- 分支已推送 GitHub，readback 與產品 manifest 一致；`main`、`v0.5.0`、凍結證據不變。
- 不以本地結果宣稱正式 release 或品質已勝出 Native。
