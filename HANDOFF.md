# HANDOFF — CKRS v0.5.0 Released & Session Closed (2026-12-19)

> **Branch note:** this file records the historical v0.5.0 release handoff on
> `main`. On `feat/ckrs-v0.6-native-orchestration-2026.12.19`, the v0.6
> candidate implements the native orchestration proposals below; see
> `V0.6-CANDIDATE.md`. References below to unimplemented v0.6 work describe
> the v0.5.0 release snapshot only.

## 0. 一句話交接

**CKRS v0.5.0 已正式升格主用、併入並推送 `main`、發布 GitHub Release `v0.5.0` 與 GPT 更新 zip；本地 canonical main 為 `product\CKRS-c01`。本 session 的稽核、工程衛生與結案已完成。** v0.5 public-RFC dev pilot 仍是 `COST_FAIL`（保留反證，不宣稱全面勝過 Native）；下一步若要做能力改良，屬新的 v0.6 工作，須另立目標與新 pre-registration。

## 1. 新 Session 先讀（5 分鐘）

1. 本檔 `HANDOFF.md`，以及 `CLOSEOUT.md`。
2. `AGENTS.md`（目前 v0.5.0 agent/engineer 規則）。
3. `README.md`、`RELEASE-STATUS.md`、`STATUS.md`、`VERSION.json`。
4. `research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/RCA_RESULT_V05.md`（v0.5 `COST_FAIL` 根因與 v0.6 建議）。
5. Workspace 的 `SESSION_HANDOFF_2026.12.19.md` 與 `SESSION_CLOSEOUT_2026.12.19.md`（本地路徑、active pointer、衛生紀錄）。

## 2. 當前權威狀態

| 項目 | 值 |
|---|---|
| 版本／狀態 | CKRS `v0.5.0` / `FORMAL_RELEASED_PRIMARY_CLOSED` |
| Local canonical product | `C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01`，branch `main` |
| Local main HEAD（release/readback 完成時） | `7654576586e4b490f1478bb49b57501bd9d4f31d`（後續只會有文件／readback 註記 commit；以 `git rev-parse main` 為準） |
| Remote repo | `https://github.com/shw097-team/CKRS` |
| Remote `main` | 已推送；release/readback commit `7654576586e4b490f1478bb49b57501bd9d4f31d` |
| Release tag `v0.5.0` | annotated tag object `4673636054ffcda866a26a2bf3874221f654ab8c` → release merge commit `fb8659fc0687018852851c1a78f47a114ec1777b` |
| GitHub Release | `https://github.com/shw097-team/CKRS/releases/tag/v0.5.0`；release id `488661968`；Latest、draft false、prerelease false |
| Release asset | `ckrs-0.5.0-skills-plugin.zip`；asset id `903837525`；uploaded；207,502 bytes；SHA-256 `9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37` |
| Repo release zip | `releases\ckrs-0.5.0-skills-plugin.zip`（在 `product\CKRS-c01`，亦已上推 main） |
| Workspace GPT 上傳 zip | `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.5.0-skills-plugin.zip`（同 SHA） |
| Release snapshot | `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.5.0-final\` |
| Release receipt | Repo `releases\ckrs-0.5.0-release-receipt.json`；workspace `releases\ckrs-0.5.0-release-receipt.json` |
| Final plugin tree SHA-256 | `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f` |
| Plugin manifest SHA-256 | `d62d398b2aa368f70de19f7888bc1e5323e31623bafc4b658f2c358b6047a2bd` |
| Release CLI metadata | `version: 0.5.0`、`release_class: formal_release`、`foundation_level: PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE`、`runtime_dependency_on_pa_ases: false` |
| Final regression | **104 passed in 130.39s**；見 `releases\ckrs-0.5.0-pytest.txt` / receipt |
| Install / rollback | 官方隔離 Codex CLI install/list 成功、installed tree match；LKG `v0.3.0` rollback/restore 通過 |
| Rollback LKG | `v0.3.0` |
| License | Pending — All rights reserved until Owner specifies terms（`LICENSE-PENDING.md`、`NOTICE.md`） |
| Workspace active pointer | `C:\Projects\Agent_Workspace\CKRS_Workspace\ACTIVE-CKRS-AMBP.json` → `current_product_release` = v0.5.0；`previous_product_release` = v0.3.0 |
| 本次 Session 紀錄 | Workspace `SESSION_CLOSEOUT_2026.12.19.md` / `SESSION_HANDOFF_2026.12.19.md`；清理報告 `work\ckrs-v05-upgrade-2026.12.19\archive\cleanup-report.json` |

### 證據狀態（不可省略）

- **v0.4.1 SUNF-VNMCE A/B：** 單一任務 × 2 repeats 任務級 **PASS**；CKRS 122/256 vs Native 113/256；wall 1.3027×；main tokens 1.4834×；aggregate 1.5537×；critical 0/0。位置：`research/v0.4.1-outcome-jit-2026.12.18/ab_run_2026-12-19_r1/AB_RESULT.md`。
- **v0.5 public-RFC dev pilot（r3）：`COST_FAIL`。** 4 dev tasks × 2 arms × 1 repeat、2 blind judges：
  - wall 1.7285×（gate ≤1.5×）FAIL
  - main tokens 3.0561×（gate ≤2.0×）FAIL
  - aggregate tokens 3.1428×（gate ≤2.0×）FAIL
  - J1 CKRS 31.75 vs Native 32.0；J2 CKRS 31.5 vs Native 31.75；preferences 4–4；critical errors 0/0；required points 17/17 both
  - 位置：`research/v0.5.0-outcome-closure-2026.12.19/ab_rfc_pilot_2026-12-19/results/`（`AB_RESULT.md`、`result.json`、`RCA_RESULT_V05.md`、`RCA_PRE_R3.md`）。
- **v0.3.0 formal evaluation v2：** `UPGRADE_EFFECTIVE`（48×2×3、3-judge median/majority）為凍結歷史基線，位置 `research/evidence-v2-2026.12.18/`；不得當成 v0.5 驗收。
- **禁止過度宣稱：** 不可說 v0.5 更快、更省 tokens、或整體研究能力已勝過 Native。Owner 授權升格與發布不回寫 pilot verdict。

## 3. 快速驗證命令（Windows hidden Python）

```powershell
cd C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01
git status --short --branch
git log --oneline --decorate -5

