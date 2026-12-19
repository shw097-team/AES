# CLOSEOUT — CKRS v0.6.2 Formal Release (2026-12-19)

## 0. 結案摘要

- **狀態：COMPLETE。** Owner 授權之五項發布工作均已執行：v0.6.2 升格主用、
  合併 `main`、建立 annotated tag `v0.6.2`、發布正式 ZIP／GitHub Release／
  GPT 外掛更新、切換 workspace primary 指標。
- **產品：** CKRS Codex plugin **v0.6.2** — `FORMAL_RELEASED_PRIMARY_CLOSED`。
- **正式 release commit：** `462430d102de16cd1850904afe40b175f911ec6a`。
- **Annotated tag：** `v0.6.2`，tag object
  `dfcdd130c3af7acc032ee6f6c66e819cde15bf53`，指向 release commit
  `462430d102de16cd1850904afe40b175f911ec6a`。
- **Rollback LKG：** `v0.6.1`；較舊歷史 LKG：`v0.5.0`。
- **GitHub Release：** `v0.6.2`，release id `489169094`，
  https://github.com/shw097-team/CKRS/releases/tag/v0.6.2 ；
  `draft=false`、`prerelease=false`、`make_latest=true`。
- **GitHub asset：** `ckrs-0.6.2-skills-plugin.zip`，asset id `906374566`，
  240,479 bytes，SHA-256
  `860ab3bc59ec359fb0ed17187203efdfd24fb020a13213a80e41a17e80772b2e`；
  下載回驗 digest/size 吻合。

## 1. 發布內容與驗證

- **最終 plugin tree：**
  `f7818fc220b07c58e8357669d88d4e6e1049027e222f3517470134d52d67eafa`
- **Plugin manifest：**
  `43c7c5a2d4ccd6c29cd59316d00e3a4982d7f86ae2d327dfea562b68040af6fa`
- **版本 readback：** `0.6.2`、`formal_release`、
  `PRIMARY_RELEASED_NATIVE_ORCHESTRATION_GATES`、
  `runtime_dependency_on_pa_ases=false`。
- **產品回歸：** **141 passed in 352.91 s**
  (`releases/ckrs-0.6.2-pytest.txt` / `releases/ckrs-0.6.2-pytest-receipt.json`)。
- **Protocol instrument tests：** **6 passed in 0.24 s**。
- **Fresh-context review：** R10 A/B 均 **ACCEPT**、無 P0/P1。
- **封裝：** ZIP 50 files；source＝extracted plugin tree；package manifest
  SHA-256 `eca6a2a94634a4f6a4b87d021b4bd3a353a2d7dc612fad182e1837c3284b7e26`；
  package report SHA-256
  `52d956f4f3084e73f561e9676f0e918eafcafb5abbc09f89367c12e571dd4e3e`。
- **官方隔離安裝探測：** `codex plugin marketplace add` / `plugin add` /
  `plugin list` exit 0；installed version `0.6.2`；installed tree = source tree
  (`releases/ckrs-0.6.2-install-probe.json`)。
- **回滾演練：** 解包 `v0.6.1` 正式 zip、切換 active、讀回 `0.6.1`、還原
  `0.6.2`；通過 (`releases/ckrs-0.6.2-package-report.json`)。

## 2. Evidence honesty（保留原判決）

- **v0.6.2 pre-registered held-out 三臂實驗 verdict：`INVALID`。**
  12/12 cells valid（一次 `cell-07` 基礎設施重試並保留失敗 raw）；校準、
  case schema、ceiling 與 activation analyzer gates 未通過。描述性成本比值
  ckrs062/Native：activity 6.694×、elapsed 6.641×、main tokens 75.637×、
  aggregate tokens 83.234×。**不宣稱品質、速度或 2–4×成本優勢。**
- v0.6.1 pilot `EVAL_INVALID_CEILING`、v0.6 R1 `QUALITY_NOT_PROVEN`、
  v0.5 `COST_FAIL`、v0.4.1 單任務 scope、v0.3.0 凍結歷史 evidence 均保留。
- 本地 receipts 為 `TEST_ENV_ONLY` 結構證據，不是密碼學 host authenticity。

## 3. 正式交付位置

- Repo release artifacts：`releases/ckrs-0.6.2-*`。
- Repo release evidence：`research/v0.6.2-formal-release-2026.12.19/`。
- Pre-release evidence（凍結）：`research/v0.6.2-promotion-readiness-2026.12.19/`。
- Workspace `releases/ckrs-0.6.2-skills-plugin.zip`、receipts、snapshot
  `releases/ckrs-0.6.2-final/`。
- Workspace primary pointer：`ACTIVE-CKRS-AMBP.json` →
  `current_product_release` = v0.6.2；`previous_product_release` = v0.6.1；
  `older_product_release` = v0.5.0。

## 4. 未完成事項

- **本次授權範圍內的發布與交付：無未完成事項。**
- License 仍待 Owner 選定（維持 `LICENSE-PENDING.md` / `NOTICE.md`）。
- 後續若仍要證明品質／成本勝出，須另立新 protocol revision 與新
  preregistration；不得修改本次 frozen anchors/judges/tasks/verdict。
- 歷史 tags／receipts／evidence 均不可重寫；任何後續變更以 `main` 新基線
  另開 feature branch。
