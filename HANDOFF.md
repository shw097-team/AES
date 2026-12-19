# HANDOFF — CKRS v0.6.1 Released & Closed (2026-12-19)

> **v0.6.2 candidate added (not formally released):** thin-orchestration/
> micro-refactor candidate on branch
> `feat/ckrs-v0.6.2-thin-microrefactor-2026.12.19` (not merged to `main`).
> Formal release/tag/zip/GitHub Release on `main` remain v0.6.1 and were not rewritten.
> Start with `V0.6.2-THIN-MICROREFACTOR.md` and
> `research/v0.6.2-thin-microrefactor-2026.12.19/`.

## 0. 一句話交接

**CKRS v0.6.1 已正式升格主用、併入並推送 `main`、發布 GitHub Release `v0.6.1` 與 GPT 更新 zip；本地 canonical main 為 `product\CKRS-c01`，release tag `v0.6.1`，rollback LKG `v0.5.0`。本次 session 稽核、工程衛生與結案已完成，無未完成發布事項。** v0.6 R1 維持 `QUALITY_NOT_PROVEN`、v0.5 pilot 維持 `COST_FAIL`；不宣稱全球品質或成本優勢；下一步若做效果驗證，另立新版本與 pre-registered E0/E1 協議。

## 1. 新 Session 先讀（5 分鐘）

1. 本檔 `HANDOFF.md` 與 `CLOSEOUT.md`。
2. `AGENTS.md`（v0.6.1 規則、命令、repo map、guardrails）。
3. `README.md`、`RELEASE-STATUS.md`、`STATUS.md`、`VERSION.json`。
4. `V0.6.1-GATES.md` 與 `research/v0.6.1-orchestration-gates-2026.12.19/process/RCA_REPORT_v06_vs_native.md`。
5. Workspace `SESSION_HANDOFF_2026.12.19_CKRS-v0.6.1.md`、`SESSION_CLOSEOUT_2026.12.19_CKRS-v0.6.1.md`、`work\ckrs-v061-release-2026.12.19\HYGIENE_REPORT.json`。

## 2. 當前權威狀態

| 項目 | 值 |
|---|---|
| 版本／狀態 | CKRS `v0.6.1` / `FORMAL_RELEASED_PRIMARY_CLOSED` |
| Local canonical product | `C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01`（branch `main`） |
| Release commit / tag | `94fd2956e397abfc0ef6ef06a45bc14b7db0a59a`；tag `v0.6.1` object `c592260e4fb7a25575843bc39fdc9b99a0b18fc4` |
| Remote repo | https://github.com/shw097-team/CKRS · `main` 已推送（包含 release + readback commit） |
| GitHub Release | `v0.6.1`，release id `488821603`，https://github.com/shw097-team/CKRS/releases/tag/v0.6.1 |
| Release asset | `ckrs-0.6.1-skills-plugin.zip`，asset id `904638811`，230,157 bytes，SHA-256 `53a021dbd9134c2e654b297e0d768aed747cf3f3c3a8de8ece26e9900d4a09ad` |
| Repo release zip | `product\CKRS-c01\releases\ckrs-0.6.1-skills-plugin.zip` |
| Workspace upload zip | `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.6.1-skills-plugin.zip` |
| Workspace snapshot | `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.6.1-final\` |
| Release receipt | `releases/ckrs-0.6.1-release-receipt.json`（repo + workspace） |
| Plugin tree SHA-256 | `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd` |
| Plugin manifest SHA-256 | `244ce19c2035dc11b967cfaff233eb82f08ee55ae3634ff48a7c5ffb53b8b201` |
| Final regression | **124 passed in 195.83 s**；protocol helpers 6 passed |
| Install / rollback | official isolated CLI install tree match；LKG `v0.5.0` rollback/restore PASS |
| Rollback LKG | `v0.5.0`（prior formal primary；tag/zip/evidence preserved） |
| License | Pending — All rights reserved (`LICENSE-PENDING.md`, `NOTICE.md`) |
| Active pointer | workspace `ACTIVE-CKRS-AMBP.json` → `current_product_release` = v0.6.1、`previous_product_release` = v0.5.0 |

## 3. 已完成／已證實

- v0.6.1 三入口 native-orchestration gate、host capability probe、run-dir gate lifecycle/activation/completion receipts、role/atomic boundary、profile hard tool budget、fail-closed closeout、parser abbreviation hardening。
- Protocol helpers：blind-input audit/sanitize、treatment-order gate、ceiling/non-finite gate；fresh review 3 輪後 **ACCEPT**。
- AMBP 編譯／自檢／FDE import 與 T01–T07 APPLIED（bundle digest `0dfe5d01822c678d58634efffbacfb9f386a3dca56555c73325519aa48af252d`）。
- `main` 合併與 release push、annotated tag `v0.6.1`、GitHub Release/asset 下載驗證、README/AGENTS 完整重構、release receipt/version metadata、workspace release snapshot。
- 工程衛生：合併後 feature/candidate worktrees 已移除；暫存／快取清理 11,041,211 bytes；中間日誌已歸檔；未改 frozen evidence；無 credential 留在 repo。

## 4. 仍然未證／未完成

- **發布與交付：無未完成項目。**
- **品質效果：** v0.6 R1 `QUALITY_NOT_PROVEN`、v0.5 `COST_FAIL`；v0.6.1 未跑新 held-out Native A/B。下一步若驗證效果，需先寫新 pre-registration（E0 4 題 micro-pilot；E1 16 題 held-out paired × 2 arms × 1 repeat＝32 cells；task-level CI、critical-error 0、ceiling gate、blind audit、treatment gate），不得修改 R1 或歷史 protocol。
- **License：** 尚未選定，維持 Pending。
- **Additive web-muse profile：** 已在 main；其自身 release/evidence 以 `profiles/web-muse/` 文件為準，不屬本次 CKRS 核心 release 的品質宣稱。

## 5. 新 Session 安全操作

```powershell
cd C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

- 建立新功能前先 `git status --short --branch`，確認 main clean；另開 feature branch；不要重寫 tag `v0.6.1`、`v0.5.0` 或 `research/` 凍結證據。
- GPT 升級：上傳 `releases/ckrs-0.6.1-skills-plugin.zip`（workspace `releases\` 同檔）。
- Rollback：使用 tag `v0.5.0`／前版正式 zip；不要直接改 plugin cache，Codex 端一律官方 `codex plugin` 指令。

## 6. 已知限制

- Local `--actor` 為宣告式 defense-in-depth；權威 role/treatment 證據依 native receipt + harness/rollout cross-check。
- Unsigned local receipts 只驗結構與 run binding；`host_authenticity_verified=false`。
- Report-audit/coverage 為結構啟發式，不是語意真值；protocol helpers 是本地 gates，不是獨立裁判/Oracle。
- v0.6 R1 的 activation=0/6、測試天花板與 blind leak 是 RCA 事實；任何解讀不得把它們轉成「CKRS 核心較差」或「已勝 Native」。