$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:TEMP = 'C:\Projects\Agent_Workspace\CKRS_Workspace\ptmp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null

python -B plugin-dist/ckrs/scripts/ckrs.py version
python -B -m pytest -q -p no:cacheprovider --ignore=tests/technical-investigation/fixtures tests plugin-dist/ckrs/tests
```

Expected: `version=0.5.0`, tree digest `6fbabda2...7ce82f`, `release_class=formal_release`, and **104 passed**. `ptmp` was lifecycle-deleted at closeout; recreate with the `New-Item` line if running tests.

Zip integrity check:

```powershell
(Get-FileHash -LiteralPath 'C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.5.0-skills-plugin.zip' -Algorithm SHA256).Hash.ToLower()
# must be 9a33989e4fa95338c35260764a46b2da8059cc84e79f89c9a216230ddf3cae37
(Get-FileHash -LiteralPath 'C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01\releases\ckrs-0.5.0-skills-plugin.zip' -Algorithm SHA256).Hash.ToLower()
# same
```

## 4. 本 Session 已完成／不要重做

- v0.4.1 → v0.5 Outcome-Driven Closure 的 AMBP、程式、Skill、OpenSpec、review 修補、104 tests、隔離 A/B 與 RCA 已完成並上推。
- v0.5.0 已升格主用、併入 `main`、建立 annotated tag `v0.5.0`、建立 GitHub Release、上傳 zip 並下載驗證 SHA。
- 根目錄 `README.md`、`AGENTS.md`、release/status/closeout/handoff/resume/version/CI/plugin README 已重構對齊 v0.5.0，且保留 `COST_FAIL` 限制。
- 本地 main 已回到 `product\CKRS-c01`；`ACTIVE-CKRS-AMBP.json` 已更新至 v0.5.0；session 暫存、raw run、probe、temp、重複 worktree 已歸檔或清理（見 CLOSEOUT §4）。
- 不要重跑已完成的人類／AI 盲評或重試 A/B 以追求較好分數；不要修改 frozen v0.3.0 v2 evidence、v0.4.1 compact evidence、v0.5 pilot results、舊 tags 或 receipts。

## 5. 新 Session 可直接接續的未完項目

1. **v0.6 能力改良（v0.5.0 後續；v0.6 candidate branch 已實作，仍待新 A/B）：**
   - 根據 `RCA_RESULT_V05.md`，先做短題／單一來源的 O0–O2 fast path，避免 v0.5 在短 RFC 題上 20–29 次工具呼叫；
   - 合併批次查詢、預設裁剪工具輸出、加入工具回合 budget；
   - 在 false-premise／engineering 題補跨 RFC 替代防護與 negative tests；
   - 新一輪必須另立 Goal／Plan、新 pre-register（含 dev split、成本 gate、blind judges、runtime probe 與 infra-error gate），不可改寫 v0.5 `COST_FAIL` 或聲稱舊結果已翻案。
   - 從 `product\CKRS-c01` 的 `main` 開新 branch；若用 worktree，`git worktree add <path> -b <new-branch> main`，不要讓兩個 worktree 同時 checkout `main`。
2. **GPT（ChatGPT）外掛上傳：** 使用 `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\ckrs-0.5.0-skills-plugin.zip` 上傳 GPT，並在 plugin 頁確認版本 `0.5.0`（若尚未完成，屬使用者操作）。
3. **License／CR11：** 目前 All rights reserved、pending；由 Owner 決定，Agent 不得自行變更。
4. **歷史 AMBP／v0.4.0 候選：** `bundle/`、`packs/`、`snapshots/`、`support/`、`cases/`、`approvals/`、`delivery/`、`work\ckrs-v040-upgrade-2026.12.18\` 等為唯讀歷史或前次 worktree，不作為 v0.5 acceptance，不要誤當 current primary。

## 6. 路徑與歸檔地圖

### Canonical（保留、不要當成可刪 scratch）

- `C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01\` — local `main` product（v0.5.0）。
- `C:\Projects\Agent_Workspace\CKRS_Workspace\releases\` — 正式 release zip、snapshot、receipts、install probe、pytest evidence、舊版 LKG history。
- `product\CKRS-c01\research\v0.5.0-outcome-closure-2026.12.19\` — v0.5 AMBP / candidate evidence / RFC pilot / RCA / protocol manifest。
- `product\CKRS-c01\research\v0.4.1-outcome-jit-2026.12.18\` — v0.4.1 evidence / SUNF A/B compact archive。
- `product\CKRS-c01\research\evidence-v2-2026.12.18\` — frozen v0.3.0 formal v2 evidence（唯讀）。
- `product\CKRS-c01\openspec\changes\outcome-jit-v041\`、`outcome-closure-v050\` — v0.5 deltas。

### Session archive（小型 provenance，已清理 raw scratch）

- `C:\Projects\Agent_Workspace\CKRS_Workspace\work\ckrs-v05-upgrade-2026.12.19\archive\`
  - `pre-release-candidate\`（舊 delivery/AMBP/blueprint/assurance；禁止當 release 交付）
  - `staging\release-automation\`、`staging\rfc-protocol-work\`、`staging\docs-update\`、`staging\cleanup-scripts\`
  - `session-ops\`、`pre-release-logs\`、`cleanup-report.json`、`cleanup-report-part2.json`
- `C:\Projects\Agent_Workspace\CKRS_Workspace\work\ckrs-v041-outcome-jit-2026.12.18\archive\`
  - `session-evidence\`、`pre-release-candidate-delivery\`、`staging\v041-scripts\`
- `C:\Projects\Agent_Workspace\CKRS_Workspace\work\ckrs-v05-upgrade-2026.12.19\README.md` 與 v0.4.1 README 說明 archive 用途。

### 仍存在但不是 current primary 的 checkout／歷史

- `C:\Projects\Agent_Workspace\CKRS_Workspace\repo\CKRS`：base git checkout，仍在 `feature/ckrs-0.2.2-qmd-hardening-20261216`；不是 product folder。
- `C:\Projects\Agent_Workspace\CKRS_Workspace\work\ckrs-v040-upgrade-2026.12.18\product`：前次 v0.4.0 歷史 worktree（ancestor of main，未動）。
- `C:\Projects\Agent_Workspace\CKRS_Workspace\work\web-muse-2026.12.16-r1\repo\CKRS`：Web-Muse 歷史 worktree（未動）。
- `C:\Projects\Agent_Workspace\CKRS_Workspace\product\CKRS-c01` 原 SBB 研究分支已完成且 clean；本次只切回 `main`，未刪 SBB 分支／遠端，需要時可再 checkout 或開 worktree。

## 7. 重要約束與坑

- **Evidence honesty：** 不得把 v0.5 發布或 Owner 授權寫成 `UPGRADE_EFFECTIVE`、質量／成本優於 Native；`COST_FAIL` 必須保留。
- **不可改歷史：** 不重寫 v0.2.1 / v0.3.0 / v0.5.0 tags、v0.3.0 v2 evidence、v0.4.1/v0.5 candidate receipts、pilot protocol manifest、judge outputs、GitHub Release publication 記錄。
- **Release 操作：** 官方 `codex plugin` 指令、不得手動編 plugin cache；GitHub token 僅以 process env + one-shot helper 使用，不輸出、不入庫。
- **Runtime 獨立：** 不引入 PA-ASES runtime 依賴，不改 PA-ASES／其他 repo。
- **重新打包原則：** 新版本需新 version、新 artifact、新 manifest／tree digest、官方 install 與 rollback 驗證；不要覆寫 v0.5.0 zip。
- **本地 worktree：** `main` 目前由 `product\CKRS-c01` 持有；新工作用新 branch 或 `--detach`，勿在別處再 checkout `main`。
- **Python/測試：** Windows hidden background，`python -B`、`PYTHONDONTWRITEBYTECODE=1`、`PYTHONUTF8=1`，短 `TEMP/TMP`；`ptmp` 已清除，測試前重建。
- **Archive 中 `pre-release-candidate` 明確不是正式交付：** 正式 zip 只從 `releases\` 或 GitHub Release 取用。

## 8. 結案／移交簽收

- **本 Session：COMPLETE。**
- **New-session 接手點：** `product\CKRS-c01` on `main`（v0.5.0 released）；先讀 workspace `SESSION_HANDOFF_2026.12.19.md`。若收到新需求，建立新 Goal/branch 並由 v0.6 或新 scope 開始；不要把已完成的 v0.5.0 發布重做一次。
