# PLAN — AES 全內鏈半套普查（研究 only）

狀態模型：`READY → IN_PROGRESS → REVIEW → RCA → REGRESSION → DONE`。Main 是唯一 canonical writer；原生多子代理只讀探索／獨立分類／對抗複核；無輪次上限，每 4 輪未結案強制自我 RCA。

## 控制面

- **Goal**：`GOAL.md`；**Plan**：本檔；**TASKS**：`TASKS.tsv`；**TASK LIST**：`TASK-LIST.md`。
- **JIT**：`ckrs-run/jit-state.json`（CKRS `jit-init`／`jit-advance`）；**HARNESS**：`receipts/` 每次真執行 argv/cwd/exit/stdout/stderr sha256/subject hash。
- **LOOP**：`LOOP-LOG.md`；**DAG**：`UNIVERSE` 預登記 → 四方對帳凍結 → 逐列六核對 → 探針 → 分類 → 獨立分類者/對抗 lane → CKRS report-audit/manifest → 驗收。
- **Evidence 分級**：`UNVERIFIED`（無證據）、`DECLARED`（僅文件/宣告）、`TESTED`（既有測試/收據，未由本輪重跑）、`ACTUAL_RUN`（本輪實跑 receipt，綁 subject hash）。 freshness：`FRESH_SAME_SUBJECT`／`STALE_SUBJECT_MISMATCH`／`UNBOUND`；過期＝缺失。

## 預登記步驟

1. **R00 回讀與收據**：CKRS version/plugins/capabilities/qmd-doctor、AES version/doctor/doctor --ckrs-root/host-probe、git tag/commit/remote/worktree、installed plugin hashes、凍結 subject 重算、original bytes 未被修改證明。
2. **R01 意圖重推**：對照 `source/` 歷史意圖／Owner 政策包研究／P0-P2 結案，抽取不可退讓邊界與驗收規則。
3. **R02 宇宙與判準預登記**：九面、種子清單、四方對帳（registry vs filesystem vs installed vs 文件宣稱面）、五條件、真相軸×處置軸規則、六核對定義、UNKNOWN 與偵測盲區；寫入 `universe/CRITERIA.md`、`universe/UNIVERSE.jsonl`、`universe/DENOMINATOR.json` 並凍結 SHA-256。
4. **R03 四方對帳**：exact count compare；差異逐筆解釋（含 README build/tag/file-count、installed cache r23 vs repo p2、CKRS created-by-me-remote r20 重複、tag/HEAD 距離、generated acceptance NOT_RUN vs 結案證據、residual active 4 vs effective 3）。
5. **R04 逐列六核對**：本體存在與值流（擾動輸入→輸出可觀測改變）、自真入口 reachability（AST/CLI；test-only/死 caller/文件引用不算）、測試判別力（collected/executed/skip＋load-bearing spot mutation＋負向測試）、負向探針（未啟用/封頂 fail-closed）、宣稱登記冊雙向 drift＋逐字引用 locator＋宣稱等級 vs 證明等級、verification level。
6. **R05 子代理並行**：原生多子代理分 S1-S3、S6-S7、S8-S9 三條元件 lane 做獨立核對；另一 lane 做對抗/紅隊；再由獨立 classifier subagent 抽樣重分類（同模型家族，獨立性降級明示）。
7. **R06 輸出**：`CENSUS.tsv`／`CENSUS.jsonl`（schema v1.0）＋白話 `research-report.md`＋`COVERAGE.json`＋`NOT-CHECKED.tsv`＋`CLAIM-DRIFT.tsv`＋`SEEDS.jsonl`＋`PROBES`＋`delivery-manifest.json`。
8. **R07 CKRS 收尾**：`report-audit`、`ledger-summary`、`manifest-build/verify`、`evidence-verify`（代表性 claims）；無收據的主張自動降級。

## 不做事項

不修補任何 code/docs/policy；不寫入 AES/CKRS/PA 帳本；不執行 UAC／推送／發布；不新增 daemon/runtime；不把本表當已入帳（只準備 `ENTRY-INPUT.json` 供 B 驗收工單入帳；入帳後才加 superseded 指標）。
