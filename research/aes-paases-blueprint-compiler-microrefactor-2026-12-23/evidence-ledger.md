# Evidence Ledger — AES-PA-ASES Blueprint Compiler R0

> 全部本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；外部 `SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1。

| ID | 主張 | 證據／定位 | 類型 | 狀態／上限 |
|---|---|---|---|---|
| E01 | 主計畫為候選 plan.1；文件 PASS；研究/施工 FAIL-CLOSED；PLAN_ONLY | 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:3-5,378,503,1316 | 文件+JSON | 非研究/施工准入 |
| E02 | PA repo HEAD cca5fbe，plugin-dist 0.4.0/0.2.0 | AES-PA-ASES/plugin-dist/*/plugin.json:4；paases-head.txt | LOCAL_COMMAND | 可驗本地 bytes |
| E03 | 本地 ZIP SHA 65202dec…/8df9acbd… | paases-plugin-version-matrix.json:12；Get-FileHash | LOCAL_COMMAND | 可驗 bytes |
| E04 | AES profile/lock labels 0.5.0/0.4.0，但 lock zip SHA 指向 local 0.4.0/0.2.0 | AES/core/profiles/aes-joint.json:12-13; AES/core/AES.lock.json:54-59 | LOCAL_SOURCE | P0 labels vs bytes |
| E05 | mounted 0.5.0/0.4.0 只有 metadata、skills/refs 同 bytes、無 src/scripts/tests | paases-plugin-version-matrix.json:31,91；mounted plugin.json:4,12 | LOCAL_INVENTORY | metadata-only |
| E06 | compiler.py pre-existing dirty +6行；worktree SHA a17f… vs HEAD 4302… | paases-preexisting-dirty-diff.txt; paases-dirty-compiler-sha256.txt; paases-plugin-version-matrix.json:96 | LOCAL_COMMAND | 未提交候選，非 canonical |
| E07 | AES main 0.11.0/r12、loop STRUCTURAL_PASS_ONLY、903 manifest verified | aes-main-version.json; aes-loop-status.json; aes-manifest-verify.json | LOCAL_COMMAND | 舊 subject、非 v1 |
| E08 | CKRS mounted 0.7.0 vs product pin 0.6.0 mismatch | aes-doctor.json；prior CKRS R0 report | LOCAL_COMMAND+SOURCE | P0 仍 OPEN |
| E09 | AES doctor 不檢查 PA live plugin semver | AES/src/aes/cli.py:579-616 | SOURCE | 不能以 doctor 綠替代 PA |
| E10 | BC01–BC12 全 NOT_RUN；12 RG/14 G；OPEN P0 summary 5 項 | plan-machine-summary.json；《...研究計劃》:373-505 | PARSED JSON | summary 不完整 crosswalk |
| E11 | BC-CR01–24；P0 17/P1 7；R0-16 缺四子義務 | 《...研究計劃》:296-325；prior CKRS report | SOURCE | OPEN CR |
| E12 | evidence-verify 2 claims/7 records→1 origin→2 INSUFFICIENT | evidence/evidence-result.json | LOCAL_COMMAND | LIMITED |
| E13 | O6 challenge 4 candidates, 0 match→RESISTED | challenges/o6/challenge-result.json | LOCAL_COMMAND | 本地掃描，非全網 |
| E14 | 外部 W01-W05/SpecLens/OpenSpec 等只 SUPPORT | external-research.md；source-manifest.json external_sources | WEB_SEARCH_SURFACED | 無 DIRECT_U1 |
| E15 | r12 106=14 active+92 inherited、7 advisory、host false | prior fullstack fsar-review.json；prior report | 前回合收據 | 不借作 v1 |
| E16 | 報告 strict audit 通過 | report-audit.json | LOCAL_COMMAND | heuristic 非語義真 |
